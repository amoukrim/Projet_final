"""
Intégration du système RAG amélioré dans ApexGuru
Gère l'initialisation, la configuration et l'intégration avec les agents
"""

import logging
import json
import os
import time
from typing import Dict, Any, List, Optional
from datetime import datetime

# Import conditionnel du service RAG amélioré
try:
    from .enhanced_rag_service import EnhancedRAGService, create_rag_service
    ENHANCED_RAG_AVAILABLE = True
except ImportError:
    try:
        from .rag_service import RAGService
        ENHANCED_RAG_AVAILABLE = False
    except ImportError:
        RAGService = None
        ENHANCED_RAG_AVAILABLE = False

from config.rag_config import RAGConfig
from .apex_rag_metrics import get_apex_metrics_collector

class RAGIntegration:
    """Gestionnaire d'intégration RAG pour ApexGuru"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("RAGIntegration")
        
        # Configuration RAG
        self.rag_config = RAGConfig.get_config()
        
        # Service RAG
        self.rag_service = None
        self.is_initialized = False
        self.initialization_error = None
        
        # Métriques d'intégration
        self.integration_metrics = {
            'initialization_time': None,
            'service_type': None,
            'knowledge_base_loaded': False,
            'documents_added': 0,
            'searches_performed': 0,
            'context_generations': 0,
            'last_activity': None
        }
        
        # Collecteur de métriques spécialisées Apex
        self.apex_metrics = get_apex_metrics_collector()
        
        # Initialisation
        self._initialize_rag_service()
    
    def _initialize_rag_service(self):
        """Initialise le service RAG approprié"""
        
        start_time = datetime.now()
        
        try:
            if ENHANCED_RAG_AVAILABLE:
                self.logger.info("Initialisation du service RAG amélioré...")
                self.rag_service = create_rag_service(self.rag_config)
                self.integration_metrics['service_type'] = 'enhanced'
            elif RAGService is not None:
                self.logger.info("Initialisation du service RAG de base...")
                self.rag_service = RAGService(self.rag_config)
                self.integration_metrics['service_type'] = 'basic'
            else:
                raise ImportError("Aucun service RAG disponible")
            
            # Chargement de la base de connaissances prédéfinie
            self._load_predefined_knowledge_base()
            
            self.is_initialized = True
            self.integration_metrics['initialization_time'] = (datetime.now() - start_time).total_seconds()
            self.integration_metrics['knowledge_base_loaded'] = True
            
            self.logger.info(f"Service RAG initialisé avec succès ({self.integration_metrics['service_type']})")
        
        except Exception as e:
            self.initialization_error = str(e)
            self.logger.error(f"Erreur initialisation RAG: {e}")
            self._initialize_fallback_service()
    
    def _initialize_fallback_service(self):
        """Initialise un service de fallback minimal"""
        
        self.logger.warning("Initialisation du service RAG en mode fallback")
        
        # Service de fallback minimal
        self.rag_service = FallbackRAGService()
        self.integration_metrics['service_type'] = 'fallback'
        self.is_initialized = True
    
    def _load_predefined_knowledge_base(self):
        """Charge la base de connaissances prédéfinie"""
        
        try:
            # Chargement du fichier de base de connaissances JSON
            kb_file = os.path.join('data', 'apex_knowledge_base.json')
            
            if os.path.exists(kb_file):
                with open(kb_file, 'r', encoding='utf-8') as f:
                    knowledge_data = json.load(f)
                
                # Ajout des documents à la base de connaissances
                for doc_key, doc_data in knowledge_data.items():
                    content = doc_data['content']
                    metadata = doc_data['metadata']
                    metadata['source'] = 'predefined'
                    metadata['doc_key'] = doc_key
                    
                    doc_id = self.rag_service.add_document(content, metadata)
                    if doc_id:
                        self.integration_metrics['documents_added'] += 1
                
                self.logger.info(f"Base de connaissances prédéfinie chargée: {self.integration_metrics['documents_added']} documents")
            else:
                self.logger.warning(f"Fichier de base de connaissances non trouvé: {kb_file}")
        
        except Exception as e:
            self.logger.error(f"Erreur chargement base de connaissances prédéfinie: {e}")
    
    def add_apex_analysis_to_knowledge_base(self, file_path: str, analysis_results: Dict[str, Any]) -> bool:
        """Ajoute une analyse de fichier Apex à la base de connaissances"""
        
        if not self.is_initialized or not self.rag_service:
            return False
        
        try:
            if hasattr(self.rag_service, 'add_apex_file_analysis'):
                doc_id = self.rag_service.add_apex_file_analysis(file_path, analysis_results)
            else:
                # Fallback pour service basique
                content = self._format_analysis_for_basic_service(file_path, analysis_results)
                metadata = {
                    'type': 'apex_analysis',
                    'file_path': file_path,
                    'source': 'analysis'
                }
                doc_id = self.rag_service.add_document(content, metadata)
            
            if doc_id:
                self.integration_metrics['documents_added'] += 1
                self.integration_metrics['last_activity'] = datetime.now()
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur ajout analyse à la base de connaissances: {e}")
        
        return False
    
    def _format_analysis_for_basic_service(self, file_path: str, analysis_results: Dict[str, Any]) -> str:
        """Formate une analyse pour le service de base"""
        
        content_parts = [
            f"Analyse de fichier: {file_path}",
            f"Type: {analysis_results.get('file_type', 'unknown')}",
            f"Analysé le: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ]
        
        # Métriques
        metrics = analysis_results.get('metrics', {})
        if metrics:
            content_parts.append("Métriques:")
            content_parts.append(f"- Lignes: {metrics.get('code_lines', 0)}")
            content_parts.append(f"- Complexité: {metrics.get('complexity', 0)}")
        
        # Problèmes de sécurité
        security = analysis_results.get('security_analysis', {})
        if security.get('soql_injection_risks'):
            content_parts.append("⚠️ Risques d'injection SOQL détectés")
        
        return "\n".join(content_parts)
    
    def get_enhanced_context_for_analysis(self, code_content: str, file_type: str = 'apex') -> str:
        """Récupère un contexte enrichi pour l'analyse de code"""
        
        if not self.is_initialized or not self.rag_service:
            return "Contexte RAG non disponible"
        
        start_time = time.time()
        context_generated = False
        
        try:
            # Construction de la requête contextuelle
            query_parts = []
            detected_issues = []
            
            if 'class' in code_content.lower():
                query_parts.append("classe apex bonnes pratiques")
            if 'trigger' in code_content.lower():
                query_parts.append("trigger apex sécurité")
            if 'soql' in code_content.lower() or 'select' in code_content.lower():
                query_parts.append("soql injection sécurité")
                detected_issues.append('soql_injection')
            if 'dml' in code_content.lower() or 'insert' in code_content.lower() or 'update' in code_content.lower():
                query_parts.append("dml bulk performance")
                detected_issues.append('performance_issue')
            if 'sharing' in code_content.lower():
                detected_issues.append('sharing_violation')
            if 'test' in code_content.lower() or '@istest' in code_content.lower():
                detected_issues.append('test_coverage')
            
            query = " ".join(query_parts) if query_parts else f"{file_type} best practices security"
            
            # Récupération du contexte
            if hasattr(self.rag_service, 'get_context_for_query'):
                context = self.rag_service.get_context_for_query(query, 'apex_knowledge', 1500)
                context_generated = True
            else:
                # Fallback pour service basique
                results = self.rag_service.search(query)
                context_parts = [result.document.content[:300] for result in results[:3]]
                context = "\n\n".join(context_parts)
                context_generated = bool(context_parts)
            
            # Enregistrement des métriques spécialisées
            analysis_time = time.time() - start_time
            self.apex_metrics.record_code_analysis_enhanced(
                file_path=f"analysis_{int(time.time())}", 
                analysis_time=analysis_time, 
                context_generated=context_generated
            )
            
            # Enregistrement des issues détectées
            for issue_type in detected_issues:
                confidence = 'high' if len(context) > 500 else 'medium'
                self.apex_metrics.record_issue_context_generation(issue_type, confidence, len(context))
            
            self.integration_metrics['context_generations'] += 1
            self.integration_metrics['last_activity'] = datetime.now()
            
            return context
        
        except Exception as e:
            # Enregistrement de l'échec
            analysis_time = time.time() - start_time
            self.apex_metrics.record_code_analysis_enhanced(
                file_path=f"failed_analysis_{int(time.time())}", 
                analysis_time=analysis_time, 
                context_generated=False
            )
            
            self.logger.error(f"Erreur génération contexte: {e}")
            return "Erreur lors de la génération du contexte RAG"
    
    def get_recommendations_for_issue(self, issue_type: str, context: str = "", severity: str = "medium") -> List[str]:
        """Récupère des recommandations pour un problème spécifique"""
        
        if not self.is_initialized or not self.rag_service:
            return [f"Recommandations pour {issue_type} non disponibles (RAG non initialisé)"]
        
        try:
            if hasattr(self.rag_service, 'get_recommendations_for_issue'):
                recommendations = self.rag_service.get_recommendations_for_issue(issue_type, context, severity)
            else:
                # Fallback pour service basique
                query = f"{issue_type} {context} recommendations solutions"
                results = self.rag_service.search(query)
                recommendations = [result.document.content[:200] for result in results[:3]]
            
            # Enregistrement des métriques de recommandations
            self.apex_metrics.record_recommendations_generated(
                issue_type=issue_type,
                severity=severity,
                recommendations=recommendations,
                applied_count=0  # À mettre à jour quand on connaît les corrections appliquées
            )
            
            self.integration_metrics['searches_performed'] += 1
            self.integration_metrics['last_activity'] = datetime.now()
            
            return recommendations
        
        except Exception as e:
            self.logger.error(f"Erreur récupération recommandations: {e}")
            return [f"Erreur lors de la récupération des recommandations pour {issue_type}"]
    
    def search_knowledge_base(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Recherche dans la base de connaissances"""
        
        if not self.is_initialized or not self.rag_service:
            return []
        
        try:
            results = self.rag_service.search(query, filters)
            
            # Formatage des résultats pour l'API
            formatted_results = []
            for result in results:
                formatted_result = {
                    'id': result.document.id,
                    'content': result.document.content[:500],  # Troncature pour l'API
                    'score': result.score,
                    'relevance': result.relevance,
                    'metadata': result.document.metadata,
                }
                
                # Ajout des informations spécifiques au service amélioré
                if hasattr(result, 'match_type'):
                    formatted_result['match_type'] = result.match_type
                if hasattr(result, 'highlighted_content'):
                    formatted_result['highlighted_content'] = result.highlighted_content
                
                formatted_results.append(formatted_result)
            
            self.integration_metrics['searches_performed'] += 1
            self.integration_metrics['last_activity'] = datetime.now()
            
            return formatted_results
        
        except Exception as e:
            self.logger.error(f"Erreur recherche base de connaissances: {e}")
            return []
    
    def get_rag_metrics(self) -> Dict[str, Any]:
        """Récupère les métriques complètes du système RAG"""
        
        metrics = {
            'integration_metrics': self.integration_metrics,
            'initialization_status': {
                'is_initialized': self.is_initialized,
                'service_type': self.integration_metrics['service_type'],
                'initialization_error': self.initialization_error
            },
            'rag_service_metrics': {},
            'apex_specific_metrics': {},
            'quality_metrics': {},
            'business_impact_metrics': {}
        }
        
        if self.is_initialized and self.rag_service:
            try:
                # Métriques du service RAG de base
                if hasattr(self.rag_service, 'get_enhanced_metrics'):
                    metrics['rag_service_metrics'] = self.rag_service.get_enhanced_metrics()
                elif hasattr(self.rag_service, 'get_metrics'):
                    metrics['rag_service_metrics'] = self.rag_service.get_metrics()
                
                # Métriques spécialisées ApexGuru
                metrics['apex_specific_metrics'] = self.apex_metrics.get_apex_specific_metrics()
                metrics['quality_metrics'] = self.apex_metrics.get_quality_metrics()
                metrics['business_impact_metrics'] = self.apex_metrics.get_business_impact_metrics()
                
            except Exception as e:
                self.logger.error(f"Erreur récupération métriques RAG: {e}")
        
        return metrics
    
    def optimize_performance(self):
        """Optimise les performances du système RAG"""
        
        if self.is_initialized and self.rag_service:
            try:
                if hasattr(self.rag_service, 'optimize_performance'):
                    self.rag_service.optimize_performance()
                    self.logger.info("Optimisation des performances RAG effectuée")
            except Exception as e:
                self.logger.error(f"Erreur optimisation performances RAG: {e}")
    
    def clear_cache(self):
        """Vide les caches du système RAG"""
        
        if self.is_initialized and self.rag_service:
            try:
                if hasattr(self.rag_service, 'clear_cache'):
                    self.rag_service.clear_cache()
                    self.logger.info("Caches RAG vidés")
            except Exception as e:
                self.logger.error(f"Erreur vidage caches RAG: {e}")


class FallbackRAGService:
    """Service RAG de fallback minimal sans dépendances externes"""
    
    def __init__(self):
        self.documents = {}
        self.search_count = 0
    
    def add_document(self, content: str, metadata: Dict[str, Any]) -> str:
        """Ajoute un document (version fallback)"""
        doc_id = f"fallback_{len(self.documents)}"
        self.documents[doc_id] = {
            'content': content,
            'metadata': metadata
        }
        return doc_id
    
    def search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[Any]:
        """Recherche simple par mots-clés (version fallback)"""
        from collections import namedtuple
        
        SearchResult = namedtuple('SearchResult', ['document', 'score', 'relevance'])
        Document = namedtuple('Document', ['id', 'content', 'metadata'])
        
        query_words = set(query.lower().split())
        results = []
        
        for doc_id, doc_data in self.documents.items():
            content_words = set(doc_data['content'].lower().split())
            matching_words = query_words.intersection(content_words)
            
            if matching_words:
                score = len(matching_words) / len(query_words)
                relevance = 'high' if score > 0.7 else 'medium' if score > 0.4 else 'low'
                
                document = Document(doc_id, doc_data['content'], doc_data['metadata'])
                results.append(SearchResult(document, score, relevance))
        
        self.search_count += 1
        return sorted(results, key=lambda x: x.score, reverse=True)[:5]
    
    def get_metrics(self) -> Dict[str, Any]:
        """Métriques basiques (version fallback)"""
        return {
            'total_documents': len(self.documents),
            'searches_performed': self.search_count,
            'service_type': 'fallback'
        }


# Instance globale d'intégration RAG
_rag_integration_instance = None

def get_rag_integration(config: Optional[Dict[str, Any]] = None) -> RAGIntegration:
    """Récupère l'instance d'intégration RAG (singleton)"""
    global _rag_integration_instance
    
    if _rag_integration_instance is None:
        if config is None:
            config = RAGConfig.get_config()
        _rag_integration_instance = RAGIntegration(config)
    
    return _rag_integration_instance

def reset_rag_integration():
    """Reset l'instance RAG (utile pour les tests)"""
    global _rag_integration_instance
    _rag_integration_instance = None