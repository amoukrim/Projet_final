"""
Configuration pour le système RAG (Retrieval-Augmented Generation) d'ApexGuru
"""

import os
from typing import Dict, Any, List

class RAGConfig:
    """Configuration centralisée pour le système RAG"""
    
    @staticmethod
    def get_config() -> Dict[str, Any]:
        """Retourne la configuration RAG optimisée"""
        
        return {
            'RAG_CONFIG': {
                # Paramètres de chunking optimisés pour Apex
                'chunk_size': 1200,           # Taille optimale pour snippets de code
                'chunk_overlap': 300,         # Chevauchement pour continuité
                
                # Paramètres de recherche
                'top_k': 8,                   # Plus de résultats pour meilleure diversité
                'similarity_threshold': 0.65, # Seuil ajusté pour équilibre précision/rappel
                
                # Modèle d'embedding optimisé pour code
                'embedding_model': 'sentence-transformers/all-MiniLM-L6-v2',  # Léger et efficace
                
                # Paramètres de cache
                'cache_ttl_hours': 1,         # TTL du cache de recherche
                'embedding_cache_size': 1000, # Taille max du cache d'embeddings
                'search_cache_size': 200,     # Taille max du cache de recherche
                
                # Optimisations spécifiques Apex
                'apex_keywords_boost': 0.2,   # Boost pour mots-clés Apex
                'security_priority_boost': 0.3, # Boost pour contenu sécurité
                'code_pattern_boost': 0.15,   # Boost pour patterns de code
                
                # Paramètres de performance
                'max_context_length': 2000,   # Longueur max du contexte généré
                'batch_size': 32,             # Taille de batch pour embeddings
                'max_retries': 3,             # Tentatives max pour opérations
            },
            
            'CACHE_DIR': os.path.join(os.getcwd(), 'cache'),
            'DATA_DIR': os.path.join(os.getcwd(), 'data'),
            'KNOWLEDGE_BASE_DIR': os.path.join(os.getcwd(), 'data', 'knowledge_base'),
            'EMBEDDINGS_DIR': os.path.join(os.getcwd(), 'embeddings'),
            
            # Configuration de logging
            'LOGGING_CONFIG': {
                'level': 'INFO',
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                'log_file': 'logs/rag_service.log'
            },
            
            # Fonctionnalités activées
            'FEATURES': {
                'vector_search': True,        # Recherche vectorielle si disponible
                'keyword_fallback': True,     # Fallback mots-clés
                'smart_chunking': True,       # Chunking intelligent par type
                'adaptive_threshold': True,   # Seuils adaptatifs
                'relevance_boost': True,      # Boost basé sur l'usage
                'context_highlighting': True, # Surlignage des correspondances
                'performance_metrics': True,  # Métriques détaillées
                'knowledge_base_migration': True, # Migration auto des anciennes versions
            },
            
            # Types de contenu supportés
            'CONTENT_TYPES': {
                'apex_code': {
                    'chunk_strategy': 'smart_code',
                    'priority_boost': 0.1,
                    'keywords': ['class', 'method', 'trigger', 'soql', 'dml']
                },
                'apex_knowledge': {
                    'chunk_strategy': 'documentation',
                    'priority_boost': 0.3,
                    'keywords': ['best_practice', 'security', 'performance']
                },
                'security_patterns': {
                    'chunk_strategy': 'documentation',
                    'priority_boost': 0.4,
                    'keywords': ['injection', 'sharing', 'permission', 'security']
                },
                'performance_optimization': {
                    'chunk_strategy': 'documentation', 
                    'priority_boost': 0.3,
                    'keywords': ['optimization', 'performance', 'limit', 'bulk']
                },
                'testing_best_practices': {
                    'chunk_strategy': 'documentation',
                    'priority_boost': 0.2,
                    'keywords': ['test', 'coverage', 'mock', 'assertion']
                }
            }
        }
    
    @staticmethod
    def get_fallback_config() -> Dict[str, Any]:
        """Configuration de fallback si les dépendances manquent"""
        
        base_config = RAGConfig.get_config()
        
        # Désactiver les fonctionnalités nécessitant des dépendances externes
        base_config['FEATURES']['vector_search'] = False
        base_config['RAG_CONFIG']['embedding_model'] = None
        
        return base_config
    
    @staticmethod
    def validate_dependencies() -> Dict[str, bool]:
        """Valide les dépendances et retourne leur état"""
        
        dependencies = {
            'numpy': False,
            'sentence_transformers': False,
            'faiss': False,
            'sklearn': False
        }
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            pass
        
        try:
            import sentence_transformers
            dependencies['sentence_transformers'] = True
        except ImportError:
            pass
        
        try:
            import faiss
            dependencies['faiss'] = True
        except ImportError:
            pass
        
        try:
            import sklearn
            dependencies['sklearn'] = True
        except ImportError:
            pass
        
        return dependencies
    
    @staticmethod
    def get_status_report() -> Dict[str, Any]:
        """Génère un rapport de statut du système RAG"""
        
        dependencies = RAGConfig.validate_dependencies()
        all_deps_available = all(dependencies.values())
        
        return {
            'dependencies': dependencies,
            'full_rag_available': all_deps_available,
            'fallback_mode': not all_deps_available,
            'recommended_actions': RAGConfig._get_recommended_actions(dependencies),
            'config_used': 'full' if all_deps_available else 'fallback'
        }
    
    @staticmethod
    def _get_recommended_actions(dependencies: Dict[str, bool]) -> List[str]:
        """Génère des recommandations basées sur les dépendances manquantes"""
        
        actions = []
        
        if not dependencies['numpy']:
            actions.append("Installer numpy: pip install numpy")
        
        if not dependencies['sentence_transformers']:
            actions.append("Installer sentence-transformers: pip install sentence-transformers")
        
        if not dependencies['faiss']:
            actions.append("Installer faiss-cpu: pip install faiss-cpu")
        
        if not dependencies['sklearn']:
            actions.append("Installer scikit-learn: pip install scikit-learn")
        
        if not actions:
            actions.append("Toutes les dépendances sont disponibles - RAG complet activé")
        else:
            actions.append("Mode dégradé activé - recherche par mots-clés uniquement")
        
        return actions


# Export de la configuration par défaut
DEFAULT_RAG_CONFIG = RAGConfig.get_config()
FALLBACK_RAG_CONFIG = RAGConfig.get_fallback_config()