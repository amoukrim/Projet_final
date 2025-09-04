"""
Agent spécialisé pour la génération de documentation automatique
Crée des commentaires et documentation complète du code Apex
"""

import os
import re
import json
from typing import Dict, Any, List
from datetime import datetime

from agents.base_agent import BaseAgent
from services.llm_service import LLMService

class DocumentationAgent(BaseAgent):
    """Agent responsable de la génération de documentation et commentaires"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any]):
        super().__init__(agent_id, config)
        self.llm_service = LLMService(config)
        
        # Templates de documentation
        self.doc_templates = {
            'class_header': """/**
 * {description}
 * 
 * @author ApexGuru
 * @version 1.0
 * @since {date}
 */""",
            'method_doc': """/**
 * {description}
 * 
 * @param {param_docs}
 * @return {return_doc}
 * @throws {exceptions}
 */""",
            'variable_doc': """// {description}"""
        }
        
        # Patterns pour l'analyse du code
        self.patterns = {
            'class_definition': r'(?:public|private|global)\s+class\s+(\w+)',
            'method_definition': r'(?:public|private|protected|global)\s+(?:static\s+)?(?:(\w+)\s+)?(\w+)\s*\(([^)]*)\)',
            'variable_definition': r'(?:public|private|protected|global)\s+(?:static\s+)?(\w+)\s+(\w+)',
            'soql_query': r'SELECT\s+[^;]+',
            'dml_operations': r'(insert|update|delete|upsert)\s+\w+',
            'triggers': r'trigger\s+(\w+)\s+on\s+(\w+)'
        }
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Retourne les capacités de l'agent de documentation"""
        return {
            'types': ['documentation', 'comments', 'annotations'],
            'languages': ['apex', 'soql', 'visualforce'],
            'features': [
                'class_documentation',
                'method_documentation',
                'inline_comments',
                'api_documentation',
                'code_examples',
                'best_practices_notes'
            ]
        }
    
    def execute_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Génère la documentation pour le code Apex"""
        source_dir = task_data['source_directory']
        options = task_data.get('options', {})
        audit_results = task_data.get('audit_results', {})
        
        documentation_results = {
            'documented_files': [],
            'generated_docs': [],
            'inline_comments': [],
            'api_documentation': {},
            'summary': {}
        }
        
        try:
            # Création du dossier de documentation
            docs_dir = os.path.join(source_dir, '..', 'documentation')
            os.makedirs(docs_dir, exist_ok=True)
            
            # Documentation des classes
            if options.get('document_classes', True):
                class_docs = self._document_classes(source_dir, docs_dir)
                documentation_results['documented_files'].extend(class_docs)
            
            # Ajout de commentaires inline
            if options.get('add_comments', True):
                inline_comments = self._add_inline_comments(source_dir, audit_results)
                documentation_results['inline_comments'] = inline_comments
            
            # Génération de documentation API
            if options.get('generate_api_docs', True):
                api_docs = self._generate_api_documentation(source_dir)
                documentation_results['api_documentation'] = api_docs
            
            # Documentation des patterns et bonnes pratiques
            if options.get('document_patterns', True):
                pattern_docs = self._document_design_patterns(source_dir, audit_results)
                documentation_results['generated_docs'].extend(pattern_docs)
            
            # Génération du résumé
            documentation_results['summary'] = self._generate_documentation_summary(
                documentation_results
            )
            
            return documentation_results
        
        except Exception as e:
            self.logger.error(f"Erreur lors de la génération de documentation: {e}")
            raise
    
    def _document_classes(self, source_dir: str, docs_dir: str) -> List[Dict[str, Any]]:
        """Génère la documentation pour toutes les classes"""
        documented_files = []
        
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                if file.endswith('.cls'):
                    file_path = os.path.join(root, file)
                    relative_path = os.path.relpath(file_path, source_dir)
                    
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Analyse de la classe
                        class_info = self._analyze_class_structure(content, file)
                        
                        # Génération de la documentation
                        documentation = self._generate_class_documentation(class_info, content)
                        
                        # Sauvegarde de la documentation
                        doc_file = os.path.join(docs_dir, f"{class_info['name']}.md")
                        with open(doc_file, 'w', encoding='utf-8') as f:
                            f.write(documentation)
                        
                        documented_files.append({
                            'file': relative_path,
                            'class_name': class_info['name'],
                            'documentation_path': doc_file,
                            'methods_count': len(class_info['methods']),
                            'properties_count': len(class_info['properties'])
                        })
                    
                    except Exception as e:
                        self.logger.warning(f"Erreur documentation classe {file_path}: {e}")
        
        return documented_files
    
    def _analyze_class_structure(self, content: str, filename: str) -> Dict[str, Any]:
        """Analyse la structure d'une classe Apex"""
        class_info = {
            'name': filename.replace('.cls', ''),
            'description': '',
            'methods': [],
            'properties': [],
            'inner_classes': [],
            'interfaces': [],
            'annotations': []
        }
        
        lines = content.split('\n')
        
        # Extraction du nom de classe
        class_match = re.search(self.patterns['class_definition'], content)
        if class_match:
            class_info['name'] = class_match.group(1)
        
        # Extraction des méthodes
        method_matches = re.finditer(self.patterns['method_definition'], content, re.MULTILINE)
        for match in method_matches:
            return_type = match.group(1) or 'void'
            method_name = match.group(2)
            parameters = match.group(3)
            
            method_info = {
                'name': method_name,
                'return_type': return_type,
                'parameters': self._parse_parameters(parameters),
                'description': '',
                'complexity': self._estimate_method_complexity(content, method_name)
            }
            
            class_info['methods'].append(method_info)
        
        # Extraction des propriétés
        property_matches = re.finditer(self.patterns['variable_definition'], content, re.MULTILINE)
        for match in property_matches:
            property_type = match.group(1)
            property_name = match.group(2)
            
            property_info = {
                'name': property_name,
                'type': property_type,
                'description': ''
            }
            
            class_info['properties'].append(property_info)
        
        # Extraction des annotations
        annotations = re.findall(r'@(\w+)', content)
        class_info['annotations'] = list(set(annotations))
        
        return class_info
    
    def _generate_class_documentation(self, class_info: Dict[str, Any], content: str) -> str:
        """Génère la documentation complète d'une classe"""
        
        # Génération d'une description avec LLM
        class_description = self._generate_class_description(class_info, content)
        
        doc = f"""# {class_info['name']}

## Description
{class_description}

## Informations générales
- **Fichier**: {class_info['name']}.cls
- **Type**: Classe Apex
- **Annotations**: {', '.join(class_info['annotations']) if class_info['annotations'] else 'Aucune'}
- **Dernière mise à jour**: {datetime.now().strftime('%Y-%m-%d')}

"""
        
        # Documentation des propriétés
        if class_info['properties']:
            doc += "## Propriétés\n\n"
            for prop in class_info['properties']:
                prop_desc = self._generate_property_description(prop, content)
                doc += f"### {prop['name']}\n"
                doc += f"- **Type**: `{prop['type']}`\n"
                doc += f"- **Description**: {prop_desc}\n\n"
        
        # Documentation des méthodes
        if class_info['methods']:
            doc += "## Méthodes\n\n"
            for method in class_info['methods']:
                method_desc = self._generate_method_description(method, content)
                doc += f"### {method['name']}\n\n"
                doc += f"**Description**: {method_desc}\n\n"
                
                if method['parameters']:
                    doc += "**Paramètres**:\n"
                    for param in method['parameters']:
                        doc += f"- `{param['name']}` ({param['type']}): {param.get('description', 'À documenter')}\n"
                    doc += "\n"
                
                doc += f"**Retour**: `{method['return_type']}`\n\n"
                doc += f"**Complexité**: {method['complexity']}\n\n"
        
        # Exemples d'utilisation
        doc += "## Exemples d'utilisation\n\n"
        doc += self._generate_usage_examples(class_info, content)
        
        # Notes et bonnes pratiques
        doc += "\n## Notes et bonnes pratiques\n\n"
        doc += self._generate_best_practices_notes(class_info, content)
        
        return doc
    
    def _add_inline_comments(self, source_dir: str, audit_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Ajoute des commentaires inline au code"""
        commented_files = []
        
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                if file.endswith(('.cls', '.trigger')):
                    file_path = os.path.join(root, file)
                    relative_path = os.path.relpath(file_path, source_dir)
                    
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Ajout de commentaires basés sur l'audit
                        commented_content = self._add_contextual_comments(
                            content, relative_path, audit_results
                        )
                        
                        # Ajout de commentaires explicatifs
                        commented_content = self._add_explanatory_comments(commented_content)
                        
                        if commented_content != content:
                            # Création d'une version commentée
                            commented_dir = os.path.join(source_dir, '..', 'commented')
                            os.makedirs(commented_dir, exist_ok=True)
                            
                            commented_file_path = os.path.join(commented_dir, relative_path)
                            os.makedirs(os.path.dirname(commented_file_path), exist_ok=True)
                            
                            with open(commented_file_path, 'w', encoding='utf-8') as f:
                                f.write(commented_content)
                            
                            commented_files.append({
                                'original_file': relative_path,
                                'commented_file': commented_file_path,
                                'comments_added': self._count_added_comments(content, commented_content)
                            })
                    
                    except Exception as e:
                        self.logger.warning(f"Erreur ajout commentaires {file_path}: {e}")
        
        return commented_files
    
    def _generate_api_documentation(self, source_dir: str) -> Dict[str, Any]:
        """Génère la documentation API pour les classes exposées"""
        api_docs = {
            'webservices': [],
            'global_classes': [],
            'interfaces': [],
            'overview': ''
        }
        
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                if file.endswith('.cls'):
                    file_path = os.path.join(root, file)
                    
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Détection des webservices
                        if '@RestResource' in content or 'webService' in content:
                            webservice_info = self._extract_webservice_info(content, file)
                            api_docs['webservices'].append(webservice_info)
                        
                        # Détection des classes globales
                        if 'global class' in content:
                            global_class_info = self._extract_global_class_info(content, file)
                            api_docs['global_classes'].append(global_class_info)
                        
                        # Détection des interfaces
                        if 'interface' in content:
                            interface_info = self._extract_interface_info(content, file)
                            api_docs['interfaces'].append(interface_info)
                    
                    except Exception as e:
                        self.logger.warning(f"Erreur analyse API {file_path}: {e}")
        
        # Génération de l'aperçu API
        api_docs['overview'] = self._generate_api_overview(api_docs)
        
        return api_docs
    
    def _document_design_patterns(self, source_dir: str, audit_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Documente les design patterns identifiés"""
        pattern_docs = []
        
        # Détection de patterns communs
        patterns_found = self._detect_design_patterns(source_dir)
        
        for pattern in patterns_found:
            pattern_doc = {
                'pattern_name': pattern['name'],
                'description': pattern['description'],
                'files_involved': pattern['files'],
                'benefits': pattern['benefits'],
                'implementation_notes': pattern['notes']
            }
            pattern_docs.append(pattern_doc)
        
        return pattern_docs
    
    def _generate_documentation_summary(self, documentation_results: Dict[str, Any]) -> Dict[str, Any]:
        """Génère un résumé de la documentation générée"""
        summary = {
            'total_files_documented': len(documentation_results['documented_files']),
            'comments_added': sum(item['comments_added'] for item in documentation_results['inline_comments']),
            'api_elements_documented': (
                len(documentation_results['api_documentation'].get('webservices', [])) +
                len(documentation_results['api_documentation'].get('global_classes', [])) +
                len(documentation_results['api_documentation'].get('interfaces', []))
            ),
            'patterns_documented': len(documentation_results['generated_docs']),
            'coverage_metrics': {
                'classes_documented': len(documentation_results['documented_files']),
                'methods_documented': sum(item['methods_count'] for item in documentation_results['documented_files']),
                'properties_documented': sum(item['properties_count'] for item in documentation_results['documented_files'])
            }
        }
        
        return summary
    
    # Méthodes utilitaires
    
    def _parse_parameters(self, params_str: str) -> List[Dict[str, str]]:
        """Parse les paramètres d'une méthode"""
        parameters = []
        
        if not params_str.strip():
            return parameters
        
        params = [p.strip() for p in params_str.split(',')]
        
        for param in params:
            parts = param.split()
            if len(parts) >= 2:
                param_type = parts[0]
                param_name = parts[1]
                
                parameters.append({
                    'type': param_type,
                    'name': param_name,
                    'description': ''
                })
        
        return parameters
    
    def _estimate_method_complexity(self, content: str, method_name: str) -> str:
        """Estime la complexité d'une méthode"""
        # Recherche du début et fin de la méthode
        pattern = rf'(?:public|private|protected|global)\s+(?:static\s+)?(?:\w+\s+)?{method_name}\s*\([^)]*\)\s*\{{'
        match = re.search(pattern, content)
        
        if not match:
            return 'unknown'
        
        start_pos = match.start()
        
        # Calcul approximatif basé sur les structures de contrôle
        method_part = content[start_pos:start_pos + 2000]  # Limite pour l'analyse
        
        complexity_indicators = [
            'if', 'else', 'for', 'while', 'switch', 'catch', 'case'
        ]
        
        complexity_score = sum(method_part.count(indicator) for indicator in complexity_indicators)
        
        if complexity_score <= 3:
            return 'low'
        elif complexity_score <= 7:
            return 'medium'
        else:
            return 'high'
    
    def _generate_class_description(self, class_info: Dict[str, Any], content: str) -> str:
        """Génère une description de classe avec LLM"""
        try:
            prompt = f"""
Génère une description concise et professionnelle pour cette classe Apex:

Nom de la classe: {class_info['name']}
Méthodes: {', '.join([m['name'] for m in class_info['methods']])}
Propriétés: {', '.join([p['name'] for p in class_info['properties']])}
Annotations: {', '.join(class_info['annotations'])}

Code (extrait):
{content[:500]}

Retourne uniquement la description en français, 2-3 phrases maximum.
"""
            
            description = self.llm_service.generate_text(prompt)
            return description.strip() if description else "Classe Apex à documenter."
        
        except Exception as e:
            self.logger.warning(f"Erreur génération description classe: {e}")
            return "Classe Apex à documenter."
    
    def _generate_property_description(self, prop: Dict[str, Any], content: str) -> str:
        """Génère une description de propriété"""
        # Recherche de commentaires existants ou contexte
        property_pattern = rf'{prop["name"]}\s*[=;]'
        match = re.search(property_pattern, content)
        
        if match:
            # Recherche de commentaire précédent
            lines = content[:match.start()].split('\n')
            for line in reversed(lines[-5:]):  # Dernières 5 lignes
                if '//' in line or '/*' in line:
                    comment = line.split('//')[-1].strip()
                    if comment:
                        return comment
        
        # Description générique basée sur le type
        type_descriptions = {
            'String': 'Chaîne de caractères',
            'Integer': 'Nombre entier',
            'Boolean': 'Valeur booléenne',
            'List': 'Liste d\'éléments',
            'Map': 'Carte clé-valeur',
            'Id': 'Identifiant unique'
        }
        
        return type_descriptions.get(prop['type'], f"Propriété de type {prop['type']}")
    
    def _generate_method_description(self, method: Dict[str, Any], content: str) -> str:
        """Génère une description de méthode"""
        try:
            prompt = f"""
Génère une description concise pour cette méthode Apex:

Nom: {method['name']}
Type de retour: {method['return_type']}
Paramètres: {', '.join([f"{p['type']} {p['name']}" for p in method['parameters']])}

Contexte du code:
{content[max(0, content.find(method['name']) - 200):content.find(method['name']) + 300]}

Retourne uniquement la description en français, 1-2 phrases.
"""
            
            description = self.llm_service.generate_text(prompt)
            return description.strip() if description else f"Méthode {method['name']}"
        
        except Exception:
            return f"Méthode {method['name']}"
    
    def _add_contextual_comments(self, content: str, file_path: str, audit_results: Dict[str, Any]) -> str:
        """Ajoute des commentaires basés sur les résultats d'audit"""
        lines = content.split('\n')
        
        # Récupération des problèmes pour ce fichier
        file_issues = []
        for issue_type in ['security_issues', 'quality_issues', 'best_practices']:
            issues = audit_results.get(issue_type, [])
            file_issues.extend([i for i in issues if i['file'] == file_path])
        
        # Ajout de commentaires pour les problèmes identifiés
        for issue in file_issues:
            line_num = issue.get('line', 1) - 1  # Index 0-based
            if 0 <= line_num < len(lines):
                comment = self._create_issue_comment(issue)
                lines[line_num] = f"{lines[line_num]}  {comment}"
        
        return '\n'.join(lines)
    
    def _add_explanatory_comments(self, content: str) -> str:
        """Ajoute des commentaires explicatifs au code complexe"""
        lines = content.split('\n')
        modified_lines = []
        
        for i, line in enumerate(lines):
            modified_lines.append(line)
            
            # Ajout de commentaires pour les requêtes SOQL
            if 'SELECT' in line.upper() and 'FROM' in line.upper():
                modified_lines.append('    // Requête SOQL pour récupérer les données')
            
            # Ajout de commentaires pour les opérations DML
            elif any(op in line.lower() for op in ['insert ', 'update ', 'delete ', 'upsert ']):
                modified_lines.append('    // Opération DML - vérifier les permissions')
            
            # Ajout de commentaires pour les boucles
            elif line.strip().startswith('for '):
                modified_lines.append('    // Traitement en boucle - attention aux limites gouverneur')
        
        return '\n'.join(modified_lines)
    
    def _count_added_comments(self, original: str, commented: str) -> int:
        """Compte le nombre de commentaires ajoutés"""
        original_comments = original.count('//') + original.count('/*')
        commented_comments = commented.count('//') + commented.count('/*')
        
        return max(0, commented_comments - original_comments)
    
    def _create_issue_comment(self, issue: Dict[str, Any]) -> str:
        """Crée un commentaire pour un problème identifié"""
        comment_templates = {
            'security': '// SÉCURITÉ: {}',
            'quality': '// QUALITÉ: {}',
            'best_practices': '// BONNES PRATIQUES: {}'
        }
        
        issue_type = issue.get('type', issue.get('category', 'general'))
        template = comment_templates.get(issue_type, '// REMARQUE: {}')
        
        message = issue.get('message', issue.get('description', 'À vérifier'))
        return template.format(message[:50] + '...' if len(message) > 50 else message)
    
    def _extract_webservice_info(self, content: str, filename: str) -> Dict[str, Any]:
        """Extrait les informations d'un webservice"""
        return {
            'name': filename.replace('.cls', ''),
            'type': 'REST' if '@RestResource' in content else 'SOAP',
            'methods': self._extract_web_methods(content),
            'endpoint': self._extract_endpoint(content)
        }
    
    def _extract_global_class_info(self, content: str, filename: str) -> Dict[str, Any]:
        """Extrait les informations d'une classe globale"""
        return {
            'name': filename.replace('.cls', ''),
            'methods': self._extract_public_methods(content),
            'description': 'Classe globale accessible depuis d\'autres packages'
        }
    
    def _extract_interface_info(self, content: str, filename: str) -> Dict[str, Any]:
        """Extrait les informations d'une interface"""
        return {
            'name': filename.replace('.cls', ''),
            'methods': self._extract_interface_methods(content),
            'description': 'Interface définissant un contrat'
        }
    
    def _extract_web_methods(self, content: str) -> List[Dict[str, str]]:
        """Extrait les méthodes web d'un service"""
        methods = []
        # Implémentation simplifiée
        return methods
    
    def _extract_endpoint(self, content: str) -> str:
        """Extrait l'endpoint d'un service REST"""
        match = re.search(r'@RestResource\(urlMapping\s*=\s*[\'"]([^\'"]+)[\'"]', content)
        return match.group(1) if match else ''
    
    def _extract_public_methods(self, content: str) -> List[Dict[str, str]]:
        """Extrait les méthodes publiques d'une classe"""
        methods = []
        # Implémentation simplifiée
        return methods
    
    def _extract_interface_methods(self, content: str) -> List[Dict[str, str]]:
        """Extrait les méthodes d'une interface"""
        methods = []
        # Implémentation simplifiée
        return methods
    
    def _detect_design_patterns(self, source_dir: str) -> List[Dict[str, Any]]:
        """Détecte les design patterns dans le code"""
        patterns = []
        
        # Détection du pattern Singleton
        singleton_files = self._detect_singleton_pattern(source_dir)
        if singleton_files:
            patterns.append({
                'name': 'Singleton',
                'description': 'Pattern garantissant une instance unique',
                'files': singleton_files,
                'benefits': ['Contrôle d\'instance unique', 'Accès global'],
                'notes': 'Attention aux tests unitaires'
            })
        
        # Détection du pattern Factory
        factory_files = self._detect_factory_pattern(source_dir)
        if factory_files:
            patterns.append({
                'name': 'Factory',
                'description': 'Pattern de création d\'objets',
                'files': factory_files,
                'benefits': ['Flexibilité de création', 'Séparation des responsabilités'],
                'notes': 'Facilite l\'extension et la maintenance'
            })
        
        return patterns
    
    def _detect_singleton_pattern(self, source_dir: str) -> List[str]:
        """Détecte le pattern Singleton"""
        singleton_files = []
        
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                if file.endswith('.cls'):
                    file_path = os.path.join(root, file)
                    
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Recherche des indicateurs du pattern Singleton
                        if ('private static' in content and 
                            'getInstance' in content and
                            'private constructor' in content.lower()):
                            singleton_files.append(os.path.relpath(file_path, source_dir))
                    
                    except Exception:
                        continue
        
        return singleton_files
    
    def _detect_factory_pattern(self, source_dir: str) -> List[str]:
        """Détecte le pattern Factory"""
        factory_files = []
        
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                if file.endswith('.cls'):
                    file_path = os.path.join(root, file)
                    
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Recherche des indicateurs du pattern Factory
                        if (('Factory' in file or 'Builder' in file) and
                            'create' in content.lower()):
                            factory_files.append(os.path.relpath(file_path, source_dir))
                    
                    except Exception:
                        continue
        
        return factory_files
    
    def _generate_api_overview(self, api_docs: Dict[str, Any]) -> str:
        """Génère un aperçu de l'API"""
        overview = f"""
# Aperçu de l'API

## Services Web
- REST Services: {len([ws for ws in api_docs['webservices'] if ws['type'] == 'REST'])}
- SOAP Services: {len([ws for ws in api_docs['webservices'] if ws['type'] == 'SOAP'])}

## Classes Globales
- Total: {len(api_docs['global_classes'])}

## Interfaces
- Total: {len(api_docs['interfaces'])}

## Notes
- Documentation générée automatiquement par ApexGuru
- Dernière mise à jour: {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
        return overview
    
    def _generate_usage_examples(self, class_info: Dict[str, Any], content: str) -> str:
        """Génère des exemples d'utilisation"""
        examples = f"""
```apex
// Exemple d'utilisation de la classe {class_info['name']}
{class_info['name']} instance = new {class_info['name']}();

// Utilisation des méthodes principales
"""
        
        for method in class_info['methods'][:3]:  # 3 premières méthodes
            if method['return_type'] == 'void':
                examples += f"instance.{method['name']}();\n"
            else:
                examples += f"{method['return_type']} result = instance.{method['name']}();\n"
        
        examples += "```"
        return examples
    
    def _generate_best_practices_notes(self, class_info: Dict[str, Any], content: str) -> str:
        """Génère des notes sur les bonnes pratiques"""
        notes = []
        
        # Vérification du partage
        if 'with sharing' not in content:
            notes.append("- Considérer l'ajout de 'with sharing' pour la sécurité")
        
        # Vérification des tests
        if not any('@isTest' in content.lower() or 'test' in method['name'].lower() 
                  for method in class_info['methods']):
            notes.append("- Implémenter des tests unitaires pour cette classe")
        
        # Vérification de la documentation
        if '/**' not in content:
            notes.append("- Ajouter des commentaires JavaDoc pour la documentation")
        
        return '\n'.join(notes) if notes else "- Bonnes pratiques généralement respectées"
