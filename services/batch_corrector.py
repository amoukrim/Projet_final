"""
Correcteur automatique par lot pour ApexGuru
Applique toutes les corrections suggérées de manière intelligente et sécurisée
"""

import os
import shutil
import json
import time
import logging
import difflib
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import re

@dataclass
class CorrectionItem:
    """Item de correction individuel"""
    id: str
    file_path: str
    line_number: int
    severity: str  # 'critical', 'high', 'medium', 'low'
    type: str     # 'security', 'quality', 'performance', 'style'
    description: str
    original_code: str
    corrected_code: str
    confidence: float  # 0.0 à 1.0
    dependencies: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    applied: bool = False
    error_message: Optional[str] = None

@dataclass
class BatchCorrectionPlan:
    """Plan de correction par lot"""
    id: str
    corrections: List[CorrectionItem]
    total_corrections: int
    estimated_time: float
    risk_level: str  # 'low', 'medium', 'high'
    backup_required: bool
    conflicts: List[Dict[str, Any]] = field(default_factory=list)
    execution_order: List[str] = field(default_factory=list)

@dataclass
class BatchCorrectionResult:
    """Résultat de correction par lot"""
    plan_id: str
    success: bool
    applied_corrections: List[CorrectionItem]
    failed_corrections: List[CorrectionItem]
    skipped_corrections: List[CorrectionItem]
    backup_path: Optional[str]
    execution_time: float
    files_modified: List[str]
    summary: Dict[str, Any]
    conflicts_resolved: int = 0

class ConflictResolver:
    """Résolveur de conflits entre corrections"""
    
    def __init__(self):
        self.logger = logging.getLogger("ConflictResolver")
        
        # Règles de priorité par type
        self.priority_rules = {
            'security': 100,    # Priorité maximale
            'performance': 80,  # Très importante
            'quality': 60,      # Importante
            'style': 40,        # Moins critique
            'documentation': 20 # Cosmétique
        }
        
        # Règles de priorité par sévérité
        self.severity_priority = {
            'critical': 100,
            'high': 75,
            'medium': 50,
            'low': 25
        }
    
    def detect_conflicts(self, corrections: List[CorrectionItem]) -> List[Dict[str, Any]]:
        """Détecte les conflits entre corrections"""
        conflicts = []
        
        # Groupement par fichier
        file_corrections = {}
        for correction in corrections:
            if correction.file_path not in file_corrections:
                file_corrections[correction.file_path] = []
            file_corrections[correction.file_path].append(correction)
        
        # Détection des conflits par fichier
        for file_path, file_corrs in file_corrections.items():
            file_conflicts = self._detect_file_conflicts(file_corrs)
            conflicts.extend(file_conflicts)
        
        self.logger.info(f"Détecté {len(conflicts)} conflits potentiels")
        return conflicts
    
    def _detect_file_conflicts(self, corrections: List[CorrectionItem]) -> List[Dict[str, Any]]:
        """Détecte les conflits dans un fichier spécifique"""
        conflicts = []
        
        # Tri par ligne
        corrections.sort(key=lambda c: c.line_number)
        
        for i, corr1 in enumerate(corrections):
            for j, corr2 in enumerate(corrections[i+1:], i+1):
                conflict = self._check_correction_conflict(corr1, corr2)
                if conflict:
                    conflicts.append({
                        'type': conflict,
                        'corrections': [corr1.id, corr2.id],
                        'file_path': corr1.file_path,
                        'description': self._get_conflict_description(conflict, corr1, corr2)
                    })
        
        return conflicts
    
    def _check_correction_conflict(self, corr1: CorrectionItem, corr2: CorrectionItem) -> Optional[str]:
        """Vérifie s'il y a conflit entre deux corrections"""
        
        # Conflit de ligne (même ligne ou lignes adjacentes)
        if abs(corr1.line_number - corr2.line_number) <= 1:
            return 'line_overlap'
        
        # Conflit de code (même portion de code)
        if corr1.original_code.strip() in corr2.original_code.strip() or \
           corr2.original_code.strip() in corr1.original_code.strip():
            return 'code_overlap'
        
        # Conflit sémantique (modifications contradictoires)
        if self._are_semantically_conflicting(corr1, corr2):
            return 'semantic_conflict'
        
        return None
    
    def _are_semantically_conflicting(self, corr1: CorrectionItem, corr2: CorrectionItem) -> bool:
        """Vérifie les conflits sémantiques"""
        # Exemples de conflits sémantiques
        conflicting_patterns = [
            ('add.*parameter', 'remove.*parameter'),
            ('public.*method', 'private.*method'),
            ('synchronous', 'asynchronous'),
            ('loop.*optimization', 'loop.*unroll')
        ]
        
        desc1 = corr1.description.lower()
        desc2 = corr2.description.lower()
        
        for pattern1, pattern2 in conflicting_patterns:
            if re.search(pattern1, desc1) and re.search(pattern2, desc2):
                return True
            if re.search(pattern2, desc1) and re.search(pattern1, desc2):
                return True
        
        return False
    
    def _get_conflict_description(self, conflict_type: str, corr1: CorrectionItem, corr2: CorrectionItem) -> str:
        """Génère une description du conflit"""
        descriptions = {
            'line_overlap': f"Corrections sur lignes adjacentes ({corr1.line_number}, {corr2.line_number})",
            'code_overlap': "Modifications du même code",
            'semantic_conflict': "Corrections contradictoires"
        }
        return descriptions.get(conflict_type, "Conflit non spécifié")
    
    def resolve_conflicts(self, corrections: List[CorrectionItem], conflicts: List[Dict[str, Any]]) -> List[CorrectionItem]:
        """Résout les conflits en priorisant les corrections"""
        
        if not conflicts:
            return corrections
        
        # Calcul des scores de priorité
        priority_scores = {}
        for correction in corrections:
            score = self._calculate_priority_score(correction)
            priority_scores[correction.id] = score
        
        # Résolution des conflits
        to_remove = set()
        
        for conflict in conflicts:
            conflicting_ids = conflict['corrections']
            
            # Trouve la correction avec le score le plus élevé
            best_id = max(conflicting_ids, key=lambda cid: priority_scores[cid])
            
            # Marque les autres pour suppression
            for cid in conflicting_ids:
                if cid != best_id:
                    to_remove.add(cid)
                    self.logger.info(f"Résolution conflit: {cid} supprimé au profit de {best_id}")
        
        # Filtre les corrections conflictuelles
        resolved_corrections = [c for c in corrections if c.id not in to_remove]
        
        self.logger.info(f"Conflits résolus: {len(corrections)} -> {len(resolved_corrections)} corrections")
        return resolved_corrections
    
    def _calculate_priority_score(self, correction: CorrectionItem) -> float:
        """Calcule le score de priorité d'une correction"""
        type_score = self.priority_rules.get(correction.type, 30)
        severity_score = self.severity_priority.get(correction.severity, 25)
        confidence_score = correction.confidence * 100
        
        # Score composite
        total_score = (type_score * 0.4) + (severity_score * 0.4) + (confidence_score * 0.2)
        
        return total_score

class BatchCorrector:
    """Correcteur automatique par lot principal"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("BatchCorrector")
        
        # Composants
        self.conflict_resolver = ConflictResolver()
        
        # Configuration
        self.backup_enabled = config.get('BATCH_CONFIG', {}).get('backup_enabled', True)
        self.max_concurrent = config.get('BATCH_CONFIG', {}).get('max_concurrent_corrections', 10)
        self.safety_checks = config.get('BATCH_CONFIG', {}).get('safety_checks', True)
        self.dry_run_mode = config.get('BATCH_CONFIG', {}).get('dry_run_mode', False)
        
        # État
        self.active_plans = {}
        self.completed_plans = {}
        self.lock = threading.Lock()
        
        self.logger.info("BatchCorrector initialisé")
    
    def create_correction_plan(self, corrections_data: List[Dict[str, Any]]) -> BatchCorrectionPlan:
        """Crée un plan de correction par lot"""
        
        # Conversion en objets CorrectionItem
        corrections = []
        for i, data in enumerate(corrections_data):
            correction = CorrectionItem(
                id=f"corr_{i}_{int(time.time())}",
                file_path=data.get('file_path', ''),
                line_number=data.get('line_number', 0),
                severity=data.get('severity', 'medium'),
                type=data.get('type', 'quality'),
                description=data.get('description', ''),
                original_code=data.get('original_code', ''),
                corrected_code=data.get('corrected_code', ''),
                confidence=data.get('confidence', 0.8),
                metadata=data.get('metadata', {})
            )
            corrections.append(correction)
        
        # Détection des conflits
        conflicts = self.conflict_resolver.detect_conflicts(corrections)
        
        # Résolution automatique des conflits
        resolved_corrections = self.conflict_resolver.resolve_conflicts(corrections, conflicts)
        
        # Création du plan
        plan = BatchCorrectionPlan(
            id=f"plan_{int(time.time())}",
            corrections=resolved_corrections,
            total_corrections=len(resolved_corrections),
            estimated_time=self._estimate_execution_time(resolved_corrections),
            risk_level=self._assess_risk_level(resolved_corrections),
            backup_required=self._requires_backup(resolved_corrections),
            conflicts=conflicts,
            execution_order=self._determine_execution_order(resolved_corrections)
        )
        
        with self.lock:
            self.active_plans[plan.id] = plan
        
        self.logger.info(f"Plan de correction créé: {plan.id} ({plan.total_corrections} corrections)")
        return plan
    
    def execute_batch_correction(self, plan: BatchCorrectionPlan, 
                                progress_callback: Optional[callable] = None) -> BatchCorrectionResult:
        """Exécute le plan de correction par lot"""
        
        start_time = time.time()
        backup_path = None
        
        try:
            self.logger.info(f"Démarrage correction par lot: {plan.id}")
            
            # Backup si nécessaire
            if plan.backup_required and self.backup_enabled:
                backup_path = self._create_backup(plan)
                self.logger.info(f"Backup créé: {backup_path}")
            
            # Validation avant exécution
            if self.safety_checks and not self._validate_plan_safety(plan):
                raise Exception("Plan de correction non validé par les contrôles de sécurité")
            
            # Exécution des corrections
            if self.max_concurrent > 1:
                results = self._execute_corrections_parallel(plan, progress_callback)
            else:
                results = self._execute_corrections_sequential(plan, progress_callback)
            
            # Compilation des résultats
            applied_corrections = [c for c in results if c.applied and not c.error_message]
            failed_corrections = [c for c in results if c.error_message]
            skipped_corrections = [c for c in results if not c.applied and not c.error_message]
            
            # Fichiers modifiés
            files_modified = list(set(c.file_path for c in applied_corrections))
            
            # Résultat final
            execution_time = time.time() - start_time
            
            result = BatchCorrectionResult(
                plan_id=plan.id,
                success=len(failed_corrections) == 0,
                applied_corrections=applied_corrections,
                failed_corrections=failed_corrections,
                skipped_corrections=skipped_corrections,
                backup_path=backup_path,
                execution_time=execution_time,
                files_modified=files_modified,
                conflicts_resolved=len(plan.conflicts),
                summary={
                    'total_planned': plan.total_corrections,
                    'applied': len(applied_corrections),
                    'failed': len(failed_corrections),
                    'skipped': len(skipped_corrections),
                    'success_rate': len(applied_corrections) / plan.total_corrections if plan.total_corrections > 0 else 0,
                    'files_affected': len(files_modified),
                    'average_time_per_correction': execution_time / plan.total_corrections if plan.total_corrections > 0 else 0
                }
            )
            
            # Sauvegarde du résultat
            with self.lock:
                if plan.id in self.active_plans:
                    del self.active_plans[plan.id]
                self.completed_plans[plan.id] = result
            
            self.logger.info(f"Correction par lot terminée: {len(applied_corrections)}/{plan.total_corrections} succès")
            return result
            
        except Exception as e:
            self.logger.error(f"Erreur correction par lot: {e}")
            
            # Résultat d'erreur
            error_result = BatchCorrectionResult(
                plan_id=plan.id,
                success=False,
                applied_corrections=[],
                failed_corrections=plan.corrections,
                skipped_corrections=[],
                backup_path=backup_path,
                execution_time=time.time() - start_time,
                files_modified=[],
                summary={'error': str(e)}
            )
            
            return error_result
    
    def _execute_corrections_parallel(self, plan: BatchCorrectionPlan, 
                                    progress_callback: Optional[callable] = None) -> List[CorrectionItem]:
        """Exécute les corrections en parallèle"""
        
        results = []
        completed = 0
        total = len(plan.corrections)
        
        with ThreadPoolExecutor(max_workers=self.max_concurrent) as executor:
            # Soumission des tâches
            future_to_correction = {
                executor.submit(self._apply_single_correction, correction): correction
                for correction in plan.corrections
            }
            
            # Collecte des résultats
            for future in as_completed(future_to_correction):
                correction = future_to_correction[future]
                
                try:
                    updated_correction = future.result()
                    results.append(updated_correction)
                    completed += 1
                    
                    # Callback de progression
                    if progress_callback:
                        progress_callback(completed, total, updated_correction)
                    
                except Exception as e:
                    correction.error_message = str(e)
                    correction.applied = False
                    results.append(correction)
                    completed += 1
                    
                    self.logger.error(f"Erreur correction {correction.id}: {e}")
        
        return results
    
    def _execute_corrections_sequential(self, plan: BatchCorrectionPlan,
                                      progress_callback: Optional[callable] = None) -> List[CorrectionItem]:
        """Exécute les corrections séquentiellement"""
        
        results = []
        
        for i, correction in enumerate(plan.corrections):
            try:
                updated_correction = self._apply_single_correction(correction)
                results.append(updated_correction)
                
                # Callback de progression
                if progress_callback:
                    progress_callback(i + 1, len(plan.corrections), updated_correction)
                
            except Exception as e:
                correction.error_message = str(e)
                correction.applied = False
                results.append(correction)
                
                self.logger.error(f"Erreur correction {correction.id}: {e}")
        
        return results
    
    def _apply_single_correction(self, correction: CorrectionItem) -> CorrectionItem:
        """Applique une correction individuelle"""
        
        try:
            file_path = correction.file_path
            
            # Vérification existence fichier
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Fichier non trouvé: {file_path}")
            
            # Lecture du fichier
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Mode dry-run
            if self.dry_run_mode:
                correction.applied = True
                self.logger.debug(f"Correction dry-run: {correction.id}")
                return correction
            
            # Application de la correction
            if correction.line_number <= len(lines):
                line_index = correction.line_number - 1
                original_line = lines[line_index].rstrip('\n\r')
                
                # Vérification que le code original correspond
                if correction.original_code.strip() in original_line:
                    # Remplacement
                    new_line = original_line.replace(
                        correction.original_code.strip(),
                        correction.corrected_code.strip()
                    )
                    lines[line_index] = new_line + '\n'
                    
                    # Écriture du fichier modifié
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.writelines(lines)
                    
                    correction.applied = True
                    self.logger.debug(f"Correction appliquée: {correction.id}")
                    
                else:
                    raise ValueError(f"Code original non trouvé dans la ligne {correction.line_number}")
            else:
                raise ValueError(f"Numéro de ligne invalide: {correction.line_number}")
        
        except Exception as e:
            correction.error_message = str(e)
            correction.applied = False
            
        return correction
    
    def _create_backup(self, plan: BatchCorrectionPlan) -> str:
        """Crée un backup des fichiers à modifier"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = os.path.join(self.config.get('BACKUP_DIR', './backups'), f"batch_correction_{timestamp}")
        os.makedirs(backup_dir, exist_ok=True)
        
        # Fichiers à sauvegarder
        files_to_backup = set(c.file_path for c in plan.corrections)
        
        for file_path in files_to_backup:
            if os.path.exists(file_path):
                # Structure de répertoire relative
                rel_path = os.path.relpath(file_path)
                backup_file_path = os.path.join(backup_dir, rel_path)
                
                # Création du répertoire parent
                os.makedirs(os.path.dirname(backup_file_path), exist_ok=True)
                
                # Copie du fichier
                shutil.copy2(file_path, backup_file_path)
        
        # Métadonnées du backup
        metadata = {
            'plan_id': plan.id,
            'timestamp': timestamp,
            'files_count': len(files_to_backup),
            'corrections_count': plan.total_corrections,
            'files': list(files_to_backup)
        }
        
        with open(os.path.join(backup_dir, 'metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return backup_dir
    
    def _estimate_execution_time(self, corrections: List[CorrectionItem]) -> float:
        """Estime le temps d'exécution"""
        base_time_per_correction = 0.5  # secondes
        complexity_factor = 1.0
        
        # Facteur basé sur le nombre de corrections
        if len(corrections) > 50:
            complexity_factor = 1.5
        elif len(corrections) > 20:
            complexity_factor = 1.2
        
        return len(corrections) * base_time_per_correction * complexity_factor
    
    def _assess_risk_level(self, corrections: List[CorrectionItem]) -> str:
        """Évalue le niveau de risque"""
        
        # Comptage par sévérité
        critical_count = sum(1 for c in corrections if c.severity == 'critical')
        high_count = sum(1 for c in corrections if c.severity == 'high')
        
        # Score de confiance moyen
        avg_confidence = sum(c.confidence for c in corrections) / len(corrections) if corrections else 1.0
        
        # Détermination du risque
        if critical_count > 5 or avg_confidence < 0.6:
            return 'high'
        elif high_count > 10 or avg_confidence < 0.8:
            return 'medium'
        else:
            return 'low'
    
    def _requires_backup(self, corrections: List[CorrectionItem]) -> bool:
        """Détermine si un backup est nécessaire"""
        
        # Toujours backup si corrections critiques
        if any(c.severity == 'critical' for c in corrections):
            return True
        
        # Backup si plus de 10 corrections
        if len(corrections) > 10:
            return True
        
        # Backup si confiance faible
        avg_confidence = sum(c.confidence for c in corrections) / len(corrections) if corrections else 1.0
        if avg_confidence < 0.7:
            return True
        
        return False
    
    def _determine_execution_order(self, corrections: List[CorrectionItem]) -> List[str]:
        """Détermine l'ordre optimal d'exécution"""
        
        # Tri par priorité (sécurité d'abord, puis par ligne)
        sorted_corrections = sorted(corrections, key=lambda c: (
            -self.conflict_resolver.priority_rules.get(c.type, 30),
            -self.conflict_resolver.severity_priority.get(c.severity, 25),
            c.file_path,
            c.line_number
        ))
        
        return [c.id for c in sorted_corrections]
    
    def _validate_plan_safety(self, plan: BatchCorrectionPlan) -> bool:
        """Valide la sécurité du plan"""
        
        # Vérification des fichiers existants
        for correction in plan.corrections:
            if not os.path.exists(correction.file_path):
                self.logger.warning(f"Fichier inexistant: {correction.file_path}")
                return False
        
        # Vérification des permissions d'écriture
        files = set(c.file_path for c in plan.corrections)
        for file_path in files:
            if not os.access(file_path, os.W_OK):
                self.logger.warning(f"Pas de permission d'écriture: {file_path}")
                return False
        
        # Limite de corrections simultanées
        if plan.total_corrections > 100:
            self.logger.warning(f"Trop de corrections simultanées: {plan.total_corrections}")
            return False
        
        return True
    
    def get_batch_statistics(self) -> Dict[str, Any]:
        """Retourne les statistiques de correction par lot"""
        
        with self.lock:
            active_count = len(self.active_plans)
            completed_count = len(self.completed_plans)
            
            if completed_count > 0:
                completed_results = list(self.completed_plans.values())
                total_corrections_applied = sum(len(r.applied_corrections) for r in completed_results)
                total_corrections_planned = sum(r.summary.get('total_planned', 0) for r in completed_results)
                avg_success_rate = sum(r.summary.get('success_rate', 0) for r in completed_results) / completed_count
                avg_execution_time = sum(r.execution_time for r in completed_results) / completed_count
            else:
                total_corrections_applied = 0
                total_corrections_planned = 0
                avg_success_rate = 0
                avg_execution_time = 0
        
        return {
            'active_plans': active_count,
            'completed_plans': completed_count,
            'total_corrections_applied': total_corrections_applied,
            'total_corrections_planned': total_corrections_planned,
            'overall_success_rate': avg_success_rate,
            'average_execution_time': avg_execution_time,
            'batch_corrector_status': 'active' if active_count > 0 else 'idle'
        }