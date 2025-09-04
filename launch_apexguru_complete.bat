@echo off
REM ================================================================
REM Script de lancement complet ApexGuru avec configuration PMD
REM Version: 1.1.0 - Interface Streamlit-like avec PMD intégré
REM ================================================================

title ApexGuru - Lancement Complet avec PMD

echo.
echo ================================================================
echo 🚀 APEXGURU - LANCEMENT COMPLET AVEC PMD
echo ================================================================
echo Version: 1.1.0
echo Interface: Streamlit-like avec PMD intégré
echo ================================================================
echo.

REM ================================================================
REM ÉTAPE 1: CONFIGURATION DES VARIABLES PMD
REM ================================================================

echo 📋 ÉTAPE 1/4: Configuration des variables d'environnement PMD...
echo.

REM Appel du script de configuration PMD
if exist "setup_pmd_env.bat" (
    echo 🔧 Exécution de la configuration PMD...
    call setup_pmd_env.bat
    echo.
    echo ✅ Configuration PMD terminée!
) else (
    echo ⚠️ Fichier setup_pmd_env.bat non trouvé!
    echo    Les variables PMD seront configurées manuellement...
    
    REM Configuration PMD minimale
    set "PMD_HOME=%~dp0tools\pmd"
    set "PMD_EXECUTABLE=%PMD_HOME%\bin\pmd.bat"
    set "PMD_CACHE_DIR=%~dp0cache\pmd_cache"
    set "PMD_THREADS=6"
    set "APEXGURU_PMD_ENABLED=true"
    
    echo ✅ Configuration PMD minimale appliquée
)

echo.

REM ================================================================
REM ÉTAPE 2: VÉRIFICATION DE L'ENVIRONNEMENT PYTHON
REM ================================================================

echo 📋 ÉTAPE 2/4: Vérification de l'environnement Python...
echo.

REM Vérification Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python non trouvé! Veuillez installer Python 3.8+
    echo 📥 Téléchargement: https://www.python.org/downloads/
    pause
    exit /b 1
) else (
    echo ✅ Python détecté:
    python --version
)

REM Vérification pip
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ pip non trouvé! Réinstallez Python avec pip
    pause
    exit /b 1
) else (
    echo ✅ pip détecté:
    pip --version
)

echo.

REM ================================================================
REM ÉTAPE 3: ACTIVATION ENVIRONNEMENT VIRTUEL ET DÉPENDANCES
REM ================================================================

echo 📋 ÉTAPE 3/4: Gestion de l'environnement virtuel...
echo.

REM Vérification/création environnement virtuel
if exist "apexguru_env\Scripts\activate.bat" (
    echo 📦 Environnement virtuel trouvé
    echo 🔄 Activation...
    call apexguru_env\Scripts\activate.bat
    echo ✅ Environnement virtuel activé
) else (
    echo 📦 Création de l'environnement virtuel...
    python -m venv apexguru_env
    if %errorlevel% neq 0 (
        echo ❌ Erreur création environnement virtuel
        pause
        exit /b 1
    )
    echo ✅ Environnement virtuel créé
    
    echo 🔄 Activation...
    call apexguru_env\Scripts\activate.bat
    echo ✅ Environnement virtuel activé
    
    echo 📥 Installation des dépendances de base...
    pip install --upgrade pip
    pip install psutil
    
    echo 📥 Installation des dépendances RAG (optionnelles)...
    pip install numpy sentence-transformers faiss-cpu 2>nul
    if %errorlevel% equ 0 (
        echo ✅ Dépendances RAG installées
    ) else (
        echo ⚠️ Dépendances RAG non installées (mode dégradé)
    )
)

echo.

REM ================================================================
REM ÉTAPE 4: VÉRIFICATIONS PRÉ-LANCEMENT
REM ================================================================

echo 📋 ÉTAPE 4/4: Vérifications pré-lancement...
echo.

REM Vérification fichier principal
if not exist "streamlit_like_server.py" (
    echo ❌ Fichier streamlit_like_server.py non trouvé!
    echo 📁 Vérifiez que vous êtes dans le bon répertoire
    pause
    exit /b 1
) else (
    echo ✅ Fichier principal trouvé
)

REM Vérification port 5000
netstat -an | find "5000" >nul 2>&1
if %errorlevel% equ 0 (
    echo ⚠️ Port 5000 potentiellement occupé
    echo 🔄 Tentative de libération...
    taskkill /f /im python.exe >nul 2>&1
    timeout /t 2 >nul
) else (
    echo ✅ Port 5000 disponible
)

REM Création des répertoires nécessaires
echo 📁 Création des répertoires de travail...
if not exist "database" mkdir database
if not exist "cache" mkdir cache
if not exist "logs" mkdir logs
if not exist "temp" mkdir temp
if not exist "reports" mkdir reports
if not exist "tools" mkdir tools
echo ✅ Répertoires créés/vérifiés

echo.

REM ================================================================
REM LANCEMENT APEXGURU
REM ================================================================

echo ================================================================
echo 🚀 LANCEMENT D'APEXGURU
echo ================================================================
echo Interface: Streamlit-like avec navigation sidebar
echo PMD: %APEXGURU_PMD_ENABLED%
echo Port: 5000
echo URL: http://localhost:5000
echo ================================================================
echo.

echo 🎯 Démarrage du serveur ApexGuru...
echo.

REM Variables d'environnement pour ApexGuru
set "APEXGURU_PORT=5000"
set "APEXGURU_INTERFACE=streamlit-like"
set "APEXGURU_PMD_INTEGRATION=enabled"

REM Lancement avec gestion d'erreur
python streamlit_like_server.py
set "launch_result=%errorlevel%"

echo.

REM ================================================================
REM GESTION POST-LANCEMENT
REM ================================================================

if %launch_result% neq 0 (
    echo ================================================================
    echo ❌ ERREUR DE LANCEMENT
    echo ================================================================
    echo Le serveur ApexGuru a rencontré une erreur
    echo Code d'erreur: %launch_result%
    echo.
    echo 🔧 Solutions possibles:
    echo 1. Vérifiez les dépendances: pip install psutil
    echo 2. Vérifiez que le port 5000 est libre
    echo 3. Relancez en tant qu'administrateur
    echo 4. Consultez les logs dans le dossier logs/
    echo ================================================================
) else (
    echo ================================================================
    echo ✅ ARRÊT NORMAL DU SERVEUR
    echo ================================================================
    echo ApexGuru s'est arrêté normalement
    echo.
    echo 📊 Logs disponibles dans: logs/
    echo 📄 Rapports générés dans: reports/
    echo 💾 Cache PMD dans: cache/pmd_cache/
    echo ================================================================
)

echo.
echo 🔄 Désactivation de l'environnement virtuel...
deactivate 2>nul

echo.
echo 👋 Merci d'avoir utilisé ApexGuru!
echo.

pause