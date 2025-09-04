@echo off
REM Script de lancement pour ApexGuru Streamlit (Windows)
echo 🚀 Lancement d'ApexGuru avec Streamlit...

REM Activation de l'environnement virtuel si disponible
if exist "apexguru_env\Scripts\activate.bat" (
    echo 📦 Activation de l'environnement virtuel...
    call apexguru_env\Scripts\activate.bat
)

REM Configuration
set PORT=8501
set ADDRESS=localhost

echo 📡 Configuration:
echo    • Port: %PORT%
echo    • Adresse: %ADDRESS%
echo    • URL: http://%ADDRESS%:%PORT%

REM Lancement
streamlit run streamlit_app.py --server.port %PORT% --server.address %ADDRESS% --server.headless false --browser.gatherUsageStats false

pause