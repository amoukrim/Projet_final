"""
Service RAG (Retrieval-Augmented Generation) pour ApexGuru
Fournit un contexte enrichi aux modèles LLM
"""

import os
import json
import pickle
import logging
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

# Imports pour embedding et recherche vectorielle
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    np = None

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    faiss = None

# RAG disponible seulement si tous les composants sont présents
EMBEDDING_AVAILABLE = NUMPY_AVAILABLE and SENTENCE_TRANSFORMERS_AVAILABLE and FAISS_AVAILABLE

if not EMBEDDING_AVAILABLE:
    logging.warning("RAG en mode dégradé - certaines dépendances manquantes (numpy, sentence-transformers, faiss-cpu)")

@dataclass
class Document:
    """Représentation d'un document dans la base de connaissances"""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[list] = None
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()

@dataclass
class SearchResult:
    """Résultat de recherche RAG"""
    document: Document
    score: float
    relevance: str  # high, medium, low

class RAGService:
    """Service de Retrieval-Augmented Generation pour ApexGuru"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("RAGService")
        
        # Configuration RAG
        self.rag_config = config.get('RAG_CONFIG', {})
        self.cache_dir = config.get('CACHE_DIR', os.path.join(os.getcwd(), 'cache'))
        
        # Paramètres de chunking
        self.chunk_size = self.rag_config.get('chunk_size', 1000)
        self.chunk_overlap = self.rag_config.get('chunk_overlap', 200)
        
        # Paramètres de recherche
        self.top_k = self.rag_config.get('top_k', 5)
        self.similarity_threshold = self.rag_config.get('similarity_threshold', 0.7)
        
        # Base de connaissances
        self.documents = {}
        self.index = None
        self.embedder = None
        
        # Métriques
        self.metrics = {
            'total_documents': 0,
            'total_chunks': 0,
            'searches_performed': 0,
            'cache_hits': 0,
            'last_updated': None
        }
        
        # Cache de recherche
        self.search_cache = {}
        self.cache_max_size = 100
        
        # Base de connaissances Apex
        self.apex_knowledge_base = self._load_apex_knowledge_base()
        
        # Initialisation
        self._initialize_rag_system()
    
    def _initialize_rag_system(self):
        """Initialise le système RAG"""
        
        if not EMBEDDING_AVAILABLE:
            self.logger.warning("RAG en mode dégradé - embeddings non disponibles")
            return
        
        try:
            # Chargement du modèle d'embedding optimisé
            if SentenceTransformer is not None and faiss is not None:
                model_name = self.rag_config.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2')
                self.logger.info(f"Chargement du modèle d'embedding: {model_name}")
                
                self.embedder = SentenceTransformer(model_name, device='cpu')  # CPU pour économiser GPU
                
                # Initialisation de l'index vectoriel
                embedding_dim = self.embedder.get_sentence_embedding_dimension()
                self.index = faiss.IndexFlatIP(embedding_dim)  # Inner Product pour similarité cosinus
                
                # Chargement de la base de connaissances existante
                self._load_knowledge_base()
                
                self.logger.info("Système RAG initialisé avec succès")
            else:
                self.logger.warning("Modules RAG non disponibles - mode dégradé activé")
        
        except Exception as e:
            self.logger.error(f"Erreur initialisation RAG: {e}")
    
    def _load_apex_knowledge_base(self) -> Dict[str, Any]:
        """Charge la base de connaissances Apex prédéfinie"""
        
        apex_kb = {
            'best_practices': {
                'sharing_classes': """
Les classes Apex doivent explicitement définir leur mode de partage:
- 'with sharing': Respecte les règles de partage utilisateur
- 'without sharing': Ignore les règles de partage (à utiliser avec précaution)  
- 'inherited sharing': Hérite du contexte appelant (Apex 40.0+)
""",
                'bulk_processing': """
Toujours traiter les données en lot pour éviter les limites gouverneur:
- Utiliser des collections (List, Set, Map) pour les opérations DML
- Éviter les DML dans les boucles
- Optimiser les requêtes SOQL avec des WHERE clauses efficaces
""",
                'exception_handling': """
Gestion appropriée des exceptions en Apex:
- Capturer des exceptions spécifiques plutôt que Exception générique
- Logger les erreurs pour le debugging
- Implémenter une stratégie de rollback si nécessaire
""",
                'test_coverage': """
Bonnes pratiques pour les tests Apex:
- Viser 75%+ de couverture de code
- Créer des données de test dans @testSetup
- Utiliser Test.startTest() et Test.stopTest()
- Tester les cas positifs et négatifs
- Utiliser System.runAs() pour tester différents profils
"""
            },
            'security_patterns': {
                'soql_injection': """
Prévention de l'injection SOQL:
- Utiliser String.escapeSingleQuotes() pour les entrées utilisateur
- Éviter la concaténation directe dans les requêtes dynamiques
- Utiliser des requêtes préparées quand possible
- Valider toutes les entrées utilisateur
""",
                'field_level_security': """
Respect de la sécurité au niveau champ:
- Vérifier les permissions avec Schema.sObjectType.Field.isAccessible()
- Utiliser 'with sharing' pour respecter les règles de partage
- Implémenter des contrôles de permission appropriés
""",
                'sensitive_data': """
Protection des données sensibles:
- Éviter les identifiants codés en dur
- Utiliser Custom Settings ou Named Credentials
- Chiffrer les données sensibles avec Crypto.encrypt()
- Masquer les données dans les logs
"""
            },
            'performance_patterns': {
                'query_optimization': """
Optimisation des requêtes SOQL:
- Utiliser des index avec WHERE clauses
- Limiter les champs dans SELECT
- Utiliser LIMIT pour contrôler le volume
- Éviter les requêtes dans les boucles
""",
                'governor_limits': """
Respect des limites gouverneur Salesforce:
- DML: 150 statements par transaction
- SOQL: 100 queries par transaction
- Heap: 6MB synchrone, 12MB asynchrone
- CPU: 10000ms synchrone, 60000ms asynchrone
""",
                'memory_management': """
Gestion efficace de la mémoire:
- Nullifier les variables volumineuses après usage
- Éviter les collections trop importantes
- Utiliser des requêtes itératives pour les gros volumes
- Optimiser les algorithmes pour réduire l'empreinte mémoire
"""
            }
        }
        
        return apex_kb
    
    def add_document(self, content: str, metadata: Dict[str, Any]) -> str:
        """Ajoute un document à la base de connaissances"""
        
        if not content.strip():
            self.logger.warning("Document vide ignoré")
            return ""
        
        # Génération d'un ID unique
        doc_id = hashlib.md5(f"{content[:100]}{datetime.now().isoformat()}".encode()).hexdigest()
        
        # Chunking du document
        chunks = self._chunk_document(content)
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk_{i}"
            
            # Création du document chunk
            document = Document(
                id=chunk_id,
                content=chunk,
                metadata={
                    **metadata,
                    'parent_doc_id': doc_id,
                    'chunk_index': i,
                    'total_chunks': len(chunks)
                }
            )
            
            # Génération de l'embedding si possible
            if EMBEDDING_AVAILABLE and self.embedder and np is not None:
                try:
                    embedding = self.embedder.encode(chunk, convert_to_tensor=False, normalize_embeddings=True)
                    document.embedding = np.array(embedding, dtype=np.float32).tolist()
                    
                    # Ajout à l'index vectoriel
                    if self.index is not None:
                        self.index.add(np.array(document.embedding, dtype=np.float32).reshape(1, -1))
                
                except Exception as e:
                    self.logger.warning(f"Erreur génération embedding pour {chunk_id}: {e}")
            
            # Stockage du document
            self.documents[chunk_id] = document
        
        # Mise à jour des métriques
        self.metrics['total_documents'] += 1
        self.metrics['total_chunks'] += len(chunks)
        self.metrics['last_updated'] = datetime.now()
        
        self.logger.info(f"Document {doc_id} ajouté ({len(chunks)} chunks)")
        
        return doc_id
    
    def _chunk_document(self, content: str) -> List[str]:
        """Découpe un document en chunks avec chevauchement"""
        
        if len(content) <= self.chunk_size:
            return [content]
        
        chunks = []
        start = 0
        
        while start < len(content):
            end = start + self.chunk_size
            
            # Essayer de couper à un séparateur naturel
            if end < len(content):
                # Recherche du dernier retour à la ligne dans la zone de chevauchement
                overlap_start = max(start, end - self.chunk_overlap)
                newline_pos = content.rfind('\n', overlap_start, end)
                
                if newline_pos > start:
                    end = newline_pos + 1
            
            chunk = content[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Calcul du prochain start avec chevauchement
            start = end - self.chunk_overlap
            
            if start >= len(content):
                break
        
        return chunks
    
    def search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Recherche des documents pertinents pour une requête"""
        
        # Vérification du cache
        cache_key = f"{hash(query)}_{hash(json.dumps(filters or {}, sort_keys=True))}"
        
        if cache_key in self.search_cache:
            self.metrics['cache_hits'] += 1
            return self.search_cache[cache_key]
        
        results = []
        
        if EMBEDDING_AVAILABLE and self.embedder and self.index is not None and self.index.ntotal > 0:
            # Recherche vectorielle
            results = self._vector_search(query, filters)
        else:
            # Recherche par mots-clés (fallback)
            results = self._keyword_search(query, filters)
        
        # Mise en cache des résultats
        if len(self.search_cache) >= self.cache_max_size:
            # Supprimer l'entrée la plus ancienne
            oldest_key = next(iter(self.search_cache))
            del self.search_cache[oldest_key]
        
        self.search_cache[cache_key] = results
        self.metrics['searches_performed'] += 1
        
        return results
    
    def _vector_search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Recherche vectorielle avec embeddings"""
        
        try:
            # Génération de l'embedding de la requête
            if self.embedder is not None and np is not None:
                query_embedding = self.embedder.encode(query, convert_to_tensor=False, normalize_embeddings=True)
                query_vector = np.array(query_embedding, dtype=np.float32).reshape(1, -1)
            else:
                return self._keyword_search(query, filters)
            
            # Recherche dans l'index
            scores, indices = self.index.search(query_vector, min(self.top_k * 2, self.index.ntotal))
            
            results = []
            processed_docs = set()  # Pour éviter les doublons
            
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:  # Pas de résultat
                    continue
                
                # Récupération du document (l'index correspond à l'ordre d'ajout)
                doc_keys = list(self.documents.keys())
                if idx < len(doc_keys):
                    doc_key = doc_keys[idx]
                    document = self.documents[doc_key]
                    
                    # Application des filtres
                    if filters and not self._matches_filters(document, filters):
                        continue
                    
                    # Éviter les doublons de documents parents
                    parent_id = document.metadata.get('parent_doc_id', document.id)
                    if parent_id in processed_docs:
                        continue
                    processed_docs.add(parent_id)
                    
                    # Seuil de pertinence
                    if score >= self.similarity_threshold:
                        relevance = self._calculate_relevance(score)
                        
                        results.append(SearchResult(
                            document=document,
                            score=float(score),
                            relevance=relevance
                        ))
            
            # Tri par score décroissant
            results.sort(key=lambda x: x.score, reverse=True)
            
            return results[:self.top_k]
        
        except Exception as e:
            self.logger.error(f"Erreur recherche vectorielle: {e}")
            return self._keyword_search(query, filters)
    
    def _keyword_search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Recherche par mots-clés (fallback)"""
        
        query_words = set(query.lower().split())
        results = []
        
        for doc_id, document in self.documents.items():
            # Application des filtres
            if filters and not self._matches_filters(document, filters):
                continue
            
            # Calcul de score simple basé sur la présence de mots-clés
            content_words = set(document.content.lower().split())
            matching_words = query_words.intersection(content_words)
            
            if matching_words:
                score = len(matching_words) / len(query_words)
                
                if score >= 0.3:  # Seuil minimum pour recherche par mots-clés
                    relevance = self._calculate_relevance(score)
                    
                    results.append(SearchResult(
                        document=document,
                        score=score,
                        relevance=relevance
                    ))
        
        # Tri par score décroissant
        results.sort(key=lambda x: x.score, reverse=True)
        
        return results[:self.top_k]
    
    def _matches_filters(self, document: Document, filters: Dict[str, Any]) -> bool:
        """Vérifie si un document correspond aux filtres"""
        
        for filter_key, filter_value in filters.items():
            doc_value = document.metadata.get(filter_key)
            
            if isinstance(filter_value, list):
                if doc_value not in filter_value:
                    return False
            elif doc_value != filter_value:
                return False
        
        return True
    
    def _calculate_relevance(self, score: float) -> str:
        """Calcule le niveau de pertinence basé sur le score"""
        
        if score >= 0.8:
            return 'high'
        elif score >= 0.6:
            return 'medium'
        else:
            return 'low'
    
    def get_context_for_query(self, query: str, context_type: str = 'general') -> str:
        """Récupère le contexte pertinent pour une requête"""
        
        # Recherche dans la base de connaissances
        search_results = self.search(query, {'type': context_type})
        
        # Recherche dans la KB Apex prédéfinie
        apex_context = self._search_apex_knowledge_base(query)
        
        # Construction du contexte
        context_parts = []
        
        if apex_context:
            context_parts.append("=== CONNAISSANCES APEX ===")
            context_parts.append(apex_context)
            context_parts.append("")
        
        if search_results:
            context_parts.append("=== DOCUMENTS PERTINENTS ===")
            
            for result in search_results:
                context_parts.append(f"[Pertinence: {result.relevance.upper()}]")
                context_parts.append(result.document.content)
                context_parts.append("")
        
        return "\n".join(context_parts) if context_parts else "Aucun contexte spécifique trouvé."
    
    def _search_apex_knowledge_base(self, query: str) -> str:
        """Recherche dans la base de connaissances Apex prédéfinie"""
        
        query_lower = query.lower()
        relevant_content = []
        
        # Recherche par mots-clés dans différentes catégories
        for category, knowledge_items in self.apex_knowledge_base.items():
            for topic, content in knowledge_items.items():
                # Recherche de correspondances
                if (any(keyword in query_lower for keyword in [topic, category]) or
                    any(keyword in content.lower() for keyword in query_lower.split()[:3])):
                    
                    relevant_content.append(f"**{topic.replace('_', ' ').title()}:**")
                    relevant_content.append(content.strip())
                    relevant_content.append("")
        
        return "\n".join(relevant_content) if relevant_content else ""
    
    def add_apex_file_analysis(self, file_path: str, analysis_results: Dict[str, Any]):
        """Ajoute l'analyse d'un fichier Apex à la base de connaissances"""
        
        # Contenu du document
        content_parts = []
        content_parts.append(f"Fichier: {file_path}")
        content_parts.append(f"Type: {analysis_results.get('file_type', 'unknown')}")
        
        # Métriques
        metrics = analysis_results.get('metrics', {})
        if metrics:
            content_parts.append(f"Métriques:")
            content_parts.append(f"- Lignes de code: {metrics.get('code_lines', 0)}")
            content_parts.append(f"- Complexité: {metrics.get('complexity', 0)}")
            content_parts.append(f"- Méthodes: {metrics.get('method_count', 0)}")
        
        # Problèmes identifiés
        security_analysis = analysis_results.get('security_analysis', {})
        if security_analysis.get('soql_injection_risks'):
            content_parts.append("PROBLÈMES DE SÉCURITÉ:")
            content_parts.append("- Risques d'injection SOQL détectés")
        
        if security_analysis.get('hardcoded_credentials'):
            content_parts.append("- Identifiants codés en dur trouvés")
        
        # Éléments du code
        elements = analysis_results.get('elements', [])
        if elements:
            content_parts.append("ÉLÉMENTS:")
            for element in elements[:5]:  # Limiter pour éviter des documents trop longs
                content_parts.append(f"- {element.element_type.value}: {element.name}")
        
        content = "\n".join(content_parts)
        
        # Métadonnées
        metadata = {
            'type': 'apex_analysis',
            'file_type': analysis_results.get('file_type', 'unknown'),
            'file_path': file_path,
            'has_security_issues': bool(security_analysis.get('soql_injection_risks') or security_analysis.get('hardcoded_credentials')),
            'complexity': metrics.get('complexity', 0)
        }
        
        return self.add_document(content, metadata)
    
    def get_recommendations_for_issue(self, issue_type: str, context: str = "") -> List[str]:
        """Récupère des recommandations pour un type de problème"""
        
        recommendations = []
        
        # Recherche contextuelle
        query = f"{issue_type} {context}"
        search_results = self.search(query, {'type': 'recommendation'})
        
        for result in search_results:
            if result.relevance in ['high', 'medium']:
                recommendations.append(result.document.content)
        
        # Recommandations par défaut basées sur le type
        default_recommendations = {
            'soql_injection': [
                "Utiliser String.escapeSingleQuotes() pour toutes les entrées utilisateur",
                "Éviter la concaténation directe dans les requêtes SOQL dynamiques",
                "Implémenter une validation stricte des paramètres d'entrée"
            ],
            'sharing_violation': [
                "Ajouter explicitement 'with sharing' ou 'without sharing' à la classe",
                "Vérifier les permissions utilisateur avec Schema checks",
                "Documenter la raison du choix de partage"
            ],
            'performance_issue': [
                "Éviter les opérations DML dans les boucles",
                "Optimiser les requêtes SOQL avec des WHERE clauses efficaces",
                "Utiliser des collections pour le traitement en lot"
            ],
            'test_coverage': [
                "Créer des tests pour toutes les méthodes publiques",
                "Utiliser @testSetup pour la préparation des données",
                "Implémenter des tests négatifs pour la gestion d'erreurs"
            ]
        }
        
        # Ajout des recommandations par défaut si pas assez de résultats
        if len(recommendations) < 3:
            default_recs = default_recommendations.get(issue_type, [])
            recommendations.extend(default_recs)
        
        return recommendations[:5]  # Maximum 5 recommandations
    
    def _save_knowledge_base(self):
        """Sauvegarde la base de connaissances"""
        
        try:
            kb_path = os.path.join(self.cache_dir, 'rag_knowledge_base.pkl')
            os.makedirs(os.path.dirname(kb_path), exist_ok=True)
            
            # Données à sauvegarder (sans les embeddings pour économiser l'espace)
            save_data = {
                'documents': {doc_id: {
                    'id': doc.id,
                    'content': doc.content,
                    'metadata': doc.metadata,
                    'created_at': doc.created_at
                } for doc_id, doc in self.documents.items()},
                'metrics': self.metrics,
                'config': self.rag_config
            }
            
            with open(kb_path, 'wb') as f:
                pickle.dump(save_data, f)
            
            self.logger.info(f"Base de connaissances sauvegardée: {kb_path}")
        
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde base de connaissances: {e}")
    
    def _load_knowledge_base(self):
        """Charge la base de connaissances existante"""
        
        try:
            kb_path = os.path.join(self.cache_dir, 'rag_knowledge_base.pkl')
            
            if not os.path.exists(kb_path):
                self.logger.info("Aucune base de connaissances existante trouvée")
                return
            
            with open(kb_path, 'rb') as f:
                save_data = pickle.load(f)
            
            # Restauration des documents
            for doc_id, doc_data in save_data.get('documents', {}).items():
                document = Document(
                    id=doc_data['id'],
                    content=doc_data['content'],
                    metadata=doc_data['metadata'],
                    created_at=doc_data.get('created_at', datetime.now())
                )
                
                # Régénération de l'embedding si possible
                if EMBEDDING_AVAILABLE and self.embedder:
                    try:
                        embedding = self.embedder.encode(document.content, convert_to_tensor=False, normalize_embeddings=True)
                        if NUMPY_AVAILABLE:
                            document.embedding = np.array(embedding, dtype=np.float32)
                        else:
                            document.embedding = list(embedding)
                        if NUMPY_AVAILABLE and self.index is not None:
                            self.index.add(document.embedding.reshape(1, -1))
                    except Exception as e:
                        self.logger.warning(f"Erreur régénération embedding pour {doc_id}: {e}")
                
                self.documents[doc_id] = document
            
            # Restauration des métriques
            self.metrics.update(save_data.get('metrics', {}))
            
            self.logger.info(f"Base de connaissances chargée: {len(self.documents)} documents")
        
        except Exception as e:
            self.logger.error(f"Erreur chargement base de connaissances: {e}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Retourne les métriques du système RAG"""
        
        return {
            **self.metrics,
            'embedding_available': EMBEDDING_AVAILABLE,
            'index_size': self.index.ntotal if self.index else 0,
            'cache_size': len(self.search_cache),
            'knowledge_base_categories': len(self.apex_knowledge_base)
        }
    
    def evaluate_search_quality(self, query: str, expected_topics: List[str]) -> Dict[str, float]:
        """Évalue la qualité de recherche pour des métriques"""
        
        results = self.search(query)
        
        if not results:
            return {'precision': 0.0, 'recall': 0.0, 'f1_score': 0.0}
        
        # Calcul approximatif de la pertinence
        relevant_results = [r for r in results if r.relevance in ['high', 'medium']]
        
        precision = len(relevant_results) / len(results) if results else 0.0
        recall = min(1.0, len(relevant_results) / max(1, len(expected_topics)))
        
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {
            'precision': precision,
            'recall': recall,
            'f1_score': f1_score
        }
    
    def clear_cache(self):
        """Vide le cache de recherche"""
        self.search_cache.clear()
        self.logger.info("Cache RAG vidé")
    
    def __del__(self):
        """Nettoyage à la destruction"""
        try:
            # Sauvegarde finale
            if self.documents:
                self._save_knowledge_base()
        except Exception:
            pass  # Ignorer les erreurs de nettoyage
