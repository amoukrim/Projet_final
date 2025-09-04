# 🚀 Procédure Complète de Lancement d'ApexGuru

## 📖 Vue d'Ensemble

Ce document décrit les **deux méthodes principales** pour lancer ApexGuru selon vos besoins et votre environnement. Chaque méthode a ses avantages spécifiques.

**Version :** 1.1.0  
**Date :** 28 Août 2025  
**Systèmes :** Linux, macOS, Windows  

---

## 🔧 Prérequis Système

### Minimum Requis
- **Python** : 3.8 ou supérieur
- **RAM** : 4GB minimum
- **CPU** : Multi-core recommandé
- **Stockage** : 500MB pour l'application

### Vérification Préalable
```bash
# Vérifier Python
python --version
# ou
python3 --version

# Vérifier pip
pip --version
```

---

## 🌐 **OPTION 1 : Interface Streamlit-like (Recommandé)**

### Description
Interface moderne **style Streamlit** avec navigation par sidebar et design responsive. **Ultra-rapide** sans dépendances Streamlit avec toutes les fonctionnalités modernes intégrées.

### ✅ Avantages
- **Interface Streamlit-like** moderne et intuitive
- **Navigation par sidebar** avec 7 pages fonctionnelles
- **Démarrage instantané** (< 2 secondes)
- **Design responsive** avec métriques temps réel
- **RAG intégré** avec recherche interactive
- **Webhooks** et monitoring temps réel
- **APIs REST** complètes
- **Aucune dépendance** Streamlit requise

### 🚀 Procédure de Lancement

#### Option A : Lancement Automatique avec PMD (Recommandé Windows)
```bat
# Lancement complet avec configuration PMD automatique
launch_apexguru_complete.bat
```

#### Option B : Lancement Manuel

##### 1. Configuration PMD (Prérequis)
```bat
# Windows - Configuration des variables d'environnement PMD
setup_pmd_env.bat
```

##### 2. Création de l'Environnement
```bash
# Linux/macOS
python3 -m venv apexguru_env
source apexguru_env/bin/activate

# Windows
python -m venv apexguru_env
apexguru_env\Scripts\activate
```

##### 3. Installation des Dépendances de Base
```bash
# Mise à jour pip
pip install --upgrade pip

# Dépendance système obligatoire
pip install psutil

# Dépendances RAG optionnelles (recommandées)
pip install numpy sentence-transformers faiss-cpu
```

##### 4. Lancement du Serveur
```bash
# Démarrage interface Streamlit-like
python streamlit_like_server.py
```

#### 4. Vérification du Démarrage
```
✅ Sortie attendue :
🚀 Démarrage d'ApexGuru (Interface Streamlit-like)
============================================================
✨ Fonctionnalités:
📊 Interface moderne style Streamlit
📋 Navigation par sidebar
🔄 Métriques temps réel
🎨 Design responsive
🧠 Intégration RAG
============================================================
🌐 Serveur disponible sur: http://localhost:5000
📍 Pages disponibles:
  • http://localhost:5000/ (Accueil)
  • http://localhost:5000/upload (Upload & Audit)
  • http://localhost:5000/monitoring (Monitoring)
  • http://localhost:5000/history (Historique)
  • http://localhost:5000/webhooks (Webhooks)
  • http://localhost:5000/rag_test (Test RAG)
  • http://localhost:5000/config (Configuration)
============================================================
✅ Serveur démarré - Interface Streamlit-like prête!
```

#### 5. Accès à l'Interface
```bash
# Ouvrir dans le navigateur
http://localhost:5000
```

### 📄 Pages Disponibles (Interface Streamlit-like)
- **🏠 Accueil** : `http://localhost:5000/` - Dashboard principal avec métriques
- **📤 Upload & Audit** : `http://localhost:5000/upload` - Interface d'upload avec configuration
- **📊 Monitoring** : `http://localhost:5000/monitoring` - Monitoring temps réel avec graphiques
- **📋 Historique** : `http://localhost:5000/history` - Historique détaillé des audits
- **🔗 Webhooks** : `http://localhost:5000/webhooks` - Gestion des notifications
- **🧠 Test RAG** : `http://localhost:5000/rag_test` - Recherche interactive RAG
- **⚙️ Configuration** : `http://localhost:5000/config` - Configuration système

### 🔧 APIs Intégrées
```bash
# Statut système
GET http://localhost:5000/api/system_status

# Historique audits
GET http://localhost:5000/api/audit_history

# RAG Status
GET http://localhost:5000/api/rag/status

# Recherche RAG
GET http://localhost:5000/api/rag/search?q=injection%20soql

# Métriques RAG
GET http://localhost:5000/api/rag/metrics
```

### 📋 Nouveaux Fichiers de Configuration PMD

#### `setup_pmd_env.bat` - Configuration Variables PMD
- **Fonction** : Configure automatiquement toutes les variables d'environnement PMD
- **Contenu** :
  - Variables PMD (PMD_HOME, PMD_EXECUTABLE, PMD_VERSION)
  - Configuration performance (threads, mémoire Java)
  - Rulesets Apex spécialisés (sécurité, performance, qualité)
  - Création automatique des répertoires de travail
  - Vérification installation PMD
  - Instructions téléchargement si PMD manquant

#### `launch_apexguru_complete.bat` - Lancement Intégré
- **Fonction** : Script de lancement complet avec PMD pré-configuré
- **Étapes automatiques** :
  1. Exécution `setup_pmd_env.bat`
  2. Vérification environnement Python
  3. Gestion environnement virtuel
  4. Installation dépendances automatique
  5. Vérifications pré-lancement
  6. Démarrage ApexGuru avec PMD intégré

---

## 🌐 **OPTION 2 : Serveur Flask Complet (Fonctionnalités Avancées)**

### Description
Application Flask complète avec **système multi-agents intégré** et fonctionnalités d'audit avancées. Idéal pour utilisation en production avec analyses complètes.

### ✅ Avantages
- **Multi-agents** : Audit, correction, documentation, tests
- **Traitement parallèle** : 6-8 workers simultanés
- **Upload ZIP** : Interface d'upload complète
- **Rapports détaillés** : PDF, Excel export
- **Base de données** : SQLite intégrée
- **Analyses complètes** : Sécurité, qualité, performance

### 🚀 Procédure de Lancement

#### 1. Création de l'Environnement
```bash
# Linux/macOS
python3 -m venv apexguru_env
source apexguru_env/bin/activate

# Windows
python -m venv apexguru_env
apexguru_env\Scripts\activate
```

#### 2. Installation des Dépendances Complètes
```bash
# Mise à jour pip
pip install --upgrade pip

# Dépendances Flask et web
pip install flask werkzeug

# Dépendances base de données
pip install sqlite3

# Dépendances système
pip install psutil

# Dépendances RAG (optionnelles)
pip install numpy sentence-transformers faiss-cpu

# Dépendances export (optionnelles)
pip install openpyxl jinja2
```

#### 3. Choix du Point d'Entrée

##### Option 2A : Application Flask Multi-Agents
```bash
python app.py
```

##### Option 2B : Application Flask Complète
```bash
python main.py
```

#### 4. Vérification du Démarrage
```
✅ Sortie attendue (Flask) :
* Running on http://127.0.0.1:5000
* Debug mode: off
WARNING: This is a development server. Do not use it in a production deployment.
```

#### 5. Accès à l'Interface
```bash
# Interface Flask
http://localhost:5000
```

### 📄 Fonctionnalités Flask
- **Upload de projets** : Interface ZIP upload
- **Audit complet** : Multi-agents parallèles
- **Rapports détaillés** : Génération PDF/Excel
- **Dashboard avancé** : Métriques temps réel
- **Historique complet** : Base SQLite
- **Export de données** : Multiple formats

---

## ⚖️ Comparaison des Options

| Critère | Interface Streamlit-like | Serveur Flask Complet |
|---------|----------------------|----------------------|
| **Démarrage** | ⚡ Instantané (< 2s) | 🕐 Standard (5-10s) |
| **PMD Intégration** | 🔧 Auto-configuré | ⚙️ Manuel |
| **Dépendances** | ✅ Minimales | 📦 Multiples |
| **Stabilité** | 🛡️ Maximale | 🔧 Dépend des dépendances |
| **Interface** | 🎨 Style Streamlit + Sidebar | 📊 Classique + Upload |
| **Performance** | 🚀 3x plus rapide | ⚙️ Standard Flask |
| **Fonctionnalités** | 📋 Monitoring + APIs | 🔍 Audit + Multi-agents |
| **Complexité** | 🟢 Simple | 🟠 Avancée |
| **Usage recommandé** | Démonstration, Tests | Production, Audit complet |

---

## 🎯 Guide de Choix

### ✅ **Utilisez l'Interface Streamlit-like si :**
- Vous voulez une **interface moderne** style Streamlit
- Vous préférez la **navigation par sidebar**
- Vous voulez **tester rapidement** sans installer Streamlit
- Vous avez besoin d'une **interface responsive** avec métriques
- Vous voulez éviter les **problèmes de dépendances**
- Vous priorisez l'**expérience utilisateur** moderne
- Vous voulez **PMD pré-configuré** automatiquement

### ✅ **Utilisez le Serveur Flask Complet si :**
- Vous voulez faire des **audits complets** de projets
- Vous avez besoin d'**upload de fichiers ZIP**
- Vous voulez les **rapports détaillés** PDF/Excel
- Vous utilisez les **fonctionnalités multi-agents**
- Vous gérez un **environnement de production**

---

## 🛠️ Dépannage Commun

### Problème : Port 5000 déjà utilisé
```bash
# Vérifier quel processus utilise le port
netstat -tulpn | grep :5000

# Tuer le processus (Linux/macOS)
pkill -f "python.*streamlit_like_server"

# Ou changer de port (modification du code)
PORT = 5001  # Dans streamlit_like_server.py
```

### Problème : Dépendances manquantes
```bash
# Installer les dépendances manquantes
pip install package_name

# Ou ignorer et utiliser le mode dégradé
# Le serveur démarrera avec fonctionnalités limitées
```

### Problème : Erreur d'import RAG
```bash
# Mode dégradé automatique
# Le serveur fonctionne sans RAG si les dépendances manquent
pip install sentence-transformers faiss-cpu  # Pour activer RAG
```

### Problème : Erreur de permissions
```bash
# Linux/macOS - Donner les permissions d'exécution
chmod +x simple_server.py
chmod +x app.py
chmod +x main.py
```

---

## 🔄 Arrêt et Redémarrage

### Arrêt Normal
```bash
# Dans le terminal du serveur
Ctrl + C

# Désactiver l'environnement
deactivate
```

### Redémarrage
```bash
# Réactiver l'environnement
source apexguru_env/bin/activate  # Linux/macOS
# ou
apexguru_env\Scripts\activate     # Windows

# Relancer le serveur choisi
python streamlit_like_server.py
# ou
python app.py
```

---

## 📊 Monitoring et Logs

### Logs Serveur HTTP
```
🌐 Serveur disponible sur: http://localhost:5000
[15:30:45] "GET / HTTP/1.1" 200 -
[15:30:46] "GET /api/system_status HTTP/1.1" 200 -
```

### Logs Flask
```
127.0.0.1 - - [26/Aug/2025 15:30:45] "GET / HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [26/Aug/2025 15:30:45] "GET / HTTP/1.1" 200 -
```

---

## 🚀 Configuration Avancée

### Variables d'Environnement

#### Variables Générales
```bash
# Port personnalisé
export APEXGURU_PORT=8080

# URLs Webhook
export APEXGURU_WEBHOOK_URLS="https://votre-webhook.com/apexguru"

# Timeout webhook
export APEXGURU_WEBHOOK_TIMEOUT=30

# Workers parallèles
export APEXGURU_MAX_WORKERS=8
```

#### Variables PMD (Windows)
```bat
# Configuration PMD automatique
set PMD_HOME=tools\pmd
set PMD_THREADS=6
set PMD_JAVA_OPTS=-Xmx2048m -Xms512m
set PMD_RULESETS_APEX=apex-bestpractices,apex-security,apex-performance
set APEXGURU_PMD_ENABLED=true
```

#### Installation PMD
```bash
# Si PMD n'est pas installé, téléchargez depuis:
# https://github.com/pmd/pmd/releases/download/pmd_releases%2F7.0.0/pmd-dist-7.0.0-bin.zip
# Extrayez dans: tools/pmd/
```

### Configuration Fichier
```python
# Dans le fichier de configuration
CONFIG = {
    'server_port': 5000,
    'webhook_enabled': True,
    'rag_enabled': True,
    'max_file_size': 100 * 1024 * 1024,  # 100MB
    'parallel_workers': 6
}
```

---

## ✅ Checklist de Démarrage

### Avant le Lancement
- [ ] Python 3.8+ installé
- [ ] Environnement virtuel créé et activé
- [ ] Dépendances de base installées
- [ ] Port 5000 disponible
- [ ] Permissions fichiers OK

### Après le Lancement
- [ ] Serveur démarre sans erreur
- [ ] Interface accessible sur http://localhost:5000
- [ ] APIs répondent correctement
- [ ] RAG fonctionne (si dépendances installées)
- [ ] Monitoring temps réel actif

### Validation Fonctionnelle
- [ ] Pages de navigation accessibles
- [ ] Boutons APIs fonctionnent
- [ ] Recherche base de connaissances active
- [ ] Webhooks configurables
- [ ] Statut système en temps réel

---

## 🎯 Prochaines Étapes

Une fois ApexGuru lancé avec succès :

1. **Explorez l'interface** : Naviguez entre les pages
2. **Testez les APIs** : Utilisez les boutons intégrés
3. **Configurez les webhooks** : Ajoutez vos URLs de notification
4. **Testez le RAG** : Recherchez dans la base de connaissances Apex
5. **Uploadez un projet** : (Serveur Flask) Pour audit complet

---

**🚀 ApexGuru est maintenant prêt à utiliser !**

*Procédure mise à jour le 28 Août 2025 - Nouvelle interface Streamlit-like*