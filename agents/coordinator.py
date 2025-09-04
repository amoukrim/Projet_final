#!/usr/bin/env python3
"""
AgentCoordinator - Coordinateur principal pour l'architecture multi-agents
Orchestre les différents agents et optimise l'utilisation des ressources
"""

import os
import threading
import time
import logging
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from agents.audit_agent import AuditAgent
from agents.correction_agent import CorrectionAgent
from agents.validation_agent import ValidationAgent
from services.rag_service import RAGService

class AgentCoordinator:
    """Coordinateur principal pour l'orchestration des agents ApexGuru"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("AgentCoordinator")
        
        # Agents spécialisés
        self.audit_agent = AuditAgent()
        self.correction_agent = CorrectionAgent()
        self.validation_agent = ValidationAgent()
        
        # Service RAG pour enrichissement contextuel
        self.rag_service = RAGService(config)
        
        
        # État d'exécution
        self.execution_state = {
            'status': 'idle',
            'current_phase': '',
            'progress': 0,
            'start_time': None,
            'end_time': None,
            'results': {},
            'errors': []
        }
        
        # Configuration d'exécution
        self.parallel_enabled = config.get('parallel_processing', True)
        self.max_workers = min(6, (os.cpu_count() or 1) + 4)  # Optimisé pour i7-8550U
        
        # Lock pour thread-safety
        self.state_lock = threading.Lock()
        
        # Callbacks
        self.progress_callback = None
        
        self.logger.info(f"AgentCoordinator initialisé avec {self.max_workers} workers")
        
        # Initialisation de la base de connaissances RAG avec bonnes pratiques Apex
        self._initialize_rag_knowledge_base()
    
    def execute_full_audit(self, project_dir: str, options: Dict[str, Any], 
                          progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """
        Exécute un audit complet avec coordination intelligente des agents
        """
        self.progress_callback = progress_callback
        
        try:
            # Initialisation
            with self.state_lock:
                self.execution_state.update({
                    'status': 'running',
                    'start_time': datetime.now(),
                    'progress': 0,
                    'current_phase': 'initialization'
                })
            
            self._update_progress(5, "Initialisation de l'audit...")
            
            # Notification webhook de démarrage
            audit_data = {
                'project_name': os.path.basename(project_dir),
                'files_count': self._count_apex_files(project_dir),
                'options': options
            }
            
            # Validation du projet
            if not self._validate_project_structure(project_dir):
                raise ValueError(f"Structure de projet invalide: {project_dir}")
            
            # Phase 1: Analyse et audit
            self._update_progress(10, "Démarrage de l'analyse...")
            audit_results = self._execute_audit_phase(project_dir, options)
            
            # Phase 2: Corrections (si demandées)
            correction_results = {}
            if (options.get('generate_corrections', False) or options.get('batch_corrections', False)) and audit_results:
                self._update_progress(60, "Application des corrections...")
                correction_results = self._execute_correction_phase(
                    project_dir, audit_results, options
                )
            
            # Phase 2.5: Enrichissement contextuel avec RAG
            if audit_results:
                self._update_progress(75, "Enrichissement contextuel...")
                audit_results = self._enrich_with_rag_context(audit_results)
            
            # Phase 3: Finalisation et consolidation
            self._update_progress(90, "Consolidation des résultats...")
            final_results = self._consolidate_results(audit_results, correction_results)
            
            # Fin
            with self.state_lock:
                self.execution_state.update({
                    'status': 'completed',
                    'end_time': datetime.now(),
                    'progress': 100,
                    'results': final_results
                })
            
            self._update_progress(100, "Audit terminé avec succès!")
            
            # Notification webhook de fin
            
            return final_results
        
        except Exception as e:
            self.logger.error(f"Erreur dans l'exécution de l'audit: {e}")
            
            with self.state_lock:
                self.execution_state.update({
                    'status': 'error',
                    'end_time': datetime.now()
                })
                self.execution_state['errors'].append({
                    'error': str(e),
                    'phase': self.execution_state.get('current_phase', 'unknown'),
                    'timestamp': datetime.now().isoformat()
                })
            
            # Notification webhook d'échec
            error_info = {
                'error': str(e),
                'phase': self.execution_state.get('current_phase', 'unknown'),
                'files_processed': self.execution_state.get('files_processed', 0)
            }
            
            raise
    
    def _execute_audit_phase(self, project_dir: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute la phase d'audit avec l'agent spécialisé"""
        
        with self.state_lock:
            self.execution_state['current_phase'] = 'audit'
        
        try:
            # Préparation des données pour l'agent d'audit
            audit_data = {
                'project_directory': project_dir,
                'security_analysis': options.get('security_analysis', True),
                'code_quality': options.get('code_quality', True),
                'detect_dead_code': options.get('detect_dead_code', True),
                'check_test_coverage': options.get('check_test_coverage', True),
                'parallel_processing': self.parallel_enabled
            }
            
            self.logger.info("Démarrage de l'analyse avec AuditAgent")
            
            # Exécution de l'audit
            audit_results = self.audit_agent.analyze_code(
                project_dir, audit_data
            )
            
            if not audit_results:
                raise ValueError("L'agent d'audit n'a produit aucun résultat")
            
            self.logger.info(f"Audit terminé - {audit_results.get('files_analyzed', 0)} fichiers analysés")
            
            return audit_results
        
        except Exception as e:
            self.logger.error(f"Erreur dans la phase d'audit: {e}")
            raise
    
    def _execute_correction_phase(self, project_dir: str, audit_results: Dict[str, Any], 
                                 options: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute la phase de correction avec l'agent spécialisé"""
        
        with self.state_lock:
            self.execution_state['current_phase'] = 'correction'
        
        try:
            # Extraction des problèmes à corriger
            issues_to_correct = []
            
            # Problèmes de sécurité
            if 'security_issues' in audit_results:
                issues_to_correct.extend(audit_results['security_issues'])
            
            # Problèmes de qualité
            if 'quality_issues' in audit_results:
                issues_to_correct.extend(audit_results['quality_issues'])
            
            if not issues_to_correct:
                self.logger.info("Aucun problème nécessitant des corrections automatiques")
                return {'message': 'Aucune correction nécessaire'}
            
            self.logger.info(f"Correction de {len(issues_to_correct)} problèmes détectés")
            
            # Préparation des fichiers avec leur contenu pour les corrections
            files_data = []
            for root, dirs, files in os.walk(project_dir):
                for file in files:
                    if file.endswith(('.cls', '.trigger')):
                        file_path = os.path.join(root, file)
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                            files_data.append({
                                'filename': os.path.relpath(file_path, project_dir),
                                'content': content
                            })
                        except Exception as e:
                            self.logger.warning(f"Erreur lecture fichier {file}: {e}")
            
            # Création du dictionnaire des problèmes par fichier
            issues_by_file = {}
            for issue in issues_to_correct:
                filename = issue.get('file', '')
                if filename not in issues_by_file:
                    issues_by_file[filename] = []
                issues_by_file[filename].append(issue)
            
            # Application des corrections avec l'agent de correction
            if files_data:
                correction_results = self.correction_agent.batch_correct(files_data, issues_by_file)
            else:
                correction_results = {'message': 'Aucun fichier à corriger'}
            
            # Correction par lots si activée
            if options.get('batch_corrections', False):
                batch_results = self._execute_batch_corrections(
                    project_dir, audit_results, correction_results
                )
                correction_results['batch_corrections'] = batch_results
            
            return correction_results
        
        except Exception as e:
            self.logger.error(f"Erreur dans la phase de correction: {e}")
            raise
    
    def _execute_batch_corrections(self, project_dir: str, audit_results: Dict[str, Any],
                                  correction_results: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute les corrections par lots de manière intelligente"""
        
        try:
            # Groupement des fichiers par type de problème
            files_by_issue_type = {}
            
            for result in correction_results.get('results', []):
                filename = result.get('filename', 'unknown')
                # Récupération des corrections appliquées pour ce fichier
                for correction in result.get('corrections_applied', []):
                    issue_type = correction.get('issue_type', 'unknown')
                
                    if issue_type not in files_by_issue_type:
                        files_by_issue_type[issue_type] = []
                    
                    if str(filename) not in files_by_issue_type[issue_type]:
                        files_by_issue_type[issue_type].append(str(filename))
            
            # Application des corrections par lot
            batch_results = {}
            
            for issue_type, files in files_by_issue_type.items():
                if len(files) > 1:  # Seulement si plusieurs fichiers
                    self.logger.info(f"Application en lot pour {issue_type}: {len(files)} fichiers")
                    
                    # Préparation des données de lot
                    file_data = []
                    issues_by_file = {}
                    
                    for filename in files:
                        filepath = os.path.join(project_dir, filename)
                        if os.path.exists(filepath):
                            try:
                                with open(filepath, 'r', encoding='utf-8') as f:
                                    content = f.read()
                                
                                file_data.append({
                                    'filename': filename,
                                    'content': content
                                })
                                
                                # Récupération des problèmes pour ce fichier
                                file_issues = []
                                for issues_list in [audit_results.get('security_issues', []),
                                                  audit_results.get('quality_issues', [])]:
                                    file_issues.extend([
                                        issue for issue in issues_list 
                                        if issue.get('file', '') == filename
                                    ])
                                
                                issues_by_file[filename] = file_issues
                            
                            except Exception as e:
                                self.logger.warning(f"Erreur lecture fichier {filename}: {e}")
                    
                    # Exécution du lot
                    if file_data:
                        batch_result = self.correction_agent.batch_correct(file_data, issues_by_file)
                        batch_results[issue_type] = batch_result
            
            return batch_results
        
        except Exception as e:
            self.logger.error(f"Erreur corrections par lots: {e}")
            return {'error': str(e)}
    
    def _consolidate_results(self, audit_results: Dict[str, Any], 
                           correction_results: Dict[str, Any]) -> Dict[str, Any]:
        """Consolide tous les résultats en un rapport unifié"""
        
        execution_time = 0
        if self.execution_state['start_time'] and self.execution_state['end_time']:
            delta = self.execution_state['end_time'] - self.execution_state['start_time']
            execution_time = delta.total_seconds()
        
        consolidated = {
            'execution_summary': {
                'total_duration_seconds': execution_time,
                'status': self.execution_state['status'],
                'phases_completed': ['audit'],
                'errors': self.execution_state['errors'],
                'timestamp': datetime.now().isoformat()
            },
            'audit_results': audit_results,
            'correction_results': correction_results,
            'summary': self._generate_summary(audit_results, correction_results),
            'recommendations': self._generate_recommendations(audit_results, correction_results)
        }
        
        # Ajout des phases selon les résultats
        if correction_results:
            consolidated['execution_summary']['phases_completed'].append('correction')
        
        return consolidated
    
    def _generate_summary(self, audit_results: Dict[str, Any], 
                         correction_results: Dict[str, Any]) -> Dict[str, Any]:
        """Génère un résumé des résultats"""
        
        summary = {
            'files_analyzed': audit_results.get('files_analyzed', 0),
            'total_issues_found': 0,
            'security_issues': 0,
            'quality_issues': 0,
            'corrections_applied': 0,
            'overall_score': 0,
            'improvement_percentage': 0
        }
        
        # Comptage des problèmes
        if 'security_issues' in audit_results:
            summary['security_issues'] = len(audit_results['security_issues'])
            summary['total_issues_found'] += summary['security_issues']
        
        if 'quality_issues' in audit_results:
            summary['quality_issues'] = len(audit_results['quality_issues'])
            summary['total_issues_found'] += summary['quality_issues']
        
        # Comptage des corrections
        if correction_results:
            summary['corrections_applied'] = correction_results.get('corrections_applied', 0)
        
        # Calcul du score global
        if summary['total_issues_found'] > 0:
            base_score = max(50, 100 - (summary['total_issues_found'] * 5))
            correction_bonus = min(30, summary['corrections_applied'] * 2)
            summary['overall_score'] = min(100, base_score + correction_bonus)
            
            if summary['corrections_applied'] > 0:
                summary['improvement_percentage'] = min(100, 
                    (summary['corrections_applied'] / summary['total_issues_found']) * 100)
        else:
            summary['overall_score'] = 95  # Score élevé si aucun problème
        
        return summary
    
    def _generate_recommendations(self, audit_results: Dict[str, Any], 
                                correction_results: Dict[str, Any]) -> List[str]:
        """Génère des recommandations basées sur les résultats"""
        
        recommendations = []
        
        # Recommandations basées sur l'audit
        security_count = len(audit_results.get('security_issues', []))
        quality_count = len(audit_results.get('quality_issues', []))
        
        if security_count > 0:
            recommendations.append(
                f"SÉCURITÉ: {security_count} problème(s) de sécurité détecté(s). "
                "Correction immédiate recommandée."
            )
        
        if quality_count > 5:
            recommendations.append(
                f"QUALITÉ: {quality_count} problèmes de qualité détectés. "
                "Refactorisation recommandée pour améliorer la maintenabilité."
            )
        
        # Recommandations basées sur les corrections
        if correction_results:
            corrections_applied = correction_results.get('corrections_applied', 0)
            
            if corrections_applied > 0:
                recommendations.append(
                    f"CORRECTIONS: {corrections_applied} correction(s) appliquée(s) automatiquement. "
                    "Vérification et tests recommandés."
                )
            
            # Recommandations pour les corrections par lots
            if 'batch_corrections' in correction_results:
                recommendations.append(
                    "LOTS: Corrections par lots appliquées. "
                    "Validation approfondie du code corrigé recommandée."
                )
        
        # Recommandations générales
        files_analyzed = audit_results.get('files_analyzed', 0)
        if files_analyzed > 20:
            recommendations.append(
                "ARCHITECTURE: Projet de grande taille détecté. "
                "Considérer une approche modulaire et des tests automatisés."
            )
        
        if not recommendations:
            recommendations.append(
                "EXCELLENT: Aucun problème majeur détecté. "
                "Code de bonne qualité maintenu."
            )
        
        return recommendations
    
    def _validate_project_structure(self, project_dir: str) -> bool:
        """Valide la structure du projet Apex"""
        
        if not os.path.exists(project_dir):
            self.logger.error(f"Répertoire projet inexistant: {project_dir}")
            return False
        
        # Recherche de fichiers Apex
        apex_files = []
        for root, dirs, files in os.walk(project_dir):
            for file in files:
                if file.endswith(('.cls', '.trigger')):
                    apex_files.append(file)
        
        if not apex_files:
            self.logger.warning(f"Aucun fichier Apex trouvé dans {project_dir}")
            return False
        
        self.logger.info(f"Validation réussie: {len(apex_files)} fichier(s) Apex trouvé(s)")
        return True
    
    def _count_apex_files(self, project_dir: str) -> int:
        """Compte les fichiers Apex dans le projet"""
        count = 0
        for root, dirs, files in os.walk(project_dir):
            for file in files:
                if file.endswith(('.cls', '.trigger')):
                    count += 1
        return count
    
    def _update_progress(self, progress: int, message: str):
        """Met à jour le progrès et notifie via callback"""
        
        with self.state_lock:
            self.execution_state['progress'] = progress
        
        self.logger.info(f"Progrès: {progress}% - {message}")
        
        if self.progress_callback:
            try:
                self.progress_callback(progress, message)
            except Exception as e:
                self.logger.warning(f"Erreur callback progression: {e}")
    
    def get_execution_status(self) -> Dict[str, Any]:
        """Retourne l'état actuel d'exécution"""
        with self.state_lock:
            return self.execution_state.copy()
    
    def stop_execution(self):
        """Arrête l'exécution en cours (si possible)"""
        with self.state_lock:
            if self.execution_state['status'] == 'running':
                self.execution_state['status'] = 'stopping'
                self.logger.info("Arrêt de l'exécution demandé")
    
    def _initialize_rag_knowledge_base(self):
        """Initialise la base de connaissances RAG avec les bonnes pratiques Apex"""
        try:
            # Ajouter des analyses de référence pour enrichir le RAG
            self.logger.info("Initialisation de la base de connaissances RAG...")
            
            # Les bonnes pratiques sont déjà intégrées dans RAGService
            # Cette méthode peut être étendue pour ajouter d'autres sources de connaissances
            
        except Exception as e:
            self.logger.warning(f"Erreur initialisation RAG: {e}")
    
    def _enrich_with_rag_context(self, audit_results: Dict[str, Any]) -> Dict[str, Any]:
        """Enrichit les résultats d'audit avec le contexte RAG"""
        try:
            enriched_results = audit_results.copy()
            
            # Enrichissement des problèmes de sécurité
            if 'security_issues' in audit_results:
                for issue in enriched_results['security_issues']:
                    context = self.rag_service.get_context_for_query(
                        f"security {issue.get('type', '')} {issue.get('description', '')}",
                        'security'
                    )
                    recommendations = self.rag_service.get_recommendations_for_issue(
                        issue.get('type', 'security'),
                        issue.get('description', '')
                    )
                    
                    issue['rag_context'] = context
                    issue['rag_recommendations'] = recommendations
            
            # Enrichissement des problèmes de qualité
            if 'quality_issues' in audit_results:
                for issue in enriched_results['quality_issues']:
                    context = self.rag_service.get_context_for_query(
                        f"quality {issue.get('type', '')} {issue.get('description', '')}",
                        'quality'
                    )
                    recommendations = self.rag_service.get_recommendations_for_issue(
                        issue.get('type', 'quality'),
                        issue.get('description', '')
                    )
                    
                    issue['rag_context'] = context
                    issue['rag_recommendations'] = recommendations
            
            # Ajout de recommandations globales basées sur le RAG
            if 'summary' not in enriched_results:
                enriched_results['summary'] = {}
            
            # Analyse globale pour recommandations générales
            global_context = self.rag_service.get_context_for_query(
                f"apex best practices code review optimization",
                'general'
            )
            
            enriched_results['summary']['rag_global_context'] = global_context
            enriched_results['summary']['rag_enabled'] = True
            
            self.logger.info("Enrichissement RAG appliqué avec succès")
            return enriched_results
            
        except Exception as e:
            self.logger.warning(f"Erreur enrichissement RAG: {e}")
            # Retourner les résultats originaux en cas d'erreur
            return audit_results

if __name__ == "__main__":
    # Test simple du coordinateur
    import tempfile
    
    # Configuration de test
    test_config = {
        'parallel_processing': True,
        'max_workers': 4
    }
    
    # Création d'un projet de test
    with tempfile.TemporaryDirectory() as temp_dir:
        # Création d'un fichier Apex de test
        test_file = os.path.join(temp_dir, "TestClass.cls")
        with open(test_file, 'w') as f:
            f.write('''
public class TestClass {
    public static void riskyMethod(String input) {
        String query = "SELECT Id FROM Account WHERE Name = '" + input + "'";
        List<Account> accounts = Database.query(query);
    }
}
''')
        
        # Test du coordinateur
        coordinator = AgentCoordinator(test_config)
        
        def progress_callback(progress, message):
            print(f"Test Progress: {progress}% - {message}")
        
        try:
            results = coordinator.execute_full_audit(
                temp_dir,
                {
                    'security_analysis': True,
                    'code_quality': True,
                    'generate_corrections': True
                },
                progress_callback
            )
            
            print("\n=== Résultats du test ===")
            print(f"Fichiers analysés: {results['summary']['files_analyzed']}")
            print(f"Problèmes trouvés: {results['summary']['total_issues_found']}")
            print(f"Corrections appliquées: {results['summary']['corrections_applied']}")
            print(f"Score global: {results['summary']['overall_score']}")
            
            for recommendation in results['recommendations']:
                print(f"• {recommendation}")
        
        except Exception as e:
            print(f"Erreur de test: {e}")