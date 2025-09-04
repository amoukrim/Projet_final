"""
Service RAG Amélioré (Retrieval-Augmented Generation) pour ApexGuru
Version optimisée avec performances améliorées et gestion intelligente des connaissances
"""

import os
import json
import pickle
import logging
import hashlib
import threading
import time
from typing import Dict, Any, List, Optional, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict
import re
import builtins  # Pour assurer l'accès à open()

# Imports optionnels pour embedding et recherche vectorielle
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

# RAG complet disponible seulement si tous les composants sont présents
EMBEDDING_AVAILABLE = NUMPY_AVAILABLE and SENTENCE_TRANSFORMERS_AVAILABLE and FAISS_AVAILABLE

if not EMBEDDING_AVAILABLE:
    logging.warning("RAG en mode dégradé - certaines dépendances manquantes")

@dataclass
class Document:
    """Représentation optimisée d'un document dans la base de connaissances"""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None
    created_at: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    last_accessed: datetime = field(default_factory=datetime.now)
    relevance_boost: float = 1.0  # Boost de pertinence basé sur l'usage

@dataclass
class SearchResult:
    """Résultat de recherche RAG avec métriques étendues"""
    document: Document
    score: float
    relevance: str  # high, medium, low
    match_type: str  # vector, keyword, semantic
    highlighted_content: str = ""

@dataclass
class RAGMetrics:
    """Métriques détaillées du système RAG"""
    # Métriques de base
    total_documents: int = 0
    total_chunks: int = 0
    searches_performed: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    vector_searches: int = 0
    keyword_searches: int = 0
    semantic_searches: int = 0
    
    # Métriques de performance
    avg_search_time: float = 0.0
    min_search_time: float = float('inf')
    max_search_time: float = 0.0
    total_search_time: float = 0.0
    avg_similarity_score: float = 0.0
    
    # Métriques de qualité
    avg_results_per_search: float = 0.0
    high_relevance_results: int = 0
    medium_relevance_results: int = 0
    low_relevance_results: int = 0
    
    # Métriques mémoire et stockage
    memory_usage_mb: float = 0.0
    index_size_mb: float = 0.0
    cache_size_mb: float = 0.0
    
    # Métriques temporelles
    last_updated: Optional[datetime] = None
    last_search: Optional[datetime] = None
    uptime_seconds: float = 0.0
    
    # Métriques de contenu
    knowledge_categories: int = 0
    custom_rules_count: int = 0
    apex_patterns_count: int = 0
    security_rules_count: int = 0
    
    # Métriques d'utilisation
    most_searched_topics: Dict[str, int] = field(default_factory=dict)
    search_frequency_per_hour: List[int] = field(default_factory=lambda: [0] * 24)
    
    # Métriques d'efficacité
    cache_hit_rate: float = 0.0
    vector_search_efficiency: float = 0.0
    embedding_generation_time: float = 0.0

class EnhancedRAGService:
    """Service RAG amélioré avec optimisations et fonctionnalités étendues"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("EnhancedRAGService")
        
        # Configuration RAG
        self.rag_config = config.get('RAG_CONFIG', {})
        self.cache_dir = config.get('CACHE_DIR', os.path.join(os.getcwd(), 'cache'))
        
        # Paramètres de chunking optimisés
        self.chunk_size = self.rag_config.get('chunk_size', 1200)  # Augmenté pour plus de contexte
        self.chunk_overlap = self.rag_config.get('chunk_overlap', 300)  # Augmenté pour continuité
        
        # Paramètres de recherche améliorés
        self.top_k = self.rag_config.get('top_k', 8)  # Plus de résultats
        self.similarity_threshold = self.rag_config.get('similarity_threshold', 0.65)  # Seuil ajusté
        
        # Base de connaissances avec index
        self.documents: Dict[str, Document] = {}
        self.document_index: Dict[str, Set[str]] = defaultdict(set)  # Index par mots-clés
        self.category_index: Dict[str, Set[str]] = defaultdict(set)  # Index par catégorie
        
        # Composants vectoriels
        self.vector_index = None
        self.embedder = None
        self.embedding_dimension = 0
        
        # Métriques étendues
        self.metrics = RAGMetrics()
        self.metrics_history: List[Dict[str, Any]] = []
        self.start_time = datetime.now()
        
        # Collecte de métriques en temps réel
        self.search_times: List[float] = []
        self.similarity_scores: List[float] = []
        self.results_counts: List[int] = []
        
        # Cache multi-niveaux
        self.search_cache: Dict[str, Tuple[List[SearchResult], datetime]] = {}
        self.embedding_cache: Dict[str, List[float]] = {}
        self.cache_max_size = 200
        self.cache_ttl = timedelta(hours=1)
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Base de connaissances Apex étendue
        self.apex_knowledge_base = self._load_extended_apex_knowledge_base()
        
        # Initialisation
        self._initialize_enhanced_rag_system()
        
        # Mise à jour initiale des métriques
        self._update_metrics_snapshot()
    
    def _initialize_enhanced_rag_system(self):
        """Initialise le système RAG amélioré"""
        
        with self.lock:
            if not EMBEDDING_AVAILABLE:
                self.logger.warning("RAG en mode dégradé - embeddings non disponibles")
                self._initialize_keyword_index()
                return
            
            try:
                # Chargement du modèle d'embedding optimisé pour le code
                model_name = self.rag_config.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2')
                self.logger.info(f"Chargement du modèle d'embedding: {model_name}")
                
                if SentenceTransformer is not None and faiss is not None:
                    self.embedder = SentenceTransformer(model_name, device='cpu')
                    
                    # Configuration optimisée pour le code source
                    self.embedder.max_seq_length = 512  # Optimisé pour snippets de code
                    
                    # Initialisation de l'index vectoriel optimisé
                    self.embedding_dimension = self.embedder.get_sentence_embedding_dimension()
                    
                    # Index IVF pour de meilleures performances sur de gros volumes
                    if self.embedding_dimension > 0:
                        nlist = min(100, max(10, int(np.sqrt(1000))))  # Adaptive based on expected volume
                        quantizer = faiss.IndexFlatIP(self.embedding_dimension)
                        self.vector_index = faiss.IndexIVFFlat(quantizer, self.embedding_dimension, nlist)
                        
                        # Pré-entraîner l'index avec des données aléatoires pour éviter les erreurs
                        if hasattr(self.vector_index, 'is_trained') and not self.vector_index.is_trained:
                            min_training_samples = max(nlist, 100)
                            training_data = np.random.random((min_training_samples, self.embedding_dimension)).astype('float32')
                            self.vector_index.train(training_data)
                            self.logger.info(f"Index vectoriel pré-entraîné avec {min_training_samples} échantillons")
                    
                    # Chargement de la base de connaissances existante
                    self._load_knowledge_base()
                    
                    # Pré-population avec la base de connaissances Apex
                    self._populate_apex_knowledge()
                    
                    self.logger.info("Système RAG amélioré initialisé avec succès")
                else:
                    self._initialize_keyword_index()
            
            except Exception as e:
                self.logger.error(f"Erreur initialisation RAG amélioré: {e}")
                self._initialize_keyword_index()
    
    def _initialize_keyword_index(self):
        """Initialise l'index de mots-clés pour le mode dégradé"""
        self.logger.info("Initialisation du mode recherche par mots-clés")
        self._populate_apex_knowledge()
    
    def _load_extended_apex_knowledge_base(self) -> Dict[str, Any]:
        """Charge une base de connaissances Apex étendue et optimisée"""
        
        return {
            'security_patterns': {
                'soql_injection_prevention': """
Prévention complète de l'injection SOQL:
1. Utiliser String.escapeSingleQuotes() pour toutes les entrées utilisateur
2. Éviter la concaténation directe: String query = 'SELECT Id FROM Account WHERE Name = \\'' + userInput + '\\'';
3. Utiliser des requêtes préparées avec binding variables
4. Valider les entrées avec des patterns regex stricts
5. Implémenter une liste blanche pour les champs dynamiques
6. Logger toutes les tentatives d'injection détectées

Exemple sécurisé:
String safeQuery = 'SELECT Id FROM Account WHERE Name = :accountName';
List<Account> accounts = Database.query(safeQuery);
""",
                'sharing_and_security': """
Gestion appropriée du partage et de la sécurité:
1. 'with sharing' - Respecte les règles de partage utilisateur (recommandé par défaut)
2. 'without sharing' - À utiliser uniquement pour les opérations système critiques
3. 'inherited sharing' - Hérite du contexte appelant (Apex 40.0+)
4. Vérifier les permissions: Schema.sObjectType.Account.fields.Name.isAccessible()
5. Implémenter des contrôles CRUD et FLS (Field-Level Security)
6. Utiliser System.runAs() pour les tests de sécurité

Exemple de classe sécurisée:
public with sharing class SecureAccountService {
    public List<Account> getAccessibleAccounts() {
        if (!Schema.sObjectType.Account.isAccessible()) {
            throw new SecurityException('No access to Account');
        }
        return [SELECT Id, Name FROM Account LIMIT 100];
    }
}
""",
                'field_level_security': """
Implémentation de la sécurité au niveau champ (FLS):
1. Vérifier l'accessibilité: Schema.sObjectType.SObject.fields.Field.isAccessible()
2. Vérifier la modification: Schema.sObjectType.SObject.fields.Field.isUpdateable()
3. Vérifier la création: Schema.sObjectType.SObject.fields.Field.isCreateable()
4. Utiliser Security.stripInaccessible() pour nettoyer automatiquement
5. Implémenter des contrôles granulaires par profil/permission

Exemple d'utilisation:
SObjectAccessDecision decision = Security.stripInaccessible(
    AccessType.READABLE, accountList);
return decision.getRecords();
"""
            },
            'performance_optimization': {
                'bulk_processing_patterns': """
Patterns de traitement en lot optimisés:
1. Toujours traiter en collections (List, Set, Map)
2. Éviter absolument les DML dans les boucles
3. Utiliser des Maps pour les lookups O(1) au lieu de boucles O(n)
4. Grouper les opérations par type d'objet
5. Implémenter le pattern 'Bulk Apex' pour tous les triggers

Exemple optimisé:
// MAUVAIS
for (Account acc : accounts) {
    update acc; // DML dans boucle = erreur
}

// BON
Map<Id, Account> accountMap = new Map<Id, Account>();
for (Account acc : accounts) {
    accountMap.put(acc.Id, acc);
}
update accountMap.values();
""",
                'query_optimization': """
Optimisation avancée des requêtes SOQL:
1. Utiliser des index avec WHERE clauses (champs indexés)
2. Limiter les champs dans SELECT (éviter SELECT *)
3. Utiliser LIMIT pour contrôler le volume de données
4. Implémenter la pagination avec OFFSET pour de gros volumes
5. Utiliser les relations pour éviter les requêtes supplémentaires
6. Éviter les requêtes dans les boucles (N+1 problem)

Exemple optimisé:
// Utiliser les relations
List<Account> accounts = [
    SELECT Id, Name, (SELECT Id, FirstName FROM Contacts LIMIT 5)
    FROM Account 
    WHERE CreatedDate = TODAY 
    LIMIT 100
];

// Pagination pour gros volumes
Integer pageSize = 200;
Integer offset = pageNumber * pageSize;
List<Account> accounts = [
    SELECT Id, Name FROM Account 
    ORDER BY CreatedDate DESC 
    LIMIT :pageSize OFFSET :offset
];
""",
                'governor_limits_management': """
Gestion proactive des limites gouverneur:
1. DML Statements: 150 par transaction (synchrone)
2. SOQL Queries: 100 par transaction
3. Heap Size: 6MB (synchrone), 12MB (asynchrone)
4. CPU Time: 10s (synchrone), 60s (asynchrone)
5. Callouts: 100 par transaction

Stratégies d'optimisation:
- Utiliser Database.Batchable pour de gros volumes
- Implémenter Queueable pour l'asynchrone
- Monitorer avec Limits.getXXX() methods
- Implémenter des patterns de circuit breaker

Exemple de monitoring:
Integer dmlUsed = Limits.getDMLStatements();
Integer dmlLimit = Limits.getLimitDMLStatements();
if (dmlUsed > dmlLimit * 0.8) {
    // Déclencher un processing asynchrone
    System.enqueueJob(new AsyncProcessor(remainingRecords));
}
"""
            },
            'testing_best_practices': {
                'comprehensive_test_patterns': """
Patterns de test complets pour Apex:
1. Couverture minimale: 75% (viser 90%+)
2. Utiliser @testSetup pour la préparation des données
3. Implémenter Test.startTest() et Test.stopTest() pour les limites
4. Tester les cas positifs ET négatifs
5. Utiliser System.runAs() pour différents profils
6. Tester les exceptions avec try-catch
7. Créer des données de test réalistes

Exemple complet:
@isTest
private class AccountServiceTest {
    @testSetup
    static void setup() {
        List<Account> accounts = TestDataFactory.createAccounts(10);
        insert accounts;
    }
    
    @isTest
    static void testBulkAccountUpdate_Success() {
        // Given
        List<Account> accounts = [SELECT Id FROM Account];
        
        // When
        Test.startTest();
        AccountService.updateAccountTypes(accounts, 'Customer');
        Test.stopTest();
        
        // Then
        accounts = [SELECT Id, Type FROM Account];
        for (Account acc : accounts) {
            System.assertEquals('Customer', acc.Type);
        }
    }
    
    @isTest
    static void testInvalidInput_Exception() {
        // Test cas négatif
        try {
            AccountService.updateAccountTypes(null, 'Customer');
            System.assert(false, 'Exception expected');
        } catch (AccountService.InvalidInputException e) {
            System.assert(e.getMessage().contains('Invalid input'));
        }
    }
}
""",
                'test_data_factory': """
Factory de données de test réutilisable:
1. Centraliser la création de données de test
2. Utiliser des paramètres pour la personnalisation
3. Créer des relations cohérentes entre objets
4. Implémenter des patterns de construction fluide

Exemple de factory:
public class TestDataFactory {
    public static List<Account> createAccounts(Integer count) {
        return createAccounts(count, 'Test Account', 'Customer');
    }
    
    public static List<Account> createAccounts(Integer count, String namePrefix, String type) {
        List<Account> accounts = new List<Account>();
        for (Integer i = 0; i < count; i++) {
            accounts.add(new Account(
                Name = namePrefix + ' ' + i,
                Type = type,
                Industry = 'Technology'
            ));
        }
        return accounts;
    }
    
    public static Account.Builder accountBuilder() {
        return new Account.Builder();
    }
    
    public class Account.Builder {
        private Account account = new Account();
        
        public Builder withName(String name) {
            account.Name = name;
            return this;
        }
        
        public Builder withType(String type) {
            account.Type = type;
            return this;
        }
        
        public Account build() {
            return account;
        }
    }
}
"""
            },
            'error_handling_patterns': {
                'comprehensive_exception_handling': """
Gestion complète des exceptions en Apex:
1. Capturer des exceptions spécifiques plutôt qu'Exception générique
2. Logger les erreurs avec des détails contextuels
3. Implémenter une stratégie de rollback appropriée
4. Créer des exceptions custom pour les cas métier
5. Utiliser Database.SaveResult pour les opérations partielles

Exemple robuste:
public class AccountService {
    private static final Logger log = LoggerFactory.getLogger(AccountService.class);
    
    public static Database.SaveResult[] updateAccountsSafely(List<Account> accounts) {
        Database.SaveResult[] results;
        
        try {
            // Validation préalable
            validateAccounts(accounts);
            
            // Opération avec gestion partielle
            results = Database.update(accounts, false); // allOrNone = false
            
            // Traitement des erreurs partielles
            for (Integer i = 0; i < results.size(); i++) {
                if (!results[i].isSuccess()) {
                    log.error('Failed to update account ' + accounts[i].Id + 
                             ': ' + results[i].getErrors());
                }
            }
            
        } catch (ValidationException e) {
            log.error('Validation failed: ' + e.getMessage(), e);
            throw new AccountServiceException('Invalid account data: ' + e.getMessage());
        } catch (DMLException e) {
            log.error('DML operation failed: ' + e.getMessage(), e);
            throw new AccountServiceException('Update failed: ' + e.getDmlMessage(0));
        } catch (Exception e) {
            log.error('Unexpected error in account update: ' + e.getMessage(), e);
            throw new AccountServiceException('System error occurred');
        }
        
        return results;
    }
    
    private static void validateAccounts(List<Account> accounts) {
        if (accounts == null || accounts.isEmpty()) {
            throw new ValidationException('Account list cannot be null or empty');
        }
        
        for (Account acc : accounts) {
            if (String.isBlank(acc.Name)) {
                throw new ValidationException('Account name is required');
            }
        }
    }
    
    public class AccountServiceException extends Exception {}
    public class ValidationException extends Exception {}
}
"""
            },
            'integration_patterns': {
                'callout_best_practices': """
Bonnes pratiques pour les callouts et intégrations:
1. Implémenter le pattern Circuit Breaker
2. Utiliser des Named Credentials pour la sécurité
3. Gérer les timeouts et retry logic
4. Implémenter des Mock services pour les tests
5. Logger tous les callouts pour le monitoring

Exemple robuste:
public class ExternalServiceClient {
    private static final Integer MAX_RETRIES = 3;
    private static final Integer TIMEOUT_MS = 30000;
    
    public static ApiResponse callExternalService(ApiRequest request) {
        HttpRequest req = new HttpRequest();
        req.setEndpoint('callout:External_Service/api/v1/data');
        req.setMethod('POST');
        req.setHeader('Content-Type', 'application/json');
        req.setBody(JSON.serialize(request));
        req.setTimeout(TIMEOUT_MS);
        
        Http http = new Http();
        HttpResponse response;
        
        Integer attempt = 0;
        while (attempt < MAX_RETRIES) {
            try {
                response = http.send(req);
                
                if (response.getStatusCode() == 200) {
                    return (ApiResponse) JSON.deserialize(
                        response.getBody(), ApiResponse.class);
                } else if (response.getStatusCode() >= 500) {
                    // Server error - retry
                    attempt++;
                    continue;
                } else {
                    // Client error - don't retry
                    throw new CalloutException('HTTP ' + response.getStatusCode() + 
                                             ': ' + response.getBody());
                }
                
            } catch (CalloutException e) {
                attempt++;
                if (attempt >= MAX_RETRIES) {
                    throw new IntegrationException('Service unavailable after ' + 
                                                 MAX_RETRIES + ' attempts: ' + e.getMessage());
                }
                
                // Exponential backoff
                Integer delay = (Integer) Math.pow(2, attempt) * 1000;
                // Note: Actual delay implementation would need to be async
            }
        }
        
        throw new IntegrationException('Max retries exceeded');
    }
    
    public class IntegrationException extends Exception {}
}
"""
            }
        }
    
    def _populate_apex_knowledge(self):
        """Pré-remplie la base avec les connaissances Apex"""
        
        with self.lock:
            for category, topics in self.apex_knowledge_base.items():
                for topic, content in topics.items():
                    doc_id = f"apex_{category}_{topic}"
                    
                    metadata = {
                        'type': 'apex_knowledge',
                        'category': category,
                        'topic': topic,
                        'source': 'builtin',
                        'priority': 'high'
                    }
                    
                    self._add_document_internal(content, metadata, doc_id)
            
            self.metrics.knowledge_categories = len(self.apex_knowledge_base)
            self.logger.info(f"Base de connaissances Apex pré-remplie: {len(self.apex_knowledge_base)} catégories")
    
    def add_document(self, content: str, metadata: Dict[str, Any]) -> str:
        """Ajoute un document à la base de connaissances avec optimisations"""
        
        if not content.strip():
            self.logger.warning("Document vide ignoré")
            return ""
        
        doc_id = hashlib.md5(f"{content[:100]}{datetime.now().isoformat()}".encode()).hexdigest()
        return self._add_document_internal(content, metadata, doc_id)
    
    def _add_document_internal(self, content: str, metadata: Dict[str, Any], doc_id: str) -> str:
        """Ajoute un document avec ID spécifique (usage interne)"""
        
        with self.lock:
            # Chunking intelligent du document
            chunks = self._smart_chunk_document(content, metadata.get('type', 'general'))
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}_chunk_{i}" if len(chunks) > 1 else doc_id
                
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
                
                # Génération de l'embedding si possible avec cache
                if EMBEDDING_AVAILABLE and self.embedder is not None:
                    embedding = self._get_cached_embedding(chunk)
                    if embedding:
                        document.embedding = embedding
                        self._add_to_vector_index(embedding)
                
                # Stockage du document et mise à jour des index
                self.documents[chunk_id] = document
                self._update_keyword_index(document)
                self._update_category_index(document)
            
            # Mise à jour des métriques
            self.metrics.total_documents += 1
            self.metrics.total_chunks += len(chunks)
            self.metrics.last_updated = datetime.now()
            
            self.logger.debug(f"Document {doc_id} ajouté ({len(chunks)} chunks)")
            
            return doc_id
    
    def _smart_chunk_document(self, content: str, content_type: str) -> List[str]:
        """Découpage intelligent basé sur le type de contenu"""
        
        if content_type == 'apex_code':
            return self._chunk_apex_code(content)
        elif content_type == 'documentation':
            return self._chunk_documentation(content)
        else:
            return self._chunk_generic(content)
    
    def _chunk_apex_code(self, content: str) -> List[str]:
        """Découpage spécialisé pour le code Apex"""
        
        if len(content) <= self.chunk_size:
            return [content]
        
        chunks = []
        
        # Découpage par méthodes/classes
        method_pattern = r'((?:public|private|protected|global)?\s*(?:static)?\s*(?:\w+\s+)*\w+\s*\([^)]*\)\s*\{)'
        class_pattern = r'((?:public|private|global)?\s*(?:abstract)?\s*class\s+\w+(?:\s+extends\s+\w+)?(?:\s+implements\s+[\w,\s]+)?\s*\{)'
        
        # Tentative de découpage par unités logiques
        logical_breaks = []
        for pattern in [class_pattern, method_pattern]:
            for match in re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE):
                logical_breaks.append(match.start())
        
        logical_breaks.sort()
        
        if logical_breaks:
            current_pos = 0
            for break_pos in logical_breaks:
                if break_pos - current_pos > self.chunk_size:
                    # Chunk trop grand, découpage générique
                    chunk_content = content[current_pos:break_pos]
                    chunks.extend(self._chunk_generic(chunk_content))
                    current_pos = break_pos
            
            # Dernier chunk
            if current_pos < len(content):
                remaining = content[current_pos:]
                if len(remaining) > self.chunk_size:
                    chunks.extend(self._chunk_generic(remaining))
                else:
                    chunks.append(remaining)
        else:
            # Pas de structure détectée, découpage générique
            chunks = self._chunk_generic(content)
        
        return [chunk.strip() for chunk in chunks if chunk.strip()]
    
    def _chunk_documentation(self, content: str) -> List[str]:
        """Découpage spécialisé pour la documentation"""
        
        if len(content) <= self.chunk_size:
            return [content]
        
        chunks = []
        
        # Découpage par sections/paragraphes
        section_breaks = [0]
        
        # Headers markdown
        for match in re.finditer(r'^#+\s+', content, re.MULTILINE):
            section_breaks.append(match.start())
        
        # Paragraphes vides
        for match in re.finditer(r'\n\s*\n', content):
            section_breaks.append(match.start())
        
        section_breaks.append(len(content))
        section_breaks = sorted(set(section_breaks))
        
        current_chunk = ""
        
        for i in range(len(section_breaks) - 1):
            section = content[section_breaks[i]:section_breaks[i+1]]
            
            if len(current_chunk) + len(section) <= self.chunk_size:
                current_chunk += section
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = section
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return [chunk for chunk in chunks if chunk.strip()]
    
    def _chunk_generic(self, content: str) -> List[str]:
        """Découpage générique avec chevauchement"""
        
        if len(content) <= self.chunk_size:
            return [content]
        
        chunks = []
        start = 0
        
        while start < len(content):
            end = start + self.chunk_size
            
            if end < len(content):
                # Recherche du meilleur point de coupure
                best_break = end
                
                # Essayer de couper à une fin de phrase
                sentence_end = content.rfind('.', start + self.chunk_size // 2, end)
                if sentence_end > start:
                    best_break = sentence_end + 1
                else:
                    # Essayer un retour à la ligne
                    newline_pos = content.rfind('\n', start + self.chunk_size // 2, end)
                    if newline_pos > start:
                        best_break = newline_pos + 1
                    else:
                        # Essayer un espace
                        space_pos = content.rfind(' ', start + self.chunk_size // 2, end)
                        if space_pos > start:
                            best_break = space_pos + 1
                
                end = best_break
            
            chunk = content[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - self.chunk_overlap
            if start >= len(content):
                break
        
        return chunks
    
    def _get_cached_embedding(self, text: str) -> Optional[List[float]]:
        """Récupère ou génère un embedding avec cache"""
        
        if not EMBEDDING_AVAILABLE or self.embedder is None:
            return None
        
        text_hash = hashlib.md5(text.encode()).hexdigest()
        
        if text_hash in self.embedding_cache:
            return self.embedding_cache[text_hash]
        
        try:
            embedding = self.embedder.encode(text, convert_to_tensor=False, normalize_embeddings=True)
            embedding_list = embedding.tolist() if hasattr(embedding, 'tolist') else list(embedding)
            
            # Cache avec limite de taille
            if len(self.embedding_cache) >= 1000:
                # Supprimer les plus anciens (FIFO simple)
                oldest_key = next(iter(self.embedding_cache))
                del self.embedding_cache[oldest_key]
            
            self.embedding_cache[text_hash] = embedding_list
            return embedding_list
        
        except Exception as e:
            self.logger.warning(f"Erreur génération embedding: {e}")
            return None
    
    def _add_to_vector_index(self, embedding: List[float]):
        """Ajoute un embedding à l'index vectoriel"""
        
        if not EMBEDDING_AVAILABLE or self.vector_index is None or not embedding:
            return
        
        try:
            if NUMPY_AVAILABLE:
                embedding_array = np.array(embedding, dtype=np.float32).reshape(1, -1)
                
                # Entraîner l'index si nécessaire (pour IndexIVFFlat)
                if hasattr(self.vector_index, 'is_trained') and not self.vector_index.is_trained:
                    # Créer des données d'entraînement si pas assez de vecteurs
                    min_training_samples = max(self.vector_index.nlist, 100)
                    training_data = np.random.random((min_training_samples, self.embedding_dimension)).astype('float32')
                    self.vector_index.train(training_data)
                    self.logger.info(f"Index vectoriel entraîné avec {min_training_samples} échantillons")
                
                self.vector_index.add(embedding_array)
        
        except Exception as e:
            self.logger.warning(f"Erreur ajout à l'index vectoriel: {e}")
    
    def _update_keyword_index(self, document: Document):
        """Met à jour l'index de mots-clés"""
        
        # Extraction des mots-clés avec préprocessing
        keywords = self._extract_keywords(document.content)
        
        for keyword in keywords:
            self.document_index[keyword.lower()].add(document.id)
    
    def _update_category_index(self, document: Document):
        """Met à jour l'index par catégorie"""
        
        category = document.metadata.get('category', 'general')
        doc_type = document.metadata.get('type', 'unknown')
        
        self.category_index[category].add(document.id)
        self.category_index[doc_type].add(document.id)
    
    def _extract_keywords(self, text: str) -> Set[str]:
        """Extrait les mots-clés pertinents d'un texte"""
        
        # Préprocessing
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = text.split()
        
        # Filtrage des mots-clés
        keywords = set()
        stopwords = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'this', 'that', 'these', 'those'}
        
        for word in words:
            if len(word) >= 3 and word not in stopwords:
                keywords.add(word)
        
        # Ajout de mots-clés spécialisés Apex
        apex_keywords = self._extract_apex_keywords(text)
        keywords.update(apex_keywords)
        
        return keywords
    
    def _update_comprehensive_metrics(self, search_time: float, results_count: int, query: str, results: List[SearchResult]):
        """Met à jour toutes les métriques de façon comprehensive"""
        
        # Métriques de performance
        self.search_times.append(search_time)
        self.results_counts.append(results_count)
        
        # Garder seulement les 1000 dernières valeurs pour éviter la fuite mémoire
        if len(self.search_times) > 1000:
            self.search_times = self.search_times[-1000:]
        if len(self.results_counts) > 1000:
            self.results_counts = self.results_counts[-1000:]
        
        # Calcul des métriques temporelles
        self.metrics.total_search_time += search_time
        self.metrics.avg_search_time = (
            (self.metrics.avg_search_time * (self.metrics.searches_performed - 1) + search_time) /
            self.metrics.searches_performed
        )
        self.metrics.min_search_time = min(self.metrics.min_search_time, search_time)
        self.metrics.max_search_time = max(self.metrics.max_search_time, search_time)
        
        # Métriques de qualité
        if results:
            similarities = [r.score for r in results if hasattr(r, 'score')]
            if similarities:
                self.similarity_scores.extend(similarities)
                if len(self.similarity_scores) > 1000:
                    self.similarity_scores = self.similarity_scores[-1000:]
                avg_similarity = sum(similarities) / len(similarities)
                self.metrics.avg_similarity_score = (
                    (self.metrics.avg_similarity_score * (self.metrics.searches_performed - 1) + avg_similarity) /
                    self.metrics.searches_performed
                )
        
        # Métriques de relevance
        for result in results:
            if hasattr(result, 'relevance'):
                if result.relevance == 'high':
                    self.metrics.high_relevance_results += 1
                elif result.relevance == 'medium':
                    self.metrics.medium_relevance_results += 1
                else:
                    self.metrics.low_relevance_results += 1
        
        # Mise à jour des métriques d'utilisation
        self.metrics.avg_results_per_search = (
            (self.metrics.avg_results_per_search * (self.metrics.searches_performed - 1) + results_count) /
            self.metrics.searches_performed
        )
        
        # Suivi des topics les plus recherchés
        query_keywords = self._extract_keywords(query.lower())
        for keyword in query_keywords:
            if keyword not in self.metrics.most_searched_topics:
                self.metrics.most_searched_topics[keyword] = 0
            self.metrics.most_searched_topics[keyword] += 1
        
        # Garder seulement les 50 topics les plus recherchés
        if len(self.metrics.most_searched_topics) > 50:
            sorted_topics = sorted(self.metrics.most_searched_topics.items(), key=lambda x: x[1], reverse=True)
            self.metrics.most_searched_topics = dict(sorted_topics[:50])
        
        # Mise à jour de la fréquence par heure
        current_hour = datetime.now().hour
        if len(self.metrics.search_frequency_per_hour) == 24:
            self.metrics.search_frequency_per_hour[current_hour] += 1
        
        # Calcul du cache hit rate
        total_cache_operations = self.metrics.cache_hits + self.metrics.cache_misses
        if total_cache_operations > 0:
            self.metrics.cache_hit_rate = self.metrics.cache_hits / total_cache_operations
        
        # Mise à jour temporelle
        self.metrics.last_search = datetime.now()
        self.metrics.last_updated = datetime.now()
        self.metrics.uptime_seconds = (datetime.now() - self.start_time).total_seconds()
    
    def get_metrics_snapshot(self) -> Dict[str, Any]:
        """Retourne un snapshot complet des métriques"""
        
        self._update_memory_metrics()
        
        metrics_dict = {
            # Métriques de base
            'total_documents': self.metrics.total_documents,
            'total_chunks': self.metrics.total_chunks,
            'searches_performed': self.metrics.searches_performed,
            'cache_hits': self.metrics.cache_hits,
            'cache_misses': self.metrics.cache_misses,
            'vector_searches': self.metrics.vector_searches,
            'keyword_searches': self.metrics.keyword_searches,
            'semantic_searches': self.metrics.semantic_searches,
            
            # Métriques de performance
            'avg_search_time': round(self.metrics.avg_search_time, 3),
            'min_search_time': round(self.metrics.min_search_time, 3) if self.metrics.min_search_time != float('inf') else 0,
            'max_search_time': round(self.metrics.max_search_time, 3),
            'total_search_time': round(self.metrics.total_search_time, 2),
            'avg_similarity_score': round(self.metrics.avg_similarity_score, 3),
            
            # Métriques de qualité
            'avg_results_per_search': round(self.metrics.avg_results_per_search, 2),
            'high_relevance_results': self.metrics.high_relevance_results,
            'medium_relevance_results': self.metrics.medium_relevance_results,
            'low_relevance_results': self.metrics.low_relevance_results,
            
            # Métriques mémoire
            'memory_usage_mb': round(self.metrics.memory_usage_mb, 2),
            'index_size_mb': round(self.metrics.index_size_mb, 2),
            'cache_size_mb': round(self.metrics.cache_size_mb, 2),
            
            # Métriques temporelles
            'last_updated': self.metrics.last_updated.isoformat() if self.metrics.last_updated else None,
            'last_search': self.metrics.last_search.isoformat() if self.metrics.last_search else None,
            'uptime_seconds': round(self.metrics.uptime_seconds, 2),
            'uptime_hours': round(self.metrics.uptime_seconds / 3600, 2),
            
            # Métriques de contenu
            'knowledge_categories': self.metrics.knowledge_categories,
            'custom_rules_count': self.metrics.custom_rules_count,
            'apex_patterns_count': self.metrics.apex_patterns_count,
            'security_rules_count': self.metrics.security_rules_count,
            
            # Métriques d'utilisation
            'most_searched_topics': dict(sorted(self.metrics.most_searched_topics.items(), key=lambda x: x[1], reverse=True)[:10]),
            'search_frequency_per_hour': self.metrics.search_frequency_per_hour,
            
            # Métriques d'efficacité
            'cache_hit_rate': round(self.metrics.cache_hit_rate, 3),
            'vector_search_efficiency': round(self.metrics.vector_search_efficiency, 3),
            'embedding_generation_time': round(self.metrics.embedding_generation_time, 3),
            
            # Métriques dérivées
            'searches_per_minute': round(self.metrics.searches_performed / max(self.metrics.uptime_seconds / 60, 1), 2),
            'avg_cache_performance': f"{round(self.metrics.cache_hit_rate * 100, 1)}%",
            'efficiency_score': self._calculate_efficiency_score(),
        }
        
        return metrics_dict
    
    def _update_memory_metrics(self):
        """Met à jour les métriques de mémoire"""
        
        try:
            import psutil
            import sys
            
            # Utilisation mémoire du processus
            process = psutil.Process()
            memory_info = process.memory_info()
            self.metrics.memory_usage_mb = memory_info.rss / 1024 / 1024
            
            # Taille approximative du cache
            cache_size_bytes = sum(sys.getsizeof(item) for item in self.search_cache.values())
            cache_size_bytes += sum(sys.getsizeof(item) for item in self.embedding_cache.values())
            self.metrics.cache_size_mb = cache_size_bytes / 1024 / 1024
            
            # Taille de l'index vectoriel
            if self.vector_index and hasattr(self.vector_index, 'ntotal'):
                estimated_index_size = self.vector_index.ntotal * self.embedding_dimension * 4  # float32
                self.metrics.index_size_mb = estimated_index_size / 1024 / 1024
            
        except ImportError:
            # psutil non disponible, utilise des estimations
            self.metrics.memory_usage_mb = len(self.documents) * 0.1  # Estimation
            self.metrics.cache_size_mb = len(self.search_cache) * 0.05
    
    def _calculate_efficiency_score(self) -> float:
        """Calcule un score d'efficacité global du RAG"""
        
        if self.metrics.searches_performed == 0:
            return 0.0
        
        # Facteurs d'efficacité
        cache_efficiency = self.metrics.cache_hit_rate
        speed_efficiency = min(1.0, 1.0 / max(self.metrics.avg_search_time, 0.001))  # Inverse du temps moyen
        relevance_efficiency = self.metrics.high_relevance_results / max(self.metrics.searches_performed, 1)
        
        # Score pondéré
        efficiency_score = (
            cache_efficiency * 0.3 +
            speed_efficiency * 0.4 +
            relevance_efficiency * 0.3
        )
        
        return min(1.0, efficiency_score)
    
    def _update_metrics_snapshot(self):
        """Met à jour le snapshot des métriques"""
        
        self.metrics.total_documents = len(self.documents)
        self.metrics.knowledge_categories = len(self.category_index)
        
        # Compter les règles personnalisées
        try:
            custom_rules_file = os.path.join('config', 'custom_rules.json')
            if os.path.exists(custom_rules_file):
                with open(custom_rules_file, 'r', encoding='utf-8') as f:
                    rules_data = json.load(f)
                    custom_rules = rules_data.get('custom_rules', {})
                    
                    self.metrics.custom_rules_count = sum(len(category_rules) for category_rules in custom_rules.values())
                    self.metrics.security_rules_count = len(custom_rules.get('security_patterns', {}))
        except Exception as e:
            self.logger.warning(f"Erreur lors du comptage des règles personnalisées: {e}")
        
        # Compter les patterns Apex
        apex_patterns = sum(1 for doc in self.documents.values() if 'apex' in doc.metadata.get('type', '').lower())
        self.metrics.apex_patterns_count = apex_patterns
        
        self._update_memory_metrics()
    
    def _extract_apex_keywords(self, text: str) -> Set[str]:
        """Extrait les mots-clés spécialisés Apex"""
        
        keywords = set()
        
        # Patterns Apex
        apex_patterns = [
            r'\b(class|interface|enum|trigger)\s+(\w+)',
            r'\b(public|private|protected|global|static|final|abstract)\b',
            r'\b(with|without|inherited)\s+sharing\b',
            r'\b(select|from|where|insert|update|delete|upsert)\b',
            r'\b(system\.\w+|database\.\w+|schema\.\w+)\b',
            r'\b(@\w+)\b',  # Annotations
        ]
        
        for pattern in apex_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                if match.group(1):
                    keywords.add(match.group(1).lower())
                if match.lastindex and match.lastindex > 1 and match.group(2):
                    keywords.add(match.group(2).lower())
        
        return keywords
    
    def search(self, query: str, filters: Optional[Dict[str, Any]] = None, max_results: Optional[int] = None) -> List[SearchResult]:
        """Recherche optimisée avec cache et métriques"""
        
        start_time = time.time()
        
        with self.lock:
            # Nettoyage du cache expiré
            self._cleanup_expired_cache()
            
            # Vérification du cache
            cache_key = self._generate_cache_key(query, filters, max_results)
            
            if cache_key in self.search_cache:
                cached_results, cache_time = self.search_cache[cache_key]
                if datetime.now() - cache_time < self.cache_ttl:
                    self.metrics.cache_hits += 1
                    self._update_document_access(cached_results)
                    return cached_results[:max_results or self.top_k]
            
            # Recherche effective
            if EMBEDDING_AVAILABLE and self.embedder and self.vector_index and self.vector_index.ntotal > 0:
                results = self._enhanced_vector_search(query, filters)
                self.metrics.vector_searches += 1
            else:
                results = self._enhanced_keyword_search(query, filters)
                self.metrics.keyword_searches += 1
            
            # Application de la limite de résultats
            if max_results:
                results = results[:max_results]
            
            # Mise en cache
            self._cache_search_results(cache_key, results)
            
            # Mise à jour des métriques avancées
            self.metrics.searches_performed += 1
            search_time = time.time() - start_time
            self._update_comprehensive_metrics(search_time, len(results), query, results)
            
            # Mise à jour de l'accès aux documents
            self._update_document_access(results)
            
            return results
    
    def _enhanced_vector_search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Recherche vectorielle améliorée avec ré-ranking"""
        
        try:
            # Génération de l'embedding de la requête avec cache
            query_embedding = self._get_cached_embedding(query)
            if not query_embedding:
                return self._enhanced_keyword_search(query, filters)
            
            if not NUMPY_AVAILABLE:
                return self._enhanced_keyword_search(query, filters)
            
            query_vector = np.array(query_embedding, dtype=np.float32).reshape(1, -1)
            
            # Recherche dans l'index avec plus de candidats
            search_k = min(self.top_k * 3, self.vector_index.ntotal)
            scores, indices = self.vector_index.search(query_vector, search_k)
            
            results = []
            processed_parents = set()
            
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:
                    continue
                
                # Récupération du document
                doc_keys = list(self.documents.keys())
                if idx < len(doc_keys):
                    doc_key = doc_keys[idx]
                    document = self.documents[doc_key]
                    
                    # Application des filtres
                    if filters and not self._matches_filters(document, filters):
                        continue
                    
                    # Éviter les doublons de documents parents
                    parent_id = document.metadata.get('parent_doc_id', document.id)
                    if parent_id in processed_parents:
                        continue
                    processed_parents.add(parent_id)
                    
                    # Seuil de pertinence adaptatif
                    adjusted_threshold = self._calculate_adaptive_threshold(document)
                    if score >= adjusted_threshold:
                        relevance = self._calculate_relevance_with_boost(score, document)
                        highlighted_content = self._highlight_matches(document.content, query)
                        
                        results.append(SearchResult(
                            document=document,
                            score=float(score) * document.relevance_boost,
                            relevance=relevance,
                            match_type='vector',
                            highlighted_content=highlighted_content
                        ))
            
            # Tri avec boost de pertinence
            results.sort(key=lambda x: x.score, reverse=True)
            
            return results[:self.top_k]
        
        except Exception as e:
            self.logger.error(f"Erreur recherche vectorielle améliorée: {e}")
            return self._enhanced_keyword_search(query, filters)
    
    def _enhanced_keyword_search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Recherche par mots-clés améliorée avec scoring sophistiqué"""
        
        query_keywords = self._extract_keywords(query)
        results = []
        
        # Recherche dans l'index de mots-clés
        candidate_docs = set()
        for keyword in query_keywords:
            candidate_docs.update(self.document_index.get(keyword.lower(), set()))
        
        # Si pas assez de candidats, recherche dans tout le corpus
        if len(candidate_docs) < self.top_k:
            candidate_docs.update(self.documents.keys())
        
        for doc_id in candidate_docs:
            if doc_id not in self.documents:
                continue
            
            document = self.documents[doc_id]
            
            # Application des filtres
            if filters and not self._matches_filters(document, filters):
                continue
            
            # Calcul de score sophistiqué
            score = self._calculate_keyword_score(query, query_keywords, document)
            
            if score > 0.1:  # Seuil minimum
                relevance = self._calculate_relevance_with_boost(score, document)
                highlighted_content = self._highlight_matches(document.content, query)
                
                results.append(SearchResult(
                    document=document,
                    score=score * document.relevance_boost,
                    relevance=relevance,
                    match_type='keyword',
                    highlighted_content=highlighted_content
                ))
        
        # Tri par score décroissant
        results.sort(key=lambda x: x.score, reverse=True)
        
        return results[:self.top_k]
    
    def _calculate_keyword_score(self, query: str, query_keywords: Set[str], document: Document) -> float:
        """Calcule un score sophistiqué pour la recherche par mots-clés"""
        
        content_lower = document.content.lower()
        content_keywords = self._extract_keywords(content_lower)
        
        # Score de base sur les mots-clés
        matching_keywords = query_keywords.intersection(content_keywords)
        keyword_score = len(matching_keywords) / len(query_keywords) if query_keywords else 0
        
        # Bonus pour les correspondances exactes
        exact_matches = 0
        for keyword in query_keywords:
            if keyword in content_lower:
                exact_matches += 1
        exact_score = exact_matches / len(query_keywords) if query_keywords else 0
        
        # Bonus pour la correspondance de phrase
        query_lower = query.lower()
        phrase_score = 0
        if len(query_lower) > 10 and query_lower in content_lower:
            phrase_score = 0.5
        
        # Bonus pour le type de document
        type_bonus = self._get_type_bonus(document, query)
        
        # Score final avec pondération
        final_score = (
            keyword_score * 0.4 +
            exact_score * 0.3 +
            phrase_score * 0.2 +
            type_bonus * 0.1
        )
        
        return final_score
    
    def _get_type_bonus(self, document: Document, query: str) -> float:
        """Calcule un bonus basé sur le type de document et la requête"""
        
        doc_type = document.metadata.get('type', 'general')
        category = document.metadata.get('category', 'general')
        
        query_lower = query.lower()
        
        # Bonus pour les types pertinents
        type_bonuses = {
            'apex_knowledge': 0.3 if any(word in query_lower for word in ['apex', 'salesforce', 'soql', 'trigger']) else 0,
            'security_patterns': 0.3 if any(word in query_lower for word in ['security', 'injection', 'sharing']) else 0,
            'performance_optimization': 0.3 if any(word in query_lower for word in ['performance', 'optimization', 'limit']) else 0,
            'testing_best_practices': 0.3 if any(word in query_lower for word in ['test', 'coverage', 'mock']) else 0
        }
        
        return type_bonuses.get(category, 0) + type_bonuses.get(doc_type, 0)
    
    def _calculate_adaptive_threshold(self, document: Document) -> float:
        """Calcule un seuil adaptatif basé sur le document"""
        
        base_threshold = self.similarity_threshold
        
        # Ajustement selon la priorité
        priority = document.metadata.get('priority', 'medium')
        priority_adjustments = {
            'high': -0.1,    # Seuil plus bas pour documents prioritaires
            'medium': 0,
            'low': 0.1       # Seuil plus haut pour documents moins prioritaires
        }
        
        # Ajustement selon l'usage
        usage_adjustment = min(0.05, document.access_count * 0.01)  # Bonus pour documents souvent consultés
        
        return base_threshold + priority_adjustments.get(priority, 0) - usage_adjustment
    
    def _calculate_relevance_with_boost(self, score: float, document: Document) -> str:
        """Calcule la pertinence avec boost personnalisé"""
        
        # Score ajusté avec le boost de pertinence du document
        adjusted_score = score * document.relevance_boost
        
        if adjusted_score >= 0.85:
            return 'high'
        elif adjusted_score >= 0.65:
            return 'medium'
        else:
            return 'low'
    
    def _highlight_matches(self, content: str, query: str) -> str:
        """Surligne les correspondances dans le contenu"""
        
        if not query.strip():
            return content[:300] + "..." if len(content) > 300 else content
        
        # Extraction des mots-clés de la requête
        query_words = [word.strip() for word in query.lower().split() if len(word.strip()) > 2]
        
        # Recherche des correspondances
        highlighted = content
        for word in query_words:
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            highlighted = pattern.sub(f"**{word}**", highlighted)
        
        # Troncature intelligente autour des correspondances
        if "**" in highlighted:
            match_pos = highlighted.find("**")
            start = max(0, match_pos - 150)
            end = min(len(highlighted), match_pos + 300)
            
            excerpt = highlighted[start:end]
            if start > 0:
                excerpt = "..." + excerpt
            if end < len(highlighted):
                excerpt = excerpt + "..."
            
            return excerpt
        
        # Troncature standard si pas de correspondances
        return content[:300] + "..." if len(content) > 300 else content
    
    def _matches_filters(self, document: Document, filters: Dict[str, Any]) -> bool:
        """Vérifie si un document correspond aux filtres avec logique avancée"""
        
        for filter_key, filter_value in filters.items():
            doc_value = document.metadata.get(filter_key)
            
            if isinstance(filter_value, list):
                if doc_value not in filter_value:
                    return False
            elif isinstance(filter_value, dict):
                # Filtres avec opérateurs
                if 'in' in filter_value:
                    if doc_value not in filter_value['in']:
                        return False
                if 'not_in' in filter_value:
                    if doc_value in filter_value['not_in']:
                        return False
                if 'gt' in filter_value:
                    if not (isinstance(doc_value, (int, float)) and doc_value > filter_value['gt']):
                        return False
                if 'lt' in filter_value:
                    if not (isinstance(doc_value, (int, float)) and doc_value < filter_value['lt']):
                        return False
            elif doc_value != filter_value:
                return False
        
        return True
    
    def _generate_cache_key(self, query: str, filters: Optional[Dict[str, Any]], max_results: Optional[int]) -> str:
        """Génère une clé de cache pour la requête"""
        
        key_parts = [
            query,
            json.dumps(filters or {}, sort_keys=True),
            str(max_results or self.top_k)
        ]
        
        return hashlib.md5("|".join(key_parts).encode()).hexdigest()
    
    def _cache_search_results(self, cache_key: str, results: List[SearchResult]):
        """Met en cache les résultats de recherche"""
        
        if len(self.search_cache) >= self.cache_max_size:
            # Supprimer les entrées les plus anciennes
            oldest_key = min(self.search_cache.keys(), 
                           key=lambda k: self.search_cache[k][1])
            del self.search_cache[oldest_key]
        
        self.search_cache[cache_key] = (results.copy(), datetime.now())
    
    def _cleanup_expired_cache(self):
        """Nettoie le cache expiré"""
        
        now = datetime.now()
        expired_keys = [
            key for key, (_, cache_time) in self.search_cache.items()
            if now - cache_time > self.cache_ttl
        ]
        
        for key in expired_keys:
            del self.search_cache[key]
    
    def _update_document_access(self, results: List[SearchResult]):
        """Met à jour les statistiques d'accès aux documents"""
        
        for result in results:
            document = result.document
            document.access_count += 1
            document.last_accessed = datetime.now()
            
            # Boost de pertinence basé sur l'usage récent
            days_since_access = (datetime.now() - document.last_accessed).days
            if days_since_access == 0:
                document.relevance_boost = min(1.5, document.relevance_boost + 0.1)
            elif days_since_access < 7:
                document.relevance_boost = min(1.3, document.relevance_boost + 0.05)
    
    def get_context_for_query(self, query: str, context_type: str = 'general', max_context_length: int = 2000) -> str:
        """Récupère le contexte pertinent pour une requête avec optimisations"""
        
        # Recherche dans la base de connaissances
        search_filters = {'type': context_type} if context_type != 'general' else None
        search_results = self.search(query, search_filters, max_results=8)
        
        # Construction du contexte optimisé
        context_parts = []
        current_length = 0
        
        # Tri des résultats par pertinence et diversité
        high_relevance = [r for r in search_results if r.relevance == 'high']
        medium_relevance = [r for r in search_results if r.relevance == 'medium']
        
        # Prioriser les résultats de haute pertinence
        priority_results = high_relevance[:3] + medium_relevance[:3]
        
        if priority_results:
            context_parts.append("=== CONTEXTE PERTINENT ===")
            current_length += len(context_parts[-1])
            
            for result in priority_results:
                if current_length >= max_context_length:
                    break
                
                snippet_header = f"\n[{result.relevance.upper()} - {result.match_type}] {result.document.metadata.get('topic', 'Info')}:"
                snippet_content = result.highlighted_content or result.document.content[:400]
                
                snippet = snippet_header + "\n" + snippet_content + "\n"
                
                if current_length + len(snippet) <= max_context_length:
                    context_parts.append(snippet)
                    current_length += len(snippet)
                else:
                    # Troncature du dernier snippet
                    remaining_space = max_context_length - current_length - len(snippet_header) - 10
                    if remaining_space > 50:
                        truncated_content = snippet_content[:remaining_space] + "..."
                        context_parts.append(snippet_header + "\n" + truncated_content + "\n")
                    break
        
        final_context = "\n".join(context_parts) if context_parts else "Aucun contexte spécifique trouvé."
        
        # Ajout de méta-information si l'espace le permet
        if len(final_context) < max_context_length - 100:
            meta_info = f"\n=== MÉTA-INFO ===\nRecherche effectuée: {datetime.now().strftime('%H:%M:%S')}\nRésultats trouvés: {len(search_results)}\nMode: {'Vectoriel' if EMBEDDING_AVAILABLE else 'Mots-clés'}"
            if len(final_context) + len(meta_info) <= max_context_length:
                final_context += meta_info
        
        return final_context
    
    def add_apex_file_analysis(self, file_path: str, analysis_results: Dict[str, Any]) -> str:
        """Ajoute l'analyse d'un fichier Apex à la base de connaissances avec enrichissement"""
        
        # Construction du contenu enrichi
        content_parts = []
        content_parts.append(f"ANALYSE DE FICHIER APEX")
        content_parts.append(f"Fichier: {file_path}")
        content_parts.append(f"Type: {analysis_results.get('file_type', 'unknown')}")
        content_parts.append(f"Analysé le: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        content_parts.append("")
        
        # Métriques détaillées
        metrics = analysis_results.get('metrics', {})
        if metrics:
            content_parts.append("MÉTRIQUES DE CODE:")
            content_parts.append(f"- Lignes de code: {metrics.get('code_lines', 0)}")
            content_parts.append(f"- Lignes de commentaires: {metrics.get('comment_lines', 0)}")
            content_parts.append(f"- Complexité cyclomatique: {metrics.get('complexity', 0)}")
            content_parts.append(f"- Nombre de méthodes: {metrics.get('method_count', 0)}")
            content_parts.append(f"- Nombre de classes: {metrics.get('class_count', 0)}")
            content_parts.append("")
        
        # Analyse de sécurité
        security_analysis = analysis_results.get('security_analysis', {})
        security_issues = []
        
        if security_analysis.get('soql_injection_risks'):
            security_issues.append("Risques d'injection SOQL détectés")
        if security_analysis.get('hardcoded_credentials'):
            security_issues.append("Identifiants codés en dur trouvés")
        if security_analysis.get('sharing_violations'):
            security_issues.append("Violations de partage détectées")
        
        if security_issues:
            content_parts.append("⚠️ PROBLÈMES DE SÉCURITÉ:")
            for issue in security_issues:
                content_parts.append(f"- {issue}")
            content_parts.append("")
        
        # Éléments du code avec détails
        elements = analysis_results.get('elements', [])
        if elements:
            content_parts.append("ÉLÉMENTS DE CODE:")
            for element in elements[:10]:  # Limiter pour éviter des documents trop longs
                element_info = f"- {element.element_type.value}: {element.name}"
                if hasattr(element, 'line_number'):
                    element_info += f" (ligne {element.line_number})"
                if hasattr(element, 'visibility'):
                    element_info += f" [{element.visibility}]"
                content_parts.append(element_info)
            content_parts.append("")
        
        # Recommandations automatiques
        recommendations = self._generate_recommendations_for_analysis(analysis_results)
        if recommendations:
            content_parts.append("RECOMMANDATIONS:")
            for rec in recommendations:
                content_parts.append(f"- {rec}")
        
        content = "\n".join(content_parts)
        
        # Métadonnées enrichies
        metadata = {
            'type': 'apex_analysis',
            'category': 'code_analysis',
            'file_type': analysis_results.get('file_type', 'unknown'),
            'file_path': file_path,
            'has_security_issues': bool(security_issues),
            'complexity': metrics.get('complexity', 0),
            'code_lines': metrics.get('code_lines', 0),
            'analysis_date': datetime.now().isoformat(),
            'priority': 'high' if security_issues else 'medium'
        }
        
        return self.add_document(content, metadata)
    
    def _generate_recommendations_for_analysis(self, analysis_results: Dict[str, Any]) -> List[str]:
        """Génère des recommandations automatiques basées sur l'analyse"""
        
        recommendations = []
        
        # Recommandations basées sur la sécurité
        security_analysis = analysis_results.get('security_analysis', {})
        if security_analysis.get('soql_injection_risks'):
            recommendations.append("Implémenter String.escapeSingleQuotes() pour sécuriser les requêtes SOQL")
        if security_analysis.get('hardcoded_credentials'):
            recommendations.append("Remplacer les identifiants codés par des Named Credentials ou Custom Settings")
        if security_analysis.get('sharing_violations'):
            recommendations.append("Ajouter explicitement 'with sharing' ou 'without sharing' aux classes")
        
        # Recommandations basées sur les métriques
        metrics = analysis_results.get('metrics', {})
        complexity = metrics.get('complexity', 0)
        if complexity > 10:
            recommendations.append("Réduire la complexité en décomposant les méthodes complexes")
        
        code_lines = metrics.get('code_lines', 0)
        comment_lines = metrics.get('comment_lines', 0)
        if code_lines > 0 and (comment_lines / code_lines) < 0.1:
            recommendations.append("Améliorer la documentation avec plus de commentaires")
        
        # Recommandations basées sur les éléments
        elements = analysis_results.get('elements', [])
        method_count = len([e for e in elements if e.element_type.value == 'method'])
        if method_count > 20:
            recommendations.append("Considérer la décomposition en plusieurs classes pour réduire la complexité")
        
        return recommendations
    
    def get_recommendations_for_issue(self, issue_type: str, context: str = "", severity: str = "medium") -> List[str]:
        """Récupère des recommandations améliorées pour un type de problème"""
        
        # Recherche contextuelle avec filtres sophistiqués
        query = f"{issue_type} {context}"
        search_filters = {
            'type': 'recommendation',
            'category': ['security_patterns', 'performance_optimization', 'testing_best_practices', 'error_handling_patterns']
        }
        
        search_results = self.search(query, search_filters, max_results=5)
        
        recommendations = []
        
        # Recommandations de la recherche
        for result in search_results:
            if result.relevance in ['high', 'medium']:
                # Extraction de recommandations du contenu
                content_recommendations = self._extract_recommendations_from_content(result.document.content)
                recommendations.extend(content_recommendations[:2])  # Max 2 par document
        
        # Recommandations par défaut enrichies
        default_recommendations = self._get_enhanced_default_recommendations(issue_type, severity)
        
        # Fusion intelligente
        all_recommendations = recommendations + default_recommendations
        
        # Déduplication et priorisation
        unique_recommendations = []
        seen_fingerprints = set()
        
        for rec in all_recommendations:
            fingerprint = self._get_recommendation_fingerprint(rec)
            if fingerprint not in seen_fingerprints:
                unique_recommendations.append(rec)
                seen_fingerprints.add(fingerprint)
                
                if len(unique_recommendations) >= 5:  # Maximum 5 recommandations
                    break
        
        return unique_recommendations
    
    def _extract_recommendations_from_content(self, content: str) -> List[str]:
        """Extrait les recommandations du contenu d'un document"""
        
        recommendations = []
        
        # Patterns pour identifier les recommandations
        rec_patterns = [
            r'(?:Recommandation|Conseil|Astuce):\s*(.+)',
            r'^\s*[-*•]\s*(.+)',  # Listes à puces
            r'(\d+\.\s*.+)',      # Listes numérotées
        ]
        
        for pattern in rec_patterns:
            matches = re.finditer(pattern, content, re.MULTILINE | re.IGNORECASE)
            for match in matches:
                rec = match.group(1).strip()
                if len(rec) > 20 and len(rec) < 200:  # Filtrer par longueur
                    recommendations.append(rec)
        
        return recommendations
    
    def _get_enhanced_default_recommendations(self, issue_type: str, severity: str) -> List[str]:
        """Récupère des recommandations par défaut enrichies selon la sévérité"""
        
        base_recommendations = {
            'soql_injection': {
                'high': [
                    "URGENT: Utiliser String.escapeSingleQuotes() pour toutes les entrées utilisateur dans les requêtes SOQL",
                    "Implémenter immédiatement une validation stricte des paramètres d'entrée",
                    "Refactoriser les requêtes dynamiques pour éviter la concaténation directe"
                ],
                'medium': [
                    "Utiliser String.escapeSingleQuotes() pour sécuriser les entrées utilisateur",
                    "Éviter la concaténation directe dans les requêtes SOQL dynamiques",
                    "Implémenter une validation des paramètres d'entrée"
                ],
                'low': [
                    "Considérer l'utilisation de String.escapeSingleQuotes() pour plus de sécurité",
                    "Revoir les pratiques de construction de requêtes SOQL"
                ]
            },
            'sharing_violation': {
                'high': [
                    "URGENT: Ajouter explicitement 'with sharing' ou 'without sharing' à toutes les classes",
                    "Auditer immédiatement les permissions d'accès aux données",
                    "Implémenter des contrôles Schema.sObjectType pour vérifier les permissions"
                ],
                'medium': [
                    "Ajouter explicitement 'with sharing' ou 'without sharing' à la classe",
                    "Vérifier les permissions utilisateur avec Schema checks",
                    "Documenter la raison du choix de partage"
                ],
                'low': [
                    "Considérer l'ajout explicite de déclarations de partage",
                    "Revoir la stratégie de partage des données"
                ]
            },
            'performance_issue': {
                'high': [
                    "URGENT: Éliminer immédiatement les opérations DML dans les boucles",
                    "Optimiser les requêtes SOQL avec des index et WHERE clauses efficaces",
                    "Implémenter le traitement en lot pour tous les volumes importants"
                ],
                'medium': [
                    "Éviter les opérations DML dans les boucles",
                    "Optimiser les requêtes SOQL avec des WHERE clauses efficaces",
                    "Utiliser des collections pour le traitement en lot"
                ],
                'low': [
                    "Revoir les patterns de traitement en lot",
                    "Considérer l'optimisation des requêtes"
                ]
            },
            'test_coverage': {
                'high': [
                    "URGENT: Atteindre immédiatement 75%+ de couverture de code",
                    "Créer des tests pour toutes les méthodes publiques et critiques",
                    "Implémenter des tests d'intégration pour les flux complexes"
                ],
                'medium': [
                    "Créer des tests pour toutes les méthodes publiques",
                    "Utiliser @testSetup pour la préparation des données",
                    "Implémenter des tests négatifs pour la gestion d'erreurs"
                ],
                'low': [
                    "Améliorer progressivement la couverture de tests",
                    "Ajouter des tests pour les nouvelles fonctionnalités"
                ]
            }
        }
        
        return base_recommendations.get(issue_type, {}).get(severity, [
            f"Revoir les bonnes pratiques pour {issue_type}",
            "Consulter la documentation Salesforce pour plus de détails"
        ])
    
    def _get_recommendation_fingerprint(self, recommendation: str) -> str:
        """Génère une empreinte pour éviter les doublons de recommandations"""
        
        # Normalisation du texte
        normalized = re.sub(r'[^\w\s]', '', recommendation.lower())
        words = normalized.split()
        
        # Empreinte basée sur les mots-clés principaux
        key_words = [word for word in words if len(word) > 3][:5]
        return "_".join(sorted(key_words))
    
    def _save_knowledge_base(self):
        """Sauvegarde optimisée de la base de connaissances"""
        
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
            
            # Sauvegarde des documents (sans embeddings pour économiser l'espace)
            kb_path = os.path.join(self.cache_dir, 'enhanced_rag_knowledge_base.pkl')
            save_data = {
                'documents': {doc_id: {
                    'id': doc.id,
                    'content': doc.content,
                    'metadata': doc.metadata,
                    'created_at': doc.created_at,
                    'access_count': doc.access_count,
                    'last_accessed': doc.last_accessed,
                    'relevance_boost': doc.relevance_boost
                } for doc_id, doc in self.documents.items()},
                'metrics': {
                    'total_documents': self.metrics.total_documents,
                    'total_chunks': self.metrics.total_chunks,
                    'searches_performed': self.metrics.searches_performed,
                    'cache_hits': self.metrics.cache_hits,
                    'vector_searches': self.metrics.vector_searches,
                    'keyword_searches': self.metrics.keyword_searches,
                    'avg_search_time': self.metrics.avg_search_time,
                    'last_updated': self.metrics.last_updated,
                    'knowledge_categories': self.metrics.knowledge_categories
                },
                'config': self.rag_config,
                'indexes': {
                    'document_index': {k: list(v) for k, v in self.document_index.items()},
                    'category_index': {k: list(v) for k, v in self.category_index.items()}
                }
            }
            
            with builtins.open(kb_path, 'wb') as f:
                pickle.dump(save_data, f)
            
            # Sauvegarde du cache d'embeddings
            embedding_cache_path = os.path.join(self.cache_dir, 'embedding_cache.pkl')
            with builtins.open(embedding_cache_path, 'wb') as f:
                pickle.dump(self.embedding_cache, f)
            
            self.logger.info(f"Base de connaissances améliorée sauvegardée: {len(self.documents)} documents")
        
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde base de connaissances améliorée: {e}")
    
    def _load_knowledge_base(self):
        """Charge la base de connaissances existante avec optimisations"""
        
        try:
            kb_path = os.path.join(self.cache_dir, 'enhanced_rag_knowledge_base.pkl')
            
            if not os.path.exists(kb_path):
                # Essayer l'ancien format
                old_kb_path = os.path.join(self.cache_dir, 'rag_knowledge_base.pkl')
                if os.path.exists(old_kb_path):
                    self._migrate_old_knowledge_base(old_kb_path)
                    return
                
                self.logger.info("Aucune base de connaissances existante trouvée")
                return
            
            with builtins.open(kb_path, 'rb') as f:
                save_data = pickle.load(f)
            
            # Restauration des documents
            for doc_id, doc_data in save_data.get('documents', {}).items():
                document = Document(
                    id=doc_data['id'],
                    content=doc_data['content'],
                    metadata=doc_data['metadata'],
                    created_at=doc_data.get('created_at', datetime.now()),
                    access_count=doc_data.get('access_count', 0),
                    last_accessed=doc_data.get('last_accessed', datetime.now()),
                    relevance_boost=doc_data.get('relevance_boost', 1.0)
                )
                
                # Régénération de l'embedding si possible
                if EMBEDDING_AVAILABLE and self.embedder:
                    embedding = self._get_cached_embedding(document.content)
                    if embedding:
                        document.embedding = embedding
                        self._add_to_vector_index(embedding)
                
                self.documents[doc_id] = document
                self._update_keyword_index(document)
                self._update_category_index(document)
            
            # Restauration des métriques
            metrics_data = save_data.get('metrics', {})
            self.metrics.total_documents = metrics_data.get('total_documents', 0)
            self.metrics.total_chunks = metrics_data.get('total_chunks', 0)
            self.metrics.searches_performed = metrics_data.get('searches_performed', 0)
            self.metrics.cache_hits = metrics_data.get('cache_hits', 0)
            self.metrics.vector_searches = metrics_data.get('vector_searches', 0)
            self.metrics.keyword_searches = metrics_data.get('keyword_searches', 0)
            self.metrics.avg_search_time = metrics_data.get('avg_search_time', 0.0)
            self.metrics.last_updated = metrics_data.get('last_updated')
            self.metrics.knowledge_categories = metrics_data.get('knowledge_categories', 0)
            
            # Restauration des index
            indexes_data = save_data.get('indexes', {})
            if 'document_index' in indexes_data:
                self.document_index = defaultdict(set)
                for k, v in indexes_data['document_index'].items():
                    self.document_index[k] = set(v)
            
            if 'category_index' in indexes_data:
                self.category_index = defaultdict(set)
                for k, v in indexes_data['category_index'].items():
                    self.category_index[k] = set(v)
            
            # Chargement du cache d'embeddings
            self._load_embedding_cache()
            
            self.logger.info(f"Base de connaissances améliorée chargée: {len(self.documents)} documents")
        
        except Exception as e:
            self.logger.error(f"Erreur chargement base de connaissances améliorée: {e}")
    
    def _load_embedding_cache(self):
        """Charge le cache d'embeddings"""
        
        try:
            embedding_cache_path = os.path.join(self.cache_dir, 'embedding_cache.pkl')
            if os.path.exists(embedding_cache_path):
                with builtins.open(embedding_cache_path, 'rb') as f:
                    self.embedding_cache = pickle.load(f)
                self.logger.info(f"Cache d'embeddings chargé: {len(self.embedding_cache)} entrées")
        except Exception as e:
            self.logger.warning(f"Erreur chargement cache d'embeddings: {e}")
            self.embedding_cache = {}
    
    def _migrate_old_knowledge_base(self, old_path: str):
        """Migre l'ancienne base de connaissances vers le nouveau format"""
        
        try:
            with builtins.open(old_path, 'rb') as f:
                old_data = pickle.load(f)
            
            # Migration des documents
            for doc_id, doc_data in old_data.get('documents', {}).items():
                document = Document(
                    id=doc_data['id'],
                    content=doc_data['content'],
                    metadata=doc_data['metadata'],
                    created_at=doc_data.get('created_at', datetime.now())
                )
                
                self.documents[doc_id] = document
                self._update_keyword_index(document)
                self._update_category_index(document)
            
            # Migration des métriques de base
            old_metrics = old_data.get('metrics', {})
            self.metrics.total_documents = old_metrics.get('total_documents', 0)
            self.metrics.total_chunks = old_metrics.get('total_chunks', 0)
            self.metrics.searches_performed = old_metrics.get('searches_performed', 0)
            self.metrics.cache_hits = old_metrics.get('cache_hits', 0)
            
            self.logger.info(f"Migration réussie de l'ancienne base: {len(self.documents)} documents")
            
            # Sauvegarde immédiate du nouveau format
            self._save_knowledge_base()
            
            # Suppression de l'ancien fichier
            os.remove(old_path)
        
        except Exception as e:
            self.logger.error(f"Erreur migration base de connaissances: {e}")
    
    def get_enhanced_metrics(self) -> Dict[str, Any]:
        """Retourne des métriques détaillées du système RAG amélioré"""
        
        with self.lock:
            # Calcul de métriques avancées
            now = datetime.now()
            
            # Documents par catégorie
            docs_by_category = defaultdict(int)
            docs_by_type = defaultdict(int)
            total_access_count = 0
            
            for doc in self.documents.values():
                category = doc.metadata.get('category', 'unknown')
                doc_type = doc.metadata.get('type', 'unknown')
                docs_by_category[category] += 1
                docs_by_type[doc_type] += 1
                total_access_count += doc.access_count
            
            # Taux de cache
            total_searches = self.metrics.searches_performed
            cache_hit_rate = (self.metrics.cache_hits / total_searches * 100) if total_searches > 0 else 0
            
            # Performance moyenne
            vector_vs_keyword_ratio = (
                self.metrics.vector_searches / (self.metrics.vector_searches + self.metrics.keyword_searches) * 100
                if (self.metrics.vector_searches + self.metrics.keyword_searches) > 0 else 0
            )
            
            return {
                'basic_metrics': {
                    'total_documents': self.metrics.total_documents,
                    'total_chunks': self.metrics.total_chunks,
                    'searches_performed': self.metrics.searches_performed,
                    'cache_hits': self.metrics.cache_hits,
                    'cache_hit_rate_percent': round(cache_hit_rate, 2),
                    'avg_search_time_ms': round(self.metrics.avg_search_time * 1000, 2),
                    'last_updated': self.metrics.last_updated.isoformat() if self.metrics.last_updated else None
                },
                'performance_metrics': {
                    'vector_searches': self.metrics.vector_searches,
                    'keyword_searches': self.metrics.keyword_searches,
                    'vector_vs_keyword_ratio_percent': round(vector_vs_keyword_ratio, 2),
                    'embedding_available': EMBEDDING_AVAILABLE,
                    'vector_index_size': self.vector_index.ntotal if self.vector_index else 0,
                    'embedding_cache_size': len(self.embedding_cache),
                    'search_cache_size': len(self.search_cache)
                },
                'content_metrics': {
                    'documents_by_category': dict(docs_by_category),
                    'documents_by_type': dict(docs_by_type),
                    'knowledge_base_categories': self.metrics.knowledge_categories,
                    'total_document_access_count': total_access_count,
                    'avg_access_per_document': round(total_access_count / max(1, len(self.documents)), 2)
                },
                'system_info': {
                    'numpy_available': NUMPY_AVAILABLE,
                    'sentence_transformers_available': SENTENCE_TRANSFORMERS_AVAILABLE,
                    'faiss_available': FAISS_AVAILABLE,
                    'full_rag_available': EMBEDDING_AVAILABLE,
                    'embedding_dimension': self.embedding_dimension,
                    'chunk_size': self.chunk_size,
                    'chunk_overlap': self.chunk_overlap,
                    'top_k': self.top_k,
                    'similarity_threshold': self.similarity_threshold
                }
            }
    
    def optimize_performance(self):
        """Optimise les performances du système RAG"""
        
        with self.lock:
            self.logger.info("Optimisation des performances RAG...")
            
            # Nettoyage du cache expiré
            self._cleanup_expired_cache()
            
            # Optimisation de l'index vectoriel
            if EMBEDDING_AVAILABLE and self.vector_index and self.vector_index.ntotal > 0:
                try:
                    # Ré-entraînement de l'index si nécessaire
                    if not getattr(self.vector_index, 'is_trained', True) and self.vector_index.ntotal >= 100:
                        self.logger.info("Ré-entraînement de l'index vectoriel...")
                        # Entraînement avec des échantillons des documents existants
                        sample_embeddings = []
                        for doc in list(self.documents.values())[:200]:  # Échantillon pour l'entraînement
                            if doc.embedding:
                                sample_embeddings.append(doc.embedding)
                        
                        if len(sample_embeddings) >= self.vector_index.nlist and NUMPY_AVAILABLE:
                            training_data = np.array(sample_embeddings, dtype=np.float32)
                            self.vector_index.train(training_data)
                except Exception as e:
                    self.logger.warning(f"Erreur optimisation index vectoriel: {e}")
            
            # Mise à jour des boosts de pertinence
            self._update_relevance_boosts()
            
            # Consolidation des métriques
            self._consolidate_metrics()
            
            self.logger.info("Optimisation des performances RAG terminée")
    
    def _update_relevance_boosts(self):
        """Met à jour les boosts de pertinence basés sur l'usage"""
        
        now = datetime.now()
        
        for document in self.documents.values():
            # Dégradation du boost dans le temps
            days_since_access = (now - document.last_accessed).days
            
            if days_since_access > 30:
                document.relevance_boost = max(0.8, document.relevance_boost - 0.1)
            elif days_since_access > 7:
                document.relevance_boost = max(0.9, document.relevance_boost - 0.05)
            
            # Boost basé sur l'usage fréquent
            if document.access_count > 10:
                document.relevance_boost = min(1.5, document.relevance_boost + 0.1)
            elif document.access_count > 5:
                document.relevance_boost = min(1.3, document.relevance_boost + 0.05)
    
    def _consolidate_metrics(self):
        """Consolide et optimise les métriques"""
        
        # Recalcul des métriques de base
        self.metrics.total_documents = len(set(
            doc.metadata.get('parent_doc_id', doc.id) for doc in self.documents.values()
        ))
        self.metrics.total_chunks = len(self.documents)
        
        # Nettoyage des métriques anciennes si nécessaire
        if self.metrics.searches_performed > 100000:
            # Reset partiel pour éviter l'overflow
            self.metrics.searches_performed = int(self.metrics.searches_performed * 0.8)
            self.metrics.cache_hits = int(self.metrics.cache_hits * 0.8)
            self.metrics.vector_searches = int(self.metrics.vector_searches * 0.8)
            self.metrics.keyword_searches = int(self.metrics.keyword_searches * 0.8)
    
    def clear_cache(self):
        """Vide tous les caches pour libérer la mémoire"""
        
        with self.lock:
            self.search_cache.clear()
            self.embedding_cache.clear()
            self.logger.info("Caches RAG vidés")
    
    def export_knowledge_stats(self) -> Dict[str, Any]:
        """Exporte des statistiques détaillées sur la base de connaissances"""
        
        with self.lock:
            stats = {
                'overview': {
                    'total_documents': len(self.documents),
                    'total_unique_documents': len(set(
                        doc.metadata.get('parent_doc_id', doc.id) for doc in self.documents.values()
                    )),
                    'avg_chunk_size': sum(len(doc.content) for doc in self.documents.values()) // max(1, len(self.documents)),
                    'creation_date_range': {
                        'earliest': min((doc.created_at for doc in self.documents.values()), default=datetime.now()).isoformat(),
                        'latest': max((doc.created_at for doc in self.documents.values()), default=datetime.now()).isoformat()
                    }
                },
                'content_distribution': {
                    'by_category': {},
                    'by_type': {},
                    'by_priority': {}
                },
                'usage_stats': {
                    'most_accessed_documents': [],
                    'avg_access_count': 0,
                    'recently_accessed': []
                },
                'performance_insights': {
                    'cache_efficiency': round(
                        (self.metrics.cache_hits / max(1, self.metrics.searches_performed)) * 100, 2
                    ),
                    'search_mode_distribution': {
                        'vector_searches': self.metrics.vector_searches,
                        'keyword_searches': self.metrics.keyword_searches
                    }
                }
            }
            
            # Distribution par catégorie/type/priorité
            for doc in self.documents.values():
                category = doc.metadata.get('category', 'unknown')
                doc_type = doc.metadata.get('type', 'unknown')
                priority = doc.metadata.get('priority', 'medium')
                
                stats['content_distribution']['by_category'][category] = stats['content_distribution']['by_category'].get(category, 0) + 1
                stats['content_distribution']['by_type'][doc_type] = stats['content_distribution']['by_type'].get(doc_type, 0) + 1
                stats['content_distribution']['by_priority'][priority] = stats['content_distribution']['by_priority'].get(priority, 0) + 1
            
            # Documents les plus consultés
            sorted_docs = sorted(self.documents.values(), key=lambda d: d.access_count, reverse=True)
            stats['usage_stats']['most_accessed_documents'] = [
                {
                    'id': doc.id,
                    'category': doc.metadata.get('category', 'unknown'),
                    'type': doc.metadata.get('type', 'unknown'),
                    'access_count': doc.access_count,
                    'content_preview': doc.content[:100] + "..." if len(doc.content) > 100 else doc.content
                }
                for doc in sorted_docs[:10]
            ]
            
            # Moyenne d'accès
            if self.documents:
                stats['usage_stats']['avg_access_count'] = sum(doc.access_count for doc in self.documents.values()) / len(self.documents)
            
            # Documents récemment consultés
            recent_docs = sorted(
                [doc for doc in self.documents.values() if doc.access_count > 0],
                key=lambda d: d.last_accessed,
                reverse=True
            )[:5]
            
            stats['usage_stats']['recently_accessed'] = [
                {
                    'id': doc.id,
                    'category': doc.metadata.get('category', 'unknown'),
                    'last_accessed': doc.last_accessed.isoformat(),
                    'content_preview': doc.content[:100] + "..." if len(doc.content) > 100 else doc.content
                }
                for doc in recent_docs
            ]
            
            return stats
    
    def __del__(self):
        """Nettoyage à la destruction avec sauvegarde optimisée"""
        try:
            if hasattr(self, 'documents') and self.documents:
                self._save_knowledge_base()
        except Exception:
            pass  # Ignorer les erreurs de nettoyage


# Factory function pour créer le service RAG approprié
def create_rag_service(config: Dict[str, Any]) -> EnhancedRAGService:
    """Crée une instance du service RAG amélioré"""
    return EnhancedRAGService(config)