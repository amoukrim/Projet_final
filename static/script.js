// ApexGuru - JavaScript principal pour l'interface utilisateur

// Configuration globale
const ApexGuru = {
    // URLs de l'API
    api: {
        upload: '/upload',
        startAudit: '/start_audit',
        taskStatus: (taskId) => `/task_status/${taskId}`,
        results: (taskId) => `/results/${taskId}`,
        downloadReport: (taskId) => `/download_report/${taskId}`,
        downloadCode: (taskId) => `/download_corrected_code/${taskId}`,
        systemStatus: '/api/system_status'
    },
    
    // État de l'application
    state: {
        currentTask: null,
        pollingInterval: null,
        uploadedFile: null
    },
    
    // Configuration
    config: {
        pollInterval: 2000, // 2 secondes
        maxFileSize: 100 * 1024 * 1024, // 100MB
        allowedExtensions: ['.zip'],
        progressUpdateInterval: 500
    }
};

// Initialisation de l'application
document.addEventListener('DOMContentLoaded', function() {
    ApexGuru.init();
});

// Méthodes principales
ApexGuru.init = function() {
    console.log('Initialisation d\'ApexGuru...');
    
    // Configuration des gestionnaires d'événements
    this.setupEventListeners();
    
    // Configuration du drag & drop
    this.setupDragAndDrop();
    
    // Vérification du statut système
    this.checkSystemStatus();
    
    // Configuration des tooltips et validations
    this.setupFormValidation();
    
    console.log('ApexGuru initialisé avec succès');
};

ApexGuru.setupEventListeners = function() {
    // Gestionnaire de soumission de fichier
    const uploadForm = document.getElementById('upload-form');
    if (uploadForm) {
        uploadForm.addEventListener('submit', this.handleFileUpload.bind(this));
        console.log('✅ Gestionnaire upload attaché');
    }
    
    // Gestionnaire de démarrage d'audit
    const auditForm = document.getElementById('audit-form');
    if (auditForm) {
        auditForm.addEventListener('submit', this.handleStartAudit.bind(this));
        console.log('✅ Gestionnaire audit attaché');
    }
    
    // Gestionnaire de sélection de fichier
    const fileInput = document.getElementById('file-input');
    if (fileInput) {
        fileInput.addEventListener('change', this.handleFileSelection.bind(this));
    }
    
    // Gestionnaires de boutons
    document.addEventListener('click', (e) => {
        if (e.target.matches('.btn-download-report')) {
            e.preventDefault();
            const taskId = e.target.getAttribute('data-task-id');
            this.downloadReport(taskId);
        }
        
        if (e.target.matches('.btn-download-code')) {
            e.preventDefault();
            const taskId = e.target.getAttribute('data-task-id');
            this.downloadCorrectedCode(taskId);
        }
        
        if (e.target.matches('.btn-retry')) {
            e.preventDefault();
            location.reload();
        }
        
        // Gestionnaire pour le bouton "Sélectionner un fichier"
        if (e.target.matches('.btn-upload') && e.target.textContent.includes('Sélectionner')) {
            e.preventDefault();
            document.getElementById('file-input').click();
        }
    });
    
    // Gestionnaire de redimensionnement
    window.addEventListener('resize', this.handleResize.bind(this));
};

ApexGuru.setupDragAndDrop = function() {
    const dropZone = document.getElementById('drop-zone');
    if (!dropZone) return;
    
    // Prévention des comportements par défaut
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, this.preventDefaults, false);
        document.body.addEventListener(eventName, this.preventDefaults, false);
    });
    
    // Effet visuel pendant le drag
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add('dragover');
        }, false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('dragover');
        }, false);
    });
    
    // Gestion du drop
    dropZone.addEventListener('drop', this.handleFileDrop.bind(this), false);
    
    // Clic sur la zone de drop
    dropZone.addEventListener('click', () => {
        document.getElementById('file-input').click();
    });
};

ApexGuru.preventDefaults = function(e) {
    e.preventDefault();
    e.stopPropagation();
};

ApexGuru.handleFileDrop = function(e) {
    const files = Array.from(e.dataTransfer.files);
    
    if (files.length > 1) {
        this.showAlert('Veuillez sélectionner un seul fichier ZIP.', 'warning');
        return;
    }
    
    if (files.length === 1) {
        this.processSelectedFile(files[0]);
    }
};

ApexGuru.handleFileSelection = function(e) {
    const file = e.target.files[0];
    if (file) {
        this.processSelectedFile(file);
    }
};

ApexGuru.processSelectedFile = function(file) {
    // Validation du fichier
    const validation = this.validateFile(file);
    if (!validation.isValid) {
        this.showAlert(validation.message, 'error');
        return;
    }
    
    // Mise à jour de l'interface
    this.updateFileDisplay(file);
    this.state.uploadedFile = file;
    
    // Activation du bouton de soumission
    const submitButton = document.querySelector('.btn-upload');
    if (submitButton) {
        submitButton.disabled = false;
        submitButton.textContent = 'Analyser le fichier';
    }
};

ApexGuru.validateFile = function(file) {
    const result = { isValid: true, message: '' };
    
    // Vérification de l'extension
    const extension = '.' + file.name.split('.').pop().toLowerCase();
    if (!this.config.allowedExtensions.includes(extension)) {
        result.isValid = false;
        result.message = `Extension non supportée. Extensions autorisées: ${this.config.allowedExtensions.join(', ')}`;
        return result;
    }
    
    // Vérification de la taille
    if (file.size > this.config.maxFileSize) {
        result.isValid = false;
        result.message = `Fichier trop volumineux. Taille maximale: ${this.formatFileSize(this.config.maxFileSize)}`;
        return result;
    }
    
    // Vérification du type MIME
    const allowedTypes = ['application/zip', 'application/x-zip-compressed'];
    if (!allowedTypes.includes(file.type)) {
        console.warn(`Type MIME non standard: ${file.type}`);
    }
    
    return result;
};

ApexGuru.updateFileDisplay = function(file) {
    const fileName = document.getElementById('file-name');
    const fileSize = document.getElementById('file-size');
    const fileIcon = document.getElementById('file-icon');
    
    if (fileName) fileName.textContent = file.name;
    if (fileSize) fileSize.textContent = this.formatFileSize(file.size);
    if (fileIcon) fileIcon.innerHTML = '📁'; // Icône de fichier
    
    // Mise à jour du texte de la zone de drop
    const dropZoneText = document.querySelector('.file-text');
    if (dropZoneText) {
        dropZoneText.innerHTML = `
            <strong>${file.name}</strong><br>
            <span class="text-sm text-muted">${this.formatFileSize(file.size)}</span>
        `;
    }
};

ApexGuru.handleFileUpload = function(e) {
    e.preventDefault();
    
    if (!this.state.uploadedFile) {
        this.showAlert('Veuillez sélectionner un fichier à analyser.', 'warning');
        return;
    }
    
    // Création du FormData
    const formData = new FormData();
    formData.append('file', this.state.uploadedFile);
    
    // Désactivation du formulaire
    this.setFormState(e.target, false);
    
    // Affichage du loader
    this.showProgressContainer('Upload en cours...');
    
    // Envoi du fichier
    fetch(this.api.upload, {
        method: 'POST',
        body: formData
    })
    .then(response => response.text())
    .then(html => {
        // Reset de l'état avant de changer la page
        this.hideProgressContainer();
        this.state.currentTask = null;
        this.state.pollingInterval = null;
        
        // Redirection vers la page de configuration
        document.body.innerHTML = html;
        
        // Réinitialisation complète pour la nouvelle page
        setTimeout(() => {
            this.init();
            console.log('Page de configuration chargée et initialisée');
        }, 100);
    })
    .catch(error => {
        console.error('Erreur upload:', error);
        this.showAlert('Erreur lors de l\'upload du fichier.', 'error');
        this.setFormState(e.target, true);
        this.hideProgressContainer();
    });
};

ApexGuru.handleStartAudit = function(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    
    // Désactivation du formulaire
    this.setFormState(e.target, false);
    
    // Affichage du progress
    this.showProgressContainer('Démarrage de l\'audit...');
    
    // Démarrage de l'audit
    fetch(this.api.startAudit, {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            this.state.currentTask = data.task_id;
            this.startProgressPolling();
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    })
    .catch(error => {
        console.error('Erreur démarrage audit:', error);
        this.showAlert('Erreur lors du démarrage de l\'audit.', 'error');
        this.setFormState(e.target, true);
        this.hideProgressContainer();
    });
};

ApexGuru.startProgressPolling = function() {
    if (!this.state.currentTask) return;
    
    this.updateProgress(0, 'Initialisation...');
    
    this.state.pollingInterval = setInterval(() => {
        this.checkTaskStatus();
    }, this.config.pollInterval);
    
    // Timeout de sécurité (30 minutes)
    setTimeout(() => {
        if (this.state.pollingInterval) {
            this.stopProgressPolling();
            this.showAlert('Timeout: L\'audit prend plus de temps que prévu.', 'warning');
        }
    }, 30 * 60 * 1000);
};

ApexGuru.checkTaskStatus = function() {
    if (!this.state.currentTask) return;
    
    fetch(this.api.taskStatus(this.state.currentTask))
        .then(response => response.json())
        .then(data => {
            this.handleTaskUpdate(data);
        })
        .catch(error => {
            console.error('Erreur vérification statut:', error);
            // Continue le polling en cas d'erreur temporaire
        });
};

ApexGuru.handleTaskUpdate = function(data) {
    const status = data.status;
    const progress = data.progress || 0;
    
    switch (status) {
        case 'running':
            this.updateProgress(progress, this.getProgressMessage(progress));
            break;
            
        case 'completed':
            this.stopProgressPolling();
            this.updateProgress(100, 'Audit terminé avec succès!');
            setTimeout(() => {
                window.location.href = `/results/${this.state.currentTask}`;
            }, 1500);
            break;
            
        case 'error':
            this.stopProgressPolling();
            this.showAlert(`Erreur durant l'audit: ${data.error}`, 'error');
            this.hideProgressContainer();
            break;
            
        default:
            // État inconnu, continue le polling
            break;
    }
};

ApexGuru.stopProgressPolling = function() {
    if (this.state.pollingInterval) {
        clearInterval(this.state.pollingInterval);
        this.state.pollingInterval = null;
    }
};

ApexGuru.updateProgress = function(percentage, message) {
    const progressBar = document.querySelector('.progress-fill');
    const progressText = document.querySelector('.progress-text');
    const progressPercentage = document.querySelector('.progress-percentage');
    
    if (progressBar) {
        progressBar.style.width = `${percentage}%`;
    }
    
    if (progressText) {
        progressText.textContent = message;
    }
    
    if (progressPercentage) {
        progressPercentage.textContent = `${Math.round(percentage)}%`;
    }
};

ApexGuru.getProgressMessage = function(progress) {
    if (progress < 20) {
        return 'Analyse du code en cours...';
    } else if (progress < 50) {
        return 'Détection des problèmes...';
    } else if (progress < 70) {
        return 'Génération des corrections...';
    } else if (progress < 90) {
        return 'Création de la documentation...';
    } else {
        return 'Finalisation du rapport...';
    }
};

ApexGuru.showProgressContainer = function(initialMessage = 'Traitement en cours...') {
    let progressContainer = document.getElementById('progress-container');
    
    if (!progressContainer) {
        progressContainer = document.createElement('div');
        progressContainer.id = 'progress-container';
        progressContainer.className = 'progress-container fade-in';
        progressContainer.innerHTML = `
            <div class="progress-text">${initialMessage}</div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: 0%"></div>
            </div>
            <div class="progress-percentage">0%</div>
        `;
        
        const mainContent = document.querySelector('.main-content');
        if (mainContent) {
            mainContent.appendChild(progressContainer);
        }
    }
    
    progressContainer.style.display = 'block';
};

ApexGuru.hideProgressContainer = function() {
    const progressContainer = document.getElementById('progress-container');
    if (progressContainer) {
        progressContainer.style.display = 'none';
    }
};

ApexGuru.downloadReport = function(taskId) {
    this.showAlert('Téléchargement du rapport en cours...', 'info');
    
    const link = document.createElement('a');
    link.href = this.api.downloadReport(taskId);
    link.download = `apex_audit_report_${taskId}.html`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
};

ApexGuru.downloadCorrectedCode = function(taskId) {
    this.showAlert('Téléchargement du code corrigé en cours...', 'info');
    
    const link = document.createElement('a');
    link.href = this.api.downloadCode(taskId);
    link.download = `apex_corrected_code_${taskId}.zip`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
};

ApexGuru.checkSystemStatus = function() {
    fetch(this.api.systemStatus)
        .then(response => response.json())
        .then(data => {
            this.updateSystemStatus(data);
        })
        .catch(error => {
            console.warn('Impossible de récupérer le statut système:', error);
        });
};

ApexGuru.updateSystemStatus = function(status) {
    // Mise à jour des indicateurs de statut si présents
    const statusIndicator = document.getElementById('system-status');
    if (statusIndicator) {
        const isHealthy = status.models_loaded && status.memory_usage < 90;
        statusIndicator.className = `status-badge ${isHealthy ? 'success' : 'warning'}`;
        statusIndicator.textContent = isHealthy ? 'Système opérationnel' : 'Ressources limitées';
    }
};

ApexGuru.showAlert = function(message, type = 'info', duration = 5000) {
    // Suppression des alertes existantes
    const existingAlerts = document.querySelectorAll('.alert');
    existingAlerts.forEach(alert => alert.remove());
    
    // Création de la nouvelle alerte
    const alert = document.createElement('div');
    alert.className = `alert ${type} fade-in`;
    alert.innerHTML = `
        ${this.getAlertIcon(type)}
        <span>${message}</span>
        <button type="button" class="alert-close" onclick="this.parentElement.remove()">×</button>
    `;
    
    // Style pour le bouton de fermeture
    const style = document.createElement('style');
    style.textContent = `
        .alert { position: relative; display: flex; align-items: center; gap: 0.5rem; }
        .alert-close { 
            background: none; border: none; font-size: 1.25rem; 
            cursor: pointer; margin-left: auto; padding: 0; 
            width: 24px; height: 24px; display: flex; 
            align-items: center; justify-content: center; 
        }
        .alert-close:hover { opacity: 0.7; }
    `;
    document.head.appendChild(style);
    
    // Insertion de l'alerte
    const container = document.querySelector('.container') || document.body;
    container.insertBefore(alert, container.firstChild);
    
    // Auto-suppression
    if (duration > 0) {
        setTimeout(() => {
            if (alert.parentNode) {
                alert.remove();
            }
        }, duration);
    }
};

ApexGuru.getAlertIcon = function(type) {
    const icons = {
        'success': '✅',
        'warning': '⚠️',
        'error': '❌',
        'info': 'ℹ️'
    };
    return icons[type] || icons.info;
};

ApexGuru.setFormState = function(form, enabled) {
    const inputs = form.querySelectorAll('input, button, select, textarea');
    inputs.forEach(input => {
        input.disabled = !enabled;
    });
    
    if (enabled) {
        form.classList.remove('form-disabled');
    } else {
        form.classList.add('form-disabled');
    }
};

ApexGuru.setupFormValidation = function() {
    // Validation en temps réel des formulaires
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', (e) => {
            if (!this.validateForm(form)) {
                e.preventDefault();
            }
        });
        
        // Validation des champs individuels
        const inputs = form.querySelectorAll('input[required], select[required]');
        inputs.forEach(input => {
            input.addEventListener('blur', () => {
                this.validateField(input);
            });
        });
    });
};

ApexGuru.validateForm = function(form) {
    let isValid = true;
    const requiredFields = form.querySelectorAll('[required]');
    
    requiredFields.forEach(field => {
        if (!this.validateField(field)) {
            isValid = false;
        }
    });
    
    return isValid;
};

ApexGuru.validateField = function(field) {
    const value = field.value.trim();
    const isValid = value !== '';
    
    // Mise à jour visuelle
    if (isValid) {
        field.classList.remove('field-error');
        field.classList.add('field-valid');
    } else {
        field.classList.remove('field-valid');
        field.classList.add('field-error');
    }
    
    return isValid;
};

ApexGuru.handleResize = function() {
    // Adaptation responsive si nécessaire
    const isMobile = window.innerWidth < 768;
    document.body.classList.toggle('mobile', isMobile);
};

// Utilitaires
ApexGuru.formatFileSize = function(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

ApexGuru.formatDuration = function(seconds) {
    if (seconds < 60) {
        return `${Math.round(seconds)}s`;
    } else if (seconds < 3600) {
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = Math.round(seconds % 60);
        return `${minutes}m ${remainingSeconds}s`;
    } else {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        return `${hours}h ${minutes}m`;
    }
};

ApexGuru.debounce = function(func, wait, immediate) {
    let timeout;
    return function executedFunction() {
        const context = this;
        const args = arguments;
        const later = function() {
            timeout = null;
            if (!immediate) func.apply(context, args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func.apply(context, args);
    };
};

// Styles dynamiques pour les états de formulaire
const formStyles = `
    .form-disabled {
        opacity: 0.6;
        pointer-events: none;
    }
    
    .field-error {
        border-color: var(--error-color) !important;
        box-shadow: 0 0 0 3px rgba(245, 101, 101, 0.1) !important;
    }
    
    .field-valid {
        border-color: var(--success-color) !important;
        box-shadow: 0 0 0 3px rgba(72, 187, 120, 0.1) !important;
    }
    
    .mobile .results-grid {
        grid-template-columns: 1fr !important;
    }
    
    .mobile .issues-summary {
        grid-template-columns: repeat(2, 1fr) !important;
    }
`;

// Injection des styles
const styleSheet = document.createElement('style');
styleSheet.textContent = formStyles;
document.head.appendChild(styleSheet);

// Export pour utilisation externe si nécessaire
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ApexGuru;
}
