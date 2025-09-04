"""
Service d'intégration avec PMD pour l'analyse statique du code Apex
"""

import os
import json
import subprocess
import tempfile
import shutil
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path

class PMDService:
    """Service pour l'exécution et l'intégration de PMD"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("PMDService")
        
        # Configuration PMD
        self.pmd_config = config.get('PMD_CONFIG', {})
        self.pmd_dir = self.pmd_config.get('pmd_dir', os.path.join(os.getcwd(), 'tools', 'pmd'))
        self.cache_dir = config.get('CACHE_DIR', os.path.join(os.getcwd(), 'cache'))
        
        # Rulesets par défaut
        self.default_rulesets = [
            'rulesets/apex/quickstart.xml',
            'rulesets/apex/security.xml',
            'rulesets/apex/performance.xml',
            'rulesets/apex/design.xml',
            'rulesets/apex/bestpractices.xml',
            'rulesets/apex/codestyle.xml',
            'rulesets/apex/documentation.xml',
            'rulesets/apex/errorprone.xml'
        ]
        
        # Niveaux de priorité PMD
        self.priority_mapping = {
            1: 'critical',
            2: 'high', 
            3: 'medium',
            4: 'low',
            5: 'info'
        }
        
        # Vérification de l'installation PMD
        self._verify_pmd_installation()
    
    def _verify_pmd_installation(self):
        """Vérifie que PMD est installé et accessible"""
        try:
            pmd_executable = self._get_pmd_executable()
            
            if not os.path.exists(pmd_executable):
                self.logger.warning(f"PMD non trouvé à: {pmd_executable}")
                self._download_pmd()
            
            # Test de l'exécution
            result = subprocess.run(
                [pmd_executable, '--version'],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                self.logger.info(f"PMD détecté: {result.stdout.strip()}")
            else:
                self.logger.error("PMD ne peut pas s'exécuter correctement")
        
        except Exception as e:
            self.logger.error(f"Erreur vérification PMD: {e}")
    
    def _get_pmd_executable(self) -> str:
        """Retourne le chemin vers l'exécutable PMD"""
        if os.name == 'nt':  # Windows
            return os.path.join(self.pmd_dir, 'bin', 'pmd.bat')
        else:
            return os.path.join(self.pmd_dir, 'bin', 'pmd')
    
    def _download_pmd(self):
        """Télécharge et installe PMD si nécessaire"""
        try:
            pmd_version = self.pmd_config.get('version', '7.0.0')
            self.logger.info(f"Téléchargement de PMD version {pmd_version}")
            
            # URL de téléchargement PMD
            download_url = f"https://github.com/pmd/pmd/releases/download/pmd_releases%2F{pmd_version}/pmd-dist-{pmd_version}-bin.zip"
            
            # Création du dossier PMD
            os.makedirs(self.pmd_dir, exist_ok=True)
            
            # Téléchargement et extraction
            import urllib.request
            import zipfile
            
            temp_zip = os.path.join(tempfile.gettempdir(), f"pmd-{pmd_version}.zip")
            
            urllib.request.urlretrieve(download_url, temp_zip)
            
            with zipfile.ZipFile(temp_zip, 'r') as zip_ref:
                zip_ref.extractall(self.pmd_dir)
            
            # Nettoyage
            os.remove(temp_zip)
            
            self.logger.info("PMD installé avec succès")
        
        except Exception as e:
            self.logger.error(f"Erreur téléchargement PMD: {e}")
    
    def analyze_directory(self, source_dir: str, rulesets: Optional[List[str]] = None) -> Dict[str, List[Dict[str, Any]]]:
        """Analyse un répertoire complet avec PMD"""
        
        if not rulesets:
            rulesets = self.default_rulesets
        
        try:
            # Fichiers Apex à analyser
            apex_files = self._find_apex_files(source_dir)
            
            if not apex_files:
                self.logger.warning(f"Aucun fichier Apex trouvé dans {source_dir}")
                return {}
            
            # Exécution PMD
            pmd_results = self._run_pmd_analysis(source_dir, rulesets)
            
            # Traitement des résultats
            processed_results = self._process_pmd_output(pmd_results, source_dir)
            
            return processed_results
        
        except Exception as e:
            self.logger.error(f"Erreur analyse PMD: {e}")
            return {}
    
    def analyze_file(self, file_path: str, rulesets: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Analyse un fichier unique avec PMD"""
        
        if not os.path.exists(file_path):
            self.logger.error(f"Fichier non trouvé: {file_path}")
            return []
        
        # Création d'un répertoire temporaire
        with tempfile.TemporaryDirectory() as temp_dir:
            # Copie du fichier dans le répertoire temporaire
            temp_file = os.path.join(temp_dir, os.path.basename(file_path))
            shutil.copy2(file_path, temp_file)
            
            # Analyse du répertoire temporaire
            results = self.analyze_directory(temp_dir, rulesets)
            
            # Retour des résultats pour ce fichier
            file_name = os.path.basename(file_path)
            return results.get(file_name, [])
    
    def _find_apex_files(self, directory: str) -> List[str]:
        """Trouve tous les fichiers Apex dans un répertoire"""
        apex_files = []
        
        apex_extensions = ['.cls', '.trigger', '.page', '.component']
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                if any(file.endswith(ext) for ext in apex_extensions):
                    apex_files.append(os.path.join(root, file))
        
        return apex_files
    
    def _run_pmd_analysis(self, source_dir: str, rulesets: List[str]) -> str:
        """Exécute l'analyse PMD et retourne les résultats"""
        
        # Préparation de la commande PMD
        pmd_executable = self._get_pmd_executable()
        
        # Fichier de sortie temporaire
        output_file = os.path.join(tempfile.gettempdir(), f"pmd_output_{os.getpid()}.json")
        
        # Construction de la commande
        rulesets_str = ','.join(rulesets)
        
        command = [
            pmd_executable,
            'check',
            '--dir', source_dir,
            '--rulesets', rulesets_str,
            '--format', 'json',
            '--report-file', output_file,
            '--cache', os.path.join(self.cache_dir, 'pmd_cache'),
            '--no-progress'
        ]
        
        # Ajout d'options spécifiques
        cpu_config = self.config.get('cpu_config', {})
        max_workers = cpu_config.get('max_workers', 4)
        command.extend(['--threads', str(max_workers)])
        
        try:
            self.logger.info(f"Exécution PMD: {' '.join(command[:5])}...")
            
            # Exécution avec timeout
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300,  # 5 minutes max
                cwd=self.pmd_dir
            )
            
            # PMD peut retourner un code non-zero même en cas de succès
            # (si des violations sont trouvées)
            if result.returncode > 1:  # Erreur réelle
                self.logger.error(f"Erreur PMD: {result.stderr}")
                return "{}"
            
            # Lecture du fichier de sortie
            if os.path.exists(output_file):
                with open(output_file, 'r', encoding='utf-8') as f:
                    output = f.read()
                
                # Nettoyage
                os.remove(output_file)
                
                return output
            else:
                self.logger.warning("Fichier de sortie PMD non créé")
                return "{}"
        
        except subprocess.TimeoutExpired:
            self.logger.error("Timeout PMD - analyse trop longue")
            return "{}"
        
        except Exception as e:
            self.logger.error(f"Erreur exécution PMD: {e}")
            return "{}"
    
    def _process_pmd_output(self, pmd_json: str, source_dir: str) -> Dict[str, List[Dict[str, Any]]]:
        """Traite la sortie JSON de PMD"""
        
        try:
            if not pmd_json or pmd_json.strip() == "{}":
                return {}
            
            pmd_data = json.loads(pmd_json)
            processed_results = {}
            
            # Structure attendue: {"files": [...]}
            files = pmd_data.get('files', [])
            
            for file_data in files:
                file_path = file_data.get('filename', '')
                violations = file_data.get('violations', [])
                
                # Nom relatif du fichier
                relative_path = os.path.relpath(file_path, source_dir)
                
                processed_violations = []
                
                for violation in violations:
                    processed_violation = {
                        'rule': violation.get('rule', 'Unknown'),
                        'ruleset': violation.get('ruleSet', 'General'),
                        'priority': violation.get('priority', 3),
                        'severity': self.priority_mapping.get(violation.get('priority', 3), 'medium'),
                        'message': violation.get('description', ''),
                        'beginline': violation.get('beginLine', 0),
                        'endline': violation.get('endLine', 0),
                        'begincolumn': violation.get('beginColumn', 0),
                        'endcolumn': violation.get('endColumn', 0),
                        'external_info_url': violation.get('externalInfoUrl', ''),
                        'class': violation.get('className', ''),
                        'method': violation.get('methodName', ''),
                        'variable': violation.get('variableName', '')
                    }
                    
                    processed_violations.append(processed_violation)
                
                if processed_violations:
                    processed_results[relative_path] = processed_violations
            
            self.logger.info(f"PMD analyse terminée: {len(processed_results)} fichiers avec violations")
            return processed_results
        
        except json.JSONDecodeError as e:
            self.logger.error(f"Erreur parsing JSON PMD: {e}")
            return {}
        
        except Exception as e:
            self.logger.error(f"Erreur traitement sortie PMD: {e}")
            return {}
    
    def get_rule_documentation(self, rule_name: str) -> Dict[str, Any]:
        """Récupère la documentation pour une règle PMD"""
        
        # Documentation de base pour les règles communes
        rule_docs = {
            'AvoidDeeplyNestedIfStmts': {
                'description': 'Éviter les instructions if profondément imbriquées',
                'rationale': 'Améliore la lisibilité et la maintenabilité',
                'example': 'Limiter l\'imbrication à 3 niveaux maximum'
            },
            'CyclomaticComplexity': {
                'description': 'Complexité cyclomatique trop élevée',
                'rationale': 'Les méthodes complexes sont difficiles à tester et maintenir',
                'example': 'Diviser les méthodes complexes en sous-méthodes'
            },
            'ExcessiveMethodLength': {
                'description': 'Méthode trop longue',
                'rationale': 'Les longues méthodes sont difficiles à comprendre',
                'example': 'Limiter les méthodes à 50 lignes maximum'
            },
            'UnusedLocalVariable': {
                'description': 'Variable locale non utilisée',
                'rationale': 'Code mort qui encombre le programme',
                'example': 'Supprimer les variables non utilisées'
            },
            'ApexSharingViolations': {
                'description': 'Violation des règles de partage Apex',
                'rationale': 'Sécurité et respect des permissions',
                'example': 'Utiliser "with sharing" ou "without sharing" explicitement'
            }
        }
        
        return rule_docs.get(rule_name, {
            'description': f'Règle PMD: {rule_name}',
            'rationale': 'Amélioration de la qualité du code',
            'example': 'Consulter la documentation PMD officielle'
        })
    
    def generate_custom_ruleset(self, rules_config: Dict[str, Any]) -> str:
        """Génère un fichier de ruleset personnalisé"""
        
        custom_ruleset_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<ruleset name="ApexGuru Custom Rules"
         xmlns="http://pmd.sourceforge.net/ruleset/2.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://pmd.sourceforge.net/ruleset/2.0.0 
                             https://pmd.sourceforge.io/ruleset_2_0_0.xsd">
    
    <description>Règles personnalisées ApexGuru pour l'analyse Apex</description>
    
'''
        
        # Ajout des règles personnalisées
        for rule_name, rule_config in rules_config.items():
            rule_xml = f'''    <rule ref="{rule_config.get('category', 'apex-design')}/{rule_name}">
        <priority>{rule_config.get('priority', 3)}</priority>
'''
            
            # Propriétés personnalisées
            if 'properties' in rule_config:
                for prop_name, prop_value in rule_config['properties'].items():
                    rule_xml += f'''        <properties>
            <property name="{prop_name}" value="{prop_value}"/>
        </properties>
'''
            
            rule_xml += '    </rule>\n\n'
            custom_ruleset_xml += rule_xml
        
        custom_ruleset_xml += '</ruleset>'
        
        # Sauvegarde du fichier
        custom_ruleset_path = os.path.join(self.pmd_dir, 'custom_rules.xml')
        
        with open(custom_ruleset_path, 'w', encoding='utf-8') as f:
            f.write(custom_ruleset_xml)
        
        return custom_ruleset_path
    
    def get_available_rulesets(self) -> List[str]:
        """Retourne la liste des rulesets disponibles"""
        
        rulesets_dir = os.path.join(self.pmd_dir, 'lib', 'pmd-apex')
        
        if os.path.exists(rulesets_dir):
            available_rulesets = []
            
            for root, dirs, files in os.walk(rulesets_dir):
                for file in files:
                    if file.endswith('.xml') and 'ruleset' in file.lower():
                        relative_path = os.path.relpath(os.path.join(root, file), rulesets_dir)
                        available_rulesets.append(f"rulesets/apex/{relative_path}")
            
            return available_rulesets
        else:
            return self.default_rulesets
    
    def validate_configuration(self) -> Dict[str, Any]:
        """Valide la configuration PMD"""
        
        validation_result = {
            'is_valid': True,
            'issues': [],
            'pmd_version': 'unknown',
            'available_rulesets': [],
            'java_version': 'unknown'
        }
        
        try:
            # Vérification version PMD
            pmd_executable = self._get_pmd_executable()
            
            if os.path.exists(pmd_executable):
                result = subprocess.run(
                    [pmd_executable, '--version'],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.returncode == 0:
                    validation_result['pmd_version'] = result.stdout.strip()
                else:
                    validation_result['is_valid'] = False
                    validation_result['issues'].append("PMD ne peut pas s'exécuter")
            else:
                validation_result['is_valid'] = False
                validation_result['issues'].append(f"PMD non trouvé: {pmd_executable}")
            
            # Vérification Java
            java_result = subprocess.run(
                ['java', '-version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if java_result.returncode == 0:
                # Java version est dans stderr
                java_output = java_result.stderr.split('\n')[0]
                validation_result['java_version'] = java_output
            else:
                validation_result['is_valid'] = False
                validation_result['issues'].append("Java non installé ou non accessible")
            
            # Rulesets disponibles
            validation_result['available_rulesets'] = self.get_available_rulesets()
        
        except Exception as e:
            validation_result['is_valid'] = False
            validation_result['issues'].append(f"Erreur validation: {str(e)}")
        
        return validation_result
    
    def get_statistics(self, results: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """Calcule les statistiques des résultats PMD"""
        
        stats = {
            'total_files': len(results),
            'total_violations': 0,
            'violations_by_priority': {1: 0, 2: 0, 3: 0, 4: 0, 5: 0},
            'violations_by_ruleset': {},
            'most_violated_rules': {},
            'files_with_most_violations': []
        }
        
        file_violation_counts = []
        
        for file_path, violations in results.items():
            file_violation_count = len(violations)
            stats['total_violations'] += file_violation_count
            
            file_violation_counts.append((file_path, file_violation_count))
            
            for violation in violations:
                # Par priorité
                priority = violation.get('priority', 3)
                stats['violations_by_priority'][priority] += 1
                
                # Par ruleset
                ruleset = violation.get('ruleset', 'Unknown')
                stats['violations_by_ruleset'][ruleset] = stats['violations_by_ruleset'].get(ruleset, 0) + 1
                
                # Par règle
                rule = violation.get('rule', 'Unknown')
                stats['most_violated_rules'][rule] = stats['most_violated_rules'].get(rule, 0) + 1
        
        # Top 10 des fichiers avec le plus de violations
        file_violation_counts.sort(key=lambda x: x[1], reverse=True)
        stats['files_with_most_violations'] = file_violation_counts[:10]
        
        # Top 10 des règles les plus violées
        sorted_rules = sorted(stats['most_violated_rules'].items(), key=lambda x: x[1], reverse=True)
        stats['most_violated_rules'] = dict(sorted_rules[:10])
        
        return stats
