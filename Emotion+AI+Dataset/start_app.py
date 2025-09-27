#!/usr/bin/env python3
"""
Script pour lancer l'application Emotion AI complète
- Backend Flask sur le port 5000
- Frontend servi automatiquement par Flask
"""

import subprocess
import sys
import time
import os
import webbrowser
from threading import Timer

def open_browser():
    """Ouvrir le navigateur après un délai"""
    time.sleep(3)  # Attendre que le serveur démarre
    try:
        webbrowser.open('http://localhost:5000')
        print("🌐 Navigateur ouvert sur http://localhost:5000")
    except Exception as e:
        print(f"⚠️  Impossible d'ouvrir le navigateur: {e}")
        print("   Ouvrez manuellement: http://localhost:5000")

def main():
    print("🧠 Emotion AI - Démarrage de l'application complète")
    print("=" * 55)
    print("🔧 Backend: Flask sur http://localhost:5000")
    print("📱 Frontend: Servi par Flask depuis /frontend")
    print("🌐 Interface: http://localhost:5000")
    print("=" * 55)
    
    # Programmer l'ouverture du navigateur
    timer = Timer(3.0, open_browser)
    timer.start()
    
    try:
        # Lancer le serveur Flask
        os.chdir('backend')
        
        # Essayer d'abord app_complete.py, puis app_simple.py en fallback
        if os.path.exists('app_complete.py'):
            print("🚀 Lancement de app_complete.py...")
            subprocess.run([sys.executable, 'app_complete.py'])
        elif os.path.exists('app_simple.py'):
            print("🚀 Lancement de app_simple.py...")
            subprocess.run([sys.executable, 'app_simple.py'])
        else:
            print("❌ Aucun fichier d'application trouvé!")
            return
            
    except KeyboardInterrupt:
        print("\n🛑 Arrêt du serveur...")
        timer.cancel()
        print("✅ Application arrêtée")
    except Exception as e:
        print(f"❌ Erreur: {e}")
        timer.cancel()

if __name__ == '__main__':
    main()
