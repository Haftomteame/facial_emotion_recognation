#!/usr/bin/env python3
"""
Script de test pour l'API Emotion AI
Teste toutes les fonctionnalités de l'API REST
"""

import requests
import base64
import json
import time
import os
from PIL import Image, ImageDraw
import io

class EmotionAITester:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def create_test_image(self):
        """Créer une image de test avec un visage simple"""
        # Créer une image 96x96 en niveaux de gris
        img = Image.new('L', (96, 96), color=128)
        draw = ImageDraw.Draw(img)
        
        # Dessiner un visage simple
        # Contour du visage
        draw.ellipse([20, 15, 76, 81], outline=0, width=2)
        
        # Yeux
        draw.ellipse([30, 35, 38, 43], fill=0)  # Œil gauche
        draw.ellipse([58, 35, 66, 43], fill=0)  # Œil droit
        
        # Nez
        draw.line([48, 48, 48, 58], fill=0, width=2)
        
        # Bouche souriante
        draw.arc([38, 58, 58, 73], 0, 180, fill=0, width=2)
        
        # Convertir en base64
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/jpeg;base64,{img_str}"
    
    def test_server_status(self):
        """Tester le statut du serveur"""
        print("🔍 Test du statut du serveur...")
        
        try:
            response = self.session.get(f"{self.base_url}/api/status", timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Serveur en ligne")
                print(f"   Modèle émotions: {'✅' if data['models']['emotion'] else '❌'}")
                print(f"   Modèle points clés: {'✅' if data['models']['keypoints'] else '❌'}")
                print(f"   Timestamp: {data['timestamp']}")
                return True
            else:
                print(f"❌ Erreur serveur: {response.status_code}")
                return False
                
        except requests.exceptions.ConnectionError:
            print("❌ Impossible de se connecter au serveur")
            print("   Vérifiez que le serveur est démarré sur http://localhost:5000")
            return False
        except Exception as e:
            print(f"❌ Erreur: {e}")
            return False
    
    def test_emotion_prediction(self):
        """Tester la prédiction d'émotions"""
        print("\n😊 Test de prédiction d'émotions...")
        
        try:
            image_data = self.create_test_image()
            
            response = self.session.post(
                f"{self.base_url}/api/predict/emotion",
                json={"image": image_data},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Prédiction d'émotions réussie")
                
                if 'predictions' in data:
                    emotions = data['predictions']
                elif 'emotions' in data:
                    emotions = data['emotions']
                else:
                    print("❌ Format de réponse inattendu")
                    return False
                
                # Afficher les résultats
                print("   Résultats:")
                for emotion, confidence in emotions.items():
                    percentage = confidence * 100
                    bar = "█" * int(percentage / 5)
                    print(f"   {emotion:>10}: {percentage:5.1f}% {bar}")
                
                return True
            else:
                print(f"❌ Erreur API: {response.status_code}")
                print(f"   Réponse: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Erreur: {e}")
            return False
    
    def test_keypoint_prediction(self):
        """Tester la prédiction de points clés"""
        print("\n🎯 Test de prédiction de points clés...")
        
        try:
            image_data = self.create_test_image()
            
            response = self.session.post(
                f"{self.base_url}/api/predict/keypoints",
                json={"image": image_data},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Prédiction de points clés réussie")
                
                keypoints = data.get('keypoints', [])
                print(f"   Nombre de points: {len(keypoints)}")
                
                # Afficher quelques points
                for i, point in enumerate(keypoints[:5]):
                    x, y = point['x'], point['y']
                    conf = point['confidence']
                    print(f"   Point {i+1}: ({x:.3f}, {y:.3f}) conf={conf:.3f}")
                
                if len(keypoints) > 5:
                    print(f"   ... et {len(keypoints) - 5} autres points")
                
                return True
            else:
                print(f"❌ Erreur API: {response.status_code}")
                print(f"   Réponse: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Erreur: {e}")
            return False
    
    def test_combined_prediction(self):
        """Tester la prédiction combinée"""
        print("\n🎭 Test de prédiction combinée...")
        
        try:
            image_data = self.create_test_image()
            
            start_time = time.time()
            response = self.session.post(
                f"{self.base_url}/api/predict/both",
                json={"image": image_data},
                timeout=15
            )
            processing_time = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Prédiction combinée réussie")
                print(f"   Temps de traitement: {processing_time:.1f}ms")
                
                # Vérifier la présence des données
                has_emotions = 'emotions' in data
                has_keypoints = 'keypoints' in data
                
                print(f"   Émotions incluses: {'✅' if has_emotions else '❌'}")
                print(f"   Points clés inclus: {'✅' if has_keypoints else '❌'}")
                
                if has_emotions:
                    emotions = data['emotions']
                    dominant_emotion = max(emotions.items(), key=lambda x: x[1])
                    print(f"   Émotion dominante: {dominant_emotion[0]} ({dominant_emotion[1]*100:.1f}%)")
                
                if has_keypoints:
                    keypoints = data['keypoints']
                    avg_confidence = sum(p['confidence'] for p in keypoints) / len(keypoints)
                    print(f"   Confiance moyenne points: {avg_confidence:.3f}")
                
                return True
            else:
                print(f"❌ Erreur API: {response.status_code}")
                print(f"   Réponse: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Erreur: {e}")
            return False
    
    def test_performance(self, num_requests=5):
        """Tester les performances"""
        print(f"\n⚡ Test de performance ({num_requests} requêtes)...")
        
        image_data = self.create_test_image()
        times = []
        
        for i in range(num_requests):
            try:
                start_time = time.time()
                response = self.session.post(
                    f"{self.base_url}/api/predict/both",
                    json={"image": image_data},
                    timeout=10
                )
                end_time = time.time()
                
                if response.status_code == 200:
                    times.append((end_time - start_time) * 1000)
                    print(f"   Requête {i+1}: {times[-1]:.1f}ms")
                else:
                    print(f"   Requête {i+1}: Erreur {response.status_code}")
                    
            except Exception as e:
                print(f"   Requête {i+1}: Erreur {e}")
        
        if times:
            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)
            
            print(f"\n📊 Statistiques:")
            print(f"   Temps moyen: {avg_time:.1f}ms")
            print(f"   Temps minimum: {min_time:.1f}ms")
            print(f"   Temps maximum: {max_time:.1f}ms")
            print(f"   FPS théorique: {1000/avg_time:.1f}")
            
            return True
        
        return False
    
    def run_all_tests(self):
        """Exécuter tous les tests"""
        print("🧪 Tests de l'API Emotion AI")
        print("=" * 50)
        
        tests = [
            ("Statut serveur", self.test_server_status),
            ("Prédiction émotions", self.test_emotion_prediction),
            ("Prédiction points clés", self.test_keypoint_prediction),
            ("Prédiction combinée", self.test_combined_prediction),
            ("Performance", self.test_performance)
        ]
        
        results = []
        
        for test_name, test_func in tests:
            try:
                result = test_func()
                results.append((test_name, result))
            except Exception as e:
                print(f"❌ Erreur dans {test_name}: {e}")
                results.append((test_name, False))
        
        # Résumé
        print("\n" + "=" * 50)
        print("📋 Résumé des tests:")
        
        passed = 0
        for test_name, result in results:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"   {test_name:<20}: {status}")
            if result:
                passed += 1
        
        print(f"\n🎯 Résultat: {passed}/{len(results)} tests réussis")
        
        if passed == len(results):
            print("🎉 Tous les tests sont passés avec succès!")
        else:
            print("⚠️  Certains tests ont échoué. Vérifiez la configuration.")

def main():
    """Fonction principale"""
    tester = EmotionAITester()
    tester.run_all_tests()

if __name__ == "__main__":
    main()
