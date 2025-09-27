# MongoDB Setup Guide for Emotion AI

## 🚀 Quick Setup Instructions

### Option 1: Using Docker (Recommended)
```bash
# Start MongoDB with Docker
docker run -d -p 27017:27017 --name mongodb mongo:latest

# Or using docker-compose (if you have the compose file)
docker-compose up -d mongodb
```

### Option 2: Install MongoDB Community Edition

1. **Download MongoDB Community Server:**
   - Go to: https://www.mongodb.com/try/download/community
   - Select Windows, Version 7.0, MSI package
   - Download and install

2. **Start MongoDB Service:**
   ```bash
   # As Administrator
   net start MongoDB
   ```

3. **Or start manually:**
   ```bash
   # Navigate to MongoDB bin directory (usually)
   cd "C:\Program Files\MongoDB\Server\7.0\bin"
   mongod.exe --dbpath "C:\data\db"
   ```

### Option 3: MongoDB Atlas (Cloud)
1. Create free account at https://www.mongodb.com/atlas
2. Create a cluster
3. Get connection string
4. Update `MONGO_URI` in environment

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the backend directory:
```
MONGO_URI=mongodb://localhost:27017/emotion_ai
MONGO_DBNAME=emotion_ai
```

### Test Connection
```python
from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['emotion_ai']
db.admin.command('ping')
print("MongoDB connected!")
```

## 📊 Database Collections

The application will create these collections automatically:
- `sessions` - User sessions
- `detections` - Emotion detections
- `users` - User accounts (optional)

## 🎯 Verify Setup

1. Start MongoDB
2. Run the Emotion AI application
3. Look for: `✅ MongoDB connecté` in the console
4. Use the camera and save detections
5. Check "Voir Enregistrements" - should show real data!

## 🐛 Troubleshooting

**Error: "MongoDB non accessible"**
- Check if MongoDB is running: `mongo --eval "db.runCommand('ping')"`
- Check connection string in config
- Check firewall settings

**Error: "Access denied"**
- Run command prompt as Administrator
- Check MongoDB service status

**Error: "Connection refused"**
- MongoDB might not be installed
- Check if running on port 27017: `netstat -an | findstr 27017`
