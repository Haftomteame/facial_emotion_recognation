/**
 * Analytics Dashboard pour Emotion AI
 * Gestion des graphiques, métriques et analyses
 */

class AnalyticsDashboard {
    constructor() {
        this.charts = {};
        this.currentPeriod = 7;
        this.currentSession = 'all';
        this.apiBaseUrl = '/api';
        
        this.init();
    }
    
    /**
     * Initialisation du dashboard
     */
    init() {
        this.setupEventListeners();
        this.initializeCharts();
        this.loadDashboardData();
        
        console.log('Analytics Dashboard initialisé');
    }
    
    /**
     * Configuration des écouteurs d'événements
     */
    setupEventListeners() {
        // Filtres
        document.getElementById('periodSelect').addEventListener('change', (e) => {
            this.currentPeriod = parseInt(e.target.value);
            this.loadDashboardData();
        });
        
        document.getElementById('sessionFilter').addEventListener('change', (e) => {
            this.currentSession = e.target.value;
            this.loadDashboardData();
        });
        
        // Boutons
        document.getElementById('refreshData').addEventListener('click', () => {
            this.loadDashboardData();
        });
        
        document.getElementById('exportData').addEventListener('click', () => {
            this.exportData();
        });
        
        // Contrôles des graphiques
        document.querySelectorAll('.chart-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const chartName = e.target.closest('.chart-btn').dataset.chart;
                const chartType = e.target.closest('.chart-btn').dataset.type;
                this.switchChartType(chartName, chartType);
                
                // Mettre à jour l'état actif
                e.target.closest('.chart-controls').querySelectorAll('.chart-btn').forEach(b => {
                    b.classList.remove('active');
                });
                e.target.closest('.chart-btn').classList.add('active');
            });
        });
        
        // Fermeture du modal d'erreur
        document.querySelector('.modal-close').addEventListener('click', () => {
            this.closeErrorModal();
        });
    }
    
    /**
     * Initialiser les graphiques Chart.js
     */
    initializeCharts() {
        const chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        usePointStyle: true,
                        padding: 20
                    }
                }
            }
        };
        
        // Graphique des émotions
        this.charts.emotions = new Chart(
            document.getElementById('emotionsChart').getContext('2d'),
            {
                type: 'bar',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Occurrences',
                        data: [],
                        backgroundColor: [
                            '#FFD93D', '#74B9FF', '#FF7675', '#A29BFE', '#FD79A8'
                        ],
                        borderColor: [
                            '#FDCB6E', '#0984E3', '#D63031', '#6C5CE7', '#E84393'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    ...chartOptions,
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                precision: 0
                            }
                        }
                    }
                }
            }
        );
        
        // Graphique d'activité horaire
        this.charts.hourly = new Chart(
            document.getElementById('hourlyChart').getContext('2d'),
            {
                type: 'line',
                data: {
                    labels: Array.from({length: 24}, (_, i) => `${i}h`),
                    datasets: [{
                        label: 'Détections par heure',
                        data: [],
                        borderColor: '#667EEA',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    ...chartOptions,
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                precision: 0
                            }
                        }
                    }
                }
            }
        );
        
        // Graphique des sessions
        this.charts.sessions = new Chart(
            document.getElementById('sessionsChart').getContext('2d'),
            {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Sessions',
                        data: [],
                        borderColor: '#00B894',
                        backgroundColor: 'rgba(0, 184, 148, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    ...chartOptions,
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                precision: 0
                            }
                        }
                    }
                }
            }
        );
        
        // Graphique de confiance
        this.charts.confidence = new Chart(
            document.getElementById('confidenceChart').getContext('2d'),
            {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Confiance moyenne (%)',
                        data: [],
                        borderColor: '#E17055',
                        backgroundColor: 'rgba(225, 112, 85, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    ...chartOptions,
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100,
                            ticks: {
                                callback: function(value) {
                                    return value + '%';
                                }
                            }
                        }
                    }
                }
            }
        );
    }
    
    /**
     * Charger les données du dashboard
     */
    async loadDashboardData() {
        this.showLoading(true);
        
        try {
            // Charger les données principales
            const [dashboardData, trendsData, activityData] = await Promise.all([
                this.fetchDashboardData(),
                this.fetchEmotionTrends(),
                this.fetchHourlyActivity()
            ]);
            
            // Mettre à jour les métriques
            this.updateMetrics(dashboardData);
            
            // Mettre à jour les graphiques
            this.updateEmotionsChart(trendsData);
            this.updateHourlyChart(activityData);
            
            // Charger l'historique des détections
            await this.loadDetectionsHistory();
            
            this.showLoading(false);
            
        } catch (error) {
            console.error('Erreur chargement dashboard:', error);
            this.showError('Erreur lors du chargement des données: ' + error.message);
            this.showLoading(false);
        }
    }
    
    /**
     * Récupérer les données principales du dashboard
     */
    async fetchDashboardData() {
        const response = await fetch(`${this.apiBaseUrl}/analytics/dashboard?days=${this.currentPeriod}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    }
    
    /**
     * Récupérer les tendances émotionnelles
     */
    async fetchEmotionTrends() {
        const response = await fetch(`${this.apiBaseUrl}/analytics/trends?days=${this.currentPeriod}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    }
    
    /**
     * Récupérer l'activité horaire
     */
    async fetchHourlyActivity() {
        const response = await fetch(`${this.apiBaseUrl}/analytics/activity?days=${this.currentPeriod}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    }
    
    /**
     * Mettre à jour les métriques principales
     */
    updateMetrics(data) {
        if (!data.success || !data.dashboard) return;
        
        const dashboard = data.dashboard;
        
        // Mettre à jour les valeurs
        document.getElementById('totalSessions').textContent = dashboard.total_sessions || 0;
        document.getElementById('totalDetections').textContent = dashboard.total_detections || 0;
        
        // Calculer les moyennes
        const avgProcessingTime = dashboard.emotion_trends ? 
            Object.values(dashboard.emotion_trends).reduce((sum, trend) => sum + (trend.avg_confidence || 0), 0) / 
            Object.keys(dashboard.emotion_trends).length : 0;
        
        document.getElementById('avgProcessingTime').textContent = Math.round(avgProcessingTime * 100) + 'ms';
        
        const avgConfidence = dashboard.emotion_trends ? 
            Object.values(dashboard.emotion_trends).reduce((sum, trend) => sum + (trend.avg_confidence || 0), 0) / 
            Object.keys(dashboard.emotion_trends).length : 0;
        
        document.getElementById('avgConfidence').textContent = Math.round(avgConfidence * 100) + '%';
        
        // TODO: Calculer les changements par rapport à la période précédente
        document.getElementById('sessionsChange').textContent = '+0%';
        document.getElementById('detectionsChange').textContent = '+0%';
        document.getElementById('timeChange').textContent = '+0%';
        document.getElementById('confidenceChange').textContent = '+0%';
    }
    
    /**
     * Mettre à jour le graphique des émotions
     */
    updateEmotionsChart(data) {
        if (!data.success || !data.trends) return;
        
        const trends = data.trends;
        const emotions = Object.keys(trends);
        const counts = emotions.map(emotion => trends[emotion].count || 0);
        
        this.charts.emotions.data.labels = emotions.map(e => 
            e.charAt(0).toUpperCase() + e.slice(1)
        );
        this.charts.emotions.data.datasets[0].data = counts;
        this.charts.emotions.update();
        
        // Mettre à jour le tableau des top émotions
        this.updateTopEmotionsTable(trends);
    }
    
    /**
     * Mettre à jour le graphique d'activité horaire
     */
    updateHourlyChart(data) {
        if (!data.success || !data.hourly_activity) return;
        
        const activity = data.hourly_activity;
        const hourlyData = Array.from({length: 24}, (_, i) => activity[i.toString()] || 0);
        
        this.charts.hourly.data.datasets[0].data = hourlyData;
        this.charts.hourly.update();
    }
    
    /**
     * Mettre à jour le tableau des top émotions
     */
    updateTopEmotionsTable(trends) {
        const tbody = document.querySelector('#topEmotionsTable tbody');
        tbody.innerHTML = '';
        
        // Trier par nombre d'occurrences
        const sortedEmotions = Object.entries(trends)
            .sort(([,a], [,b]) => (b.count || 0) - (a.count || 0))
            .slice(0, 5);
        
        sortedEmotions.forEach(([emotion, data]) => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>
                    <span class="emotion-label">${emotion.charAt(0).toUpperCase() + emotion.slice(1)}</span>
                </td>
                <td>${data.count || 0}</td>
                <td>${Math.round(data.percentage || 0)}%</td>
                <td>${Math.round((data.avg_confidence || 0) * 100)}%</td>
            `;
            tbody.appendChild(row);
        });
    }
    
    /**
     * Charger l'historique des détections
     */
    async loadDetectionsHistory() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/history/detections?limit=20`);
            if (!response.ok) return;
            
            const data = await response.json();
            if (!data.success) return;
            
            // Mettre à jour le graphique de confiance
            this.updateConfidenceChart(data.detections);
            
            // Mettre à jour le tableau des sessions récentes
            this.updateRecentSessionsTable(data.detections);
            
        } catch (error) {
            console.error('Erreur chargement historique:', error);
        }
    }
    
    /**
     * Mettre à jour le graphique de confiance
     */
    updateConfidenceChart(detections) {
        if (!detections || detections.length === 0) return;
        
        // Grouper par heure et calculer la confiance moyenne
        const hourlyConfidence = {};
        
        detections.forEach(detection => {
            const hour = new Date(detection.timestamp).getHours();
            if (!hourlyConfidence[hour]) {
                hourlyConfidence[hour] = { total: 0, count: 0 };
            }
            hourlyConfidence[hour].total += detection.confidence_score || 0;
            hourlyConfidence[hour].count += 1;
        });
        
        const confidenceData = Array.from({length: 24}, (_, i) => {
            const data = hourlyConfidence[i];
            return data ? Math.round((data.total / data.count) * 100) : 0;
        });
        
        this.charts.confidence.data.datasets[0].data = confidenceData;
        this.charts.confidence.update();
    }
    
    /**
     * Mettre à jour le tableau des sessions récentes
     */
    updateRecentSessionsTable(detections) {
        const tbody = document.querySelector('#recentSessionsTable tbody');
        tbody.innerHTML = '';
        
        // Grouper par session
        const sessions = {};
        detections.forEach(detection => {
            const sessionId = detection.session_id || 'unknown';
            if (!sessions[sessionId]) {
                sessions[sessionId] = {
                    detections: [],
                    emotions: {}
                };
            }
            sessions[sessionId].detections.push(detection);
            
            const emotion = detection.dominant_emotion;
            sessions[sessionId].emotions[emotion] = (sessions[sessionId].emotions[emotion] || 0) + 1;
        });
        
        // Afficher les 5 sessions les plus récentes
        Object.entries(sessions).slice(0, 5).forEach(([sessionId, sessionData]) => {
            const firstDetection = sessionData.detections[0];
            const lastDetection = sessionData.detections[sessionData.detections.length - 1];
            
            const startTime = new Date(firstDetection.timestamp);
            const endTime = new Date(lastDetection.timestamp);
            const duration = Math.round((endTime - startTime) / 1000); // en secondes
            
            // Émotion dominante de la session
            const dominantEmotion = Object.entries(sessionData.emotions)
                .sort(([,a], [,b]) => b - a)[0][0];
            
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${startTime.toLocaleString()}</td>
                <td>${duration}s</td>
                <td>${sessionData.detections.length}</td>
                <td>
                    <span class="emotion-badge emotion-${dominantEmotion}">
                        ${dominantEmotion.charAt(0).toUpperCase() + dominantEmotion.slice(1)}
                    </span>
                </td>
            `;
            tbody.appendChild(row);
        });
    }
    
    /**
     * Changer le type de graphique
     */
    switchChartType(chartName, chartType) {
        if (!this.charts[chartName]) return;
        
        const chart = this.charts[chartName];
        const currentData = chart.data;
        
        // Détruire l'ancien graphique
        chart.destroy();
        
        // Créer le nouveau graphique
        const canvas = document.getElementById(chartName + 'Chart');
        this.charts[chartName] = new Chart(canvas.getContext('2d'), {
            type: chartType,
            data: currentData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            usePointStyle: true,
                            padding: 20
                        }
                    }
                }
            }
        });
    }
    
    /**
     * Exporter les données
     */
    async exportData() {
        try {
            this.showLoading(true);
            
            const data = await this.fetchDashboardData();
            
            // Créer un objet JSON avec toutes les données
            const exportData = {
                period: this.currentPeriod,
                exported_at: new Date().toISOString(),
                dashboard: data.dashboard || {},
                trends: await this.fetchEmotionTrends(),
                activity: await this.fetchHourlyActivity()
            };
            
            // Créer et télécharger le fichier
            const blob = new Blob([JSON.stringify(exportData, null, 2)], {
                type: 'application/json'
            });
            
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `emotion-ai-analytics-${Date.now()}.json`;
            a.click();
            
            URL.revokeObjectURL(url);
            
            this.showLoading(false);
            
        } catch (error) {
            console.error('Erreur export:', error);
            this.showError('Erreur lors de l\'export: ' + error.message);
            this.showLoading(false);
        }
    }
    
    /**
     * Afficher/masquer le loading
     */
    showLoading(show) {
        const overlay = document.getElementById('loadingOverlay');
        overlay.classList.toggle('active', show);
    }
    
    /**
     * Afficher une erreur
     */
    showError(message) {
        document.getElementById('errorMessage').textContent = message;
        document.getElementById('errorModal').classList.add('active');
    }
    
    /**
     * Fermer le modal d'erreur
     */
    closeErrorModal() {
        document.getElementById('errorModal').classList.remove('active');
    }
}

/**
 * Fermeture du modal d'erreur (fonction globale)
 */
function closeErrorModal() {
    if (window.analytics) {
        window.analytics.closeErrorModal();
    }
}

/**
 * Initialisation de l'application
 */
document.addEventListener('DOMContentLoaded', () => {
    // Vérifier le support des APIs nécessaires
    if (!window.Chart) {
        document.body.innerHTML = `
            <div style="text-align: center; padding: 50px; color: #dc3545;">
                <h2>Erreur de chargement</h2>
                <p>Impossible de charger Chart.js.</p>
                <p>Vérifiez votre connexion internet.</p>
            </div>
        `;
        return;
    }
    
    // Initialiser le dashboard
    window.analytics = new AnalyticsDashboard();
    
    console.log('Analytics Dashboard initialisé');
});

/**
 * Gestion des erreurs globales
 */
window.addEventListener('error', (event) => {
    console.error('Erreur globale:', event.error);
    if (window.analytics) {
        window.analytics.showError('Erreur système: ' + event.error.message);
    }
});
