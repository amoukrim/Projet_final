"""
Gestionnaire de base de données SQLite pour ApexGuru
Stockage des projets, résultats d'audit et métadonnées
"""

import os
import sqlite3
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from contextlib import contextmanager

class DatabaseManager:
    """Gestionnaire de base de données pour ApexGuru"""
    
    def __init__(self, db_path: Optional[str] = None):
        self.logger = logging.getLogger("DatabaseManager")
        
        # Chemin de la base de données
        if db_path is None:
            self.db_path = os.path.join(os.getcwd(), 'apexguru.db')
        else:
            self.db_path = db_path
        
        # Configuration de la base
        self.db_config = {
            'timeout': 30.0,
            'check_same_thread': False,
            'isolation_level': None  # Autocommit mode
        }
        
        # Cache des connexions (pool simple)
        self._connection_cache = {}
        
        # Schema de la base de données
        self.schema_version = '1.0.0'
        
        # Initialisation
        self._ensure_database_exists()
    
    def _ensure_database_exists(self):
        """S'assure que la base de données existe"""
        try:
            # Création du dossier si nécessaire
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            # Test de connexion
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = [row[0] for row in cursor.fetchall()]
                
                if not tables:
                    self.logger.info("Création de la base de données")
                    self.init_database()
                else:
                    self.logger.info(f"Base de données existante détectée avec {len(tables)} tables")
        
        except Exception as e:
            self.logger.error(f"Erreur vérification base de données: {e}")
            raise
    
    @contextmanager
    def _get_connection(self):
        """Gestionnaire de contexte pour les connexions"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path, **self.db_config)
            conn.row_factory = sqlite3.Row  # Accès par nom de colonne
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            self.logger.error(f"Erreur base de données: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def init_database(self):
        """Initialise les tables de la base de données"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Table des projets
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS projects (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id TEXT UNIQUE NOT NULL,
                        filename TEXT NOT NULL,
                        project_dir TEXT NOT NULL,
                        apex_files_count INTEGER DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT,
                        status TEXT DEFAULT 'created',
                        metadata TEXT  -- JSON
                    )
                ''')
                
                # Table des résultats d'audit
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS audit_results (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id TEXT NOT NULL,
                        task_id TEXT,
                        result_type TEXT NOT NULL,  -- 'audit', 'correction', 'documentation', 'test'
                        results TEXT NOT NULL,  -- JSON
                        execution_time REAL,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY (project_id) REFERENCES projects (project_id)
                    )
                ''')
                
                # Table des fichiers analysés
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS analyzed_files (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        file_type TEXT,
                        file_size INTEGER,
                        lines_count INTEGER,
                        complexity_score INTEGER,
                        security_issues_count INTEGER,
                        quality_issues_count INTEGER,
                        last_analyzed TEXT,
                        file_hash TEXT,
                        metadata TEXT,  -- JSON
                        FOREIGN KEY (project_id) REFERENCES projects (project_id),
                        UNIQUE(project_id, file_path)
                    )
                ''')
                
                # Table des métriques
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS metrics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id TEXT NOT NULL,
                        metric_type TEXT NOT NULL,
                        metric_name TEXT NOT NULL,
                        metric_value REAL,
                        metric_data TEXT,  -- JSON pour données complexes
                        recorded_at TEXT NOT NULL,
                        FOREIGN KEY (project_id) REFERENCES projects (project_id)
                    )
                ''')
                
                # Table des sessions d'audit
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS audit_sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT UNIQUE NOT NULL,
                        project_id TEXT NOT NULL,
                        started_at TEXT NOT NULL,
                        completed_at TEXT,
                        status TEXT DEFAULT 'running',
                        options TEXT,  -- JSON
                        total_duration REAL,
                        phases_completed TEXT,  -- JSON array
                        errors_count INTEGER DEFAULT 0,
                        FOREIGN KEY (project_id) REFERENCES projects (project_id)
                    )
                ''')
                
                # Table des configurations
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS configurations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        config_key TEXT UNIQUE NOT NULL,
                        config_value TEXT NOT NULL,  -- JSON
                        description TEXT,
                        updated_at TEXT NOT NULL
                    )
                ''')
                
                # Table des logs d'activité
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS activity_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id TEXT,
                        action TEXT NOT NULL,
                        details TEXT,  -- JSON
                        level TEXT DEFAULT 'INFO',
                        timestamp TEXT NOT NULL,
                        user_agent TEXT,
                        ip_address TEXT
                    )
                ''')
                
                # Index pour les performances
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_projects_project_id ON projects(project_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_results_project_id ON audit_results(project_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_analyzed_files_project_id ON analyzed_files(project_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_metrics_project_id_type ON metrics(project_id, metric_type)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_sessions_project_id ON audit_sessions(project_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_activity_logs_timestamp ON activity_logs(timestamp)')
                
                # Insertion de la version du schéma
                cursor.execute('''
                    INSERT OR REPLACE INTO configurations (config_key, config_value, description, updated_at)
                    VALUES (?, ?, ?, ?)
                ''', ('schema_version', json.dumps(self.schema_version), 'Version du schéma de base de données', datetime.now().isoformat()))
                
                conn.commit()
                self.logger.info("Base de données initialisée avec succès")
        
        except Exception as e:
            self.logger.error(f"Erreur initialisation base de données: {e}")
            raise
    
    def save_project(self, project_data: Dict[str, Any]) -> bool:
        """Sauvegarde un projet"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Préparation des données
                now = datetime.now().isoformat()
                metadata = json.dumps(project_data.get('metadata', {}))
                
                cursor.execute('''
                    INSERT OR REPLACE INTO projects 
                    (project_id, filename, project_dir, apex_files_count, created_at, updated_at, status, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    project_data['project_id'],
                    project_data['filename'],
                    project_data['project_dir'],
                    project_data.get('apex_files_count', 0),
                    project_data.get('created_at', now),
                    now,
                    project_data.get('status', 'created'),
                    metadata
                ))
                
                conn.commit()
                self.logger.info(f"Projet sauvegardé: {project_data['project_id']}")
                
                # Log de l'activité
                self._log_activity(project_data['project_id'], 'project_created', {
                    'filename': project_data['filename'],
                    'apex_files_count': project_data.get('apex_files_count', 0)
                })
                
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde projet: {e}")
            return False
    
    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Récupère un projet par son ID"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT * FROM projects WHERE project_id = ?', (project_id,))
                row = cursor.fetchone()
                
                if row:
                    project = dict(row)
                    # Désérialisation des métadonnées JSON
                    if project['metadata']:
                        try:
                            project['metadata'] = json.loads(project['metadata'])
                        except json.JSONDecodeError:
                            project['metadata'] = {}
                    
                    return project
                
                return None
        
        except Exception as e:
            self.logger.error(f"Erreur récupération projet {project_id}: {e}")
            return None
    
    def save_audit_results(self, project_id: str, task_id: str, result_type: str, 
                          results: Dict[str, Any], execution_time: float = 0.0) -> bool:
        """Sauvegarde les résultats d'audit"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                results_json = json.dumps(results, default=str, ensure_ascii=False)
                
                cursor.execute('''
                    INSERT INTO audit_results 
                    (project_id, task_id, result_type, results, execution_time, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    project_id,
                    task_id,
                    result_type,
                    results_json,
                    execution_time,
                    datetime.now().isoformat()
                ))
                
                conn.commit()
                self.logger.info(f"Résultats d'audit sauvegardés: {result_type} pour {project_id}")
                
                # Log de l'activité
                self._log_activity(project_id, f'audit_{result_type}_completed', {
                    'task_id': task_id,
                    'execution_time': execution_time
                })
                
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde résultats audit: {e}")
            return False
    
    def get_audit_results(self, project_id: str, result_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Récupère les résultats d'audit"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                if result_type:
                    cursor.execute('''
                        SELECT * FROM audit_results 
                        WHERE project_id = ? AND result_type = ?
                        ORDER BY created_at DESC
                    ''', (project_id, result_type))
                else:
                    cursor.execute('''
                        SELECT * FROM audit_results 
                        WHERE project_id = ?
                        ORDER BY created_at DESC
                    ''', (project_id,))
                
                results = []
                for row in cursor.fetchall():
                    result = dict(row)
                    # Désérialisation JSON
                    try:
                        result['results'] = json.loads(result['results'])
                    except json.JSONDecodeError:
                        result['results'] = {}
                    
                    results.append(result)
                
                return results
        
        except Exception as e:
            self.logger.error(f"Erreur récupération résultats audit: {e}")
            return []
    
    def save_analyzed_file(self, project_id: str, file_info: Dict[str, Any]) -> bool:
        """Sauvegarde les informations d'un fichier analysé"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                metadata = json.dumps(file_info.get('metadata', {}), default=str)
                
                cursor.execute('''
                    INSERT OR REPLACE INTO analyzed_files
                    (project_id, file_path, file_type, file_size, lines_count, 
                     complexity_score, security_issues_count, quality_issues_count,
                     last_analyzed, file_hash, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    project_id,
                    file_info['file_path'],
                    file_info.get('file_type'),
                    file_info.get('file_size', 0),
                    file_info.get('lines_count', 0),
                    file_info.get('complexity_score', 0),
                    file_info.get('security_issues_count', 0),
                    file_info.get('quality_issues_count', 0),
                    datetime.now().isoformat(),
                    file_info.get('file_hash'),
                    metadata
                ))
                
                conn.commit()
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde fichier analysé: {e}")
            return False
    
    def get_analyzed_files(self, project_id: str) -> List[Dict[str, Any]]:
        """Récupère les fichiers analysés d'un projet"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM analyzed_files 
                    WHERE project_id = ?
                    ORDER BY last_analyzed DESC
                ''', (project_id,))
                
                files = []
                for row in cursor.fetchall():
                    file_info = dict(row)
                    # Désérialisation des métadonnées
                    if file_info['metadata']:
                        try:
                            file_info['metadata'] = json.loads(file_info['metadata'])
                        except json.JSONDecodeError:
                            file_info['metadata'] = {}
                    
                    files.append(file_info)
                
                return files
        
        except Exception as e:
            self.logger.error(f"Erreur récupération fichiers analysés: {e}")
            return []
    
    def save_metric(self, project_id: str, metric_type: str, metric_name: str, 
                   metric_value: float, metric_data: Optional[Dict[str, Any]] = None) -> bool:
        """Sauvegarde une métrique"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                metric_data_json = json.dumps(metric_data or {}, default=str)
                
                cursor.execute('''
                    INSERT INTO metrics
                    (project_id, metric_type, metric_name, metric_value, metric_data, recorded_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    project_id,
                    metric_type,
                    metric_name,
                    metric_value,
                    metric_data_json,
                    datetime.now().isoformat()
                ))
                
                conn.commit()
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde métrique: {e}")
            return False
    
    def get_metrics(self, project_id: str, metric_type: Optional[str] = None, 
                   limit: int = 100) -> List[Dict[str, Any]]:
        """Récupère les métriques d'un projet"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                if metric_type:
                    cursor.execute('''
                        SELECT * FROM metrics 
                        WHERE project_id = ? AND metric_type = ?
                        ORDER BY recorded_at DESC
                        LIMIT ?
                    ''', (project_id, metric_type, limit))
                else:
                    cursor.execute('''
                        SELECT * FROM metrics 
                        WHERE project_id = ?
                        ORDER BY recorded_at DESC
                        LIMIT ?
                    ''', (project_id, limit))
                
                metrics = []
                for row in cursor.fetchall():
                    metric = dict(row)
                    # Désérialisation des données métriques
                    if metric['metric_data']:
                        try:
                            metric['metric_data'] = json.loads(metric['metric_data'])
                        except json.JSONDecodeError:
                            metric['metric_data'] = {}
                    
                    metrics.append(metric)
                
                return metrics
        
        except Exception as e:
            self.logger.error(f"Erreur récupération métriques: {e}")
            return []
    
    def start_audit_session(self, session_id: str, project_id: str, 
                           options: Dict[str, Any]) -> bool:
        """Démarre une session d'audit"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                options_json = json.dumps(options)
                
                cursor.execute('''
                    INSERT INTO audit_sessions
                    (session_id, project_id, started_at, status, options)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    session_id,
                    project_id,
                    datetime.now().isoformat(),
                    'running',
                    options_json
                ))
                
                conn.commit()
                
                # Log de l'activité
                self._log_activity(project_id, 'audit_session_started', {
                    'session_id': session_id,
                    'options': options
                })
                
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur démarrage session audit: {e}")
            return False
    
    def complete_audit_session(self, session_id: str, total_duration: float, 
                              phases_completed: List[str], errors_count: int = 0) -> bool:
        """Termine une session d'audit"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                phases_json = json.dumps(phases_completed)
                
                cursor.execute('''
                    UPDATE audit_sessions 
                    SET completed_at = ?, status = ?, total_duration = ?, 
                        phases_completed = ?, errors_count = ?
                    WHERE session_id = ?
                ''', (
                    datetime.now().isoformat(),
                    'completed' if errors_count == 0 else 'completed_with_errors',
                    total_duration,
                    phases_json,
                    errors_count,
                    session_id
                ))
                
                conn.commit()
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur fin session audit: {e}")
            return False
    
    def get_audit_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Récupère une session d'audit"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT * FROM audit_sessions WHERE session_id = ?', (session_id,))
                row = cursor.fetchone()
                
                if row:
                    session = dict(row)
                    # Désérialisation JSON
                    if session['options']:
                        try:
                            session['options'] = json.loads(session['options'])
                        except json.JSONDecodeError:
                            session['options'] = {}
                    
                    if session['phases_completed']:
                        try:
                            session['phases_completed'] = json.loads(session['phases_completed'])
                        except json.JSONDecodeError:
                            session['phases_completed'] = []
                    
                    return session
                
                return None
        
        except Exception as e:
            self.logger.error(f"Erreur récupération session audit: {e}")
            return None
    
    def _log_activity(self, project_id: Optional[str], action: str, 
                     details: Optional[Dict[str, Any]] = None,
                     level: str = 'INFO') -> bool:
        """Log une activité"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                details_json = json.dumps(details or {}, default=str)
                
                cursor.execute('''
                    INSERT INTO activity_logs
                    (project_id, action, details, level, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    project_id,
                    action,
                    details_json,
                    level,
                    datetime.now().isoformat()
                ))
                
                conn.commit()
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur log activité: {e}")
            return False
    
    def get_activity_logs(self, project_id: Optional[str] = None, 
                         limit: int = 100, level: Optional[str] = None) -> List[Dict[str, Any]]:
        """Récupère les logs d'activité"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                query = 'SELECT * FROM activity_logs WHERE 1=1'
                params = []
                
                if project_id:
                    query += ' AND project_id = ?'
                    params.append(project_id)
                
                if level:
                    query += ' AND level = ?'
                    params.append(level)
                
                query += ' ORDER BY timestamp DESC LIMIT ?'
                params.append(limit)
                
                cursor.execute(query, params)
                
                logs = []
                for row in cursor.fetchall():
                    log = dict(row)
                    # Désérialisation des détails
                    if log['details']:
                        try:
                            log['details'] = json.loads(log['details'])
                        except json.JSONDecodeError:
                            log['details'] = {}
                    
                    logs.append(log)
                
                return logs
        
        except Exception as e:
            self.logger.error(f"Erreur récupération logs: {e}")
            return []
    
    def get_projects_summary(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Récupère un résumé des projets"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT p.*, 
                           COUNT(DISTINCT ar.id) as audit_results_count,
                           MAX(ar.created_at) as last_audit
                    FROM projects p
                    LEFT JOIN audit_results ar ON p.project_id = ar.project_id
                    GROUP BY p.project_id
                    ORDER BY p.updated_at DESC
                    LIMIT ?
                ''', (limit,))
                
                projects = []
                for row in cursor.fetchall():
                    project = dict(row)
                    # Désérialisation des métadonnées
                    if project['metadata']:
                        try:
                            project['metadata'] = json.loads(project['metadata'])
                        except json.JSONDecodeError:
                            project['metadata'] = {}
                    
                    projects.append(project)
                
                return projects
        
        except Exception as e:
            self.logger.error(f"Erreur récupération résumé projets: {e}")
            return []
    
    def delete_project(self, project_id: str) -> bool:
        """Supprime un projet et toutes ses données associées"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Suppression en cascade
                tables = [
                    'activity_logs', 'metrics', 'analyzed_files', 
                    'audit_results', 'audit_sessions', 'projects'
                ]
                
                for table in tables:
                    cursor.execute(f'DELETE FROM {table} WHERE project_id = ?', (project_id,))
                
                conn.commit()
                
                self.logger.info(f"Projet supprimé: {project_id}")
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur suppression projet {project_id}: {e}")
            return False
    
    def cleanup_old_data(self, days_old: int = 30) -> bool:
        """Nettoie les données anciennes"""
        
        try:
            cutoff_date = datetime.now().replace(day=datetime.now().day - days_old).isoformat()
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Suppression des logs anciens
                cursor.execute('DELETE FROM activity_logs WHERE timestamp < ?', (cutoff_date,))
                logs_deleted = cursor.rowcount
                
                # Suppression des métriques anciennes (garder les plus récentes)
                cursor.execute('''
                    DELETE FROM metrics 
                    WHERE recorded_at < ? 
                    AND id NOT IN (
                        SELECT id FROM metrics 
                        WHERE project_id = metrics.project_id 
                        ORDER BY recorded_at DESC 
                        LIMIT 10
                    )
                ''', (cutoff_date,))
                metrics_deleted = cursor.rowcount
                
                conn.commit()
                
                self.logger.info(f"Nettoyage effectué: {logs_deleted} logs, {metrics_deleted} métriques supprimées")
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage données: {e}")
            return False
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Récupère les statistiques de la base de données"""
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                stats = {
                    'database_path': self.db_path,
                    'database_size': os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0,
                    'schema_version': self.schema_version,
                    'tables': {}
                }
                
                # Statistiques par table
                tables = [
                    'projects', 'audit_results', 'analyzed_files', 
                    'metrics', 'audit_sessions', 'activity_logs', 'configurations'
                ]
                
                for table in tables:
                    cursor.execute(f'SELECT COUNT(*) FROM {table}')
                    count = cursor.fetchone()[0]
                    stats['tables'][table] = count
                
                # Statistiques globales
                cursor.execute('SELECT COUNT(DISTINCT project_id) FROM projects')
                stats['total_projects'] = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM audit_results WHERE created_at > date("now", "-7 days")')
                stats['audits_last_week'] = cursor.fetchone()[0]
                
                return stats
        
        except Exception as e:
            self.logger.error(f"Erreur récupération statistiques DB: {e}")
            return {'error': str(e)}
    
    def backup_database(self, backup_path: Optional[str] = None) -> str:
        """Crée une sauvegarde de la base de données"""
        
        try:
            if backup_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = f"{self.db_path}.backup_{timestamp}"
            
            # Sauvegarde simple par copie
            import shutil
            shutil.copy2(self.db_path, backup_path)
            
            self.logger.info(f"Sauvegarde créée: {backup_path}")
            return backup_path
        
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde DB: {e}")
            raise
    
    def close_connections(self):
        """Ferme toutes les connexions ouvertes"""
        try:
            self._connection_cache.clear()
            self.logger.info("Connexions fermées")
        except Exception as e:
            self.logger.error(f"Erreur fermeture connexions: {e}")
