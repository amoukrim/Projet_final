#!/usr/bin/env python3
"""
Script de lancement pour ApexGuru Streamlit
Gère automatiquement la configuration et le port
"""

import subprocess
import sys
import os

def main():
    """Lance ApexGuru avec Streamlit"""
    print("🚀 Lancement d'ApexGuru avec Streamlit...")
    
    # Configuration automatique
    port = 8501
    address = "localhost"
    
    # Commande de lancement
    cmd = [
        sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
        "--server.port", str(port),
        "--server.address", address,
        "--server.headless", "false",
        "--browser.gatherUsageStats", "false",
        "--global.suppressDeprecationWarnings", "true"
    ]
    
    print(f"📡 Configuration:")
    print(f"   • Port: {port}")
    print(f"   • Adresse: {address}")
    print(f"   • URL: http://{address}:{port}")
    print(f"🌐 Ouverture automatique dans le navigateur...")
    
    try:
        # Lancement de Streamlit
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Erreur lors du lancement: {e}")
        print("💡 Solutions possibles:")
        print("   1. Installer Streamlit: pip install streamlit")
        print("   2. Vérifier Python: python --version")
        print("   3. Lancer manuellement: streamlit run streamlit_app.py --server.port 8501")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n👋 Arrêt demandé par l'utilisateur")
        sys.exit(0)

if __name__ == "__main__":
    main()