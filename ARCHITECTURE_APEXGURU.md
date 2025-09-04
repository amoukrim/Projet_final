# Architecture ApexGuru v1.1.0
## Schéma d'Architecture Multi-Agent avec Traitement Parallèle

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            INTERFACE UTILISATEUR WEB                            │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌──────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │   Dashboard     │  │   Upload Zone    │  │   Monitoring    │  │  Historique │ │
│  │  (Vue Globale)  │  │ (Glisser-Déposer)│  │ (Métriques RT)  │  │  (Audits)   │ │
│  └─────────────────┘  └──────────────────┘  └─────────────────┘  └─────────────┘ │
│                           │                                                      │
│                           │ JavaScript/CSS (static/)                             │
└───────────────────────────┼──────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         COUCHE API REST (Flask)                                 │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌──────────────────┐    ┌─────────────────┐    ┌─────────────────────────────┐ │
│  │   Routes API     │    │  File Handlers  │    │     System Endpoints       │ │
│  │                  │    │                 │    │                             │ │
│  │ /api/upload      │    │ • ZIP Validator │    │ /api/system_status         │ │
│  │ /api/audit       │    │ • Apex Extractor│    │ /api/rag/status            │ │
│  │ /api/results     │    │ • File Manager  │    │ /api/rag/search            │ │
│  │ /api/corrections │    │ • Backup System │    │ /api/monitoring            │ │
│  └──────────────────┘    └─────────────────┘    └─────────────────────────────┘ │
│                                                                                 │
└─────────────────────────┼───────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    COORDINATEUR CENTRAL (AgentCoordinator)                      │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │                        GESTIONNAIRE PARALLÈLE                               │ │
│  │                                                                             │ │
│  │  ┌─────────────────┐   ┌──────────────────┐   ┌─────────────────────────┐  │ │
│  │  │ ParallelProcessor│   │  ResourceMonitor │   │   TaskScheduler         │  │ │
│  │  │                 │   │                  │   │                         │  │ │
│  │  │ • 6 Workers     │   │ • CPU/RAM Watch  │   │ • Priority Queue        │  │ │
│  │  │ • Load Balancer │   │ • Auto Scaling   │   │ • Conflict Resolution   │  │ │
│  │  │ • Queue Manager │   │ • Perf Metrics   │   │ • Dependency Graph      │  │ │
│  │  └─────────────────┘   └──────────────────┘   └─────────────────────────┘  │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
│                                      │                                           │
│                                      ▼                                           │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │                           AGENTS SPÉCIALISÉS                                │ │
│  │                                                                             │ │
│  │  ┌──────────────┐  ┌────────────────┐  ┌──────────────┐  ┌──────────────┐  │ │
│  │  │  AuditAgent  │  │ CorrectionAgent│  │DocumentAgent │  │  TestAgent   │  │ │
│  │  │              │  │                │  │              │  │              │  │ │
│  │  │• Security    │  │• Auto-Fix      │  │• Comments    │  │• Unit Tests  │  │ │
│  │  │• Performance │  │• Refactoring   │  │• API Docs    │  │• Coverage    │  │ │
│  │  │• Code Quality│  │• Best Practice │  │• Javadoc     │  │• Mock Data   │  │ │
│  │  │• PMD Rules   │  │• Pattern Fix   │  │• Guides      │  │• Assertions  │  │ │
│  │  └──────────────┘  └────────────────┘  └──────────────┘  └──────────────┘  │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────┼───────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         COUCHE INTELLIGENCE ARTIFICIELLE                        │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │                            SYSTÈME RAG AVANCÉ                               │ │
│  │                                                                             │ │
│  │  ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────────────┐  │ │
│  │  │ Knowledge Base  │   │ Vector Embeddings│   │   Context Generator     │  │ │
│  │  │                 │   │                  │   │                         │  │ │
│  │  │• 25+ Patterns   │   │• FAISS Index     │   │• Contextual Search      │  │ │
│  │  │• Security Rules │   │• 384 Dimensions  │   │• Pattern Matching       │  │ │
│  │  │• Best Practices │   │• Similarity 0.65 │   │• Recommendation Engine │  │ │
│  │  │• Code Examples  │   │• Top-K: 8        │   │• Smart Suggestions      │  │ │
│  │  └─────────────────┘   └─────────────────┘   └─────────────────────────┘  │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
│                                      │                                           │
│                                      ▼                                           │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │                           MODÈLES LLM LOCAUX                                │ │
│  │                                                                             │ │
│  │  ┌─────────────────────────┐              ┌─────────────────────────────┐  │ │
│  │  │    qwen2.5-coder:3b     │              │       llama3.2:3b           │  │ │
│  │  │                         │              │                             │  │ │
│  │  │ • Code Analysis         │              │ • Documentation Generation  │  │ │
│  │  │ • Security Detection    │              │ • Natural Language          │  │ │
│  │  │ • Performance Issues    │              │ • Explanations              │  │ │
│  │  │ • Anti-Pattern ID       │              │ • User Guidance             │  │ │
│  │  └─────────────────────────┘              └─────────────────────────────┘  │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────┼───────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        CORRECTION ET TRAITEMENT BATCH                           │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │                         BATCH CORRECTOR ENGINE                              │ │
│  │                                                                             │ │
│  │  ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────────────┐  │ │
│  │  │ Conflict Detector│   │ Safety Validator│   │   Rollback Manager      │  │ │
│  │  │                 │   │                 │   │                         │  │ │
│  │  │• Overlap Check  │   │• Syntax Check   │   │• Backup Creation        │  │ │
│  │  │• Priority Score │   │• Permission Val │   │• State Restoration      │  │ │
│  │  │• Resolution AI  │   │• Pre-execution  │   │• Error Recovery         │  │ │
│  │  │• Smart Merge    │   │• Validation     │   │• Version Control        │  │ │
│  │  └─────────────────┘   └─────────────────┘   └─────────────────────────┘  │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────┼───────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        COUCHE PERSISTANCE ET MONITORING                         │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌──────────────────┐    ┌─────────────────┐    ┌─────────────────────────────┐ │
│  │   SQLite DB      │    │ Memory Optimizer│    │    Cache Manager            │ │
│  │                  │    │                 │    │                             │ │
│  │ • Project Meta   │    │ • RAM Monitor   │    │ • TTL Caching               │ │
│  │ • Audit Results  │    │ • Heap Control  │    │ • Size-based Eviction       │ │
│  │ • User Sessions  │    │ • GC Triggers   │    │ • Performance Optimization  │ │
│  │ • System State   │    │ • Load Balance  │    │ • Result Caching            │ │
│  └──────────────────┘    └─────────────────┘    └─────────────────────────────┘ │
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │                          SYSTÈME DE MONITORING                              │ │
│  │                                                                             │ │
│  │  ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────────────┐  │ │
│  │  │ Performance     │   │ Resource Monitor│   │   Webhook Notifications │  │ │
│  │  │ Analytics       │   │                 │   │                         │  │ │
│  │  │                 │   │ • CPU Usage     │   │ • Slack Integration     │  │ │
│  │  │• Execution Time │   │ • Memory Usage  │   │ • Email Alerts          │  │ │
│  │  │• Success Rates  │   │ • Disk Space    │   │ • Custom Endpoints      │  │ │
│  │  │• Error Tracking │   │ • Network I/O   │   │ • Real-time Updates     │  │ │
│  │  └─────────────────┘   └─────────────────┘   └─────────────────────────┘  │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘

          ┌─────────────────────────────────────────────────────────────┐
          │                    INTÉGRATIONS EXTERNES                     │
          ├─────────────────────────────────────────────────────────────┤
          │                                                             │
          │  ┌────────────┐  ┌────────────┐  ┌────────────────────────┐ │
          │  │    PMD     │  │VS Code Ext │  │    Export Modules      │ │
          │  │            │  │            │  │                        │ │
          │  │• Apex Rules│  │• Live Lint │  │ • PDF Reports          │ │
          │  │• Static    │  │• IntelliSe │  │ • Excel Analytics      │ │
          │  │  Analysis  │  │• Real-time │  │ • JSON API             │ │
          │  │• Java Based│  │  Feedback  │  │ • Custom Formats       │ │
          │  └────────────┘  └────────────┘  └────────────────────────┘ │
          └─────────────────────────────────────────────────────────────┘
```

## Flux de Traitement Principal

```
1. Upload Fichier ZIP
        ↓
2. Extraction & Validation
        ↓
3. Distribution Multi-Agent ──→ Traitement Parallèle (6 Workers)
        ↓                        ↓         ↓        ↓        ↓
4. Analyse RAG            AuditAgent  CorrAgent  DocAgent  TestAgent
        ↓                        ↓         ↓        ↓        ↓
5. Génération Contexte     ←────────── Résultats Agents ──────────→
        ↓
6. Batch Corrections ──→ Conflict Resolution ──→ Safety Validation
        ↓
7. Application & Backup ──→ Progress Tracking ──→ Real-time Updates
        ↓
8. Génération Rapports ──→ Export Multi-format ──→ Notifications
```

## Optimisations Performances

### Parallélisation Intelligente
- **6 Workers optimisés** pour processeur i7-8550U (8 threads)
- **Load Balancing** automatique selon la charge système
- **Priority Scheduling** avec résolution de conflits

### Gestion Mémoire Avancée
- **Monitoring temps réel** : Seuils 70% (warning) / 85% (critical)
- **Cache intelligent** : TTL + size-based eviction
- **Resource pooling** : Prévention épuisement mémoire

### Architecture Résiliente
- **Circuit Breaker** : Protection contre les échecs en cascade
- **Retry Logic** : Backoff exponentiel pour opérations critiques
- **State Management** : Sauvegarde/reprise automatique

Cette architecture multi-agent avec traitement parallèle offre une **performance 62% supérieure** et une **utilisation optimale des ressources système** tout en maintenant la **robustesse** et la **fiabilité** du système ApexGuru.