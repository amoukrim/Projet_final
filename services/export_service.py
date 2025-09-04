"""
Service d'export des résultats d'audit en PDF et Excel
"""

import os
import json
from typing import Dict, Any, List
from datetime import datetime
import tempfile

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.chart import BarChart, Reference
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

class ExportService:
    """Service pour l'export des résultats d'audit"""
    
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def export_to_pdf(self, results: Dict[str, Any], session_id: str) -> str:
        """Exporte les résultats en PDF"""
        if not PDF_AVAILABLE:
            raise RuntimeError("ReportLab non disponible pour l'export PDF")
        
        filename = f"audit_report_{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(self.temp_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        styles = getSampleStyleSheet()
        
        # Styles personnalisés
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=12,
            spaceBefore=12,
            textColor=colors.darkblue
        )
        
        story = []
        
        # Titre principal
        story.append(Paragraph("Rapport d'Audit ApexGuru", title_style))
        story.append(Spacer(1, 20))
        
        # Informations générales
        story.append(Paragraph("Informations Générales", heading_style))
        
        general_data = [
            ['ID de Session', session_id],
            ['Date de Génération', datetime.now().strftime('%d/%m/%Y %H:%M:%S')],
            ['Projet', results.get('project_name', 'N/A')],
            ['Nombre de Fichiers', str(len(results.get('files_analyzed', [])))],
            ['Statut', results.get('status', 'N/A')]
        ]
        
        general_table = Table(general_data, colWidths=[2.5*inch, 3*inch])
        general_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightblue),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(general_table)
        story.append(Spacer(1, 20))
        
        # Résumé des problèmes
        if 'audit_results' in results:
            story.append(Paragraph("Résumé des Problèmes", heading_style))
            
            audit_results = results['audit_results']
            summary_data = [
                ['Type de Problème', 'Nombre', 'Sévérité Moyenne']
            ]
            
            for issue_type, issues in audit_results.items():
                if isinstance(issues, list) and issues:
                    avg_severity = sum(issue.get('severity', 1) for issue in issues) / len(issues)
                    summary_data.append([
                        issue_type.replace('_', ' ').title(),
                        str(len(issues)),
                        f"{avg_severity:.1f}/5"
                    ])
            
            summary_table = Table(summary_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(summary_table)
            story.append(Spacer(1, 20))
        
        # Détails par fichier
        if 'files_analyzed' in results:
            story.append(Paragraph("Détails par Fichier", heading_style))
            
            for file_info in results['files_analyzed']:
                file_name = file_info.get('name', 'Fichier inconnu')
                story.append(Paragraph(f"<b>{file_name}</b>", styles['Heading2']))
                
                file_issues = file_info.get('issues', [])
                if file_issues:
                    for issue in file_issues[:10]:  # Limite à 10 problèmes par fichier
                        issue_text = f"• <b>{issue.get('type', 'N/A')}</b>: {issue.get('description', 'N/A')}"
                        if issue.get('line'):
                            issue_text += f" (Ligne {issue['line']})"
                        story.append(Paragraph(issue_text, styles['Normal']))
                else:
                    story.append(Paragraph("Aucun problème détecté", styles['Normal']))
                
                story.append(Spacer(1, 10))
        
        # Recommandations
        if 'recommendations' in results:
            story.append(Paragraph("Recommandations", heading_style))
            
            for i, recommendation in enumerate(results['recommendations'][:5], 1):
                rec_text = f"{i}. {recommendation}"
                story.append(Paragraph(rec_text, styles['Normal']))
            
            story.append(Spacer(1, 20))
        
        # Génération du PDF
        doc.build(story)
        return filepath
    
    def export_to_excel(self, results: Dict[str, Any], session_id: str) -> str:
        """Exporte les résultats en Excel"""
        if not EXCEL_AVAILABLE:
            raise RuntimeError("openpyxl non disponible pour l'export Excel")
        
        filename = f"audit_report_{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(self.temp_dir, filename)
        
        wb = openpyxl.Workbook()
        
        # Styles
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        center_align = Alignment(horizontal="center", vertical="center")
        
        # Feuille Résumé
        ws_summary = wb.active
        ws_summary.title = "Résumé"
        
        # En-tête du résumé
        ws_summary['A1'] = "Rapport d'Audit ApexGuru"
        ws_summary['A1'].font = Font(bold=True, size=16)
        ws_summary.merge_cells('A1:C1')
        
        # Informations générales
        summary_data = [
            ['', '', ''],
            ['Information', 'Valeur', ''],
            ['ID de Session', session_id, ''],
            ['Date de Génération', datetime.now().strftime('%d/%m/%Y %H:%M:%S'), ''],
            ['Projet', results.get('project_name', 'N/A'), ''],
            ['Nombre de Fichiers', len(results.get('files_analyzed', [])), ''],
            ['Statut', results.get('status', 'N/A'), '']
        ]
        
        for row_idx, row_data in enumerate(summary_data, 1):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws_summary.cell(row=row_idx, column=col_idx, value=value)
                if row_idx == 2:  # En-tête
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = center_align
        
        # Statistiques des problèmes
        if 'audit_results' in results:
            ws_summary['A9'] = "Statistiques des Problèmes"
            ws_summary['A9'].font = Font(bold=True, size=14)
            
            stats_headers = ['Type de Problème', 'Nombre', 'Sévérité Moyenne']
            for col_idx, header in enumerate(stats_headers, 1):
                cell = ws_summary.cell(row=11, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = center_align
            
            row_idx = 12
            for issue_type, issues in results['audit_results'].items():
                if isinstance(issues, list) and issues:
                    avg_severity = sum(issue.get('severity', 1) for issue in issues) / len(issues)
                    ws_summary.cell(row=row_idx, column=1, value=issue_type.replace('_', ' ').title())
                    ws_summary.cell(row=row_idx, column=2, value=len(issues))
                    ws_summary.cell(row=row_idx, column=3, value=round(avg_severity, 1))
                    row_idx += 1
        
        # Feuille Détails
        ws_details = wb.create_sheet("Détails des Problèmes")
        
        # En-têtes des détails
        detail_headers = ['Fichier', 'Type', 'Description', 'Ligne', 'Sévérité', 'Correction Suggérée']
        for col_idx, header in enumerate(detail_headers, 1):
            cell = ws_details.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
        
        # Données des détails
        row_idx = 2
        if 'files_analyzed' in results:
            for file_info in results['files_analyzed']:
                file_name = file_info.get('name', 'Fichier inconnu')
                file_issues = file_info.get('issues', [])
                
                for issue in file_issues:
                    ws_details.cell(row=row_idx, column=1, value=file_name)
                    ws_details.cell(row=row_idx, column=2, value=issue.get('type', 'N/A'))
                    ws_details.cell(row=row_idx, column=3, value=issue.get('description', 'N/A'))
                    ws_details.cell(row=row_idx, column=4, value=issue.get('line', ''))
                    ws_details.cell(row=row_idx, column=5, value=issue.get('severity', 1))
                    ws_details.cell(row=row_idx, column=6, value=issue.get('suggestion', ''))
                    row_idx += 1
        
        # Ajustement des largeurs de colonnes
        for ws in [ws_summary, ws_details]:
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
        
        # Sauvegarde
        wb.save(filepath)
        return filepath
    
    def create_comparison_report(self, current_results: Dict[str, Any], 
                               previous_results: List[Dict[str, Any]], 
                               session_id: str) -> str:
        """Crée un rapport de comparaison avec les audits précédents"""
        if not PDF_AVAILABLE:
            raise RuntimeError("ReportLab non disponible pour le rapport de comparaison")
        
        filename = f"comparison_report_{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(self.temp_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Titre
        title_style = ParagraphStyle('CustomTitle', parent=styles['Title'], 
                                   fontSize=20, spaceAfter=20, alignment=TA_CENTER)
        story.append(Paragraph("Rapport de Comparaison - Évolution des Audits", title_style))
        
        # Analyse des tendances
        story.append(Paragraph("Évolution des Problèmes", styles['Heading1']))
        
        if previous_results:
            latest_prev = previous_results[0]
            current_issues = len(current_results.get('total_issues', []))
            prev_issues = len(latest_prev.get('total_issues', []))
            
            trend_text = f"Audit actuel: {current_issues} problèmes détectés<br/>"
            trend_text += f"Audit précédent: {prev_issues} problèmes détectés<br/>"
            
            if current_issues < prev_issues:
                trend_text += f"<b>Amélioration:</b> {prev_issues - current_issues} problèmes résolus!"
            elif current_issues > prev_issues:
                trend_text += f"<b>Attention:</b> {current_issues - prev_issues} nouveaux problèmes détectés"
            else:
                trend_text += "<b>Stable:</b> Nombre de problèmes identique"
            
            story.append(Paragraph(trend_text, styles['Normal']))
        
        doc.build(story)
        return filepath
    
    def cleanup_temp_files(self):
        """Nettoie les fichiers temporaires"""
        import shutil
        try:
            shutil.rmtree(self.temp_dir)
        except:
            pass
        self.temp_dir = tempfile.mkdtemp()