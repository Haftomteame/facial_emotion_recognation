#!/usr/bin/env python3
"""
Script de diagnostic pour vérifier l'installation Emotion AI
"""

import sys
import importlib
import subprocess
from pathlib import Path

def check_python_version():
    """Vérifier la version Python"""
    version = sys.version_info
    print(f"🐍 Python: {version.major}.{version.minor}.{version.micro}")
    
    if version >= (3, 8):
        print("✅ Version Python OK")
        return True
    else:
        print("❌ Python 3.8+ requis")
        return False

def check_package(package_name, import_name=None):
    """Vérifier si un package est installé"""
    if import_name is None:
        import_name = package_name
    
    try:
        module = importlib.import_module(import_name)
        version = getattr(module, '__version__', 'unknown')
        print(f"✅ {package_name}: {version}")
        return True
    except ImportError:
        print(f"❌ {package_name}: Non installé")
        return False

def check_tensorflow():
    """Vérification spéciale pour TensorFlow"""
    try:
        import tensorflow as tf
        print(f"✅ TensorFlow: {tf.__version__}")
        
        # Tester une opération simple
        try:
            tf.constant([1, 2, 3])
            print("✅ TensorFlow fonctionne correctement")
            return True
        except Exception as e:
            print(f"⚠️ TensorFlow installé mais erreur: {e}")
            return False
            
    except ImportError:
        print("❌ TensorFlow: Non installé")
        print("   Mode simulation activé automatiquement")
        return False

def check_mongodb():
    """Vérifier MongoDB"""
    try:
        result = subprocess.run(['mongod', '--version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("✅ MongoDB installé")
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    print("❌ MongoDB non installé")
    print("   Installez MongoDB pour les fonctionnalités complètes")
    return False

def check_files():
    """Vérifier les fichiers essentiels"""
    essential_files = [
        'backend/app.py',
        'backend/models.py',
        'backend/config.py',
        'frontend/index.html',
        'frontend/styles.css',
        'frontend/script.js',
        'requirements.txt'
    ]
    
    all_present = True
    for file_path in essential_files:
        if Path(file_path).exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path}")
            all_present = False
    
    return all_present

def main():
    """Fonction principale"""
    print("🔍 Diagnostic d'installation Emotion AI")
    print("=" * 50)
    
    # Vérifications
    checks = [
        ("Version Python", check_python_version),
        ("Fichiers essentiels", check_files),
    ]
    
    # Packages Python
    packages = [
        ("Flask", "flask"),
        ("Flask-CORS", "flask_cors"),
        ("NumPy", "numpy"),
        ("OpenCV", "cv2"),
        ("Pillow", "PIL"),
        ("PyMongo", "pymongo"),
        ("python-dotenv", "dotenv"),
        ("bcrypt", "bcrypt"),
        ("marshmallow", "marshmallow"),
        ("psutil", "psutil"),
        ("requests", "requests")
    ]
    
    print("\n📦 Vérification des packages Python:")
    package_results = []
    for name, import_name in packages:
        result = check_package(name, import_name)
        package_results.append(result)
    
    print("\n🧠 Vérification TensorFlow:")
    tf_result = check_tensorflow()
    
    print("\n🍃 Vérification MongoDB:")
    mongo_result = check_mongodb()
    
    print("\n📁 Vérification des fichiers:")
    files_result = check_files()
    
    # Résumé
    print("\n" + "=" * 50)
    print("📋 RÉSUMÉ DU DIAGNOSTIC")
    print("=" * 50)
    
    total_packages = len(package_results)
    installed_packages = sum(package_results)
    
    print(f"🐍 Python: {'✅' if check_python_version() else '❌'}")
    print(f"📦 Packages: {installed_packages}/{total_packages} installés")
    print(f"🧠 TensorFlow: {'✅' if tf_result else '❌ (Mode simulation)'}")
    print(f"🍃 MongoDB: {'✅' if mongo_result else '❌ (Optionnel)'}")
    print(f"📁 Fichiers: {'✅' if files_result else '❌'}")
    
    # Recommandations
    print("\n💡 RECOMMANDATIONS:")
    
    if not tf_result:
        print("   • Pour les modèles IA réels:")
        print("     pip install tensorflow")
        print("   • L'application fonctionne en mode simulation sans TensorFlow")
    
    if not mongo_result:
        print("   • Pour MongoDB (optionnel):")
        print("     Windows: https://www.mongodb.com/try/download/community")
        print("     macOS: brew install mongodb-community")
        print("     Linux: sudo apt-get install mongodb")
    
    if installed_packages < total_packages:
        missing = total_packages - installed_packages
        print(f"   • {missing} packages manquants:")
        print("     pip install -r requirements.txt")
    
    # Status final
    if installed_packages >= total_packages - 1 and files_result:  # -1 car TensorFlow optionnel
        print("\n🎉 INSTALLATION OK - Prêt à démarrer!")
        print("   Démarrage: python backend/app.py")
        print("   Interface: http://localhost:5000")
    else:
        print("\n⚠️ INSTALLATION INCOMPLÈTE")
        print("   Corrigez les problèmes ci-dessus avant de continuer")

if __name__ == "__main__":
    main()
