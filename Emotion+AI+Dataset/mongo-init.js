// Script d'initialisation MongoDB pour Emotion AI
// Ce script crée la base de données et configure les collections

// Sélectionner la base de données
db = db.getSiblingDB('emotion_ai');

// Créer un utilisateur pour l'application
db.createUser({
  user: 'emotion_ai_user',
  pwd: 'emotion_ai_app_password',
  roles: [
    {
      role: 'readWrite',
      db: 'emotion_ai'
    }
  ]
});

// Créer les collections avec validation de schéma
db.createCollection('users', {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['username', 'email', 'password_hash', 'created_at'],
      properties: {
        username: {
          bsonType: 'string',
          minLength: 3,
          maxLength: 50,
          description: 'Nom d\'utilisateur requis'
        },
        email: {
          bsonType: 'string',
          pattern: '^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$',
          description: 'Email valide requis'
        },
        password_hash: {
          bsonType: 'string',
          description: 'Hash du mot de passe requis'
        },
        created_at: {
          bsonType: 'date',
          description: 'Date de création requise'
        },
        last_login: {
          bsonType: ['date', 'null'],
          description: 'Date de dernière connexion'
        },
        is_active: {
          bsonType: 'bool',
          description: 'Statut actif de l\'utilisateur'
        },
        preferences: {
          bsonType: 'object',
          description: 'Préférences utilisateur'
        }
      }
    }
  }
});

db.createCollection('sessions', {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['session_id', 'start_time'],
      properties: {
        session_id: {
          bsonType: 'string',
          description: 'ID de session requis'
        },
        user_id: {
          bsonType: ['string', 'null'],
          description: 'ID utilisateur optionnel'
        },
        start_time: {
          bsonType: 'date',
          description: 'Heure de début requise'
        },
        end_time: {
          bsonType: ['date', 'null'],
          description: 'Heure de fin optionnelle'
        },
        total_detections: {
          bsonType: 'int',
          minimum: 0,
          description: 'Nombre total de détections'
        },
        avg_confidence: {
          bsonType: 'double',
          minimum: 0,
          maximum: 1,
          description: 'Confiance moyenne'
        },
        avg_processing_time: {
          bsonType: 'double',
          minimum: 0,
          description: 'Temps de traitement moyen'
        }
      }
    }
  }
});

db.createCollection('detections', {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['session_id', 'timestamp', 'emotions', 'dominant_emotion', 'confidence_score'],
      properties: {
        session_id: {
          bsonType: 'string',
          description: 'ID de session requis'
        },
        timestamp: {
          bsonType: 'date',
          description: 'Horodatage requis'
        },
        emotions: {
          bsonType: 'object',
          description: 'Scores d\'émotions requis'
        },
        keypoints: {
          bsonType: 'array',
          description: 'Points clés faciaux'
        },
        dominant_emotion: {
          bsonType: 'string',
          enum: ['joy', 'sadness', 'anger', 'fear', 'surprise', 'neutral', 'disgust'],
          description: 'Émotion dominante requise'
        },
        confidence_score: {
          bsonType: 'double',
          minimum: 0,
          maximum: 1,
          description: 'Score de confiance requis'
        },
        processing_time_ms: {
          bsonType: 'double',
          minimum: 0,
          description: 'Temps de traitement en ms'
        }
      }
    }
  }
});

db.createCollection('daily_stats', {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['date', 'total_sessions', 'total_detections'],
      properties: {
        date: {
          bsonType: 'date',
          description: 'Date des statistiques requise'
        },
        total_sessions: {
          bsonType: 'int',
          minimum: 0,
          description: 'Nombre total de sessions'
        },
        total_detections: {
          bsonType: 'int',
          minimum: 0,
          description: 'Nombre total de détections'
        },
        unique_users: {
          bsonType: 'int',
          minimum: 0,
          description: 'Nombre d\'utilisateurs uniques'
        },
        emotion_distribution: {
          bsonType: 'object',
          description: 'Distribution des émotions'
        }
      }
    }
  }
});

// Créer les index pour optimiser les performances
print('Création des index...');

// Index pour les utilisateurs
db.users.createIndex({ email: 1 }, { unique: true });
db.users.createIndex({ username: 1 }, { unique: true });
db.users.createIndex({ created_at: 1 });

// Index pour les sessions
db.sessions.createIndex({ session_id: 1 }, { unique: true });
db.sessions.createIndex({ user_id: 1 });
db.sessions.createIndex({ start_time: 1 });
db.sessions.createIndex({ end_time: 1 });

// Index pour les détections
db.detections.createIndex({ session_id: 1 });
db.detections.createIndex({ timestamp: 1 });
db.detections.createIndex({ dominant_emotion: 1 });
db.detections.createIndex({ confidence_score: 1 });

// Index composés pour les requêtes complexes
db.detections.createIndex({ session_id: 1, timestamp: -1 });
db.detections.createIndex({ timestamp: 1, dominant_emotion: 1 });
db.detections.createIndex({ dominant_emotion: 1, confidence_score: -1 });

// Index pour les statistiques quotidiennes
db.daily_stats.createIndex({ date: 1 }, { unique: true });

// Créer des TTL (Time To Live) pour nettoyer automatiquement les anciennes données
// Sessions inactives supprimées après 30 jours
db.sessions.createIndex({ start_time: 1 }, { expireAfterSeconds: 2592000 }); // 30 jours

// Détections supprimées après 90 jours (optionnel)
// db.detections.createIndex({ timestamp: 1 }, { expireAfterSeconds: 7776000 }); // 90 jours

// Insérer des données de démonstration (optionnel)
print('Insertion de données de démonstration...');

// Utilisateur de démonstration
db.users.insertOne({
  username: 'demo_user',
  email: 'demo@emotionai.com',
  password_hash: '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LeVMstX6vfkxAhunK', // "demo123"
  created_at: new Date(),
  is_active: true,
  preferences: {
    theme: 'dark',
    language: 'fr',
    notifications: true
  }
});

// Session de démonstration
const demoSessionId = 'demo-session-' + new Date().getTime();
db.sessions.insertOne({
  session_id: demoSessionId,
  user_id: null, // Session anonyme
  start_time: new Date(),
  total_detections: 0,
  avg_confidence: 0.0,
  avg_processing_time: 0.0,
  device_info: {
    user_agent: 'Demo Browser',
    platform: 'Demo Platform'
  },
  ip_address: '127.0.0.1'
});

// Quelques détections de démonstration
const emotions = ['joy', 'sadness', 'anger', 'fear', 'surprise'];
for (let i = 0; i < 5; i++) {
  const emotion = emotions[i];
  const emotionScores = {};
  emotions.forEach(e => {
    emotionScores[e] = e === emotion ? 0.8 + Math.random() * 0.2 : Math.random() * 0.3;
  });
  
  db.detections.insertOne({
    session_id: demoSessionId,
    timestamp: new Date(Date.now() - (i * 10000)), // Espacé de 10 secondes
    emotions: emotionScores,
    keypoints: Array.from({length: 15}, () => ({
      x: Math.random(),
      y: Math.random(),
      confidence: 0.7 + Math.random() * 0.3
    })),
    dominant_emotion: emotion,
    confidence_score: emotionScores[emotion],
    processing_time_ms: 100 + Math.random() * 50,
    image_metadata: {
      size: 50000,
      format: 'base64_jpeg'
    }
  });
}

print('Initialisation MongoDB terminée avec succès!');
print('Base de données: emotion_ai');
print('Collections créées: users, sessions, detections, daily_stats');
print('Index créés pour optimiser les performances');
print('Données de démonstration insérées');
print('Utilisateur demo: demo@emotionai.com / demo123');
