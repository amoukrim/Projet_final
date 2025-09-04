"""
Configuration globale pour ApexGuru
Optimisée pour les contraintes hardware spécifiées
"""

import os
import json
import platform
from pathlib import Path

class Config:
    def __init__(self):
        # Dossiers de base
        self.BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.WORK_DIR = os.path.join(self.BASE_DIR, "workspace")
        self.MODELS_DIR = os.path.join(self.BASE_DIR, "models")
        self.PMD_DIR = os.path.join(self.BASE_DIR, "tools", "pmd")
        self.CACHE_DIR = os.path.join(self.BASE_DIR, "cache")
        
        # Configuration hardware optimisée
        self.HARDWARE_CONFIG = {
            'gpu_memory': 2048,  # 2GB GPU
            'ram_memory': 16384,  # 16GB RAM
            'cpu_cores': 8,  # i7-8550U (4 cores, 8 threads)
            'cpu_frequency': 1.8  # 1.8GHz base
        }
        
        # Configuration des modèles LLM
        self.LLM_CONFIG = {
            'code_model': {
                'name': 'qwen2.5-coder:3b',
                'type': 'gguf',
                'context_length': 4096,
                'max_tokens': 2048,
                'temperature': 0.1,
                'top_p': 0.9
            },
            'text_model': {
                'name': 'llama3.2:3b',
                'type': 'gguf',
                'context_length': 4096,
                'max_tokens': 1024,
                'temperature': 0.3,
                'top_p': 0.95
            }
        }
        
        # Configuration PMD
        self.PMD_CONFIG = {
            'version': '7.0.0',
            'rulesets': [
                'apex-bestpractices',
                'apex-security',
                'apex-performance',
                'apex-design',
                'apex-codestyle',
                'apex-documentation'
            ],
            'custom_rules': os.path.join(self.BASE_DIR, "config", "custom_pmd_rules.xml")
        }
        
        # Configuration RAG
        self.RAG_CONFIG = {
            'chunk_size': 1000,
            'chunk_overlap': 200,
            'embedding_model': 'sentence-transformers/all-MiniLM-L6-v2',
            'vector_db': 'faiss',
            'top_k': 5,
            'similarity_threshold': 0.7
        }
        
        # Configuration des agents
        self.AGENT_CONFIG = {
            'max_concurrent_agents': 6,  # Optimisé pour CPU 8 threads (i7-8550U)
            'agent_timeout': 300,  # 5 minutes
            'retry_attempts': 3,
            'memory_per_agent': 2048  # 2GB par agent max
        }
        
        # Configuration traitement parallèle
        self.PARALLEL_CONFIG = {
            'enabled': True,
            'use_processes': True,  # True pour CPU-intensive, False pour I/O-intensive
            'max_workers': 6,  # Optimal pour i7-8550U (8 threads - 2 pour système)
            'chunk_size': 1,  # Tâches traitées par batch
            'dynamic_scaling': True,  # Ajustement automatique selon ressources
            'memory_limit_per_worker': 2048,  # MB par worker
            'timeout_per_task': 180,  # 3 minutes max par tâche
            'priority_scheduling': True,  # Ordonnancement par priorité
            'resource_monitoring': True,  # Monitoring continu des ressources
            'auto_cleanup': True,  # Nettoyage automatique mémoire
            'batch_processing': True,  # Traitement par lots
            'load_balancing': True  # Équilibrage de charge intelligent
        }
        
        # Configuration correction par lot
        self.BATCH_CONFIG = {
            'enabled': True,
            'backup_enabled': True,  # Backup automatique avant corrections
            'max_concurrent_corrections': 10,  # Corrections simultanées max
            'safety_checks': True,  # Vérifications de sécurité
            'dry_run_mode': False,  # Mode simulation (pas de changements réels)
            'auto_conflict_resolution': True,  # Résolution automatique des conflits
            'backup_retention_days': 30,  # Rétention des backups
            'max_corrections_per_batch': 100,  # Limite par lot
            'confidence_threshold': 0.7,  # Seuil de confiance minimum
            'high_risk_confirmation': True,  # Confirmation pour corrections risquées
            'preserve_formatting': True,  # Préservation du formatage
            'validate_syntax': True,  # Validation syntaxique post-correction
            'rollback_on_error': True  # Rollback automatique en cas d'erreur
        }
        
        # Configuration cache et optimisation
        self.CACHE_CONFIG = {
            'enabled': True,
            'max_size': 1024,  # 1GB cache max
            'ttl': 3600,  # 1 heure
            'compression': True
        }
        
        # Métriques d'évaluation RAG
        self.METRICS_CONFIG = {
            'bleu_threshold': 0.4,
            'rouge_threshold': 0.3,
            'response_time_threshold': 30.0,  # secondes
            'memory_usage_threshold': 80.0  # pourcentage
        }
        
        # Extensions de fichiers supportées
        self.SUPPORTED_EXTENSIONS = {
            'apex_classes': ['.cls'],
            'apex_triggers': ['.trigger'],
            'visualforce': ['.page', '.component'],
            'lightning': ['.cmp', '.app'],
            'metadata': ['.xml']
        }
        
        # Configuration logging
        self.LOGGING_CONFIG = {
            'level': 'INFO',
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            'file': os.path.join(self.BASE_DIR, 'logs', 'apexguru.log'),
            'max_size': 10 * 1024 * 1024,  # 10MB
            'backup_count': 5
        }
    
    def get_model_path(self, model_name):
        """Retourne le chemin vers un modèle spécifique"""
        return os.path.join(self.MODELS_DIR, f"{model_name}.gguf")
    
    def check_models_availability(self):
        """Vérifie la disponibilité des modèles requis"""
        models_status = {}
        
        for model_type, config in self.LLM_CONFIG.items():
            model_path = self.get_model_path(config['name'])
            models_status[model_type] = os.path.exists(model_path)
        
        return all(models_status.values())
    
    def get_memory_limits(self):
        """Calcule les limites mémoire optimales"""
        total_ram = self.HARDWARE_CONFIG['ram_memory']
        
        # Réservation système et OS
        system_reserved = total_ram * 0.25  # 25% pour le système
        available_ram = total_ram - system_reserved
        
        # Allocation par composant
        memory_allocation = {
            'llm_models': available_ram * 0.4,  # 40% pour les modèles
            'processing': available_ram * 0.3,  # 30% pour le processing
            'cache': available_ram * 0.2,  # 20% pour le cache
            'overhead': available_ram * 0.1   # 10% overhead
        }
        
        return memory_allocation
    
    def get_cpu_config(self):
        """Configuration optimale CPU"""
        return {
            'max_workers': min(self.HARDWARE_CONFIG['cpu_cores'], 6),
            'thread_pool_size': self.HARDWARE_CONFIG['cpu_cores'] * 2,
            'process_pool_size': max(2, self.HARDWARE_CONFIG['cpu_cores'] // 2)
        }
    
    def save_config(self, filepath=None):
        """Sauvegarde la configuration"""
        if not filepath:
            filepath = os.path.join(self.BASE_DIR, "config.json")
        
        config_data = {
            'hardware': self.HARDWARE_CONFIG,
            'llm': self.LLM_CONFIG,
            'pmd': self.PMD_CONFIG,
            'rag': self.RAG_CONFIG,
            'agents': self.AGENT_CONFIG,
            'cache': self.CACHE_CONFIG,
            'metrics': self.METRICS_CONFIG
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
    
    def load_config(self, filepath=None):
        """Charge la configuration depuis un fichier"""
        if not filepath:
            filepath = os.path.join(self.BASE_DIR, "config.json")
        
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
                
                # Mise à jour des configurations
                self.HARDWARE_CONFIG.update(config_data.get('hardware', {}))
                self.LLM_CONFIG.update(config_data.get('llm', {}))
                self.PMD_CONFIG.update(config_data.get('pmd', {}))
                self.RAG_CONFIG.update(config_data.get('rag', {}))
                self.AGENT_CONFIG.update(config_data.get('agents', {}))
                self.CACHE_CONFIG.update(config_data.get('cache', {}))
                self.METRICS_CONFIG.update(config_data.get('metrics', {}))
    
    def create_directories(self):
        """Création des dossiers nécessaires"""
        directories = [
            self.WORK_DIR,
            self.MODELS_DIR,
            self.PMD_DIR,
            self.CACHE_DIR,
            os.path.join(self.BASE_DIR, 'logs'),
            os.path.join(self.BASE_DIR, 'temp'),
            os.path.join(self.BASE_DIR, 'reports')
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
    
    def get_pmd_command(self, source_dir, output_file):
        """Génère la commande PMD optimisée"""
        if platform.system() == "Windows":
            pmd_executable = os.path.join(self.PMD_DIR, "bin", "pmd.bat")
        else:
            pmd_executable = os.path.join(self.PMD_DIR, "bin", "run.sh")
        
        rulesets = ','.join(self.PMD_CONFIG['rulesets'])
        
        command = [
            pmd_executable,
            "-d", source_dir,
            "-R", rulesets,
            "-f", "json",
            "-r", output_file,
            "--cache", os.path.join(self.CACHE_DIR, "pmd_cache"),
            "--threads", str(self.get_cpu_config()['max_workers'])
        ]
        
        return command
    
    def __str__(self):
        return f"ApexGuru Config - Models: {self.check_models_availability()}, RAM: {self.HARDWARE_CONFIG['ram_memory']}MB"
