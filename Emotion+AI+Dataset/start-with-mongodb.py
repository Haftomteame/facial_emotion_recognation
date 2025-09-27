#!/usr/bin/env python3
"""
Script de démarrage pour Emotion AI avec MongoDB
Démarre automatiquement MongoDB et l'application
"""

import os
import sys
import subprocess
import time
import platform
import signal
from pathlib import Path
import psutil

class EmotionAIStarter:
    def __init__(self):
        self.mongodb_process = None
        self.app_process = None
        self.system = platform.system().lower()
        
    def check_mongodb_installed(self):
        """Vérifier si MongoDB est installé"""
        try:
            result = subprocess.run(['mongod', '--version'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print("✅ MongoDB installé")
                return True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        print("❌ MongoDB non installé")
        return False
    
    def check_mongodb_running(self):
        """Vérifier si MongoDB est déjà en cours d'exécution"""
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if 'mongod' in proc.info['name'].lower():
                    print("✅ MongoDB déjà en cours d'exécution")
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False
    
    def start_mongodb(self):
        """Démarrer MongoDB"""
        if self.check_mongodb_running():
            return True
        
        if not self.check_mongodb_installed():
            print("\n📦 Installation de MongoDB requise:")
            print("   Windows: https://www.mongodb.com/try/download/community")
            print("   macOS: brew install mongodb-community")
            print("   Linux: sudo apt-get install mongodb")
            return False
        
        print("🚀 Démarrage de MongoDB...")
        
        # Créer le répertoire de données
        data_dir = Path("mongodb_data")
        data_dir.mkdir(exist_ok=True)
        
        try:
            # Commande selon le système
            if self.system == "windows":
                cmd = ['mongod', '--dbpath', str(data_dir), '--port', '27017']
            else:
                cmd = ['mongod', '--dbpath', str(data_dir), '--port', '27017', '--fork', '--logpath', 'mongodb.log']
            
            self.mongodb_process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            # Attendre que MongoDB démarre
            print("⏳ Attente du démarrage de MongoDB...")
            for i in range(30):  # Attendre jusqu'à 30 secondes
                try:
                    result = subprocess.run(
                        ['mongosh', '--eval', 'db.adminCommand("ping")'],
                        capture_output=True,
                        timeout=2
                    )
                    if result.returncode == 0:
                        print("✅ MongoDB démarré avec succès")
                        return True
                except:
                    pass
                
                time.sleep(1)
                print(f"   Tentative {i+1}/30...")
            
            print("❌ Timeout - MongoDB n'a pas pu démarrer")
            return False
            
        except Exception as e:
            print(f"❌ Erreur démarrage MongoDB: {e}")
            return False
    
    def setup_database(self):
        """Configurer la base de données"""
        print("🔧 Configuration de la base de données...")
        
        try:
            # Exécuter le script d'initialisation
            script_path = Path("mongo-init.js")
            if script_path.exists():
                result = subprocess.run([
                    'mongosh', 'emotion_ai', str(script_path)
                ], capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    print("✅ Base de données configurée")
                    return True
                else:
                    print(f"⚠️ Avertissement configuration DB: {result.stderr}")
                    return True  # Continuer même si l'init échoue
            else:
                print("⚠️ Script d'initialisation non trouvé")
                return True
                
        except Exception as e:
            print(f"⚠️ Erreur configuration DB: {e}")
            return True  # Continuer même en cas d'erreur
    
    def install_dependencies(self):
        """Installer les dépendances Python"""
        print("📦 Vérification des dépendances Python...")
        
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
            ], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
            print("✅ Dépendances installées")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Erreur installation dépendances: {e}")
            return False
    
    def start_application(self):
        """Démarrer l'application Flask"""
        print("🚀 Démarrage de l'application Emotion AI...")
        
        try:
            # Variables d'environnement
            env = os.environ.copy()
            env['FLASK_ENV'] = 'development'
            env['MONGO_URI'] = 'mongodb://localhost:27017/emotion_ai'
            env['PYTHONPATH'] = str(Path.cwd())
            
            # Démarrer l'application
            self.app_process = subprocess.Popen([
                sys.executable, "backend/app.py"
            ], env=env)
            
            # Attendre que l'app démarre
            print("⏳ Attente du démarrage de l'application...")
            time.sleep(5)
            
            # Tester l'application
            try:
                import requests
                response = requests.get("http://localhost:5000/api/status", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    mongodb_status = data.get('database', {}).get('mongodb', 'unknown')
                    
                    print("✅ Application démarrée avec succès!")
                    print(f"   Status MongoDB: {mongodb_status}")
                    print(f"   Interface: http://localhost:5000")
                    print(f"   Analytics: http://localhost:5000/analytics.html")
                    return True
                else:
                    print(f"⚠️ Application démarrée mais status: {response.status_code}")
                    return True
                    
            except Exception as e:
                print(f"⚠️ Application démarrée mais test échoué: {e}")
                return True
                
        except Exception as e:
            print(f"❌ Erreur démarrage application: {e}")
            return False
    
    def open_browser(self):
        """Ouvrir le navigateur"""
        print("🌐 Ouverture du navigateur...")
        
        try:
            import webbrowser
            webbrowser.open("http://localhost:5000")
            print("✅ Navigateur ouvert")
        except Exception as e:
            print(f"⚠️ Impossible d'ouvrir le navigateur: {e}")
            print("   Ouvrez manuellement: http://localhost:5000")
    
    def cleanup(self):
        """Nettoyer les processus"""
        print("\n🛑 Arrêt des services...")
        
        if self.app_process:
            try:
                self.app_process.terminate()
                self.app_process.wait(timeout=5)
                print("✅ Application arrêtée")
            except:
                try:
                    self.app_process.kill()
                except:
                    pass
        
        if self.mongodb_process and self.system == "windows":
            try:
                self.mongodb_process.terminate()
                self.mongodb_process.wait(timeout=5)
                print("✅ MongoDB arrêté")
            except:
                try:
                    self.mongodb_process.kill()
                except:
                    pass
    
    def run(self):
        """Exécuter le démarrage complet"""
        print("🧠 Emotion AI - Démarrage avec MongoDB")
        print("=" * 60)
        
        try:
            # 1. Vérifier Python
            if sys.version_info < (3, 8):
                print("❌ Python 3.8+ requis")
                return False
            print(f"✅ Python {sys.version.split()[0]}")
            
            # 2. Installer dépendances
            if not self.install_dependencies():
                return False
            
            # 3. Démarrer MongoDB
            if not self.start_mongodb():
                return False
            
            # 4. Configurer la base de données
            self.setup_database()
            
            # 5. Démarrer l'application
            if not self.start_application():
                return False
            
            # 6. Ouvrir le navigateur
            self.open_browser()
            
            # 7. Informations finales
            print("\n" + "=" * 60)
            print("🎉 Démarrage terminé avec succès!")
            print("\n📋 URLs importantes:")
            print("   • Interface principale: http://localhost:5000")
            print("   • Dashboard Analytics: http://localhost:5000/analytics.html")
            print("   • API Status: http://localhost:5000/api/status")
            print("   • MongoDB: mongodb://localhost:27017/emotion_ai")
            
            print("\n💡 Fonctionnalités MongoDB:")
            print("   • Historique des sessions et détections")
            print("   • Analytics et tendances émotionnelles")
            print("   • Gestion des utilisateurs (optionnel)")
            print("   • Export des données")
            
            print("\n⏳ Services en cours d'exécution... (Ctrl+C pour arrêter)")
            
            # Attendre l'interruption
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n\n🛑 Interruption détectée...")
                
            return True
            
        except Exception as e:
            print(f"\n❌ Erreur générale: {e}")
            return False
        
        finally:
            self.cleanup()
            print("👋 Au revoir!")

def signal_handler(signum, frame):
    """Gestionnaire de signaux pour arrêt propre"""
    print("\n\n🛑 Signal d'arrêt reçu...")
    sys.exit(0)

def main():
    """Fonction principale"""
    # Configurer les gestionnaires de signaux
    signal.signal(signal.SIGINT, signal_handler)
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, signal_handler)
    
    # Démarrer l'application
    starter = EmotionAIStarter()
    success = starter.run()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
