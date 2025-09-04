@echo off
REM ================================================================
REM Script de configuration des variables d'environnement PMD
REM pour ApexGuru - Analyse Statique Apex
REM ================================================================

echo 🔧 Configuration des variables d'environnement PMD pour ApexGuru...
echo.

REM ================================================================
REM VARIABLES PMD PRINCIPALES
REM ================================================================

REM Répertoire de base du projet
set "APEXGURU_BASE_DIR=%~dp0"
set "APEXGURU_BASE_DIR=%APEXGURU_BASE_DIR:~0,-1%"

REM Répertoire PMD
set "PMD_HOME=%APEXGURU_BASE_DIR%\tools\pmd"
set "PMD_BIN=%PMD_HOME%\bin"
set "PMD_LIB=%PMD_HOME%\lib"

REM Version PMD
set "PMD_VERSION=7.0.0"

REM Exécutable PMD pour Windows
set "PMD_EXECUTABLE=%PMD_BIN%\pmd.bat"

REM Cache PMD pour optimisation
set "PMD_CACHE_DIR=%APEXGURU_BASE_DIR%\cache\pmd_cache"

REM Répertoire de configuration
set "PMD_CONFIG_DIR=%APEXGURU_BASE_DIR%\config"

REM ================================================================
REM RULESETS APEX SPÉCIFIQUES
REM ================================================================

set "PMD_RULESETS_APEX=apex-bestpractices,apex-security,apex-performance,apex-design,apex-codestyle,apex-documentation"

REM Règles personnalisées ApexGuru
set "PMD_CUSTOM_RULES=%PMD_CONFIG_DIR%\custom_pmd_rules.xml"

REM ================================================================
REM CONFIGURATION PERFORMANCE
REM ================================================================

REM Nombre de threads optimisé pour i7-8550U (8 threads)
set "PMD_THREADS=6"

REM Mémoire allouée à PMD (2GB pour configuration standard)
set "PMD_JAVA_OPTS=-Xmx2048m -Xms512m"

REM Timeout pour les analyses longues (en secondes)
set "PMD_TIMEOUT=300"

REM ================================================================
REM RÉPERTOIRES DE TRAVAIL
REM ================================================================

REM Répertoire temporaire pour PMD
set "PMD_TEMP_DIR=%APEXGURU_BASE_DIR%\temp\pmd"

REM Répertoire de sortie des rapports
set "PMD_REPORTS_DIR=%APEXGURU_BASE_DIR%\reports\pmd"

REM Répertoire de logs PMD
set "PMD_LOGS_DIR=%APEXGURU_BASE_DIR%\logs\pmd"

REM ================================================================
REM FORMATS DE SORTIE SUPPORTÉS
REM ================================================================

set "PMD_OUTPUT_FORMAT=json"
set "PMD_SUPPORTED_FORMATS=json,xml,html,text,csv"

REM ================================================================
REM CRÉATION DES RÉPERTOIRES NÉCESSAIRES
REM ================================================================

echo 📁 Création des répertoires nécessaires...

if not exist "%PMD_HOME%" (
    echo    - Création de %PMD_HOME%
    mkdir "%PMD_HOME%" 2>nul
)

if not exist "%PMD_CACHE_DIR%" (
    echo    - Création de %PMD_CACHE_DIR%
    mkdir "%PMD_CACHE_DIR%" 2>nul
)

if not exist "%PMD_TEMP_DIR%" (
    echo    - Création de %PMD_TEMP_DIR%
    mkdir "%PMD_TEMP_DIR%" 2>nul
)

if not exist "%PMD_REPORTS_DIR%" (
    echo    - Création de %PMD_REPORTS_DIR%
    mkdir "%PMD_REPORTS_DIR%" 2>nul
)

if not exist "%PMD_LOGS_DIR%" (
    echo    - Création de %PMD_LOGS_DIR%
    mkdir "%PMD_LOGS_DIR%" 2>nul
)

REM ================================================================
REM VÉRIFICATION DE L'INSTALLATION PMD
REM ================================================================

echo.
echo 🔍 Vérification de l'installation PMD...

if exist "%PMD_EXECUTABLE%" (
    echo ✅ PMD trouvé: %PMD_EXECUTABLE%
    
    REM Test de version
    echo 📋 Version PMD:
    "%PMD_EXECUTABLE%" --version 2>nul
    if %errorlevel% equ 0 (
        echo ✅ PMD fonctionnel
    ) else (
        echo ⚠️ PMD installé mais non fonctionnel
    )
) else (
    echo ❌ PMD non trouvé à: %PMD_EXECUTABLE%
    echo.
    echo 📥 Pour installer PMD:
    echo    1. Téléchargez PMD %PMD_VERSION% depuis:
    echo       https://github.com/pmd/pmd/releases/download/pmd_releases%%2F%PMD_VERSION%/pmd-dist-%PMD_VERSION%-bin.zip
    echo    2. Extrayez dans: %PMD_HOME%
    echo    3. Relancez ce script
    echo.
)

REM ================================================================
REM CONFIGURATION PATH
REM ================================================================

echo.
echo 🛣️ Configuration du PATH...

REM Ajout du répertoire bin de PMD au PATH (temporaire pour cette session)
set "PATH=%PMD_BIN%;%PATH%"
echo ✅ %PMD_BIN% ajouté au PATH

REM ================================================================
REM AFFICHAGE RÉSUMÉ CONFIGURATION
REM ================================================================

echo.
echo ================================================================
echo 📊 RÉSUMÉ CONFIGURATION PMD
echo ================================================================
echo PMD_HOME                = %PMD_HOME%
echo PMD_EXECUTABLE          = %PMD_EXECUTABLE%
echo PMD_VERSION             = %PMD_VERSION%
echo PMD_RULESETS_APEX       = %PMD_RULESETS_APEX%
echo PMD_THREADS             = %PMD_THREADS%
echo PMD_JAVA_OPTS           = %PMD_JAVA_OPTS%
echo PMD_CACHE_DIR           = %PMD_CACHE_DIR%
echo PMD_REPORTS_DIR         = %PMD_REPORTS_DIR%
echo PMD_TIMEOUT             = %PMD_TIMEOUT% secondes
echo ================================================================

REM ================================================================
REM GÉNÉRATION COMMANDE TYPE PMD
REM ================================================================

echo.
echo 💡 Exemple de commande PMD pour Apex:
echo.
echo "%PMD_EXECUTABLE%" -d "src_apex" -R "%PMD_RULESETS_APEX%" -f json -r "rapport.json" --cache "%PMD_CACHE_DIR%" --threads %PMD_THREADS%
echo.

REM ================================================================
REM VARIABLES GLOBALES POUR APEXGURU
REM ================================================================

echo 🌐 Configuration des variables globales ApexGuru...

REM Variables pour intégration avec ApexGuru
set "APEXGURU_PMD_ENABLED=true"
set "APEXGURU_PMD_VERSION=%PMD_VERSION%"
set "APEXGURU_PMD_CONFIGURED=true"

echo ✅ Variables d'environnement PMD configurées pour ApexGuru!
echo.

REM ================================================================
REM INSTRUCTIONS FINALES
REM ================================================================

echo ================================================================
echo 🚀 ÉTAPES SUIVANTES
echo ================================================================
echo 1. Si PMD n'est pas installé, suivez les instructions ci-dessus
echo 2. Lancez ApexGuru avec: python streamlit_like_server.py
echo 3. PMD sera automatiquement utilisé pour l'analyse statique
echo 4. Les rapports seront générés dans: %PMD_REPORTS_DIR%
echo ================================================================
echo.

REM ================================================================
REM EXPORT DES VARIABLES POUR SESSIONS FUTURES (OPTIONNEL)
REM ================================================================

echo 💾 Sauvegarde des variables (optionnel)...
echo.
echo Pour rendre ces variables permanentes:
echo 1. Ouvrez "Variables d'environnement système"
echo 2. Ajoutez les variables affichées ci-dessus
echo 3. Ou relancez ce script à chaque session
echo.

echo ✅ Configuration PMD terminée!
echo.