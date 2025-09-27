#!/usr/bin/env python3
"""
Modèles de données MongoDB pour Emotion AI
Définit les schémas pour utilisateurs, sessions, détections et analyses
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
import uuid
from dataclasses import dataclass, asdict
from marshmallow import Schema, fields, validate, post_load
import bcrypt

@dataclass
class User:
    """Modèle utilisateur"""
    username: str
    email: str
    password_hash: str
    created_at: datetime
    last_login: Optional[datetime] = None
    is_active: bool = True
    preferences: Optional[Dict] = None
    _id: Optional[str] = None
    
    def to_dict(self):
        """Convertir en dictionnaire pour MongoDB"""
        data = asdict(self)
        if self._id:
            data['_id'] = self._id
        return data
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hasher un mot de passe"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def check_password(self, password: str) -> bool:
        """Vérifier un mot de passe"""
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

@dataclass
class EmotionDetection:
    """Modèle pour une détection d'émotion"""
    session_id: str
    timestamp: datetime
    emotions: Dict[str, float]  # {'joy': 0.8, 'sadness': 0.2, ...}
    keypoints: List[Dict]       # [{'x': 0.5, 'y': 0.3, 'confidence': 0.9}, ...]
    dominant_emotion: str
    confidence_score: float
    processing_time_ms: float
    image_metadata: Optional[Dict] = None
    _id: Optional[str] = None
    
    def to_dict(self):
        data = asdict(self)
        if self._id:
            data['_id'] = self._id
        return data

@dataclass
class Session:
    """Modèle pour une session utilisateur"""
    user_id: Optional[str]
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    total_detections: int = 0
    avg_confidence: float = 0.0
    avg_processing_time: float = 0.0
    dominant_emotions: Optional[Dict[str, int]] = None  # Compteur des émotions
    device_info: Optional[Dict] = None
    ip_address: Optional[str] = None
    _id: Optional[str] = None
    
    def to_dict(self):
        data = asdict(self)
        if self._id:
            data['_id'] = self._id
        return data
    
    def calculate_stats(self, detections: List[EmotionDetection]):
        """Calculer les statistiques de session"""
        if not detections:
            return
        
        self.total_detections = len(detections)
        self.avg_confidence = sum(d.confidence_score for d in detections) / len(detections)
        self.avg_processing_time = sum(d.processing_time_ms for d in detections) / len(detections)
        
        # Compter les émotions dominantes
        emotion_counts = {}
        for detection in detections:
            emotion = detection.dominant_emotion
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
        
        self.dominant_emotions = emotion_counts

@dataclass
class DailyStats:
    """Statistiques quotidiennes agrégées"""
    date: datetime
    total_sessions: int
    total_detections: int
    unique_users: int
    emotion_distribution: Dict[str, float]  # Pourcentages
    avg_session_duration: float
    avg_confidence: float
    peak_hours: List[int]  # Heures de pic d'activité
    _id: Optional[str] = None
    
    def to_dict(self):
        data = asdict(self)
        if self._id:
            data['_id'] = self._id
        return data

# Schémas Marshmallow pour validation

class UserSchema(Schema):
    """Schéma de validation pour User"""
    username = fields.Str(required=True, validate=validate.Length(min=3, max=50))
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=6))
    preferences = fields.Dict(missing=dict)
    
    @post_load
    def make_user(self, data, **kwargs):
        # Hasher le mot de passe
        data['password_hash'] = User.hash_password(data.pop('password'))
        data['created_at'] = datetime.utcnow()
        return User(**data)

class EmotionDetectionSchema(Schema):
    """Schéma de validation pour EmotionDetection"""
    session_id = fields.Str(required=True)
    emotions = fields.Dict(required=True, validate=validate.Length(min=1))
    keypoints = fields.List(fields.Dict(), required=True)
    dominant_emotion = fields.Str(required=True)
    confidence_score = fields.Float(required=True, validate=validate.Range(min=0, max=1))
    processing_time_ms = fields.Float(required=True, validate=validate.Range(min=0))
    image_metadata = fields.Dict(missing=dict)
    
    @post_load
    def make_detection(self, data, **kwargs):
        data['timestamp'] = datetime.utcnow()
        return EmotionDetection(**data)

class SessionSchema(Schema):
    """Schéma de validation pour Session"""
    user_id = fields.Str(allow_none=True)
    device_info = fields.Dict(missing=dict)
    ip_address = fields.Str(allow_none=True)
    
    @post_load
    def make_session(self, data, **kwargs):
        data['session_id'] = str(uuid.uuid4())
        data['start_time'] = datetime.utcnow()
        return Session(**data)

# Classes utilitaires pour MongoDB

class EmotionDatabase:
    """Classe principale pour gérer la base de données"""
    
    def __init__(self, db):
        self.db = db
        self.users = db.users
        self.sessions = db.sessions
        self.detections = db.detections
        self.daily_stats = db.daily_stats
        
        # Créer les index pour performance
        self._create_indexes()
    
    def _create_indexes(self):
        """Créer les index MongoDB pour optimiser les requêtes"""
        try:
            # Index pour les utilisateurs
            self.users.create_index("email", unique=True)
            self.users.create_index("username", unique=True)
            
            # Index pour les sessions
            self.sessions.create_index("session_id", unique=True)
            self.sessions.create_index("user_id")
            self.sessions.create_index("start_time")
            
            # Index pour les détections
            self.detections.create_index("session_id")
            self.detections.create_index("timestamp")
            self.detections.create_index("dominant_emotion")
            
            # Index composé pour les requêtes temporelles
            self.detections.create_index([("session_id", 1), ("timestamp", -1)])
            
            # Index pour les statistiques quotidiennes
            self.daily_stats.create_index("date", unique=True)
            
        except Exception as e:
            print(f"Erreur lors de la création des index: {e}")
    
    # Méthodes pour les utilisateurs
    
    def create_user(self, user_data: Dict) -> Optional[User]:
        """Créer un nouvel utilisateur"""
        try:
            schema = UserSchema()
            user = schema.load(user_data)
            
            result = self.users.insert_one(user.to_dict())
            user._id = str(result.inserted_id)
            
            return user
        except Exception as e:
            print(f"Erreur création utilisateur: {e}")
            return None
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Récupérer un utilisateur par email"""
        try:
            user_data = self.users.find_one({"email": email})
            if user_data:
                user_data['_id'] = str(user_data['_id'])
                return User(**user_data)
            return None
        except Exception as e:
            print(f"Erreur récupération utilisateur: {e}")
            return None
    
    def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authentifier un utilisateur"""
        user = self.get_user_by_email(email)
        if user and user.check_password(password):
            # Mettre à jour la dernière connexion
            self.users.update_one(
                {"email": email},
                {"$set": {"last_login": datetime.utcnow()}}
            )
            return user
        return None
    
    # Méthodes pour les sessions
    
    def create_session(self, session_data: Dict) -> Optional[Session]:
        """Créer une nouvelle session"""
        try:
            schema = SessionSchema()
            session = schema.load(session_data)
            
            result = self.sessions.insert_one(session.to_dict())
            session._id = str(result.inserted_id)
            
            return session
        except Exception as e:
            print(f"Erreur création session: {e}")
            return None
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """Récupérer une session par ID"""
        try:
            session_data = self.sessions.find_one({"session_id": session_id})
            if session_data:
                session_data['_id'] = str(session_data['_id'])
                return Session(**session_data)
            return None
        except Exception as e:
            print(f"Erreur récupération session: {e}")
            return None
    
    def end_session(self, session_id: str):
        """Terminer une session"""
        try:
            # Récupérer les détections pour calculer les stats
            detections = list(self.detections.find({"session_id": session_id}))
            detection_objects = [EmotionDetection(**d) for d in detections]
            
            # Calculer les statistiques
            session = self.get_session(session_id)
            if session:
                session.end_time = datetime.utcnow()
                session.calculate_stats(detection_objects)
                
                # Mettre à jour en base
                self.sessions.update_one(
                    {"session_id": session_id},
                    {"$set": session.to_dict()}
                )
                
        except Exception as e:
            print(f"Erreur fin de session: {e}")
    
    # Méthodes pour les détections
    
    def save_detection(self, detection_data: Dict) -> Optional[EmotionDetection]:
        """Sauvegarder une détection d'émotion"""
        try:
            schema = EmotionDetectionSchema()
            detection = schema.load(detection_data)
            
            result = self.detections.insert_one(detection.to_dict())
            detection._id = str(result.inserted_id)
            
            return detection
        except Exception as e:
            print(f"Erreur sauvegarde détection: {e}")
            return None
    
    def get_session_detections(self, session_id: str, limit: int = 100) -> List[EmotionDetection]:
        """Récupérer les détections d'une session"""
        try:
            detections_data = list(
                self.detections.find({"session_id": session_id})
                .sort("timestamp", -1)
                .limit(limit)
            )
            
            detections = []
            for data in detections_data:
                data['_id'] = str(data['_id'])
                detections.append(EmotionDetection(**data))
            
            return detections
        except Exception as e:
            print(f"Erreur récupération détections: {e}")
            return []
    
    def get_user_history(self, user_id: str, days: int = 7) -> Dict:
        """Récupérer l'historique d'un utilisateur"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Sessions récentes
            sessions = list(
                self.sessions.find({
                    "user_id": user_id,
                    "start_time": {"$gte": start_date}
                }).sort("start_time", -1)
            )
            
            # Détections récentes
            session_ids = [s["session_id"] for s in sessions]
            detections = list(
                self.detections.find({
                    "session_id": {"$in": session_ids}
                }).sort("timestamp", -1).limit(1000)
            )
            
            return {
                "sessions": sessions,
                "detections": detections,
                "total_sessions": len(sessions),
                "total_detections": len(detections)
            }
            
        except Exception as e:
            print(f"Erreur récupération historique: {e}")
            return {}
    
    # Méthodes d'analyse
    
    def get_emotion_trends(self, days: int = 30) -> Dict:
        """Analyser les tendances émotionnelles"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            pipeline = [
                {"$match": {"timestamp": {"$gte": start_date}}},
                {"$group": {
                    "_id": "$dominant_emotion",
                    "count": {"$sum": 1},
                    "avg_confidence": {"$avg": "$confidence_score"}
                }},
                {"$sort": {"count": -1}}
            ]
            
            results = list(self.detections.aggregate(pipeline))
            
            total = sum(r["count"] for r in results)
            trends = {}
            
            for result in results:
                emotion = result["_id"]
                trends[emotion] = {
                    "count": result["count"],
                    "percentage": (result["count"] / total * 100) if total > 0 else 0,
                    "avg_confidence": result["avg_confidence"]
                }
            
            return trends
            
        except Exception as e:
            print(f"Erreur analyse tendances: {e}")
            return {}
    
    def get_hourly_activity(self, days: int = 7) -> Dict:
        """Analyser l'activité par heure"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            pipeline = [
                {"$match": {"timestamp": {"$gte": start_date}}},
                {"$group": {
                    "_id": {"$hour": "$timestamp"},
                    "count": {"$sum": 1}
                }},
                {"$sort": {"_id": 1}}
            ]
            
            results = list(self.detections.aggregate(pipeline))
            
            hourly_data = {str(i): 0 for i in range(24)}
            for result in results:
                hour = str(result["_id"])
                hourly_data[hour] = result["count"]
            
            return hourly_data
            
        except Exception as e:
            print(f"Erreur analyse horaire: {e}")
            return {}
    
    def calculate_daily_stats(self, date: datetime = None):
        """Calculer et sauvegarder les statistiques quotidiennes"""
        if date is None:
            date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        
        try:
            start_date = date
            end_date = date + timedelta(days=1)
            
            # Statistiques des sessions
            sessions = list(self.sessions.find({
                "start_time": {"$gte": start_date, "$lt": end_date}
            }))
            
            # Statistiques des détections
            detections = list(self.detections.find({
                "timestamp": {"$gte": start_date, "$lt": end_date}
            }))
            
            if not sessions and not detections:
                return
            
            # Calculer les métriques
            unique_users = len(set(s.get("user_id") for s in sessions if s.get("user_id")))
            
            emotion_counts = {}
            total_confidence = 0
            
            for detection in detections:
                emotion = detection["dominant_emotion"]
                emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
                total_confidence += detection["confidence_score"]
            
            total_detections = len(detections)
            emotion_distribution = {}
            
            if total_detections > 0:
                for emotion, count in emotion_counts.items():
                    emotion_distribution[emotion] = (count / total_detections) * 100
            
            # Durée moyenne des sessions
            session_durations = []
            for session in sessions:
                if session.get("end_time"):
                    duration = (session["end_time"] - session["start_time"]).total_seconds()
                    session_durations.append(duration)
            
            avg_session_duration = sum(session_durations) / len(session_durations) if session_durations else 0
            
            # Heures de pic
            hourly_counts = {}
            for detection in detections:
                hour = detection["timestamp"].hour
                hourly_counts[hour] = hourly_counts.get(hour, 0) + 1
            
            peak_hours = sorted(hourly_counts.keys(), key=lambda x: hourly_counts[x], reverse=True)[:3]
            
            # Créer l'objet statistiques
            daily_stats = DailyStats(
                date=date,
                total_sessions=len(sessions),
                total_detections=total_detections,
                unique_users=unique_users,
                emotion_distribution=emotion_distribution,
                avg_session_duration=avg_session_duration,
                avg_confidence=total_confidence / total_detections if total_detections > 0 else 0,
                peak_hours=peak_hours
            )
            
            # Sauvegarder (upsert)
            self.daily_stats.update_one(
                {"date": date},
                {"$set": daily_stats.to_dict()},
                upsert=True
            )
            
            return daily_stats
            
        except Exception as e:
            print(f"Erreur calcul statistiques quotidiennes: {e}")
            return None
