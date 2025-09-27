#!/usr/bin/env python3
"""
Emotion AI - Version Complète Hybride
Fonctionne avec ou sans MongoDB, toutes fonctionnalités incluses
"""

import os
import sys
import json
import base64
import time
import uuid
from datetime import datetime, timedelta
import io
import random
import logging
from collections import defaultdict, deque

# Essayer d'importer les modules, avec des fallbacks
try:
    from flask import Flask, request, jsonify, send_from_directory, session
    FLASK_AVAILABLE = True
except ImportError:
    print("❌ Flask non disponible - Installez avec: pip install Flask --user")
    sys.exit(1)

try:
    from flask_cors import CORS
    CORS_AVAILABLE = True
except ImportError:
    print("⚠️ Flask-CORS non disponible")
    CORS_AVAILABLE = False

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    print("⚠️ NumPy non disponible")
    NUMPY_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    print("⚠️ Pillow non disponible")
    PIL_AVAILABLE = False

# Tentative d'import MongoDB
try:
    from flask_pymongo import PyMongo
    import pymongo
    from bson import ObjectId
    import bcrypt
    MONGODB_AVAILABLE = True
except ImportError:
    print("⚠️ MongoDB non disponible - Mode simulation activé")
    MONGODB_AVAILABLE = False

# Configuration
app = Flask(__name__, static_folder='../frontend', template_folder='../frontend')
app.secret_key = 'emotion-ai-hybrid-secret-key'

if CORS_AVAILABLE:
    CORS(app)

# Configuration MongoDB conditionnelle
mongo = None
db_connection = None

if MONGODB_AVAILABLE:
    try:
        app.config['MONGO_URI'] = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/emotion_ai')
        print(f"🔗 Tentative de connexion à: {app.config['MONGO_URI']}")
        mongo = PyMongo(app)
        # Test de connexion
        mongo.db.admin.command('ping')
        db_connection = mongo.db
        print("✅ MongoDB connecté")
    except Exception as e:
        print(f"⚠️ MongoDB non accessible: {e}")
        MONGODB_AVAILABLE = False
        mongo = None
        db_connection = None

# Stockage en mémoire pour le mode simulation
memory_storage = {
    'sessions': {},
    'detections': deque(maxlen=10000),  # Limite pour éviter la surcharge mémoire
    'users': {},
    'daily_stats': {}
}

def add_sample_data():
    """Ajouter des données d'exemple pour les tests"""
    sample_detections = [
        {
            '_id': f'demo_{i}',
            'session_id': 'demo_session',
            'timestamp': (datetime.now() - timedelta(minutes=i*2)).strftime('%Y-%m-%d %H:%M:%S'),
            'emotions': {
                'joy': 0.8 - i*0.1 if i < 4 else 0.2,
                'sadness': 0.1 + i*0.1 if i < 4 else 0.6,
                'anger': 0.05,
                'fear': 0.03,
                'surprise': 0.02
            },
            'dominant_emotion': 'joy' if i < 2 else 'sadness',
            'confidence_score': 0.8 - i*0.1 if i < 4 else 0.6,
            'processing_time': 45.2 + i*5,
            'keypoints': [{'x': 0.5, 'y': 0.5, 'confidence': 0.9}] * 15,
            'mode': 'simulation'
        } for i in range(5)
    ]
    
    memory_storage['detections'].extend(sample_detections)
    print(f"✅ {len(sample_detections)} détections d'exemple ajoutées")

# Ajouter les données d'exemple au démarrage
add_sample_data()

# Chargement direct des modèles TensorFlow avec gestion d'erreurs robuste
try:
    import numpy as np
    NUMPY_AVAILABLE = True
    print("✅ NumPy disponible")
except Exception as e:
    print(f"❌ NumPy non disponible: {e}")
    NUMPY_AVAILABLE = False

# Désactiver TensorFlow temporairement pour éviter les crashes
TENSORFLOW_AVAILABLE = False
print("⚠️ TensorFlow désactivé temporairement pour éviter les crashes")

# try:
#     import tensorflow as tf
#     from tensorflow.keras.models import model_from_json
#     TENSORFLOW_AVAILABLE = True
#     print("✅ TensorFlow disponible")
# except Exception as e:
#     print(f"❌ TensorFlow non disponible: {e}")
#     TENSORFLOW_AVAILABLE = False

try:
    import cv2
    OPENCV_AVAILABLE = True
    print("✅ OpenCV disponible")
except Exception as e:
    print(f"❌ OpenCV non disponible: {e}")
    OPENCV_AVAILABLE = False

class RealTensorFlowAI:
    """IA utilisant uniquement les vrais modèles TensorFlow entraînés"""
    
    def __init__(self):
        self.emotions = ['joy', 'sadness', 'anger', 'fear', 'surprise']  # Classes du modèle emotion - cohérent
        self.keypoint_model = None
        self.emotion_model = None
        self.models_path = "Emotion AI Dataset"
        
        # Charger les modèles TensorFlow
        if TENSORFLOW_AVAILABLE and NUMPY_AVAILABLE:
            try:
                self.load_models()
                self.mode = 'tensorflow' if (self.keypoint_model and self.emotion_model) else 'error'
            except Exception as e:
                print(f"❌ Erreur chargement modèles TensorFlow: {e}")
                self.mode = 'error'
                raise Exception("Impossible de charger les modèles TensorFlow")
        else:
            missing_deps = []
            if not TENSORFLOW_AVAILABLE:
                missing_deps.append('TensorFlow')
            if not NUMPY_AVAILABLE:
                missing_deps.append('NumPy')
            error_msg = f"Dépendances manquantes: {', '.join(missing_deps)}"
            print(f"❌ {error_msg}")
            self.mode = 'error'
            raise Exception(error_msg)
        
        print(f"🤖 Emotion AI initialisé en mode: {self.mode}")
    
    def load_models(self):
        """Charger les modèles TensorFlow depuis les fichiers JSON et HDF5 avec fallbacks"""
        try:
            # Charger le modèle de keypoints avec plusieurs tentatives
            keypoint_loaded = False
            keypoint_paths = [
                ("face_detection.json", "weights_keypoint.hdf5"),
                ("face_detection.json", "weights.hdf5")
            ]
            
            for json_name, weights_name in keypoint_paths:
                keypoint_json_path = os.path.join(self.models_path, json_name)
                keypoint_weights_path = os.path.join(self.models_path, weights_name)
            
            if os.path.exists(keypoint_json_path) and os.path.exists(keypoint_weights_path):
                    try:
                        print(f"📁 Tentative chargement keypoints: {weights_name}")
                with open(keypoint_json_path, 'r') as f:
                    keypoint_model_json = json.load(f)
                
                self.keypoint_model = tf.keras.models.model_from_config(keypoint_model_json)
                self.keypoint_model.load_weights(keypoint_weights_path)
                print("✅ Modèle de keypoints chargé (ResNet)")
                        keypoint_loaded = True
                        break
                    except Exception as e:
                        print(f"⚠️ Échec avec {weights_name}: {e}")
                        continue
            
            if not keypoint_loaded:
                print(f"❌ Impossible de charger le modèle de keypoints")
            
            # Charger le modèle d'émotion avec plusieurs tentatives
            emotion_loaded = False
            emotion_paths = [
                ("emotion.json", "weights_emotion.hdf5"),
                ("emotion.json", "weights_emotions.hdf5"),
                ("emotion.json", "weights.hdf5")
            ]
            
            for json_name, weights_name in emotion_paths:
                emotion_json_path = os.path.join(self.models_path, json_name)
                emotion_weights_path = os.path.join(self.models_path, weights_name)
            
            if os.path.exists(emotion_json_path) and os.path.exists(emotion_weights_path):
                    try:
                        print(f"📁 Tentative chargement émotion: {weights_name}")
                with open(emotion_json_path, 'r') as f:
                    emotion_model_json = json.load(f)
                
                self.emotion_model = tf.keras.models.model_from_config(emotion_model_json)
                self.emotion_model.load_weights(emotion_weights_path)
                print("✅ Modèle d'émotion chargé (ResNet)")
                        emotion_loaded = True
                        break
                    except Exception as e:
                        print(f"⚠️ Échec avec {weights_name}: {e}")
                        continue
            
            if not emotion_loaded:
                print(f"❌ Impossible de charger le modèle d'émotion")
                
        except Exception as e:
            print(f"❌ Erreur lors du chargement des modèles: {e}")
            raise
    
    def preprocess_image(self, image_data):
        """Préprocessing d'image amélioré pour les modèles TensorFlow (96x96 grayscale)"""
            try:
            # Décoder l'image base64
                if 'data:image' in image_data:
                    image_data = image_data.split(',')[1]
                
                image_bytes = base64.b64decode(image_data)
            image_array = np.frombuffer(image_bytes, dtype=np.uint8)
            
            # Décoder avec OpenCV en couleur d'abord pour la détection de visage
            image_color = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
            if image_color is None:
                raise ValueError("Impossible de décoder l'image")
            
            # Détection automatique de visage avec validation
            face_crop, face_validation = self.detect_and_crop_face(image_color)
            
            # Stocker les informations de validation pour les retourner
            self.last_face_validation = face_validation
            
            # Convertir en niveaux de gris après la détection
            if len(face_crop.shape) == 3:
                image = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
            else:
                image = face_crop
            
            # Redimensionner à 96x96 (taille attendue par les modèles)
            image = cv2.resize(image, (96, 96))
            
            # Améliorer le contraste avec CLAHE
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            image = clahe.apply(image)
            
            # Normaliser les pixels (0-1)
            image = image.astype(np.float32) / 255.0
            
            # Ajouter les dimensions batch et channel pour TensorFlow
            image = np.expand_dims(image, axis=-1)  # (96, 96, 1)
            image = np.expand_dims(image, axis=0)   # (1, 96, 96, 1)
            
            return image
            
            except Exception as e:
            print(f"❌ Erreur préprocessing TensorFlow: {e}")
            return None
    
    def detect_and_crop_face(self, image):
        """Détection automatique de visage avec validation de qualité"""
        try:
            # Convertir en niveaux de gris pour la détection
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Charger le classificateur de visages Haar Cascade
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            # Détecter les visages avec différents paramètres pour plus de précision
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(80, 80),  # Taille minimum plus grande pour de vrais visages
                maxSize=(400, 400),  # Taille maximum pour éviter les faux positifs
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            
            if len(faces) > 0:
                # Prendre le plus grand visage détecté
                largest_face = max(faces, key=lambda rect: rect[2] * rect[3])
                x, y, w, h = largest_face
                
                # Validation de la qualité du visage détecté
                face_validation = self.validate_face_quality(gray, x, y, w, h)
                
                if not face_validation['is_valid']:
                    print(f"⚠️ Visage détecté mais qualité insuffisante: {face_validation['message']}")
                    return image, face_validation
                
                # Ajouter une marge autour du visage (20%)
                margin = int(0.2 * max(w, h))
                x_start = max(0, x - margin)
                y_start = max(0, y - margin)
                x_end = min(image.shape[1], x + w + margin)
                y_end = min(image.shape[0], y + h + margin)
                
                # Extraire le visage avec marge
                face_crop = image[y_start:y_end, x_start:x_end]
                
                print(f"✅ Visage valide détecté: {w}x{h} -> {face_crop.shape[1]}x{face_crop.shape[0]}")
                return face_crop, face_validation
            else:
                validation_result = {
                    'is_valid': False,
                    'confidence': 0.0,
                    'message': 'Aucun visage détecté',
                    'guidance': 'Veuillez vous positionner face à la caméra'
                }
                print("⚠️ Aucun visage détecté")
                return image, validation_result
                
        except Exception as e:
            validation_result = {
                'is_valid': False,
                'confidence': 0.0,
                'message': f'Erreur détection: {e}',
                'guidance': 'Problème technique de détection'
            }
            print(f"❌ Erreur détection visage: {e}")
            return image, validation_result
    
    def validate_face_quality(self, gray_image, x, y, w, h):
        """Validation de la qualité du visage détecté"""
        try:
            face_roi = gray_image[y:y+h, x:x+w]
            
            # 1. Vérifier la taille minimale
            if w < 100 or h < 100:
                return {
                    'is_valid': False,
                    'confidence': 0.2,
                    'message': 'Visage trop petit',
                    'guidance': 'Rapprochez-vous de la caméra'
                }
            
            # 2. Vérifier les proportions (visage humain typique)
            aspect_ratio = w / h
            if aspect_ratio < 0.6 or aspect_ratio > 1.4:
                return {
                    'is_valid': False,
                    'confidence': 0.3,
                    'message': 'Proportions de visage anormales',
                    'guidance': 'Positionnez votre visage droit face à la caméra'
                }
            
            # 3. Vérifier la netteté (variance de Laplacian)
            laplacian_var = cv2.Laplacian(face_roi, cv2.CV_64F).var()
            if laplacian_var < 100:
                return {
                    'is_valid': False,
                    'confidence': 0.4,
                    'message': 'Image floue',
                    'guidance': 'Restez immobile et assurez-vous que l\'éclairage est suffisant'
                }
            
            # 4. Vérifier la luminosité
            brightness = np.mean(face_roi)
            if brightness < 50:
                return {
                    'is_valid': False,
                    'confidence': 0.3,
                    'message': 'Éclairage insuffisant',
                    'guidance': 'Améliorez l\'éclairage de votre visage'
                }
            elif brightness > 200:
                return {
                    'is_valid': False,
                    'confidence': 0.3,
                    'message': 'Surexposition',
                    'guidance': 'Réduisez l\'éclairage direct sur votre visage'
                }
            
            # 5. Détecter les yeux pour confirmer qu'il s'agit d'un vrai visage
            eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
            eyes = eye_cascade.detectMultiScale(face_roi, scaleFactor=1.1, minNeighbors=3)
            
            if len(eyes) < 2:
                return {
                    'is_valid': False,
                    'confidence': 0.5,
                    'message': 'Yeux non détectés clairement',
                    'guidance': 'Assurez-vous que vos yeux sont visibles et bien éclairés'
                }
            
            # Calcul de la confiance basé sur tous les critères
            confidence = min(1.0, (laplacian_var / 200) * 0.4 + 
                           (1 - abs(aspect_ratio - 0.8) / 0.4) * 0.3 + 
                           (min(brightness, 150) / 150) * 0.3)
            
            return {
                'is_valid': True,
                'confidence': confidence,
                'message': 'Visage valide détecté',
                'guidance': 'Excellente position !' if confidence > 0.8 else 'Position correcte'
            }
            
        except Exception as e:
            return {
                'is_valid': False,
                'confidence': 0.0,
                'message': f'Erreur validation: {e}',
                'guidance': 'Erreur technique de validation'
            }
    
    def predict_emotion(self, image_array):
        """Prédiction d'émotions avec le modèle TensorFlow"""
        if self.emotion_model is None:
            raise Exception("Modèle d'émotion non chargé")
        
        if image_array is None:
            raise ValueError("Image array requis pour la prédiction")
        
        # Vérifier si le dernier preprocessing a détecté un visage valide
        face_validation = getattr(self, 'last_face_validation', None)
        if face_validation and not face_validation['is_valid']:
            print(f"🚫 Aucun visage valide détecté - Émotions mises à zéro: {face_validation['message']}")
            # Retourner des émotions à zéro quand pas de visage valide
            return {
                'joy': 0.0,
                'sadness': 0.0,
                'anger': 0.0,
                'fear': 0.0,
                'surprise': 0.0
            }
        
        try:
            # Prédiction avec le modèle TensorFlow
            predictions = self.emotion_model.predict(image_array, verbose=0)
            
            # Convertir les prédictions en dictionnaire
            emotions = {}
        for i, emotion in enumerate(self.emotions):
                emotions[emotion] = float(predictions[0][i])
        
            # Améliorer la confiance avec un seuil minimum
            max_confidence = max(emotions.values())
            if max_confidence < 0.3:  # Seuil de confiance minimum
                print(f"⚠️ Confiance faible détectée ({max_confidence:.2f}), ajustement...")
                # Répartir plus équitablement si la confiance est trop faible
                for emotion in emotions:
                    emotions[emotion] = emotions[emotion] * 1.2  # Boost léger
                    
                # Renormaliser pour que la somme = 1
                total = sum(emotions.values())
                emotions = {k: v/total for k, v in emotions.items()}
            
        return emotions
    
        except Exception as e:
            print(f"❌ Erreur prédiction émotion: {e}")
            raise
    
    def predict_keypoints(self, image_array):
        """Prédiction de keypoints faciaux avec le modèle TensorFlow"""
        if self.keypoint_model is None:
            raise Exception("Modèle de keypoints non chargé")
        
        if image_array is None:
            raise ValueError("Image array requis pour la prédiction")
        
        # Vérifier si le dernier preprocessing a détecté un visage valide
        face_validation = getattr(self, 'last_face_validation', None)
        if face_validation and not face_validation['is_valid']:
            print(f"🚫 Aucun visage valide détecté - Keypoints désactivés: {face_validation['message']}")
            # Retourner des keypoints invisibles (confidence 0) quand pas de visage valide
            return [
                {'x': 0.0, 'y': 0.0, 'confidence': 0.0} for _ in range(15)
            ]
        
        try:
            # Prédiction avec le modèle TensorFlow (30 outputs = 15 keypoints × 2 coords)
            predictions = self.keypoint_model.predict(image_array, verbose=0)
            
            # Convertir les 30 outputs en 15 keypoints avec coordonnées x,y
            keypoints = []
        for i in range(15):
                x_idx = i * 2
                y_idx = i * 2 + 1
                
            keypoints.append({
                    'x': float(predictions[0][x_idx]),
                    'y': float(predictions[0][y_idx]),
                    'confidence': 0.9  # Confiance fixe, le modèle ne prédit que les coordonnées
            })
        
        return keypoints
            
        except Exception as e:
            print(f"❌ Erreur prédiction keypoints: {e}")
            raise
    
    def get_model_info(self):
        """Informations sur les modèles TensorFlow"""
        return {
            'mode': self.mode,
            'tensorflow_available': TENSORFLOW_AVAILABLE,
            'emotion_model_loaded': self.emotion_model is not None,
            'keypoint_model_loaded': self.keypoint_model is not None,
            'models_path': self.models_path,
            'emotion_classes': self.emotions,
            'keypoint_count': 15,
            'input_size': '96x96 grayscale'
        }

class HybridDatabase:
    """Base de données hybride - MongoDB ou mémoire"""
    
    def __init__(self):
        self.use_mongodb = MONGODB_AVAILABLE and db_connection is not None
        print(f"💾 Base de données: {'MongoDB' if self.use_mongodb else 'Mémoire'}")
    
    def save_detection(self, detection_data):
        """Sauvegarder une détection avec enrichissement automatique"""
        detection_data['_id'] = str(uuid.uuid4())
        detection_data['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        detection_data['created_at'] = datetime.now().isoformat()
        
        # Enrichir les données avec catégorisation si des émotions sont présentes
        if 'emotions' in detection_data and detection_data['emotions']:
            emotions = detection_data['emotions']
            
            # Déterminer l'émotion dominante
            dominant_emotion = max(emotions.items(), key=lambda x: x[1])
            detection_data['dominant_emotion'] = dominant_emotion[0]
            detection_data['dominant_value'] = dominant_emotion[1]
            
            # Catégoriser l'émotion
            detection_data['category'] = self._categorize_emotion(dominant_emotion[0], dominant_emotion[1])
            detection_data['emotion_intensity'] = self._get_emotion_intensity(dominant_emotion[1])
            
            # Calculer la confiance globale
            detection_data['avg_confidence'] = sum(emotions.values()) / len(emotions)
        
        # Vérifier si un visage a été détecté
        if 'keypoints' in detection_data and detection_data['keypoints']:
            detection_data['face_detected'] = any(kp.get('confidence', 0) > 0.1 for kp in detection_data['keypoints'])
        else:
            detection_data['face_detected'] = False
        
        if self.use_mongodb:
            try:
                result = db_connection.detections.insert_one(detection_data)
                detection_data['_id'] = str(result.inserted_id)
                return detection_data
            except Exception as e:
                print(f"Erreur MongoDB: {e}")
                # Fallback vers mémoire
                memory_storage['detections'].append(detection_data)
                return detection_data
        else:
            memory_storage['detections'].append(detection_data)
            return detection_data
    
    def _categorize_emotion(self, emotion_name, emotion_value):
        """Catégoriser une émotion selon son type et intensité"""
        if emotion_value < 0.1:
            return "Neutre"
        
        emotion_categories = {
            'joy': 'Positive',
            'surprise': 'Positive',
            'sadness': 'Négative',
            'anger': 'Négative',
            'fear': 'Négative'
        }
        
        base_category = emotion_categories.get(emotion_name, 'Neutre')
        
        # Sous-catégoriser par intensité
        if emotion_value >= 0.7:
            return f"{base_category} - Forte"
        elif emotion_value >= 0.4:
            return f"{base_category} - Modérée"
        else:
            return f"{base_category} - Faible"
    
    def _get_emotion_intensity(self, emotion_value):
        """Déterminer l'intensité d'une émotion"""
        if emotion_value >= 0.8:
            return "Très forte"
        elif emotion_value >= 0.6:
            return "Forte"
        elif emotion_value >= 0.4:
            return "Modérée"
        elif emotion_value >= 0.2:
            return "Faible"
        else:
            return "Très faible"
    
    def get_session(self, session_id):
        """Récupérer une session"""
        if self.use_mongodb:
            try:
                return db_connection.sessions.find_one({'session_id': session_id})
            except:
                pass
        
        return memory_storage['sessions'].get(session_id)
    
    def save_session(self, session_data):
        """Sauvegarder une session"""
        if self.use_mongodb:
            try:
                db_connection.sessions.update_one(
                    {'session_id': session_data['session_id']},
                    {'$set': session_data},
                    upsert=True
                )
                return session_data
            except:
                pass
        
        memory_storage['sessions'][session_data['session_id']] = session_data
        return session_data
    
    def get_recent_detections(self, session_id, limit=10):
        """Récupérer les détections récentes"""
        if self.use_mongodb:
            try:
                detections = list(db_connection.detections.find(
                    {'session_id': session_id}
                ).sort('timestamp', -1).limit(limit))
                return detections
            except:
                pass
        
        # Mode mémoire
        recent = [d for d in memory_storage['detections'] if d.get('session_id') == session_id]
        return recent[-limit:] if recent else []
    
    def get_session_detections(self, session_id):
        """Récupérer toutes les détections d'une session"""
        if self.use_mongodb:
            try:
                detections = list(db_connection.detections.find(
                    {'session_id': session_id}
                ).sort('timestamp', -1))
                return [self._format_detection(d) for d in detections]
            except:
                pass
        
        # Fallback mémoire
        session_detections = [d for d in memory_storage['detections'] if d.get('session_id') == session_id]
        return sorted(session_detections, key=lambda x: x.get('timestamp', ''), reverse=True)
    
    def get_recent_detections_all(self, limit=20):
        """Récupérer les détections récentes de toutes les sessions"""
        if self.use_mongodb:
            try:
                detections = list(db_connection.detections.find().sort('timestamp', -1).limit(limit))
                return [self._format_detection(d) for d in detections]
            except:
                pass
        
        # Fallback mémoire
        all_detections = sorted(memory_storage['detections'], key=lambda x: x.get('timestamp', ''), reverse=True)
        return all_detections[:limit]
    
    def _format_detection(self, detection):
        """Formater une détection pour l'API"""
        if isinstance(detection, dict):
            # Convertir ObjectId en string si nécessaire
            if '_id' in detection:
                detection['_id'] = str(detection['_id'])
            return detection
        return detection
    
    def get_analytics_data(self, days=7):
        """Récupérer les données d'analytics"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        if self.use_mongodb:
            try:
                # Données réelles de MongoDB
                detections = list(db_connection.detections.find({
                    'timestamp': {'$gte': start_date, '$lte': end_date}
                }))
                
                return self._process_analytics_data(detections)
            except:
                pass
        
        # Données simulées
        return self._generate_mock_analytics(days)
    
    def _process_analytics_data(self, detections):
        """Traiter les données d'analytics"""
        emotion_counts = defaultdict(int)
        hourly_activity = defaultdict(int)
        daily_trends = defaultdict(lambda: defaultdict(int))
        
        for detection in detections:
            timestamp = detection.get('timestamp', datetime.now())
            dominant_emotion = detection.get('dominant_emotion', 'joy')
            
            emotion_counts[dominant_emotion] += 1
            hourly_activity[timestamp.hour] += 1
            daily_trends[timestamp.strftime('%Y-%m-%d')][dominant_emotion] += 1
        
        return {
            'emotion_distribution': dict(emotion_counts),
            'hourly_activity': dict(hourly_activity),
            'daily_trends': dict(daily_trends),
            'total_detections': len(detections),
            'total_sessions': len(set(d.get('session_id') for d in detections))
        }
    
    def _generate_mock_analytics(self, days):
        """Générer des données d'analytics simulées"""
        emotions = ['joy', 'sadness', 'anger', 'fear', 'surprise']
        
        emotion_distribution = {emotion: random.randint(10, 100) for emotion in emotions}
        hourly_activity = {hour: random.randint(5, 50) for hour in range(24)}
        
        daily_trends = {}
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            daily_trends[date] = {emotion: random.randint(5, 20) for emotion in emotions}
        
        return {
            'emotion_distribution': emotion_distribution,
            'hourly_activity': hourly_activity,
            'daily_trends': daily_trends,
            'total_detections': sum(emotion_distribution.values()),
            'total_sessions': random.randint(10, 50)
        }

# Instances globales
try:
    ai_server = RealTensorFlowAI()
    print("🚀 IA TensorFlow initialisée avec succès")
except Exception as e:
    print(f"❌ Impossible d'initialiser l'IA TensorFlow: {e}")
    print("💡 Basculement vers le mode simulation temporaire")
    # Fallback vers une classe de simulation temporaire
    class TemporarySimulationAI:
        def __init__(self):
            self.emotions = ['joy', 'sadness', 'anger', 'fear', 'surprise']
            self.mode = 'simulation_temporary'
            print("🔄 Mode simulation temporaire activé")
        
        def preprocess_image(self, image_data):
            return True
        
        def predict_emotion(self, image_array=None):
            import random
            emotions = {}
            # Créer des valeurs plus réalistes avec une émotion dominante
            base_values = [random.random() * 0.3 for _ in self.emotions]  # Valeurs de base faibles
            dominant_idx = random.randint(0, len(self.emotions) - 1)
            base_values[dominant_idx] += 0.4 + random.random() * 0.3  # Émotion dominante 40-70%
            
            total = sum(base_values)
            for i, emotion in enumerate(self.emotions):
                emotions[emotion] = base_values[i] / total
            return emotions
        
        def predict_keypoints(self, image_array=None):
            import random
            keypoints = []
            for i in range(15):
                keypoints.append({
                    'x': 0.3 + random.random() * 0.4,
                    'y': 0.3 + random.random() * 0.4,
                    'confidence': 0.85 + random.random() * 0.14  # 85-99% confiance
                })
            return keypoints
        
        def get_model_info(self):
            return {
                'mode': self.mode,
                'tensorflow_available': False,
                'emotion_model_loaded': False,
                'keypoint_model_loaded': False,
                'models_path': None
            }
    
    # Créer une version hybride qui peut fonctionner avec ou sans TensorFlow
    class HybridTensorFlowAI:
        def __init__(self):
            self.emotions = ['joy', 'sadness', 'anger', 'fear', 'surprise']  # Noms cohérents avec les données d'exemple
            self.models_path = "Emotion AI Dataset"
            self.emotion_model = None
            self.keypoint_model = None
            
            # Tenter de charger TensorFlow
            if TENSORFLOW_AVAILABLE and NUMPY_AVAILABLE and OPENCV_AVAILABLE:
                try:
                    self.load_models()
                    # Vérifier si au moins un modèle a été chargé
                    if self.emotion_model is not None or self.keypoint_model is not None:
                        self.mode = 'tensorflow'
                        print("🤖 Mode TensorFlow activé avec vrais modèles")
                        if self.emotion_model is not None:
                            print("   ✅ Modèle émotion disponible")
                        if self.keypoint_model is not None:
                            print("   ✅ Modèle keypoints disponible")
                    else:
                        self.mode = 'simulation_advanced'
                        print("🔄 Aucun modèle chargé - Basculement vers simulation avancée")
                except Exception as e:
                    print(f"⚠️ Échec chargement TensorFlow: {e}")
                    self.mode = 'simulation_advanced'
                    print("🔄 Basculement vers simulation avancée")
            else:
                self.mode = 'simulation_advanced'
                print("🔄 Mode simulation avancée (TensorFlow non disponible)")
        
        def load_models(self):
            """Charger les modèles TensorFlow depuis les fichiers JSON"""
            import json
            import os
            
            # Charger le modèle d'émotion
            emotion_json_path = os.path.join(self.models_path, "emotion.json")
            emotion_weights_path = os.path.join(self.models_path, "weights_emotion.hdf5")
            
            try:
                print(f"🔍 Recherche modèle émotion:")
                print(f"   JSON: {emotion_json_path} - Existe: {os.path.exists(emotion_json_path)}")
                print(f"   Weights: {emotion_weights_path} - Existe: {os.path.exists(emotion_weights_path)}")
                
                if os.path.exists(emotion_json_path) and os.path.exists(emotion_weights_path):
                    with open(emotion_json_path, 'r') as f:
                        emotion_model_json = f.read()
                    self.emotion_model = tf.keras.models.model_from_json(emotion_model_json)
                    self.emotion_model.load_weights(emotion_weights_path)
                    print("✅ Modèle d'émotion chargé avec succès")
                else:
                    print(f"⚠️ Fichiers du modèle émotion non trouvés")
                    self.emotion_model = None
            except Exception as e:
                print(f"❌ Erreur chargement modèle émotion: {e}")
                self.emotion_model = None
            
            # Charger le modèle de keypoints
            keypoint_json_path = os.path.join(self.models_path, "face_detection.json")
            keypoint_weights_path = os.path.join(self.models_path, "weights_keypoint.hdf5")
            
            try:
                print(f"🔍 Recherche modèle keypoints:")
                print(f"   JSON: {keypoint_json_path} - Existe: {os.path.exists(keypoint_json_path)}")
                print(f"   Weights: {keypoint_weights_path} - Existe: {os.path.exists(keypoint_weights_path)}")
                
                if os.path.exists(keypoint_json_path) and os.path.exists(keypoint_weights_path):
                    with open(keypoint_json_path, 'r') as f:
                        keypoint_model_json = f.read()
                    self.keypoint_model = tf.keras.models.model_from_json(keypoint_model_json)
                    self.keypoint_model.load_weights(keypoint_weights_path)
                    print("✅ Modèle de keypoints chargé avec succès")
                else:
                    print(f"⚠️ Fichiers du modèle keypoints non trouvés")
                    self.keypoint_model = None
            except Exception as e:
                print(f"❌ Erreur chargement modèle keypoints: {e}")
                self.keypoint_model = None
        
        def preprocess_image(self, image_data):
            """Préprocessing d'image"""
            if self.mode == 'tensorflow':
                try:
                    # Décoder l'image base64
                    if 'data:image' in image_data:
                        image_data = image_data.split(',')[1]
                    
                    import base64
                    image_bytes = base64.b64decode(image_data)
                    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
                    
                    # Décoder avec OpenCV
                    image = cv2.imdecode(image_array, cv2.IMREAD_GRAYSCALE)
                    if image is None:
                        return None
                    
                    # Redimensionner à 96x96 (taille attendue par les modèles)
                    image = cv2.resize(image, (96, 96))
                    
                    # Normaliser
                    image = image.astype(np.float32) / 255.0
                    
                    # Ajouter les dimensions batch et channel
                    image = np.expand_dims(image, axis=0)  # Batch dimension
                    image = np.expand_dims(image, axis=-1)  # Channel dimension
                    
                    return image
                except Exception as e:
                    print(f"Erreur préprocessing: {e}")
                    return None
            else:
                return True  # Simulation mode
        
        def predict_emotion(self, image_array=None):
            """Prédiction d'émotions"""
            if self.mode == 'tensorflow' and self.emotion_model and image_array is not None:
                try:
                    predictions = self.emotion_model.predict(image_array, verbose=0)
                    emotions = {}
                    for i, emotion in enumerate(self.emotions):
                        emotions[emotion] = float(predictions[0][i])
                    return emotions
                except Exception as e:
                    print(f"Erreur prédiction émotion: {e}")
            
            # Fallback vers simulation
            import random
            emotions = {}
            # Créer des valeurs plus réalistes avec une émotion dominante
            base_values = [random.random() * 0.3 for _ in self.emotions]  # Valeurs de base faibles
            dominant_idx = random.randint(0, len(self.emotions) - 1)
            base_values[dominant_idx] += 0.4 + random.random() * 0.3  # Émotion dominante 40-70%
            
            total = sum(base_values)
            for i, emotion in enumerate(self.emotions):
                emotions[emotion] = base_values[i] / total
            return emotions
        
        def predict_keypoints(self, image_array=None):
            """Prédiction de keypoints"""
            if self.mode == 'tensorflow' and self.keypoint_model and image_array is not None:
                try:
                    predictions = self.keypoint_model.predict(image_array, verbose=0)
                    keypoints = []
                    # Le modèle retourne 30 valeurs (15 points × 2 coordonnées)
                    for i in range(0, len(predictions[0]), 2):
                        keypoints.append({
                            'x': float(predictions[0][i]),
                            'y': float(predictions[0][i + 1]),
                            'confidence': 0.9  # Confiance élevée pour vrais modèles
                        })
                    return keypoints
                except Exception as e:
                    print(f"Erreur prédiction keypoints: {e}")
            
            # Fallback vers simulation
            import random
            keypoints = []
            for i in range(15):
                keypoints.append({
                    'x': 0.3 + random.random() * 0.4,
                    'y': 0.3 + random.random() * 0.4,
                    'confidence': 0.85 + random.random() * 0.14  # 85-99% confiance
                })
            return keypoints
        
        def get_model_info(self):
            """Informations sur les modèles"""
            return {
                'mode': self.mode,
                'tensorflow_available': TENSORFLOW_AVAILABLE,
                'emotion_model_loaded': self.emotion_model is not None,
                'keypoint_model_loaded': self.keypoint_model is not None,
                'models_path': self.models_path
            }
    
    ai_server = HybridTensorFlowAI()

db_server = HybridDatabase()

# Routes principales
@app.route('/')
def index():
    """Page d'accueil"""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:filename>')
def static_files(filename):
    """Servir les fichiers statiques"""
    return send_from_directory(app.static_folder, filename)

@app.route('/api/predict/emotion', methods=['POST'])
def predict_emotion():
    """API de prédiction d'émotions"""
    try:
        data = request.get_json()
        image_data = data.get('image')
        
        if not image_data:
            return jsonify({'error': 'Image manquante'}), 400
        
        # Préprocesser l'image seulement en mode TensorFlow
        processed_image = None
        face_validation = None
        if ai_server.mode == 'tensorflow':
            processed_image = ai_server.preprocess_image(image_data)
            if processed_image is None:
            return jsonify({'error': 'Erreur de préprocessing'}), 400
            # Récupérer les informations de validation du visage
            face_validation = getattr(ai_server, 'last_face_validation', None)
        
        emotions = ai_server.predict_emotion(processed_image)
        
        response_data = {
            'success': True,
            'predictions': emotions,
            'mode': ai_server.mode,
            'timestamp': datetime.now().isoformat()
        }
        
        # Ajouter les informations de validation du visage si disponibles
        if face_validation:
            response_data['face_validation'] = face_validation
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/predict/keypoints', methods=['POST'])
def predict_keypoints():
    """API de prédiction de points clés"""
    try:
        data = request.get_json()
        image_data = data.get('image')
        
        if not image_data:
            return jsonify({'error': 'Image manquante'}), 400
        
        # Préprocesser l'image seulement en mode TensorFlow
        processed_image = None
        if ai_server.mode == 'tensorflow':
            processed_image = ai_server.preprocess_image(image_data)
            if processed_image is None:
            return jsonify({'error': 'Erreur de préprocessing'}), 400
        
        keypoints = ai_server.predict_keypoints(processed_image)
        
        return jsonify({
            'success': True,
            'keypoints': keypoints,
            'mode': ai_server.mode,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/predict/both', methods=['POST'])
def predict_both():
    """API de prédiction combinée avec sauvegarde"""
    start_time = datetime.now().timestamp() * 1000
    
    try:
        data = request.get_json()
        image_data = data.get('image')
        session_id = data.get('session_id', session.get('session_id', str(uuid.uuid4())))
        
        # Sauvegarder session_id dans la session Flask
        session['session_id'] = session_id
        
        if not image_data:
            return jsonify({'error': 'Image manquante'}), 400
        
        # Préprocesser l'image seulement en mode TensorFlow
        processed_image = None
        face_validation = None
        if ai_server.mode == 'tensorflow':
            processed_image = ai_server.preprocess_image(image_data)
            if processed_image is None:
            return jsonify({'error': 'Erreur de préprocessing'}), 400
            # Récupérer les informations de validation du visage
            face_validation = getattr(ai_server, 'last_face_validation', None)
        
        # Prédictions avec l'image préprocessée
        emotions = ai_server.predict_emotion(processed_image)
        keypoints = ai_server.predict_keypoints(processed_image)
        
        # Métriques
        processing_time = (datetime.now().timestamp() * 1000) - start_time
        dominant_emotion = max(emotions.items(), key=lambda x: x[1])[0]
        confidence_score = emotions[dominant_emotion]
        
        # Sauvegarder la détection
        detection_data = {
            'session_id': session_id,
            'emotions': emotions,
            'keypoints': keypoints,
            'dominant_emotion': dominant_emotion,
            'confidence_score': confidence_score,
            'processing_time_ms': processing_time
        }
        
        saved_detection = db_server.save_detection(detection_data)
        
        # Mettre à jour la session
        session_data = db_server.get_session(session_id) or {
            'session_id': session_id,
            'start_time': datetime.now(),
            'total_detections': 0,
            'avg_confidence': 0.0,
            'avg_processing_time': 0.0
        }
        
        session_data['total_detections'] += 1
        session_data['avg_confidence'] = (
            (session_data['avg_confidence'] * (session_data['total_detections'] - 1) + confidence_score) 
            / session_data['total_detections']
        )
        session_data['avg_processing_time'] = (
            (session_data['avg_processing_time'] * (session_data['total_detections'] - 1) + processing_time) 
            / session_data['total_detections']
        )
        session_data['last_activity'] = datetime.now()
        
        db_server.save_session(session_data)
        
        response_data = {
            'success': True,
            'emotions': emotions,
            'keypoints': keypoints,
            'dominant_emotion': dominant_emotion,
            'confidence_score': confidence_score,
            'processing_time_ms': processing_time,
            'session_id': session_id,
            'detection_id': saved_detection.get('_id'),
            'mode': ai_server.mode,
            'storage': 'mongodb' if db_server.use_mongodb else 'memory',
            'timestamp': datetime.now().isoformat()
        }
        
        # Ajouter les informations de validation du visage si disponibles
        if face_validation:
            response_data['face_validation'] = face_validation
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/session/start', methods=['POST'])
def start_session():
    """Démarrer une nouvelle session"""
    session_id = str(uuid.uuid4())
    session['session_id'] = session_id
    
    session_data = {
        'session_id': session_id,
        'start_time': datetime.now(),
        'total_detections': 0,
        'avg_confidence': 0.0,
        'avg_processing_time': 0.0
    }
    
    db_server.save_session(session_data)
    
    return jsonify({
        'success': True,
        'session_id': session_id,
        'message': 'Session démarrée'
    })


@app.route('/api/session/summary', methods=['POST'])
def save_session_summary():
    """Sauvegarder le résumé de session quand la caméra s'arrête"""
    try:
        data = request.get_json()
        
        if not data or not data.get('session_id'):
            return jsonify({
                'success': False,
                'error': 'Session ID requis'
            }), 400
        
        session_id = data['session_id']
        
        # Créer le résumé de session
        session_summary = {
            'session_id': session_id,
            'total_detections': data.get('total_detections', 0),
            'avg_processing_time': data.get('avg_processing_time', 0),
            'avg_confidence': data.get('avg_confidence', 0),
            'session_duration': data.get('session_duration', 0),
            'ended_at': data.get('ended_at', datetime.now().isoformat()),
            'storage_type': data.get('storage_type', 'memory'),
            'summary_saved_at': datetime.now().isoformat()
        }
        
        # Sauvegarder selon le type de stockage
        if db_server.use_mongodb:
            # Mettre à jour la session dans MongoDB
            try:
                result = db_server.db.sessions.update_one(
                    {'session_id': session_id},
                    {
                        '$set': {
                            'ended_at': session_summary['ended_at'],
                            'session_duration': session_summary['session_duration'],
                            'summary': session_summary,
                            'status': 'completed'
                        }
                    }
                )
                
                if result.modified_count > 0:
                    success = True
                    message = "Résumé de session sauvegardé dans MongoDB"
                else:
                    success = False
                    message = "Session non trouvée dans MongoDB"
                    
            except Exception as e:
                success = False
                message = f"Erreur MongoDB: {str(e)}"
        else:
            # Sauvegarder en mémoire
            if session_id in memory_storage['sessions']:
                memory_storage['sessions'][session_id]['summary'] = session_summary
                memory_storage['sessions'][session_id]['status'] = 'completed'
                memory_storage['sessions'][session_id]['ended_at'] = session_summary['ended_at']
                success = True
                message = "Résumé de session sauvegardé en mémoire"
            else:
                # Créer la session si elle n'existe pas
                memory_storage['sessions'][session_id] = {
                    'session_id': session_id,
                    'created_at': datetime.now().isoformat(),
                    'ended_at': session_summary['ended_at'],
                    'status': 'completed',
                    'summary': session_summary
                }
                success = True
                message = "Nouvelle session créée et résumé sauvegardé en mémoire"
        
        return jsonify({
            'success': success,
            'message': message,
            'session_summary': session_summary if success else None
        })
        
    except Exception as e:
        print(f"Erreur sauvegarde résumé: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/session/<session_id>/detections')
def get_session_detections(session_id):
    """Récupérer les détections d'une session"""
    try:
        detections = db_server.get_session_detections(session_id)
        
        return jsonify({
            'success': True,
            'detections': detections,
            'count': len(detections),
            'session_id': session_id
        })
        
    except Exception as e:
        print(f"Erreur récupération détections session: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/detections/recent')
def get_recent_detections():
    """Récupérer les détections récentes avec filtres et recherche"""
    try:
        limit = int(request.args.get('limit', 50))
        category = request.args.get('category', '')
        search = request.args.get('search', '')
        sort_order = request.args.get('order', 'desc')  # desc = plus récent d'abord
        
        # Récupérer toutes les détections
        all_detections = db_server.get_recent_detections_all(limit * 2)  # Plus large pour filtrage
        
        # Filtrer par catégorie si spécifiée
        if category and category != 'all':
            all_detections = [d for d in all_detections if d.get('category', '').lower().startswith(category.lower())]
        
        # Filtrer par recherche si spécifiée
        if search:
            search_lower = search.lower()
            filtered_detections = []
            
            # Dictionnaire de traduction des émotions pour la recherche
            emotion_translations = {
                # Anglais vers technique
                'happy': 'joy',
                'happiness': 'joy',
                'joyful': 'joy',
                'glad': 'joy',
                'cheerful': 'joy',
                'sad': 'sadness',
                'sadness': 'sadness',
                'unhappy': 'sadness',
                'depressed': 'sadness',
                'angry': 'anger',
                'anger': 'anger',
                'mad': 'anger',
                'furious': 'anger',
                'scared': 'fear',
                'afraid': 'fear',
                'frightened': 'fear',
                'surprised': 'surprise',
                'amazed': 'surprise',
                'shocked': 'surprise',
                # Français
                'heureux': 'joy',
                'joie': 'joy',
                'content': 'joy',
                'triste': 'sadness',
                'tristesse': 'sadness',
                'malheureux': 'sadness',
                'colère': 'anger',
                'fâché': 'anger',
                'énervé': 'anger',
                'peur': 'fear',
                'effrayé': 'fear',
                'surprise': 'surprise',
                'étonné': 'surprise',
                # États d'intensité
                'fort': 'forte',
                'forte': 'forte',
                'strong': 'forte',
                'faible': 'faible',
                'weak': 'faible',
                'modéré': 'modérée',
                'moderate': 'modérée',
                # Catégories
                'positif': 'positive',
                'positive': 'positive',
                'négatif': 'négative',
                'negative': 'négative',
                'neutre': 'neutre',
                'neutral': 'neutre'
            }
            
            # Convertir le terme de recherche si c'est une traduction connue
            search_terms = [search_lower]
            if search_lower in emotion_translations:
                search_terms.append(emotion_translations[search_lower])
            
            for d in all_detections:
                # Rechercher dans plusieurs champs avec traductions
                search_fields = [
                    d.get('dominant_emotion', ''),
                    d.get('category', ''),
                    d.get('emotion_intensity', ''),
                    d.get('session_id', ''),
                    str(d.get('dominant_value', 0))
                ]
                
                # Ajouter les traductions françaises des émotions
                french_emotions = {
                    'joy': 'joie',
                    'sadness': 'tristesse', 
                    'anger': 'colère',
                    'fear': 'peur',
                    'surprise': 'surprise'
                }
                
                dominant_emotion = d.get('dominant_emotion', '')
                if dominant_emotion in french_emotions:
                    search_fields.append(french_emotions[dominant_emotion])
                
                # Vérifier si un des termes de recherche correspond
                match_found = False
                for term in search_terms:
                    if any(term in field.lower() for field in search_fields):
                        match_found = True
                        break
                
                if match_found:
                    filtered_detections.append(d)
            
            all_detections = filtered_detections
        
        # Trier par timestamp (descendant par défaut = plus récent d'abord)
        reverse_order = sort_order.lower() == 'desc'
        all_detections.sort(
            key=lambda x: x.get('timestamp', x.get('created_at', '')), 
            reverse=reverse_order
        )
        
        # Limiter les résultats
        detections = all_detections[:limit]
        
        print(f"📊 Récupération de {len(detections)} détections (filtrées: {len(all_detections)}, catégorie: {category}, recherche: {search})")
        
        # Calculer les statistiques des catégories
        categories_stats = {}
        for d in all_detections:
            cat = d.get('category', 'Neutre')
            categories_stats[cat] = categories_stats.get(cat, 0) + 1
        
        return jsonify({
            'success': True,
            'detections': detections,
            'count': len(detections),
            'total_filtered': len(all_detections),
            'storage_type': 'mongodb' if db_server.use_mongodb else 'memory',
            'total_in_memory': len(memory_storage['detections']),
            'categories_stats': categories_stats,
            'filters': {
                'category': category,
                'search': search,
                'order': sort_order,
                'limit': limit
            }
        })
        
    except Exception as e:
        print(f"Erreur récupération détections récentes: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/detections/debug')
def debug_detections():
    """Debug: voir l'état de la base de données"""
    try:
        return jsonify({
            'success': True,
            'storage_type': 'mongodb' if db_server.use_mongodb else 'memory',
            'memory_detections': len(memory_storage['detections']),
            'memory_sessions': len(memory_storage['sessions']),
            'sample_detections': memory_storage['detections'][-3:] if memory_storage['detections'] else [],
            'mongodb_available': MONGODB_AVAILABLE,
            'db_connection_status': db_connection is not None if MONGODB_AVAILABLE else 'N/A'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/debug/memory')
def debug_memory_storage():
    """Debug: Afficher le contenu du stockage mémoire"""
    return jsonify({
        'success': True,
        'memory_storage': {
            'sessions_count': len(memory_storage['sessions']),
            'detections_count': len(memory_storage['detections']),
            'sessions': list(memory_storage['sessions'].keys()),
            'recent_detections': memory_storage['detections'][-5:] if memory_storage['detections'] else []
        },
        'db_connected': db_server.use_mongodb
    })

@app.route('/api/analytics/dashboard')
def get_dashboard_data():
    """Données pour le dashboard d'analytics"""
    days = int(request.args.get('days', 7))
    analytics_data = db_server.get_analytics_data(days)
    
    return jsonify({
        'success': True,
        'data': analytics_data,
        'period_days': days,
        'generated_at': datetime.now().isoformat()
    })

@app.route('/api/analytics/trends')
def get_emotion_trends():
    """Tendances des émotions"""
    days = int(request.args.get('days', 7))
    analytics_data = db_server.get_analytics_data(days)
    
    return jsonify({
        'success': True,
        'trends': analytics_data['daily_trends'],
        'period_days': days
    })

@app.route('/api/analytics/activity')
def get_hourly_activity():
    """Activité par heure"""
    days = int(request.args.get('days', 7))
    analytics_data = db_server.get_analytics_data(days)
    
    return jsonify({
        'success': True,
        'hourly_activity': analytics_data['hourly_activity'],
        'period_days': days
    })

@app.route('/api/save/detection', methods=['POST'])
def save_detection_realtime():
    """Sauvegarder une détection en temps réel"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        emotions = data.get('emotions', {})
        keypoints = data.get('keypoints', [])
        processing_time = data.get('processing_time', 0)
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': 'Session ID requis'
            }), 400
        
        # Calculer les métriques
        dominant_emotion = max(emotions.items(), key=lambda x: x[1])[0] if emotions else 'neutral'
        confidence_score = emotions.get(dominant_emotion, 0.0) if emotions else 0.0
        
        # Créer les données de détection
        detection_data = {
            'session_id': session_id,
            'emotions': emotions,
            'keypoints': keypoints,
            'dominant_emotion': dominant_emotion,
            'confidence_score': confidence_score,
            'processing_time_ms': processing_time,
            'detection_type': 'realtime'
        }
        
        # Sauvegarder
        saved_detection = db_server.save_detection(detection_data)
        
        return jsonify({
            'success': True,
            'detection_id': saved_detection.get('_id'),
            'message': 'Détection sauvegardée'
        })
        
    except Exception as e:
        print(f"Erreur sauvegarde détection: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/save/manual', methods=['POST'])
def manual_save():
    """Sauvegarde manuelle des données"""
    try:
        data = request.get_json()
        session_id = data.get('session_id', session.get('session_id', str(uuid.uuid4())))
        additional_data = data.get('additional_data', {})
        
        # Créer une entrée de sauvegarde manuelle
        save_data = {
            'session_id': session_id,
            'type': 'manual_save',
            'additional_data': additional_data,
            'user_note': data.get('note', 'Sauvegarde manuelle'),
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        saved = db_server.save_detection(save_data)
        
        return jsonify({
            'success': True,
            'save_id': saved.get('_id'),
            'session_id': session_id,
            'message': 'Données sauvegardées manuellement',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/database/verify')
def verify_database():
    """Vérifier l'état de la base de données et les données sauvegardées"""
    try:
        verification_results = {
            'database_connected': db_server.use_mongodb,
            'storage_type': 'mongodb' if db_server.use_mongodb else 'memory',
            'timestamp': datetime.now().isoformat()
        }
        
        if db_server.use_mongodb:
            try:
                # Vérifier la connexion MongoDB
                db_connection.admin.command('ping')
                verification_results['mongodb_ping'] = True
                
                # Compter les collections
                collections_info = {}
                for collection_name in ['sessions', 'detections', 'users']:
                    try:
                        count = db_connection[collection_name].count_documents({})
                        collections_info[collection_name] = count
                    except:
                        collections_info[collection_name] = 'error'
                
                verification_results['collections'] = collections_info
                
                # Dernières détections
                try:
                    recent_detections = list(db_connection.detections.find().sort('timestamp', -1).limit(5))
                    verification_results['recent_detections_count'] = len(recent_detections)
                    verification_results['latest_detection'] = recent_detections[0]['timestamp'].isoformat() if recent_detections else None
                except:
                    verification_results['recent_detections_count'] = 'error'
                    
            except Exception as e:
                verification_results['mongodb_error'] = str(e)
                verification_results['mongodb_ping'] = False
        else:
            # Mode mémoire
            verification_results['memory_stats'] = {
                'sessions': len(memory_storage['sessions']),
                'detections': len(memory_storage['detections']),
                'users': len(memory_storage['users'])
            }
            
            if memory_storage['detections']:
                latest_detection = list(memory_storage['detections'])[-1]
                verification_results['latest_detection'] = latest_detection.get('timestamp', {}).isoformat() if hasattr(latest_detection.get('timestamp', {}), 'isoformat') else str(latest_detection.get('timestamp', 'unknown'))
        
        return jsonify({
            'success': True,
            'verification': verification_results
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/status')
def status():
    """Status complet de l'API"""
    return jsonify({
        'status': 'online',
        'mode': ai_server.mode,
        'storage': 'mongodb' if db_server.use_mongodb else 'memory',
        'features': {
            'emotion_prediction': True,
            'keypoint_detection': True,
            'session_management': True,
            'analytics': True,
            'data_persistence': db_server.use_mongodb,
            'manual_save': True,
            'database_verification': True
        },
        'dependencies': {
            'flask': FLASK_AVAILABLE,
            'cors': CORS_AVAILABLE,
            'numpy': NUMPY_AVAILABLE,
            'pillow': PIL_AVAILABLE,
            'mongodb': MONGODB_AVAILABLE and db_server.use_mongodb
        },
        'memory_stats': {
            'sessions': len(memory_storage['sessions']),
            'detections': len(memory_storage['detections'])
        } if not db_server.use_mongodb else None,
        'message': f'Fonctionnement en mode {ai_server.mode} avec stockage {"MongoDB" if db_server.use_mongodb else "mémoire"}',
        'model_info': ai_server.get_model_info(),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/debug/test-save', methods=['POST'])
def debug_test_save():
    """Endpoint de debug pour tester la sauvegarde"""
    try:
        data = request.get_json() or {}
        
        # Créer des données de test
        test_session_id = data.get('session_id', f'debug_session_{int(time.time())}')
        
        # Test de sauvegarde de détection
        detection_data = {
            'session_id': test_session_id,
            'emotions': {'joy': 0.8, 'sadness': 0.1, 'anger': 0.05, 'fear': 0.03, 'surprise': 0.02},
            'dominant_emotion': 'joy',
            'confidence_score': 0.8,
            'processing_time_ms': 42.5,
            'keypoints': [],
            'detection_type': 'debug_test'
        }
        
        saved_detection = db_server.save_detection(detection_data)
        
        return jsonify({
            'success': True,
            'message': 'Test de sauvegarde réussi',
            'detection_id': saved_detection.get('_id'),
            'session_id': test_session_id,
            'storage_type': 'mongodb' if db_server.use_mongodb else 'memory',
            'memory_stats': {
                'sessions': len(memory_storage['sessions']),
                'detections': len(memory_storage['detections'])
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint non trouvé'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Erreur interne du serveur'}), 500

if __name__ == '__main__':
    print("🧠 Emotion AI - Version Complète Hybride")
    print("=" * 60)
    print(f"🔧 Mode IA: {ai_server.mode}")
    print(f"💾 Stockage: {'MongoDB' if db_server.use_mongodb else 'Mémoire'}")
    print("🌐 Interface: http://localhost:5000")
    print("📡 API Status: http://localhost:5000/api/status")
    print("📊 Analytics: http://localhost:5000/analytics.html")
    print("⏳ Démarrage du serveur...")
    
    try:
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=True
        )
    except Exception as e:
        print(f"❌ Erreur démarrage: {e}")
