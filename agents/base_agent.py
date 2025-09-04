"""
Agent de base pour l'architecture multi-agents d'ApexGuru
"""

import threading
import time
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, Optional, Callable

class BaseAgent(ABC):
    """Classe de base pour tous les agents du système"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any]):
        self.agent_id = agent_id
        self.config = config
        self.status = "idle"
        self.last_activity = datetime.now()
        self.task_count = 0
        self.error_count = 0
        self.lock = threading.Lock()
        
        # Configuration du logging
        self.logger = logging.getLogger(f"Agent.{self.agent_id}")
        self.logger.setLevel(logging.INFO)
        
        # Métriques de performance
        self.metrics = {
            'total_tasks': 0,
            'successful_tasks': 0,
            'failed_tasks': 0,
            'average_execution_time': 0.0,
            'memory_usage': 0,
            'created_at': datetime.now().isoformat()
        }
    
    @abstractmethod
    def execute_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Méthode abstraite pour l'exécution d'une tâche
        Doit être implémentée par chaque agent spécialisé
        """
        pass
    
    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Retourne les capacités de l'agent
        """
        pass
    
    def run_task(self, task_data: Dict[str, Any], callback: Optional[Callable] = None) -> Dict[str, Any]:
        """
        Exécute une tâche avec gestion d'erreurs et métriques
        """
        start_time = time.time()
        
        with self.lock:
            self.status = "running"
            self.task_count += 1
            self.last_activity = datetime.now()
        
        try:
            self.logger.info(f"Démarrage de la tâche {task_data.get('task_id', 'unknown')}")
            
            # Validation des données d'entrée
            self._validate_task_data(task_data)
            
            # Exécution de la tâche spécifique
            result = self.execute_task(task_data)
            
            # Mise à jour des métriques
            execution_time = time.time() - start_time
            self._update_metrics(True, execution_time)
            
            # Callback de progression si fourni
            if callback:
                callback(self.agent_id, "completed", result)
            
            self.logger.info(f"Tâche terminée avec succès en {execution_time:.2f}s")
            
            return {
                'status': 'success',
                'result': result,
                'execution_time': execution_time,
                'agent_id': self.agent_id,
                'timestamp': datetime.now().isoformat()
            }
        
        except Exception as e:
            execution_time = time.time() - start_time
            self.error_count += 1
            self._update_metrics(False, execution_time)
            
            error_msg = f"Erreur dans l'agent {self.agent_id}: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            
            if callback:
                callback(self.agent_id, "error", str(e))
            
            return {
                'status': 'error',
                'error': str(e),
                'execution_time': execution_time,
                'agent_id': self.agent_id,
                'timestamp': datetime.now().isoformat()
            }
        
        finally:
            with self.lock:
                self.status = "idle"
                self.last_activity = datetime.now()
    
    def _validate_task_data(self, task_data: Dict[str, Any]):
        """Validation des données d'entrée"""
        required_fields = ['task_id', 'task_type']
        
        for field in required_fields:
            if field not in task_data:
                raise ValueError(f"Champ requis manquant: {field}")
    
    def _update_metrics(self, success: bool, execution_time: float):
        """Mise à jour des métriques de performance"""
        self.metrics['total_tasks'] += 1
        
        if success:
            self.metrics['successful_tasks'] += 1
        else:
            self.metrics['failed_tasks'] += 1
        
        # Calcul de la moyenne mobile du temps d'exécution
        current_avg = self.metrics['average_execution_time']
        total_tasks = self.metrics['total_tasks']
        
        self.metrics['average_execution_time'] = (
            (current_avg * (total_tasks - 1) + execution_time) / total_tasks
        )
    
    def get_status(self) -> Dict[str, Any]:
        """Retourne le statut actuel de l'agent"""
        with self.lock:
            return {
                'agent_id': self.agent_id,
                'status': self.status,
                'task_count': self.task_count,
                'error_count': self.error_count,
                'last_activity': self.last_activity.isoformat(),
                'metrics': self.metrics.copy(),
                'capabilities': self.get_capabilities()
            }
    
    def reset_metrics(self):
        """Réinitialise les métriques de l'agent"""
        with self.lock:
            self.metrics = {
                'total_tasks': 0,
                'successful_tasks': 0,
                'failed_tasks': 0,
                'average_execution_time': 0.0,
                'memory_usage': 0,
                'created_at': datetime.now().isoformat()
            }
            self.task_count = 0
            self.error_count = 0
    
    def is_healthy(self) -> bool:
        """Vérifie la santé de l'agent"""
        if self.metrics['total_tasks'] == 0:
            return True
        
        # Taux de succès minimum de 80%
        success_rate = self.metrics['successful_tasks'] / self.metrics['total_tasks']
        
        # Temps d'exécution maximum de 5 minutes
        max_execution_time = 300
        
        return (success_rate >= 0.8 and 
                self.metrics['average_execution_time'] < max_execution_time)
    
    def cleanup(self):
        """Nettoyage des ressources de l'agent"""
        self.logger.info(f"Nettoyage de l'agent {self.agent_id}")
        self.status = "shutdown"
    
    def __str__(self):
        return f"Agent({self.agent_id}) - Status: {self.status}, Tasks: {self.task_count}"
    
    def __repr__(self):
        return self.__str__()


class AgentPool:
    """Pool d'agents pour gestion optimisée des ressources"""
    
    def __init__(self, max_agents: int = 4):
        self.max_agents = max_agents
        self.agents = {}
        self.active_agents = set()
        self.lock = threading.Lock()
        self.logger = logging.getLogger("AgentPool")
    
    def add_agent(self, agent: BaseAgent):
        """Ajoute un agent au pool"""
        with self.lock:
            if len(self.agents) < self.max_agents:
                self.agents[agent.agent_id] = agent
                self.logger.info(f"Agent {agent.agent_id} ajouté au pool")
                return True
            else:
                self.logger.warning(f"Pool d'agents plein. Agent {agent.agent_id} rejeté")
                return False
    
    def get_available_agent(self, agent_type: Optional[str] = None) -> Optional[BaseAgent]:
        """Récupère un agent disponible du type spécifié"""
        with self.lock:
            for agent in self.agents.values():
                if (agent.status == "idle" and 
                    agent.agent_id not in self.active_agents and
                    (agent_type is None or agent_type in agent.get_capabilities().get('types', []))):
                    
                    self.active_agents.add(agent.agent_id)
                    return agent
            
            return None
    
    def release_agent(self, agent_id: str):
        """Libère un agent après utilisation"""
        with self.lock:
            self.active_agents.discard(agent_id)
    
    def get_pool_status(self) -> Dict[str, Any]:
        """Retourne le statut du pool d'agents"""
        with self.lock:
            return {
                'total_agents': len(self.agents),
                'active_agents': len(self.active_agents),
                'available_agents': len(self.agents) - len(self.active_agents),
                'agents_status': {aid: agent.get_status() for aid, agent in self.agents.items()}
            }
    
    def cleanup_unhealthy_agents(self):
        """Supprime les agents non sains du pool"""
        with self.lock:
            unhealthy_agents = []
            
            for agent_id, agent in self.agents.items():
                if not agent.is_healthy():
                    unhealthy_agents.append(agent_id)
            
            for agent_id in unhealthy_agents:
                agent = self.agents.pop(agent_id)
                agent.cleanup()
                self.active_agents.discard(agent_id)
                self.logger.warning(f"Agent non sain supprimé: {agent_id}")
    
    def shutdown_all(self):
        """Arrêt de tous les agents"""
        with self.lock:
            for agent in self.agents.values():
                agent.cleanup()
            
            self.agents.clear()
            self.active_agents.clear()
            self.logger.info("Tous les agents ont été arrêtés")
