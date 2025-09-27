@echo off
echo 🧠 Emotion AI - Démarrage Rapide avec Base de Données
echo ============================================================

echo 📦 Installation des packages MongoDB...
pip install --user pymongo flask-pymongo bcrypt marshmallow python-dotenv

echo.
echo 🍃 Démarrage MongoDB avec Docker...
docker run -d --name emotion-ai-mongo -p 27017:27017 mongo:latest

echo.
echo ⏳ Attente du démarrage MongoDB...
timeout /t 5 /nobreak

echo.
echo 🚀 Démarrage du serveur avec base de données...
set MONGO_URI=mongodb://localhost:27017/emotion_ai
set MONGO_DBNAME=emotion_ai
set FLASK_ENV=development
python backend/app.py

pause
