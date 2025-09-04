"""
Service de gestion des fichiers pour ApexGuru
Gestion des uploads, extraction ZIP, et opérations fichiers
"""

import os
import zipfile
import shutil
import tempfile
import hashlib
import logging
import mimetypes
import time
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime

class FileService:
    """Service pour toutes les opérations de gestion de fichiers"""
    
    def __init__(self):
        self.logger = logging.getLogger("FileService")
        
        # Extensions supportées
        self.apex_extensions = ['.cls', '.trigger']
        self.salesforce_extensions = ['.page', '.component', '.app', '.cmp', '.xml']
        self.supported_extensions = self.apex_extensions + self.salesforce_extensions
        
        # Taille maximale des fichiers (en bytes)
        self.max_file_size = 10 * 1024 * 1024  # 10MB
        self.max_zip_size = 100 * 1024 * 1024  # 100MB
        
        # Types MIME autorisés
        self.allowed_mime_types = [
            'application/zip',
            'application/x-zip-compressed',
            'text/plain',
            'application/octet-stream'
        ]
    
    def validate_zip_file(self, zip_path: str) -> Dict[str, Any]:
        """Valide un fichier ZIP uploadé"""
        
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'file_count': 0,
            'apex_file_count': 0,
            'total_size': 0
        }
        
        try:
            # Vérification existence fichier
            if not os.path.exists(zip_path):
                validation_result['is_valid'] = False
                validation_result['errors'].append("Fichier non trouvé")
                return validation_result
            
            # Vérification taille
            file_size = os.path.getsize(zip_path)
            if file_size > self.max_zip_size:
                validation_result['is_valid'] = False
                validation_result['errors'].append(f"Fichier trop volumineux: {file_size / (1024*1024):.1f}MB > {self.max_zip_size / (1024*1024)}MB")
                return validation_result
            
            # Vérification type MIME
            mime_type = mimetypes.guess_type(zip_path)[0]
            if mime_type and mime_type not in self.allowed_mime_types:
                validation_result['warnings'].append(f"Type MIME non standard: {mime_type}")
            
            # Validation du contenu ZIP
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                file_list = zip_ref.namelist()
                validation_result['file_count'] = len(file_list)
                
                apex_files = 0
                total_uncompressed = 0
                
                for file_info in zip_ref.infolist():
                    # Vérification sécurité chemin (éviter directory traversal)
                    if '..' in file_info.filename or file_info.filename.startswith('/'):
                        validation_result['is_valid'] = False
                        validation_result['errors'].append(f"Chemin dangereux détecté: {file_info.filename}")
                        continue
                    
                    # Taille décompressée
                    total_uncompressed += file_info.file_size
                    
                    # Vérification taille fichier individuel
                    if file_info.file_size > self.max_file_size:
                        validation_result['warnings'].append(
                            f"Fichier volumineux: {file_info.filename} ({file_info.file_size / 1024:.1f}KB)"
                        )
                    
                    # Comptage fichiers Apex
                    if any(file_info.filename.lower().endswith(ext) for ext in self.apex_extensions):
                        apex_files += 1
                
                validation_result['apex_file_count'] = apex_files
                validation_result['total_size'] = total_uncompressed
                
                # Vérification minimum de fichiers Apex
                if apex_files == 0:
                    validation_result['is_valid'] = False
                    validation_result['errors'].append("Aucun fichier Apex trouvé (.cls ou .trigger)")
                
                # Vérification taille totale décompressée
                if total_uncompressed > 500 * 1024 * 1024:  # 500MB
                    validation_result['warnings'].append(
                        f"Archive volumineuse une fois décompressée: {total_uncompressed / (1024*1024):.1f}MB"
                    )
        
        except zipfile.BadZipFile:
            validation_result['is_valid'] = False
            validation_result['errors'].append("Fichier ZIP corrompu")
        
        except Exception as e:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Erreur validation: {str(e)}")
        
        return validation_result
    
    def extract_zip_safely(self, zip_path: str, extract_dir: str) -> Dict[str, Any]:
        """Extrait un ZIP de manière sécurisée"""
        
        extraction_result = {
            'success': True,
            'extracted_files': [],
            'errors': [],
            'extract_path': extract_dir
        }
        
        try:
            # Création du dossier de destination
            os.makedirs(extract_dir, exist_ok=True)
            
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                for member in zip_ref.infolist():
                    # Validation sécurité
                    if '..' in member.filename or member.filename.startswith('/'):
                        extraction_result['errors'].append(f"Fichier dangereux ignoré: {member.filename}")
                        continue
                    
                    # Normalisation du chemin
                    safe_path = os.path.normpath(member.filename)
                    full_path = os.path.join(extract_dir, safe_path)
                    
                    # Vérification que le chemin reste dans le dossier cible
                    if not full_path.startswith(os.path.abspath(extract_dir)):
                        extraction_result['errors'].append(f"Tentative d'évasion de répertoire: {member.filename}")
                        continue
                    
                    try:
                        # Extraction du fichier
                        zip_ref.extract(member, extract_dir)
                        extraction_result['extracted_files'].append(safe_path)
                        
                    except Exception as e:
                        extraction_result['errors'].append(f"Erreur extraction {member.filename}: {str(e)}")
            
            if extraction_result['errors']:
                extraction_result['success'] = len(extraction_result['extracted_files']) > 0
        
        except Exception as e:
            extraction_result['success'] = False
            extraction_result['errors'].append(f"Erreur extraction ZIP: {str(e)}")
        
        return extraction_result
    
    def find_apex_files(self, directory: str) -> List[Dict[str, Any]]:
        """Trouve tous les fichiers Apex dans un répertoire"""
        
        apex_files = []
        
        try:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    file_path = os.path.join(root, file)
                    relative_path = os.path.relpath(file_path, directory)
                    
                    # Vérification extension
                    if any(file.lower().endswith(ext) for ext in self.apex_extensions):
                        try:
                            file_info = self._analyze_apex_file(file_path, relative_path)
                            apex_files.append(file_info)
                        
                        except Exception as e:
                            self.logger.warning(f"Erreur analyse fichier {file_path}: {e}")
                            # Ajout du fichier avec info minimale
                            apex_files.append({
                                'path': file_path,
                                'relative_path': relative_path,
                                'name': file,
                                'type': self._detect_apex_type(file),
                                'size': os.path.getsize(file_path) if os.path.exists(file_path) else 0,
                                'error': str(e)
                            })
        
        except Exception as e:
            self.logger.error(f"Erreur parcours répertoire {directory}: {e}")
        
        return apex_files
    
    def _analyze_apex_file(self, file_path: str, relative_path: str) -> Dict[str, Any]:
        """Analyse un fichier Apex pour extraire des métadonnées"""
        
        file_info = {
            'path': file_path,
            'relative_path': relative_path,
            'name': os.path.basename(file_path),
            'type': self._detect_apex_type(file_path),
            'size': os.path.getsize(file_path),
            'lines': 0,
            'last_modified': datetime.fromtimestamp(os.path.getmtime(file_path)),
            'encoding': 'utf-8',
            'has_tests': False,
            'class_name': None,
            'trigger_object': None
        }
        
        try:
            # Lecture et analyse du contenu
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            lines = content.split('\n')
            file_info['lines'] = len(lines)
            
            # Détection du type et extraction des métadonnées
            if file_info['type'] == 'class':
                file_info.update(self._analyze_apex_class(content))
            elif file_info['type'] == 'trigger':
                file_info.update(self._analyze_apex_trigger(content))
        
        except UnicodeDecodeError:
            # Tentative avec d'autres encodages
            for encoding in ['latin-1', 'cp1252']:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                    file_info['encoding'] = encoding
                    break
                except UnicodeDecodeError:
                    continue
            else:
                file_info['error'] = "Impossible de décoder le fichier"
        
        except Exception as e:
            file_info['error'] = str(e)
        
        return file_info
    
    def _detect_apex_type(self, file_path: str) -> str:
        """Détecte le type d'un fichier Apex"""
        
        if file_path.lower().endswith('.cls'):
            return 'class'
        elif file_path.lower().endswith('.trigger'):
            return 'trigger'
        else:
            return 'unknown'
    
    def _analyze_apex_class(self, content: str) -> Dict[str, Any]:
        """Analyse spécifique d'une classe Apex"""
        
        analysis = {
            'has_tests': '@isTest' in content or 'testMethod' in content,
            'is_test_class': '@isTest' in content and 'class' in content,
            'sharing_mode': 'not_specified',
            'is_global': 'global class' in content,
            'is_abstract': 'abstract class' in content,
            'is_virtual': 'virtual class' in content
        }
        
        # Extraction du nom de classe
        import re
        class_match = re.search(r'(?:public|private|global)\s+(?:abstract\s+|virtual\s+)?class\s+(\w+)', content, re.IGNORECASE)
        if class_match:
            analysis['class_name'] = class_match.group(1)
        
        # Mode de partage
        if 'with sharing' in content:
            analysis['sharing_mode'] = 'with_sharing'
        elif 'without sharing' in content:
            analysis['sharing_mode'] = 'without_sharing'
        elif 'inherited sharing' in content:
            analysis['sharing_mode'] = 'inherited_sharing'
        
        return analysis
    
    def _analyze_apex_trigger(self, content: str) -> Dict[str, Any]:
        """Analyse spécifique d'un trigger Apex"""
        
        analysis = {}
        
        # Extraction des informations du trigger
        import re
        trigger_match = re.search(r'trigger\s+(\w+)\s+on\s+(\w+)\s*\(([^)]+)\)', content, re.IGNORECASE)
        
        if trigger_match:
            analysis['trigger_name'] = trigger_match.group(1)
            analysis['trigger_object'] = trigger_match.group(2)
            analysis['trigger_events'] = [event.strip() for event in trigger_match.group(3).split(',')]
        
        return analysis
    
    def create_backup(self, source_dir: str, backup_name: Optional[str] = None) -> str:
        """Crée une sauvegarde d'un répertoire"""
        
        if not backup_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"backup_{timestamp}"
        
        backup_dir = os.path.join(os.path.dirname(source_dir), backup_name)
        
        try:
            if os.path.exists(backup_dir):
                shutil.rmtree(backup_dir)
            
            shutil.copytree(source_dir, backup_dir)
            self.logger.info(f"Sauvegarde créée: {backup_dir}")
            
            return backup_dir
        
        except Exception as e:
            self.logger.error(f"Erreur création sauvegarde: {e}")
            raise
    
    def clean_temp_files(self, temp_dir: str, max_age_hours: int = 24):
        """Nettoie les fichiers temporaires anciens"""
        
        try:
            if not os.path.exists(temp_dir):
                return
            
            current_time = time.time()
            max_age_seconds = max_age_hours * 3600
            
            for item in os.listdir(temp_dir):
                item_path = os.path.join(temp_dir, item)
                
                try:
                    # Vérification âge du fichier/dossier
                    if os.path.getmtime(item_path) < current_time - max_age_seconds:
                        if os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                        else:
                            os.remove(item_path)
                        
                        self.logger.debug(f"Fichier temporaire supprimé: {item_path}")
                
                except Exception as e:
                    self.logger.warning(f"Erreur suppression {item_path}: {e}")
        
        except Exception as e:
            self.logger.error(f"Erreur nettoyage dossier temporaire: {e}")
    
    def get_disk_space_info(self, path: str = ".") -> Dict[str, Any]:
        """Récupère les informations d'espace disque"""
        
        try:
            if os.name == 'nt':  # Windows
                import ctypes
                free_bytes = ctypes.c_ulonglong(0)
                total_bytes = ctypes.c_ulonglong(0)
                ctypes.windll.kernel32.GetDiskFreeSpaceExW(
                    ctypes.c_wchar_p(path),
                    ctypes.pointer(free_bytes),
                    ctypes.pointer(total_bytes),
                    None
                )
                
                total = total_bytes.value
                free = free_bytes.value
                used = total - free
            
            else:  # Unix-like
                statvfs = os.statvfs(path)
                total = statvfs.f_frsize * statvfs.f_blocks
                free = statvfs.f_frsize * statvfs.f_available
                used = total - free
            
            return {
                'total': total,
                'used': used,
                'free': free,
                'used_percent': (used / total * 100) if total > 0 else 0,
                'free_percent': (free / total * 100) if total > 0 else 0,
                'total_gb': total / (1024**3),
                'used_gb': used / (1024**3),
                'free_gb': free / (1024**3)
            }
        
        except Exception as e:
            self.logger.error(f"Erreur récupération espace disque: {e}")
            return {
                'total': 0,
                'used': 0,
                'free': 0,
                'used_percent': 0,
                'free_percent': 0,
                'total_gb': 0,
                'used_gb': 0,
                'free_gb': 0,
                'error': str(e)
            }
    
    def calculate_directory_size(self, directory: str) -> int:
        """Calcule la taille totale d'un répertoire"""
        
        total_size = 0
        
        try:
            for dirpath, dirnames, filenames in os.walk(directory):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    try:
                        total_size += os.path.getsize(filepath)
                    except (OSError, FileNotFoundError):
                        continue
        
        except Exception as e:
            self.logger.error(f"Erreur calcul taille répertoire {directory}: {e}")
        
        return total_size
    
    def create_project_structure(self, base_dir: str, project_id: str) -> Dict[str, str]:
        """Crée la structure de répertoires pour un projet"""
        
        project_structure = {
            'project_dir': os.path.join(base_dir, f"project_{project_id}"),
            'source_dir': os.path.join(base_dir, f"project_{project_id}", "source"),
            'corrected_dir': os.path.join(base_dir, f"project_{project_id}", "corrected"),
            'tests_dir': os.path.join(base_dir, f"project_{project_id}", "tests"),
            'docs_dir': os.path.join(base_dir, f"project_{project_id}", "documentation"),
            'reports_dir': os.path.join(base_dir, f"project_{project_id}", "reports"),
            'backup_dir': os.path.join(base_dir, f"project_{project_id}", "backup")
        }
        
        try:
            for dir_name, dir_path in project_structure.items():
                os.makedirs(dir_path, exist_ok=True)
            
            self.logger.info(f"Structure projet créée: {project_structure['project_dir']}")
        
        except Exception as e:
            self.logger.error(f"Erreur création structure projet: {e}")
            raise
        
        return project_structure
    
    def generate_file_hash(self, file_path: str, algorithm: str = 'sha256') -> str:
        """Génère un hash d'un fichier"""
        
        try:
            hash_algo = hashlib.new(algorithm)
            
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_algo.update(chunk)
            
            return hash_algo.hexdigest()
        
        except Exception as e:
            self.logger.error(f"Erreur génération hash pour {file_path}: {e}")
            return ""
    
    def compare_files(self, file1_path: str, file2_path: str) -> Dict[str, Any]:
        """Compare deux fichiers"""
        
        comparison = {
            'are_identical': False,
            'size_diff': 0,
            'hash_match': False,
            'encoding_match': True,
            'error': None
        }
        
        try:
            # Vérification existence
            if not (os.path.exists(file1_path) and os.path.exists(file2_path)):
                comparison['error'] = "Un ou plusieurs fichiers n'existent pas"
                return comparison
            
            # Comparaison taille
            size1 = os.path.getsize(file1_path)
            size2 = os.path.getsize(file2_path)
            comparison['size_diff'] = size2 - size1
            
            # Comparaison hash
            hash1 = self.generate_file_hash(file1_path)
            hash2 = self.generate_file_hash(file2_path)
            comparison['hash_match'] = hash1 == hash2
            comparison['are_identical'] = comparison['hash_match']
            
            # Si pas identiques, comparaison contenu textuel
            if not comparison['are_identical']:
                try:
                    with open(file1_path, 'r', encoding='utf-8') as f1, \
                         open(file2_path, 'r', encoding='utf-8') as f2:
                        content1 = f1.read()
                        content2 = f2.read()
                        comparison['content_identical'] = content1 == content2
                
                except UnicodeDecodeError:
                    comparison['encoding_match'] = False
        
        except Exception as e:
            comparison['error'] = str(e)
        
        return comparison
    
    def secure_delete(self, file_path: str, passes: int = 3) -> bool:
        """Suppression sécurisée d'un fichier"""
        
        try:
            if not os.path.exists(file_path):
                return True
            
            # Écriture aléatoire sur le fichier
            file_size = os.path.getsize(file_path)
            
            with open(file_path, 'r+b') as f:
                for _ in range(passes):
                    f.seek(0)
                    f.write(os.urandom(file_size))
                    f.flush()
                    os.fsync(f.fileno())
            
            # Suppression finale
            os.remove(file_path)
            
            return True
        
        except Exception as e:
            self.logger.error(f"Erreur suppression sécurisée {file_path}: {e}")
            return False
    
    def get_file_stats(self, directory: str) -> Dict[str, Any]:
        """Récupère les statistiques d'un répertoire"""
        
        stats = {
            'total_files': 0,
            'total_directories': 0,
            'total_size': 0,
            'apex_files': 0,
            'test_files': 0,
            'largest_file': {'name': '', 'size': 0},
            'file_types': {},
            'encoding_issues': []
        }
        
        try:
            for root, dirs, files in os.walk(directory):
                stats['total_directories'] += len(dirs)
                
                for file in files:
                    file_path = os.path.join(root, file)
                    
                    try:
                        file_size = os.path.getsize(file_path)
                        stats['total_files'] += 1
                        stats['total_size'] += file_size
                        
                        # Plus gros fichier
                        if file_size > stats['largest_file']['size']:
                            stats['largest_file'] = {
                                'name': os.path.relpath(file_path, directory),
                                'size': file_size
                            }
                        
                        # Types de fichiers
                        extension = os.path.splitext(file)[1].lower()
                        stats['file_types'][extension] = stats['file_types'].get(extension, 0) + 1
                        
                        # Fichiers Apex
                        if extension in self.apex_extensions:
                            stats['apex_files'] += 1
                            
                            # Vérification si c'est un test
                            try:
                                with open(file_path, 'r', encoding='utf-8') as f:
                                    content = f.read(1000)  # Premier 1000 chars
                                    if '@isTest' in content or 'testMethod' in content:
                                        stats['test_files'] += 1
                            
                            except UnicodeDecodeError:
                                stats['encoding_issues'].append(os.path.relpath(file_path, directory))
                            except Exception:
                                pass
                    
                    except (OSError, FileNotFoundError):
                        continue
        
        except Exception as e:
            stats['error'] = str(e)
        
        return stats
