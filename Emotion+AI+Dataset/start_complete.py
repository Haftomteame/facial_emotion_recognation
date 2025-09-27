#!/usr/bin/env python3
"""
Script de démarrage pour Emotion AI - Version Complète
Détecte automatiquement la configuration et démarre la meilleure version
"""

import sys
import subprocess
import time
import os
from pathlib import Path

def check_python_version():
    """Vérifier la version Python"""
    version = sys.version_info
    print(f"🐍 Python: {version.major}.{version.minor}.{version.micro}")
    
    if version >= (3, 7):
        print("✅ Version Python compatible")
        return True
    else:
        print("❌ Python 3.7+ requis")
        return False

def check_package(package_name, import_name=None):
    """Vérifier si un package est installé"""
    if import_name is None:
        import_name = package_name
    
    try:
        __import__(import_name)
        return True
    except ImportError:
        return False

def install_basic_packages():
    """Installer les packages de base"""
    basic_packages = ['flask', 'flask-cors', 'pillow', 'requests']
    missing = []
    
    print("📦 Vérification des packages de base...")
    for package in basic_packages:
        import_name = package.replace('-', '_')
        if package == 'pillow':
            import_name = 'PIL'
        elif package == 'flask-cors':
            import_name = 'flask_cors'
            
        if not check_package(package, import_name):
            missing.append(package)
            print(f"❌ {package}")
        else:
            print(f"✅ {package}")
    
    if missing:
        print(f"\n📥 Installation des packages manquants: {missing}")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "--user"
            ] + missing)
            print("✅ Packages de base installés")
            return True
        except subprocess.CalledProcessError:
            print("❌ Erreur installation packages de base")
            return False
    
    return True

def check_mongodb_packages():
    """Vérifier les packages MongoDB"""
    mongodb_packages = ['pymongo', 'flask-pymongo', 'bcrypt']
    missing = []
    
    print("\n🍃 Vérification des packages MongoDB...")
    for package in mongodb_packages:
        import_name = package.replace('-', '_')
        if not check_package(package, import_name):
            missing.append(package)
            print(f"❌ {package}")
        else:
            print(f"✅ {package}")
    
    if missing:
        print(f"\n💾 Packages MongoDB manquants: {missing}")
        choice = input("Installer les packages MongoDB? (y/N): ").lower()
        
        if choice == 'y':
            try:
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install", "--user"
                ] + missing)
                print("✅ Packages MongoDB installés")
                return True
            except subprocess.CalledProcessError:
                print("❌ Erreur installation MongoDB")
                return False
        else:
            print("⚠️ Mode mémoire uniquement")
            return False
    
    return True

def test_mongodb_connection():
    """Tester la connexion MongoDB"""
    try:
        import pymongo
        client = pymongo.MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=2000)
        client.admin.command('ping')
        client.close()
        print("✅ MongoDB accessible")
        return True
    except Exception as e:
        print(f"⚠️ MongoDB non accessible: {e}")
        return False

def start_mongodb_docker():
    """Démarrer MongoDB avec Docker"""
    print("🐳 Tentative de démarrage MongoDB avec Docker...")
    try:
        # Vérifier si Docker est disponible
        subprocess.run(['docker', '--version'], check=True, capture_output=True)
        
        # Démarrer MongoDB
        subprocess.run([
            'docker', 'run', '-d', '--name', 'emotion-ai-mongo',
            '-p', '27017:27017', 'mongo:latest'
        ], check=True, capture_output=True)
        
        print("⏳ Attente du démarrage MongoDB...")
        time.sleep(5)
        
        if test_mongodb_connection():
            print("✅ MongoDB démarré avec Docker")
            return True
        
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Docker non disponible ou erreur")
    
    return False

def create_basic_env():
    """Créer un fichier .env basique"""
    env_content = """# Emotion AI - Configuration Automatique
FLASK_ENV=development
FLASK_DEBUG=true
SECRET_KEY=emotion-ai-auto-secret-key

# MongoDB (optionnel)
MONGO_URI=mongodb://localhost:27017/emotion_ai
MONGO_DBNAME=emotion_ai

# Configuration de base
ENABLE_MODEL_SIMULATION=true
API_RATE_LIMIT=100 per minute
SESSION_TIMEOUT=3600
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:3000,http://localhost:5000
"""
    
    try:
        with open('.env', 'w') as f:
            f.write(env_content)
        print("✅ Fichier .env créé")
    except Exception as e:
        print(f"⚠️ Impossible de créer .env: {e}")

def start_server():
    """Démarrer le serveur"""
    print("\n🚀 Démarrage du serveur Emotion AI...")
    
    try:
        # Démarrer le serveur complet
        process = subprocess.Popen([
            sys.executable, "backend/app_complete.py"
        ])
        
        print("⏳ Serveur en cours de démarrage...")
        time.sleep(3)
        
        print("✅ Serveur démarré!")
        print("\n🌐 URLs importantes:")
        print("   • Interface principale: http://localhost:5000")
        print("   • Status API: http://localhost:5000/api/status")
        print("   • Dashboard Analytics: http://localhost:5000/analytics.html")
        
        return process
        
    except Exception as e:
        print(f"❌ Erreur démarrage serveur: {e}")
        return None

def open_browser():
    """Ouvrir le navigateur"""
    try:
        import webbrowser
        time.sleep(2)
        webbrowser.open("http://localhost:5000")
        print("🌐 Navigateur ouvert automatiquement")
    except:
        print("💡 Ouvrez manuellement: http://localhost:5000")

def main():
    """Fonction principale"""
    print("🧠 Emotion AI - Démarrage Automatique")
    print("=" * 50)
    
    # Vérifications de base
    if not check_python_version():
        return
    
    # Vérifier les fichiers essentiels
    essential_files = [
        'backend/app_complete.py',
        'frontend/index.html',
        'frontend/styles.css',
        'frontend/script.js'
    ]
    
    print("\n📁 Vérification des fichiers...")
    for file_path in essential_files:
        if Path(file_path).exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} manquant")
            return
    
    # Installer les packages de base
    if not install_basic_packages():
        print("\n🚨 Installation échouée")
        return
    
    # Créer configuration
    create_basic_env()
    
    # Vérifier MongoDB (optionnel)
    mongodb_ready = False
    if check_mongodb_packages():
        if test_mongodb_connection():
            mongodb_ready = True
        else:
            print("\n🐳 Essai de démarrage MongoDB avec Docker...")
            mongodb_ready = start_mongodb_docker()
    
    if mongodb_ready:
        print("💾 Mode: Sauvegarde MongoDB activée")
    else:
        print("💭 Mode: Stockage en mémoire uniquement")
    
    # Démarrer le serveur
    process = start_server()
    if not process:
        return
    
    # Ouvrir le navigateur
    open_browser()
    
    print("\n📋 RÉSUMÉ:")
    print(f"✅ Serveur: En cours d'exécution (PID: {process.pid})")
    print(f"💾 Base de données: {'MongoDB' if mongodb_ready else 'Mémoire'}")
    print("🎯 Interface: Toutes fonctionnalités disponibles")
    print("📊 Analytics: Dashboard complet")
    
    print("\n⏳ Serveur en cours d'exécution...")
    print("💡 Appuyez sur Ctrl+C pour arrêter")
    
    try:
        process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Arrêt du serveur...")
        process.terminate()
        
        # Nettoyer Docker si nécessaire
        if mongodb_ready:
            try:
                subprocess.run(['docker', 'stop', 'emotion-ai-mongo'], 
                             capture_output=True, check=False)
                subprocess.run(['docker', 'rm', 'emotion-ai-mongo'], 
                             capture_output=True, check=False)
                print("🐳 Container MongoDB nettoyé")
            except:
                pass
        
        print("👋 Au revoir!")

if __name__ == "__main__":
    main()
