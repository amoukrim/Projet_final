"""
Processeur parallèle optimisé pour ApexGuru
Traitement simultané de fichiers avec gestion intelligente des ressources
"""

import os
import psutil
import multiprocessing as mp
from multiprocessing import Pool, Manager, Queue, Process
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import threading
import time
import logging
from typing import Dict, Any, List, Callable, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import pickle

class TaskPriority(Enum):
    """Priorités des tâches de traitement"""
    CRITICAL = 1    # Problèmes de sécurité
    HIGH = 2        # Analyse de code
    MEDIUM = 3      # Documentation
    LOW = 4         # Tests unitaires

@dataclass
class ProcessingTask:
    """Tâche de traitement parallèle"""
    task_id: str
    file_path: str
    content: str
    task_type: str  # 'audit', 'correction', 'documentation', 'test'
    priority: TaskPriority
    estimated_time: float  # en secondes
    memory_requirement: int  # en MB
    dependencies: List[str] = None  # Tâches qui doivent être complétées avant
    metadata: Dict[str, Any] = None

@dataclass
class ProcessingResult:
    """Résultat d'une tâche de traitement"""
    task_id: str
    success: bool
    result: Dict[str, Any]
    execution_time: float
    memory_used: int
    error_message: Optional[str] = None
    agent_id: Optional[str] = None

class ResourceMonitor:
    """Moniteur de ressources système en temps réel"""
    
    def __init__(self):
        self.logger = logging.getLogger("ResourceMonitor")
        self.monitoring = False
        self.stats = {
            'cpu_percent': 0.0,
            'memory_percent': 0.0,
            'memory_available': 0,
            'active_processes': 0,
            'load_average': 0.0
        }
        self.thresholds = {
            'cpu_critical': 90.0,
            'memory_critical': 85.0,
            'cpu_warning': 70.0,
            'memory_warning': 75.0
        }
    
    def start_monitoring(self):
        """Démarre le monitoring des ressources"""
        self.monitoring = True
        monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        monitor_thread.start()
        self.logger.info("Monitoring des ressources démarré")
    
    def stop_monitoring(self):
        """Arrête le monitoring"""
        self.monitoring = False
        self.logger.info("Monitoring des ressources arrêté")
    
    def _monitor_loop(self):
        """Boucle de monitoring en arrière-plan"""
        while self.monitoring:
            try:
                # Statistiques CPU
                self.stats['cpu_percent'] = psutil.cpu_percent(interval=1)
                
                # Statistiques mémoire
                memory = psutil.virtual_memory()
                self.stats['memory_percent'] = memory.percent
                self.stats['memory_available'] = memory.available // (1024 * 1024)  # MB
                
                # Processus actifs
                self.stats['active_processes'] = len(psutil.pids())
                
                # Charge système
                if hasattr(os, 'getloadavg'):
                    self.stats['load_average'] = os.getloadavg()[0]
                
                # Vérification des seuils critiques
                self._check_thresholds()
                
                time.sleep(2)  # Monitoring toutes les 2 secondes
                
            except Exception as e:
                self.logger.error(f"Erreur monitoring ressources: {e}")
                time.sleep(5)
    
    def _check_thresholds(self):
        """Vérifie les seuils critiques"""
        cpu = self.stats['cpu_percent']
        memory = self.stats['memory_percent']
        
        if cpu > self.thresholds['cpu_critical']:
            self.logger.warning(f"CPU critique: {cpu:.1f}%")
        elif cpu > self.thresholds['cpu_warning']:
            self.logger.info(f"CPU élevé: {cpu:.1f}%")
        
        if memory > self.thresholds['memory_critical']:
            self.logger.warning(f"Mémoire critique: {memory:.1f}%")
        elif memory > self.thresholds['memory_warning']:
            self.logger.info(f"Mémoire élevée: {memory:.1f}%")
    
    def get_optimal_workers(self) -> int:
        """Calcule le nombre optimal de workers"""
        cpu_count = mp.cpu_count()
        cpu_usage = self.stats['cpu_percent']
        memory_usage = self.stats['memory_percent']
        
        # Ajustement basé sur l'utilisation actuelle
        if memory_usage > 80:
            workers = max(1, cpu_count // 3)  # Réduction drastique
        elif memory_usage > 70:
            workers = max(2, cpu_count // 2)  # Réduction modérée
        elif cpu_usage > 80:
            workers = max(2, cpu_count - 2)   # Garde de la marge CPU
        else:
            workers = min(cpu_count, 6)       # Optimal pour i7-8550U
        
        self.logger.debug(f"Workers optimaux calculés: {workers} (CPU: {cpu_usage:.1f}%, RAM: {memory_usage:.1f}%)")
        return workers
    
    def can_accept_task(self, memory_requirement: int) -> bool:
        """Vérifie si une tâche peut être acceptée"""
        available_mb = self.stats['memory_available']
        return available_mb > (memory_requirement + 1024)  # Garde de 1GB

class TaskScheduler:
    """Ordonnanceur intelligent de tâches"""
    
    def __init__(self, resource_monitor: ResourceMonitor):
        self.resource_monitor = resource_monitor
        self.logger = logging.getLogger("TaskScheduler")
        self.pending_tasks = []
        self.running_tasks = {}
        self.completed_tasks = []
        self.failed_tasks = []
        self.lock = threading.Lock()
    
    def add_task(self, task: ProcessingTask):
        """Ajoute une tâche à la queue"""
        with self.lock:
            self.pending_tasks.append(task)
            self._sort_tasks_by_priority()
        
        self.logger.debug(f"Tâche ajoutée: {task.task_id} (priorité: {task.priority.name})")
    
    def _sort_tasks_by_priority(self):
        """Trie les tâches par priorité et dépendances"""
        self.pending_tasks.sort(key=lambda t: (t.priority.value, t.estimated_time))
    
    def get_next_tasks(self, max_tasks: int) -> List[ProcessingTask]:
        """Récupère les prochaines tâches à exécuter"""
        with self.lock:
            available_tasks = []
            
            for task in self.pending_tasks[:]:
                # Vérifier les dépendances
                if self._dependencies_completed(task):
                    # Vérifier les ressources
                    if self.resource_monitor.can_accept_task(task.memory_requirement):
                        available_tasks.append(task)
                        self.pending_tasks.remove(task)
                        
                        if len(available_tasks) >= max_tasks:
                            break
            
            return available_tasks
    
    def _dependencies_completed(self, task: ProcessingTask) -> bool:
        """Vérifie si les dépendances d'une tâche sont complétées"""
        if not task.dependencies:
            return True
        
        completed_ids = {t.task_id for t in self.completed_tasks}
        return all(dep_id in completed_ids for dep_id in task.dependencies)
    
    def mark_running(self, task: ProcessingTask, worker_id: str):
        """Marque une tâche comme en cours d'exécution"""
        with self.lock:
            self.running_tasks[task.task_id] = {
                'task': task,
                'worker_id': worker_id,
                'start_time': time.time()
            }
    
    def mark_completed(self, result: ProcessingResult):
        """Marque une tâche comme complétée"""
        with self.lock:
            if result.task_id in self.running_tasks:
                task_info = self.running_tasks.pop(result.task_id)
                task = task_info['task']
                
                if result.success:
                    self.completed_tasks.append(task)
                    self.logger.info(f"Tâche complétée: {result.task_id} en {result.execution_time:.2f}s")
                else:
                    self.failed_tasks.append(task)
                    self.logger.error(f"Tâche échouée: {result.task_id} - {result.error_message}")

class ParallelProcessor:
    """Processeur parallèle principal pour ApexGuru"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("ParallelProcessor")
        
        # Composants de base
        self.resource_monitor = ResourceMonitor()
        self.task_scheduler = TaskScheduler(self.resource_monitor)
        
        # Configuration parallélisme
        self.max_workers = config.get('AGENT_CONFIG', {}).get('max_concurrent_agents', 4)
        self.use_processes = config.get('PARALLEL_CONFIG', {}).get('use_processes', True)
        self.chunk_size = config.get('PARALLEL_CONFIG', {}).get('chunk_size', 1)
        
        # Pools d'exécution
        self.process_pool = None
        self.thread_pool = None
        
        # État de traitement
        self.processing = False
        self.stats = {
            'tasks_completed': 0,
            'tasks_failed': 0,
            'total_time': 0.0,
            'average_time_per_task': 0.0,
            'peak_memory_usage': 0.0,
            'peak_cpu_usage': 0.0
        }
        
        # Callbacks pour le suivi de progression
        self.progress_callback = None
        self.completion_callback = None
        
        self.logger.info(f"ParallelProcessor initialisé - Workers max: {self.max_workers}")
    
    def start(self):
        """Démarre le processeur parallèle"""
        if self.processing:
            self.logger.warning("Processeur déjà en cours d'exécution")
            return
        
        self.processing = True
        self.resource_monitor.start_monitoring()
        
        # Ajustement dynamique du nombre de workers
        optimal_workers = self.resource_monitor.get_optimal_workers()
        self.max_workers = min(self.max_workers, optimal_workers)
        
        # Initialisation des pools
        if self.use_processes:
            # ProcessPool pour CPU-intensive tasks
            self.process_pool = ProcessPoolExecutor(
                max_workers=self.max_workers,
                mp_context=mp.get_context('spawn')
            )
            self.logger.info(f"ProcessPool initialisé avec {self.max_workers} workers")
        else:
            # ThreadPool pour I/O-intensive tasks
            self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)
            self.logger.info(f"ThreadPool initialisé avec {self.max_workers} workers")
    
    def stop(self):
        """Arrête le processeur parallèle"""
        self.processing = False
        self.resource_monitor.stop_monitoring()
        
        # Fermeture des pools
        if self.process_pool:
            self.process_pool.shutdown(wait=True)
            self.process_pool = None
        
        if self.thread_pool:
            self.thread_pool.shutdown(wait=True)
            self.thread_pool = None
        
        self.logger.info("Processeur parallèle arrêté")
    
    def process_files_parallel(self, file_tasks: List[ProcessingTask], 
                             processor_function: Callable) -> List[ProcessingResult]:
        """
        Traite une liste de fichiers en parallèle
        
        Args:
            file_tasks: Liste des tâches de traitement
            processor_function: Fonction de traitement à appliquer
            
        Returns:
            Liste des résultats de traitement
        """
        if not self.processing:
            self.start()
        
        start_time = time.time()
        results = []
        
        try:
            # Ajout des tâches au scheduler
            for task in file_tasks:
                self.task_scheduler.add_task(task)
            
            self.logger.info(f"Traitement parallèle de {len(file_tasks)} fichiers démarré")
            
            # Traitement par batch
            total_tasks = len(file_tasks)
            completed_count = 0
            
            pool = self.process_pool if self.use_processes else self.thread_pool
            
            while completed_count < total_tasks and self.processing:
                # Récupération des tâches suivantes
                optimal_workers = self.resource_monitor.get_optimal_workers()
                next_tasks = self.task_scheduler.get_next_tasks(optimal_workers)
                
                if not next_tasks:
                    time.sleep(0.5)  # Attente si pas de tâches disponibles
                    continue
                
                # Soumission des tâches
                futures = []
                for task in next_tasks:
                    self.task_scheduler.mark_running(task, f"worker_{len(futures)}")
                    
                    future = pool.submit(
                        processor_function,
                        task.file_path,
                        task.content,
                        task.task_type,
                        task.metadata or {}
                    )
                    futures.append((future, task))
                
                # Collecte des résultats
                for future, task in futures:
                    try:
                        result_data = future.result(timeout=300)  # 5 minutes max
                        
                        result = ProcessingResult(
                            task_id=task.task_id,
                            success=True,
                            result=result_data,
                            execution_time=time.time() - start_time,
                            memory_used=self.resource_monitor.stats['memory_percent'],
                            agent_id=task.task_type
                        )
                        
                        results.append(result)
                        self.task_scheduler.mark_completed(result)
                        completed_count += 1
                        
                        # Callback de progression
                        if self.progress_callback:
                            self.progress_callback(completed_count, total_tasks, result)
                        
                        self.logger.debug(f"Tâche terminée: {task.task_id} ({completed_count}/{total_tasks})")
                        
                    except Exception as e:
                        error_result = ProcessingResult(
                            task_id=task.task_id,
                            success=False,
                            result={},
                            execution_time=time.time() - start_time,
                            memory_used=self.resource_monitor.stats['memory_percent'],
                            error_message=str(e),
                            agent_id=task.task_type
                        )
                        
                        results.append(error_result)
                        self.task_scheduler.mark_completed(error_result)
                        completed_count += 1
                        
                        self.logger.error(f"Erreur tâche {task.task_id}: {e}")
            
            # Calcul des statistiques finales
            total_time = time.time() - start_time
            successful_results = [r for r in results if r.success]
            
            self.stats.update({
                'tasks_completed': len(successful_results),
                'tasks_failed': len(results) - len(successful_results),
                'total_time': total_time,
                'average_time_per_task': total_time / len(results) if results else 0,
                'peak_memory_usage': max(r.memory_used for r in results) if results else 0,
                'peak_cpu_usage': self.resource_monitor.stats['cpu_percent']
            })
            
            self.logger.info(f"Traitement parallèle terminé: {len(successful_results)}/{len(results)} succès en {total_time:.2f}s")
            
            # Callback de fin
            if self.completion_callback:
                self.completion_callback(results, self.stats)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Erreur traitement parallèle: {e}")
            return []
    
    def create_file_tasks(self, files_data: Dict[str, Any], task_type: str = 'audit') -> List[ProcessingTask]:
        """
        Crée des tâches de traitement à partir des données de fichiers
        
        Args:
            files_data: Dictionnaire avec les données des fichiers
            task_type: Type de tâche ('audit', 'correction', 'documentation', 'test')
            
        Returns:
            Liste des tâches de traitement
        """
        tasks = []
        
        for idx, (file_path, content) in enumerate(files_data.items()):
            # Détermination de la priorité
            if 'security' in file_path.lower() or 'auth' in file_path.lower():
                priority = TaskPriority.CRITICAL
            elif file_path.endswith('.cls'):
                priority = TaskPriority.HIGH
            elif file_path.endswith('.trigger'):
                priority = TaskPriority.HIGH
            else:
                priority = TaskPriority.MEDIUM
            
            # Estimation du temps de traitement
            estimated_time = min(len(content) / 1000, 180)  # Max 3 minutes
            
            # Estimation mémoire
            memory_requirement = max(512, len(content) // 100)  # Min 512MB
            
            task = ProcessingTask(
                task_id=f"{task_type}_{idx}_{file_path.split('/')[-1]}",
                file_path=file_path,
                content=content,
                task_type=task_type,
                priority=priority,
                estimated_time=estimated_time,
                memory_requirement=memory_requirement,
                metadata={'file_size': len(content), 'file_type': file_path.split('.')[-1]}
            )
            
            tasks.append(task)
        
        self.logger.info(f"Créé {len(tasks)} tâches de type {task_type}")
        return tasks
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques de performance"""
        return {
            **self.stats,
            'resource_stats': self.resource_monitor.stats,
            'scheduler_stats': {
                'pending_tasks': len(self.task_scheduler.pending_tasks),
                'running_tasks': len(self.task_scheduler.running_tasks),
                'completed_tasks': len(self.task_scheduler.completed_tasks),
                'failed_tasks': len(self.task_scheduler.failed_tasks)
            }
        }

# Fonctions helper pour le traitement parallèle
def parallel_file_processor(file_path: str, content: str, task_type: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fonction de traitement de fichier pour exécution parallèle
    Cette fonction sera exécutée dans un processus séparé
    """
    start_time = time.time()
    
    try:
        # Simulation de traitement (à remplacer par la vraie logique)
        if task_type == 'audit':
            result = _process_audit_parallel(file_path, content, metadata)
        elif task_type == 'correction':
            result = _process_correction_parallel(file_path, content, metadata)
        elif task_type == 'documentation':
            result = _process_documentation_parallel(file_path, content, metadata)
        elif task_type == 'test':
            result = _process_test_parallel(file_path, content, metadata)
        else:
            result = {'status': 'unknown_task_type', 'data': {}}
        
        execution_time = time.time() - start_time
        
        return {
            'status': 'success',
            'execution_time': execution_time,
            'file_path': file_path,
            'task_type': task_type,
            'result': result
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'execution_time': time.time() - start_time,
            'file_path': file_path,
            'task_type': task_type
        }

def _process_audit_parallel(file_path: str, content: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Traitement d'audit en parallèle"""
    issues = []
    
    # Détection SOQL injection
    if 'query' in content.lower() and '+' in content:
        issues.append({
            'type': 'security',
            'severity': 'critical',
            'message': 'Possible SOQL injection détectée',
            'line': 1
        })
    
    # Détection méthodes sans documentation
    if 'public' in content and '/**' not in content:
        issues.append({
            'type': 'documentation',
            'severity': 'medium', 
            'message': 'Méthode publique sans documentation',
            'line': 1
        })
    
    return {
        'issues': issues,
        'metrics': {
            'lines_of_code': len(content.split('\n')),
            'complexity': min(len(content.split('if')) + len(content.split('for')), 20)
        }
    }

def _process_correction_parallel(file_path: str, content: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Traitement de correction en parallèle"""
    corrections = []
    
    # Correction SOQL injection
    if 'query' in content.lower() and '+' in content:
        corrections.append({
            'type': 'security_fix',
            'description': 'Remplacement de concaténation par paramètres liés',
            'original': 'String query = "SELECT * FROM Account WHERE Name = \'" + name + "\'";',
            'corrected': 'String query = "SELECT * FROM Account WHERE Name = :name";'
        })
    
    return {
        'corrections': corrections,
        'stats': {
            'total_corrections': len(corrections),
            'estimated_improvement': '15%'
        }
    }

def _process_documentation_parallel(file_path: str, content: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Traitement de documentation en parallèle"""
    documentation = {
        'class_description': f'Description générée pour {file_path}',
        'methods': [],
        'coverage': 0.75
    }
    
    return documentation

def _process_test_parallel(file_path: str, content: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Traitement de génération de tests en parallèle"""
    tests = {
        'test_class': f'{file_path.split("/")[-1].replace(".cls", "")}Test',
        'test_methods': ['testBasicFunctionality', 'testErrorHandling'],
        'coverage_estimate': 0.85
    }
    
    return tests