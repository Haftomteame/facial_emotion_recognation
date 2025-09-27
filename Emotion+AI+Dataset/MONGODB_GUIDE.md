# 🍃 Guide MongoDB - Emotion AI

## 📋 Vue d'ensemble

L'intégration MongoDB ajoute des capacités avancées de stockage et d'analyse à votre projet Emotion AI :

- **Historique complet** des sessions et détections
- **Analytics avancées** avec tendances émotionnelles
- **Gestion des utilisateurs** (optionnel)
- **Dashboard interactif** avec graphiques
- **Export des données** pour analyses externes

---

## 🚀 Démarrage Rapide

### Méthode 1 : Script automatique
```bash
python start-with-mongodb.py
```

### Méthode 2 : Docker Compose
```bash
docker-compose up -d
```

### Méthode 3 : Manuel
```bash
# 1. Démarrer MongoDB
mongod --dbpath ./mongodb_data

# 2. Configurer la DB
mongosh emotion_ai mongo-init.js

# 3. Démarrer l'app
MONGO_URI=mongodb://localhost:27017/emotion_ai python backend/app.py
```

---

## 🗄️ Structure de la Base de Données

### Collections principales

#### 👥 **users**
```javascript
{
  _id: ObjectId,
  username: "john_doe",
  email: "john@example.com", 
  password_hash: "bcrypt_hash",
  created_at: ISODate,
  last_login: ISODate,
  is_active: true,
  preferences: {
    theme: "dark",
    language: "fr",
    notifications: true
  }
}
```

#### 📱 **sessions**
```javascript
{
  _id: ObjectId,
  session_id: "uuid-string",
  user_id: ObjectId, // optionnel
  start_time: ISODate,
  end_time: ISODate, // optionnel
  total_detections: 42,
  avg_confidence: 0.85,
  avg_processing_time: 120.5,
  dominant_emotions: {
    "joy": 15,
    "surprise": 12,
    "sadness": 8
  },
  device_info: {
    user_agent: "Mozilla/5.0...",
    platform: "Windows",
    screen_resolution: "1920x1080"
  },
  ip_address: "192.168.1.100"
}
```

#### 🎭 **detections**
```javascript
{
  _id: ObjectId,
  session_id: "uuid-string",
  timestamp: ISODate,
  emotions: {
    "joy": 0.85,
    "sadness": 0.10,
    "anger": 0.03,
    "fear": 0.01,
    "surprise": 0.01
  },
  keypoints: [
    {x: 0.45, y: 0.35, confidence: 0.92},
    {x: 0.55, y: 0.35, confidence: 0.88},
    // ... 15 points total
  ],
  dominant_emotion: "joy",
  confidence_score: 0.85,
  processing_time_ms: 125.3,
  image_metadata: {
    size: 65536,
    format: "base64_jpeg"
  }
}
```

#### 📊 **daily_stats**
```javascript
{
  _id: ObjectId,
  date: ISODate("2024-01-15"),
  total_sessions: 156,
  total_detections: 3420,
  unique_users: 23,
  emotion_distribution: {
    "joy": 35.2,
    "surprise": 22.1,
    "sadness": 18.7,
    "anger": 12.3,
    "fear": 11.7
  },
  avg_session_duration: 180.5,
  avg_confidence: 0.82,
  peak_hours: [14, 16, 20]
}
```

---

## 🔗 API Endpoints MongoDB

### Sessions
```bash
POST /api/session/start          # Créer une session
POST /api/session/end            # Terminer une session  
GET  /api/session/info           # Info session actuelle
```

### Historique
```bash
GET /api/history/detections      # Historique des détections
GET /api/history/sessions        # Historique des sessions
```

### Analytics
```bash
GET /api/analytics/trends        # Tendances émotionnelles
GET /api/analytics/activity      # Activité par heure
GET /api/analytics/dashboard     # Données dashboard complet
```

### Utilisateurs (optionnel)
```bash
POST /api/user/register          # Inscription
POST /api/user/login             # Connexion
POST /api/user/logout            # Déconnexion
```

---

## 📈 Dashboard Analytics

### Accès
**URL :** `http://localhost:5000/analytics.html`

### Fonctionnalités

#### 📊 **Métriques en temps réel**
- Sessions totales
- Détections totales  
- Temps de traitement moyen
- Confiance moyenne

#### 📈 **Graphiques interactifs**
- **Tendances émotionnelles** (barres/camembert)
- **Activité horaire** (courbe)
- **Historique sessions** (ligne)
- **Évolution confiance** (aire)

#### 📋 **Tableaux de données**
- Top émotions avec statistiques
- Sessions récentes avec détails

#### 🔧 **Contrôles**
- Filtres par période (1j, 7j, 30j, 90j)
- Export des données JSON
- Actualisation en temps réel

---

## 🛠️ Configuration Avancée

### Variables d'environnement
```bash
# MongoDB
MONGO_URI=mongodb://localhost:27017/emotion_ai
MONGO_DBNAME=emotion_ai

# Sécurité
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret

# Performance
MAX_DETECTIONS_PER_SESSION=10000
CLEANUP_OLD_SESSIONS_HOURS=24

# Analytics
ENABLE_DAILY_STATS=true
STATS_RETENTION_DAYS=365
```

### Index de performance
```javascript
// Créés automatiquement par l'application
db.detections.createIndex({session_id: 1, timestamp: -1});
db.detections.createIndex({dominant_emotion: 1, confidence_score: -1});
db.sessions.createIndex({start_time: 1});
db.users.createIndex({email: 1}, {unique: true});
```

### TTL (Time To Live)
```javascript
// Sessions supprimées après 30 jours d'inactivité
db.sessions.createIndex({start_time: 1}, {expireAfterSeconds: 2592000});

// Optionnel: détections supprimées après 90 jours
// db.detections.createIndex({timestamp: 1}, {expireAfterSeconds: 7776000});
```

---

## 🔍 Requêtes Utiles

### Analytics manuelles
```javascript
// Top 5 émotions des 7 derniers jours
db.detections.aggregate([
  {$match: {timestamp: {$gte: new Date(Date.now() - 7*24*60*60*1000)}}},
  {$group: {_id: "$dominant_emotion", count: {$sum: 1}}},
  {$sort: {count: -1}},
  {$limit: 5}
]);

// Activité par heure
db.detections.aggregate([
  {$group: {_id: {$hour: "$timestamp"}, count: {$sum: 1}}},
  {$sort: {"_id": 1}}
]);

// Sessions les plus longues
db.sessions.find({end_time: {$exists: true}}).sort({
  duration: {$subtract: ["$end_time", "$start_time"]}
}).limit(10);
```

### Maintenance
```javascript
// Nettoyer les sessions orphelines
db.sessions.deleteMany({
  start_time: {$lt: new Date(Date.now() - 30*24*60*60*1000)},
  end_time: {$exists: false}
});

// Statistiques de stockage
db.stats();
db.detections.stats();
```

---

## 🐳 Déploiement Production

### Docker Compose avec authentification
```yaml
services:
  mongodb:
    image: mongo:7.0
    environment:
      - MONGO_INITDB_ROOT_USERNAME=admin
      - MONGO_INITDB_ROOT_PASSWORD=secure_password
    volumes:
      - mongodb_data:/data/db
    
  emotion-ai:
    environment:
      - MONGO_URI=mongodb://admin:secure_password@mongodb:27017/emotion_ai?authSource=admin
```

### Sauvegarde automatique
```bash
# Script de sauvegarde quotidienne
#!/bin/bash
DATE=$(date +%Y%m%d)
mongodump --uri="mongodb://localhost:27017/emotion_ai" --out="/backups/emotion_ai_$DATE"
```

### Monitoring
```javascript
// Requête de santé MongoDB
db.adminCommand("ping");

// Statistiques de performance
db.serverStatus();

// Opérations lentes
db.setProfilingLevel(2, {slowms: 100});
db.system.profile.find().sort({ts: -1}).limit(5);
```

---

## 🔧 Dépannage

### Problèmes courants

#### MongoDB ne démarre pas
```bash
# Vérifier les logs
tail -f mongodb.log

# Réparer la base si nécessaire
mongod --repair --dbpath ./mongodb_data
```

#### Connexion refusée
```bash
# Vérifier si MongoDB écoute
netstat -an | grep 27017

# Tester la connexion
mongosh --eval "db.adminCommand('ping')"
```

#### Performance lente
```bash
# Vérifier les index
db.detections.getIndexes();

# Analyser les requêtes lentes
db.setProfilingLevel(2, {slowms: 100});
```

#### Espace disque
```bash
# Compacter la base
db.runCommand({compact: "detections"});

# Nettoyer les anciennes données
db.detections.deleteMany({
  timestamp: {$lt: new Date(Date.now() - 90*24*60*60*1000)}
});
```

---

## 📚 Ressources

### Documentation
- [MongoDB Documentation](https://docs.mongodb.com/)
- [PyMongo Guide](https://pymongo.readthedocs.io/)
- [Chart.js Documentation](https://www.chartjs.org/docs/)

### Outils utiles
- **MongoDB Compass** : Interface graphique
- **Studio 3T** : IDE MongoDB avancé
- **Robo 3T** : Client léger

### Extensions recommandées
- **MongoDB for VS Code** : Extension officielle
- **JSON Viewer** : Pour visualiser les données
- **REST Client** : Pour tester les APIs

---

## 🎯 Prochaines Étapes

### Améliorations possibles
- **Machine Learning** : Analyse prédictive des émotions
- **Real-time** : WebSocket pour updates live
- **Clustering** : Groupement d'utilisateurs par profils émotionnels
- **A/B Testing** : Comparaison de différents modèles
- **Alertes** : Notifications pour patterns inhabituels

### Intégrations
- **Elasticsearch** : Recherche avancée
- **Redis** : Cache haute performance  
- **InfluxDB** : Métriques time-series
- **Grafana** : Dashboards avancés

---

**🎉 Votre système d'IA émotionnelle avec MongoDB est maintenant opérationnel !**
