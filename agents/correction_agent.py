#!/usr/bin/env python3
"""
CorrectionAgent - Agent de correction automatique de code Apex
"""

import re
from typing import Dict, List, Any
from datetime import datetime
from services.ai_validator import validate_ai_correction

class CorrectionAgent:
    """Agent spécialisé dans la correction automatique de code Apex"""
    
    def __init__(self):
        self.name = "CorrectionAgent"
        self.version = "1.0.0"
        self.correction_patterns = self._load_correction_patterns()
    
    def _load_correction_patterns(self) -> Dict[str, Dict]:
        """Charge les patterns de correction automatique"""
        return {
            "soql_injection": {
                "pattern": r'(Database\.query\s*\(\s*[\'"])([^\'\"]*)\+([^)]*)\)',
                "replacement": lambda m: f"[{m.group(2).replace('SELECT', 'SELECT').strip()} WHERE {self._extract_condition(m.group(3))}]",
                "confidence": 0.9,
                "description": "Conversion vers requête SOQL sécurisée avec paramètres liés"
            },
            "string_concatenation": {
                "pattern": r'String\s+query\s*=\s*[\'"]([^\'\"]*)\'\s*\+\s*([^;]+);',
                "replacement": lambda m: f"// Requête corrigée automatiquement\nList<SObject> results = [{m.group(1).strip()} WHERE condition = :parameter];",
                "confidence": 0.85,
                "description": "Remplacement de concaténation par requête statique"
            },
            "for_loop_optimization": {
                "pattern": r'for\s*\(\s*Integer\s+(\w+)\s*=\s*0\s*;\s*\1\s*<\s*([^;]+)\.size\(\)\s*;\s*\1\+\+\s*\)',
                "replacement": lambda m: f"for({self._infer_type(m.group(2))} item : {m.group(2)})",
                "confidence": 0.8,
                "description": "Optimisation de boucle vers enhanced for loop"
            },
            "missing_javadoc": {
                "pattern": r'(\s*)(public\s+(?:static\s+)?(?:void|[A-Z]\w*)\s+(\w+)\s*\([^)]*\)\s*\{)',
                "replacement": lambda m: f"{m.group(1)}/**\n{m.group(1)} * {self._generate_method_description(m.group(3))}\n{m.group(1)} */\n{m.group(1)}{m.group(2)}",
                "confidence": 0.7,
                "description": "Ajout de documentation JavaDoc automatique"
            }
        }
    
    def apply_corrections(self, code: str, issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Applique les corrections automatiques sur le code
        """
        correction_start = datetime.now()
        
        results = {
            "original_code": code,
            "corrected_code": code,
            "corrections_applied": [],
            "corrections_count": 0,
            "confidence_scores": [],
            "timestamp": correction_start.isoformat()
        }
        
        corrected_code = code
        
        # Application des corrections pour chaque problème
        for issue in issues:
            if self._is_auto_correctable(issue):
                correction = self._apply_single_correction(corrected_code, issue)
                
                if correction["success"]:
                    corrected_code = correction["corrected_code"]
                    results["corrections_applied"].append({
                        "issue_type": issue.get("category", "unknown"),
                        "line": issue.get("line", 0),
                        "description": correction["description"],
                        "confidence": correction["confidence"],
                        "applied": True
                    })
                    results["corrections_count"] += 1
                    results["confidence_scores"].append(correction["confidence"])
        
        results["corrected_code"] = corrected_code
        
        # Calcul de la confiance globale
        if results["confidence_scores"]:
            results["global_confidence"] = sum(results["confidence_scores"]) / len(results["confidence_scores"])
        else:
            results["global_confidence"] = 0.0
        
        # Temps de traitement
        correction_end = datetime.now()
        results["processing_time"] = (correction_end - correction_start).total_seconds()
        
        return results
    
    def _is_auto_correctable(self, issue: Dict[str, Any]) -> bool:
        """Détermine si un problème peut être corrigé automatiquement"""
        description = issue.get("description", "").lower()
        category = issue.get("category", "")
        
        # Détection basée sur les mots-clés dans la description
        auto_correctable_keywords = {
            "injection": True,
            "concatenation": True,
            "boucle": True,
            "loop": True,
            "javadoc": True,
            "documentation": True,
            "dml dans": True,
            "non optimisée": True,
            "sans documentation": True
        }
        
        # Vérification si au moins un mot-clé correspond
        for keyword in auto_correctable_keywords:
            if keyword in description:
                return True
        
        return False
    
    def _apply_single_correction(self, code: str, issue: Dict[str, Any]) -> Dict[str, Any]:
        """Applique une correction individuelle"""
        correction_type = self._determine_correction_type(issue)
        
        if correction_type not in self.correction_patterns:
            return {"success": False, "reason": "Type de correction non supporté"}
        
        pattern_config = self.correction_patterns[correction_type]
        pattern = pattern_config["pattern"]
        replacement_func = pattern_config["replacement"]
        
        # Recherche et remplacement
        matches = list(re.finditer(pattern, code, re.MULTILINE))
        
        if not matches:
            return {"success": False, "reason": "Pattern non trouvé"}
        
        # Application du remplacement
        corrected_code = code
        for match in reversed(matches):  # Reverse pour maintenir les positions
            try:
                replacement = replacement_func(match)
                corrected_code = (corrected_code[:match.start()] + 
                                replacement + 
                                corrected_code[match.end():])
            except Exception as e:
                return {"success": False, "reason": f"Erreur remplacement: {e}"}
        
        # 🛡️ VALIDATION ANTI-HALLUCINATION
        suggestion = {
            "type": correction_type,
            "original_code": code,
            "corrected_code": corrected_code,
            "confidence": pattern_config["confidence"],
            "description": pattern_config["description"]
        }
        
        validation_result = validate_ai_correction(suggestion)
        
        if not validation_result.is_valid:
            return {
                "success": False,
                "reason": f"Validation échouée: {', '.join(validation_result.issues)}",
                "validation_result": {
                    "confidence": validation_result.confidence,
                    "risk_level": validation_result.risk_level,
                    "issues": validation_result.issues,
                    "recommendations": validation_result.recommendations
                }
            }
        
        return {
            "success": True,
            "corrected_code": corrected_code,
            "description": pattern_config["description"],
            "confidence": pattern_config["confidence"],
            "matches_count": len(matches),
            "validation_result": {
                "confidence": validation_result.confidence,
                "risk_level": validation_result.risk_level,
                "validation_passed": True
            }
        }
    
    def _determine_correction_type(self, issue: Dict[str, Any]) -> str:
        """Détermine le type de correction nécessaire"""
        description = issue.get("description", "").lower()
        
        if "injection" in description or "concatenation" in description:
            return "soql_injection"
        elif "boucle" in description or "loop" in description or "dml dans" in description:
            return "for_loop_optimization"
        elif "documentation" in description or "javadoc" in description or "sans documentation" in description:
            return "missing_javadoc"
        elif "non optimisée" in description:
            return "for_loop_optimization"
        else:
            return "missing_javadoc"  # Par défaut pour les problèmes de qualité
    
    def batch_correct(self, files: List[Dict[str, str]], issues_by_file: Dict[str, List[Dict]]) -> Dict[str, Any]:
        """Corrige plusieurs fichiers en lot"""
        batch_start = datetime.now()
        
        batch_results = {
            "batch_id": f"batch_correct_{int(batch_start.timestamp())}",
            "timestamp": batch_start.isoformat(),
            "files_processed": 0,
            "corrections_applied": 0,
            "results": [],
            "summary": {
                "success_rate": 0.0,
                "avg_confidence": 0.0,
                "total_corrections": 0
            }
        }
        
        all_confidence_scores = []
        successful_corrections = 0
        
        # Traitement de chaque fichier
        for file_data in files:
            filename = file_data.get("filename", "")
            code = file_data.get("content", "")
            issues = issues_by_file.get(filename, [])
            
            if code and issues:
                file_result = self.apply_corrections(code, issues)
                file_result["filename"] = filename
                
                batch_results["results"].append(file_result)
                batch_results["files_processed"] += 1
                batch_results["corrections_applied"] += file_result["corrections_count"]
                
                if file_result["corrections_count"] > 0:
                    successful_corrections += 1
                    all_confidence_scores.append(file_result["global_confidence"])
        
        # Calcul des statistiques globales
        if batch_results["files_processed"] > 0:
            batch_results["summary"]["success_rate"] = successful_corrections / batch_results["files_processed"]
        
        if all_confidence_scores:
            batch_results["summary"]["avg_confidence"] = sum(all_confidence_scores) / len(all_confidence_scores)
        
        batch_results["summary"]["total_corrections"] = batch_results["corrections_applied"]
        
        # Temps total
        batch_end = datetime.now()
        batch_results["processing_time"] = (batch_end - batch_start).total_seconds()
        
        return batch_results
    
    def preview_corrections(self, code: str, issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Prévisualise les corrections sans les appliquer"""
        preview_results = {
            "original_code": code,
            "corrections_preview": [],
            "estimated_changes": 0
        }
        
        for issue in issues:
            if self._is_auto_correctable(issue):
                correction_type = self._determine_correction_type(issue)
                
                if correction_type in self.correction_patterns:
                    pattern_config = self.correction_patterns[correction_type]
                    
                    preview_results["corrections_preview"].append({
                        "line": issue.get("line", 0),
                        "type": correction_type,
                        "description": pattern_config["description"],
                        "confidence": pattern_config["confidence"],
                        "current_issue": issue.get("description", ""),
                        "proposed_fix": pattern_config["description"]
                    })
                    preview_results["estimated_changes"] += 1
        
        return preview_results
    
    # Méthodes utilitaires
    
    def _extract_condition(self, condition_part: str) -> str:
        """Extrait et sécurise la condition d'une requête"""
        # Simplification : extraction basique de condition
        condition = condition_part.strip().replace('"', '').replace("'", "")
        if "+" in condition:
            # Tentative d'identification de la variable
            parts = condition.split("+")
            if len(parts) >= 2:
                var_name = parts[-1].strip()
                return f"field = :{var_name}"
        return "field = :parameter"
    
    def _infer_type(self, collection_name: str) -> str:
        """Infère le type d'élément d'une collection"""
        # Heuristiques simples pour deviner le type
        if "account" in collection_name.lower():
            return "Account"
        elif "contact" in collection_name.lower():
            return "Contact"
        elif "opportunity" in collection_name.lower():
            return "Opportunity"
        elif "lead" in collection_name.lower():
            return "Lead"
        else:
            return "SObject"  # Type générique
    
    def _generate_method_description(self, method_name: str) -> str:
        """Génère une description automatique pour une méthode"""
        # Heuristiques basées sur le nom de la méthode
        name_lower = method_name.lower()
        
        if name_lower.startswith("get"):
            return f"Récupère {method_name[3:].lower()}"
        elif name_lower.startswith("set"):
            return f"Définit {method_name[3:].lower()}"
        elif name_lower.startswith("create"):
            return f"Crée {method_name[6:].lower()}"
        elif name_lower.startswith("update"):
            return f"Met à jour {method_name[6:].lower()}"
        elif name_lower.startswith("delete"):
            return f"Supprime {method_name[6:].lower()}"
        elif name_lower.startswith("process"):
            return f"Traite {method_name[7:].lower()}"
        elif name_lower.startswith("calculate"):
            return f"Calcule {method_name[9:].lower()}"
        else:
            return f"Méthode {method_name}"

if __name__ == "__main__":
    # Test simple
    agent = CorrectionAgent()
    
    test_code = '''
    public class TestClass {
        public static List<Account> getAccounts(String name) {
            String query = "SELECT Id FROM Account WHERE Name = '" + name + "'";
            return Database.query(query);
        }
        
        public void processItems(List<Item> items) {
            for(Integer i = 0; i < items.size(); i++) {
                Item item = items.get(i);
                // Process item
            }
        }
    }
    '''
    
    test_issues = [
        {
            "category": "security",
            "type": "soql_injection",
            "line": 3,
            "description": "Injection SOQL potentielle détectée"
        },
        {
            "category": "performance", 
            "type": "for_loop_optimization",
            "line": 7,
            "description": "Boucle non optimisée"
        }
    ]
    
    result = agent.apply_corrections(test_code, test_issues)
    print("Code original:")
    print(test_code)
    print("\nCode corrigé:")
    print(result["corrected_code"])
    print(f"\nCorrections appliquées: {result['corrections_count']}")
    print(f"Confiance globale: {result['global_confidence']:.2f}")