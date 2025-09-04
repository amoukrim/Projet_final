/**
 * Tableau de bord interactif ApexGuru
 * Dashboard moderne avec métriques temps réel et visualisations
 */

class ApexGuruDashboard {
    constructor() {
        this.charts = {};
        this.metrics = {
            realTime: {},
            historical: [],
            performance: {},
            corrections: {}
        };
        this.filters = {
            timeRange: '24h',
            severity: 'all',
            fileType: 'all',
            project: 'all'
        };
        this.updateInterval = null;
        this.animationFrame = null;
        
        this.init();
    }
    
    init() {
        this.createDashboardStructure();
        this.initializeCharts();
        this.setupEventListeners();
        this.startRealTimeUpdates();
        this.loadInitialData();
        
        console.log('🚀 ApexGuru Dashboard initialisé');
    }
    
    createDashboardStructure() {
        const dashboardContainer = document.getElementById('dashboard-container');
        if (!dashboardContainer) return;
        
        dashboardContainer.innerHTML = `
            <!-- Header avec contrôles -->
            <div class="dashboard-header">
                <div class="dashboard-title">
                    <h1>📊 Tableau de Bord ApexGuru</h1>
                    <div class="status-indicator">
                        <span class="status-dot active"></span>
                        <span class="status-text">Système actif</span>
                    </div>
                </div>
                
                <div class="dashboard-controls">
                    <select id="timeRange" class="control-select">
                        <option value="1h">Dernière heure</option>
                        <option value="24h" selected>Dernières 24h</option>
                        <option value="7d">7 derniers jours</option>
                        <option value="30d">30 derniers jours</option>
                    </select>
                    
                    <select id="projectFilter" class="control-select">
                        <option value="all">Tous les projets</option>
                        <option value="salesforce-core">Salesforce Core</option>
                        <option value="custom-apps">Applications Custom</option>
                        <option value="integrations">Intégrations</option>
                    </select>
                    
                    <button id="refreshBtn" class="btn-refresh">🔄 Actualiser</button>
                    <button id="exportBtn" class="btn-export">📊 Exporter</button>
                </div>
            </div>
            
            <!-- Métriques principales -->
            <div class="metrics-grid">
                <div class="metric-card-large">
                    <div class="metric-header">
                        <h3>🔍 Analyses Effectuées</h3>
                        <span class="metric-trend up">+12%</span>
                    </div>
                    <div class="metric-value">1,247</div>
                    <div class="metric-detail">+38 aujourd'hui</div>
                    <div class="metric-chart-mini" id="analyses-mini-chart"></div>
                </div>
                
                <div class="metric-card-large">
                    <div class="metric-header">
                        <h3>🚨 Issues Détectées</h3>
                        <span class="metric-trend down">-8%</span>
                    </div>
                    <div class="metric-value">346</div>
                    <div class="metric-detail">23 critiques, 89 importantes</div>
                    <div class="metric-chart-mini" id="issues-mini-chart"></div>
                </div>
                
                <div class="metric-card-large">
                    <div class="metric-header">
                        <h3>🔧 Corrections Appliquées</h3>
                        <span class="metric-trend up">+24%</span>
                    </div>
                    <div class="metric-value">892</div>
                    <div class="metric-detail">Taux de succès: 94.2%</div>
                    <div class="metric-chart-mini" id="corrections-mini-chart"></div>
                </div>
                
                <div class="metric-card-large">
                    <div class="metric-header">
                        <h3>⚡ Performance Moyenne</h3>
                        <span class="metric-trend up">+62%</span>
                    </div>
                    <div class="metric-value">4.7s</div>
                    <div class="metric-detail">Gain: 7.6s vs précédent</div>
                    <div class="metric-chart-mini" id="performance-mini-chart"></div>
                </div>
            </div>
            
            <!-- Graphiques principaux -->
            <div class="charts-grid">
                <!-- Graphique tendances temporelles -->
                <div class="chart-container full-width">
                    <div class="chart-header">
                        <h3>📈 Tendances d'Analyse</h3>
                        <div class="chart-controls">
                            <button class="chart-btn active" data-metric="analyses">Analyses</button>
                            <button class="chart-btn" data-metric="issues">Issues</button>
                            <button class="chart-btn" data-metric="corrections">Corrections</button>
                            <button class="chart-btn" data-metric="performance">Performance</button>
                        </div>
                    </div>
                    <canvas id="trendsChart" width="800" height="300"></canvas>
                </div>
                
                <!-- Répartition des issues -->
                <div class="chart-container">
                    <div class="chart-header">
                        <h3>🎯 Répartition des Issues</h3>
                        <select id="issueBreakdown" class="control-select">
                            <option value="severity">Par sévérité</option>
                            <option value="type">Par type</option>
                            <option value="file">Par fichier</option>
                        </select>
                    </div>
                    <canvas id="issuesChart" width="400" height="300"></canvas>
                </div>
                
                <!-- Performance temps réel -->
                <div class="chart-container">
                    <div class="chart-header">
                        <h3>⚡ Performance Temps Réel</h3>
                        <div class="performance-indicators">
                            <span class="perf-indicator cpu">CPU: <strong id="cpu-usage">67%</strong></span>
                            <span class="perf-indicator ram">RAM: <strong id="ram-usage">58%</strong></span>
                        </div>
                    </div>
                    <canvas id="performanceChart" width="400" height="300"></canvas>
                </div>
            </div>
            
            <!-- Section analyses détaillées -->
            <div class="detailed-section">
                <div class="section-header">
                    <h3>🔬 Analyses Détaillées</h3>
                    <div class="section-controls">
                        <input type="search" id="searchAnalyses" placeholder="Rechercher..." class="search-input">
                        <select id="severityFilter" class="control-select">
                            <option value="all">Toutes sévérités</option>
                            <option value="critical">Critique</option>
                            <option value="high">Élevée</option>
                            <option value="medium">Moyenne</option>
                            <option value="low">Faible</option>
                        </select>
                    </div>
                </div>
                
                <div class="analyses-table-container">
                    <table id="analysesTable" class="analyses-table">
                        <thead>
                            <tr>
                                <th>📁 Fichier</th>
                                <th>🚨 Sévérité</th>
                                <th>🔍 Type</th>
                                <th>📝 Description</th>
                                <th>⚡ Status</th>
                                <th>🛠️ Actions</th>
                            </tr>
                        </thead>
                        <tbody id="analysesTableBody">
                            <!-- Données dynamiques -->
                        </tbody>
                    </table>
                </div>
            </div>
            
            <!-- Correction par lot avancée -->
            <div class="batch-advanced-section">
                <div class="section-header">
                    <h3>🚀 Correction Intelligente</h3>
                    <div class="batch-status">
                        <span id="batchStatus" class="status-ready">Prêt</span>
                    </div>
                </div>
                
                <div class="batch-dashboard">
                    <div class="batch-metrics">
                        <div class="batch-metric">
                            <span class="metric-label">En attente</span>
                            <span class="metric-count" id="pendingCorrections">23</span>
                        </div>
                        <div class="batch-metric">
                            <span class="metric-label">En cours</span>
                            <span class="metric-count" id="activeCorrections">0</span>
                        </div>
                        <div class="batch-metric">
                            <span class="metric-label">Terminées</span>
                            <span class="metric-count" id="completedCorrections">856</span>
                        </div>
                        <div class="batch-metric">
                            <span class="metric-label">Taux succès</span>
                            <span class="metric-count" id="successRate">94.2%</span>
                        </div>
                    </div>
                    
                    <div class="batch-controls">
                        <button id="batchAnalyzeBtn" class="btn-batch-analyze">🔍 Analyser tout</button>
                        <button id="batchCorrectBtn" class="btn-batch-correct">🔧 Corriger sélection</button>
                        <button id="batchPreviewBtn" class="btn-batch-preview">👁️ Aperçu global</button>
                    </div>
                    
                    <div class="batch-progress" id="batchProgress" style="display: none;">
                        <div class="progress-bar">
                            <div class="progress-fill" id="progressFill"></div>
                        </div>
                        <div class="progress-text" id="progressText">Préparation...</div>
                    </div>
                </div>
            </div>
            
            <!-- Alertes système -->
            <div id="systemAlerts" class="system-alerts">
                <!-- Alertes dynamiques -->
            </div>
        `;
    }
    
    initializeCharts() {
        // Graphique des tendances principales
        this.charts.trends = this.createTrendsChart();
        
        // Graphique de répartition des issues
        this.charts.issues = this.createIssuesChart();
        
        // Graphique de performance temps réel
        this.charts.performance = this.createPerformanceChart();
        
        // Mini-graphiques pour les métriques
        this.createMiniCharts();
    }
    
    createTrendsChart() {
        const ctx = document.getElementById('trendsChart');
        if (!ctx) return null;
        
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: this.generateTimeLabels(24), // 24h par défaut
                datasets: [
                    {
                        label: 'Analyses',
                        data: this.generateRandomData(24, 5, 15),
                        borderColor: '#4CAF50',
                        backgroundColor: 'rgba(76, 175, 80, 0.1)',
                        fill: true,
                        tension: 0.4
                    },
                    {
                        label: 'Issues détectées',
                        data: this.generateRandomData(24, 2, 8),
                        borderColor: '#f44336',
                        backgroundColor: 'rgba(244, 67, 54, 0.1)',
                        fill: true,
                        tension: 0.4
                    },
                    {
                        label: 'Corrections appliquées',
                        data: this.generateRandomData(24, 3, 12),
                        borderColor: '#2196F3',
                        backgroundColor: 'rgba(33, 150, 243, 0.1)',
                        fill: true,
                        tension: 0.4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'index'
                },
                plugins: {
                    legend: {
                        position: 'top',
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#fff',
                        bodyColor: '#fff',
                        borderColor: '#333',
                        borderWidth: 1
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        }
                    },
                    y: {
                        beginAtZero: true,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        }
                    }
                },
                animation: {
                    duration: 750,
                    easing: 'easeInOutQuart'
                }
            }
        });
    }
    
    createIssuesChart() {
        const ctx = document.getElementById('issuesChart');
        if (!ctx) return null;
        
        return new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Critique', 'Élevée', 'Moyenne', 'Faible'],
                datasets: [{
                    data: [23, 89, 156, 78],
                    backgroundColor: [
                        '#f44336',
                        '#ff9800',
                        '#ffeb3b',
                        '#4caf50'
                    ],
                    borderWidth: 2,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((context.parsed / total) * 100).toFixed(1);
                                return `${context.label}: ${context.parsed} (${percentage}%)`;
                            }
                        }
                    }
                },
                animation: {
                    animateRotate: true,
                    duration: 1000
                }
            }
        });
    }
    
    createPerformanceChart() {
        const ctx = document.getElementById('performanceChart');
        if (!ctx) return null;
        
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: this.generateTimeLabels(20, 'minutes'),
                datasets: [
                    {
                        label: 'CPU Usage (%)',
                        data: this.generateRandomData(20, 45, 85),
                        borderColor: '#ff5722',
                        backgroundColor: 'rgba(255, 87, 34, 0.1)',
                        yAxisID: 'y'
                    },
                    {
                        label: 'RAM Usage (%)',
                        data: this.generateRandomData(20, 40, 75),
                        borderColor: '#3f51b5',
                        backgroundColor: 'rgba(63, 81, 181, 0.1)',
                        yAxisID: 'y'
                    },
                    {
                        label: 'Temps Réponse (s)',
                        data: this.generateRandomData(20, 3, 8),
                        borderColor: '#009688',
                        backgroundColor: 'rgba(0, 150, 136, 0.1)',
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'index'
                },
                scales: {
                    x: {
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        max: 100,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        },
                        title: {
                            display: true,
                            text: 'Utilisation (%)'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        max: 15,
                        grid: {
                            drawOnChartArea: false,
                        },
                        title: {
                            display: true,
                            text: 'Temps (s)'
                        }
                    }
                },
                animation: {
                    duration: 500
                }
            }
        });
    }
    
    createMiniCharts() {
        // Mini-graphiques pour chaque métrique principale
        const miniChartConfigs = [
            { id: 'analyses-mini-chart', color: '#4CAF50', data: this.generateRandomData(7, 20, 60) },
            { id: 'issues-mini-chart', color: '#f44336', data: this.generateRandomData(7, 10, 30) },
            { id: 'corrections-mini-chart', color: '#2196F3', data: this.generateRandomData(7, 15, 45) },
            { id: 'performance-mini-chart', color: '#ff9800', data: this.generateRandomData(7, 3, 8) }
        ];
        
        miniChartConfigs.forEach(config => {
            this.createMiniChart(config);
        });
    }
    
    createMiniChart(config) {
        const container = document.getElementById(config.id);
        if (!container) return;
        
        const canvas = document.createElement('canvas');
        canvas.width = 120;
        canvas.height = 40;
        container.appendChild(canvas);
        
        new Chart(canvas, {
            type: 'line',
            data: {
                labels: new Array(config.data.length).fill(''),
                datasets: [{
                    data: config.data,
                    borderColor: config.color,
                    backgroundColor: config.color + '20',
                    fill: true,
                    pointRadius: 0,
                    borderWidth: 2,
                    tension: 0.4
                }]
            },
            options: {
                responsive: false,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: { enabled: false }
                },
                scales: {
                    x: { display: false },
                    y: { display: false }
                },
                animation: { duration: 1000 }
            }
        });
    }
    
    setupEventListeners() {
        // Contrôles de filtrage
        document.getElementById('timeRange')?.addEventListener('change', (e) => {
            this.filters.timeRange = e.target.value;
            this.updateCharts();
        });
        
        document.getElementById('projectFilter')?.addEventListener('change', (e) => {
            this.filters.project = e.target.value;
            this.updateData();
        });
        
        document.getElementById('severityFilter')?.addEventListener('change', (e) => {
            this.filters.severity = e.target.value;
            this.updateAnalysesTable();
        });
        
        // Boutons d'action
        document.getElementById('refreshBtn')?.addEventListener('click', () => {
            this.refreshAllData();
        });
        
        document.getElementById('exportBtn')?.addEventListener('click', () => {
            this.exportDashboardData();
        });
        
        // Contrôles des graphiques
        document.querySelectorAll('.chart-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                document.querySelectorAll('.chart-btn').forEach(b => b.classList.remove('active'));
                e.target.classList.add('active');
                this.updateTrendsChart(e.target.dataset.metric);
            });
        });
        
        // Correction par lot
        document.getElementById('batchAnalyzeBtn')?.addEventListener('click', () => {
            this.startBatchAnalysis();
        });
        
        document.getElementById('batchCorrectBtn')?.addEventListener('click', () => {
            this.startBatchCorrection();
        });
        
        document.getElementById('batchPreviewBtn')?.addEventListener('click', () => {
            this.showBatchPreview();
        });
        
        // Recherche
        document.getElementById('searchAnalyses')?.addEventListener('input', (e) => {
            this.filterAnalysesTable(e.target.value);
        });
    }
    
    startRealTimeUpdates() {
        // Mise à jour des métriques temps réel toutes les 5 secondes
        this.updateInterval = setInterval(() => {
            this.updateRealTimeMetrics();
            this.updatePerformanceChart();
        }, 5000);
        
        // Animation fluide pour les indicateurs
        this.animateMetrics();
    }
    
    updateRealTimeMetrics() {
        // Simulation de métriques temps réel
        const cpuUsage = Math.floor(Math.random() * 30) + 50; // 50-80%
        const ramUsage = Math.floor(Math.random() * 25) + 45; // 45-70%
        
        document.getElementById('cpu-usage').textContent = cpuUsage + '%';
        document.getElementById('ram-usage').textContent = ramUsage + '%';
        
        // Mise à jour des compteurs de correction
        const pending = Math.max(0, 23 - Math.floor(Math.random() * 5));
        const active = Math.floor(Math.random() * 3);
        const completed = 856 + Math.floor(Math.random() * 10);
        
        document.getElementById('pendingCorrections').textContent = pending;
        document.getElementById('activeCorrections').textContent = active;
        document.getElementById('completedCorrections').textContent = completed;
    }
    
    startBatchAnalysis() {
        this.showProgress('🔍 Analyse complète en cours...');
        
        setTimeout(() => {
            this.hideProgress();
            this.showAlert('success', '✅ Analyse terminée ! 38 nouveaux problèmes détectés.');
            this.updateData();
        }, 3000);
    }
    
    startBatchCorrection() {
        this.showProgress('🔧 Application des corrections...');
        
        let progress = 0;
        const interval = setInterval(() => {
            progress += Math.random() * 15;
            if (progress >= 100) {
                progress = 100;
                clearInterval(interval);
                this.hideProgress();
                this.showAlert('success', '🎉 23 corrections appliquées avec succès ! Backup créé.');
            }
            this.updateProgress(progress, `Correction ${Math.floor(progress/100*23)}/23`);
        }, 200);
    }
    
    showBatchPreview() {
        this.showAlert('info', '👁️ Aperçu: 23 corrections prêtes (15 sécurité, 5 performance, 3 documentation)');
    }
    
    showProgress(text) {
        const progressContainer = document.getElementById('batchProgress');
        const progressText = document.getElementById('progressText');
        
        if (progressContainer && progressText) {
            progressText.textContent = text;
            progressContainer.style.display = 'block';
        }
    }
    
    updateProgress(percent, text) {
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');
        
        if (progressFill) progressFill.style.width = percent + '%';
        if (progressText) progressText.textContent = text;
    }
    
    hideProgress() {
        const progressContainer = document.getElementById('batchProgress');
        if (progressContainer) {
            progressContainer.style.display = 'none';
        }
    }
    
    showAlert(type, message) {
        const alertsContainer = document.getElementById('systemAlerts');
        if (!alertsContainer) return;
        
        const alert = document.createElement('div');
        alert.className = `alert alert-${type}`;
        alert.innerHTML = `
            <span class="alert-message">${message}</span>
            <button class="alert-close" onclick="this.parentElement.remove()">×</button>
        `;
        
        alertsContainer.appendChild(alert);
        
        // Auto-suppression après 5 secondes
        setTimeout(() => {
            if (alert.parentElement) {
                alert.remove();
            }
        }, 5000);
    }
    
    generateTimeLabels(count, unit = 'hours') {
        const labels = [];
        const now = new Date();
        
        for (let i = count - 1; i >= 0; i--) {
            const time = new Date(now);
            if (unit === 'hours') {
                time.setHours(time.getHours() - i);
                labels.push(time.getHours() + 'h');
            } else if (unit === 'minutes') {
                time.setMinutes(time.getMinutes() - i * 5);
                labels.push(time.getMinutes() + 'm');
            }
        }
        
        return labels;
    }
    
    generateRandomData(count, min, max) {
        return Array.from({ length: count }, () => 
            Math.floor(Math.random() * (max - min + 1)) + min
        );
    }
    
    loadInitialData() {
        // Chargement des données du tableau d'analyses
        this.updateAnalysesTable();
    }
    
    updateAnalysesTable() {
        const tbody = document.getElementById('analysesTableBody');
        if (!tbody) return;
        
        // Données d'exemple pour le tableau
        const analyses = [
            {
                file: 'AccountController.cls',
                severity: 'critical',
                type: 'Injection SOQL',
                description: 'Requête SOQL non sécurisée ligne 45',
                status: 'pending',
                line: 45
            },
            {
                file: 'LeadTrigger.trigger',
                severity: 'high',
                type: 'Performance',
                description: 'Boucle non optimisée sur collection',
                status: 'corrected',
                line: 12
            },
            {
                file: 'OpportunityService.cls',
                severity: 'medium',
                type: 'Documentation',
                description: 'Méthode sans documentation JavaDoc',
                status: 'pending',
                line: 78
            },
            {
                file: 'ContactHandler.cls',
                severity: 'high',
                type: 'Sécurité',
                description: 'Validation des permissions manquante',
                status: 'reviewing',
                line: 34
            },
            {
                file: 'CustomClass.cls',
                severity: 'low',
                type: 'Style',
                description: 'Convention de nommage non respectée',
                status: 'ignored',
                line: 156
            }
        ];
        
        tbody.innerHTML = analyses.map(analysis => `
            <tr class="analysis-row" data-severity="${analysis.severity}">
                <td class="file-cell">
                    <span class="file-icon">📄</span>
                    <span class="file-name">${analysis.file}</span>
                    <span class="line-number">:${analysis.line}</span>
                </td>
                <td>
                    <span class="severity-badge ${analysis.severity}">${this.getSeverityLabel(analysis.severity)}</span>
                </td>
                <td class="type-cell">${analysis.type}</td>
                <td class="description-cell">${analysis.description}</td>
                <td>
                    <span class="status-badge ${analysis.status}">${this.getStatusLabel(analysis.status)}</span>
                </td>
                <td class="actions-cell">
                    <button class="action-btn btn-fix" title="Corriger">🔧</button>
                    <button class="action-btn btn-preview" title="Aperçu">👁️</button>
                    <button class="action-btn btn-ignore" title="Ignorer">❌</button>
                </td>
            </tr>
        `).join('');
    }
    
    getSeverityLabel(severity) {
        const labels = {
            critical: 'CRITIQUE',
            high: 'ÉLEVÉE',
            medium: 'MOYENNE',
            low: 'FAIBLE'
        };
        return labels[severity] || severity.toUpperCase();
    }
    
    getStatusLabel(status) {
        const labels = {
            pending: 'En attente',
            corrected: 'Corrigé',
            reviewing: 'En révision',
            ignored: 'Ignoré'
        };
        return labels[status] || status;
    }
    
    animateMetrics() {
        // Animation des compteurs
        const animateNumber = (element, target, duration = 1000) => {
            const start = parseInt(element.textContent) || 0;
            const range = target - start;
            const startTime = performance.now();
            
            const step = (currentTime) => {
                const elapsed = currentTime - startTime;
                const progress = Math.min(elapsed / duration, 1);
                const ease = 1 - Math.pow(1 - progress, 3); // easeOutCubic
                
                element.textContent = Math.floor(start + range * ease);
                
                if (progress < 1) {
                    requestAnimationFrame(step);
                }
            };
            
            requestAnimationFrame(step);
        };
        
        // Animation des métriques principales après un délai
        setTimeout(() => {
            const metrics = document.querySelectorAll('.metric-value');
            metrics.forEach((metric, index) => {
                const targets = [1247, 346, 892, 4.7];
                if (targets[index]) {
                    animateNumber(metric, targets[index], 2000);
                }
            });
        }, 500);
    }
    
    refreshAllData() {
        this.showAlert('info', '🔄 Actualisation des données...');
        
        // Simulation de rechargement
        setTimeout(() => {
            this.updateRealTimeMetrics();
            this.updateCharts();
            this.updateAnalysesTable();
            this.showAlert('success', '✅ Données actualisées !');
        }, 1500);
    }
    
    updateCharts() {
        // Mise à jour de tous les graphiques avec nouvelles données
        if (this.charts.trends) {
            this.charts.trends.data.datasets.forEach(dataset => {
                dataset.data = this.generateRandomData(24, 5, 15);
            });
            this.charts.trends.update();
        }
        
        if (this.charts.performance) {
            this.charts.performance.data.datasets.forEach(dataset => {
                dataset.data = this.generateRandomData(20, 3, 8);
            });
            this.charts.performance.update();
        }
    }
    
    exportDashboardData() {
        this.showAlert('info', '📊 Export en cours...');
        
        // Simulation d'export
        setTimeout(() => {
            this.showAlert('success', '📄 Rapport exporté : ApexGuru_Dashboard_' + new Date().toISOString().split('T')[0] + '.pdf');
        }, 2000);
    }
    
    destroy() {
        if (this.updateInterval) {
            clearInterval(this.updateInterval);
        }
        if (this.animationFrame) {
            cancelAnimationFrame(this.animationFrame);
        }
    }
}

// Initialisation automatique
document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('dashboard-container')) {
        window.apexGuruDashboard = new ApexGuruDashboard();
    }
});