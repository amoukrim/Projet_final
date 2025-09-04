#!/usr/bin/env python3
"""
ApexGuru - Serveur HTTP simple pour démonstration
Interface utilisateur améliorée sans dépendances Flask
"""

import os
import sys
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
import socketserver
from urllib.parse import urlparse, parse_qs
import threading
import time
from services.webhook_service import get_webhook_service, DEFAULT_WEBHOOK_CONFIG

# Import du système RAG intégré
try:
    from services.rag_integration import get_rag_integration
    from config.rag_config import RAGConfig
    RAG_AVAILABLE = True
    rag_integration_module = get_rag_integration
    rag_config_module = RAGConfig
    print("🧠 Système RAG activé")
except ImportError as e:
    RAG_AVAILABLE = False
    rag_integration_module = None
    rag_config_module = None
    print(f"⚠️ Système RAG non disponible: {e}")

class ApexGuruHandler(SimpleHTTPRequestHandler):
    """Gestionnaire HTTP personnalisé pour ApexGuru avec support webhooks"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory='.', **kwargs)
        # Initialisation du service webhook
        if not hasattr(ApexGuruHandler, '_webhook_service'):
            ApexGuruHandler._webhook_service = get_webhook_service(DEFAULT_WEBHOOK_CONFIG)
        
        # Initialisation du service RAG
        if RAG_AVAILABLE and not hasattr(ApexGuruHandler, '_rag_integration') and rag_integration_module:
            try:
                ApexGuruHandler._rag_integration = rag_integration_module()
                print("✅ Service RAG initialisé dans le serveur")
            except Exception as e:
                print(f"❌ Erreur initialisation RAG: {e}")
                ApexGuruHandler._rag_integration = None
        elif not RAG_AVAILABLE:
            ApexGuruHandler._rag_integration = None
    
    def do_GET(self):
        """Gestion des requêtes GET"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # Routes API
        if path == '/api/system_status':
            self.send_api_response({
                'status': 'running',
                'cpu_usage': 25.5,
                'memory_usage': 68.2,
                'disk_usage': 45.8,
                'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ')
            })
            return
        
        elif path == '/api/history' or path == '/api/audit_history':
            self.send_api_response({
                'audits': [
                    {
                        'id': 'audit_001',
                        'date': '2024-08-26',
                        'files': 15,
                        'issues': 23,
                        'score': 78,
                        'status': 'completed'
                    },
                    {
                        'id': 'audit_002', 
                        'date': '2024-08-25',
                        'files': 8,
                        'issues': 12,
                        'score': 85,
                        'status': 'completed'
                    }
                ]
            })
            return
        
        elif path == '/api/webhook_stats':
            webhook_stats = ApexGuruHandler._webhook_service.get_stats()
            self.send_api_response(webhook_stats)
            return
        
        elif path == '/api/webhook_urls':
            webhook_urls = ApexGuruHandler._webhook_service.get_webhook_urls()
            self.send_api_response({'urls': webhook_urls})
            return
        
        elif path == '/api/monitoring/current':
            # Route pour les métriques de monitoring en temps réel
            self.send_api_response({
                'cpu_usage': 25.5,
                'memory_usage': 68.2,
                'disk_usage': 45.8,
                'processes': 4,
                'uptime': '2h 15m',
                'last_audit': '2024-08-27T12:30:00Z',
                'active_agents': ['AuditAgent', 'CorrectionAgent', 'DocumentationAgent', 'TestAgent'],
                'rag_status': 'active',
                'batch_corrections': 0
            })
            return
        
        # Routes HTML
        elif path == '/' or path == '/index.html':
            self.serve_template('index.html')
            return
        
        elif path == '/monitoring':
            self.serve_template('monitoring.html')
            return
        
        elif path == '/history':
            self.serve_template('history.html')
            return
        
        elif path == '/webhooks':
            self.serve_template('webhooks.html')
            return
        
        elif path == '/rag_test':
            self.serve_template('rag_test.html')
            return
        
        elif path == '/results':
            self.serve_template('results.html', {
                'task_id': 'demo_task_001',
                'task': {
                    'status': 'completed',
                    'progress': 100,
                    'current_step': 'Audit terminé',
                    'session_id': 'sess_' + str(int(time.time())),
                    'start_time': time.strftime('%H:%M:%S')
                },
                'results': {
                    'summary': {
                        'files_analyzed': 15,
                        'total_issues_found': 23,
                        'overall_score': 78,
                        'corrections_applied': 5
                    },
                    'audit_results': {
                        'security_issues': [
                            {
                                'severity': 'high',
                                'file': 'AccountController.cls',
                                'line': 45,
                                'description': 'Potential SOQL injection vulnerability',
                                'suggestion': 'Use bind variables or String.escapeSingleQuotes()'
                            }
                        ]
                    }
                }
            })
            return
        
        # === ENDPOINTS RAG ===
        elif path == '/api/rag/status':
            self.handle_rag_status()
            return
        
        elif path == '/api/rag/search':
            self.handle_rag_search()
            return
        
        elif path == '/api/rag/metrics':
            self.handle_rag_metrics()
            return
        
        elif path.startswith('/results/'):
            # Page de résultats d'audit
            task_id = path.split('/')[-1]
            self.send_results_page(task_id)
            return
            
        elif path.startswith('/download_report/'):
            # Téléchargement du rapport d'audit
            task_id = path.split('/')[-1]
            self.send_download_report(task_id)
            return
            
        elif path.startswith('/download_corrected_code/'):
            # Téléchargement du code corrigé
            task_id = path.split('/')[-1]
            self.send_download_code(task_id)
            return

        elif path.startswith('/api/rag/context'):
            self.handle_rag_context()
            return
        
        # === ENDPOINTS MANQUANTS ===
        elif path.startswith('/upload'):
            # Endpoint upload de fichiers
            self.send_api_response({
                'success': True,
                'message': 'Upload simulé',
                'file_id': 'upload_' + str(int(time.time()))
            })
            return
        
        elif path.startswith('/start_audit'):
            # Endpoint démarrage audit
            self.send_api_response({
                'success': True,
                'task_id': 'task_' + str(int(time.time())),
                'message': 'Audit démarré'
            })
            return
        
        elif path.startswith('/task_status/'):
            # Statut de tâche
            task_id = path.split('/')[-1]
            self.send_api_response({
                'task_id': task_id,
                'status': 'completed',
                'progress': 100
            })
            return
        
        elif path.startswith('/api/export/'):
            # Export d'audit par session ID
            session_id = path.split('/')[-1]
            self.send_api_response({
                'success': True,
                'export_url': f'/exports/audit_{session_id}.pdf',
                'format': 'pdf'
            })
            return
        
        elif path.startswith('/api/audit/') and '/error' in path:
            # Erreurs d'audit
            session_id = path.split('/')[-2]
            self.send_api_response({
                'errors': [],
                'session_id': session_id,
                'error_count': 0
            })
            return
        
        elif path == '/api/history/export':
            # Export historique
            self.send_api_response({
                'success': True,
                'export_url': '/exports/audit_history.xlsx',
                'format': 'excel'
            })
            return
        
        # Fichiers statiques
        else:
            super().do_GET()
    
    def do_POST(self):
        """Gestion des requêtes POST pour webhooks"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/api/webhook_test':
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))
                
                url = data.get('url')
                if not url:
                    self.send_error(400, "URL manquante")
                    return
                
                test_result = ApexGuruHandler._webhook_service.test_webhook_url(url)
                self.send_api_response(test_result)
                return
                
            except Exception as e:
                self.send_error(500, f"Erreur test webhook: {e}")
                return
        
        elif path == '/api/webhook_add':
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))
                
                url = data.get('url')
                if not url:
                    self.send_error(400, "URL manquante")
                    return
                
                success = ApexGuruHandler._webhook_service.add_webhook_url(url)
                self.send_api_response({
                    'success': success,
                    'message': 'URL ajoutée' if success else 'URL invalide ou déjà présente'
                })
                return
                
            except Exception as e:
                self.send_error(500, f"Erreur ajout webhook: {e}")
                return
        
        elif path == '/api/audit_start_demo':
            # Démo d'envoi de webhook de début d'audit
            try:
                session_id = f"demo_session_{int(time.time())}"
                audit_data = {
                    'project_name': 'Demo Project',
                    'files_count': 10,
                    'options': {'security_analysis': True, 'code_quality': True}
                }
                
                ApexGuruHandler._webhook_service.send_audit_started(session_id, audit_data)
                
                self.send_api_response({
                    'success': True,
                    'session_id': session_id,
                    'message': 'Webhook audit démarré envoyé'
                })
                return
                
            except Exception as e:
                self.send_error(500, f"Erreur envoi webhook: {e}")
                return
        
        # === ENDPOINTS POST MANQUANTS ===
        elif path.startswith('/api/audit/') and path.endswith('/resume'):
            # Reprendre un audit
            session_id = path.split('/')[-2]
            self.send_api_response({
                'success': True,
                'session_id': session_id,
                'message': 'Audit repris'
            })
            return
        
        elif path.startswith('/api/audit/') and path.endswith('/pause'):
            # Mettre en pause un audit
            session_id = path.split('/')[-2]
            self.send_api_response({
                'success': True,
                'session_id': session_id,
                'message': 'Audit mis en pause'
            })
            return
        
        elif path.startswith('/api/audit/') and path.endswith('/retry'):
            # Réessayer un audit
            session_id = path.split('/')[-2]
            self.send_api_response({
                'success': True,
                'session_id': session_id,
                'message': 'Audit relancé'
            })
            return
        
        elif path == '/api/history/export':
            # Export historique
            self.send_api_response({
                'success': True,
                'export_url': '/exports/audit_history.xlsx',
                'format': 'excel',
                'records': 25
            })
            return
        
        elif path == '/upload':
            # Upload POST - Retourner page de configuration d'audit
            self.send_upload_config_page()
            return
        
        elif path == '/start_audit':
            # Démarrage audit POST
            self.send_api_response({
                'success': True,
                'task_id': 'task_' + str(int(time.time())),
                'message': 'Audit démarré'
            })
            return
        
        else:
            self.send_error(404, "Endpoint non trouvé")
    
    def send_api_response(self, data):
        """Envoie une réponse JSON"""
        def json_serializer(obj):
            if hasattr(obj, 'isoformat'):
                return obj.isoformat()
            raise TypeError(f'Object of type {obj.__class__.__name__} is not JSON serializable')
        
        response = json.dumps(data, indent=2, default=json_serializer)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(response)))
        self.end_headers()
        self.wfile.write(response.encode('utf-8'))
    
    def serve_template(self, template_name, context=None):
        """Sert un template HTML avec contexte"""
        try:
            template_path = os.path.join('templates', template_name)
            
            if not os.path.exists(template_path):
                self.send_error(404, f"Template {template_name} not found")
                return
            
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Simple template rendering - remplace les variables Jinja2 basiques
            if context:
                for key, value in context.items():
                    if isinstance(value, dict):
                        # Gestion des objets imbriqués
                        for subkey, subvalue in value.items():
                            placeholder = f'{{{{ {key}.{subkey} }}}}'
                            content = content.replace(placeholder, str(subvalue))
                    else:
                        placeholder = f'{{{{ {key} }}}}'
                        content = content.replace(placeholder, str(value))
            
            # Supprime les blocs Jinja2 conditionnels pour la démo
            content = self.clean_jinja_blocks(content)
            
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(content.encode('utf-8'))))
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
            
        except Exception as e:
            print(f"Erreur lors du service du template {template_name}: {e}")
            self.send_error(500, f"Internal server error: {e}")
    
    def clean_jinja_blocks(self, content):
        """Nettoie les blocs Jinja2 pour la démo"""
        import re
        
        # Nettoie les blocs {% with %} complètement
        content = re.sub(r'{%\s*with\s+[^%]+%}.*?{%\s*endwith\s*%}', '', content, flags=re.DOTALL)
        
        # Supprime les blocs {% if %} vides  
        content = re.sub(r'{%\s*if\s+[^%]+%}.*?{%\s*endif\s*%}', '', content, flags=re.DOTALL)
        content = re.sub(r'{%\s*elif\s+[^%]+%}.*?', '', content)
        content = re.sub(r'{%\s*else\s*%}.*?', '', content)
        
        # Supprime les loops vides
        content = re.sub(r'{%\s*for\s+[^%]+%}.*?{%\s*endfor\s*%}', '', content, flags=re.DOTALL)
        
        # Remplace les références spécifiques
        content = content.replace("{{ url_for('static', filename='script.js') }}", "/static/script.js")
        content = content.replace("{{ url_for('static', filename='style.css') }}", "/static/style.css")
        
        # Supprime toutes les variables Jinja2 restantes
        content = re.sub(r'{{[^}]+}}', '', content)
        content = re.sub(r'{%[^%]+%}', '', content)
        
        return content
    
    def log_message(self, format, *args):
        """Personnalise les logs"""
        print(f"[{time.strftime('%H:%M:%S')}] {format % args}")
    
    # === GESTIONNAIRES RAG ===
    
    def handle_rag_status(self):
        """Gestionnaire pour le statut du système RAG"""
        if not RAG_AVAILABLE or not hasattr(ApexGuruHandler, '_rag_integration') or not ApexGuruHandler._rag_integration:
            self.send_api_response({
                'available': False,
                'message': 'Système RAG non disponible',
                'dependencies': rag_config_module.validate_dependencies() if RAG_AVAILABLE and rag_config_module else {},
                'recommendations': ['Installer les dépendances: numpy, sentence-transformers, faiss-cpu']
            })
            return
        
        try:
            status_report = rag_config_module.get_status_report() if rag_config_module else {}
            metrics = ApexGuruHandler._rag_integration.get_rag_metrics()
            
            self.send_api_response({
                'available': True,
                'status': status_report,
                'metrics': metrics,
                'service_type': metrics.get('integration_metrics', {}).get('service_type', 'unknown')
            })
        
        except Exception as e:
            self.send_api_response({
                'available': False,
                'error': str(e),
                'message': 'Erreur lors de la récupération du statut RAG'
            })
    
    def handle_rag_search(self):
        """Gestionnaire pour la recherche RAG"""
        if not RAG_AVAILABLE or not hasattr(ApexGuruHandler, '_rag_integration') or not ApexGuruHandler._rag_integration:
            self.send_response(503)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = {'error': True, 'message': 'Système RAG non disponible'}
            self.wfile.write(json.dumps(error_response).encode('utf-8'))
            return
        
        try:
            # Récupération des paramètres de requête
            parsed_url = urlparse(self.path)
            params = parse_qs(parsed_url.query)
            
            query = params.get('q', [''])[0]
            if not query:
                self.send_response(400)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                error_response = {'error': True, 'message': "Paramètre 'q' (query) requis"}
                self.wfile.write(json.dumps(error_response).encode('utf-8'))
                return
            
            # Filtres optionnels
            filters = {}
            if 'category' in params:
                filters['category'] = params['category'][0]
            if 'type' in params:
                filters['type'] = params['type'][0]
            
            # Recherche
            results = ApexGuruHandler._rag_integration.search_knowledge_base(query, filters if filters else None)
            
            self.send_api_response({
                'query': query,
                'filters': filters,
                'results': results,
                'count': len(results)
            })
        
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = {'error': True, 'message': f'Erreur recherche RAG: {str(e)}'}
            self.wfile.write(json.dumps(error_response).encode('utf-8'))
    
    def handle_rag_metrics(self):
        """Gestionnaire pour les métriques RAG"""
        if not RAG_AVAILABLE or not hasattr(ApexGuruHandler, '_rag_integration') or not ApexGuruHandler._rag_integration:
            self.send_response(503)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = {'error': True, 'message': 'Système RAG non disponible'}
            self.wfile.write(json.dumps(error_response).encode('utf-8'))
            return
        
        try:
            metrics = ApexGuruHandler._rag_integration.get_rag_metrics()
            self.send_api_response(metrics)
        
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = {'error': True, 'message': f'Erreur récupération métriques RAG: {str(e)}'}
            self.wfile.write(json.dumps(error_response).encode('utf-8'))
    
    def handle_rag_context(self):
        """Gestionnaire pour la génération de contexte RAG"""
        if not RAG_AVAILABLE or not hasattr(ApexGuruHandler, '_rag_integration') or not ApexGuruHandler._rag_integration:
            self.send_response(503)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = {'error': True, 'message': 'Système RAG non disponible'}
            self.wfile.write(json.dumps(error_response).encode('utf-8'))
            return
        
        try:
            # Récupération des paramètres
            parsed_url = urlparse(self.path)
            params = parse_qs(parsed_url.query)
            
            code_snippet = params.get('code', [''])[0]
            file_type = params.get('type', ['apex'])[0]
            
            if not code_snippet:
                self.send_response(400)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                error_response = {'error': True, 'message': "Paramètre 'code' requis"}
                self.wfile.write(json.dumps(error_response).encode('utf-8'))
                return
            
            # Génération du contexte
            context = ApexGuruHandler._rag_integration.get_enhanced_context_for_analysis(code_snippet, file_type)
            
            # Recommandations si applicable
            recommendations = []
            if 'soql' in code_snippet.lower():
                recommendations.extend(ApexGuruHandler._rag_integration.get_recommendations_for_issue('soql_injection', code_snippet[:200]))
            if 'sharing' in code_snippet.lower():
                recommendations.extend(ApexGuruHandler._rag_integration.get_recommendations_for_issue('sharing_violation', code_snippet[:200]))
            
            self.send_api_response({
                'code_snippet': code_snippet[:200] + '...' if len(code_snippet) > 200 else code_snippet,
                'file_type': file_type,
                'context': context,
                'recommendations': recommendations,
                'context_length': len(context)
            })
        
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = {'error': True, 'message': f'Erreur génération contexte RAG: {str(e)}'}
            self.wfile.write(json.dumps(error_response).encode('utf-8'))
    
    def do_DELETE(self):
        """Gestion des requêtes DELETE"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path.startswith('/api/audit/'):
            # Suppression d'audit
            session_id = path.split('/')[-1]
            self.send_api_response({
                'success': True,
                'session_id': session_id,
                'message': 'Audit supprimé'
            })
            return
        
        else:
            self.send_error(404, "Endpoint non trouvé")
    
    def send_results_page(self, task_id):
        """Envoie la page de résultats d'un audit"""
        try:
            # Page de résultats simulée
            html_content = f'''
            <!DOCTYPE html>
            <html lang="fr">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>ApexGuru - Résultats d'Audit {task_id}</title>
                <link rel="stylesheet" href="/static/style.css">
            </head>
            <body>
                <div class="container">
                    <header class="header">
                        <h1>🔍 Résultats d'Audit</h1>
                        <p>Tâche: {task_id}</p>
                    </header>
                    
                    <div class="results-summary">
                        <div class="stat-card success">
                            <h3>✅ Issues Corrigées</h3>
                            <div class="stat-value">12</div>
                        </div>
                        <div class="stat-card warning">
                            <h3>⚠️ Avertissements</h3>
                            <div class="stat-value">3</div>
                        </div>
                        <div class="stat-card info">
                            <h3>📊 Qualité Code</h3>
                            <div class="stat-value">85%</div>
                        </div>
                    </div>
                    
                    <div class="actions">
                        <button class="btn btn-download-report" data-task-id="{task_id}">
                            📄 Télécharger le Rapport
                        </button>
                        <button class="btn btn-download-code" data-task-id="{task_id}">
                            💾 Télécharger le Code Corrigé
                        </button>
                        <a href="/" class="btn btn-secondary">← Retour à l'accueil</a>
                    </div>
                </div>
                
                <script src="/static/script.js"></script>
            </body>
            </html>
            '''
            
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html_content.encode('utf-8'))
            
        except Exception as e:
            print(f"Erreur page résultats: {e}")
            self.send_error(500, f"Erreur génération page résultats: {str(e)}")
    
    def send_download_report(self, task_id):
        """Envoie le rapport d'audit en téléchargement"""
        try:
            # Génération d'un rapport HTML simulé
            report_content = f'''
            <!DOCTYPE html>
            <html lang="fr">
            <head>
                <meta charset="UTF-8">
                <title>Rapport d'Audit ApexGuru - {task_id}</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; }}
                    .header {{ background: #2c3e50; color: white; padding: 20px; }}
                    .section {{ margin: 20px 0; }}
                    .issue {{ padding: 10px; border-left: 4px solid #e74c3c; margin: 10px 0; }}
                    .fixed {{ border-left-color: #27ae60; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>🔍 Rapport d'Audit ApexGuru</h1>
                    <p>Tâche: {task_id} | Généré le: {time.strftime("%Y-%m-%d %H:%M:%S")}</p>
                </div>
                
                <div class="section">
                    <h2>📊 Résumé</h2>
                    <ul>
                        <li>✅ Issues corrigées: 12</li>
                        <li>⚠️ Avertissements: 3</li>
                        <li>📈 Score qualité: 85%</li>
                    </ul>
                </div>
                
                <div class="section">
                    <h2>🔧 Issues Corrigées</h2>
                    <div class="issue fixed">
                        <h3>SOQL Injection détecté</h3>
                        <p>Ligne 42: Usage de variable non échappée dans requête SOQL</p>
                        <p><strong>Correction:</strong> Ajout de String.escapeSingleQuotes()</p>
                    </div>
                    <div class="issue fixed">
                        <h3>Exception non gérée</h3>
                        <p>Ligne 128: DmlException potentielle non capturée</p>
                        <p><strong>Correction:</strong> Ajout de try-catch block</p>
                    </div>
                </div>
            </body>
            </html>
            '''
            
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.send_header('Content-Disposition', f'attachment; filename="apex_audit_report_{task_id}.html"')
            self.end_headers()
            self.wfile.write(report_content.encode('utf-8'))
            
        except Exception as e:
            print(f"Erreur téléchargement rapport: {e}")
            self.send_error(500, f"Erreur génération rapport: {str(e)}")
    
    def send_download_code(self, task_id):
        """Envoie le code corrigé en téléchargement (simulé)"""
        try:
            # Contenu ZIP simulé (en réalité on générerait un vrai ZIP)
            import io
            
            # Simulation d'un fichier Apex corrigé
            apex_content = f'''// Code Apex corrigé - Tâche {task_id}
// Généré par ApexGuru le {time.strftime("%Y-%m-%d %H:%M:%S")}

public class AccountManager {{
    
    public static List<Account> getAccountsByName(String searchName) {{
        // CORRECTION: Échappement SOQL pour éviter l'injection
        String safeName = String.escapeSingleQuotes(searchName);
        
        try {{
            // CORRECTION: Gestion d'exception appropriée  
            return [SELECT Id, Name, BillingCity 
                   FROM Account 
                   WHERE Name LIKE :('%' + safeName + '%')
                   LIMIT 100];
        }} catch (QueryException e) {{
            System.debug('Erreur requête: ' + e.getMessage());
            return new List<Account>();
        }}
    }}
    
    public static void updateAccounts(List<Account> accounts) {{
        try {{
            // CORRECTION: Vérification des permissions
            if (Schema.sObjectType.Account.isUpdateable()) {{
                update accounts;
            }} else {{
                throw new SecurityException('Permissions insuffisantes');
            }}
        }} catch (DmlException e) {{
            System.debug('Erreur DML: ' + e.getMessage());
            throw e;
        }}
    }}
}}
'''
            
            self.send_response(200)
            self.send_header('Content-type', 'application/octet-stream')
            self.send_header('Content-Disposition', f'attachment; filename="apex_corrected_code_{task_id}.cls"')
            self.end_headers()
            self.wfile.write(apex_content.encode('utf-8'))
            
        except Exception as e:
            print(f"Erreur téléchargement code: {e}")
            self.send_error(500, f"Erreur génération code: {str(e)}")
    
    def send_upload_config_page(self):
        """Envoie la page de configuration d'audit après upload"""
        try:
            # Page de configuration d'audit 
            html_content = '''
            <!DOCTYPE html>
            <html lang="fr">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>ApexGuru - Configuration d'Audit</title>
                <link rel="stylesheet" href="/static/style.css">
            </head>
            <body>
                <div class="container">
                    <header class="header">
                        <h1>⚙️ Configuration d'Audit</h1>
                        <p>Fichier uploadé avec succès ! Configurez les options d'audit :</p>
                    </header>
                    
                    <form id="audit-form" class="audit-config-form">
                        <div class="form-group">
                            <label>
                                <input type="checkbox" name="security_analysis" checked>
                                🔒 Analyse de sécurité (SOQL injection, permissions)
                            </label>
                        </div>
                        
                        <div class="form-group">
                            <label>
                                <input type="checkbox" name="code_quality" checked>
                                📊 Analyse qualité du code (complexité, patterns)
                            </label>
                        </div>
                        
                        <div class="form-group">
                            <label>
                                <input type="checkbox" name="documentation" checked>
                                📝 Génération de documentation
                            </label>
                        </div>
                        
                        <div class="form-group">
                            <label>
                                <input type="checkbox" name="test_generation">
                                🧪 Génération de tests unitaires
                            </label>
                        </div>
                        
                        <div class="form-group">
                            <label>
                                <input type="checkbox" name="auto_correct">
                                🔧 Corrections automatiques (recommandé)
                            </label>
                        </div>
                        
                        <div class="action-buttons">
                            <button type="submit" class="btn btn-primary">
                                🚀 Démarrer l'Audit
                            </button>
                            <a href="/" class="btn btn-secondary">
                                ← Retour à l'accueil
                            </a>
                        </div>
                    </form>
                    
                    <div id="progress-container" style="display: none;">
                        <div class="progress-text">Initialisation...</div>
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: 0%"></div>
                        </div>
                        <div class="progress-percentage">0%</div>
                    </div>
                </div>
                
                <script src="/static/script.js"></script>
            </body>
            </html>
            '''
            
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html_content.encode('utf-8'))
            
        except Exception as e:
            print(f"Erreur page configuration: {e}")
            self.send_error(500, f"Erreur génération page configuration: {str(e)}")

def start_server():
    """Démarre le serveur HTTP"""
    PORT = 5000
    
    print("🚀 Démarrage d'ApexGuru (Interface Améliorée)")
    print("=" * 50)
    print("✨ Fonctionnalités démontrées:")
    print("📊 Interface de monitoring système")
    print("📋 Historique des audits")
    print("🔄 Barres de progression détaillées")
    print("🎨 Interface utilisateur modernisée")
    print("🌐 Navigation améliorée")
    if RAG_AVAILABLE:
        print("🧠 Système RAG intégré (IA contextuelle)")
    print("=" * 50)
    print(f"🌐 Serveur disponible sur: http://localhost:{PORT}")
    print("📍 Pages disponibles:")
    print(f"  • http://localhost:{PORT}/ (Accueil)")
    print(f"  • http://localhost:{PORT}/monitoring (Monitoring)")
    print(f"  • http://localhost:{PORT}/history (Historique)")
    print(f"  • http://localhost:{PORT}/results (Résultats)")
    print(f"  • http://localhost:{PORT}/webhooks (Webhooks)")
    if RAG_AVAILABLE:
        print(f"  • http://localhost:{PORT}/rag_test (Test RAG)")
        print("📡 API RAG disponible:")
        print(f"  • http://localhost:{PORT}/api/rag/status (Statut)")
        print(f"  • http://localhost:{PORT}/api/rag/search?q=requête (Recherche)")
        print(f"  • http://localhost:{PORT}/api/rag/metrics (Métriques)")
    print("=" * 50)
    
    try:
        # Configuration pour réutiliser l'adresse et éviter les conflits
        import socket
        
        # Création personnalisée du serveur TCP pour gérer SO_REUSEADDR
        class ReusableTCPServer(socketserver.TCPServer):
            allow_reuse_address = True
            
        httpd = ReusableTCPServer(("", PORT), ApexGuruHandler)
        print(f"✅ Serveur démarré sur le port {PORT}")
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Arrêt du serveur...")
        httpd.shutdown()
    except Exception as e:
        print(f"❌ Erreur serveur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    start_server()