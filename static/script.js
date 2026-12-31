document.addEventListener('DOMContentLoaded', () => {
    const setupForm = document.getElementById('setup-form');
    const setupContainer = document.getElementById('setup-container');
    const dashboardContainer = document.getElementById('dashboard-container');
    const uploadStatus = document.getElementById('upload-status');
    const videoStream = document.getElementById('video-stream');

    // Stats elements
    const availableEl = document.getElementById('available-slots');
    const totalDisplayEl = document.getElementById('total-slots-display');
    const occupancyEl = document.getElementById('current-occupancy');
    const entriesEl = document.getElementById('total-entries');
    const exitsEl = document.getElementById('total-exits');
    
    // Progress Ring elements
    const circle = document.getElementById('progress-circle');
    const percentageText = document.getElementById('occupancy-percentage');
    const radius = circle.r.baseVal.value;
    const circumference = radius * 2 * Math.PI;
    circle.style.strokeDasharray = `${circumference} ${circumference}`;
    circle.style.strokeDashoffset = circumference;
    
    // Activity Log
    const activityLog = document.getElementById('activity-log');
    let lastEntries = 0;
    let lastExits = 0;

    let statsInterval;
    let trafficChart;
    const chartLabels = [];
    const chartData = [];

    // Initialize Chart.js
    function initChart() {
        if (typeof Chart === 'undefined') {
            console.warn('Chart.js library not loaded.');
            return;
        }
        if (trafficChart) {
            try { trafficChart.destroy(); } catch (e) {}
            trafficChart = null;
        }
        const canvas = document.getElementById('trafficChart');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        trafficChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: chartLabels,
                datasets: [{
                    label: 'Current Occupancy',
                    data: chartData,
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: {
                        grid: { color: 'rgba(255,255,255,0.05)' },
                        ticks: { color: '#94a3b8', maxTicksLimit: 10 }
                    },
                    y: {
                        beginAtZero: true,
                        grid: { color: 'rgba(255,255,255,0.05)' },
                        ticks: { color: '#94a3b8', stepSize: 1 }
                    }
                },
                animation: { duration: 400 }
            }
        });
    }

    setupForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const totalSlots = parseInt(document.getElementById('total-slots').value);
        const videoFile = document.getElementById('video-upload').files[0];
        
        if (!videoFile) return;
        
        // Show loading state
        const submitBtn = setupForm.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        uploadStatus.classList.remove('hidden');
        uploadStatus.textContent = 'Uploading and initializing AI model...';
        
        const formData = new FormData();
        formData.append('total_slots', totalSlots);
        formData.append('video', videoFile);
        
        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (response.ok && result.success) {
                // Hide setup, show dashboard
                setupContainer.classList.add('hidden');
                dashboardContainer.classList.remove('hidden');
                
                // Init chart safely
                try {
                    initChart();
                } catch (e) {
                    console.warn('Chart init error:', e);
                }
                
                videoStream.src = `/video_feed?t=${new Date().getTime()}`;
                startStatsPolling();
            } else {
                alert('Upload failed: ' + (result.error || 'Server error'));
                submitBtn.disabled = false;
                uploadStatus.classList.add('hidden');
            }
        } catch (error) {
            console.error('Error uploading:', error);
            alert('An error occurred during upload. Check console.');
            submitBtn.disabled = false;
            uploadStatus.classList.add('hidden');
        }
    });

    const webcamBtn = document.getElementById('webcam-btn');
    if (webcamBtn) {
        webcamBtn.addEventListener('click', async () => {
            const totalSlots = parseInt(document.getElementById('total-slots').value) || 100;
            
            webcamBtn.disabled = true;
            uploadStatus.classList.remove('hidden');
            uploadStatus.textContent = 'Starting webcam and initializing AI... Please wait (this can take 5-10 seconds).';
            
            try {
                const response = await fetch('/webcam', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ total_slots: totalSlots })
                });
                
                const result = await response.json();
                if (response.ok && result.success) {
                    setupContainer.classList.add('hidden');
                    dashboardContainer.classList.remove('hidden');
                    try {
                        initChart();
                    } catch (e) {
                        console.warn('Chart init error:', e);
                    }
                    videoStream.src = `/video_feed?t=${new Date().getTime()}`;
                    startStatsPolling();
                } else {
                    alert('Webcam start failed: ' + (result.error || 'Server error'));
                    webcamBtn.disabled = false;
                    uploadStatus.classList.add('hidden');
                }
            } catch (error) {
                console.error('Error starting webcam:', error);
                alert('Could not start webcam. Check terminal console.');
                webcamBtn.disabled = false;
                uploadStatus.classList.add('hidden');
            }
        });
    }

    function startStatsPolling() {
        if (statsInterval) {
            clearInterval(statsInterval);
        }
        statsInterval = setInterval(async () => {
            try {
                const response = await fetch('/stats');
                if (response.ok) {
                    const stats = await response.json();
                    updateDashboard(stats);
                }
            } catch (error) {
                console.error('Error fetching stats:', error);
            }
        }, 1000); // Poll every 1 second
    }

    function updateDashboard(stats) {
        // Update text numbers
        animateValueChange(availableEl, stats.available_slots);
        animateValueChange(occupancyEl, stats.occupancy);
        animateValueChange(entriesEl, stats.entries);
        animateValueChange(exitsEl, stats.exits);
        totalDisplayEl.textContent = stats.total_slots;
        
        // Update Progress Ring
        const percentFull = Math.min(100, Math.max(0, (stats.occupancy / stats.total_slots) * 100));
        percentageText.textContent = `${Math.round(percentFull)}%`;
        
        const offset = circumference - (percentFull / 100) * circumference;
        circle.style.strokeDashoffset = offset;
        
        // Color transition logic based on capacity
        if (percentFull > 90) {
            circle.style.stroke = 'var(--red)';
            percentageText.style.color = 'var(--red)';
        } else if (percentFull > 75) {
            circle.style.stroke = 'var(--yellow)';
            percentageText.style.color = 'var(--yellow)';
        } else {
            circle.style.stroke = 'var(--green)';
            percentageText.style.color = 'var(--text-main)';
        }

        // Update Chart
        const now = new Date();
        const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        
        chartLabels.push(timeStr);
        chartData.push(stats.occupancy);
        
        // Keep only last 30 data points on chart
        if (chartLabels.length > 30) {
            chartLabels.shift();
            chartData.shift();
        }
        if (trafficChart) {
            trafficChart.update();
        }

        // Update Activity Log
        if (stats.entries > lastEntries) {
            const diff = stats.entries - lastEntries;
            for(let i=0; i<diff; i++) addLogEvent('ENTRY', timeStr);
            lastEntries = stats.entries;
        }
        if (stats.exits > lastExits) {
            const diff = stats.exits - lastExits;
            for(let i=0; i<diff; i++) addLogEvent('EXIT', timeStr);
            lastExits = stats.exits;
        }
    }

    function addLogEvent(type, timeStr) {
        const div = document.createElement('div');
        div.className = `log-item ${type.toLowerCase()}`;
        
        let icon = type === 'ENTRY' ? '📥' : '📤';
        let colorClass = type === 'ENTRY' ? 'text-accent' : 'text-red';
        
        div.innerHTML = `
            <div class="log-time">${timeStr}</div>
            <div class="log-msg">${icon} Vehicle <span class="${colorClass} font-bold">${type}</span> Detected</div>
        `;
        
        activityLog.prepend(div);
        
        // Keep log clean (max 50 items)
        if (activityLog.children.length > 50) {
            activityLog.removeChild(activityLog.lastChild);
        }
    }

    function animateValueChange(element, newValue) {
        const strValue = newValue.toString();
        if (element.textContent !== strValue && element.textContent !== '--') {
            element.style.transform = 'scale(1.2)';
            setTimeout(() => {
                element.style.transform = 'scale(1)';
            }, 150);
        }
        element.textContent = strValue;
    }
});
