#!/usr/bin/env python3
"""
Script pour démarrer Emotion AI avec sauvegarde MongoDB
"""

import sys
import subprocess
import time
import os
from pathlib import Path

def check_mongodb():
    """Vérifier si MongoDB est disponible"""
    try:
        import pymongo
        # Tester la connexion
        client = pymongo.MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=2000)
        client.admin.command('ping')
        client.close()
        print("✅ MongoDB disponible")
        return True
    except Exception as e:
        print(f"❌ MongoDB non disponible: {e}")
        return False

def check_packages():
    """Vérifier les packages requis"""
    required = ['flask', 'pymongo', 'flask_pymongo', 'bcrypt', 'marshmallow']
    missing = []
    
    for package in required:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package}")
            missing.append(package)
    
    return missing

def create_env_file():
    """Créer le fichier .env s'il n'existe pas"""
    if not Path('.env').exists():
        print("📝 Création du fichier .env...")
        with open('.env', 'w') as f:
            f.write("""# Configuration Emotion AI avec MongoDB
FLASK_ENV=development
FLASK_DEBUG=true
SECRET_KEY=emotion-ai-dev-secret-key

# Configuration MongoDB
MONGO_URI=mongodb://localhost:27017/emotion_ai
MONGO_DBNAME=emotion_ai

# Configuration des modèles IA
MODELS_PATH=../Emotion AI Dataset
ENABLE_MODEL_SIMULATION=true

# Configuration de l'API
API_RATE_LIMIT=100 per minute
MAX_CONTENT_LENGTH=16777216

# Configuration des sessions
SESSION_TIMEOUT=3600

# Configuration du logging
LOG_LEVEL=INFO
LOG_FILE=emotion_ai.log

# Configuration CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:5000

# Configuration des statistiques
ENABLE_DAILY_STATS=true
STATS_RETENTION_DAYS=365

# Configuration de performance
MAX_DETECTIONS_PER_SESSION=10000
CLEANUP_OLD_SESSIONS_HOURS=24
""")
        print("✅ Fichier .env créé")

def install_missing_packages(missing):
    """Installer les packages manquants"""
    if missing:
        print(f"📦 Installation des packages manquants: {missing}")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "--user"
            ] + missing)
            print("✅ Packages installés")
            return True
        except subprocess.CalledProcessError:
            print("❌ Erreur installation packages")
            return False
    return True

def start_server_with_db():
    """Démarrer le serveur avec MongoDB"""
    print("🚀 Démarrage du serveur avec MongoDB...")
    
    # Variables d'environnement
    env = os.environ.copy()
    env['PYTHONPATH'] = str(Path.cwd())
    
    try:
        process = subprocess.Popen([
            sys.executable, "backend/app.py"
        ], env=env)
        
        print("⏳ Serveur en cours de démarrage...")
        time.sleep(3)
        
        print("✅ Serveur démarré avec MongoDB!")
        print("\n🌐 URLs importantes:")
        print("   • Interface: http://localhost:5000")
        print("   • API Status: http://localhost:5000/api/status")
        print("   • Analytics: http://localhost:5000/analytics.html")
        
        print("\n💾 Fonctionnalités avec base de données:")
        print("   • Sauvegarde automatique des détections")
        print("   • Historique des sessions")
        print("   • Statistiques détaillées")
        print("   • Dashboard d'analytics")
        
        return process
        
    except Exception as e:
        print(f"❌ Erreur démarrage: {e}")
        return None

def main():
    """Fonction principale"""
    print("🧠 Emotion AI - Démarrage avec Base de Données")
    print("=" * 60)
    
    # Créer le fichier .env
    create_env_file()
    
    # Vérifier les packages
    print("\n📦 Vérification des packages...")
    missing = check_packages()
    
    if missing:
        if not install_missing_packages(missing):
            print("\n🚨 Installation échouée")
            print("Essayez manuellement:")
            print(f"pip install --user {' '.join(missing)}")
            return
    
    # Vérifier MongoDB
    print("\n🍃 Vérification MongoDB...")
    mongodb_available = check_mongodb()
    
    if not mongodb_available:
        print("\n⚠️ MongoDB non disponible")
        print("Options:")
        print("1. Installer MongoDB localement")
        print("2. Utiliser Docker: docker run -d -p 27017:27017 mongo")
        print("3. Utiliser le mode simulation: python start_simple.py")
        
        choice = input("\nContinuer sans MongoDB? (y/N): ").lower()
        if choice != 'y':
            return
    
    # Démarrer le serveur
    print("\n🚀 Démarrage...")
    process = start_server_with_db()
    
    if not process:
        return
    
    print(f"\n⏳ Serveur en cours d'exécution... (PID: {process.pid})")
    print("Ctrl+C pour arrêter")
    
    try:
        process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Arrêt du serveur...")
        process.terminate()
        print("👋 Au revoir!")

if __name__ == "__main__":
    main()
