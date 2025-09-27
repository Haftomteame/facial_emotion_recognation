/**
 * Emotion AI Frontend - Script Principal
 * Gestion de la webcam, détection d'émotions et points clés faciaux
 */

class EmotionAI {
    constructor() {
        this.video = null;
        this.canvas = null;
        this.ctx = null;
        this.stream = null;
        this.isProcessing = false;
        this.detectionCount = 0;
        this.totalConfidence = 0.0;
        this.processingTimes = [];
        
        // Configuration
        this.config = {
            videoWidth: 640,
            videoHeight: 480,
            modelServerUrl: 'http://localhost:4000',
            processingInterval: 100, // ms entre chaque traitement
            confidenceThreshold: 0.5
        };
        
         // Session et sauvegarde
         this.sessionId = null;
         this.savedDetectionsCount = 0;
         this.databaseConnected = false;
         this.sessionStartTime = null;
        
         // Recherche et suggestions
         this.selectedSuggestionIndex = -1;
        
        // Émotions supportées
        this.emotions = ['joy', 'sadness', 'anger', 'fear', 'surprise'];
        
        // Points clés faciaux (15 points x 2 coordonnées = 30 valeurs)
        this.keypointNames = [
            'left_eye_center', 'right_eye_center',
            'left_eye_inner_corner', 'left_eye_outer_corner',
            'right_eye_inner_corner', 'right_eye_outer_corner',
            'left_eyebrow_inner_end', 'left_eyebrow_outer_end',
            'right_eyebrow_inner_end', 'right_eyebrow_outer_end',
            'nose_tip',
            'mouth_left_corner', 'mouth_right_corner',
            'mouth_center_top_lip', 'mouth_center_bottom_lip'
        ];
        
        this.init();
    }
    
    /**
     * Initialisation de l'application
     */
    init() {
        this.setupElements();
        this.setupEventListeners();
        this.initializeButtonStates();
        this.addToLiveFeed('Application initialisée', 'success');
    }
    
    /**
     * Initialiser l'état des boutons
     */
    initializeButtonStates() {
        const captureButton = document.getElementById('capturePhoto');
        const saveButton = document.getElementById('saveData');
        
        // Désactiver les boutons qui nécessitent la caméra
        if (captureButton) captureButton.disabled = true;
        if (saveButton) saveButton.disabled = true;
        
        // Mettre à jour les informations de base de données
        this.updateDatabaseInfo();
    }
    
    /**
     * Configuration des éléments DOM
     */
    setupElements() {
        this.video = document.getElementById('videoElement');
        this.canvas = document.getElementById('canvasElement');
        this.ctx = this.canvas.getContext('2d');
        
        // Configuration du canvas
        this.canvas.width = this.config.videoWidth;
        this.canvas.height = this.config.videoHeight;
    }
    
    /**
     * Configuration des écouteurs d'événements
     */
    setupEventListeners() {
        // Boutons de contrôle
        document.getElementById('toggleCamera').addEventListener('click', () => this.toggleCamera());
        document.getElementById('capturePhoto').addEventListener('click', () => this.capturePhoto());
        document.getElementById('saveData').addEventListener('click', () => this.saveCurrentData());
        document.getElementById('showRecords').addEventListener('click', () => this.showSavedRecords());
        
        // Event listeners pour les filtres des enregistrements
        this.setupRecordsFilters();
        
        // Ajouter un bouton de test si en mode debug
        if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
            this.addDebugButton();
        }
        
        // Ajouter un raccourci clavier pour déboguer (Ctrl+D)
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'd') {
                e.preventDefault();
                this.debugStorage();
            }
        });
        
        // Contrôles
        document.getElementById('confidenceThreshold').addEventListener('input', (e) => {
            this.config.confidenceThreshold = parseFloat(e.target.value);
            document.getElementById('thresholdValue').textContent = e.target.value;
        });
        
        // Checkboxes
        document.getElementById('showKeypoints').addEventListener('change', (e) => {
            this.toggleKeypointsDisplay(e.target.checked);
        });
        
        document.getElementById('showEmotions').addEventListener('change', (e) => {
            this.toggleEmotionsDisplay(e.target.checked);
        });
    }
    
     /**
      * Démarrage/Arrêt de la caméra
      */
     async toggleCamera() {
         const button = document.getElementById('toggleCamera');
         const captureButton = document.getElementById('capturePhoto');
         const saveButton = document.getElementById('saveData');
         
        if (this.stream) {
            // Arrêter la caméra
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
            
            button.innerHTML = '<i class="fas fa-camera"></i> Démarrer Caméra';
            captureButton.disabled = true;
            // Garder le bouton sauvegarder actif pour permettre la sauvegarde manuelle
            saveButton.disabled = false;
            
            this.addToLiveFeed('Caméra arrêtée - Utilisez "Sauvegarder" pour sauvegarder les données', 'info');
        } else {
            try {
                // Démarrer la caméra
                this.showLoading(true);
                
                this.stream = await navigator.mediaDevices.getUserMedia({
                    video: {
                        width: this.config.videoWidth,
                        height: this.config.videoHeight,
                        facingMode: 'user'
                    },
                    audio: false
                });
                
                this.video.srcObject = this.stream;
                
                this.video.onloadedmetadata = () => {
                    button.innerHTML = '<i class="fas fa-stop"></i> Arrêter Caméra';
                    captureButton.disabled = false;
                    saveButton.disabled = false;
                    this.showLoading(false);
                    this.sessionStartTime = Date.now(); // Marquer le début de la session
                    // Créer un ID de session unique si pas encore créé
                    if (!this.sessionId) {
                        this.sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
                    }
                    this.startProcessing();
                    this.updateDatabaseInfo(); // Mettre à jour les infos de base de données
                    this.addToLiveFeed('Caméra démarrée avec succès', 'success');
                    this.addToLiveFeed(`Session ID: ${this.sessionId.substring(0, 12)}...`, 'info');
                };
                
            } catch (error) {
                this.showError('Impossible d\'accéder à la caméra: ' + error.message);
                this.showLoading(false);
            }
        }
    }
    
    /**
     * Démarrage du traitement en temps réel
     */
    startProcessing() {
        const processFrame = async () => {
            if (this.stream && !this.isProcessing) {
                await this.processCurrentFrame();
            }
            
            if (this.stream) {
                // Utiliser l'intervalle dynamique (ralenti si pas de visage valide)
                const currentInterval = this.processingInterval || this.config.processingInterval;
                setTimeout(processFrame, currentInterval);
            }
        };
        
        processFrame();
    }
    
    /**
     * Traitement d'une frame
     */
    async processCurrentFrame() {
        if (this.isProcessing) return;
        
        this.isProcessing = true;
        const startTime = performance.now();
        
        try {
            // Capturer l'image depuis la vidéo
            this.ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
            const imageData = this.canvas.toDataURL('image/jpeg', 0.8);
            
            // Utiliser les prédictions parallèles séparées (sans sauvegarde automatique)
            const [emotionResults, keypointResults] = await Promise.all([
                this.predictEmotion(imageData),
                this.predictKeypoints(imageData)
            ]);
            
            // Mise à jour de l'interface
            this.updateEmotionDisplay(emotionResults);
            this.updateKeypointsDisplay(keypointResults);
            
            // Vérifier et afficher les informations de validation du visage
            // (Les informations sont dans emotionResults car c'est là que le preprocessing a lieu)
            if (emotionResults && emotionResults.face_validation) {
                this.updateFaceValidationDisplay(emotionResults.face_validation);
                
                // Si pas de visage valide, réduire la fréquence de traitement
                if (!emotionResults.face_validation.is_valid) {
                    this.invalidFaceCount = (this.invalidFaceCount || 0) + 1;
                    
                    // Après 3 tentatives consécutives sans visage valide, ralentir le traitement
                    if (this.invalidFaceCount >= 3) {
                        this.processingInterval = Math.min(this.config.processingInterval * 2, 500);
                        console.log('⏳ Ralentissement du traitement - aucun visage valide détecté');
                    }
                } else {
                    // Réinitialiser le compteur et la fréquence si un visage valide est détecté
                    this.invalidFaceCount = 0;
                    this.processingInterval = this.config.processingInterval;
                }
            }
            
            // Statistiques
            const processingTime = performance.now() - startTime;
            this.updateStatistics(processingTime, emotionResults);
            
            // Automatic saving disabled - only save when user clicks save button
            // if (this.sessionId && (this.detectionCount % 5 === 0)) {
            //     this.saveDetectionRealtime(emotionResults, keypointResults, processingTime);
            // }
            
            this.addToLiveFeed(`Détection réussie (${Math.round(processingTime)}ms)`, 'success');
            
        } catch (error) {
            console.error('Erreur de traitement:', error);
            this.addToLiveFeed('Erreur de traitement: ' + error.message, 'error');
        }
        
        this.isProcessing = false;
    }
    
    /**
     * Préprocessing de l'image pour les modèles
     */
    async preprocessImage(imageDataUrl) {
        return new Promise((resolve) => {
            const img = new Image();
            img.onload = () => {
                // Créer un canvas temporaire pour redimensionner à 96x96
                const tempCanvas = document.createElement('canvas');
                const tempCtx = tempCanvas.getContext('2d');
                tempCanvas.width = 96;
                tempCanvas.height = 96;
                
                // Redimensionner et convertir en niveaux de gris
                tempCtx.drawImage(img, 0, 0, 96, 96);
                const imageData = tempCtx.getImageData(0, 0, 96, 96);
                
                // Conversion en niveaux de gris et normalisation
                const grayscale = new Float32Array(96 * 96);
                for (let i = 0; i < imageData.data.length; i += 4) {
                    const gray = (imageData.data[i] * 0.299 + 
                                 imageData.data[i + 1] * 0.587 + 
                                 imageData.data[i + 2] * 0.114) / 255.0;
                    grayscale[i / 4] = gray;
                }
                
                resolve(grayscale);
            };
            img.src = imageDataUrl;
        });
    }
    
    /**
     * Prédiction des émotions
     */
    async predictEmotion(imageDataUrl) {
        try {
            const response = await fetch('/api/predict/emotion', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    image: imageDataUrl
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const result = await response.json();
            return result.predictions || result.emotions;
        } catch (error) {
            console.error('Erreur prédiction émotion:', error);
            // Fallback vers simulation
            return await this.mockEmotionPrediction();
        }
    }
    
    /**
     * Prédiction des points clés
     */
    async predictKeypoints(imageDataUrl) {
        try {
            const response = await fetch('/api/predict/keypoints', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    image: imageDataUrl
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const result = await response.json();
            return result.keypoints;
        } catch (error) {
            console.error('Erreur prédiction points clés:', error);
            // Fallback vers simulation
            return await this.mockKeypointPrediction();
        }
    }
    
    /**
     * Simulation de prédiction d'émotions (à remplacer par l'API réelle)
     */
    async mockEmotionPrediction(imageArray) {
        // Simulation avec des valeurs aléatoires
        return new Promise(resolve => {
            setTimeout(() => {
                const results = {};
                let total = 0;
                
                this.emotions.forEach(emotion => {
                    results[emotion] = Math.random();
                    total += results[emotion];
                });
                
                // Normalisation
                Object.keys(results).forEach(emotion => {
                    results[emotion] = results[emotion] / total;
                });
                
                resolve(results);
            }, 50);
        });
    }
    
    /**
     * Simulation de prédiction de points clés
     */
    async mockKeypointPrediction(imageArray) {
        return new Promise(resolve => {
            setTimeout(() => {
                const keypoints = [];
                
                // Génération de points clés aléatoires dans la zone du visage
                for (let i = 0; i < 15; i++) {
                    keypoints.push({
                        x: 0.3 + Math.random() * 0.4, // Position relative (0-1)
                        y: 0.3 + Math.random() * 0.4,
                        confidence: 0.7 + Math.random() * 0.3
                    });
                }
                
                resolve(keypoints);
            }, 50);
        });
    }
    
    /**
     * Mise à jour de l'affichage de la validation du visage
     */
    updateFaceValidationDisplay(validation) {
        // Créer ou trouver l'élément d'affichage de la validation
        let validationElement = document.getElementById('faceValidation');
        if (!validationElement) {
            // Créer l'élément s'il n'existe pas
            validationElement = document.createElement('div');
            validationElement.id = 'faceValidation';
            validationElement.className = 'face-validation-display';
            
            // L'insérer après les contrôles de la caméra
            const cameraControls = document.querySelector('.camera-controls');
            if (cameraControls) {
                cameraControls.parentNode.insertBefore(validationElement, cameraControls.nextSibling);
            } else {
                document.querySelector('.container').appendChild(validationElement);
            }
        }
        
        // Définir l'icône et la classe CSS selon le statut
        let statusIcon, statusClass, statusText;
        if (validation.is_valid) {
            statusIcon = validation.confidence > 0.8 ? '🎯' : '✅';
            statusClass = 'validation-success';
            statusText = validation.guidance;
        } else {
            statusIcon = '⚠️';
            statusClass = 'validation-warning';
            statusText = validation.guidance;
        }
        
        // Mettre à jour le contenu
        validationElement.innerHTML = `
            <div class="validation-status ${statusClass}">
                <div class="validation-icon">${statusIcon}</div>
                <div class="validation-content">
                    <div class="validation-message">${validation.message}</div>
                    <div class="validation-guidance">${statusText}</div>
                    <div class="validation-confidence">Confiance: ${Math.round(validation.confidence * 100)}%</div>
                </div>
            </div>
        `;
        
        // Ajouter une animation si le statut change
        validationElement.classList.add('validation-updated');
        setTimeout(() => {
            validationElement.classList.remove('validation-updated');
        }, 1000);
        
        // Ajouter au flux en direct si c'est un problème
        if (!validation.is_valid) {
            this.addToLiveFeed(`${statusIcon} ${validation.guidance}`, 'warning');
            
            // Ajouter un indicateur de traitement ralenti si nécessaire
            if (this.invalidFaceCount >= 3) {
                const processingStatus = document.createElement('div');
                processingStatus.className = 'processing-status-indicator';
                processingStatus.innerHTML = '⏳ Traitement ralenti - En attente d\'un visage valide';
                validationElement.appendChild(processingStatus);
            }
        } else {
            // Supprimer l'indicateur de traitement ralenti si présent
            const existingStatus = validationElement.querySelector('.processing-status-indicator');
            if (existingStatus) {
                existingStatus.remove();
            }
        }
    }
    
    /**
     * Mise à jour de l'affichage des émotions avec indicateurs de qualité
     */
    updateEmotionDisplay(results) {
        if (!document.getElementById('showEmotions').checked) return;
        
        // Vérifier si toutes les émotions sont à zéro (pas de visage détecté)
        const allZero = Object.values(results).every(value => value === 0);
        
        Object.keys(results).forEach(emotion => {
            const percentage = Math.round(results[emotion] * 100);
            const fill = document.querySelector(`[data-emotion="${emotion}"]`);
            const value = document.getElementById(`${emotion}-value`);
            
            if (fill && value) {
                fill.style.width = `${percentage}%`;
                
                if (allZero) {
                    // Mode "pas de visage" - tout grisé
                    value.textContent = `⚫ ${percentage}%`;
                    fill.className = 'emotion-fill no-face-detected';
                } else {
                    // Mode normal avec indicateurs de qualité
                    let qualityIcon = '';
                    let qualityClass = '';
                    if (percentage >= 70) {
                        qualityIcon = '🎯';
                        qualityClass = 'high-confidence';
                    } else if (percentage >= 50) {
                        qualityIcon = '✅';
                        qualityClass = 'medium-confidence';
                    } else if (percentage >= 30) {
                        qualityIcon = '⚠️';
                        qualityClass = 'low-confidence';
                    } else {
                        qualityIcon = '❓';
                        qualityClass = 'very-low-confidence';
                    }
                    
                    value.textContent = `${qualityIcon} ${percentage}%`;
                    fill.className = `emotion-fill ${qualityClass}`;
                }
            }
        });
        
        // Ajouter un indicateur global si pas de visage
        this.updateNoFaceIndicator(allZero);
    }
    
    /**
     * Mettre à jour l'indicateur "pas de visage"
     */
    updateNoFaceIndicator(noFace) {
        const emotionContainer = document.querySelector('.emotion-bars');
        let noFaceIndicator = document.getElementById('no-face-indicator');
        
        if (noFace) {
            if (!noFaceIndicator) {
                noFaceIndicator = document.createElement('div');
                noFaceIndicator.id = 'no-face-indicator';
                noFaceIndicator.className = 'no-face-indicator';
                noFaceIndicator.innerHTML = `
                    <div class="no-face-content">
                        <i class="fas fa-user-slash"></i>
                        <span>Aucun visage détecté</span>
                        <small>Positionnez-vous face à la caméra</small>
                    </div>
                `;
                emotionContainer.appendChild(noFaceIndicator);
            }
            noFaceIndicator.style.display = 'block';
        } else {
            if (noFaceIndicator) {
                noFaceIndicator.style.display = 'none';
            }
        }
    }
    
    /**
     * Mise à jour de l'affichage des points clés
     */
    updateKeypointsDisplay(keypoints) {
        if (!document.getElementById('showKeypoints').checked) return;
        
        const svg = document.getElementById('keypointsSvg');
        const videoRect = this.video.getBoundingClientRect();
        
        // Nettoyer les points précédents
        svg.innerHTML = '';
        
        // Vérifier que keypoints est un tableau
        if (!Array.isArray(keypoints)) {
            console.warn('Keypoints n\'est pas un tableau:', keypoints);
            return;
        }
        
        // Vérifier si tous les keypoints ont une confidence de 0 (pas de visage)
        const allZeroConfidence = keypoints.every(point => point.confidence === 0);
        
        if (allZeroConfidence) {
            // Afficher un message "pas de visage" sur le SVG
            const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
            text.setAttribute('x', videoRect.width / 2);
            text.setAttribute('y', videoRect.height / 2);
            text.setAttribute('text-anchor', 'middle');
            text.setAttribute('fill', 'rgba(255, 255, 255, 0.9)');
            text.setAttribute('font-size', '16');
            text.setAttribute('font-weight', 'bold');
            text.setAttribute('stroke', 'rgba(0, 0, 0, 0.7)');
            text.setAttribute('stroke-width', '1');
            text.textContent = '👤 Aucun visage détecté';
            svg.appendChild(text);
            return;
        }
        
        keypoints.forEach((point, index) => {
            if (point.confidence > this.config.confidenceThreshold) {
                const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
                circle.setAttribute('cx', point.x * videoRect.width);
                circle.setAttribute('cy', point.y * videoRect.height);
                circle.setAttribute('r', '3');
                circle.setAttribute('fill', '#00ff00');
                circle.setAttribute('stroke', '#ffffff');
                circle.setAttribute('stroke-width', '1');
                svg.appendChild(circle);
            }
        });
    }
    
    /**
     * Mise à jour des statistiques
     */
    updateStatistics(processingTime, emotionResults) {
        this.detectionCount++;
        this.processingTimes.push(processingTime);
        
        // Garder seulement les 10 derniers temps
        if (this.processingTimes.length > 10) {
            this.processingTimes.shift();
        }
        
        // Calculer la confiance moyenne
        // Vérifier si emotionResults a une propriété predictions
        const emotions = emotionResults.predictions || emotionResults;
        const avgConfidence = emotions && typeof emotions === 'object' ? 
            Object.values(emotions).reduce((a, b) => Math.max(a, b), 0) : 0;
        this.totalConfidence += avgConfidence;
        
        // Mise à jour de l'affichage
        document.getElementById('detectionCount').textContent = this.detectionCount;
        
        // Protection contre NaN pour la confiance
        const avgConfidencePercent = this.detectionCount > 0 ? 
            Math.round((this.totalConfidence / this.detectionCount) * 100) : 0;
        document.getElementById('avgConfidence').textContent = 
            isNaN(avgConfidencePercent) ? '0%' : avgConfidencePercent + '%';
            
        // Protection contre NaN pour le temps de traitement
        const avgProcessingTime = this.processingTimes.length > 0 ?
            Math.round(this.processingTimes.reduce((a, b) => a + b, 0) / this.processingTimes.length) : 0;
        document.getElementById('processingTime').textContent = 
            isNaN(avgProcessingTime) ? '0ms' : avgProcessingTime + 'ms';
    }
    
    /**
     * Capture d'une photo
     */
    capturePhoto() {
        if (!this.stream) return;
        
        this.ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
        
        // Créer un lien de téléchargement
        this.canvas.toBlob((blob) => {
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `emotion-capture-${Date.now()}.jpg`;
            a.click();
            URL.revokeObjectURL(url);
            
            this.addToLiveFeed('Photo capturée et téléchargée', 'success');
        }, 'image/jpeg', 0.9);
    }
    
    /**
     * Affichage/masquage des points clés
     */
    toggleKeypointsDisplay(show) {
        const svg = document.getElementById('keypointsSvg');
        svg.style.display = show ? 'block' : 'none';
    }
    
    /**
     * Affichage/masquage des émotions
     */
    toggleEmotionsDisplay(show) {
        const emotionBars = document.querySelectorAll('.emotion-fill');
        emotionBars.forEach(bar => {
            bar.style.opacity = show ? '1' : '0.3';
        });
    }
    
    /**
     * Ajout d'un message au flux en direct
     */
    addToLiveFeed(message, type = '') {
        const liveFeed = document.getElementById('liveFeed');
        const timestamp = new Date().toLocaleTimeString();
        
        const feedItem = document.createElement('div');
        feedItem.className = `feed-item ${type}`;
        feedItem.textContent = `[${timestamp}] ${message}`;
        
        liveFeed.insertBefore(feedItem, liveFeed.firstChild);
        
        // Limiter à 20 messages
        while (liveFeed.children.length > 20) {
            liveFeed.removeChild(liveFeed.lastChild);
        }
    }
    
    /**
     * Affichage du loader
     */
    showLoading(show) {
        const overlay = document.getElementById('loadingOverlay');
        overlay.classList.toggle('active', show);
    }
    
    /**
     * Affichage d'une erreur
     */
    showError(message) {
        document.getElementById('errorMessage').textContent = message;
        document.getElementById('errorModal').classList.add('active');
        this.addToLiveFeed(message, 'error');
    }
    
    /**
     * Résultats par défaut pour les émotions
     */
    getDefaultEmotionResults() {
        const results = {};
        this.emotions.forEach(emotion => {
            results[emotion] = 0;
        });
        return results;
    }
    
    /**
     * Résultats par défaut pour les points clés
     */
    getDefaultKeypointResults() {
        return Array(15).fill().map(() => ({
            x: 0.5,
            y: 0.5,
            confidence: 0
        }));
    }
    
    /**
     * Sauvegarder une détection en temps réel
     */
    async saveDetectionRealtime(emotionResults, keypointResults, processingTime) {
        if (!this.sessionId) return;
        
        try {
            const response = await fetch('/api/save/detection', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    emotions: emotionResults.predictions || emotionResults,
                    keypoints: Array.isArray(keypointResults) ? keypointResults : [],
                    processing_time: processingTime
                })
            });
            
            if (response.ok) {
                const result = await response.json();
                if (result.success) {
                    this.savedDetectionsCount++;
                    this.updateDatabaseInfo();
                    // Log silencieux pour ne pas encombrer l'interface
                    console.log('Détection sauvegardée:', result.detection_id);
                }
            }
        } catch (error) {
            console.error('Erreur sauvegarde temps réel:', error);
            // Ne pas afficher l'erreur dans l'interface pour éviter le spam
        }
    }

    /**
     * Sauvegarder manuellement les données courantes
     */
    async saveCurrentData() {
        // Vérifier s'il y a des données à sauvegarder
        if (this.detectionCount === 0) {
            this.addToLiveFeed('Aucune donnée à sauvegarder - Démarrez la caméra d\'abord', 'warning');
            return;
        }
        
        // Créer un session_id si nécessaire
        if (!this.sessionId) {
            this.sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
            this.addToLiveFeed(`Session ID créé: ${this.sessionId.substring(0, 12)}...`, 'info');
        }
        
        try {
            let imageData = null;
            
            // Si la caméra est encore active, capturer l'image courante
            if (this.stream && this.video) {
                this.ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
                imageData = this.canvas.toDataURL('image/jpeg', 0.8);
            }
            
            // Sauvegarder le résumé de session avec ou sans image
            const sessionSummary = {
                session_id: this.sessionId,
                total_detections: this.detectionCount,
                avg_processing_time: this.processingTimes.length > 0 ? 
                    this.processingTimes.reduce((a, b) => a + b, 0) / this.processingTimes.length : 0,
                avg_confidence: this.detectionCount > 0 ? this.totalConfidence / this.detectionCount : 0,
                session_duration: this.sessionStartTime ? Date.now() - this.sessionStartTime : 0,
                ended_at: new Date().toISOString(),
                storage_type: this.databaseConnected ? 'mongodb' : 'memory',
                manual_save: true
            };
            
            // Si nous avons une image, faire une prédiction et sauvegarder
            if (imageData) {
                const response = await fetch('/api/predict/both', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        image: imageData,
                        session_id: this.sessionId,
                        manual_save: true
                    })
                });
                
                if (response.ok) {
                    const result = await response.json();
                    if (result.success) {
                        this.sessionId = result.session_id;
                        this.savedDetectionsCount++;
                        this.databaseConnected = result.storage === 'mongodb';
                        
                        this.updateDatabaseInfo();
                        this.addToLiveFeed(`✅ Données sauvegardées avec nouvelle détection (ID: ${result.detection_id})`, 'success');
                        
                        // Mettre à jour l'affichage avec les nouvelles données
                        this.updateEmotionDisplay(result.emotions);
                        this.updateKeypointsDisplay(result.keypoints);
                        return;
                    }
                }
            }
            
            // Sinon, sauvegarder juste le résumé de session
            console.log('Envoi du résumé de session:', sessionSummary);
            const summaryResponse = await fetch('/api/session/summary', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(sessionSummary)
            });
            
            if (summaryResponse.ok) {
                const summaryResult = await summaryResponse.json();
                console.log('Réponse sauvegarde résumé:', summaryResult);
                if (summaryResult.success) {
                    this.addToLiveFeed('✅ Résumé de session sauvegardé manuellement', 'success');
                    this.addToLiveFeed(`   • Message: ${summaryResult.message}`, 'info');
                    this.addToLiveFeed(`   • Détections: ${this.detectionCount}`, 'info');
                    this.addToLiveFeed(`   • Confiance moy.: ${(sessionSummary.avg_confidence * 100).toFixed(1)}%`, 'info');
                    this.addToLiveFeed(`   • Temps moy.: ${sessionSummary.avg_processing_time.toFixed(1)}ms`, 'info');
                } else {
                    console.error('Erreur sauvegarde résumé:', summaryResult);
                    this.addToLiveFeed(`❌ Erreur lors de la sauvegarde: ${summaryResult.message || summaryResult.error || 'Inconnue'}`, 'error');
                }
            } else {
                const errorText = await summaryResponse.text();
                console.error('Erreur HTTP:', summaryResponse.status, errorText);
                this.addToLiveFeed(`❌ Erreur de communication (${summaryResponse.status}): ${errorText}`, 'error');
            }
            
        } catch (error) {
            console.error('Erreur sauvegarde manuelle:', error);
            
            // Diagnostic détaillé de l'erreur
            if (error.name === 'TypeError' && error.message.includes('Failed to fetch')) {
                this.addToLiveFeed(`❌ Erreur de connexion au serveur`, 'error');
                this.addToLiveFeed(`   • Vérifiez que le serveur est en cours d'exécution`, 'warning');
                this.addToLiveFeed(`   • URL testée: ${window.location.origin}/api/session/summary`, 'info');
                
                // Test de connectivité
                try {
                    const testResponse = await fetch('/api/status');
                    if (testResponse.ok) {
                        this.addToLiveFeed(`✅ Serveur accessible, problème avec l'endpoint de sauvegarde`, 'info');
                    } else {
                        this.addToLiveFeed(`❌ Serveur inaccessible (status: ${testResponse.status})`, 'error');
                    }
                } catch (testError) {
                    this.addToLiveFeed(`❌ Serveur complètement inaccessible`, 'error');
                }
            } else {
                this.addToLiveFeed(`❌ Erreur lors de la sauvegarde: ${error.message}`, 'error');
            }
        }
    }
    
    
     /**
      * Mettre à jour les informations de base de données dans l'interface
      */
     updateDatabaseInfo() {
         // Mettre à jour le statut de la base de données
         const dbStatusElement = document.getElementById('databaseStatus');
         if (dbStatusElement) {
             dbStatusElement.textContent = this.databaseConnected ? 'MongoDB' : 'Mémoire';
             dbStatusElement.className = this.databaseConnected ? 'stat-value connected' : 'stat-value memory';
         }
         
         // Mettre à jour l'ID de session
         const sessionIdElement = document.getElementById('sessionId');
         if (sessionIdElement) {
             sessionIdElement.textContent = this.sessionId ? this.sessionId.substring(0, 8) + '...' : 'Aucune';
         }
         
         // Mettre à jour le nombre de détections sauvegardées
         const savedDetectionsElement = document.getElementById('savedDetections');
         if (savedDetectionsElement) {
             savedDetectionsElement.textContent = this.savedDetectionsCount;
         }
         
         // Activer/désactiver le bouton de sauvegarde
         const saveButton = document.getElementById('saveData');
         if (saveButton) {
             saveButton.disabled = !this.stream;
         }
     }
     
     /**
      * Sauvegarder le résumé de la session quand la caméra s'arrête
      */
     async saveSessionSummary() {
         if (!this.sessionId || this.detectionCount === 0) {
             this.addToLiveFeed('Aucune donnée de session à sauvegarder', 'warning');
             return;
         }
         
         try {
             // Calculer les statistiques de la session
             const avgProcessingTime = this.processingTimes.length > 0 ? 
                 this.processingTimes.reduce((a, b) => a + b, 0) / this.processingTimes.length : 0;
             const avgConfidence = this.detectionCount > 0 ? this.totalConfidence / this.detectionCount : 0;
             
             const sessionSummary = {
                 session_id: this.sessionId,
                 total_detections: this.detectionCount,
                 avg_processing_time: avgProcessingTime,
                 avg_confidence: avgConfidence,
                 session_duration: Date.now() - this.sessionStartTime,
                 ended_at: new Date().toISOString(),
                 storage_type: this.databaseConnected ? 'mongodb' : 'memory'
             };
             
             const response = await fetch('/api/session/summary', {
                 method: 'POST',
                 headers: {
                     'Content-Type': 'application/json',
                 },
                 body: JSON.stringify(sessionSummary)
             });
             
             if (response.ok) {
                 const result = await response.json();
                 if (result.success) {
                     this.addToLiveFeed(`✅ Résumé de session sauvegardé:`, 'success');
                     this.addToLiveFeed(`   • Détections: ${this.detectionCount}`, 'info');
                     this.addToLiveFeed(`   • Confiance moy.: ${(avgConfidence * 100).toFixed(1)}%`, 'info');
                     this.addToLiveFeed(`   • Temps moy.: ${avgProcessingTime.toFixed(1)}ms`, 'info');
                     this.addToLiveFeed(`   • Stockage: ${sessionSummary.storage_type}`, 'info');
                 } else {
                     this.addToLiveFeed('❌ Erreur lors de la sauvegarde du résumé', 'error');
                 }
             } else {
                 this.addToLiveFeed('❌ Erreur de communication pour la sauvegarde', 'error');
             }
         } catch (error) {
             console.error('Erreur sauvegarde résumé:', error);
            this.addToLiveFeed('❌ Erreur lors de la sauvegarde du résumé: ' + error.message, 'error');
        }
    }
    
    /**
     * Afficher les enregistrements sauvegardés
     */
    async showSavedRecords() {
        const modal = document.getElementById('recordsModal');
        const content = document.getElementById('recordsContent');
        
        modal.classList.add('active');
        content.innerHTML = '<div class="loading-text">Chargement des enregistrements...</div>';
        
        try {
            await this.loadSavedRecords();
        } catch (error) {
            console.error('Erreur chargement enregistrements:', error);
            content.innerHTML = '<div class="error-text">❌ Erreur lors du chargement des enregistrements</div>';
        }
    }
    
    /**
     * Charger les enregistrements depuis l'API
     */
    async loadSavedRecords(filters = {}) {
        const content = document.getElementById('recordsContent');
        
        try {
            // Construire l'URL avec les filtres
            const params = new URLSearchParams({
                limit: filters.limit || 50,
                category: filters.category || '',
                search: filters.search || '',
                order: filters.order || 'desc'
            });
            
            console.log('Loading records with filters:', filters);
            
            // Récupérer les enregistrements filtrés
            const response = await fetch(`/api/detections/recent?${params}`);
            console.log('Records response status:', response.status);
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${await response.text()}`);
            }
            
            const data = await response.json();
            console.log('Records data:', data);
            
            if (!data.success) {
                throw new Error(data.error || 'Erreur inconnue');
            }
            
            const records = data.detections || [];
            
            // Mettre à jour les informations de filtrage
            this.updateRecordsInfo(data);
            
            if (records.length === 0) {
                content.innerHTML = this.getNoRecordsHTML(filters);
                return;
            }
            
            // Afficher les enregistrements
            this.renderRecords(records, data);
            
        } catch (error) {
            console.error('Error loading records:', error);
            content.innerHTML = `
                <div class="error-text">
                    <i class="fas fa-exclamation-triangle"></i>
                    ❌ Erreur lors du chargement des enregistrements
                    <br><small>${error.message}</small>
                </div>
            `;
        }
    }
    
    /**
     * Mettre à jour les informations de filtrage des enregistrements
     */
    updateRecordsInfo(data) {
        const countElement = document.getElementById('recordsCount');
        const categoriesElement = document.getElementById('categoriesInfo');
        
        if (countElement) {
            const total = data.count || 0;
            const filtered = data.total_filtered || total;
            countElement.textContent = total === filtered 
                ? `${total} enregistrements`
                : `${total} sur ${filtered} enregistrements`;
        }
        
        if (categoriesElement && data.categories_stats) {
            const stats = data.categories_stats;
            const categoriesText = Object.entries(stats)
                .map(([cat, count]) => `${cat}: ${count}`)
                .join(' • ');
            categoriesElement.textContent = categoriesText;
        }
    }
    
    /**
     * Générer le HTML pour "aucun enregistrement"
     */
    getNoRecordsHTML(filters = {}) {
        const hasFilters = filters.search || (filters.category && filters.category !== 'all');
        
        if (hasFilters) {
            return `
                <div class="no-records">
                    <i class="fas fa-search fa-3x" style="opacity: 0.5; margin-bottom: 20px;"></i>
                    <h3>Aucun résultat trouvé</h3>
                    <p>Aucun enregistrement ne correspond aux filtres appliqués.</p>
                    <div style="margin-top: 15px;">
                        <button onclick="window.emotionAI.clearAllFilters()" class="btn btn-primary btn-sm">
                            <i class="fas fa-times"></i> Effacer les filtres
                        </button>
                    </div>
                </div>
            `;
        }
        
        return `
                    <div class="no-records">
                        <i class="fas fa-inbox fa-3x" style="opacity: 0.5; margin-bottom: 20px;"></i>
                <h3>Aucun enregistrement trouvé</h3>
                <p>Aucune donnée sauvegardée n'a été trouvée.</p>
                <div style="margin-top: 20px; padding: 15px; background: #f8f9fa; border-radius: 8px; text-align: left;">
                    <strong>Pour créer des enregistrements :</strong>
                    <ol style="margin: 10px 0; padding-left: 20px;">
                        <li>Démarrez la caméra</li>
                        <li>Positionnez-vous face à la caméra</li>
                        <li>Cliquez sur "Sauvegarder" pour enregistrer vos émotions</li>
                    </ol>
                </div>
                <div style="margin-top: 15px;">
                    <strong>Session courante:</strong> ${this.sessionId || 'Aucune'}<br>
                    <strong>Base de données:</strong> ${this.databaseConnected ? 'MongoDB' : 'Mémoire'}
                </div>
                <div style="margin-top: 15px;">
                    <button onclick="window.emotionAI.debugDatabase()" class="btn btn-secondary btn-sm">
                        <i class="fas fa-bug"></i> Debug Base de Données
                    </button>
                </div>
                    </div>
                `;
    }
    
    /**
     * Effacer tous les filtres
     */
    clearAllFilters() {
        document.getElementById('recordsSearch').value = '';
        document.getElementById('categoryFilter').value = 'all';
        document.getElementById('sortOrder').value = 'desc';
        this.loadSavedRecords();
    }
    
    /**
     * Configurer les filtres des enregistrements
     */
    setupRecordsFilters() {
        // Recherche en temps réel avec debounce
        let searchTimeout;
        const searchInput = document.getElementById('recordsSearch');
        const categoryFilter = document.getElementById('categoryFilter');
        const sortOrder = document.getElementById('sortOrder');
        const clearSearch = document.getElementById('clearSearch');
        const suggestions = document.getElementById('searchSuggestions');
        
        if (searchInput) {
            // Suggestions d'émotions pour la recherche
            this.emotionSuggestions = [
                // Anglais
                'happy', 'sad', 'angry', 'scared', 'surprised',
                'joy', 'sadness', 'anger', 'fear', 'surprise',
                'joyful', 'unhappy', 'mad', 'afraid', 'amazed',
                'glad', 'depressed', 'furious', 'frightened', 'shocked',
                // Français
                'heureux', 'triste', 'colère', 'peur', 'surprise',
                'joie', 'tristesse', 'fâché', 'effrayé', 'étonné',
                'content', 'malheureux', 'énervé', 
                // Intensités
                'forte', 'faible', 'modérée', 'strong', 'weak', 'moderate',
                // Catégories
                'positive', 'négative', 'neutre', 'positif', 'négatif'
            ];
            
            searchInput.addEventListener('input', (e) => {
                clearTimeout(searchTimeout);
                this.showSearchSuggestions(e.target.value);
                searchTimeout = setTimeout(() => {
                    this.applyFilters();
                }, 300); // Debounce de 300ms
            });
            
            // Masquer les suggestions quand on clique ailleurs
            document.addEventListener('click', (e) => {
                if (!e.target.closest('.search-box')) {
                    this.hideSearchSuggestions();
                }
            });
            
            // Navigation clavier dans les suggestions
            searchInput.addEventListener('keydown', (e) => {
                this.handleSearchKeydown(e);
            });
        }
        
        if (categoryFilter) {
            categoryFilter.addEventListener('change', () => {
                this.applyFilters();
            });
        }
        
        if (sortOrder) {
            sortOrder.addEventListener('change', () => {
                this.applyFilters();
            });
        }
        
        if (clearSearch) {
            clearSearch.addEventListener('click', () => {
                searchInput.value = '';
                this.hideSearchSuggestions();
                this.applyFilters();
            });
        }
    }
    
    /**
     * Appliquer les filtres des enregistrements
     */
    applyFilters() {
        const searchInput = document.getElementById('recordsSearch');
        const categoryFilter = document.getElementById('categoryFilter');
        const sortOrder = document.getElementById('sortOrder');
        
        if (!searchInput || !categoryFilter || !sortOrder) return;
        
        const filters = {
            search: searchInput.value.trim(),
            category: categoryFilter.value,
            order: sortOrder.value,
            limit: 50
        };
        
        console.log('Applying filters:', filters);
        this.loadSavedRecords(filters);
    }
    
    /**
     * Afficher les suggestions de recherche
     */
    showSearchSuggestions(query) {
        const suggestions = document.getElementById('searchSuggestions');
        if (!suggestions || !query || query.length < 1) {
            this.hideSearchSuggestions();
                return;
            }
            
        const queryLower = query.toLowerCase();
        const matches = this.emotionSuggestions.filter(suggestion => 
            suggestion.toLowerCase().includes(queryLower) && 
            suggestion.toLowerCase() !== queryLower
        ).slice(0, 6); // Limiter à 6 suggestions
        
        if (matches.length === 0) {
            this.hideSearchSuggestions();
            return;
        }
        
        let html = '';
        matches.forEach((suggestion, index) => {
            const highlighted = suggestion.replace(
                new RegExp(`(${query})`, 'gi'),
                '<strong>$1</strong>'
            );
            html += `
                <div class="suggestion-item" data-suggestion="${suggestion}" data-index="${index}">
                    ${highlighted}
                </div>
            `;
        });
        
        suggestions.innerHTML = html;
        suggestions.style.display = 'block';
        
        // Ajouter les event listeners pour les clics
        suggestions.querySelectorAll('.suggestion-item').forEach(item => {
            item.addEventListener('click', (e) => {
                this.selectSuggestion(e.target.dataset.suggestion);
            });
        });
    }
    
    /**
     * Masquer les suggestions de recherche
     */
    hideSearchSuggestions() {
        const suggestions = document.getElementById('searchSuggestions');
        if (suggestions) {
            suggestions.style.display = 'none';
            suggestions.innerHTML = '';
        }
        this.selectedSuggestionIndex = -1;
    }
    
    /**
     * Sélectionner une suggestion
     */
    selectSuggestion(suggestion) {
        const searchInput = document.getElementById('recordsSearch');
        if (searchInput) {
            searchInput.value = suggestion;
            this.hideSearchSuggestions();
            this.applyFilters();
        }
    }
    
    /**
     * Gérer la navigation clavier dans les suggestions
     */
    handleSearchKeydown(e) {
        const suggestions = document.getElementById('searchSuggestions');
        if (!suggestions || suggestions.style.display === 'none') return;
        
        const items = suggestions.querySelectorAll('.suggestion-item');
        if (items.length === 0) return;
        
        switch (e.key) {
            case 'ArrowDown':
                e.preventDefault();
                this.selectedSuggestionIndex = Math.min(
                    this.selectedSuggestionIndex + 1, 
                    items.length - 1
                );
                this.highlightSuggestion(items);
                break;
                
            case 'ArrowUp':
                e.preventDefault();
                this.selectedSuggestionIndex = Math.max(
                    this.selectedSuggestionIndex - 1, 
                    -1
                );
                this.highlightSuggestion(items);
                break;
                
            case 'Enter':
                e.preventDefault();
                if (this.selectedSuggestionIndex >= 0 && items[this.selectedSuggestionIndex]) {
                    this.selectSuggestion(items[this.selectedSuggestionIndex].dataset.suggestion);
                }
                break;
                
            case 'Escape':
                this.hideSearchSuggestions();
                break;
        }
    }
    
    /**
     * Mettre en surbrillance la suggestion sélectionnée
     */
    highlightSuggestion(items) {
        items.forEach((item, index) => {
            item.classList.toggle('selected', index === this.selectedSuggestionIndex);
        });
    }
    
    /**
     * Debug de la base de données
     */
    async debugDatabase() {
        try {
            const response = await fetch('/api/detections/debug');
            const data = await response.json();
            
            console.log('Database Debug Info:', data);
            
            alert(`Debug Base de Données:
            
Type de stockage: ${data.storage_type}
Détections en mémoire: ${data.memory_detections}
Sessions en mémoire: ${data.memory_sessions}
MongoDB disponible: ${data.mongodb_available}

Voir la console pour plus de détails.`);
            
        } catch (error) {
            console.error('Erreur debug:', error);
            alert('Erreur lors du debug de la base de données');
        }
    }
    
    /**
     * Rendre les enregistrements dans l'interface
     */
    renderRecords(records, apiData = {}) {
        const content = document.getElementById('recordsContent');
        
        let html = '<div class="records-container">';
        
        records.forEach((record, index) => {
            const timestamp = new Date(record.timestamp || record.created_at).toLocaleString('fr-FR');
            const emotions = record.emotions || {};
            
            // Utiliser les nouvelles données enrichies
            const dominantEmotion = record.dominant_emotion || Object.keys(emotions).reduce((a, b) => emotions[a] > emotions[b] ? a : b, 'unknown');
            const dominantValue = Math.round((record.dominant_value || emotions[dominantEmotion] || 0) * 100);
            const category = record.category || 'Neutre';
            const intensity = record.emotion_intensity || 'Inconnue';
            const faceDetected = record.face_detected !== false; // Par défaut true si pas spécifié
            
            // Icône de catégorie
            const categoryIcons = {
                'Positive - Forte': '🟢',
                'Positive - Modérée': '🟡',
                'Positive - Faible': '🟢',
                'Négative - Forte': '🔴',
                'Négative - Modérée': '🟠',
                'Négative - Faible': '🔴',
                'Neutre': '⚪'
            };
            
            const categoryIcon = categoryIcons[category] || '⚪';
            
            html += `
                <div class="record-item ${!faceDetected ? 'no-face-record' : ''}" data-category="${category}" data-emotion="${dominantEmotion}">
                    <div class="record-header">
                        <div class="record-number">#${records.length - index}</div>
                        <div class="record-time">
                            <i class="fas fa-clock"></i> ${timestamp}
                            ${!faceDetected ? '<span class="no-face-badge">⚠️ Pas de visage</span>' : ''}
                    </div>
                        </div>
                    <div class="record-main">
                        <div class="record-emotion-main">
                            <span class="emotion-badge">
                                ${categoryIcon} ${this.translateEmotion(dominantEmotion)} (${dominantValue}%)
                            </span>
                            <div class="record-categories">
                                <span class="category-badge">${category}</span>
                                <span class="intensity-badge">${intensity}</span>
                        </div>
                        </div>
                        <div class="record-stats">
                            ${record.avg_confidence ? `<span class="confidence-badge">Confiance: ${Math.round(record.avg_confidence * 100)}%</span>` : ''}
                            ${record.processing_time ? `<span class="time-badge">${Math.round(record.processing_time)}ms</span>` : ''}
                        </div>
                    </div>
                    <div class="record-emotions">
                        <strong>Détail des émotions:</strong>
                        ${this.renderEmotionBars(emotions)}
                    </div>
                    <div class="record-meta">
                        <small>
                            <i class="fas fa-fingerprint"></i> Session: ${record.session_id?.substring(0, 12) || 'N/A'}...
                            | ID: ${record._id?.substring(0, 8) || 'N/A'}
                        </small>
                    </div>
                </div>
            `;
        });
        
        html += '</div>';
        content.innerHTML = html;
    }
    
    /**
     * Rendre les barres d'émotions pour un enregistrement
     */
    renderEmotionBars(emotions) {
        let html = '';
        
        Object.keys(emotions).forEach(emotion => {
            const percentage = Math.round(emotions[emotion] * 100);
            html += `
                <div class="emotion-bar-small">
                    <span class="emotion-name">${this.translateEmotion(emotion)}</span>
                    <div class="emotion-progress">
                        <div class="emotion-fill-small" style="width: ${percentage}%"></div>
                    </div>
                    <span class="emotion-value">${percentage}%</span>
                </div>
            `;
        });
        
        return html;
    }
    
    /**
     * Traduire les noms d'émotions en français
     */
    translateEmotion(emotion) {
        const translations = {
            'joy': 'Joie',
            'sadness': 'Tristesse',
            'anger': 'Colère',
            'fear': 'Peur',
            'surprise': 'Surprise',
            'disgust': 'Dégoût',
            'neutral': 'Neutre'
        };
        return translations[emotion] || emotion;
    }
    
    /**
     * Ajouter un bouton de debug pour tester la sauvegarde
     */
    addDebugButton() {
        const nav = document.querySelector('.nav');
        if (nav && !document.getElementById('debugTest')) {
            const debugButton = document.createElement('button');
            debugButton.id = 'debugTest';
            debugButton.className = 'btn btn-warning';
            debugButton.innerHTML = '<i class="fas fa-bug"></i> Test Save';
            debugButton.addEventListener('click', () => this.testSaveEndpoint());
            nav.appendChild(debugButton);
        }
    }
    
    /**
     * Tester l'endpoint de sauvegarde
     */
    async testSaveEndpoint() {
        this.addToLiveFeed('🔧 Test de l\'endpoint de sauvegarde...', 'info');
        
        try {
            const response = await fetch('/api/debug/test-save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    session_id: this.sessionId || 'test_session_' + Date.now()
                })
            });
            
            if (response.ok) {
                const result = await response.json();
                this.addToLiveFeed('✅ Test de sauvegarde réussi!', 'success');
                this.addToLiveFeed(`   • Detection ID: ${result.detection_id}`, 'info');
                this.addToLiveFeed(`   • Storage: ${result.storage_type}`, 'info');
                this.addToLiveFeed(`   • Détections en mémoire: ${result.memory_stats.detections}`, 'info');
            } else {
                const errorText = await response.text();
                this.addToLiveFeed(`❌ Test échoué (${response.status}): ${errorText}`, 'error');
            }
        } catch (error) {
            this.addToLiveFeed(`❌ Erreur de test: ${error.message}`, 'error');
        }
    }
    
    /**
     * Déboguer le stockage (Ctrl+D)
     */
    async debugStorage() {
        try {
            const response = await fetch('/api/debug/memory');
            if (response.ok) {
                const data = await response.json();
                console.log('=== DEBUG STORAGE ===');
                console.log('Sessions:', data.memory_storage.sessions_count);
                console.log('Détections:', data.memory_storage.detections_count);
                console.log('DB connecté:', data.db_connected);
                console.log('Sessions IDs:', data.memory_storage.sessions);
                console.log('Détections récentes:', data.memory_storage.recent_detections);
                
                this.addToLiveFeed(`🔍 Debug: ${data.memory_storage.sessions_count} sessions, ${data.memory_storage.detections_count} détections`, 'info');
                this.addToLiveFeed(`🔍 DB: ${data.db_connected ? 'MongoDB' : 'Mémoire'}`, 'info');
            }
        } catch (error) {
            console.error('Erreur debug:', error);
            this.addToLiveFeed('❌ Erreur debug: ' + error.message, 'error');
        }
    }
}

/**
 * Fermeture du modal d'erreur
 */
function closeErrorModal() {
    document.getElementById('errorModal').classList.remove('active');
}

/**
 * Fermeture du modal des enregistrements
 */
function closeRecordsModal() {
    document.getElementById('recordsModal').classList.remove('active');
}

/**
 * Actualiser les enregistrements
 */
async function refreshRecords() {
    if (window.emotionAI) {
        await window.emotionAI.loadSavedRecords();
    }
}


document.addEventListener('DOMContentLoaded', () => {
    // Vérifier le support des APIs nécessaires
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        document.body.innerHTML = `
            <div style="text-align: center; padding: 50px; color: #dc3545;">
                <h2>Navigateur non supporté</h2>
                <p>Votre navigateur ne supporte pas l'accès à la webcam.</p>
                <p>Veuillez utiliser Chrome, Firefox ou Safari récent.</p>
            </div>
        `;
        return;
    }
    
    // Initialiser l'application
    window.emotionAI = new EmotionAI();
    
    console.log('Emotion AI Frontend initialisé');
});

/**
 * Gestion des erreurs globales
 */
window.addEventListener('error', (event) => {
    console.error('Erreur globale:', event.error);
    if (window.emotionAI) {
        window.emotionAI.addToLiveFeed('Erreur système: ' + event.error.message, 'error');
    }
});

/**
 * API REST pour TensorFlow Serving (à implémenter côté serveur)
 */
class TensorFlowServingAPI {
    constructor(baseUrl = 'http://localhost:4000') {
        this.baseUrl = baseUrl;
    }
    
    /**
     * Appel au modèle d'émotions
     */
    async predictEmotion(imageArray) {
        const response = await fetch(`${this.baseUrl}/v1/models/emotion_model:predict`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                instances: [imageArray.reshape([1, 96, 96, 1])]
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const result = await response.json();
        return result.predictions[0];
    }
    
    /**
     * Appel au modèle de points clés
     */
    async predictKeypoints(imageArray) {
        const response = await fetch(`${this.baseUrl}/v1/models/keypoint_model:predict`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                instances: [imageArray.reshape([1, 96, 96, 1])]
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const result = await response.json();
        return result.predictions[0];
    }
}
