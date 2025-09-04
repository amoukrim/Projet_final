"""
Agent de Validation - Intégration du système anti-hallucination
Coordonne la validation des suggestions d'IA avec les autres agents
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

from services.ai_validator import AIValidator, ValidationResult, ValidationLevel

class ValidationAgent:
    """Agent coordinateur pour la validation anti-hallucination"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.validator = AIValidator()
        
        # Statistiques de validation
        self.validation_stats = {
            "total_validations": 0,
            "approved": 0,
            "rejected": 0,
            "requires_human": 0,
            "fallbacks_suggested": 0
        }

    def validate_correction_batch(self, corrections: List[Dict[str, Any]], 
                                context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Valide un lot de corrections proposées - FORCE toutes les erreurs de sécurité en CRITICAL"""
        
        validation_start = datetime.now()
        results = {
            "batch_validation_id": f"validation_{int(validation_start.timestamp())}",
            "timestamp": validation_start.isoformat(),
            "total_corrections": len(corrections),
            "approved_corrections": [],
            "rejected_corrections": [],
            "human_review_required": [],
            "fallback_suggestions": [],
            "validation_summary": {
                "approval_rate": 0.0,
                "avg_confidence": 0.0,
                "risk_distribution": {"low": 0, "medium": 0, "high": 0, "critical": 0}
            }
        }
        
        total_confidence = 0.0
        risk_counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
        
        for i, correction in enumerate(corrections):
            try:
                # FORCE: Vérifier et forcer la criticité des erreurs de sécurité
                correction = self._force_security_critical(correction)
                
                # Validation individuelle
                validation_result = self.validator.validate_ai_suggestion(
                    correction, 
                    context or {}
                )
                
                # Enrichissement avec métadonnées
                enriched_correction = {
                    **correction,
                    "validation_result": {
                        "is_valid": validation_result.is_valid,
                        "confidence": validation_result.confidence,
                        "risk_level": validation_result.risk_level,
                        "issues": validation_result.issues,
                        "recommendations": validation_result.recommendations,
                        "requires_human_review": validation_result.requires_human_review,
                        "fallback_suggested": validation_result.fallback_suggested
                    }
                }
                
                # Catégorisation selon le résultat
                if validation_result.is_valid and not validation_result.fallback_suggested:
                    results["approved_corrections"].append(enriched_correction)
                elif validation_result.requires_human_review:
                    results["human_review_required"].append(enriched_correction)
                elif validation_result.fallback_suggested:
                    results["fallback_suggestions"].append(enriched_correction)
                else:
                    results["rejected_corrections"].append(enriched_correction)
                
                # Mise à jour des statistiques
                total_confidence += validation_result.confidence
                risk_counts[validation_result.risk_level] += 1
                
                self.logger.info(f"Correction {i+1}/{len(corrections)} validée: "
                               f"{'✅ Approuvée' if validation_result.is_valid else '❌ Rejetée'}")
                
            except Exception as e:
                self.logger.error(f"Erreur validation correction {i+1}: {e}")
                # Traitement d'erreur - rejet par défaut
                error_correction = {
                    **correction,
                    "validation_result": {
                        "is_valid": False,
                        "confidence": 0.0,
                        "risk_level": "critical",
                        "issues": [f"Erreur de validation: {str(e)}"],
                        "recommendations": ["Révision manuelle requise"],
                        "requires_human_review": True,
                        "fallback_suggested": True
                    }
                }
                results["rejected_corrections"].append(error_correction)
                risk_counts["critical"] += 1
        
        # Calcul des métriques finales
        total_corrections = len(corrections)
        if total_corrections > 0:
            results["validation_summary"]["approval_rate"] = (
                len(results["approved_corrections"]) / total_corrections
            )
            results["validation_summary"]["avg_confidence"] = (
                total_confidence / total_corrections
            )
        
        results["validation_summary"]["risk_distribution"] = risk_counts
        
        # Mise à jour des statistiques globales
        self._update_global_stats(results)
        
        validation_end = datetime.now()
        results["processing_time"] = (validation_end - validation_start).total_seconds()
        
        self.logger.info(f"Validation lot terminée: {len(results['approved_corrections'])}/{total_corrections} approuvées")
        
        return results

    def create_safe_correction_plan(self, validation_results: Dict[str, Any]) -> Dict[str, Any]:
        """Crée un plan de correction sécurisé basé sur les validations"""
        
        plan = {
            "plan_id": f"safe_plan_{int(datetime.now().timestamp())}",
            "timestamp": datetime.now().isoformat(),
            "immediate_corrections": [],
            "delayed_corrections": [],
            "manual_review_queue": [],
            "rejected_corrections": [],
            "safety_settings": {
                "backup_required": True,
                "rollback_enabled": True,
                "monitoring_enabled": True,
                "confidence_threshold": 0.7
            }
        }
        
        # Tri des corrections par niveau de sécurité
        for correction in validation_results.get("approved_corrections", []):
            risk_level = correction["validation_result"]["risk_level"]
            confidence = correction["validation_result"]["confidence"]
            
            if risk_level == "low" and confidence >= 0.8:
                plan["immediate_corrections"].append(correction)
            elif risk_level in ["low", "medium"] and confidence >= 0.6:
                plan["delayed_corrections"].append(correction)
            else:
                plan["manual_review_queue"].append(correction)
        
        # Ajout des corrections nécessitant une révision humaine
        plan["manual_review_queue"].extend(
            validation_results.get("human_review_required", [])
        )
        
        # Ajout des corrections rejetées pour traçabilité
        plan["rejected_corrections"] = validation_results.get("rejected_corrections", [])
        
        return plan

    def generate_validation_report(self, validation_results: Dict[str, Any]) -> str:
        """Génère un rapport de validation lisible"""
        
        total = validation_results["total_corrections"]
        approved = len(validation_results["approved_corrections"])
        rejected = len(validation_results["rejected_corrections"])
        human_review = len(validation_results["human_review_required"])
        fallbacks = len(validation_results["fallback_suggestions"])
        
        approval_rate = validation_results["validation_summary"]["approval_rate"] * 100
        avg_confidence = validation_results["validation_summary"]["avg_confidence"] * 100
        
        report = f"""
🛡️ RAPPORT DE VALIDATION ANTI-HALLUCINATION
════════════════════════════════════════════

📊 RÉSUMÉ GÉNÉRAL:
• Total corrections analysées: {total}
• ✅ Approuvées automatiquement: {approved} ({approved/total*100:.1f}%)
• ❌ Rejetées: {rejected} ({rejected/total*100:.1f}%)
• 👥 Révision humaine requise: {human_review} ({human_review/total*100:.1f}%)
• 🔄 Alternatives suggérées: {fallbacks} ({fallbacks/total*100:.1f}%)

📈 MÉTRIQUES QUALITÉ:
• Taux d'approbation: {approval_rate:.1f}%
• Confiance moyenne: {avg_confidence:.1f}%

🚨 DISTRIBUTION DES RISQUES:
"""
        
        risk_dist = validation_results["validation_summary"]["risk_distribution"]
        for level, count in risk_dist.items():
            if count > 0:
                percentage = (count / total) * 100
                emoji = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}[level]
                report += f"• {emoji} {level.upper()}: {count} ({percentage:.1f}%)\n"
        
        report += f"""
⏱️ TEMPS DE TRAITEMENT: {validation_results.get('processing_time', 0):.2f}s

🎯 RECOMMANDATIONS:
"""
        
        if approval_rate < 50:
            report += "• ⚠️ Taux d'approbation faible - réviser les prompts IA\n"
        if avg_confidence < 60:
            report += "• ⚠️ Confiance moyenne faible - améliorer la qualité des données\n"
        if human_review > total * 0.3:
            report += "• ⚠️ Trop de révisions humaines - optimiser les seuils\n"
        if risk_dist.get("critical", 0) > 0:
            report += "• 🚨 Risques critiques détectés - révision immédiate requise\n"
            
        return report

    def _force_security_critical(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """Force toutes les erreurs de sécurité au niveau CRITICAL - Validation centralisée"""
        # Détection des erreurs de sécurité par multiple critères
        is_security_issue = (
            issue.get("category") == "security" or 
            "security" in str(issue.get("type", "")).lower() or
            "injection" in str(issue.get("type", "")).lower() or
            "soql" in str(issue.get("description", "")).lower() or
            "sharing" in str(issue.get("description", "")).lower() or
            "credential" in str(issue.get("type", "")).lower() or
            "vulnerability" in str(issue.get("type", "")).lower() or
            "breach" in str(issue.get("description", "")).lower() or
            "exposure" in str(issue.get("description", "")).lower()
        )
        
        if is_security_issue:
            original_severity = issue.get("severity", "unknown")
            issue["severity"] = "critical"
            issue["_original_severity"] = original_severity
            issue["_security_validation_forced"] = True
            issue["_validation_agent_timestamp"] = datetime.now().isoformat()
            
        return issue

    def _update_global_stats(self, results: Dict[str, Any]):
        """Met à jour les statistiques globales"""
        self.validation_stats["total_validations"] += results["total_corrections"]
        self.validation_stats["approved"] += len(results["approved_corrections"])
        self.validation_stats["rejected"] += len(results["rejected_corrections"]) 
        self.validation_stats["requires_human"] += len(results["human_review_required"])
        self.validation_stats["fallbacks_suggested"] += len(results["fallback_suggestions"])

    def get_validation_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques de validation"""
        total = self.validation_stats["total_validations"]
        if total == 0:
            return self.validation_stats
            
        return {
            **self.validation_stats,
            "approval_rate": self.validation_stats["approved"] / total,
            "rejection_rate": self.validation_stats["rejected"] / total,
            "human_review_rate": self.validation_stats["requires_human"] / total
        }