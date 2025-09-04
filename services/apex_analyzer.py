"""
Service d'analyse spécialisé pour le code Apex
Fournit des utilitaires d'analyse statique et de parsing
"""

import os
import re
import ast
import json
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

class ApexElementType(Enum):
    CLASS = "class"
    INTERFACE = "interface"
    ENUM = "enum"
    TRIGGER = "trigger"
    METHOD = "method"
    PROPERTY = "property"
    VARIABLE = "variable"

@dataclass
class ApexElement:
    name: str
    element_type: ApexElementType
    visibility: str
    start_line: int
    end_line: int
    content: str
    annotations: List[str]
    modifiers: List[str]
    parent: Optional['ApexElement'] = None

class ApexAnalyzer:
    """Analyseur de code Apex pour extraction de métadonnées"""
    
    def __init__(self):
        # Patterns regex pour l'analyse Apex
        self.patterns = {
            'class_declaration': r'(?:@\w+\s*)*(?:public|private|global|protected)?\s*(abstract|virtual)?\s*class\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+implements\s+([\w,\s]+))?\s*\{',
            'interface_declaration': r'(?:public|private|global|protected)?\s*interface\s+(\w+)(?:\s+extends\s+([\w,\s]+))?\s*\{',
            'trigger_declaration': r'trigger\s+(\w+)\s+on\s+(\w+)\s*\(([^)]+)\)\s*\{',
            'method_declaration': r'(?:@\w+\s*)*(?:public|private|global|protected)\s*(?:static\s*)?(?:virtual\s*|abstract\s*|override\s*)?(?:(\w+(?:<[^>]+>)?)\s+)?(\w+)\s*\(([^)]*)\)(?:\s*\{)?',
            'property_declaration': r'(?:public|private|global|protected)\s*(?:static\s*)?(\w+(?:<[^>]+>)?)\s+(\w+)\s*\{[^}]*\}',
            'variable_declaration': r'(?:public|private|global|protected)\s*(?:static\s*|final\s*)*(\w+(?:<[^>]+>)?)\s+(\w+)(?:\s*=\s*[^;]+)?;',
            'annotation': r'@(\w+)(?:\([^)]*\))?',
            'soql_query': r'(SELECT\s+[^;]+FROM\s+\w+[^;]*)',
            'dml_operation': r'\b(insert|update|delete|upsert|undelete)\s+\w+',
            'apex_comment': r'//.*?$|/\*.*?\*/',
            'string_literal': r'\'(?:[^\'\\]|\\.)*\'',
            'sharing_keyword': r'\b(with\s+sharing|without\s+sharing|inherited\s+sharing)\b'
        }
        
        # Mots-clés Apex
        self.apex_keywords = {
            'access_modifiers': ['public', 'private', 'protected', 'global'],
            'class_modifiers': ['abstract', 'virtual', 'with sharing', 'without sharing', 'inherited sharing'],
            'method_modifiers': ['static', 'virtual', 'abstract', 'override', 'final'],
            'data_types': ['String', 'Integer', 'Boolean', 'Decimal', 'Double', 'Long', 'Date', 'DateTime', 'Time', 'Blob', 'Id', 'Object'],
            'collections': ['List', 'Set', 'Map'],
            'dml_keywords': ['insert', 'update', 'delete', 'upsert', 'undelete'],
            'soql_keywords': ['SELECT', 'FROM', 'WHERE', 'ORDER BY', 'GROUP BY', 'HAVING', 'LIMIT', 'OFFSET']
        }
        
        # SObjects standard Salesforce
        self.standard_sobjects = {
            'Account', 'Contact', 'Opportunity', 'Lead', 'Case', 'Campaign',
            'Product2', 'PricebookEntry', 'Order', 'OrderItem', 'Quote', 'QuoteLineItem',
            'Contract', 'Asset', 'Task', 'Event', 'User', 'Profile', 'UserRole',
            'Organization', 'Group', 'PermissionSet', 'CustomObject__c'
        }
    
    def analyze_file(self, file_path: str) -> Dict[str, Any]:
        """Analyse un fichier Apex complet"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return self.analyze_content(content, file_path)
        
        except Exception as e:
            return {
                'error': f"Erreur lecture fichier {file_path}: {str(e)}",
                'file_path': file_path,
                'elements': [],
                'metrics': {}
            }
    
    def analyze_content(self, content: str, file_path: str = "") -> Dict[str, Any]:
        """Analyse le contenu d'un fichier Apex"""
        
        analysis = {
            'file_path': file_path,
            'file_type': self._detect_file_type(content),
            'elements': [],
            'imports': self._extract_imports(content),
            'annotations': self._extract_annotations(content),
            'metrics': self._calculate_metrics(content),
            'dependencies': self._extract_dependencies(content),
            'security_analysis': self._analyze_security(content),
            'complexity_analysis': self._analyze_complexity(content)
        }
        
        # Extraction des éléments principaux
        if analysis['file_type'] == 'class':
            analysis['elements'] = self._extract_class_elements(content)
        elif analysis['file_type'] == 'trigger':
            analysis['elements'] = self._extract_trigger_elements(content)
        elif analysis['file_type'] == 'interface':
            analysis['elements'] = self._extract_interface_elements(content)
        
        return analysis
    
    def _detect_file_type(self, content: str) -> str:
        """Détecte le type de fichier Apex"""
        content_lower = content.lower()
        
        if re.search(r'\btrigger\s+\w+\s+on\s+\w+', content_lower):
            return 'trigger'
        elif re.search(r'\binterface\s+\w+', content_lower):
            return 'interface'
        elif re.search(r'\benum\s+\w+', content_lower):
            return 'enum'
        elif re.search(r'\bclass\s+\w+', content_lower):
            return 'class'
        else:
            return 'unknown'
    
    def _extract_imports(self, content: str) -> List[str]:
        """Extrait les imports/using statements"""
        # Apex n'a pas d'imports explicites comme Java
        # Mais on peut détecter les références à des packages
        imports = []
        
        # Recherche de références à des namespaces
        namespace_pattern = r'\b(\w+)\.(\w+)\s*\('
        matches = re.finditer(namespace_pattern, content)
        
        for match in matches:
            namespace = match.group(1)
            if namespace not in ['System', 'Database', 'Test', 'Schema']:
                imports.append(f"{namespace}.*")
        
        return list(set(imports))
    
    def _extract_annotations(self, content: str) -> List[Dict[str, Any]]:
        """Extrait toutes les annotations du fichier"""
        annotations = []
        
        pattern = self.patterns['annotation']
        matches = re.finditer(pattern, content, re.MULTILINE)
        
        for match in matches:
            annotation_name = match.group(1)
            line_number = content[:match.start()].count('\n') + 1
            
            annotations.append({
                'name': annotation_name,
                'line': line_number,
                'full_text': match.group(0)
            })
        
        return annotations
    
    def _extract_class_elements(self, content: str) -> List[ApexElement]:
        """Extrait les éléments d'une classe"""
        elements = []
        
        # Extraction de la déclaration de classe
        class_match = re.search(self.patterns['class_declaration'], content, re.MULTILINE)
        if class_match:
            class_name = class_match.group(2)
            line_number = content[:class_match.start()].count('\n') + 1
            
            class_element = ApexElement(
                name=class_name,
                element_type=ApexElementType.CLASS,
                visibility=self._extract_visibility(class_match.group(0)),
                start_line=line_number,
                end_line=self._find_closing_brace_line(content, class_match.end()),
                content=class_match.group(0),
                annotations=self._extract_element_annotations(content, class_match.start()),
                modifiers=self._extract_modifiers(class_match.group(0))
            )
            elements.append(class_element)
            
            # Extraction des méthodes
            methods = self._extract_methods(content)
            for method in methods:
                method.parent = class_element
                elements.append(method)
            
            # Extraction des propriétés
            properties = self._extract_properties(content)
            for prop in properties:
                prop.parent = class_element
                elements.append(prop)
            
            # Extraction des variables
            variables = self._extract_variables(content)
            for var in variables:
                var.parent = class_element
                elements.append(var)
        
        return elements
    
    def _extract_methods(self, content: str) -> List[ApexElement]:
        """Extrait les méthodes d'une classe"""
        methods = []
        
        pattern = self.patterns['method_declaration']
        matches = re.finditer(pattern, content, re.MULTILINE)
        
        for match in matches:
            return_type = match.group(1) or 'void'
            method_name = match.group(2)
            parameters = match.group(3)
            line_number = content[:match.start()].count('\n') + 1
            
            # Extraction du corps de la méthode
            method_start = match.end()
            method_end = self._find_method_end(content, method_start)
            method_content = content[match.start():method_end]
            
            method_element = ApexElement(
                name=method_name,
                element_type=ApexElementType.METHOD,
                visibility=self._extract_visibility(match.group(0)),
                start_line=line_number,
                end_line=content[:method_end].count('\n') + 1,
                content=method_content,
                annotations=self._extract_element_annotations(content, match.start()),
                modifiers=self._extract_modifiers(match.group(0))
            )
            
            methods.append(method_element)
        
        return methods
    
    def _extract_properties(self, content: str) -> List[ApexElement]:
        """Extrait les propriétés d'une classe"""
        properties = []
        
        pattern = self.patterns['property_declaration']
        matches = re.finditer(pattern, content, re.MULTILINE)
        
        for match in matches:
            property_type = match.group(1)
            property_name = match.group(2)
            line_number = content[:match.start()].count('\n') + 1
            
            property_element = ApexElement(
                name=property_name,
                element_type=ApexElementType.PROPERTY,
                visibility=self._extract_visibility(match.group(0)),
                start_line=line_number,
                end_line=line_number,
                content=match.group(0),
                annotations=self._extract_element_annotations(content, match.start()),
                modifiers=self._extract_modifiers(match.group(0))
            )
            
            properties.append(property_element)
        
        return properties
    
    def _extract_variables(self, content: str) -> List[ApexElement]:
        """Extrait les variables de classe"""
        variables = []
        
        pattern = self.patterns['variable_declaration']
        matches = re.finditer(pattern, content, re.MULTILINE)
        
        for match in matches:
            var_type = match.group(1)
            var_name = match.group(2)
            line_number = content[:match.start()].count('\n') + 1
            
            variable_element = ApexElement(
                name=var_name,
                element_type=ApexElementType.VARIABLE,
                visibility=self._extract_visibility(match.group(0)),
                start_line=line_number,
                end_line=line_number,
                content=match.group(0),
                annotations=[],
                modifiers=self._extract_modifiers(match.group(0))
            )
            
            variables.append(variable_element)
        
        return variables
    
    def _extract_trigger_elements(self, content: str) -> List[ApexElement]:
        """Extrait les éléments d'un trigger"""
        elements = []
        
        trigger_match = re.search(self.patterns['trigger_declaration'], content, re.MULTILINE)
        if trigger_match:
            trigger_name = trigger_match.group(1)
            sobject_name = trigger_match.group(2)
            events = trigger_match.group(3)
            line_number = content[:trigger_match.start()].count('\n') + 1
            
            trigger_element = ApexElement(
                name=trigger_name,
                element_type=ApexElementType.TRIGGER,
                visibility='global',
                start_line=line_number,
                end_line=self._find_closing_brace_line(content, trigger_match.end()),
                content=trigger_match.group(0),
                annotations=[],
                modifiers=[f"on {sobject_name}", f"events: {events}"]
            )
            elements.append(trigger_element)
        
        return elements
    
    def _extract_interface_elements(self, content: str) -> List[ApexElement]:
        """Extrait les éléments d'une interface"""
        elements = []
        
        interface_match = re.search(self.patterns['interface_declaration'], content, re.MULTILINE)
        if interface_match:
            interface_name = interface_match.group(1)
            line_number = content[:interface_match.start()].count('\n') + 1
            
            interface_element = ApexElement(
                name=interface_name,
                element_type=ApexElementType.INTERFACE,
                visibility=self._extract_visibility(interface_match.group(0)),
                start_line=line_number,
                end_line=self._find_closing_brace_line(content, interface_match.end()),
                content=interface_match.group(0),
                annotations=[],
                modifiers=[]
            )
            elements.append(interface_element)
        
        return elements
    
    def _calculate_metrics(self, content: str) -> Dict[str, Any]:
        """Calcule les métriques du code"""
        lines = content.split('\n')
        
        metrics = {
            'total_lines': len(lines),
            'code_lines': 0,
            'comment_lines': 0,
            'blank_lines': 0,
            'complexity': self._calculate_cyclomatic_complexity(content),
            'method_count': len(re.findall(self.patterns['method_declaration'], content)),
            'class_count': len(re.findall(self.patterns['class_declaration'], content)),
            'soql_queries': len(re.findall(self.patterns['soql_query'], content, re.IGNORECASE)),
            'dml_operations': len(re.findall(self.patterns['dml_operation'], content, re.IGNORECASE))
        }
        
        # Comptage des lignes par type
        for line in lines:
            stripped = line.strip()
            if not stripped:
                metrics['blank_lines'] += 1
            elif stripped.startswith('//') or stripped.startswith('/*') or stripped.startswith('*'):
                metrics['comment_lines'] += 1
            else:
                metrics['code_lines'] += 1
        
        # Calcul du ratio commentaires/code
        if metrics['code_lines'] > 0:
            metrics['comment_ratio'] = metrics['comment_lines'] / metrics['code_lines']
        else:
            metrics['comment_ratio'] = 0
        
        return metrics
    
    def _calculate_cyclomatic_complexity(self, content: str) -> int:
        """Calcule la complexité cyclomatique"""
        complexity_keywords = [
            r'\bif\b', r'\belse\s+if\b', r'\bwhile\b', r'\bfor\b', 
            r'\bdo\b', r'\bswitch\b', r'\bcase\b', r'\bcatch\b',
            r'\b\&\&\b', r'\|\|', r'\?'
        ]
        
        complexity = 1  # Base complexity
        
        for keyword in complexity_keywords:
            matches = re.findall(keyword, content, re.IGNORECASE)
            complexity += len(matches)
        
        return complexity
    
    def _extract_dependencies(self, content: str) -> List[Dict[str, Any]]:
        """Extrait les dépendances du code"""
        dependencies = []
        
        # SObjects utilisés
        sobject_pattern = r'\b(Account|Contact|Opportunity|Lead|Case|Campaign|Product2|User|Profile|[\w]+__c)\b'
        sobjects = set(re.findall(sobject_pattern, content))
        
        for sobject in sobjects:
            if sobject in self.standard_sobjects or sobject.endswith('__c'):
                dependencies.append({
                    'type': 'sobject',
                    'name': sobject,
                    'is_custom': sobject.endswith('__c')
                })
        
        # Classes référencées
        class_pattern = r'\bnew\s+(\w+)\s*\('
        classes = set(re.findall(class_pattern, content))
        
        for class_name in classes:
            if class_name not in self.apex_keywords['data_types']:
                dependencies.append({
                    'type': 'class',
                    'name': class_name,
                    'is_custom': True
                })
        
        return dependencies
    
    def _analyze_security(self, content: str) -> Dict[str, Any]:
        """Analyse les aspects de sécurité - TOUTES LES ERREURS DE SÉCURITÉ SONT AUTOMATIQUEMENT CRITIQUES"""
        security_analysis = {
            'sharing_mode': 'not_specified',
            'soql_injection_risks': [],
            'dml_security_issues': [],
            'hardcoded_credentials': []
        }
        
        # Mode de partage
        sharing_match = re.search(self.patterns['sharing_keyword'], content, re.IGNORECASE)
        if sharing_match:
            security_analysis['sharing_mode'] = sharing_match.group(1)
        
        # Risques d'injection SOQL
        dynamic_soql_pattern = r'Database\.query\s*\([^)]*\+[^)]*\)'
        soql_risks = re.finditer(dynamic_soql_pattern, content)
        
        for match in soql_risks:
            line_number = content[:match.start()].count('\n') + 1
            security_analysis['soql_injection_risks'].append({
                'line': line_number,
                'code': match.group(0),
                'severity': 'critical'  # FORCE: Toutes les erreurs de sécurité sont critiques
            })
        
        # Identifiants codés en dur
        credential_patterns = [
            r'password\s*=\s*[\'"][^\'\"]+[\'"]',
            r'api_?key\s*=\s*[\'"][^\'\"]+[\'"]',
            r'secret\s*=\s*[\'"][^\'\"]+[\'"]'
        ]
        
        for pattern in credential_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                line_number = content[:match.start()].count('\n') + 1
                security_analysis['hardcoded_credentials'].append({
                    'line': line_number,
                    'type': 'credential',
                    'code': match.group(0),
                    'severity': 'critical'  # FORCE: Toutes les erreurs de sécurité sont critiques
                })
        
        return security_analysis
    
    def _analyze_complexity(self, content: str) -> Dict[str, Any]:
        """Analyse la complexité du code"""
        complexity_analysis = {
            'overall_complexity': self._calculate_cyclomatic_complexity(content),
            'method_complexities': [],
            'nesting_levels': self._calculate_max_nesting_level(content),
            'maintainability_index': 0
        }
        
        # Complexité par méthode
        method_pattern = self.patterns['method_declaration']
        method_matches = re.finditer(method_pattern, content, re.MULTILINE)
        
        for match in method_matches:
            method_name = match.group(2)
            method_start = match.end()
            method_end = self._find_method_end(content, method_start)
            method_content = content[method_start:method_end]
            
            method_complexity = self._calculate_cyclomatic_complexity(method_content)
            complexity_analysis['method_complexities'].append({
                'name': method_name,
                'complexity': method_complexity,
                'line': content[:match.start()].count('\n') + 1
            })
        
        # Index de maintenabilité (formule simplifiée)
        loc = len(content.split('\n'))
        complexity = complexity_analysis['overall_complexity']
        
        if loc > 0 and complexity > 0:
            maintainability = max(0, 171 - 5.2 * (complexity ** 0.23) - 0.23 * (loc ** 0.16))
            complexity_analysis['maintainability_index'] = round(maintainability, 2)
        
        return complexity_analysis
    
    # Méthodes utilitaires
    
    def _extract_visibility(self, declaration: str) -> str:
        """Extrait la visibilité d'une déclaration"""
        for modifier in self.apex_keywords['access_modifiers']:
            if modifier in declaration.lower():
                return modifier
        return 'package'  # Visibilité par défaut
    
    def _extract_modifiers(self, declaration: str) -> List[str]:
        """Extrait tous les modifiateurs d'une déclaration"""
        modifiers = []
        
        all_modifiers = (self.apex_keywords['access_modifiers'] + 
                        self.apex_keywords['class_modifiers'] + 
                        self.apex_keywords['method_modifiers'])
        
        for modifier in all_modifiers:
            if modifier in declaration.lower():
                modifiers.append(modifier)
        
        return modifiers
    
    def _extract_element_annotations(self, content: str, position: int) -> List[str]:
        """Extrait les annotations précédant un élément"""
        annotations = []
        
        # Recherche des annotations dans les lignes précédentes
        lines_before = content[:position].split('\n')
        
        for line in reversed(lines_before[-10:]):  # Dernières 10 lignes
            line = line.strip()
            if line.startswith('@'):
                annotation_match = re.match(r'@(\w+)', line)
                if annotation_match:
                    annotations.append(annotation_match.group(1))
            elif line and not line.startswith('//') and not line.startswith('/*'):
                break  # Arrêter si on trouve du code non-annotation
        
        return list(reversed(annotations))
    
    def _find_closing_brace_line(self, content: str, start_pos: int) -> int:
        """Trouve la ligne de fermeture d'accolade correspondante"""
        brace_count = 0
        position = start_pos
        
        while position < len(content):
            char = content[position]
            
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                
                if brace_count == 0:
                    return content[:position].count('\n') + 1
            
            position += 1
        
        return content.count('\n') + 1
    
    def _find_method_end(self, content: str, start_pos: int) -> int:
        """Trouve la fin d'une méthode"""
        brace_count = 0
        position = start_pos
        found_opening = False
        
        while position < len(content):
            char = content[position]
            
            if char == '{':
                brace_count += 1
                found_opening = True
            elif char == '}':
                brace_count -= 1
                
                if found_opening and brace_count == 0:
                    return position + 1
            
            position += 1
        
        return len(content)
    
    def _calculate_max_nesting_level(self, content: str) -> int:
        """Calcule le niveau maximal d'imbrication"""
        max_level = 0
        current_level = 0
        
        for char in content:
            if char == '{':
                current_level += 1
                max_level = max(max_level, current_level)
            elif char == '}':
                current_level = max(0, current_level - 1)
        
        return max_level
    
    def get_element_by_name(self, elements: List[ApexElement], name: str) -> Optional[ApexElement]:
        """Trouve un élément par son nom"""
        for element in elements:
            if element.name == name:
                return element
        return None
    
    def get_elements_by_type(self, elements: List[ApexElement], element_type: ApexElementType) -> List[ApexElement]:
        """Filtre les éléments par type"""
        return [element for element in elements if element.element_type == element_type]
    
    def calculate_test_coverage_estimate(self, elements: List[ApexElement]) -> float:
        """Estime la couverture de test basée sur la structure du code"""
        testable_elements = 0
        complex_elements = 0
        
        for element in elements:
            if element.element_type == ApexElementType.METHOD:
                testable_elements += 1
                # Méthodes avec plus de complexité nécessitent plus de tests
                if any(keyword in element.content.lower() 
                      for keyword in ['if', 'for', 'while', 'try', 'switch']):
                    complex_elements += 1
        
        if testable_elements == 0:
            return 100.0
        
        # Estimation basée sur la complexité
        base_coverage = 60.0  # Couverture de base
        complexity_penalty = (complex_elements / testable_elements) * 20
        
        return max(20.0, base_coverage - complexity_penalty)
