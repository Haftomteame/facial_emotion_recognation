#!/usr/bin/env python3
"""
Script de démarrage rapide pour Emotion AI Frontend
"""

import os
import sys
import subprocess
import webbrowser
import time
from pathlib import Path

def check_python_version():
    """Vérifier la version de Python"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ requis. Version actuelle:", sys.version)
        return False
    print(f"✅ Python {sys.version.split()[0]} détecté")
    return True

def check_venv():
    """Vérifier si on est dans un environnement virtuel"""
    in_venv = hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )
    
    if in_venv:
        print("✅ Environnement virtuel activé")
    else:
        print("⚠️  Environnement virtuel non détecté")
        print("   Recommandé: python -m venv venv && venv\\Scripts\\activate")
    
    return in_venv

def install_dependencies():
    """Installer les dépendances"""
    print("\n📦 Installation des dépendances...")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        print("✅ Dépendances installées avec succès")
        return True
    except subprocess.CalledProcessError:
        print("❌ Erreur lors de l'installation des dépendances")
        print("   Essayez manuellement: pip install -r requirements.txt")
        return False

def check_models():
    """Vérifier la présence des modèles"""
    model_path = Path("Emotion AI Dataset")
    
    models = {
        "weights_emotion.hdf5": "Modèle d'émotions",
        "weights_keypoint.hdf5": "Modèle de points clés",
        "emotion.json": "Configuration émotions",
        "detection.json": "Configuration points clés"
    }
    
    print("\n🧠 Vérification des modèles...")
    
    models_found = 0
    for filename, description in models.items():
        filepath = model_path / filename
        if filepath.exists():
            print(f"✅ {description}: {filename}")
            models_found += 1
        else:
            print(f"⚠️  {description}: {filename} (non trouvé)")
    
    if models_found == 0:
        print("📝 Aucun modèle trouvé - Mode simulation activé")
    elif models_found < len(models):
        print("📝 Modèles partiels - Fonctionnement hybride")
    else:
        print("🎯 Tous les modèles disponibles - Mode complet")
    
    return models_found > 0

def start_server():
    """Démarrer le serveur Flask"""
    print("\n🚀 Démarrage du serveur...")
    
    # Changer vers le répertoire backend
    backend_path = Path("backend")
    if not backend_path.exists():
        print("❌ Dossier backend non trouvé")
        return False
    
    try:
        # Démarrer le serveur en arrière-plan
        env = os.environ.copy()
        env['PYTHONPATH'] = str(Path.cwd())
        
        process = subprocess.Popen([
            sys.executable, "app.py"
        ], cwd=backend_path, env=env)
        
        # Attendre que le serveur démarre
        print("⏳ Attente du démarrage du serveur...")
        time.sleep(3)
        
        # Vérifier si le serveur fonctionne
        try:
            import requests
            response = requests.get("http://localhost:5000/api/status", timeout=5)
            if response.status_code == 200:
                print("✅ Serveur démarré avec succès!")
                return True
        except:
            pass
        
        print("✅ Serveur en cours de démarrage...")
        return True
        
    except Exception as e:
        print(f"❌ Erreur de démarrage: {e}")
        return False

def open_browser():
    """Ouvrir le navigateur"""
    print("\n🌐 Ouverture du navigateur...")
    
    url = "http://localhost:5000"
    
    try:
        webbrowser.open(url)
        print(f"✅ Navigateur ouvert sur: {url}")
    except:
        print(f"⚠️  Impossible d'ouvrir automatiquement le navigateur")
        print(f"   Ouvrez manuellement: {url}")

def main():
    """Fonction principale"""
    print("🧠 Emotion AI - Démarrage automatique")
    print("=" * 50)
    
    # Vérifications
    if not check_python_version():
        return
    
    check_venv()
    
    # Installation des dépendances
    if not install_dependencies():
        return
    
    # Vérification des modèles
    check_models()
    
    # Démarrage du serveur
    if not start_server():
        return
    
    # Ouverture du navigateur
    open_browser()
    
    print("\n" + "=" * 50)
    print("🎉 Application démarrée avec succès!")
    print("\n📋 Informations importantes:")
    print("   • Interface web: http://localhost:5000")
    print("   • API REST: http://localhost:5000/api/")
    print("   • Pour arrêter: Ctrl+C")
    print("\n💡 Conseils:")
    print("   • Autorisez l'accès à la webcam")
    print("   • Utilisez Chrome/Firefox pour de meilleures performances")
    print("   • Vérifiez la console pour les erreurs")
    
    print("\n⏳ Serveur en cours d'exécution... (Ctrl+C pour arrêter)")
    
    try:
        # Garder le script en vie
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n🛑 Arrêt du serveur...")
        print("👋 Au revoir!")

if __name__ == "__main__":
    main()
