#!/usr/bin/env python3
"""
Serveur Flask pour l'application Emotion AI
Sert le frontend et gère les appels aux modèles TensorFlow avec MongoDB
"""

from flask import Flask, render_template, request, jsonify, send_from_directory, session
from flask_cors import CORS
from flask_pymongo import PyMongo
import numpy as np
import cv2
import base64
import tensorflow as tf
from tensorflow import keras
import json
import os
import logging
from datetime import datetime, timedelta
import io
from PIL import Image
import uuid
from functools import wraps

# Imports locaux
from config import get_config
from models import EmotionDatabase, User, Session as UserSession, EmotionDetection

# Configuration du logging
config_class = get_config()
logging.basicConfig(level=getattr(logging, config_class.LOG_LEVEL))
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='../frontend', template_folder='../frontend')
app.config.from_object(config_class)

# Configuration CORS
CORS(app, origins=app.config['CORS_ORIGINS'])

# Configuration MongoDB
mongo = PyMongo(app)
db = EmotionDatabase(mongo.db)

class EmotionAIServer:
    def __init__(self):
        self.emotion_model = None
        self.keypoint_model = None
        self.emotion_labels = ['joy', 'sadness', 'anger', 'fear', 'surprise']
        self.load_models()
    
    def load_models(self):
        """Chargement des modèles pré-entraînés"""
        try:
            # Chemin vers les modèles
            model_path = '../Emotion AI Dataset'
            
            # Chargement du modèle d'émotions
            emotion_weights_path = os.path.join(model_path, 'weights_emotion.hdf5')
            if os.path.exists(emotion_weights_path):
                logger.info("Chargement du modèle d'émotions...")
                # Créer l'architecture depuis le JSON
                with open(os.path.join(model_path, 'emotion.json'), 'r') as f:
                    emotion_config = json.load(f)
                
                self.emotion_model = keras.models.model_from_json(json.dumps(emotion_config))
                self.emotion_model.load_weights(emotion_weights_path)
                logger.info("Modèle d'émotions chargé avec succès")
            else:
                logger.warning("Fichier de poids d'émotions non trouvé, utilisation de prédictions simulées")
            
            # Chargement du modèle de points clés
            keypoint_weights_path = os.path.join(model_path, 'weights_keypoint.hdf5')
            if os.path.exists(keypoint_weights_path):
                logger.info("Chargement du modèle de points clés...")
                # Créer l'architecture depuis le JSON
                with open(os.path.join(model_path, 'detection.json'), 'r') as f:
                    keypoint_config = json.load(f)
                
                self.keypoint_model = keras.models.model_from_json(json.dumps(keypoint_config))
                self.keypoint_model.load_weights(keypoint_weights_path)
                logger.info("Modèle de points clés chargé avec succès")
            else:
                logger.warning("Fichier de poids de points clés non trouvé, utilisation de prédictions simulées")
                
        except Exception as e:
            logger.error(f"Erreur lors du chargement des modèles: {e}")
            logger.info("Utilisation de prédictions simulées")
    
    def preprocess_image(self, image_data):
        """Préprocessing de l'image pour les modèles"""
        try:
            # Décoder l'image base64
            if 'data:image' in image_data:
                image_data = image_data.split(',')[1]
            
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convertir en niveaux de gris et redimensionner
            image = image.convert('L')
            image = image.resize((96, 96))
            
            # Convertir en array numpy et normaliser
            image_array = np.array(image, dtype=np.float32) / 255.0
            image_array = image_array.reshape(1, 96, 96, 1)
            
            return image_array
            
        except Exception as e:
            logger.error(f"Erreur de préprocessing: {e}")
            return None
    
    def predict_emotion(self, image_array):
        """Prédiction des émotions"""
        try:
            if self.emotion_model is not None:
                # Prédiction réelle
                predictions = self.emotion_model.predict(image_array)
                
                # Convertir en dictionnaire
                result = {}
                for i, label in enumerate(self.emotion_labels):
                    result[label] = float(predictions[0][i])
                
                return result
            else:
                # Prédictions simulées
                return self.mock_emotion_prediction()
                
        except Exception as e:
            logger.error(f"Erreur de prédiction d'émotion: {e}")
            return self.mock_emotion_prediction()
    
    def predict_keypoints(self, image_array):
        """Prédiction des points clés faciaux"""
        try:
            if self.keypoint_model is not None:
                # Prédiction réelle
                predictions = self.keypoint_model.predict(image_array)
                
                # Convertir en liste de points
                keypoints = []
                for i in range(0, len(predictions[0]), 2):
                    x = float(predictions[0][i]) / 96.0  # Normaliser à 0-1
                    y = float(predictions[0][i + 1]) / 96.0
                    keypoints.append({
                        'x': x,
                        'y': y,
                        'confidence': 0.8  # Confiance fixe pour le moment
                    })
                
                return keypoints
            else:
                # Prédictions simulées
                return self.mock_keypoint_prediction()
                
        except Exception as e:
            logger.error(f"Erreur de prédiction de points clés: {e}")
            return self.mock_keypoint_prediction()
    
    def mock_emotion_prediction(self):
        """Prédictions d'émotions simulées"""
        results = {}
        values = np.random.random(len(self.emotion_labels))
        values = values / np.sum(values)  # Normaliser
        
        for i, label in enumerate(self.emotion_labels):
            results[label] = float(values[i])
        
        return results
    
    def mock_keypoint_prediction(self):
        """Prédictions de points clés simulées"""
        keypoints = []
        
        # Générer 15 points dans la zone du visage
        for i in range(15):
            keypoints.append({
                'x': 0.3 + np.random.random() * 0.4,
                'y': 0.3 + np.random.random() * 0.4,
                'confidence': 0.7 + np.random.random() * 0.3
            })
        
        return keypoints

# Instance globale du serveur
ai_server = EmotionAIServer()

# Décorateurs utilitaires

def require_session(f):
    """Décorateur pour exiger une session active"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        session_id = request.json.get('session_id') if request.is_json else request.args.get('session_id')
        if not session_id:
            return jsonify({'error': 'Session ID requis'}), 400
        
        user_session = db.get_session(session_id)
        if not user_session:
            return jsonify({'error': 'Session invalide'}), 401
        
        return f(user_session, *args, **kwargs)
    return decorated_function

def get_or_create_session():
    """Récupérer ou créer une session"""
    session_id = session.get('session_id')
    
    if session_id:
        user_session = db.get_session(session_id)
        if user_session:
            return user_session
    
    # Créer nouvelle session
    session_data = {
        'user_id': session.get('user_id'),
        'device_info': {
            'user_agent': request.headers.get('User-Agent'),
            'ip': request.remote_addr
        },
        'ip_address': request.remote_addr
    }
    
    user_session = db.create_session(session_data)
    if user_session:
        session['session_id'] = user_session.session_id
        session.permanent = True
    
    return user_session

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
        
        # Préprocessing
        image_array = ai_server.preprocess_image(image_data)
        if image_array is None:
            return jsonify({'error': 'Erreur de préprocessing'}), 400
        
        # Prédiction
        predictions = ai_server.predict_emotion(image_array)
        
        return jsonify({
            'success': True,
            'predictions': predictions,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erreur API émotion: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/predict/keypoints', methods=['POST'])
def predict_keypoints():
    """API de prédiction de points clés"""
    try:
        data = request.get_json()
        image_data = data.get('image')
        
        if not image_data:
            return jsonify({'error': 'Image manquante'}), 400
        
        # Préprocessing
        image_array = ai_server.preprocess_image(image_data)
        if image_array is None:
            return jsonify({'error': 'Erreur de préprocessing'}), 400
        
        # Prédiction
        keypoints = ai_server.predict_keypoints(image_array)
        
        return jsonify({
            'success': True,
            'keypoints': keypoints,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erreur API points clés: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/predict/both', methods=['POST'])
def predict_both():
    """API de prédiction combinée (émotions + points clés)"""
    start_time = datetime.utcnow()
    processing_start = datetime.now().timestamp() * 1000
    
    try:
        data = request.get_json()
        image_data = data.get('image')
        save_to_db = data.get('save_to_db', True)
        
        if not image_data:
            return jsonify({'error': 'Image manquante'}), 400
        
        # Récupérer ou créer session
        user_session = get_or_create_session()
        if not user_session:
            return jsonify({'error': 'Erreur de session'}), 500
        
        # Préprocessing
        image_array = ai_server.preprocess_image(image_data)
        if image_array is None:
            return jsonify({'error': 'Erreur de préprocessing'}), 400
        
        # Prédictions
        emotions = ai_server.predict_emotion(image_array)
        keypoints = ai_server.predict_keypoints(image_array)
        
        # Calculer métriques
        processing_end = datetime.now().timestamp() * 1000
        processing_time = processing_end - processing_start
        
        # Trouver l'émotion dominante
        dominant_emotion = max(emotions.items(), key=lambda x: x[1])[0]
        confidence_score = emotions[dominant_emotion]
        
        # Sauvegarder en base si demandé
        detection_id = None
        if save_to_db:
            detection_data = {
                'session_id': user_session.session_id,
                'emotions': emotions,
                'keypoints': keypoints,
                'dominant_emotion': dominant_emotion,
                'confidence_score': confidence_score,
                'processing_time_ms': processing_time,
                'image_metadata': {
                    'size': len(image_data),
                    'format': 'base64_jpeg'
                }
            }
            
            detection = db.save_detection(detection_data)
            if detection:
                detection_id = detection._id
        
        return jsonify({
            'success': True,
            'emotions': emotions,
            'keypoints': keypoints,
            'session_id': user_session.session_id,
            'detection_id': detection_id,
            'processing_time_ms': processing_time,
            'dominant_emotion': dominant_emotion,
            'confidence_score': confidence_score,
            'timestamp': start_time.isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erreur API combinée: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/status')
def status():
    """Status de l'API"""
    try:
        # Test de connexion MongoDB
        mongo_status = 'online'
        try:
            mongo.db.command('ping')
        except:
            mongo_status = 'offline'
        
        return jsonify({
            'status': 'online',
            'models': {
                'emotion': ai_server.emotion_model is not None,
                'keypoints': ai_server.keypoint_model is not None
            },
            'database': {
                'mongodb': mongo_status,
                'dbname': app.config['MONGO_DBNAME']
            },
            'session_id': session.get('session_id'),
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

# Routes pour la gestion des sessions

@app.route('/api/session/start', methods=['POST'])
def start_session():
    """Démarrer une nouvelle session"""
    try:
        data = request.get_json() or {}
        
        session_data = {
            'user_id': session.get('user_id'),
            'device_info': {
                'user_agent': request.headers.get('User-Agent'),
                'screen_resolution': data.get('screen_resolution'),
                'browser': data.get('browser'),
                'platform': data.get('platform')
            },
            'ip_address': request.remote_addr
        }
        
        user_session = db.create_session(session_data)
        if user_session:
            session['session_id'] = user_session.session_id
            session.permanent = True
            
            return jsonify({
                'success': True,
                'session_id': user_session.session_id,
                'timestamp': user_session.start_time.isoformat()
            })
        else:
            return jsonify({'error': 'Erreur création session'}), 500
            
    except Exception as e:
        logger.error(f"Erreur démarrage session: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/session/end', methods=['POST'])
def end_session():
    """Terminer une session"""
    try:
        session_id = session.get('session_id')
        if not session_id:
            return jsonify({'error': 'Aucune session active'}), 400
        
        db.end_session(session_id)
        session.pop('session_id', None)
        
        return jsonify({
            'success': True,
            'message': 'Session terminée'
        })
        
    except Exception as e:
        logger.error(f"Erreur fin session: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/session/info')
def session_info():
    """Informations sur la session actuelle"""
    try:
        session_id = session.get('session_id')
        if not session_id:
            return jsonify({'error': 'Aucune session active'}), 400
        
        user_session = db.get_session(session_id)
        if not user_session:
            return jsonify({'error': 'Session introuvable'}), 404
        
        # Récupérer les détections récentes
        detections = db.get_session_detections(session_id, limit=10)
        
        return jsonify({
            'success': True,
            'session': {
                'session_id': user_session.session_id,
                'start_time': user_session.start_time.isoformat(),
                'total_detections': user_session.total_detections,
                'avg_confidence': user_session.avg_confidence,
                'avg_processing_time': user_session.avg_processing_time
            },
            'recent_detections': len(detections),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erreur info session: {e}")
        return jsonify({'error': str(e)}), 500

# Routes pour l'historique et les analyses

@app.route('/api/history/detections')
def get_detections_history():
    """Récupérer l'historique des détections"""
    try:
        session_id = request.args.get('session_id', session.get('session_id'))
        limit = int(request.args.get('limit', 50))
        
        if not session_id:
            return jsonify({'error': 'Session ID requis'}), 400
        
        detections = db.get_session_detections(session_id, limit=limit)
        
        detection_list = []
        for detection in detections:
            detection_list.append({
                'timestamp': detection.timestamp.isoformat(),
                'emotions': detection.emotions,
                'dominant_emotion': detection.dominant_emotion,
                'confidence_score': detection.confidence_score,
                'processing_time_ms': detection.processing_time_ms
            })
        
        return jsonify({
            'success': True,
            'detections': detection_list,
            'total': len(detection_list),
            'session_id': session_id
        })
        
    except Exception as e:
        logger.error(f"Erreur historique détections: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/trends')
def get_emotion_trends():
    """Analyser les tendances émotionnelles"""
    try:
        days = int(request.args.get('days', 7))
        trends = db.get_emotion_trends(days=days)
        
        return jsonify({
            'success': True,
            'trends': trends,
            'period_days': days,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erreur analyse tendances: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/activity')
def get_hourly_activity():
    """Analyser l'activité par heure"""
    try:
        days = int(request.args.get('days', 7))
        activity = db.get_hourly_activity(days=days)
        
        return jsonify({
            'success': True,
            'hourly_activity': activity,
            'period_days': days,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erreur analyse activité: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/dashboard')
def get_dashboard_data():
    """Données pour le dashboard d'analyse"""
    try:
        days = int(request.args.get('days', 7))
        
        # Récupérer différentes métriques
        trends = db.get_emotion_trends(days=days)
        activity = db.get_hourly_activity(days=days)
        
        # Statistiques générales
        start_date = datetime.utcnow() - timedelta(days=days)
        total_sessions = mongo.db.sessions.count_documents({
            'start_time': {'$gte': start_date}
        })
        total_detections = mongo.db.detections.count_documents({
            'timestamp': {'$gte': start_date}
        })
        
        return jsonify({
            'success': True,
            'dashboard': {
                'total_sessions': total_sessions,
                'total_detections': total_detections,
                'emotion_trends': trends,
                'hourly_activity': activity,
                'period_days': days
            },
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erreur dashboard: {e}")
        return jsonify({'error': str(e)}), 500

# Routes pour les utilisateurs (optionnel)

@app.route('/api/user/register', methods=['POST'])
def register_user():
    """Enregistrer un nouvel utilisateur"""
    try:
        data = request.get_json()
        
        if not data or not all(k in data for k in ['username', 'email', 'password']):
            return jsonify({'error': 'Données manquantes'}), 400
        
        # Vérifier si l'utilisateur existe déjà
        existing_user = db.get_user_by_email(data['email'])
        if existing_user:
            return jsonify({'error': 'Email déjà utilisé'}), 400
        
        user = db.create_user(data)
        if user:
            return jsonify({
                'success': True,
                'user_id': user._id,
                'username': user.username,
                'email': user.email
            })
        else:
            return jsonify({'error': 'Erreur création utilisateur'}), 500
            
    except Exception as e:
        logger.error(f"Erreur inscription: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/user/login', methods=['POST'])
def login_user():
    """Connexion utilisateur"""
    try:
        data = request.get_json()
        
        if not data or not all(k in data for k in ['email', 'password']):
            return jsonify({'error': 'Email et mot de passe requis'}), 400
        
        user = db.authenticate_user(data['email'], data['password'])
        if user:
            session['user_id'] = user._id
            session['username'] = user.username
            session.permanent = True
            
            return jsonify({
                'success': True,
                'user_id': user._id,
                'username': user.username,
                'email': user.email
            })
        else:
            return jsonify({'error': 'Identifiants invalides'}), 401
            
    except Exception as e:
        logger.error(f"Erreur connexion: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/user/logout', methods=['POST'])
def logout_user():
    """Déconnexion utilisateur"""
    try:
        # Terminer la session en cours
        session_id = session.get('session_id')
        if session_id:
            db.end_session(session_id)
        
        # Nettoyer la session Flask
        session.clear()
        
        return jsonify({
            'success': True,
            'message': 'Déconnexion réussie'
        })
        
    except Exception as e:
        logger.error(f"Erreur déconnexion: {e}")
        return jsonify({'error': str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint non trouvé'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Erreur interne du serveur'}), 500

if __name__ == '__main__':
    logger.info("Démarrage du serveur Emotion AI...")
    logger.info("Interface accessible sur: http://localhost:5000")
    logger.info("API accessible sur: http://localhost:5000/api/")
    
    # Démarrer le serveur
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        threaded=True
    )
