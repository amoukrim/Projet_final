"""
Service de traitement parallèle optimisé pour les gros fichiers
"""

import os
import threading
import multiprocessing
import queue
import time
from typing import List, Dict, Any, Callable, Optional
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime

@dataclass
class ProcessingTask:
    """Représente une tâche de traitement"""
    id: str
    file_path: str
    task_type: str
    priority: int
    size: int
    estimated_time: float
    dependencies: List[str] = None
    metadata: Dict[str, Any] = None

class TaskQueue:
    """Queue de tâches avec priorité"""
    
    def __init__(self):
        self.tasks = queue.PriorityQueue()
        self.completed_tasks = {}
        self.failed_tasks = {}
        self.lock = threading.Lock()
    
    def add_task(self, task: ProcessingTask):
        """Ajoute une tâche à la queue"""
        priority_score = self._calculate_priority(task)
        self.tasks.put((priority_score, time.time(), task))
    
    def get_task(self, timeout: float = 1.0) -> Optional[ProcessingTask]:
        """Récupère la prochaine tâche"""
        try:
            _, _, task = self.tasks.get(timeout=timeout)
            return task
        except queue.Empty:
            return None
    
    def mark_completed(self, task_id: str, result: Any):
        """Marque une tâche comme terminée"""
        with self.lock:
            self.completed_tasks[task_id] = {
                'result': result,
                'completed_at': datetime.now()
            }
    
    def mark_failed(self, task_id: str, error: str):
        """Marque une tâche comme échouée"""
        with self.lock:
            self.failed_tasks[task_id] = {
                'error': error,
                'failed_at': datetime.now()
            }
    
    def _calculate_priority(self, task: ProcessingTask) -> int:
        """Calcule la priorité d'une tâche (plus bas = plus prioritaire)"""
        # Facteurs de priorité:
        # - Priorité explicite (0-10)
        # - Taille du fichier (plus petit = plus prioritaire)
        # - Temps estimé (plus court = plus prioritaire)
        
        size_factor = min(task.size / (1024 * 1024), 100)  # MB, max 100
        time_factor = min(task.estimated_time, 60)  # minutes, max 60
        
        return (task.priority * 10) + int(size_factor) + int(time_factor)

class ParallelProcessor:
    """Processeur parallèle optimisé pour gros fichiers"""
    
    def __init__(self, max_workers: int = None):
        self.max_workers = max_workers or min(8, (os.cpu_count() or 1) + 4)
        self.task_queue = TaskQueue()
        self.workers = []
        self.active = False
        self.session_id = None
        self.progress_callback = None
        self.completion_callback = None  # Nouveau: callback fin d'audit
        self.large_file_threshold = 5 * 1024 * 1024  # 5MB threshold
        self.chunk_size = 1024 * 1024  # 1MB chunks pour gros fichiers
        self.stats = {
            'tasks_total': 0,
            'tasks_completed': 0,
            'tasks_failed': 0,
            'bytes_processed': 0,
            'large_files_processed': 0,
            'chunks_processed': 0,
            'start_time': None,
            'end_time': None
        }
    
    def start_session(self, session_id: str, progress_callback: Callable = None, 
                     completion_callback: Callable = None):
        """Démarre une session de traitement avec callbacks"""
        self.session_id = session_id
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback
        self.active = True
        self.stats['start_time'] = datetime.now()
        
        # Démarre les workers
        self.executor = ThreadPoolExecutor(max_workers=self.max_workers)
        self.workers = [
            self.executor.submit(self._worker_loop, i)
            for i in range(self.max_workers)
        ]
    
    def stop_session(self):
        """Arrête la session de traitement et déclenche les callbacks"""
        self.active = False
        self.stats['end_time'] = datetime.now()
        
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)
        
        # Callback de fin de session
        if self.completion_callback:
            try:
                completion_data = {
                    'session_id': self.session_id,
                    'stats': self.get_performance_stats(),
                    'status': 'completed',
                    'timestamp': datetime.now().isoformat()
                }
                self.completion_callback(completion_data)
            except Exception as e:
                print(f"Erreur callback completion: {e}")
        
        # Nettoyage des fichiers temporaires de chunks
        self._cleanup_chunk_files()
    
    def add_files_batch(self, file_paths: List[str], task_type: str = 'analyze'):
        """Ajoute un lot de fichiers à traiter"""
        for file_path in file_paths:
            self.add_file_task(file_path, task_type)
    
    def add_file_task(self, file_path: str, task_type: str = 'analyze',
                     priority: int = 5, metadata: Dict[str, Any] = None):
        """Ajoute une tâche de traitement de fichier avec optimisation gros fichiers"""
        try:
            file_size = os.path.getsize(file_path)
            estimated_time = self._estimate_processing_time(file_size, task_type)
            
            # Vérification si c'est un gros fichier
            if file_size > self.large_file_threshold:
                print(f"Gros fichier détecté: {file_path} ({file_size / (1024*1024):.2f}MB)")
                self._add_large_file_tasks(file_path, task_type, priority, metadata, file_size)
            else:
                task_id = self._generate_task_id(file_path, task_type)
                
                task = ProcessingTask(
                    id=task_id,
                    file_path=file_path,
                    task_type=task_type,
                    priority=priority,
                    size=file_size,
                    estimated_time=estimated_time,
                    metadata=metadata or {}
                )
                
                self.task_queue.add_task(task)
                self.stats['tasks_total'] += 1
            
        except Exception as e:
            print(f"Erreur ajout tâche {file_path}: {e}")
    
    def _worker_loop(self, worker_id: int):
        """Boucle principale d'un worker"""
        while self.active:
            try:
                task = self.task_queue.get_task(timeout=1.0)
                if task is None:
                    continue
                
                print(f"Worker {worker_id} traite: {task.file_path}")
                
                result = self._process_task(task)
                
                if result.get('success', False):
                    self.task_queue.mark_completed(task.id, result)
                    self.stats['tasks_completed'] += 1
                    self.stats['bytes_processed'] += task.size
                else:
                    self.task_queue.mark_failed(task.id, result.get('error', 'Erreur inconnue'))
                    self.stats['tasks_failed'] += 1
                
                # Mise à jour statistiques pour chunks
                if task.metadata and task.metadata.get('is_chunk'):
                    self.stats['chunks_processed'] += 1
                
                # Callback de progression
                if self.progress_callback:
                    progress = self._calculate_progress()
                    self.progress_callback(progress)
                
            except Exception as e:
                print(f"Erreur worker {worker_id}: {e}")
                time.sleep(1)
    
    def _process_task(self, task: ProcessingTask) -> Dict[str, Any]:
        """Traite une tâche individuelle"""
        try:
            start_time = time.time()
            
            if task.task_type == 'analyze':
                result = self._analyze_file(task.file_path)
            elif task.task_type == 'correct':
                result = self._correct_file(task.file_path, task.metadata)
            elif task.task_type == 'test':
                result = self._generate_tests(task.file_path)
            elif task.task_type == 'document':
                result = self._generate_documentation(task.file_path)
            else:
                raise ValueError(f"Type de tâche inconnu: {task.task_type}")
            
            processing_time = time.time() - start_time
            
            return {
                'success': True,
                'result': result,
                'processing_time': processing_time,
                'file_path': task.file_path,
                'task_type': task.task_type
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'file_path': task.file_path,
                'task_type': task.task_type
            }
    
    def _analyze_file(self, file_path: str) -> Dict[str, Any]:
        """Analyse un fichier Apex"""
        # Simulation d'analyse (à remplacer par la vraie logique)
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Analyses basiques
        lines = content.split('\n')
        
        return {
            'file_path': file_path,
            'lines_count': len(lines),
            'char_count': len(content),
            'issues': [],  # À remplir avec la vraie analyse
            'metrics': {
                'complexity': self._calculate_complexity(content),
                'maintainability': self._calculate_maintainability(content)
            }
        }
    
    def _correct_file(self, file_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Génère des corrections pour un fichier"""
        # Simulation de correction
        return {
            'file_path': file_path,
            'corrections': [],  # À remplir avec les vraies corrections
            'corrected_content': None
        }
    
    def _generate_tests(self, file_path: str) -> Dict[str, Any]:
        """Génère des tests pour un fichier"""
        # Simulation de génération de tests
        return {
            'file_path': file_path,
            'test_classes': [],  # À remplir avec les vrais tests
            'coverage_estimate': 0.0
        }
    
    def _generate_documentation(self, file_path: str) -> Dict[str, Any]:
        """Génère la documentation pour un fichier"""
        # Simulation de documentation
        return {
            'file_path': file_path,
            'documentation': "",  # À remplir avec la vraie documentation
            'comments_added': 0
        }
    
    def _calculate_complexity(self, content: str) -> float:
        """Calcule la complexité cyclomatique approximative"""
        keywords = ['if', 'else', 'for', 'while', 'catch', 'case', '&&', '||']
        complexity = 1  # Base complexity
        
        for keyword in keywords:
            complexity += content.lower().count(keyword)
        
        return min(complexity, 100)  # Cap à 100
    
    def _calculate_maintainability(self, content: str) -> float:
        """Calcule un score de maintenabilité approximatif"""
        lines = content.split('\n')
        non_empty_lines = [line for line in lines if line.strip()]
        
        if not non_empty_lines:
            return 100.0
        
        # Facteurs de maintenabilité
        avg_line_length = sum(len(line) for line in non_empty_lines) / len(non_empty_lines)
        comment_ratio = sum(1 for line in lines if '//' in line or '/*' in line) / len(lines)
        
        # Score basique (0-100)
        score = 100
        score -= min(avg_line_length / 2, 30)  # Pénalité lignes longues
        score += comment_ratio * 20  # Bonus commentaires
        
        return max(0, min(score, 100))
    
    def _estimate_processing_time(self, file_size: int, task_type: str) -> float:
        """Estime le temps de traitement en secondes"""
        # Estimations basées sur la taille du fichier
        base_time_per_kb = {
            'analyze': 0.01,     # 10ms par KB
            'correct': 0.05,     # 50ms par KB
            'test': 0.1,         # 100ms par KB
            'document': 0.02     # 20ms par KB
        }
        
        kb_size = file_size / 1024
        return kb_size * base_time_per_kb.get(task_type, 0.01)
    
    def _generate_task_id(self, file_path: str, task_type: str) -> str:
        """Génère un ID unique pour une tâche"""
        content = f"{file_path}_{task_type}_{time.time()}"
        return hashlib.md5(content.encode()).hexdigest()[:16]
    
    def _calculate_progress(self) -> Dict[str, Any]:
        """Calcule le progrès global"""
        total = self.stats['tasks_total']
        completed = self.stats['tasks_completed']
        failed = self.stats['tasks_failed']
        
        if total == 0:
            percentage = 0
        else:
            percentage = ((completed + failed) / total) * 100
        
        return {
            'percentage': min(percentage, 100),
            'tasks_total': total,
            'tasks_completed': completed,
            'tasks_failed': failed,
            'tasks_remaining': total - completed - failed,
            'bytes_processed': self.stats['bytes_processed']
        }
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Récupère les statistiques de performance"""
        stats = self.stats.copy()
        
        if stats['start_time'] and stats['end_time']:
            duration = (stats['end_time'] - stats['start_time']).total_seconds()
            stats['duration_seconds'] = duration
            
            if duration > 0:
                stats['tasks_per_second'] = stats['tasks_completed'] / duration
                stats['bytes_per_second'] = stats['bytes_processed'] / duration
        
        return stats
    
    def _cleanup_chunk_files(self):
        \"\"\"Nettoie les fichiers temporaires de chunks\"\"\"
        try:
            for task_id, task_info in self.task_queue.completed_tasks.items():
                if 'result' in task_info and 'file_path' in task_info['result']:
                    file_path = task_info['result']['file_path']
                    if '.chunk_' in file_path and os.path.exists(file_path):
                        os.remove(file_path)
                        print(f\"Chunk temporaire supprimé: {file_path}\")
        except Exception as e:
            print(f\"Erreur nettoyage chunks: {e}\")
    
    def _add_large_file_tasks(self, file_path: str, task_type: str, priority: int, 
                             metadata: Dict[str, Any], file_size: int):
        """Ajoute des tâches pour un gros fichier en le divisant en chunks"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Division en chunks logiques (par lignes)
            lines = content.split('\n')
            lines_per_chunk = max(100, len(lines) // (file_size // self.chunk_size + 1))
            
            chunk_id = 0
            for i in range(0, len(lines), lines_per_chunk):
                chunk_lines = lines[i:i + lines_per_chunk]
                chunk_content = '\n'.join(chunk_lines)
                
                # Création d'un fichier temporaire pour le chunk
                chunk_path = f"{file_path}.chunk_{chunk_id}"
                with open(chunk_path, 'w', encoding='utf-8') as chunk_file:
                    chunk_file.write(chunk_content)
                
                # Métadonnées du chunk
                chunk_metadata = (metadata or {}).copy()
                chunk_metadata.update({
                    'is_chunk': True,
                    'original_file': file_path,
                    'chunk_id': chunk_id,
                    'start_line': i + 1,
                    'end_line': min(i + lines_per_chunk, len(lines))
                })
                
                task_id = self._generate_task_id(chunk_path, f"{task_type}_chunk")
                
                task = ProcessingTask(
                    id=task_id,
                    file_path=chunk_path,
                    task_type=f"{task_type}_chunk",
                    priority=priority + 1,  # Priorité légèrement plus basse pour chunks
                    size=len(chunk_content),
                    estimated_time=self._estimate_processing_time(len(chunk_content), task_type),
                    metadata=chunk_metadata
                )
                
                self.task_queue.add_task(task)
                self.stats['tasks_total'] += 1
                chunk_id += 1
            
            self.stats['large_files_processed'] += 1
            print(f"Gros fichier divisé en {chunk_id} chunks: {file_path}")
            
        except Exception as e:
            print(f"Erreur traitement gros fichier {file_path}: {e}")
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Récupère le statut de la queue avec métriques gros fichiers"""
        return {
            'queue_size': self.task_queue.tasks.qsize(),
            'completed_count': len(self.task_queue.completed_tasks),
            'failed_count': len(self.task_queue.failed_tasks),
            'active_workers': len([w for w in self.workers if not w.done()]) if hasattr(self, 'workers') else 0,
            'max_workers': self.max_workers,
            'large_files_processed': self.stats['large_files_processed'],
            'chunks_processed': self.stats['chunks_processed']
        }