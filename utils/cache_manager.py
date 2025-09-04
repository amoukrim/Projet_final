"""
Gestionnaire de cache pour ApexGuru
Optimise les performances en cachant les résultats fréquemment utilisés
"""

import os
import json
import pickle
import hashlib
import logging
import threading
import time
from typing import Dict, Any, Optional, Callable, Union
from datetime import datetime, timedelta
from pathlib import Path

class CacheEntry:
    """Entrée de cache avec métadonnées"""
    
    def __init__(self, key: str, value: Any, ttl: Optional[int] = None):
        self.key = key
        self.value = value
        self.created_at = datetime.now()
        self.ttl = ttl
        self.access_count = 0
        self.last_accessed = self.created_at
        self.size = self._calculate_size(value)
    
    def _calculate_size(self, value: Any) -> int:
        """Calcule la taille approximative d'une valeur"""
        try:
            if isinstance(value, (str, bytes)):
                return len(value)
            elif isinstance(value, (list, tuple)):
                return sum(self._calculate_size(item) for item in value)
            elif isinstance(value, dict):
                return sum(self._calculate_size(k) + self._calculate_size(v) for k, v in value.items())
            else:
                return len(str(value))
        except Exception:
            return 1024  # Taille par défaut
    
    def is_expired(self) -> bool:
        """Vérifie si l'entrée a expiré"""
        if self.ttl is None:
            return False
        
        return datetime.now() > self.created_at + timedelta(seconds=self.ttl)
    
    def access(self) -> Any:
        """Marque l'entrée comme accédée et retourne la valeur"""
        self.access_count += 1
        self.last_accessed = datetime.now()
        return self.value

class CacheManager:
    """Gestionnaire de cache multi-niveaux pour ApexGuru"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = logging.getLogger("CacheManager")
        
        # Configuration par défaut
        self.config = {
            'max_memory_size': 256 * 1024 * 1024,  # 256MB
            'max_disk_size': 1024 * 1024 * 1024,   # 1GB
            'default_ttl': 3600,                    # 1 heure
            'cleanup_interval': 300,                # 5 minutes
            'compression_enabled': True,
            'encryption_enabled': False,
            'cache_directory': os.path.join(os.getcwd(), 'cache')
        }
        
        if config:
            self.config.update(config)
        
        # Cache en mémoire
        self._memory_cache: Dict[str, CacheEntry] = {}
        self._memory_size = 0
        self._memory_lock = threading.RLock()
        
        # Cache disque
        self.cache_dir = Path(self.config['cache_directory'])
        self.cache_dir.mkdir(exist_ok=True)
        
        # Statistiques
        self.stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'memory_usage': 0,
            'disk_usage': 0,
            'total_entries': 0
        }
        self._stats_lock = threading.Lock()
        
        # Thread de nettoyage
        self._cleanup_thread = None
        self._stop_cleanup = threading.Event()
        self._start_cleanup_thread()
        
        # Sérialiseurs
        self.serializers = {
            'json': (json.dumps, json.loads),
            'pickle': (pickle.dumps, pickle.loads)
        }
    
    def _start_cleanup_thread(self):
        """Démarre le thread de nettoyage périodique"""
        if self._cleanup_thread is None or not self._cleanup_thread.is_alive():
            self._cleanup_thread = threading.Thread(
                target=self._periodic_cleanup,
                daemon=True
            )
            self._cleanup_thread.start()
            self.logger.info("Thread de nettoyage démarré")
    
    def _periodic_cleanup(self):
        """Nettoyage périodique du cache"""
        while not self._stop_cleanup.wait(self.config['cleanup_interval']):
            try:
                self._cleanup_expired()
                self._enforce_size_limits()
                self._update_disk_usage()
            except Exception as e:
                self.logger.error(f"Erreur nettoyage périodique: {e}")
    
    def _generate_key(self, key: Union[str, Dict[str, Any]]) -> str:
        """Génère une clé de cache normalisée"""
        if isinstance(key, dict):
            # Sérialisation déterministe pour les dictionnaires
            key_str = json.dumps(key, sort_keys=True, default=str)
        else:
            key_str = str(key)
        
        # Hash pour éviter les clés trop longues
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def _get_disk_path(self, key: str) -> Path:
        """Retourne le chemin disque pour une clé"""
        # Répartition en sous-dossiers pour éviter trop de fichiers par dossier
        subdir = key[:2]
        return self.cache_dir / subdir / f"{key}.cache"
    
    def get(self, key: Union[str, Dict[str, Any]], default: Any = None) -> Any:
        """Récupère une valeur du cache"""
        cache_key = self._generate_key(key)
        
        # Vérification cache mémoire
        with self._memory_lock:
            if cache_key in self._memory_cache:
                entry = self._memory_cache[cache_key]
                
                if entry.is_expired():
                    del self._memory_cache[cache_key]
                    self._memory_size -= entry.size
                    self._update_stats('miss')
                else:
                    self._update_stats('hit')
                    return entry.access()
        
        # Vérification cache disque
        disk_path = self._get_disk_path(cache_key)
        if disk_path.exists():
            try:
                with open(disk_path, 'rb') as f:
                    data = pickle.load(f)
                
                # Vérification expiration
                if 'ttl' in data and data['ttl']:
                    created_at = datetime.fromisoformat(data['created_at'])
                    if datetime.now() > created_at + timedelta(seconds=data['ttl']):
                        disk_path.unlink()
                        self._update_stats('miss')
                        return default
                
                value = data['value']
                
                # Promotion vers cache mémoire si possible
                self._try_promote_to_memory(cache_key, value, data.get('ttl'))
                
                self._update_stats('hit')
                return value
            
            except Exception as e:
                self.logger.warning(f"Erreur lecture cache disque {cache_key}: {e}")
                try:
                    disk_path.unlink()
                except Exception:
                    pass
        
        self._update_stats('miss')
        return default
    
    def set(self, key: Union[str, Dict[str, Any]], value: Any, 
           ttl: Optional[int] = None, force_disk: bool = False) -> bool:
        """Stocke une valeur dans le cache"""
        cache_key = self._generate_key(key)
        
        if ttl is None:
            ttl = self.config['default_ttl']
        
        entry = CacheEntry(cache_key, value, ttl)
        
        # Tentative de stockage en mémoire (sauf si force_disk)
        if not force_disk and self._can_store_in_memory(entry):
            with self._memory_lock:
                # Suppression ancienne entrée si elle existe
                if cache_key in self._memory_cache:
                    old_entry = self._memory_cache[cache_key]
                    self._memory_size -= old_entry.size
                
                self._memory_cache[cache_key] = entry
                self._memory_size += entry.size
                
                # Éviction si nécessaire
                self._evict_memory_if_needed()
                
                self.logger.debug(f"Valeur stockée en mémoire: {cache_key}")
                return True
        
        # Stockage sur disque
        return self._store_to_disk(cache_key, value, ttl)
    
    def _can_store_in_memory(self, entry: CacheEntry) -> bool:
        """Vérifie si une entrée peut être stockée en mémoire"""
        max_entry_size = self.config['max_memory_size'] * 0.1  # Max 10% de la taille totale
        
        return (entry.size <= max_entry_size and 
                self._memory_size + entry.size <= self.config['max_memory_size'])
    
    def _try_promote_to_memory(self, key: str, value: Any, ttl: Optional[int]):
        """Tente de promouvoir une valeur du disque vers la mémoire"""
        entry = CacheEntry(key, value, ttl)
        
        if self._can_store_in_memory(entry):
            with self._memory_lock:
                self._memory_cache[key] = entry
                self._memory_size += entry.size
                self._evict_memory_if_needed()
    
    def _store_to_disk(self, key: str, value: Any, ttl: Optional[int]) -> bool:
        """Stocke une valeur sur disque"""
        try:
            disk_path = self._get_disk_path(key)
            disk_path.parent.mkdir(parents=True, exist_ok=True)
            
            data = {
                'value': value,
                'created_at': datetime.now().isoformat(),
                'ttl': ttl
            }
            
            with open(disk_path, 'wb') as f:
                pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
            
            self.logger.debug(f"Valeur stockée sur disque: {key}")
            return True
        
        except Exception as e:
            self.logger.error(f"Erreur stockage disque {key}: {e}")
            return False
    
    def _evict_memory_if_needed(self):
        """Éviction des entrées mémoire si nécessaire"""
        while self._memory_size > self.config['max_memory_size']:
            # Éviction LRU (Least Recently Used)
            oldest_key = min(
                self._memory_cache.keys(),
                key=lambda k: self._memory_cache[k].last_accessed
            )
            
            evicted_entry = self._memory_cache.pop(oldest_key)
            self._memory_size -= evicted_entry.size
            self._update_stats('eviction')
            
            self.logger.debug(f"Éviction mémoire: {oldest_key}")
    
    def delete(self, key: Union[str, Dict[str, Any]]) -> bool:
        """Supprime une entrée du cache"""
        cache_key = self._generate_key(key)
        deleted = False
        
        # Suppression mémoire
        with self._memory_lock:
            if cache_key in self._memory_cache:
                entry = self._memory_cache.pop(cache_key)
                self._memory_size -= entry.size
                deleted = True
        
        # Suppression disque
        disk_path = self._get_disk_path(cache_key)
        if disk_path.exists():
            try:
                disk_path.unlink()
                deleted = True
            except Exception as e:
                self.logger.warning(f"Erreur suppression disque {cache_key}: {e}")
        
        return deleted
    
    def clear(self, pattern: Optional[str] = None) -> int:
        """Vide le cache (optionnellement selon un pattern)"""
        deleted_count = 0
        
        # Nettoyage mémoire
        with self._memory_lock:
            if pattern:
                keys_to_delete = [k for k in self._memory_cache.keys() if pattern in k]
                for key in keys_to_delete:
                    entry = self._memory_cache.pop(key)
                    self._memory_size -= entry.size
                    deleted_count += 1
            else:
                deleted_count += len(self._memory_cache)
                self._memory_cache.clear()
                self._memory_size = 0
        
        # Nettoyage disque
        try:
            if pattern:
                for cache_file in self.cache_dir.rglob("*.cache"):
                    if pattern in cache_file.stem:
                        cache_file.unlink()
                        deleted_count += 1
            else:
                import shutil
                shutil.rmtree(self.cache_dir)
                self.cache_dir.mkdir(exist_ok=True)
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage disque: {e}")
        
        self.logger.info(f"Cache vidé: {deleted_count} entrées supprimées")
        return deleted_count
    
    def _cleanup_expired(self):
        """Nettoie les entrées expirées"""
        # Nettoyage mémoire
        with self._memory_lock:
            expired_keys = [
                key for key, entry in self._memory_cache.items()
                if entry.is_expired()
            ]
            
            for key in expired_keys:
                entry = self._memory_cache.pop(key)
                self._memory_size -= entry.size
        
        # Nettoyage disque
        try:
            for cache_file in self.cache_dir.rglob("*.cache"):
                try:
                    with open(cache_file, 'rb') as f:
                        data = pickle.load(f)
                    
                    if 'ttl' in data and data['ttl']:
                        created_at = datetime.fromisoformat(data['created_at'])
                        if datetime.now() > created_at + timedelta(seconds=data['ttl']):
                            cache_file.unlink()
                
                except Exception:
                    # Fichier corrompu, suppression
                    try:
                        cache_file.unlink()
                    except Exception:
                        pass
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage expirations: {e}")
    
    def _enforce_size_limits(self):
        """Applique les limites de taille du cache"""
        # Limite disque
        current_disk_size = sum(
            f.stat().st_size for f in self.cache_dir.rglob("*.cache")
            if f.exists()
        )
        
        if current_disk_size > self.config['max_disk_size']:
            # Suppression des fichiers les plus anciens
            cache_files = list(self.cache_dir.rglob("*.cache"))
            cache_files.sort(key=lambda f: f.stat().st_mtime)
            
            while current_disk_size > self.config['max_disk_size'] * 0.8:  # Réduire à 80%
                if not cache_files:
                    break
                
                oldest_file = cache_files.pop(0)
                try:
                    file_size = oldest_file.stat().st_size
                    oldest_file.unlink()
                    current_disk_size -= file_size
                except Exception:
                    continue
    
    def _update_disk_usage(self):
        """Met à jour les statistiques d'utilisation disque"""
        try:
            disk_usage = sum(
                f.stat().st_size for f in self.cache_dir.rglob("*.cache")
                if f.exists()
            )
            
            with self._stats_lock:
                self.stats['disk_usage'] = disk_usage
                self.stats['memory_usage'] = self._memory_size
                self.stats['total_entries'] = len(self._memory_cache) + len(list(self.cache_dir.rglob("*.cache")))
        
        except Exception as e:
            self.logger.error(f"Erreur mise à jour statistiques: {e}")
    
    def _update_stats(self, operation: str):
        """Met à jour les statistiques"""
        with self._stats_lock:
            if operation == 'hit':
                self.stats['hits'] += 1
            elif operation == 'miss':
                self.stats['misses'] += 1
            elif operation == 'eviction':
                self.stats['evictions'] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques du cache"""
        with self._stats_lock:
            total_requests = self.stats['hits'] + self.stats['misses']
            hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0
            
            return {
                **self.stats.copy(),
                'hit_rate': hit_rate,
                'memory_usage_mb': self.stats['memory_usage'] / (1024 * 1024),
                'disk_usage_mb': self.stats['disk_usage'] / (1024 * 1024),
                'memory_limit_mb': self.config['max_memory_size'] / (1024 * 1024),
                'disk_limit_mb': self.config['max_disk_size'] / (1024 * 1024)
            }
    
    def invalidate_pattern(self, pattern: str) -> int:
        """Invalide toutes les entrées correspondant à un pattern"""
        return self.clear(pattern)
    
    def cache_function(self, ttl: Optional[int] = None, key_func: Optional[Callable] = None):
        """Décorateur pour mettre en cache les résultats de fonction"""
        def decorator(func):
            def wrapper(*args, **kwargs):
                # Génération de la clé de cache
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = {
                        'function': func.__name__,
                        'args': args,
                        'kwargs': kwargs
                    }
                
                # Tentative de récupération du cache
                result = self.get(cache_key)
                if result is not None:
                    return result
                
                # Exécution et mise en cache
                result = func(*args, **kwargs)
                self.set(cache_key, result, ttl)
                
                return result
            
            return wrapper
        return decorator
    
    def preload_cache(self, data: Dict[str, Any], ttl: Optional[int] = None):
        """Précharge le cache avec des données"""
        for key, value in data.items():
            self.set(key, value, ttl)
        
        self.logger.info(f"Cache préchargé avec {len(data)} entrées")
    
    def export_cache(self, export_path: str) -> bool:
        """Exporte le cache vers un fichier"""
        try:
            export_data = {
                'memory_cache': {},
                'metadata': {
                    'exported_at': datetime.now().isoformat(),
                    'config': self.config,
                    'stats': self.get_stats()
                }
            }
            
            # Export cache mémoire
            with self._memory_lock:
                for key, entry in self._memory_cache.items():
                    export_data['memory_cache'][key] = {
                        'value': entry.value,
                        'created_at': entry.created_at.isoformat(),
                        'ttl': entry.ttl,
                        'access_count': entry.access_count
                    }
            
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            self.logger.info(f"Cache exporté vers: {export_path}")
            return True
        
        except Exception as e:
            self.logger.error(f"Erreur export cache: {e}")
            return False
    
    def import_cache(self, import_path: str) -> bool:
        """Importe le cache depuis un fichier"""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            # Import cache mémoire
            memory_cache = import_data.get('memory_cache', {})
            
            for key, entry_data in memory_cache.items():
                value = entry_data['value']
                ttl = entry_data.get('ttl')
                
                # Vérification si non expiré
                created_at = datetime.fromisoformat(entry_data['created_at'])
                if ttl and datetime.now() > created_at + timedelta(seconds=ttl):
                    continue
                
                self.set(key, value, ttl)
            
            self.logger.info(f"Cache importé depuis: {import_path}")
            return True
        
        except Exception as e:
            self.logger.error(f"Erreur import cache: {e}")
            return False
    
    def shutdown(self):
        """Arrêt propre du gestionnaire de cache"""
        self.logger.info("Arrêt du gestionnaire de cache")
        
        # Arrêt du thread de nettoyage
        self._stop_cleanup.set()
        if self._cleanup_thread and self._cleanup_thread.is_alive():
            self._cleanup_thread.join(timeout=5)
        
        # Nettoyage final
        self._cleanup_expired()
        
        self.logger.info("Gestionnaire de cache arrêté")
    
    def __del__(self):
        """Nettoyage à la destruction"""
        try:
            self.shutdown()
        except Exception:
            pass
