"""
Service d'intégration avec les modèles LLM locaux
Optimisé pour les contraintes hardware spécifiées
"""

import os
import json
import logging
import time
import threading
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
from datetime import datetime

# Imports pour LLM local (à adapter selon la stack disponible)
try:
    from llama_cpp import Llama
    LLAMA_CPP_AVAILABLE = True
except ImportError:
    LLAMA_CPP_AVAILABLE = False
    logging.warning("llama-cpp-python non disponible. Fonctionnalités LLM limitées.")

@dataclass
class LLMResponse:
    content: str
    model_name: str
    tokens_used: int
    generation_time: float
    success: bool
    error_message: Optional[str] = None

class LLMService:
    """Service pour l'interaction avec les modèles LLM locaux"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("LLMService")
        
        # Configuration des modèles
        self.llm_config = config.get('LLM_CONFIG', {})
        self.models_dir = config.get('MODELS_DIR', os.path.join(os.getcwd(), 'models'))
        
        # Modèles chargés
        self.loaded_models = {}
        self.model_lock = threading.Lock()
        
        # Configuration optimisation mémoire
        self.memory_config = {
            'max_context_length': 4096,
            'max_tokens_per_request': 1024,
            'batch_size': 1,
            'threads': min(4, os.cpu_count() or 4),
            'gpu_layers': self._detect_gpu_layers()
        }
        
        # Cache de réponses (pour éviter les répétitions)
        self.response_cache = {}
        self.cache_max_size = 100
        
        # Templates de prompts
        self.prompt_templates = {
            'code_analysis': """Analyse ce code Apex et identifie les problèmes potentiels:

Code:
{code}

Fournis une analyse structurée incluant:
1. Problèmes de sécurité
2. Problèmes de performance
3. Bonnes pratiques non respectées
4. Suggestions d'amélioration

Réponse:""",
            
            'code_improvement': """Améliore ce code Apex en appliquant les bonnes pratiques:

Code original:
{code}

Problèmes identifiés:
{issues}

Instructions:
- Corrige les problèmes de sécurité
- Optimise les performances
- Améliore la lisibilité
- Respecte les bonnes pratiques Apex
- Conserve la fonctionnalité exacte

Code amélioré:""",
            
            'documentation_generation': """Génère une documentation complète pour ce code Apex:

Code:
{code}

Génère:
1. Description de la classe/méthode
2. Paramètres et valeurs de retour
3. Exemples d'utilisation
4. Notes importantes

Documentation:""",
            
            'test_generation': """Génère des tests unitaires Apex pour ce code:

Code à tester:
{code}

Analyse du code:
{analysis}

Génère des tests incluant:
1. Tests positifs (cas nominaux)
2. Tests négatifs (cas d'erreur)
3. Tests de validation des données
4. Tests de couverture complète

Classes de test Apex:"""
        }
        
        # Initialisation des modèles
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialise les modèles LLM configurés"""
        if not LLAMA_CPP_AVAILABLE:
            self.logger.warning("llama-cpp-python non disponible - mode dégradé")
            return
        
        try:
            # Modèle pour génération de code
            code_model_config = self.llm_config.get('code_model', {})
            code_model_path = self._get_model_path(code_model_config.get('name', 'qwen2.5-coder:3b'))
            
            if os.path.exists(code_model_path):
                self._load_model('code_model', code_model_path, code_model_config)
            else:
                self.logger.warning(f"Modèle de code non trouvé: {code_model_path}")
            
            # Modèle pour génération de texte
            text_model_config = self.llm_config.get('text_model', {})
            text_model_path = self._get_model_path(text_model_config.get('name', 'llama3.2:3b'))
            
            if os.path.exists(text_model_path):
                self._load_model('text_model', text_model_path, text_model_config)
            else:
                self.logger.warning(f"Modèle de texte non trouvé: {text_model_path}")
        
        except Exception as e:
            self.logger.error(f"Erreur initialisation modèles LLM: {e}")
    
    def _get_model_path(self, model_name: str) -> str:
        """Retourne le chemin vers un modèle"""
        # Nettoyage du nom pour le système de fichiers
        clean_name = model_name.replace(':', '_').replace('/', '_')
        return os.path.join(self.models_dir, f"{clean_name}.gguf")
    
    def _detect_gpu_layers(self) -> int:
        """Détecte le nombre optimal de couches GPU"""
        try:
            # Pour GPU 2GB, limiter les couches GPU
            # Estimation conservative pour éviter OOM
            return 10  # Ajuster selon les performances réelles
        except Exception:
            return 0  # Pas de GPU ou erreur détection
    
    def _load_model(self, model_key: str, model_path: str, model_config: Dict[str, Any]):
        """Charge un modèle spécifique"""
        try:
            self.logger.info(f"Chargement du modèle {model_key}: {model_path}")
            
            # Configuration optimisée pour les contraintes hardware
            model = Llama(
                model_path=model_path,
                n_ctx=model_config.get('context_length', 4096),
                n_threads=self.memory_config['threads'],
                n_gpu_layers=self.memory_config['gpu_layers'],
                verbose=False,
                use_mmap=True,  # Utiliser memory mapping pour économiser RAM
                use_mlock=False,  # Ne pas bloquer en mémoire
                n_batch=self.memory_config['batch_size']
            )
            
            with self.model_lock:
                self.loaded_models[model_key] = {
                    'model': model,
                    'config': model_config,
                    'loaded_at': datetime.now(),
                    'usage_count': 0
                }
            
            self.logger.info(f"Modèle {model_key} chargé avec succès")
        
        except Exception as e:
            self.logger.error(f"Erreur chargement modèle {model_key}: {e}")
    
    def analyze_code(self, code: str, context: Optional[str] = None) -> Optional[LLMResponse]:
        """Analyse un code avec le modèle de code"""
        
        # Vérification cache
        cache_key = f"analyze_{hash(code)}"
        if cache_key in self.response_cache:
            return self.response_cache[cache_key]
        
        prompt = self.prompt_templates['code_analysis'].format(code=code[:2000])  # Limiter taille
        
        response = self._generate_with_model('code_model', prompt, max_tokens=512)
        
        # Mise en cache si succès
        if response and response.success:
            self._cache_response(cache_key, response)
        
        return response
    
    def improve_code(self, code: str, issues: Optional[str] = None) -> Optional[LLMResponse]:
        """Améliore un code avec suggestions"""
        
        issues_text = issues or "Amélioration générale de la qualité"
        
        prompt = self.prompt_templates['code_improvement'].format(
            code=code[:1500],  # Limiter taille pour laisser place à la réponse
            issues=issues_text[:500]
        )
        
        response = self._generate_with_model('code_model', prompt, max_tokens=1024)
        
        return response
    
    def generate_documentation(self, code: str, element_type: str = "class") -> Optional[LLMResponse]:
        """Génère de la documentation pour du code"""
        
        prompt = self.prompt_templates['documentation_generation'].format(code=code[:2000])
        
        response = self._generate_with_model('text_model', prompt, max_tokens=512)
        
        return response
    
    def generate_tests(self, code: str, analysis: Optional[str] = None) -> Optional[LLMResponse]:
        """Génère des tests unitaires pour du code"""
        
        analysis_text = analysis or "Code à tester"
        
        prompt = self.prompt_templates['test_generation'].format(
            code=code[:1500],
            analysis=analysis_text[:500]
        )
        
        response = self._generate_with_model('code_model', prompt, max_tokens=1024)
        
        return response
    
    def generate_text(self, prompt: str, max_tokens: int = 256) -> Optional[str]:
        """Génère du texte libre"""
        
        response = self._generate_with_model('text_model', prompt, max_tokens=max_tokens)
        
        if response and response.success:
            return response.content
        
        return None
    
    def _generate_with_model(self, model_key: str, prompt: str, 
                           max_tokens: int = 512, temperature: float = 0.3) -> Optional[LLMResponse]:
        """Génère une réponse avec un modèle spécifique"""
        
        if not LLAMA_CPP_AVAILABLE:
            return self._fallback_response(prompt, model_key)
        
        with self.model_lock:
            if model_key not in self.loaded_models:
                self.logger.error(f"Modèle {model_key} non chargé")
                return self._fallback_response(prompt, model_key)
            
            model_info = self.loaded_models[model_key]
            model = model_info['model']
            model_info['usage_count'] += 1
        
        try:
            start_time = time.time()
            
            # Configuration de la génération
            generation_config = {
                'max_tokens': min(max_tokens, self.memory_config['max_tokens_per_request']),
                'temperature': temperature,
                'top_p': 0.9,
                'repeat_penalty': 1.1,
                'stop': ['```', '\n\n\n'],  # Tokens d'arrêt
                'echo': False
            }
            
            # Génération
            response = model(prompt, **generation_config)
            
            generation_time = time.time() - start_time
            
            # Extraction du contenu
            if isinstance(response, dict):
                content = response.get('choices', [{}])[0].get('text', '').strip()
                tokens_used = response.get('usage', {}).get('total_tokens', 0)
            else:
                content = str(response).strip()
                tokens_used = len(content.split())  # Approximation
            
            llm_response = LLMResponse(
                content=content,
                model_name=model_key,
                tokens_used=tokens_used,
                generation_time=generation_time,
                success=True
            )
            
            self.logger.info(f"Génération réussie avec {model_key}: {tokens_used} tokens en {generation_time:.2f}s")
            
            return llm_response
        
        except Exception as e:
            self.logger.error(f"Erreur génération avec {model_key}: {e}")
            
            return LLMResponse(
                content="",
                model_name=model_key,
                tokens_used=0,
                generation_time=0,
                success=False,
                error_message=str(e)
            )
    
    def _fallback_response(self, prompt: str, model_key: str) -> LLMResponse:
        """Réponse de fallback quand les modèles ne sont pas disponibles"""
        
        # Réponses basiques basées sur des patterns
        fallback_content = ""
        
        if 'analysis' in prompt.lower():
            fallback_content = """Analyse du code:
- Vérifier la sécurité des requêtes dynamiques
- Optimiser les performances des boucles
- Ajouter une gestion d'erreurs appropriée
- Respecter les conventions de nommage
- Implémenter les bonnes pratiques Apex"""
        
        elif 'improve' in prompt.lower():
            fallback_content = """// Code amélioré (modèle LLM non disponible)
// TODO: Appliquer les corrections manuellement:
// 1. Vérifier la sécurité
// 2. Optimiser les performances  
// 3. Ajouter des commentaires
// 4. Respecter les bonnes pratiques"""
        
        elif 'documentation' in prompt.lower():
            fallback_content = """/**
 * Documentation automatique non disponible (modèle LLM non chargé)
 * TODO: Documenter manuellement cette classe/méthode
 * 
 * @description À compléter
 * @param paramètres À documenter
 * @return valeur de retour À documenter
 */"""
        
        elif 'test' in prompt.lower():
            fallback_content = """@isTest
private class TestClassGenerated {
    // Tests automatiques non disponibles (modèle LLM non chargé)
    // TODO: Implémenter les tests manuellement
    
    @isTest
    static void testMethod() {
        // Test à implémenter
        System.assert(true, 'Test à compléter');
    }
}"""
        
        else:
            fallback_content = "Réponse automatique non disponible - modèles LLM non chargés"
        
        return LLMResponse(
            content=fallback_content,
            model_name=f"{model_key}_fallback",
            tokens_used=0,
            generation_time=0,
            success=False,
            error_message="Modèles LLM non disponibles - utilisation du fallback"
        )
    
    def _cache_response(self, cache_key: str, response: LLMResponse):
        """Met en cache une réponse"""
        
        if len(self.response_cache) >= self.cache_max_size:
            # Supprimer l'entrée la plus ancienne
            oldest_key = next(iter(self.response_cache))
            del self.response_cache[oldest_key]
        
        self.response_cache[cache_key] = response
    
    def get_model_status(self) -> Dict[str, Any]:
        """Retourne le statut des modèles"""
        
        status = {
            'llama_cpp_available': LLAMA_CPP_AVAILABLE,
            'loaded_models': {},
            'total_usage': 0,
            'cache_size': len(self.response_cache),
            'memory_config': self.memory_config
        }
        
        with self.model_lock:
            for model_key, model_info in self.loaded_models.items():
                status['loaded_models'][model_key] = {
                    'loaded_at': model_info['loaded_at'].isoformat(),
                    'usage_count': model_info['usage_count'],
                    'config': model_info['config']
                }
                status['total_usage'] += model_info['usage_count']
        
        return status
    
    def unload_model(self, model_key: str) -> bool:
        """Décharge un modèle de la mémoire"""
        
        try:
            with self.model_lock:
                if model_key in self.loaded_models:
                    # Libération explicite si possible
                    del self.loaded_models[model_key]
                    
                    self.logger.info(f"Modèle {model_key} déchargé")
                    return True
                else:
                    self.logger.warning(f"Modèle {model_key} non trouvé pour déchargement")
                    return False
        
        except Exception as e:
            self.logger.error(f"Erreur déchargement modèle {model_key}: {e}")
            return False
    
    def reload_model(self, model_key: str) -> bool:
        """Recharge un modèle"""
        
        # Décharge d'abord si déjà chargé
        if model_key in self.loaded_models:
            self.unload_model(model_key)
        
        # Configuration du modèle
        if model_key == 'code_model':
            model_config = self.llm_config.get('code_model', {})
            model_path = self._get_model_path(model_config.get('name', 'qwen2.5-coder:3b'))
        elif model_key == 'text_model':
            model_config = self.llm_config.get('text_model', {})
            model_path = self._get_model_path(model_config.get('name', 'llama3.2:3b'))
        else:
            self.logger.error(f"Modèle inconnu: {model_key}")
            return False
        
        if os.path.exists(model_path):
            self._load_model(model_key, model_path, model_config)
            return model_key in self.loaded_models
        else:
            self.logger.error(f"Fichier modèle non trouvé: {model_path}")
            return False
    
    def clear_cache(self):
        """Vide le cache de réponses"""
        self.response_cache.clear()
        self.logger.info("Cache LLM vidé")
    
    def optimize_memory(self):
        """Optimise l'utilisation mémoire"""
        
        # Vider le cache si trop volumineux
        if len(self.response_cache) > self.cache_max_size // 2:
            self.clear_cache()
        
        # Forcer garbage collection si disponible
        try:
            import gc
            gc.collect()
        except ImportError:
            pass
        
        self.logger.info("Optimisation mémoire LLM effectuée")
    
    def __del__(self):
        """Nettoyage à la destruction"""
        try:
            with self.model_lock:
                self.loaded_models.clear()
        except Exception:
            pass  # Ignorer les erreurs de nettoyage
