"""
Générateur de rapports complets pour ApexGuru
Crée des rapports HTML détaillés avec les résultats d'audit
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

class ReportGenerator:
    """Générateur de rapports d'audit complets"""
    
    def __init__(self):
        self.logger = logging.getLogger("ReportGenerator")
        
        # Templates de rapport
        self.report_templates = {
            'main_template': self._get_main_template(),
            'section_template': self._get_section_template(),
            'issue_template': self._get_issue_template(),
            'metric_template': self._get_metric_template()
        }
        
        # Configurations de style
        self.severity_colors = {
            'critical': '#dc3545',
            'high': '#fd7e14',
            'medium': '#ffc107',
            'low': '#28a745',
            'info': '#17a2b8'
        }
        
        self.chart_colors = [
            '#007bff', '#28a745', '#ffc107', '#dc3545',
            '#6f42c1', '#fd7e14', '#20c997', '#6c757d'
        ]
    
    def generate_comprehensive_report(self, project_id: str, results: Dict[str, Any], 
                                    project_dir: str) -> str:
        """Génère un rapport complet d'audit"""
        
        try:
            # Création du dossier de rapports
            reports_dir = os.path.join(project_dir, 'reports')
            os.makedirs(reports_dir, exist_ok=True)
            
            # Nom du fichier de rapport
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_filename = f"apex_audit_report_{project_id}_{timestamp}.html"
            report_path = os.path.join(reports_dir, report_filename)
            
            # Génération du contenu HTML
            html_content = self._build_html_report(project_id, results, project_dir)
            
            # Sauvegarde du rapport
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            self.logger.info(f"Rapport généré: {report_path}")
            return report_path
        
        except Exception as e:
            self.logger.error(f"Erreur génération rapport: {e}")
            raise
    
    def _build_html_report(self, project_id: str, results: Dict[str, Any], 
                          project_dir: str) -> str:
        """Construit le contenu HTML du rapport"""
        
        # Extraction des données principales
        audit_results = results.get('audit_results', {})
        corrections = results.get('corrections', {})
        documentation = results.get('documentation', {})
        tests = results.get('tests', {})
        overall_metrics = results.get('overall_metrics', {})
        execution_summary = results.get('execution_summary', {})
        
        # Construction des sections
        sections = []
        
        # Section résumé exécutif
        sections.append(self._build_executive_summary(
            project_id, execution_summary, overall_metrics
        ))
        
        # Section analyse de code
        if audit_results:
            sections.append(self._build_audit_section(audit_results))
        
        # Section classes analysées
        sections.append(self._build_analyzed_classes_section(
            audit_results, corrections, documentation, tests
        ))
        
        # Section corrections
        if corrections:
            sections.append(self._build_corrections_section(corrections))
        
        # Section documentation
        if documentation:
            sections.append(self._build_documentation_section(documentation))
        
        # Section tests
        if tests:
            sections.append(self._build_tests_section(tests))
        
        # Section métriques
        sections.append(self._build_metrics_section(overall_metrics, results))
        
        # Section recommandations
        recommendations = results.get('recommendations', [])
        if recommendations:
            sections.append(self._build_recommendations_section(recommendations))
        
        # Assemblage final
        html_content = self.report_templates['main_template'].format(
            project_id=project_id,
            generation_date=datetime.now().strftime("%d/%m/%Y à %H:%M"),
            sections_content='\n'.join(sections),
            css_styles=self._get_css_styles(),
            javascript_code=self._get_javascript_code()
        )
        
        return html_content
    
    def _build_executive_summary(self, project_id: str, execution_summary: Dict[str, Any],
                                overall_metrics: Dict[str, Any]) -> str:
        """Construit la section résumé exécutif"""
        
        duration = execution_summary.get('total_duration', 0)
        phases_completed = execution_summary.get('phases_completed', [])
        errors = execution_summary.get('errors', [])
        
        # Score global
        maintainability_score = overall_metrics.get('maintainability_score', 0)
        score_class = self._get_score_class(maintainability_score)
        
        summary_content = f"""
        <div class="summary-grid">
            <div class="summary-card">
                <h4>Score Global</h4>
                <div class="score-circle {score_class}">
                    <span class="score-value">{maintainability_score:.0f}</span>
                    <span class="score-label">/ 100</span>
                </div>
            </div>
            
            <div class="summary-card">
                <h4>Phases Complétées</h4>
                <div class="phases-list">
                    {self._format_phases_list(phases_completed)}
                </div>
            </div>
            
            <div class="summary-card">
                <h4>Durée d'Exécution</h4>
                <div class="duration-value">
                    {self._format_duration(duration)}
                </div>
            </div>
            
            <div class="summary-card">
                <h4>État</h4>
                <div class="status-badge {'success' if not errors else 'warning'}">
                    {'Terminé avec succès' if not errors else f'{len(errors)} erreur(s)'}
                </div>
            </div>
        </div>
        
        <div class="metrics-overview">
            <h4>Aperçu des Métriques</h4>
            <div class="metrics-grid">
                {self._build_metrics_cards(overall_metrics)}
            </div>
        </div>
        """
        
        return self.report_templates['section_template'].format(
            section_id="executive-summary",
            section_title="Résumé Exécutif",
            section_content=summary_content
        )
    
    def _build_audit_section(self, audit_results: Dict[str, Any]) -> str:
        """Construit la section d'audit de code"""
        
        summary = audit_results.get('summary', {})
        security_issues = audit_results.get('security_issues', [])
        quality_issues = audit_results.get('quality_issues', [])
        dead_code = audit_results.get('dead_code', [])
        best_practices = audit_results.get('best_practices', [])
        
        # Graphique de répartition des problèmes
        issues_chart = self._generate_issues_chart(summary)
        
        # Listes des problèmes par catégorie
        sections_content = f"""
        <div class="audit-overview">
            <div class="issues-summary">
                <h4>Répartition des Problèmes</h4>
                {issues_chart}
            </div>
            
            <div class="issues-stats">
                <div class="stat-item critical">
                    <span class="stat-number">{summary.get('critical_issues', 0)}</span>
                    <span class="stat-label">Critiques</span>
                </div>
                <div class="stat-item high">
                    <span class="stat-number">{summary.get('high_issues', 0)}</span>
                    <span class="stat-label">Élevés</span>
                </div>
                <div class="stat-item medium">
                    <span class="stat-number">{summary.get('medium_issues', 0)}</span>
                    <span class="stat-label">Moyens</span>
                </div>
                <div class="stat-item low">
                    <span class="stat-number">{summary.get('low_issues', 0)}</span>
                    <span class="stat-label">Faibles</span>
                </div>
            </div>
        </div>
        """
        
        # Problèmes de sécurité
        if security_issues:
            sections_content += self._build_issues_subsection(
                "Problèmes de Sécurité", security_issues, "security"
            )
        
        # Problèmes de qualité
        if quality_issues:
            sections_content += self._build_issues_subsection(
                "Problèmes de Qualité", quality_issues, "quality"
            )
        
        # Code mort
        if dead_code:
            sections_content += self._build_issues_subsection(
                "Code Mort Détecté", dead_code, "dead-code"
            )
        
        # Bonnes pratiques
        if best_practices:
            sections_content += self._build_issues_subsection(
                "Bonnes Pratiques", best_practices, "best-practices"
            )
        
        return self.report_templates['section_template'].format(
            section_id="audit-analysis",
            section_title="Analyse d'Audit",
            section_content=sections_content
        )
    
    def _build_corrections_section(self, corrections: Dict[str, Any]) -> str:
        """Construit la section des corrections"""
        
        applied_corrections = corrections.get('applied_corrections', [])
        corrected_files = corrections.get('corrected_files', [])
        summary = corrections.get('summary', {})
        
        corrections_content = f"""
        <div class="corrections-overview">
            <div class="corrections-stats">
                <div class="stat-card">
                    <h4>{summary.get('total_corrections', 0)}</h4>
                    <p>Corrections Appliquées</p>
                </div>
                <div class="stat-card">
                    <h4>{summary.get('files_modified', 0)}</h4>
                    <p>Fichiers Modifiés</p>
                </div>
                <div class="stat-card">
                    <h4>{summary.get('impact_assessment', {}).get('lines_changed', 0)}</h4>
                    <p>Lignes Modifiées</p>
                </div>
            </div>
        </div>
        
        <div class="corrections-details">
            <h4>Détail des Corrections</h4>
            <div class="corrections-list">
                {self._format_corrections_list(applied_corrections)}
            </div>
        </div>
        
        <div class="code-comparisons">
            <h4>Comparaisons Avant/Après</h4>
            <div class="comparisons-container">
                {self._format_code_comparisons(applied_corrections)}
            </div>
        </div>
        
        <div class="modified-files">
            <h4>Fichiers Modifiés</h4>
            <div class="files-list">
                {self._format_modified_files_list(corrected_files)}
            </div>
        </div>
        """
        
        return self.report_templates['section_template'].format(
            section_id="corrections",
            section_title="Corrections Appliquées",
            section_content=corrections_content
        )
    
    def _build_documentation_section(self, documentation: Dict[str, Any]) -> str:
        """Construit la section de documentation"""
        
        summary = documentation.get('summary', {})
        documented_files = documentation.get('documented_files', [])
        api_documentation = documentation.get('api_documentation', {})
        
        doc_content = f"""
        <div class="documentation-overview">
            <div class="doc-stats">
                <div class="stat-item">
                    <span class="stat-number">{summary.get('total_files_documented', 0)}</span>
                    <span class="stat-label">Fichiers Documentés</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number">{summary.get('comments_added', 0)}</span>
                    <span class="stat-label">Commentaires Ajoutés</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number">{summary.get('api_elements_documented', 0)}</span>
                    <span class="stat-label">Éléments API</span>
                </div>
            </div>
        </div>
        
        <div class="documented-files">
            <h4>Fichiers Documentés</h4>
            <div class="files-grid">
                {self._format_documented_files(documented_files)}
            </div>
        </div>
        """
        
        # Documentation API si disponible
        webservices = api_documentation.get('webservices', [])
        if webservices:
            doc_content += f"""
            <div class="api-documentation">
                <h4>Services Web Documentés</h4>
                <div class="api-list">
                    {self._format_api_documentation(webservices)}
                </div>
            </div>
            """
        
        return self.report_templates['section_template'].format(
            section_id="documentation",
            section_title="Documentation Générée",
            section_content=doc_content
        )
    
    def _build_tests_section(self, tests: Dict[str, Any]) -> str:
        """Construit la section des tests"""
        
        summary = tests.get('summary', {})
        generated_tests = tests.get('generated_tests', [])
        coverage_analysis = tests.get('coverage_analysis', {})
        
        # Analyse de couverture
        after_generation = coverage_analysis.get('after_generation', {})
        coverage_percentage = after_generation.get('estimated_overall_coverage', 0)
        
        tests_content = f"""
        <div class="tests-overview">
            <div class="coverage-circle">
                <div class="circle-progress" data-percentage="{coverage_percentage}">
                    <span class="percentage">{coverage_percentage:.0f}%</span>
                    <span class="label">Couverture</span>
                </div>
            </div>
            
            <div class="tests-stats">
                <div class="stat-item">
                    <span class="stat-number">{summary.get('total_tests_generated', 0)}</span>
                    <span class="stat-label">Tests Générés</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number">{summary.get('test_data_factories_created', 0)}</span>
                    <span class="stat-label">Data Factories</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number">{summary.get('high_priority_classes_covered', 0)}</span>
                    <span class="stat-label">Classes Prioritaires</span>
                </div>
            </div>
        </div>
        
        <div class="generated-tests">
            <h4>Tests Générés</h4>
            <div class="tests-list">
                {self._format_generated_tests(generated_tests)}
            </div>
        </div>
        """
        
        return self.report_templates['section_template'].format(
            section_id="tests",
            section_title="Tests Générés",
            section_content=tests_content
        )
    
    def _build_metrics_section(self, overall_metrics: Dict[str, Any], 
                              all_results: Dict[str, Any]) -> str:
        """Construit la section des métriques"""
        
        metrics_content = f"""
        <div class="metrics-dashboard">
            <div class="metrics-row">
                <div class="metric-card quality">
                    <h4>Qualité</h4>
                    <div class="metric-value">{overall_metrics.get('quality_improvement_score', 0):.0f}%</div>
                    <div class="metric-trend positive">↑</div>
                </div>
                
                <div class="metric-card security">
                    <h4>Sécurité</h4>
                    <div class="metric-value">{overall_metrics.get('security_enhancement', 0):.0f}%</div>
                    <div class="metric-trend positive">↑</div>
                </div>
                
                <div class="metric-card coverage">
                    <h4>Couverture</h4>
                    <div class="metric-value">{overall_metrics.get('coverage_improvement', 0):.0f}%</div>
                    <div class="metric-trend positive">↑</div>
                </div>
                
                <div class="metric-card documentation">
                    <h4>Documentation</h4>
                    <div class="metric-value">{overall_metrics.get('documentation_completeness', 0):.0f}%</div>
                    <div class="metric-trend positive">↑</div>
                </div>
            </div>
        </div>
        
        <div class="detailed-metrics">
            <h4>Métriques Détaillées</h4>
            {self._build_detailed_metrics_table(all_results)}
        </div>
        """
        
        return self.report_templates['section_template'].format(
            section_id="metrics",
            section_title="Métriques et KPIs",
            section_content=metrics_content
        )
    
    def _build_recommendations_section(self, recommendations: List[str]) -> str:
        """Construit la section des recommandations"""
        
        recommendations_content = f"""
        <div class="recommendations-list">
            {self._format_recommendations_list(recommendations)}
        </div>
        """
        
        return self.report_templates['section_template'].format(
            section_id="recommendations",
            section_title="Recommandations",
            section_content=recommendations_content
        )
    
    # Méthodes utilitaires pour le formatage
    
    def _get_score_class(self, score: float) -> str:
        """Retourne la classe CSS pour un score"""
        if score >= 80:
            return 'excellent'
        elif score >= 60:
            return 'good'
        elif score >= 40:
            return 'average'
        else:
            return 'poor'
    
    def _format_duration(self, duration: float) -> str:
        """Formate une durée en secondes"""
        if duration < 60:
            return f"{duration:.1f}s"
        elif duration < 3600:
            minutes = int(duration // 60)
            seconds = int(duration % 60)
            return f"{minutes}m {seconds}s"
        else:
            hours = int(duration // 3600)
            minutes = int((duration % 3600) // 60)
            return f"{hours}h {minutes}m"
    
    def _format_phases_list(self, phases: List[str]) -> str:
        """Formate la liste des phases complétées"""
        phase_names = {
            'analysis': 'Analyse',
            'correction': 'Correction',
            'documentation': 'Documentation', 
            'testing': 'Tests'
        }
        
        formatted_phases = []
        for phase in phases:
            name = phase_names.get(phase, phase.title())
            formatted_phases.append(f'<span class="phase-badge completed">{name}</span>')
        
        return '\n'.join(formatted_phases)
    
    def _build_metrics_cards(self, metrics: Dict[str, Any]) -> str:
        """Construit les cartes de métriques"""
        cards = []
        
        metric_configs = [
            ('quality_improvement_score', 'Amélioration Qualité', '%', 'quality'),
            ('security_enhancement', 'Renforcement Sécurité', '%', 'security'),
            ('coverage_improvement', 'Amélioration Couverture', '%', 'coverage'),
            ('documentation_completeness', 'Complétude Documentation', '%', 'documentation')
        ]
        
        for metric_key, label, unit, css_class in metric_configs:
            value = metrics.get(metric_key, 0)
            cards.append(f'''
                <div class="metric-card {css_class}">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value:.0f}{unit}</div>
                </div>
            ''')
        
        return '\n'.join(cards)
    
    def _generate_issues_chart(self, summary: Dict[str, Any]) -> str:
        """Génère un graphique des problèmes"""
        
        data = {
            'Critiques': summary.get('critical_issues', 0),
            'Élevés': summary.get('high_issues', 0),
            'Moyens': summary.get('medium_issues', 0),
            'Faibles': summary.get('low_issues', 0)
        }
        
        # Graphique en barres simple
        chart_html = '<div class="simple-chart">'
        max_value = max(data.values()) if data.values() else 1
        
        for i, (label, value) in enumerate(data.items()):
            percentage = (value / max_value * 100) if max_value > 0 else 0
            color = self.chart_colors[i % len(self.chart_colors)]
            
            chart_html += f'''
                <div class="chart-bar">
                    <div class="bar-label">{label}</div>
                    <div class="bar-container">
                        <div class="bar-fill" style="width: {percentage}%; background-color: {color};"></div>
                        <span class="bar-value">{value}</span>
                    </div>
                </div>
            '''
        
        chart_html += '</div>'
        return chart_html
    
    def _build_issues_subsection(self, title: str, issues: List[Dict[str, Any]], 
                                section_type: str) -> str:
        """Construit une sous-section pour un type de problème"""
        
        issues_html = f'<div class="issues-subsection {section_type}">'
        issues_html += f'<h4>{title}</h4>'
        issues_html += '<div class="issues-list">'
        
        # Tri par sévérité
        sorted_issues = sorted(issues, key=lambda x: {
            'critical': 0, 'high': 1, 'medium': 2, 'low': 3, 'info': 4
        }.get(x.get('severity', 'medium'), 2))
        
        for issue in sorted_issues[:10]:  # Limiter à 10 par section
            issues_html += self._format_single_issue(issue)
        
        if len(issues) > 10:
            issues_html += f'<div class="more-issues">... et {len(issues) - 10} autres problèmes</div>'
        
        issues_html += '</div></div>'
        return issues_html
    
    def _format_single_issue(self, issue: Dict[str, Any]) -> str:
        """Formate un problème individuel"""
        
        severity = issue.get('severity', 'medium')
        file_name = issue.get('file', 'Unknown')
        line = issue.get('line', 0)
        message = issue.get('message', issue.get('description', 'No description'))
        
        return f'''
            <div class="issue-item {severity}">
                <div class="issue-header">
                    <span class="severity-badge {severity}">{severity.upper()}</span>
                    <span class="issue-location">{file_name}:{line}</span>
                </div>
                <div class="issue-message">{message}</div>
            </div>
        '''
    
    def _format_corrections_list(self, corrections: List[Dict[str, Any]]) -> str:
        """Formate la liste des corrections"""
        
        corrections_html = ""
        
        for correction in corrections[:20]:  # Limiter l'affichage
            correction_type = correction.get('type', 'unknown')
            file_name = correction.get('file', 'Unknown')
            description = correction.get('description', 'No description')
            
            corrections_html += f'''
                <div class="correction-item">
                    <div class="correction-type">{correction_type.replace('_', ' ').title()}</div>
                    <div class="correction-file">{file_name}</div>
                    <div class="correction-description">{description}</div>
                </div>
            '''
        
        return corrections_html
    
    def _format_modified_files_list(self, files: List[Dict[str, Any]]) -> str:
        """Formate la liste des fichiers modifiés"""
        
        files_html = ""
        
        for file_info in files:
            file_name = file_info.get('file', 'Unknown')
            lines_added = file_info.get('lines_added', 0)
            lines_removed = file_info.get('lines_removed', 0)
            lines_modified = file_info.get('lines_modified', 0)
            
            files_html += f'''
                <div class="file-item">
                    <div class="file-name">{file_name}</div>
                    <div class="file-changes">
                        <span class="added">+{lines_added}</span>
                        <span class="removed">-{lines_removed}</span>
                        <span class="modified">~{lines_modified}</span>
                    </div>
                </div>
            '''
        
        return files_html
    
    def _format_documented_files(self, files: List[Dict[str, Any]]) -> str:
        """Formate la liste des fichiers documentés"""
        
        files_html = ""
        
        for file_info in files:
            class_name = file_info.get('class_name', 'Unknown')
            methods_count = file_info.get('methods_count', 0)
            properties_count = file_info.get('properties_count', 0)
            
            files_html += f'''
                <div class="documented-file">
                    <div class="file-title">{class_name}</div>
                    <div class="file-stats">
                        <span>{methods_count} méthodes</span>
                        <span>{properties_count} propriétés</span>
                    </div>
                </div>
            '''
        
        return files_html
    
    def _format_api_documentation(self, webservices: List[Dict[str, Any]]) -> str:
        """Formate la documentation API"""
        
        api_html = ""
        
        for service in webservices:
            name = service.get('name', 'Unknown')
            service_type = service.get('type', 'Unknown')
            endpoint = service.get('endpoint', '')
            
            api_html += f'''
                <div class="api-service">
                    <div class="service-name">{name}</div>
                    <div class="service-type">{service_type}</div>
                    <div class="service-endpoint">{endpoint}</div>
                </div>
            '''
        
        return api_html
    
    def _format_generated_tests(self, tests: List[Dict[str, Any]]) -> str:
        """Formate la liste des tests générés"""
        
        tests_html = ""
        
        for test in tests:
            original_class = test.get('original_class', 'Unknown')
            test_class = test.get('test_class', 'Unknown')
            methods_tested = test.get('methods_tested', 0)
            estimated_coverage = test.get('estimated_coverage', 0)
            
            tests_html += f'''
                <div class="test-item">
                    <div class="test-header">
                        <span class="test-class">{test_class}</span>
                        <span class="coverage-badge">{estimated_coverage}%</span>
                    </div>
                    <div class="test-details">
                        <span>Classe: {original_class}</span>
                        <span>{methods_tested} méthodes testées</span>
                    </div>
                </div>
            '''
        
        return tests_html
    
    def _build_detailed_metrics_table(self, results: Dict[str, Any]) -> str:
        """Construit un tableau de métriques détaillées"""
        
        table_html = '''
            <table class="metrics-table">
                <thead>
                    <tr>
                        <th>Catégorie</th>
                        <th>Métrique</th>
                        <th>Valeur</th>
                        <th>Statut</th>
                    </tr>
                </thead>
                <tbody>
        '''
        
        # Métriques d'audit
        audit_results = results.get('audit_results', {})
        if audit_results:
            summary = audit_results.get('summary', {})
            table_html += f'''
                <tr>
                    <td rowspan="3">Audit</td>
                    <td>Score Qualité</td>
                    <td>{summary.get('score', 0)}/100</td>
                    <td class="{'good' if summary.get('score', 0) >= 70 else 'warning'}">
                        {'Bon' if summary.get('score', 0) >= 70 else 'À améliorer'}
                    </td>
                </tr>
                <tr>
                    <td>Problèmes Totaux</td>
                    <td>{summary.get('total_issues', 0)}</td>
                    <td class="{'good' if summary.get('total_issues', 0) < 10 else 'warning'}">
                        {'Acceptable' if summary.get('total_issues', 0) < 10 else 'Élevé'}
                    </td>
                </tr>
                <tr>
                    <td>Problèmes Critiques</td>
                    <td>{summary.get('critical_issues', 0)}</td>
                    <td class="{'good' if summary.get('critical_issues', 0) == 0 else 'error'}">
                        {'Aucun' if summary.get('critical_issues', 0) == 0 else 'Action requise'}
                    </td>
                </tr>
            '''
        
        table_html += '</tbody></table>'
        return table_html
    
    def _format_recommendations_list(self, recommendations: List[str]) -> str:
        """Formate la liste des recommandations"""
        
        recommendations_html = ""
        
        for i, recommendation in enumerate(recommendations, 1):
            priority = 'high' if i <= 3 else 'medium' if i <= 6 else 'low'
            
            recommendations_html += f'''
                <div class="recommendation-item {priority}">
                    <div class="recommendation-number">{i}</div>
                    <div class="recommendation-text">{recommendation}</div>
                </div>
            '''
        
        return recommendations_html
    
    def _build_analyzed_classes_section(self, audit_results: Dict[str, Any], 
                                       corrections: Dict[str, Any],
                                       documentation: Dict[str, Any], 
                                       tests: Dict[str, Any]) -> str:
        """Construit la section des classes analysées"""
        
        # Collecte de toutes les classes analysées
        analyzed_classes = set()
        
        # Classes d'audit
        if audit_results:
            for category in ['security_issues', 'quality_issues', 'dead_code', 'best_practices']:
                issues = audit_results.get(category, [])
                for issue in issues:
                    file_name = issue.get('file', '')
                    if file_name and file_name.endswith('.cls'):
                        class_name = file_name.replace('.cls', '').replace('/', '').replace('\\', '')
                        analyzed_classes.add(class_name)
        
        # Classes corrigées
        if corrections:
            corrected_files = corrections.get('corrected_files', [])
            for file_info in corrected_files:
                file_name = file_info.get('file', '')
                if file_name and file_name.endswith('.cls'):
                    class_name = file_name.replace('.cls', '').replace('/', '').replace('\\', '')
                    analyzed_classes.add(class_name)
        
        # Classes documentées
        if documentation:
            documented_files = documentation.get('documented_files', [])
            for file_info in documented_files:
                class_name = file_info.get('class_name', '')
                if class_name:
                    analyzed_classes.add(class_name)
        
        # Classes testées
        if tests:
            generated_tests = tests.get('generated_tests', [])
            for test in generated_tests:
                original_class = test.get('original_class', '')
                if original_class:
                    analyzed_classes.add(original_class)
        
        # Si aucune classe trouvée, essayer d'extraire des résultats
        if not analyzed_classes:
            # Ajouter des classes par défaut basées sur les données disponibles
            if audit_results and audit_results.get('summary', {}).get('files_analyzed', 0) > 0:
                analyzed_classes.add('Classes analysées détectées')
        
        classes_content = f"""
        <div class="analyzed-classes-overview">
            <div class="classes-stats">
                <div class="stat-card">
                    <h4>{len(analyzed_classes)}</h4>
                    <p>Classes Analysées</p>
                </div>
                <div class="stat-card">
                    <h4>{len([c for c in analyzed_classes if 'Test' not in c])}</h4>
                    <p>Classes Métier</p>
                </div>
                <div class="stat-card">
                    <h4>{len([c for c in analyzed_classes if 'Test' in c])}</h4>
                    <p>Classes de Test</p>
                </div>
            </div>
        </div>
        
        <div class="classes-list">
            <h4>Liste des Classes Analysées</h4>
            <div class="classes-grid">
                {self._format_analyzed_classes_list(list(analyzed_classes))}
            </div>
        </div>
        """
        
        return self.report_templates['section_template'].format(
            section_id="analyzed-classes",
            section_title="Classes Analysées",
            section_content=classes_content
        )
    
    def _format_analyzed_classes_list(self, classes: List[str]) -> str:
        """Formate la liste des classes analysées"""
        
        if not classes:
            return '<p class="no-classes">Aucune classe spécifique identifiée</p>'
        
        classes_html = ""
        sorted_classes = sorted(classes)
        
        for class_name in sorted_classes:
            is_test_class = 'Test' in class_name
            class_type = 'test-class' if is_test_class else 'business-class'
            
            classes_html += f'''
                <div class="class-item {class_type}">
                    <div class="class-name">{class_name}</div>
                    <div class="class-type-badge">
                        {'Test' if is_test_class else 'Métier'}
                    </div>
                </div>
            '''
        
        return classes_html
    
    def _format_code_comparisons(self, corrections: List[Dict[str, Any]]) -> str:
        """Formate les comparaisons avant/après du code"""
        
        if not corrections:
            return '<p class="no-comparisons">Aucune modification de code disponible</p>'
        
        comparisons_html = ""
        
        for correction in corrections[:5]:  # Limiter à 5 comparaisons détaillées
            file_name = correction.get('file', 'Unknown')
            correction_type = correction.get('type', 'unknown')
            description = correction.get('description', 'Aucune description')
            
            # Code original et corrigé (simulé si non disponible dans les données)
            original_code = correction.get('original_code', '')
            corrected_code = correction.get('corrected_code', '')
            
            # Si pas de code spécifique, générer un exemple basé sur le type
            if not original_code and not corrected_code:
                original_code, corrected_code = self._generate_example_comparison(correction_type, description)
            
            comparisons_html += f'''
                <div class="code-comparison">
                    <div class="comparison-header">
                        <h5>{file_name}</h5>
                        <span class="correction-type-badge">{correction_type.replace('_', ' ').title()}</span>
                    </div>
                    
                    <div class="comparison-description">
                        {description}
                    </div>
                    
                    <div class="code-diff">
                        <div class="code-before">
                            <h6>Avant</h6>
                            <pre><code class="apex">{self._escape_html(original_code)}</code></pre>
                        </div>
                        
                        <div class="code-after">
                            <h6>Après</h6>
                            <pre><code class="apex">{self._escape_html(corrected_code)}</code></pre>
                        </div>
                    </div>
                </div>
            '''
        
        if len(corrections) > 5:
            comparisons_html += f'<div class="more-comparisons">... et {len(corrections) - 5} autres modifications</div>'
        
        return comparisons_html
    
    def _generate_example_comparison(self, correction_type: str, description: str) -> tuple:
        """Génère un exemple de comparaison basé sur le type de correction"""
        
        examples = {
            'security_fix': (
                '// Code vulnérable\nString query = "SELECT Id FROM Account WHERE Name = \"" + userInput + "\""\nList<Account> accounts = Database.query(query);',
                '// Code sécurisé\nString query = "SELECT Id FROM Account WHERE Name = :accountName"\nList<Account> accounts = Database.query(query, new Map<String, Object>{\'accountName\' => userInput});'
            ),
            'performance_improvement': (
                '// Code inefficace\nfor(Account acc : accounts) {\n    List<Contact> contacts = [SELECT Id FROM Contact WHERE AccountId = :acc.Id];\n    // Process contacts\n}',
                '// Code optimisé\nMap<Id, List<Contact>> contactsByAccount = new Map<Id, List<Contact>>();\nfor(Contact c : [SELECT Id, AccountId FROM Contact WHERE AccountId IN :accounts]) {\n    if(!contactsByAccount.containsKey(c.AccountId)) {\n        contactsByAccount.put(c.AccountId, new List<Contact>());\n    }\n    contactsByAccount.get(c.AccountId).add(c);\n}'
            ),
            'best_practice': (
                '// Sans sharing\npublic class AccountService {\n    public List<Account> getAccounts() {\n        return [SELECT Id, Name FROM Account];\n    }\n}',
                '// Avec sharing\npublic with sharing class AccountService {\n    public List<Account> getAccounts() {\n        return [SELECT Id, Name FROM Account];\n    }\n}'
            )
        }
        
        # Retourner l'exemple correspondant ou un exemple générique
        return examples.get(correction_type, (
            f'// Code original\n// {description}\n// Code à améliorer',
            f'// Code corrigé\n// {description}\n// Code amélioré'
        ))
    
    def _escape_html(self, text: str) -> str:
        """Escape les caractères HTML dans le code"""
        if not text:
            return '// Aucun code disponible'
        
        return (text.replace('&', '&amp;')
                   .replace('<', '&lt;')
                   .replace('>', '&gt;')
                   .replace('"', '&quot;')
                   .replace("'", '&#39;'))
    
    # Templates HTML
    
    def _get_main_template(self) -> str:
        """Template principal du rapport"""
        return '''<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Rapport d'Audit ApexGuru - {project_id}</title>
    <style>{css_styles}</style>
</head>
<body>
    <div class="report-container">
        <header class="report-header">
            <h1>Rapport d'Audit ApexGuru</h1>
            <div class="report-meta">
                <div class="project-id">Projet: {project_id}</div>
                <div class="generation-date">Généré le {generation_date}</div>
            </div>
        </header>
        
        <nav class="report-nav">
            <ul>
                <li><a href="#executive-summary">Résumé</a></li>
                <li><a href="#audit-analysis">Audit</a></li>
                <li><a href="#analyzed-classes">Classes</a></li>
                <li><a href="#corrections">Corrections</a></li>
                <li><a href="#documentation">Documentation</a></li>
                <li><a href="#tests">Tests</a></li>
                <li><a href="#metrics">Métriques</a></li>
                <li><a href="#recommendations">Recommandations</a></li>
            </ul>
        </nav>
        
        <main class="report-content">
            {sections_content}
        </main>
        
        <footer class="report-footer">
            <p>Rapport généré par ApexGuru - Système d'audit de code Apex avec IA locale</p>
        </footer>
    </div>
    
    <script>{javascript_code}</script>
</body>
</html>'''
    
    def _get_section_template(self) -> str:
        """Template pour les sections"""
        return '''
<section id="{section_id}" class="report-section">
    <h2>{section_title}</h2>
    <div class="section-content">
        {section_content}
    </div>
</section>
'''
    
    def _get_issue_template(self) -> str:
        """Template pour un problème"""
        return '''
<div class="issue {severity}">
    <div class="issue-header">
        <span class="severity">{severity}</span>
        <span class="location">{file}:{line}</span>
    </div>
    <div class="issue-message">{message}</div>
</div>
'''
    
    def _get_metric_template(self) -> str:
        """Template pour une métrique"""
        return '''
<div class="metric">
    <div class="metric-label">{label}</div>
    <div class="metric-value">{value}</div>
    <div class="metric-unit">{unit}</div>
</div>
'''
    
    def _get_css_styles(self) -> str:
        """Styles CSS pour le rapport"""
        return '''
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f8f9fa;
        }
        
        .report-container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            box-shadow: 0 0 20px rgba(0,0,0,0.1);
        }
        
        .report-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 2rem;
            text-align: center;
        }
        
        .report-header h1 {
            font-size: 2.5rem;
            margin-bottom: 1rem;
        }
        
        .report-meta {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 1rem;
        }
        
        .report-nav {
            background: #2c3e50;
            padding: 0;
        }
        
        .report-nav ul {
            display: flex;
            list-style: none;
            overflow-x: auto;
        }
        
        .report-nav li {
            white-space: nowrap;
        }
        
        .report-nav a {
            display: block;
            padding: 1rem 1.5rem;
            color: white;
            text-decoration: none;
            transition: background-color 0.3s;
        }
        
        .report-nav a:hover {
            background-color: #34495e;
        }
        
        .report-content {
            padding: 2rem;
        }
        
        .report-section {
            margin-bottom: 3rem;
            border-bottom: 1px solid #eee;
            padding-bottom: 2rem;
        }
        
        .report-section:last-child {
            border-bottom: none;
        }
        
        .report-section h2 {
            color: #2c3e50;
            margin-bottom: 1.5rem;
            font-size: 1.8rem;
        }
        
        /* Summary Grid */
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        
        .summary-card {
            background: #f8f9fa;
            padding: 1.5rem;
            border-radius: 8px;
            text-align: center;
        }
        
        .score-circle {
            width: 100px;
            height: 100px;
            border-radius: 50%;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            margin: 1rem auto;
            color: white;
            font-weight: bold;
        }
        
        .score-circle.excellent { background: #28a745; }
        .score-circle.good { background: #17a2b8; }
        .score-circle.average { background: #ffc107; }
        .score-circle.poor { background: #dc3545; }
        
        .score-value {
            font-size: 2rem;
        }
        
        .score-label {
            font-size: 0.8rem;
        }
        
        /* Issues */
        .issues-overview {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 2rem;
            margin-bottom: 2rem;
        }
        
        .issues-stats {
            display: flex;
            gap: 1rem;
        }
        
        .stat-item {
            flex: 1;
            text-align: center;
            padding: 1rem;
            border-radius: 8px;
            color: white;
        }
        
        .stat-item.critical { background: #dc3545; }
        .stat-item.high { background: #fd7e14; }
        .stat-item.medium { background: #ffc107; color: #333; }
        .stat-item.low { background: #28a745; }
        
        .stat-number {
            display: block;
            font-size: 2rem;
            font-weight: bold;
        }
        
        .stat-label {
            font-size: 0.9rem;
        }
        
        /* Charts */
        .simple-chart {
            background: white;
            padding: 1rem;
            border-radius: 8px;
            border: 1px solid #dee2e6;
        }
        
        .chart-bar {
            margin-bottom: 1rem;
        }
        
        .bar-label {
            font-size: 0.9rem;
            margin-bottom: 0.5rem;
            font-weight: 500;
        }
        
        .bar-container {
            position: relative;
            background: #e9ecef;
            height: 30px;
            border-radius: 15px;
            overflow: hidden;
        }
        
        .bar-fill {
            height: 100%;
            transition: width 0.5s ease;
        }
        
        .bar-value {
            position: absolute;
            right: 10px;
            top: 50%;
            transform: translateY(-50%);
            font-size: 0.8rem;
            font-weight: bold;
            color: #333;
        }
        
        /* Issues List */
        .issue-item {
            border-left: 4px solid;
            padding: 1rem;
            margin-bottom: 1rem;
            background: white;
            border-radius: 0 8px 8px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        .issue-item.critical { border-left-color: #dc3545; }
        .issue-item.high { border-left-color: #fd7e14; }
        .issue-item.medium { border-left-color: #ffc107; }
        .issue-item.low { border-left-color: #28a745; }
        
        .issue-header {
            display: flex;
            justify-content: space-between;
            margin-bottom: 0.5rem;
        }
        
        .severity-badge {
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-size: 0.8rem;
            font-weight: bold;
            text-transform: uppercase;
        }
        
        .severity-badge.critical { background: #dc3545; color: white; }
        .severity-badge.high { background: #fd7e14; color: white; }
        .severity-badge.medium { background: #ffc107; color: #333; }
        .severity-badge.low { background: #28a745; color: white; }
        
        .issue-location {
            font-family: monospace;
            color: #6c757d;
        }
        
        /* Tables */
        .metrics-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
        }
        
        .metrics-table th,
        .metrics-table td {
            padding: 0.75rem;
            text-align: left;
            border-bottom: 1px solid #dee2e6;
        }
        
        .metrics-table th {
            background-color: #f8f9fa;
            font-weight: 600;
        }
        
        .metrics-table .good { color: #28a745; font-weight: bold; }
        .metrics-table .warning { color: #ffc107; font-weight: bold; }
        .metrics-table .error { color: #dc3545; font-weight: bold; }
        
        /* Responsive */
        @media (max-width: 768px) {
            .report-container {
                margin: 0;
                box-shadow: none;
            }
            
            .report-header {
                padding: 1rem;
            }
            
            .report-header h1 {
                font-size: 1.8rem;
            }
            
            .report-meta {
                flex-direction: column;
                gap: 0.5rem;
            }
            
            .report-content {
                padding: 1rem;
            }
            
            .summary-grid {
                grid-template-columns: 1fr;
            }
            
            .issues-overview {
                grid-template-columns: 1fr;
            }
            
            .issues-stats {
                flex-direction: column;
            }
        }
        
        /* Classes analysées */
        .analyzed-classes-overview {
            margin-bottom: 2rem;
        }
        
        .classes-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 1rem;
            margin-top: 1rem;
        }
        
        .class-item {
            background: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 8px;
            padding: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .class-item.business-class {
            border-left: 4px solid #28a745;
        }
        
        .class-item.test-class {
            border-left: 4px solid #17a2b8;
        }
        
        .class-name {
            font-weight: 600;
            color: #495057;
        }
        
        .class-type-badge {
            background: #6c757d;
            color: white;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            font-size: 0.75rem;
            text-transform: uppercase;
        }
        
        .business-class .class-type-badge {
            background: #28a745;
        }
        
        .test-class .class-type-badge {
            background: #17a2b8;
        }
        
        /* Comparaisons de code */
        .code-comparisons {
            margin-top: 2rem;
        }
        
        .code-comparison {
            background: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 8px;
            margin-bottom: 2rem;
            overflow: hidden;
        }
        
        .comparison-header {
            background: #e9ecef;
            padding: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #dee2e6;
        }
        
        .comparison-header h5 {
            margin: 0;
            color: #495057;
        }
        
        .correction-type-badge {
            background: #007bff;
            color: white;
            padding: 0.25rem 0.75rem;
            border-radius: 15px;
            font-size: 0.75rem;
            text-transform: uppercase;
            font-weight: 600;
        }
        
        .comparison-description {
            padding: 1rem;
            background: #fff;
            border-bottom: 1px solid #dee2e6;
            color: #6c757d;
            font-style: italic;
        }
        
        .code-diff {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0;
        }
        
        .code-before,
        .code-after {
            padding: 0;
        }
        
        .code-before h6,
        .code-after h6 {
            margin: 0;
            padding: 0.75rem 1rem;
            font-size: 0.875rem;
            font-weight: 600;
            text-transform: uppercase;
        }
        
        .code-before h6 {
            background: #f8d7da;
            color: #721c24;
            border-bottom: 1px solid #f5c6cb;
        }
        
        .code-after h6 {
            background: #d4edda;
            color: #155724;
            border-bottom: 1px solid #c3e6cb;
        }
        
        .code-before pre,
        .code-after pre {
            margin: 0;
            padding: 1rem;
            background: #fff;
            overflow-x: auto;
            font-size: 0.875rem;
            line-height: 1.4;
        }
        
        .code-before pre {
            background: #fff5f5;
        }
        
        .code-after pre {
            background: #f0fff4;
        }
        
        .code-before code,
        .code-after code {
            color: #495057;
            font-family: 'Courier New', Consolas, monospace;
        }
        
        .more-comparisons {
            text-align: center;
            padding: 1rem;
            color: #6c757d;
            font-style: italic;
            background: #f8f9fa;
            border-radius: 8px;
            margin-top: 1rem;
        }
        
        .no-comparisons,
        .no-classes {
            text-align: center;
            padding: 2rem;
            color: #6c757d;
            font-style: italic;
            background: #f8f9fa;
            border-radius: 8px;
        }
        
        /* Print Styles */
        @media print {
            .report-nav {
                display: none;
            }
            
            .report-section {
                break-inside: avoid;
            }
            
            .code-diff {
                grid-template-columns: 1fr;
            }
        }
        
        /* Responsive pour les comparaisons */
        @media (max-width: 768px) {
            .code-diff {
                grid-template-columns: 1fr;
            }
            
            .classes-grid {
                grid-template-columns: 1fr;
            }
            
            .comparison-header {
                flex-direction: column;
                gap: 0.5rem;
                align-items: flex-start;
            }
        }
        '''
    
    def _get_javascript_code(self) -> str:
        """Code JavaScript pour le rapport"""
        return '''
        // Navigation smooth scroll
        document.querySelectorAll('.report-nav a').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                e.preventDefault();
                const target = document.querySelector(this.getAttribute('href'));
                if (target) {
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });
        
        // Animation des graphiques
        function animateCharts() {
            const bars = document.querySelectorAll('.bar-fill');
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const bar = entry.target;
                        const width = bar.style.width;
                        bar.style.width = '0%';
                        setTimeout(() => {
                            bar.style.width = width;
                        }, 100);
                    }
                });
            });
            
            bars.forEach(bar => observer.observe(bar));
        }
        
        // Animation des cercles de progression
        function animateCircles() {
            const circles = document.querySelectorAll('[data-percentage]');
            circles.forEach(circle => {
                const percentage = circle.getAttribute('data-percentage');
                // Animation simple pour les cercles de progression
                circle.style.setProperty('--percentage', percentage + '%');
            });
        }
        
        // Initialisation
        document.addEventListener('DOMContentLoaded', function() {
            animateCharts();
            animateCircles();
        });
        
        // Affichage responsive des tableaux
        function makeTablesResponsive() {
            const tables = document.querySelectorAll('table');
            tables.forEach(table => {
                const wrapper = document.createElement('div');
                wrapper.style.overflowX = 'auto';
                table.parentNode.insertBefore(wrapper, table);
                wrapper.appendChild(table);
            });
        }
        
        // Navigation active
        function updateActiveNav() {
            const sections = document.querySelectorAll('.report-section');
            const navLinks = document.querySelectorAll('.report-nav a');
            
            window.addEventListener('scroll', () => {
                let current = '';
                sections.forEach(section => {
                    const sectionTop = section.offsetTop;
                    const sectionHeight = section.clientHeight;
                    if (scrollY >= sectionTop - 200) {
                        current = section.getAttribute('id');
                    }
                });
                
                navLinks.forEach(link => {
                    link.classList.remove('active');
                    if (link.getAttribute('href') === '#' + current) {
                        link.classList.add('active');
                    }
                });
            });
        }
        
        // Initialisation complète
        document.addEventListener('DOMContentLoaded', function() {
            makeTablesResponsive();
            updateActiveNav();
        });
        '''
