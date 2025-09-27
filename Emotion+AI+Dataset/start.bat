@echo off
echo 🧠 Emotion AI - Demarrage automatique
echo ==================================================
echo.

REM Vérifier Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python non trouve. Installez Python 3.8+
    pause
    exit /b 1
)

echo ✅ Python detecte
echo.

REM Créer environnement virtuel s'il n'existe pas
if not exist "venv" (
    echo 📦 Creation de l'environnement virtuel...
    python -m venv venv
    echo ✅ Environnement virtuel cree
) else (
    echo ✅ Environnement virtuel existant
)

echo.

REM Activer environnement virtuel
echo 🔄 Activation de l'environnement virtuel...
call venv\Scripts\activate

REM Installer dépendances
echo 📦 Installation des dependances...
pip install -r requirements.txt >nul 2>&1
echo ✅ Dependances installees

echo.

REM Démarrer l'application
echo 🚀 Demarrage de l'application...
python start.py

pause
