#!/usr/bin/env python3
"""
AuditAgent - Agent d'audit de code Salesforce Apex
"""

import re
import json
import os
import logging
from typing import Dict, List, Any
from datetime import datetime

class AuditAgent:
    """Agent principal pour l'audit de code Salesforce Apex"""
    
    def __init__(self):
        self.name = "AuditAgent"
        self.version = "1.0.0"
        self.logger = logging.getLogger("AuditAgent")
        self.analysis_patterns = self._load_patterns()
    
    def _load_patterns(self) -> Dict[str, List[Dict]]:
        """Charge les patterns d'analyse pour détecter les problèmes"""
        return {
            "security": [
                {
                    "pattern": r"Database\.query\s*\(\s*['\"].*\+.*['\"]",
                    "severity": "CRITICAL",
                    "message": "Injection SOQL potentielle détectée",
                    "suggestion": "Utiliser des paramètres liés (:variable) au lieu de concaténation"
                },
                {
                    "pattern": r"String\s+query\s*=\s*['\"][^'\"]*\+.*['\"]",
                    "severity": "CRITICAL", 
                    "message": "Construction de requête dynamique non sécurisée",
                    "suggestion": "Utiliser des paramètres liés ou des requêtes statiques"
                },
                {
                    "pattern": r'(password|apikey|secret|token)\s*=\s*[\'"][^\'"]+[\'"]',
                    "severity": "CRITICAL",
                    "message": "Identifiants codés en dur détectés",
                    "suggestion": "Utiliser des variables d'environnement ou des paramètres sécurisés"
                },
                {
                    "pattern": r'catch\s*\([^)]*\)\s*\{\s*\}',
                    "severity": "CRITICAL",
                    "message": "Bloc catch vide détecté",
                    "suggestion": "Ajouter une gestion appropriée des erreurs (logging, re-throw, etc.)"
                }
            ],
            "performance": [
                {
                    "pattern": r"for\s*\([^)]+\)\s*\{[^}]*\[\s*SELECT\s+",
                    "severity": "HIGH",
                    "message": "Requête SOQL dans une boucle",
                    "suggestion": "Déplacer la requête en dehors de la boucle et traiter en bulk"
                },
                {
                    "pattern": r"for\s*\(\s*Integer\s+\w+\s*=\s*0\s*;",
                    "severity": "MEDIUM",
                    "message": "Boucle non optimisée",
                    "suggestion": "Utiliser enhanced for loop (for-each) pour une meilleure performance"
                },
                {
                    "pattern": r'(insert|update|delete|upsert)\s+\w+\s*;',
                    "severity": "HIGH",
                    "message": "Opération DML dans une boucle (potentiel)",
                    "suggestion": "Grouper les opérations DML et les exécuter en batch"
                }
            ],
            "quality": [
                {
                    "pattern": r"public\s+(?:static\s+)?(?:void|[A-Z]\w*)\s+\w+\s*\([^)]*\)\s*\{",
                    "severity": "LOW",
                    "message": "Méthode sans documentation JavaDoc",
                    "suggestion": "Ajouter un commentaire JavaDoc décrivant la méthode"
                }
            ]
        }
    
    def analyze_code(self, code: str, filename: str = "unknown.cls") -> Dict[str, Any]:
        """
        Analyse le code Apex et retourne les problèmes détectés
        """
        analysis_start = datetime.now()
        
        results = {
            "filename": filename,
            "analysis_type": "comprehensive",
            "timestamp": analysis_start.isoformat(),
            "issues": [],
            "metrics": self._calculate_metrics(code),
            "summary": {
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0
            }
        }
        
        # Analyse par catégorie
        for category, patterns in self.analysis_patterns.items():
            issues = self._analyze_category(code, patterns, category)
            results["issues"].extend(issues)
            
            # Mise à jour du résumé
            for issue in issues:
                severity = issue["severity"].lower()
                if severity in results["summary"]:
                    results["summary"][severity] += 1
        
        # Calcul du temps d'analyse
        analysis_end = datetime.now()
        results["analysis_duration"] = (analysis_end - analysis_start).total_seconds()
        
        return results
    
    def _analyze_category(self, code: str, patterns: List[Dict], category: str) -> List[Dict]:
        """Analyse une catégorie spécifique de problèmes"""
        issues = []
        lines = code.split('\n')
        
        for pattern_config in patterns:
            pattern = pattern_config["pattern"]
            
            for line_num, line in enumerate(lines, 1):
                matches = re.finditer(pattern, line, re.IGNORECASE)
                
                for match in matches:
                    issue = {
                        "category": category,
                        "type": pattern_config.get("type", category),
                        "severity": pattern_config["severity"],
                        "line": line_num,
                        "column": match.start() + 1,
                        "description": pattern_config["message"],
                        "suggestion": pattern_config["suggestion"],
                        "code_snippet": line.strip(),
                        "confidence": 0.85  # Score de confiance par défaut
                    }
                    issues.append(issue)
        
        return issues
    
    def _calculate_metrics(self, code: str) -> Dict[str, Any]:
        """Calcule les métriques de qualité du code"""
        lines = code.split('\n')
        
        # Statistiques de base
        total_lines = len(lines)
        code_lines = len([line for line in lines if line.strip() and not line.strip().startswith('//')])
        comment_lines = len([line for line in lines if line.strip().startswith('//')])
        blank_lines = total_lines - code_lines - comment_lines
        
        # Complexité cyclomatique (approximation simple)
        complexity_keywords = ['if', 'while', 'for', 'case', 'catch', '&&', '||']
        complexity_score = 1  # Base complexity
        
        for line in lines:
            for keyword in complexity_keywords:
                complexity_score += line.lower().count(keyword)
        
        # Indice de maintenabilité (formule simplifiée)
        maintainability_index = max(0, 100 - (complexity_score * 2) - (max(0, code_lines - 50) * 0.5))
        
        return {
            "lines_of_code": code_lines,
            "total_lines": total_lines,
            "comment_lines": comment_lines,
            "blank_lines": blank_lines,
            "complexity_score": round(complexity_score / 10, 1),  # Normalisé sur 10
            "maintainability_index": round(maintainability_index, 1),
            "comment_ratio": round((comment_lines / max(code_lines, 1)) * 100, 1)
        }
    
    def get_correction_suggestions(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """Génère des suggestions de correction pour un problème donné"""
        corrections = {
            "auto_correctable": True,
            "confidence": issue.get("confidence", 0.8),
            "corrections": []
        }
        
        if issue["category"] == "security" and "injection" in issue["description"].lower():
            corrections["corrections"].append({
                "type": "parameter_binding",
                "description": "Remplacer la concaténation par des paramètres liés",
                "example_before": "SELECT Id FROM Account WHERE Name = '" + variable + "'",
                "example_after": "SELECT Id FROM Account WHERE Name = :variable"
            })
        
        elif issue["category"] == "performance" and "boucle" in issue["description"].lower():
            corrections["corrections"].append({
                "type": "loop_optimization", 
                "description": "Optimiser la boucle pour améliorer les performances",
                "example_before": "for(Integer i = 0; i < list.size(); i++)",
                "example_after": "for(Type item : list)"
            })
        
        elif issue["category"] == "quality" and "documentation" in issue["description"].lower():
            corrections["corrections"].append({
                "type": "javadoc_generation",
                "description": "Générer la documentation JavaDoc automatiquement",
                "template": "/**\n * Description de la méthode\n * @param paramName Description du paramètre\n * @return Description du retour\n */"
            })
        
        return corrections

    def batch_analyze(self, files: List[Dict[str, str]]) -> Dict[str, Any]:
        """Analyse plusieurs fichiers en parallèle"""
        batch_start = datetime.now()
        
        batch_results = {
            "batch_id": f"batch_{int(batch_start.timestamp())}",
            "timestamp": batch_start.isoformat(),
            "files_processed": len(files),
            "results": [],
            "summary": {
                "total_issues": 0,
                "critical": 0,
                "high": 0, 
                "medium": 0,
                "low": 0
            }
        }
        
        # Traiter chaque fichier
        for file_data in files:
            filename = file_data.get("filename", "unknown.cls")
            code = file_data.get("content", "")
            
            if code:
                result = self.analyze_code(code, filename)
                
                # FORCE: Toutes les erreurs de sécurité doivent être critiques
                for category in ["security_issues", "quality_issues", "dead_code"]:
                    if category in result:
                        result[category] = [self._force_security_severity_critical(issue) 
                                          for issue in result[category]]
                
                batch_results["results"].append(result)
                
                # Agrégation des statistiques
                for severity in ["critical", "high", "medium", "low"]:
                    batch_results["summary"][severity] += result["summary"].get(severity, 0)
                    
                batch_results["summary"]["total_issues"] += sum(result["summary"].values())
        
        # Calcul du temps total
        batch_end = datetime.now()
        batch_results["batch_duration"] = (batch_end - batch_start).total_seconds()
        batch_results["avg_time_per_file"] = batch_results["batch_duration"] / max(len(files), 1)
        
        return batch_results
    
    def detect_security_issues(self, code: str, filename: str) -> List[Dict[str, Any]]:
        """Détecte les problèmes de sécurité dans le code"""
        issues = []
        lines = code.split('\n')
        
        for pattern_config in self.analysis_patterns["security"]:
            pattern = pattern_config["pattern"]
            
            for line_num, line in enumerate(lines, 1):
                matches = re.finditer(pattern, line, re.IGNORECASE)
                
                for match in matches:
                    issue = {
                        "file": filename,
                        "category": "security",
                        "type": "security_vulnerability",
                        "severity": "critical",  # FORCE: Toutes les erreurs de sécurité sont critiques
                        "line": line_num,
                        "column": match.start() + 1,
                        "description": pattern_config["message"],
                        "suggestion": pattern_config["suggestion"],
                        "code_snippet": line.strip(),
                        "confidence": 0.9
                    }
                    issues.append(issue)
        
        return issues

    def _force_security_severity_critical(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """Force toutes les erreurs de sécurité au niveau CRITICAL - RÈGLE DE SÉCURITÉ OBLIGATOIRE"""
        # Détection d'erreurs de sécurité par catégorie ou type
        is_security_issue = (
            issue.get("category") == "security" or 
            "security" in str(issue.get("type", "")).lower() or
            "injection" in str(issue.get("type", "")).lower() or
            "soql" in str(issue.get("description", "")).lower() or
            "sharing" in str(issue.get("description", "")).lower() or
            "credential" in str(issue.get("type", "")).lower() or
            "vulnerability" in str(issue.get("type", "")).lower()
        )
        
        if is_security_issue:
            original_severity = issue.get("severity", "unknown")
            issue["severity"] = "critical"
            issue["_original_severity"] = original_severity
            issue["_security_forced_critical"] = True
            issue["_force_reason"] = "Toutes les erreurs de sécurité sont automatiquement critiques (v1.1.0)"
            
        return issue
    
    def detect_quality_issues(self, code: str, filename: str) -> List[Dict[str, Any]]:
        """Détecte les problèmes de qualité dans le code"""
        issues = []
        lines = code.split('\n')
        
        # Patterns de performance
        for pattern_config in self.analysis_patterns["performance"]:
            pattern = pattern_config["pattern"]
            
            for line_num, line in enumerate(lines, 1):
                matches = re.finditer(pattern, line, re.IGNORECASE)
                
                for match in matches:
                    issue = {
                        "file": filename,
                        "category": "quality",
                        "type": "performance_issue",
                        "severity": pattern_config["severity"].lower(),
                        "line": line_num,
                        "column": match.start() + 1,
                        "description": pattern_config["message"],
                        "suggestion": pattern_config["suggestion"],
                        "code_snippet": line.strip(),
                        "confidence": 0.8
                    }
                    issues.append(issue)
        
        # Patterns de qualité
        for pattern_config in self.analysis_patterns["quality"]:
            pattern = pattern_config["pattern"]
            
            for line_num, line in enumerate(lines, 1):
                matches = re.finditer(pattern, line, re.IGNORECASE)
                
                for match in matches:
                    issue = {
                        "file": filename,
                        "category": "quality",
                        "type": "code_quality",
                        "severity": pattern_config["severity"].lower(),
                        "line": line_num,
                        "column": match.start() + 1,
                        "description": pattern_config["message"],
                        "suggestion": pattern_config["suggestion"],
                        "code_snippet": line.strip(),
                        "confidence": 0.7
                    }
                    issues.append(issue)
        
        return issues
    
    def detect_dead_code(self, code: str, filename: str) -> List[Dict[str, Any]]:
        """Détecte le code mort ou inutile"""
        dead_code = []
        lines = code.split('\n')
        
        # Variables non utilisées (détection simple)
        for line_num, line in enumerate(lines, 1):
            # Détection de variables déclarées mais non utilisées
            if re.match(r'\s*\w+\s+\w+\s*=', line) and 'system.debug' not in line.lower():
                # Vérification simplifiée si la variable est utilisée plus tard
                var_match = re.search(r'\w+\s+(\w+)\s*=', line)
                if var_match:
                    var_name = var_match.group(1)
                    # Recherche de l'utilisation de la variable dans le reste du code
                    rest_of_code = '\n'.join(lines[line_num:])
                    if var_name not in rest_of_code:
                        dead_code.append({
                            "file": filename,
                            "category": "dead_code",
                            "type": "unused_variable",
                            "severity": "low",
                            "line": line_num,
                            "description": f"Variable '{var_name}' déclarée mais non utilisée",
                            "suggestion": "Supprimer la variable inutilisée",
                            "code_snippet": line.strip()
                        })
        
        return dead_code
    
    def _calculate_quality_score(self, results: Dict[str, Any]) -> int:
        """Calcule un score de qualité global basé sur les résultats"""
        total_issues = len(results["security_issues"]) + len(results["quality_issues"])
        critical_issues = len([i for i in results["security_issues"] if i.get("severity") == "critical"])
        
        if total_issues == 0:
            return 95  # Score élevé si aucun problème
        
        # Pénalités par type de problème
        score = 100
        score -= critical_issues * 20  # -20 points par problème critique
        score -= len(results["security_issues"]) * 5  # -5 points par problème de sécurité
        score -= len(results["quality_issues"]) * 2   # -2 points par problème de qualité
        score -= len(results["dead_code"]) * 1        # -1 point par code mort
        
        return max(0, score)
    
    def analyze_code(self, project_dir: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """
        Interface coordinateur : Analyse un répertoire de projet complet
        """
        analysis_start = datetime.now()
        self.logger.info(f"Démarrage analyse du répertoire: {project_dir}")
        
        results = {
            "files_analyzed": 0,
            "security_issues": [],
            "quality_issues": [],
            "dead_code": [],
            "test_coverage": {},
            "execution_time_seconds": 0,
            "timestamp": analysis_start.isoformat()
        }
        
        try:
            # Analyse de tous les fichiers Apex
            for root, dirs, files in os.walk(project_dir):
                for file in files:
                    if file.endswith(('.cls', '.trigger')):
                        file_path = os.path.join(root, file)
                        relative_path = os.path.relpath(file_path, project_dir)
                        
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                            
                            self.logger.info(f"Analyse du fichier: {relative_path}")
                            
                            # Analyse de sécurité
                            if options.get('security_analysis', True):
                                security_issues = self.detect_security_issues(content, relative_path)
                                results["security_issues"].extend(security_issues)
                                self.logger.info(f"  - {len(security_issues)} problème(s) de sécurité détecté(s)")
                            
                            # Analyse de qualité
                            if options.get('code_quality', True):
                                quality_issues = self.detect_quality_issues(content, relative_path)
                                results["quality_issues"].extend(quality_issues)
                                self.logger.info(f"  - {len(quality_issues)} problème(s) de qualité détecté(s)")
                            
                            # Détection de code mort
                            if options.get('detect_dead_code', True):
                                dead_code = self.detect_dead_code(content, relative_path)
                                results["dead_code"].extend(dead_code)
                                self.logger.info(f"  - {len(dead_code)} élément(s) de code mort détecté(s)")
                            
                            results["files_analyzed"] += 1
                        
                        except Exception as e:
                            self.logger.error(f"Erreur analyse fichier {relative_path}: {e}")
            
            # Calcul du temps d'exécution
            analysis_end = datetime.now()
            results["execution_time_seconds"] = (analysis_end - analysis_start).total_seconds()
            
            # Résumé
            results["summary"] = {
                "total_issues": len(results["security_issues"]) + len(results["quality_issues"]),
                "critical_issues": len([i for i in results["security_issues"] if i.get("severity") == "critical"]),
                "score": self._calculate_quality_score(results)
            }
            
            self.logger.info(f"Analyse terminée: {results['files_analyzed']} fichiers, {results['summary']['total_issues']} problèmes")
            
        except Exception as e:
            self.logger.error(f"Erreur pendant l'analyse: {e}")
            raise
        
        return results
    
    def analyze_single_file(self, code: str, filename: str = "unknown.cls") -> Dict[str, Any]:
        """
        Interface originale : Analyse un seul fichier de code
        """
        analysis_start = datetime.now()
        
        results = {
            "filename": filename,
            "analysis_type": "comprehensive",
            "timestamp": analysis_start.isoformat(),
            "issues": [],
            "metrics": self._calculate_metrics(code),
            "summary": {
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0
            }
        }
        
        # Analyse par catégorie
        for category, patterns in self.analysis_patterns.items():
            issues = self._analyze_category(code, patterns, category)
            results["issues"].extend(issues)
            
            # Mise à jour du résumé
            for issue in issues:
                severity = issue["severity"].lower()
                if severity in results["summary"]:
                    results["summary"][severity] += 1
        
        # Calcul du temps d'analyse
        analysis_end = datetime.now()
        results["analysis_duration"] = (analysis_end - analysis_start).total_seconds()
        
        return results

if __name__ == "__main__":
    # Test simple
    agent = AuditAgent()
    test_code = '''
    public class TestClass {
        public static List<Account> getAccounts(String name) {
            String query = "SELECT Id FROM Account WHERE Name = '" + name + "'";
            return Database.query(query);
        }
    }
    '''
    
    result = agent.analyze_single_file(test_code, "TestClass.cls")
    print(json.dumps(result, indent=2, ensure_ascii=False))