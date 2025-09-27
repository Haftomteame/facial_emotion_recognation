# 🚀 Emotion AI - Guide de Démarrage Rapide

## ⚡ **Démarrage en 1 Minute**

```bash
# 1. Démarrer automatiquement
python start_complete.py

# 2. Ouvrir le navigateur
# http://localhost:5000
```

**C'est tout ! Le script fait tout automatiquement :**
- ✅ Détecte et installe les packages manquants
- ✅ Configure MongoDB si disponible (sinon mode mémoire)
- ✅ Démarre le serveur complet
- ✅ Ouvre le navigateur automatiquement

---

## 🎯 **Fonctionnalités Disponibles**

### **Interface Principale**
- 🎥 **Capture webcam temps réel**
- 😊 **Détection d'émotions** (5 émotions)
- 📍 **Points clés faciaux** (15 points)
- 📊 **Statistiques en direct**
- 📸 **Capture de photos**

### **Sauvegarde Automatique**
- 💾 **MongoDB** (si disponible) ou **Mémoire**
- 🔄 **Sessions persistantes**
- 📈 **Historique complet**
- 📊 **Analytics détaillées**

### **Dashboard Analytics**
- 📊 **Tendances des émotions**
- ⏰ **Activité par heure**
- 📅 **Statistiques quotidiennes**
- 🎯 **Métriques de performance**

---

## 🔧 **Modes de Fonctionnement**

### **Mode Optimal : MongoDB + Simulation**
```
✅ Toutes les fonctionnalités
✅ Sauvegarde persistante
✅ Analytics complètes
✅ Sessions multi-utilisateurs
```

### **Mode Basique : Mémoire + Simulation**
```
✅ Interface complète
✅ Détections temps réel
⚠️ Données perdues au redémarrage
⚠️ Analytics limitées
```

---

## 📡 **URLs Importantes**

| URL | Description |
|-----|-------------|
| `http://localhost:5000` | **Interface principale** |
| `http://localhost:5000/analytics.html` | **Dashboard analytics** |
| `http://localhost:5000/api/status` | **Status de l'API** |

---

## 🛠️ **Installation Manuelle (si nécessaire)**

### **Packages de Base (Requis)**
```bash
pip install --user flask flask-cors pillow requests
```

### **Packages MongoDB (Optionnel)**
```bash
pip install --user pymongo flask-pymongo bcrypt marshmallow python-dotenv
```

### **MongoDB avec Docker (Optionnel)**
```bash
docker run -d --name emotion-ai-mongo -p 27017:27017 mongo:latest
```

---

## 🧪 **Test de l'Installation**

### **1. Vérifier le Status**
```bash
curl http://localhost:5000/api/status
```

### **2. Tester une Prédiction**
```bash
curl -X POST http://localhost:5000/api/predict/both \
  -H "Content-Type: application/json" \
  -d '{"image": "data:image/jpeg;base64,..."}'
```

### **3. Vérifier les Analytics**
```bash
curl http://localhost:5000/api/analytics/dashboard?days=7
```

---

## 🎮 **Utilisation**

### **Étapes Simples**
1. **Démarrer** : `python start_complete.py`
2. **Autoriser la webcam** dans le navigateur
3. **Cliquer "Démarrer Caméra"**
4. **Observer les résultats** en temps réel
5. **Explorer les analytics** via le menu

### **Fonctionnalités Avancées**
- **Capturer des photos** pour analyse détaillée
- **Consulter l'historique** des détections
- **Analyser les tendances** sur plusieurs jours
- **Exporter les données** (via l'API)

---

## 📊 **API Endpoints**

### **Prédictions**
- `POST /api/predict/emotion` - Émotions uniquement
- `POST /api/predict/keypoints` - Points clés uniquement
- `POST /api/predict/both` - **Prédiction complète + sauvegarde**

### **Sessions**
- `POST /api/session/start` - Démarrer session
- `GET /api/session/info` - Info session courante

### **Analytics**
- `GET /api/analytics/dashboard?days=7` - Données dashboard
- `GET /api/analytics/trends?days=7` - Tendances émotions
- `GET /api/analytics/activity?days=7` - Activité horaire

### **Système**
- `GET /api/status` - **Status complet du système**

---

## 🔍 **Dépannage**

### **Port 5000 occupé**
```python
# Modifier dans backend/app_complete.py ligne finale
app.run(port=5001)  # Changer le port
```

### **Webcam ne fonctionne pas**
- Autoriser l'accès dans le navigateur
- Fermer autres apps utilisant la webcam
- Essayer Chrome/Firefox

### **MongoDB ne démarre pas**
```bash
# Vérifier si MongoDB tourne
docker ps

# Redémarrer si nécessaire
docker restart emotion-ai-mongo
```

### **Packages manquants**
```bash
# Réinstaller tout
pip install --user --upgrade flask flask-cors pillow requests pymongo flask-pymongo bcrypt marshmallow python-dotenv
```

---

## 🎉 **Résultat Final**

Une fois démarré, vous avez :
- ✅ **Interface web moderne** et responsive
- ✅ **Détection temps réel** d'émotions et points faciaux
- ✅ **Sauvegarde automatique** des données
- ✅ **Dashboard analytics** complet
- ✅ **API REST** complète et documentée
- ✅ **Compatible** avec/sans MongoDB
- ✅ **Prêt pour production** avec Docker

**🎊 Votre projet Emotion AI est maintenant complètement fonctionnel !**
