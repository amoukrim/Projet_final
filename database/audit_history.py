"""
Gestionnaire de l'historique des audits avec sauvegarde/reprise
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Any
import hashlib

class AuditHistoryManager:
    """Gestionnaire pour l'historique et la sauvegarde des audits"""
    
    def __init__(self, db_path: str = "database/audit_history.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialise les tables de la base de données"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_sessions (
                    id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    file_path TEXT,
                    status TEXT NOT NULL,
                    progress INTEGER DEFAULT 0,
                    current_step TEXT,
                    config_options TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP,
                    results TEXT,
                    error_message TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_steps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    step_name TEXT NOT NULL,
                    step_order INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    progress INTEGER DEFAULT 0,
                    start_time TIMESTAMP,
                    end_time TIMESTAMP,
                    details TEXT,
                    FOREIGN KEY (session_id) REFERENCES audit_sessions (id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    cpu_usage REAL,
                    memory_usage REAL,
                    disk_usage REAL,
                    active_agents INTEGER,
                    queue_size INTEGER
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_audit_sessions_created 
                ON audit_sessions (created_at DESC)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_system_metrics_session 
                ON system_metrics (session_id, timestamp)
            """)
    
    def create_audit_session(self, project_name: str, file_path: str, 
                           config_options: Dict[str, Any]) -> str:
        """Crée une nouvelle session d'audit"""
        # Calcul du hash du fichier pour détecter les doublons
        file_hash = self._calculate_file_hash(file_path)
        session_id = f"audit_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file_hash[:8]}"
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO audit_sessions 
                (id, project_name, file_hash, file_path, status, config_options)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (session_id, project_name, file_hash, file_path, 'created', 
                  json.dumps(config_options)))
        
        return session_id
    
    def update_session_progress(self, session_id: str, progress: int, 
                              current_step: str = None, status: str = None):
        """Met à jour le progrès d'une session"""
        updates = ["progress = ?", "updated_at = CURRENT_TIMESTAMP"]
        params = [progress]
        
        if current_step:
            updates.append("current_step = ?")
            params.append(current_step)
        
        if status:
            updates.append("status = ?")
            params.append(status)
            if status == 'completed':
                updates.append("completed_at = CURRENT_TIMESTAMP")
        
        params.append(session_id)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(f"""
                UPDATE audit_sessions 
                SET {', '.join(updates)}
                WHERE id = ?
            """, params)
    
    def save_session_results(self, session_id: str, results: Dict[str, Any]):
        """Sauvegarde les résultats d'un audit"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE audit_sessions 
                SET results = ?, status = 'completed', completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (json.dumps(results), session_id))
    
    def save_session_error(self, session_id: str, error_message: str):
        """Sauvegarde une erreur pour une session"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE audit_sessions 
                SET error_message = ?, status = 'error', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (error_message, session_id))
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Récupère une session d'audit"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM audit_sessions WHERE id = ?
            """, (session_id,))
            
            row = cursor.fetchone()
            if row:
                session = dict(row)
                if session['config_options']:
                    session['config_options'] = json.loads(session['config_options'])
                if session['results']:
                    session['results'] = json.loads(session['results'])
                return session
            return None
    
    def get_audit_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Récupère l'historique des audits"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT id, project_name, status, progress, current_step,
                       created_at, updated_at, completed_at, error_message
                FROM audit_sessions 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def resume_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Reprend une session interrompue"""
        session = self.get_session(session_id)
        if session and session['status'] in ['created', 'running', 'paused']:
            self.update_session_progress(session_id, session['progress'], 
                                       session['current_step'], 'running')
            return session
        return None
    
    def pause_session(self, session_id: str):
        """Met en pause une session"""
        self.update_session_progress(session_id, None, None, 'paused')
    
    def add_step_tracking(self, session_id: str, step_name: str, 
                         step_order: int, status: str = 'pending'):
        """Ajoute le suivi d'une étape"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO audit_steps 
                (session_id, step_name, step_order, status, start_time)
                VALUES (?, ?, ?, ?, ?)
            """, (session_id, step_name, step_order, status, 
                  datetime.now() if status == 'running' else None))
    
    def update_step_progress(self, session_id: str, step_name: str, 
                           progress: int, status: str = None):
        """Met à jour le progrès d'une étape"""
        updates = ["progress = ?"]
        params = [progress]
        
        if status:
            updates.append("status = ?")
            params.append(status)
            if status == 'running' and progress == 0:
                updates.append("start_time = ?")
                params.append(datetime.now())
            elif status in ['completed', 'failed']:
                updates.append("end_time = ?")
                params.append(datetime.now())
        
        params.extend([session_id, step_name])
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(f"""
                UPDATE audit_steps 
                SET {', '.join(updates)}
                WHERE session_id = ? AND step_name = ?
            """, params)
    
    def get_session_steps(self, session_id: str) -> List[Dict[str, Any]]:
        """Récupère les étapes d'une session"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM audit_steps 
                WHERE session_id = ? 
                ORDER BY step_order
            """, (session_id,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def record_system_metrics(self, session_id: str, cpu_usage: float, 
                            memory_usage: float, disk_usage: float,
                            active_agents: int, queue_size: int):
        """Enregistre les métriques système"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO system_metrics 
                (session_id, cpu_usage, memory_usage, disk_usage, 
                 active_agents, queue_size)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (session_id, cpu_usage, memory_usage, disk_usage,
                  active_agents, queue_size))
    
    def get_system_metrics(self, session_id: str, hours: int = 1) -> List[Dict[str, Any]]:
        """Récupère les métriques système"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM system_metrics 
                WHERE session_id = ? 
                AND timestamp > datetime('now', '-{} hours')
                ORDER BY timestamp DESC
            """.format(hours), (session_id,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def cleanup_old_sessions(self, days: int = 30):
        """Nettoie les anciennes sessions"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                DELETE FROM audit_sessions 
                WHERE created_at < datetime('now', '-{} days')
            """.format(days))
            
            conn.execute("""
                DELETE FROM system_metrics 
                WHERE timestamp < datetime('now', '-{} days')
            """.format(days))
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calcule le hash MD5 d'un fichier"""
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
        except:
            # Si erreur, utilise le nom du fichier
            hash_md5.update(file_path.encode())
        return hash_md5.hexdigest()
    
    def get_duplicate_audits(self, file_hash: str) -> List[Dict[str, Any]]:
        """Trouve les audits précédents du même fichier"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT id, project_name, status, created_at, completed_at
                FROM audit_sessions 
                WHERE file_hash = ? AND status = 'completed'
                ORDER BY created_at DESC
                LIMIT 5
            """, (file_hash,))
            
            return [dict(row) for row in cursor.fetchall()]