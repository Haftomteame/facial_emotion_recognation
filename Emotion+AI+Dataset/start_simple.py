#!/usr/bin/env python3
"""
Script de démarrage simple pour Emotion AI
Fonctionne avec un minimum de dépendances
"""

import sys
import subprocess
import time
import os
from pathlib import Path

def check_flask():
    """Vérifier si Flask est disponible"""
    try:
        import flask
        print(f"✅ Flask {flask.__version__} disponible")
        return True
    except ImportError:
        print("❌ Flask non installé")
        return False

def install_flask():
    """Installer Flask si nécessaire"""
    print("📦 Installation de Flask...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "Flask", "--user"
        ])
        print("✅ Flask installé avec succès")
        return True
    except subprocess.CalledProcessError:
        print("❌ Erreur installation Flask")
        return False

def start_server():
    """Démarrer le serveur simple"""
    print("🚀 Démarrage du serveur Emotion AI...")
    
    try:
        # Démarrer le serveur
        process = subprocess.Popen([
            sys.executable, "backend/app_simple.py"
        ])
        
        print("⏳ Serveur en cours de démarrage...")
        time.sleep(3)
        
        print("✅ Serveur démarré!")
        print("\n🌐 URLs importantes:")
        print("   • Interface: http://localhost:5000")
        print("   • API Status: http://localhost:5000/api/status")
        
        print("\n💡 Le serveur fonctionne en mode simulation")
        print("   Les prédictions sont générées aléatoirement")
        print("   Installez TensorFlow pour les vrais modèles")
        
        return process
        
    except Exception as e:
        print(f"❌ Erreur démarrage: {e}")
        return None

def open_browser():
    """Ouvrir le navigateur"""
    try:
        import webbrowser
        webbrowser.open("http://localhost:5000")
        print("🌐 Navigateur ouvert")
    except:
        print("⚠️ Ouvrez manuellement: http://localhost:5000")

def main():
    """Fonction principale"""
    print("🧠 Emotion AI - Démarrage Simple")
    print("=" * 50)
    
    # Vérifier Python
    if sys.version_info < (3, 7):
        print("❌ Python 3.7+ requis")
        return
    
    print(f"✅ Python {sys.version.split()[0]}")
    
    # Vérifier/installer Flask
    if not check_flask():
        if not install_flask():
            print("\n🚨 Impossible d'installer Flask")
            print("Essayez manuellement: pip install Flask --user")
            return
        
        # Re-vérifier après installation
        if not check_flask():
            print("❌ Flask toujours non disponible après installation")
            return
    
    # Vérifier les fichiers
    essential_files = [
        'backend/app_simple.py',
        'frontend/index.html',
        'frontend/styles.css',
        'frontend/script.js'
    ]
    
    missing_files = []
    for file_path in essential_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ Fichiers manquants: {missing_files}")
        return
    
    print("✅ Fichiers essentiels présents")
    
    # Démarrer le serveur
    process = start_server()
    if not process:
        return
    
    # Ouvrir le navigateur
    time.sleep(2)
    open_browser()
    
    print("\n⏳ Serveur en cours d'exécution... (Ctrl+C pour arrêter)")
    
    try:
        process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Arrêt du serveur...")
        process.terminate()
        print("👋 Au revoir!")

if __name__ == "__main__":
    main()
