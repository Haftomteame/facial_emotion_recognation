#!/usr/bin/env python3
"""
Configuration pour l'application Emotion AI
Gestion des variables d'environnement et configuration MongoDB
"""

import os
from datetime import timedelta
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

class Config:
    """Configuration de base"""
    
    # Configuration Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'emotion-ai-secret-key-change-in-production')
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    
    # Configuration MongoDB
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/emotion_ai')
    MONGO_DBNAME = os.environ.get('MONGO_DBNAME', 'emotion_ai')
    
    # Configuration des modèles IA
    MODELS_PATH = os.environ.get('MODELS_PATH', '../Emotion AI Dataset')
    ENABLE_MODEL_SIMULATION = os.environ.get('ENABLE_MODEL_SIMULATION', 'True').lower() == 'true'
    
    # Configuration de l'API
    API_RATE_LIMIT = os.environ.get('API_RATE_LIMIT', '100 per minute')
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', '16777216'))  # 16MB
    
    # Configuration des sessions
    SESSION_TIMEOUT = int(os.environ.get('SESSION_TIMEOUT', '3600'))  # 1 heure
    PERMANENT_SESSION_LIFETIME = timedelta(seconds=SESSION_TIMEOUT)
    
    # Configuration de sécurité
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    # Configuration du logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', 'emotion_ai.log')
    
    # Configuration CORS
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*').split(',')
    
    # Configuration des emails (optionnel)
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    
    # Configuration des statistiques
    ENABLE_DAILY_STATS = os.environ.get('ENABLE_DAILY_STATS', 'True').lower() == 'true'
    STATS_RETENTION_DAYS = int(os.environ.get('STATS_RETENTION_DAYS', '365'))
    
    # Configuration de performance
    MAX_DETECTIONS_PER_SESSION = int(os.environ.get('MAX_DETECTIONS_PER_SESSION', '10000'))
    CLEANUP_OLD_SESSIONS_HOURS = int(os.environ.get('CLEANUP_OLD_SESSIONS_HOURS', '24'))

class DevelopmentConfig(Config):
    """Configuration de développement"""
    DEBUG = True
    MONGO_URI = os.environ.get('DEV_MONGO_URI', 'mongodb://localhost:27017/emotion_ai_dev')

class ProductionConfig(Config):
    """Configuration de production"""
    DEBUG = False
    MONGO_URI = os.environ.get('PROD_MONGO_URI', 'mongodb://mongodb:27017/emotion_ai')
    
class TestingConfig(Config):
    """Configuration de test"""
    TESTING = True
    MONGO_URI = os.environ.get('TEST_MONGO_URI', 'mongodb://localhost:27017/emotion_ai_test')

# Dictionnaire des configurations
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

def get_config():
    """Récupérer la configuration selon l'environnement"""
    env = os.environ.get('FLASK_ENV', 'development')
    return config.get(env, config['default'])
