"""
Service de monitoring système en temps réel
"""

import psutil
import threading
import time
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from collections import deque
import os

class SystemMonitoringService:
    """Service de monitoring système temps réel"""
    
    def __init__(self, history_size: int = 100):
        self.history_size = history_size
        self.metrics_history = deque(maxlen=history_size)
        self.monitoring_active = False
        self.monitoring_thread = None
        self.current_session = None
        self.agents_info = {}
        self.alert_thresholds = {
            'cpu_warning': 80.0,
            'cpu_critical': 95.0,
            'memory_warning': 80.0,
            'memory_critical': 90.0,
            'disk_warning': 85.0,
            'disk_critical': 95.0
        }
        self.active_alerts = []
    
    def start_monitoring(self, session_id: str = None):
        """Démarre le monitoring système"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.current_session = session_id
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop)
        self.monitoring_thread.daemon = True
        self.monitoring_thread.start()
    
    def stop_monitoring(self):
        """Arrête le monitoring système"""
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
    
    def _monitoring_loop(self):
        """Boucle principale de monitoring"""
        while self.monitoring_active:
            try:
                metrics = self._collect_metrics()
                self.metrics_history.append(metrics)
                self._check_alerts(metrics)
                time.sleep(2)  # Collecte toutes les 2 secondes
            except Exception as e:
                print(f"Erreur monitoring: {e}")
                time.sleep(5)
    
    def _collect_metrics(self) -> Dict[str, Any]:
        """Collecte les métriques système"""
        timestamp = datetime.now()
        
        # CPU
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        
        # Mémoire
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        # Disque
        disk = psutil.disk_usage('/')
        disk_io = psutil.disk_io_counters()
        
        # Réseau
        network = psutil.net_io_counters()
        
        # Processus Python
        python_processes = self._get_python_processes()
        
        metrics = {
            'timestamp': timestamp.isoformat(),
            'session_id': self.current_session,
            
            # CPU
            'cpu': {
                'percent': cpu_percent,
                'count': cpu_count,
                'frequency': cpu_freq.current if cpu_freq else 0,
                'per_core': psutil.cpu_percent(percpu=True)
            },
            
            # Mémoire
            'memory': {
                'total': memory.total,
                'available': memory.available,
                'percent': memory.percent,
                'used': memory.used,
                'free': memory.free,
                'swap_total': swap.total,
                'swap_used': swap.used,
                'swap_percent': swap.percent
            },
            
            # Disque
            'disk': {
                'total': disk.total,
                'used': disk.used,
                'free': disk.free,
                'percent': disk.percent,
                'read_bytes': disk_io.read_bytes if disk_io else 0,
                'write_bytes': disk_io.write_bytes if disk_io else 0
            },
            
            # Réseau
            'network': {
                'bytes_sent': network.bytes_sent,
                'bytes_recv': network.bytes_recv,
                'packets_sent': network.packets_sent,
                'packets_recv': network.packets_recv
            },
            
            # Processus
            'processes': {
                'python_count': len(python_processes),
                'python_memory': sum(p.get('memory_mb', 0) for p in python_processes),
                'agents_info': self.agents_info,
                'total_processes': len(psutil.pids())
            }
        }
        
        return metrics
    
    def _get_python_processes(self) -> List[Dict[str, Any]]:
        """Récupère les processus Python actifs"""
        python_processes = []
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'memory_info', 'cpu_percent']):
                try:
                    if 'python' in proc.info['name'].lower():
                        memory_mb = proc.info['memory_info'].rss / 1024 / 1024
                        python_processes.append({
                            'pid': proc.info['pid'],
                            'name': proc.info['name'],
                            'memory_mb': round(memory_mb, 2),
                            'cpu_percent': proc.info['cpu_percent']
                        })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            print(f"Erreur récupération processus Python: {e}")
        
        return python_processes
    
    def _check_alerts(self, metrics: Dict[str, Any]):
        """Vérifie et génère des alertes"""
        current_time = datetime.now()
        new_alerts = []
        
        # Alerte CPU
        cpu_percent = metrics['cpu']['percent']
        if cpu_percent >= self.alert_thresholds['cpu_critical']:
            new_alerts.append({
                'type': 'cpu_critical',
                'message': f"CPU critique: {cpu_percent:.1f}%",
                'timestamp': current_time,
                'severity': 'critical',
                'value': cpu_percent
            })
        elif cpu_percent >= self.alert_thresholds['cpu_warning']:
            new_alerts.append({
                'type': 'cpu_warning',
                'message': f"CPU élevé: {cpu_percent:.1f}%",
                'timestamp': current_time,
                'severity': 'warning',
                'value': cpu_percent
            })
        
        # Alerte Mémoire
        memory_percent = metrics['memory']['percent']
        if memory_percent >= self.alert_thresholds['memory_critical']:
            new_alerts.append({
                'type': 'memory_critical',
                'message': f"Mémoire critique: {memory_percent:.1f}%",
                'timestamp': current_time,
                'severity': 'critical',
                'value': memory_percent
            })
        elif memory_percent >= self.alert_thresholds['memory_warning']:
            new_alerts.append({
                'type': 'memory_warning',
                'message': f"Mémoire élevée: {memory_percent:.1f}%",
                'timestamp': current_time,
                'severity': 'warning',
                'value': memory_percent
            })
        
        # Alerte Disque
        disk_percent = metrics['disk']['percent']
        if disk_percent >= self.alert_thresholds['disk_critical']:
            new_alerts.append({
                'type': 'disk_critical',
                'message': f"Disque critique: {disk_percent:.1f}%",
                'timestamp': current_time,
                'severity': 'critical',
                'value': disk_percent
            })
        elif disk_percent >= self.alert_thresholds['disk_warning']:
            new_alerts.append({
                'type': 'disk_warning',
                'message': f"Disque plein: {disk_percent:.1f}%",
                'timestamp': current_time,
                'severity': 'warning',
                'value': disk_percent
            })
        
        # Nettoie les anciennes alertes (plus de 5 minutes)
        cutoff_time = current_time - timedelta(minutes=5)
        self.active_alerts = [
            alert for alert in self.active_alerts 
            if alert['timestamp'] > cutoff_time
        ]
        
        # Ajoute les nouvelles alertes
        self.active_alerts.extend(new_alerts)
    
    def update_agents_info(self, agents_info: Dict[str, Any]):
        """Met à jour les informations des agents"""
        self.agents_info = agents_info
    
    def get_current_metrics(self) -> Optional[Dict[str, Any]]:
        """Récupère les métriques actuelles"""
        if self.metrics_history:
            return self.metrics_history[-1]
        return None
    
    def get_metrics_history(self, minutes: int = 30) -> List[Dict[str, Any]]:
        """Récupère l'historique des métriques"""
        cutoff_time = datetime.now() - timedelta(minutes=minutes)
        
        filtered_metrics = []
        for metric in self.metrics_history:
            metric_time = datetime.fromisoformat(metric['timestamp'])
            if metric_time > cutoff_time:
                filtered_metrics.append(metric)
        
        return filtered_metrics
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Génère un résumé de performance"""
        if not self.metrics_history:
            return {}
        
        recent_metrics = list(self.metrics_history)[-20:]  # 20 dernières mesures
        
        # Calculs moyens
        avg_cpu = sum(m['cpu']['percent'] for m in recent_metrics) / len(recent_metrics)
        avg_memory = sum(m['memory']['percent'] for m in recent_metrics) / len(recent_metrics)
        avg_disk = sum(m['disk']['percent'] for m in recent_metrics) / len(recent_metrics)
        
        # Calculs max
        max_cpu = max(m['cpu']['percent'] for m in recent_metrics)
        max_memory = max(m['memory']['percent'] for m in recent_metrics)
        
        # Tendances
        if len(recent_metrics) >= 10:
            first_half = recent_metrics[:len(recent_metrics)//2]
            second_half = recent_metrics[len(recent_metrics)//2:]
            
            cpu_trend = (
                sum(m['cpu']['percent'] for m in second_half) / len(second_half) -
                sum(m['cpu']['percent'] for m in first_half) / len(first_half)
            )
            
            memory_trend = (
                sum(m['memory']['percent'] for m in second_half) / len(second_half) -
                sum(m['memory']['percent'] for m in first_half) / len(first_half)
            )
        else:
            cpu_trend = memory_trend = 0
        
        return {
            'averages': {
                'cpu': round(avg_cpu, 1),
                'memory': round(avg_memory, 1),
                'disk': round(avg_disk, 1)
            },
            'peaks': {
                'cpu': round(max_cpu, 1),
                'memory': round(max_memory, 1)
            },
            'trends': {
                'cpu': round(cpu_trend, 1),
                'memory': round(memory_trend, 1)
            },
            'status': self._get_system_status(),
            'uptime': self._get_uptime(),
            'active_alerts_count': len(self.active_alerts)
        }
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Récupère les alertes actives"""
        return self.active_alerts.copy()
    
    def _get_system_status(self) -> str:
        """Détermine le statut global du système"""
        if not self.metrics_history:
            return "unknown"
        
        latest = self.metrics_history[-1]
        cpu = latest['cpu']['percent']
        memory = latest['memory']['percent']
        
        if cpu >= 95 or memory >= 90:
            return "critical"
        elif cpu >= 80 or memory >= 80:
            return "warning"
        else:
            return "healthy"
    
    def _get_uptime(self) -> str:
        """Récupère l'uptime du système"""
        try:
            uptime_seconds = time.time() - psutil.boot_time()
            days = int(uptime_seconds // 86400)
            hours = int((uptime_seconds % 86400) // 3600)
            minutes = int((uptime_seconds % 3600) // 60)
            
            if days > 0:
                return f"{days}j {hours}h {minutes}m"
            elif hours > 0:
                return f"{hours}h {minutes}m"
            else:
                return f"{minutes}m"
        except:
            return "unknown"
    
    def export_metrics_json(self, filepath: str):
        """Exporte les métriques en JSON"""
        data = {
            'export_timestamp': datetime.now().isoformat(),
            'session_id': self.current_session,
            'metrics_history': list(self.metrics_history),
            'active_alerts': self.active_alerts,
            'performance_summary': self.get_performance_summary()
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)