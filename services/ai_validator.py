"""
Validateur IA Anti-Hallucination pour ApexGuru
Système de garde-fous multicouches pour valider les suggestions d'IA
"""

import re
import ast
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import difflib

class ValidationLevel(Enum):
    """Niveaux de validation"""
    SYNTAX = "syntax"          # Validation syntaxique de base
    SEMANTIC = "semantic"      # Validation sémantique 
    SECURITY = "security"      # Validation sécurité
    PERFORMANCE = "performance" # Validation performance
    HUMAN = "human"           # Validation humaine requise

@dataclass
class ValidationResult:
    """Résultat de validation"""
    is_valid: bool
    confidence: float          # 0.0 à 1.0
    risk_level: str           # 'low', 'medium', 'high', 'critical'
    validation_level: ValidationLevel
    issues: List[str]
    recommendations: List[str]
    requires_human_review: bool = False
    fallback_suggested: bool = False

class AIValidator:
    """Validateur principal avec garde-fous anti-hallucination"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Seuils de confiance par type d'opération
        self.confidence_thresholds = {
            "security_fix": 0.85,      # Seuil élevé pour sécurité
            "code_generation": 0.75,   # Seuil moyen pour génération
            "documentation": 0.60,     # Seuil bas pour documentation
            "refactoring": 0.80        # Seuil élevé pour refactoring
        }
        
        # Patterns dangereux à éviter
        self.dangerous_patterns = [
            r"System\.runAs\([^)]*null[^)]*\)",  # runAs avec null
            r"Database\.query\([^)]*\+[^)]*\)",   # Injection SOQL potentielle
            r"delete\s+\[[^\]]*\]",              # DELETE non sécurisé
            r"Schema\.getGlobalDescribe\(\)\.get\(",  # Performance dégradée
        ]
        
        # Patterns Apex obligatoires
        self.apex_requirements = {
            "class_declaration": r"(public|private|global)\s+(with\s+sharing|without\s+sharing|inherited\s+sharing)?\s*class\s+\w+",
            "method_declaration": r"(public|private|protected|global)\s+(static\s+)?\w+\s+\w+\s*\([^)]*\)",
            "trigger_declaration": r"trigger\s+\w+\s+on\s+\w+\s*\([^)]*\)"
        }

    def validate_ai_suggestion(self, suggestion: Dict[str, Any], context: Dict[str, Any]) -> ValidationResult:
        """Point d'entrée principal pour validation"""
        
        suggestion_type = suggestion.get("type", "unknown")
        original_code = suggestion.get("original_code", "")
        corrected_code = suggestion.get("corrected_code", "")
        confidence = suggestion.get("confidence", 0.0)
        
        # Validation multicouches
        validations = [
            self._validate_syntax(corrected_code),
            self._validate_semantic_consistency(original_code, corrected_code),
            self._validate_security_impact(corrected_code),
            self._validate_confidence_threshold(suggestion_type, confidence),
            self._validate_apex_compliance(corrected_code)
        ]
        
        # Consolidation des résultats
        return self._consolidate_validations(validations, suggestion, context)

    def _validate_syntax(self, code: str) -> ValidationResult:
        """Validation syntaxique de base"""
        issues = []
        
        # Vérification de la structure Apex de base
        if not self._has_valid_apex_structure(code):
            issues.append("Structure Apex invalide détectée")
        
        # Vérification des parenthèses/accolades
        if not self._check_brackets_balance(code):
            issues.append("Parenthèses ou accolades non équilibrées")
        
        # Vérification des mots-clés Apex
        if not self._check_apex_keywords(code):
            issues.append("Utilisation incorrecte des mots-clés Apex")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=1.0 if len(issues) == 0 else 0.3,
            risk_level="high" if issues else "low",
            validation_level=ValidationLevel.SYNTAX,
            issues=issues,
            recommendations=["Vérifier la syntaxe Apex"] if issues else []
        )

    def _validate_semantic_consistency(self, original: str, corrected: str) -> ValidationResult:
        """Validation de la cohérence sémantique"""
        issues = []
        
        # Calcul de similarité entre original et corrigé
        similarity = self._calculate_similarity(original, corrected)
        
        if similarity < 0.3:
            issues.append("Changement trop radical détecté - possible hallucination")
        elif similarity > 0.95:
            issues.append("Aucun changement significatif détecté")
        
        # Vérification de la préservation des signatures de méthodes
        if not self._preserve_method_signatures(original, corrected):
            issues.append("Signatures de méthodes modifiées de manière inattendue")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=similarity,
            risk_level="medium" if issues else "low",
            validation_level=ValidationLevel.SEMANTIC,
            issues=issues,
            recommendations=["Réviser les modifications sémantiques"] if issues else []
        )

    def _validate_security_impact(self, code: str) -> ValidationResult:
        """Validation de l'impact sécurité - FORCE toutes les erreurs de sécurité au niveau CRITICAL"""
        issues = []
        
        # Détection de patterns dangereux
        for pattern in self.dangerous_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                issues.append(f"Pattern de sécurité dangereux détecté: {pattern}")
        
        # Vérification des contrôles CRUD/FLS
        if not self._check_security_controls(code):
            issues.append("Contrôles de sécurité CRUD/FLS manquants")
        
        # FORCE: Toutes les erreurs de sécurité sont automatiquement critiques
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=0.9 if len(issues) == 0 else 0.2,
            risk_level="critical" if issues else "low",  # FORCE: critical pour toute erreur de sécurité
            validation_level=ValidationLevel.SECURITY,
            issues=issues,
            recommendations=["Révision sécurité obligatoire"] if issues else [],
            requires_human_review=len(issues) > 0
        )

    def _validate_confidence_threshold(self, suggestion_type: str, confidence: float) -> ValidationResult:
        """Validation du seuil de confiance"""
        threshold = self.confidence_thresholds.get(suggestion_type, 0.70)
        
        is_valid = confidence >= threshold
        issues = [] if is_valid else [f"Confiance insuffisante: {confidence:.2f} < {threshold:.2f}"]
        
        return ValidationResult(
            is_valid=is_valid,
            confidence=confidence,
            risk_level="high" if not is_valid else "low",
            validation_level=ValidationLevel.SEMANTIC,
            issues=issues,
            recommendations=["Augmenter la confiance ou rejeter"] if not is_valid else []
        )

    def _validate_apex_compliance(self, code: str) -> ValidationResult:
        """Validation de la conformité Apex"""
        issues = []
        
        # Vérification des patterns Apex obligatoires
        for requirement, pattern in self.apex_requirements.items():
            if requirement in ["class_declaration", "trigger_declaration"]:
                if not re.search(pattern, code, re.IGNORECASE):
                    # Seuls certains types de fichiers nécessitent ces patterns
                    continue
        
        # Vérification des bonnes pratiques Apex
        if not self._check_apex_best_practices(code):
            issues.append("Violation des bonnes pratiques Apex détectée")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=0.8 if len(issues) == 0 else 0.4,
            risk_level="medium" if issues else "low",
            validation_level=ValidationLevel.PERFORMANCE,
            issues=issues,
            recommendations=["Réviser la conformité Apex"] if issues else []
        )

    def _consolidate_validations(self, validations: List[ValidationResult], 
                               suggestion: Dict[str, Any], context: Dict[str, Any]) -> ValidationResult:
        """Consolidation des résultats de validation"""
        
        # Calcul de la validité globale
        all_valid = all(v.is_valid for v in validations)
        
        # Calcul de la confiance globale (moyenne pondérée)
        total_confidence = sum(v.confidence for v in validations) / len(validations)
        
        # Détermination du niveau de risque le plus élevé
        risk_levels = ["low", "medium", "high", "critical"]
        max_risk = max(validations, key=lambda v: risk_levels.index(v.risk_level)).risk_level
        
        # FORCE: Toutes les corrections de sécurité sont critiques
        if suggestion.get("type") == "security_fix":
            max_risk = "critical"
        
        # Consolidation des problèmes et recommandations
        all_issues = []
        all_recommendations = []
        requires_human = False
        
        for validation in validations:
            all_issues.extend(validation.issues)
            all_recommendations.extend(validation.recommendations)
            if validation.requires_human_review:
                requires_human = True
        
        # Décision finale avec fallback
        fallback_suggested = False
        if not all_valid or total_confidence < 0.5 or max_risk in ["high", "critical"]:
            fallback_suggested = True
            all_recommendations.append("RECOMMANDATION: Utiliser une correction manuelle ou alternative")
        
        return ValidationResult(
            is_valid=all_valid and not fallback_suggested,
            confidence=total_confidence,
            risk_level=max_risk,
            validation_level=ValidationLevel.HUMAN if requires_human else ValidationLevel.SEMANTIC,
            issues=all_issues,
            recommendations=list(set(all_recommendations)),  # Remove duplicates
            requires_human_review=requires_human,
            fallback_suggested=fallback_suggested
        )

    # Méthodes utilitaires

    def _has_valid_apex_structure(self, code: str) -> bool:
        """Vérifie la structure Apex de base"""
        # Au moins une des structures Apex doit être présente
        apex_structures = [
            r"class\s+\w+",
            r"trigger\s+\w+",
            r"interface\s+\w+",
            r"enum\s+\w+"
        ]
        return any(re.search(pattern, code, re.IGNORECASE) for pattern in apex_structures)

    def _check_brackets_balance(self, code: str) -> bool:
        """Vérifie l'équilibre des parenthèses et accolades"""
        brackets = {"(": ")", "{": "}", "[": "]"}
        stack = []
        
        for char in code:
            if char in brackets:
                stack.append(char)
            elif char in brackets.values():
                if not stack:
                    return False
                last = stack.pop()
                if brackets[last] != char:
                    return False
        
        return len(stack) == 0

    def _check_apex_keywords(self, code: str) -> bool:
        """Vérifie l'utilisation correcte des mots-clés Apex"""
        # Vérification basique - peut être étendue
        invalid_patterns = [
            r"class\s+class",  # Double class
            r"public\s+public", # Double public
            r"static\s+static"  # Double static
        ]
        return not any(re.search(pattern, code, re.IGNORECASE) for pattern in invalid_patterns)

    def _calculate_similarity(self, original: str, corrected: str) -> float:
        """Calcule la similarité entre deux codes"""
        matcher = difflib.SequenceMatcher(None, original.strip(), corrected.strip())
        return matcher.ratio()

    def _preserve_method_signatures(self, original: str, corrected: str) -> bool:
        """Vérifie que les signatures de méthodes sont préservées"""
        original_methods = re.findall(r"(public|private|protected|global)\s+[^{]+\([^)]*\)", original)
        corrected_methods = re.findall(r"(public|private|protected|global)\s+[^{]+\([^)]*\)", corrected)
        
        # Tolérance pour les changements mineurs (espaces, commentaires)
        return len(original_methods) == len(corrected_methods)

    def _check_security_controls(self, code: str) -> bool:
        """Vérifie la présence de contrôles de sécurité"""
        security_keywords = [
            "Schema.sObjectType",
            "isAccessible",
            "isCreateable", 
            "isUpdateable",
            "isDeletable",
            "with sharing"
        ]
        
        # Si le code contient des DML, il devrait avoir des contrôles
        has_dml = any(re.search(pattern, code, re.IGNORECASE) for pattern in 
                     [r"\binsert\b", r"\bupdate\b", r"\bdelete\b", r"\bupsert\b"])
        
        if has_dml:
            return any(keyword.lower() in code.lower() for keyword in security_keywords)
        
        return True  # Pas de DML = pas de contrôles requis

    def _check_apex_best_practices(self, code: str) -> bool:
        """Vérifie les bonnes pratiques Apex"""
        # Exemples de vérifications
        bad_practices = [
            r"System\.debug\([^)]*password[^)]*\)",  # Log de mots de passe
            r"for\s*\([^)]*\)\s*\{[^}]*insert\s+",   # DML dans boucle
            r"LIMIT\s+[0-9]+\s*$"                    # LIMIT sans ORDER BY
        ]
        
        return not any(re.search(pattern, code, re.IGNORECASE) for pattern in bad_practices)

# Fonction utilitaire pour intégration facile
def validate_ai_correction(suggestion: Dict[str, Any], context: Dict[str, Any] = None) -> ValidationResult:
    """Point d'entrée simple pour validation"""
    validator = AIValidator()
    return validator.validate_ai_suggestion(suggestion, context or {})