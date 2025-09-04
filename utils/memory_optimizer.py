"""
Optimiseur de mémoire pour ApexGuru
Gestion optimisée de la mémoire pour contraintes hardware (2GB GPU, 16GB RAM)
"""

import os
import gc
import psutil
import logging
import threading
import time
from typing import Dict, Any, Optional, List
from datetime import datetime

class MemoryOptimizer:
    """Optimiseur de mémoire adapté aux contraintes hardware"""
    
    def __init__(self):
        self.logger = logging.getLogger("MemoryOptimizer")
        
        # Configuration hardware
        self.total_ram = psutil.virtual_memory().total
        self.gpu_memory = 2 * 1024 * 1024 * 1024  # 2GB GPU
        
        # Limites et seuils
        self.memory_thresholds = {
            'warning': 0.70,    # 70% RAM utilisée
            'critical': 0.85,   # 85% RAM utilisée
            'emergency': 0.95   # 95% RAM utilisée
        }
        
        # Monitoring
        self._monitoring_thread = None
        self._stop_monitoring = threading.Event()
        self._memory_alerts = []
        
        # Cache des processus
        self._process_cache = {}
        self._last_process_scan = 0
        
        # Statistiques
        self.stats = {
            'optimizations_performed': 0,
            'memory_freed_mb': 0,
            'gc_collections': 0,
            'last_optimization': None
        }
        
        self.logger.info(f"Optimiseur mémoire initialisé - RAM: {self.total_ram / (1024**3):.1f}GB")
    
    def start_monitoring(self, interval: int = 30):
        """Démarre le monitoring mémoire en arrière-plan"""
        if self._monitoring_thread is None or not self._monitoring_thread.is_alive():
            self._monitoring_thread = threading.Thread(
                target=self._monitor_memory,
                args=(interval,),
                daemon=True
            )
            self._monitoring_thread.start()
            self.logger.info("Monitoring mémoire démarré")
    
    def stop_monitoring(self):
        """Arrête le monitoring mémoire"""
        if self._monitoring_thread:
            self._stop_monitoring.set()
            self._monitoring_thread.join(timeout=5)
            self.logger.info("Monitoring mémoire arrêté")
    
    def _monitor_memory(self, interval: int):
        """Thread de monitoring continu de la mémoire"""
        while not self._stop_monitoring.wait(interval):
            try:
                memory_info = self.get_memory_usage()
                usage_percent = memory_info['percent']
                
                # Vérification des seuils
                if usage_percent >= self.memory_thresholds['emergency']:
                    self.logger.critical(f"URGENCE MÉMOIRE: {usage_percent:.1f}%")
                    self.emergency_cleanup()
                elif usage_percent >= self.memory_thresholds['critical']:
                    self.logger.warning(f"Mémoire critique: {usage_percent:.1f}%")
                    self.aggressive_cleanup()
                elif usage_percent >= self.memory_thresholds['warning']:
                    self.logger.info(f"Mémoire élevée: {usage_percent:.1f}%")
                    self.gentle_cleanup()
                
                # Nettoyage automatique des alertes anciennes
                self._cleanup_old_alerts()
                
            except Exception as e:
                self.logger.error(f"Erreur monitoring mémoire: {e}")
    
    def get_memory_usage(self) -> Dict[str, Any]:
        """Récupère les informations d'utilisation mémoire"""
        try:
            # Mémoire système
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Mémoire du processus courant
            current_process = psutil.Process()
            process_memory = current_process.memory_info()
            
            return {
                'total': memory.total,
                'available': memory.available,
                'used': memory.used,
                'percent': memory.percent,
                'swap_total': swap.total,
                'swap_used': swap.used,
                'swap_percent': swap.percent,
                'process_rss': process_memory.rss,
                'process_vms': process_memory.vms,
                'process_percent': current_process.memory_percent(),
                'total_gb': memory.total / (1024**3),
                'used_gb': memory.used / (1024**3),
                'available_gb': memory.available / (1024**3),
                'process_mb': process_memory.rss / (1024**2)
            }
        
        except Exception as e:
            self.logger.error(f"Erreur récupération mémoire: {e}")
            return {
                'total': 0, 'available': 0, 'used': 0, 'percent': 0,
                'total_gb': 0, 'used_gb': 0, 'available_gb': 0, 'process_mb': 0
            }
    
    def get_available_memory(self) -> int:
        """Retourne la mémoire disponible en MB"""
        try:
            return int(psutil.virtual_memory().available / (1024**2))
        except Exception:
            return 0
    
    def optimize_for_multi_agent_execution(self):
        """Optimise la mémoire pour l'exécution multi-agents"""
        self.logger.info("Optimisation mémoire pour multi-agents")
        
        try:
            # Nettoyage préventif
            self.aggressive_cleanup()
            
            # Configuration GC optimisée
            gc.set_threshold(500, 10, 10)  # Plus agressif
            
            # Libération mémoire système si possible
            self._try_release_system_memory()
            
            # Statistiques
            self.stats['optimizations_performed'] += 1
            self.stats['last_optimization'] = datetime.now().isoformat()
            
            memory_after = self.get_memory_usage()
            self.logger.info(f"Optimisation terminée - Mémoire disponible: {memory_after['available_gb']:.1f}GB")
        
        except Exception as e:
            self.logger.error(f"Erreur optimisation multi-agents: {e}")
    
    def optimize_before_task(self):
        """Optimisation avant démarrage d'une tâche"""
        self.logger.debug("Optimisation pré-tâche")
        
        try:
            # Nettoyage léger
            self.gentle_cleanup()
            
            # Vérification mémoire disponible
            available_mb = self.get_available_memory()
            
            if available_mb < 2048:  # Moins de 2GB disponible
                self.logger.warning("Mémoire insuffisante, nettoyage agressif")
                self.aggressive_cleanup()
            
        except Exception as e:
            self.logger.error(f"Erreur optimisation pré-tâche: {e}")
    
    def cleanup_after_task(self):
        """Nettoyage après fin de tâche"""
        self.logger.debug("Nettoyage post-tâche")
        
        try:
            # Nettoyage des variables temporaires
            self.gentle_cleanup()
            
            # Force garbage collection
            collected = gc.collect()
            self.stats['gc_collections'] += 1
            
            self.logger.debug(f"Nettoyage terminé - {collected} objets collectés")
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage post-tâche: {e}")
    
    def cleanup_after_multi_agent_execution(self):
        """Nettoyage après exécution multi-agents"""
        self.logger.info("Nettoyage post multi-agents")
        
        try:
            # Nettoyage complet
            self.aggressive_cleanup()
            
            # Réinitialisation des seuils GC
            gc.set_threshold(700, 10, 10)
            
            # Statistiques finales
            memory_info = self.get_memory_usage()
            self.logger.info(f"Nettoyage final - Mémoire utilisée: {memory_info['percent']:.1f}%")
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage post multi-agents: {e}")
    
    def gentle_cleanup(self):
        """Nettoyage léger de la mémoire"""
        try:
            memory_before = self.get_memory_usage()
            
            # Garbage collection standard
            collected = gc.collect()
            
            memory_after = self.get_memory_usage()
            freed_mb = (memory_before['used'] - memory_after['used']) / (1024**2)
            
            if freed_mb > 0:
                self.stats['memory_freed_mb'] += freed_mb
                self.logger.debug(f"Nettoyage léger: {freed_mb:.1f}MB libérés")
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage léger: {e}")
    
    def aggressive_cleanup(self):
        """Nettoyage agressif de la mémoire"""
        try:
            memory_before = self.get_memory_usage()
            
            # Garbage collection forcé multiple
            for generation in range(3):
                gc.collect(generation)
            
            # Nettoyage des références circulaires
            gc.set_debug(gc.DEBUG_LEAK)
            collected = gc.collect()
            gc.set_debug(0)
            
            # Tentative de compactage mémoire
            try:
                import ctypes
                if hasattr(ctypes, 'windll'):
                    ctypes.windll.kernel32.SetProcessWorkingSetSize(-1, -1, -1)
            except Exception:
                pass
            
            memory_after = self.get_memory_usage()
            freed_mb = (memory_before['used'] - memory_after['used']) / (1024**2)
            
            if freed_mb > 0:
                self.stats['memory_freed_mb'] += freed_mb
                self.logger.info(f"Nettoyage agressif: {freed_mb:.1f}MB libérés, {collected} objets collectés")
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage agressif: {e}")
    
    def emergency_cleanup(self):
        """Nettoyage d'urgence en cas de mémoire critique"""
        self.logger.critical("NETTOYAGE D'URGENCE MÉMOIRE")
        
        try:
            memory_before = self.get_memory_usage()
            
            # Nettoyage très agressif
            for _ in range(3):
                self.aggressive_cleanup()
                time.sleep(0.1)
            
            # Tentative de libération système
            self._try_release_system_memory()
            
            # Alerte système
            self._add_memory_alert('emergency', memory_before['percent'])
            
            memory_after = self.get_memory_usage()
            freed_mb = (memory_before['used'] - memory_after['used']) / (1024**2)
            
            self.logger.critical(f"Nettoyage d'urgence terminé: {freed_mb:.1f}MB libérés")
            
            # Si toujours critique, recommandations
            if memory_after['percent'] >= self.memory_thresholds['critical']:
                self.logger.critical("MÉMOIRE TOUJOURS CRITIQUE - Arrêt recommandé")
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage d'urgence: {e}")
    
    def free_unused_memory(self):
        """Libère la mémoire non utilisée"""
        try:
            memory_before = self.get_memory_usage()
            
            # Nettoyage sélectif des modules
            self._cleanup_module_cache()
            
            # Garbage collection ciblé
            gc.collect()
            
            # Compactage si disponible
            self._try_memory_compaction()
            
            memory_after = self.get_memory_usage()
            freed_mb = (memory_before['used'] - memory_after['used']) / (1024**2)
            
            if freed_mb > 0:
                self.stats['memory_freed_mb'] += freed_mb
                self.logger.debug(f"Mémoire libérée: {freed_mb:.1f}MB")
            
            return freed_mb
        
        except Exception as e:
            self.logger.error(f"Erreur libération mémoire: {e}")
            return 0
    
    def _cleanup_module_cache(self):
        """Nettoie le cache des modules Python"""
        try:
            import sys
            
            # Nettoyage cache d'import
            if hasattr(sys, '_getframe'):
                # Nettoyage sécurisé des modules non essentiels
                modules_to_clean = []
                for module_name in list(sys.modules.keys()):
                    if any(pattern in module_name for pattern in ['__pycache__', 'test_', '_test']):
                        modules_to_clean.append(module_name)
                
                for module_name in modules_to_clean:
                    if module_name in sys.modules:
                        del sys.modules[module_name]
        
        except Exception as e:
            self.logger.warning(f"Erreur nettoyage cache modules: {e}")
    
    def _try_memory_compaction(self):
        """Tentative de compactage mémoire"""
        try:
            # Méthodes de compactage selon l'OS
            if os.name == 'nt':  # Windows
                try:
                    import ctypes
                    ctypes.windll.psapi.EmptyWorkingSet(-1)
                except Exception:
                    pass
            else:  # Unix-like
                try:
                    # Tentative de compactage avec malloc_trim (si disponible)
                    import ctypes
                    libc = ctypes.CDLL("libc.so.6")
                    libc.malloc_trim(0)
                except Exception:
                    pass
        
        except Exception as e:
            self.logger.debug(f"Compactage mémoire non disponible: {e}")
    
    def _try_release_system_memory(self):
        """Tentative de libération mémoire système"""
        try:
            if os.name == 'nt':  # Windows
                try:
                    import ctypes
                    # SetProcessWorkingSetSize pour libérer la mémoire
                    handle = ctypes.windll.kernel32.GetCurrentProcess()
                    ctypes.windll.kernel32.SetProcessWorkingSetSize(handle, -1, -1)
                except Exception:
                    pass
        
        except Exception as e:
            self.logger.debug(f"Libération système non disponible: {e}")
    
    def _add_memory_alert(self, level: str, usage_percent: float):
        """Ajoute une alerte mémoire"""
        alert = {
            'timestamp': datetime.now(),
            'level': level,
            'usage_percent': usage_percent,
            'available_mb': self.get_available_memory()
        }
        
        self._memory_alerts.append(alert)
        
        # Limiter le nombre d'alertes stockées
        if len(self._memory_alerts) > 100:
            self._memory_alerts = self._memory_alerts[-50:]
    
    def _cleanup_old_alerts(self):
        """Nettoie les anciennes alertes"""
        try:
            cutoff_time = datetime.now()
            cutoff_time = cutoff_time.replace(hour=cutoff_time.hour - 1)  # 1 heure
            
            self._memory_alerts = [
                alert for alert in self._memory_alerts
                if alert['timestamp'] > cutoff_time
            ]
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage alertes: {e}")
    
    def get_memory_alerts(self) -> List[Dict[str, Any]]:
        """Retourne les alertes mémoire récentes"""
        return [
            {
                'timestamp': alert['timestamp'].isoformat(),
                'level': alert['level'],
                'usage_percent': alert['usage_percent'],
                'available_mb': alert['available_mb']
            }
            for alert in self._memory_alerts[-20:]  # 20 dernières alertes
        ]
    
    def estimate_memory_requirement(self, task_type: str, file_count: int = 1) -> int:
        """Estime les besoins mémoire pour une tâche"""
        # Estimations basées sur le type de tâche et le nombre de fichiers
        base_requirements = {
            'audit': 512,      # 512MB base pour audit
            'correction': 768, # 768MB pour corrections
            'documentation': 256, # 256MB pour documentation
            'test': 512,       # 512MB pour génération tests
            'llm_analysis': 1024  # 1GB pour analyse LLM
        }
        
        base_mb = base_requirements.get(task_type, 512)
        
        # Facteur de multiplication selon le nombre de fichiers
        file_factor = min(file_count * 50, 500)  # Max 500MB supplémentaires
        
        estimated_mb = base_mb + file_factor
        
        self.logger.debug(f"Estimation mémoire {task_type}: {estimated_mb}MB pour {file_count} fichiers")
        
        return estimated_mb
    
    def check_memory_availability(self, required_mb: int) -> Dict[str, Any]:
        """Vérifie la disponibilité mémoire pour une exigence donnée"""
        available_mb = self.get_available_memory()
        memory_info = self.get_memory_usage()
        
        result = {
            'available_mb': available_mb,
            'required_mb': required_mb,
            'sufficient': available_mb >= required_mb,
            'usage_percent': memory_info['percent'],
            'recommendation': 'ok'
        }
        
        if not result['sufficient']:
            shortage_mb = required_mb - available_mb
            result['shortage_mb'] = shortage_mb
            
            if memory_info['percent'] > self.memory_thresholds['critical']:
                result['recommendation'] = 'emergency_cleanup_required'
            elif memory_info['percent'] > self.memory_thresholds['warning']:
                result['recommendation'] = 'cleanup_recommended'
            else:
                result['recommendation'] = 'wait_or_cleanup'
        
        return result
    
    def get_optimization_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques d'optimisation"""
        memory_info = self.get_memory_usage()
        
        return {
            **self.stats,
            'current_memory': {
                'used_percent': memory_info['percent'],
                'available_gb': memory_info['available_gb'],
                'process_mb': memory_info['process_mb']
            },
            'thresholds': self.memory_thresholds,
            'recent_alerts': len([
                alert for alert in self._memory_alerts
                if (datetime.now() - alert['timestamp']).seconds < 300  # 5 minutes
            ]),
            'monitoring_active': self._monitoring_thread and self._monitoring_thread.is_alive()
        }
    
    def optimize_for_model_loading(self, model_size_mb: int) -> bool:
        """Optimise la mémoire pour le chargement d'un modèle"""
        self.logger.info(f"Optimisation pour modèle de {model_size_mb}MB")
        
        try:
            # Vérification disponibilité
            check_result = self.check_memory_availability(model_size_mb + 512)  # +512MB buffer
            
            if not check_result['sufficient']:
                self.logger.warning(f"Mémoire insuffisante pour modèle, nettoyage requis")
                self.aggressive_cleanup()
                
                # Re-vérification après nettoyage
                check_result = self.check_memory_availability(model_size_mb + 512)
                
                if not check_result['sufficient']:
                    self.logger.error(f"Impossible de libérer assez de mémoire pour le modèle")
                    return False
            
            # Optimisations spécifiques pour modèles
            self._optimize_for_large_allocation()
            
            return True
        
        except Exception as e:
            self.logger.error(f"Erreur optimisation modèle: {e}")
            return False
    
    def _optimize_for_large_allocation(self):
        """Optimisations pour les allocations importantes"""
        try:
            # Compactage mémoire préalable
            self._try_memory_compaction()
            
            # Configuration GC pour réduire la fragmentation
            gc.set_threshold(100, 5, 5)
            
            # Nettoyage préventif
            for _ in range(2):
                gc.collect()
                time.sleep(0.05)
        
        except Exception as e:
            self.logger.error(f"Erreur optimisation allocation: {e}")
    
    def __del__(self):
        """Nettoyage à la destruction"""
        try:
            self.stop_monitoring()
        except Exception:
            pass
