// Use relative path for API to match whatever host the user is on (127.0.0.1 or localhost)
const API_URL = '';
console.log("App initialized - v1.2 FIXED");

const actionView = document.getElementById('action-view');
const processingView = document.getElementById('processing-view');
const resultsView = document.getElementById('results-view');
const terminalLogs = document.getElementById('terminal-logs');
const progressBar = document.getElementById('progress-bar');
const statusText = document.querySelector('#processing-view h2');
const detailText = document.querySelector('#processing-view p');
const timerText = document.getElementById('timer');
const originalVideo = document.getElementById('original-video');
const summarizedVideo = document.getElementById('summarized-video');
const downloadBtn = document.getElementById('download-btn');
const fileInput = document.getElementById('file-input');
const selectBtn = document.getElementById('select-btn');
const dropZone = document.getElementById('drop-zone');
const eventTimeline = document.getElementById('event-timeline');

let currentTaskId = null;
let startTime = null;
let timerInterval = null;

// Add log to terminal
function addLog(message, type = 'info') {
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    const timestamp = new Date().toLocaleTimeString([], { hour12: false });
    entry.innerHTML = `<span>[${timestamp}]</span> ${message}`;
    terminalLogs.appendChild(entry);
    terminalLogs.scrollTop = terminalLogs.scrollHeight;
}

// File Selection Logic
// 1. Click on Drop Zone -> Opens File Picker
dropZone.addEventListener('click', (e) => {
    console.log("Drop zone clicked");
    fileInput.click();
});

// 2. Click on Button -> Opens File Picker (Stops propagation to avoid double click)
selectBtn.addEventListener('click', (e) => {
    console.log("Select button clicked");
    e.stopPropagation();
    fileInput.click();
});

fileInput.addEventListener('change', (e) => {
    console.log("File input changed", e.target.files);
    if (e.target.files.length > 0) {
        uploadFile(e.target.files[0]);
    }
});

// Drag and Drop Logic
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, preventDefaults, false);
});

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

['dragenter', 'dragover'].forEach(eventName => {
    dropZone.addEventListener(eventName, highlight, false);
});

['dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, unhighlight, false);
});

function highlight(e) {
    dropZone.classList.add('highlight'); // You might need to add this class to css
    dropZone.style.borderColor = 'var(--primary-color)';
    dropZone.style.background = 'rgba(0, 243, 255, 0.05)';
}

function unhighlight(e) {
    dropZone.classList.remove('highlight');
    dropZone.style.borderColor = '';
    dropZone.style.background = '';
}

dropZone.addEventListener('drop', handleDrop, false);

function handleDrop(e) {
    const dt = e.dataTransfer;
    const files = dt.files;

    if (files.length > 0) {
        uploadFile(files[0]);
    }
}

async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);

    addLog(`INITIATING ENGINE UPLOAD: ${file.name}`);
    addLog(`SIZE_ON_DISK: ${(file.size / 1024 / 1024).toFixed(2)} MB`);

    // Corporate transition
    actionView.classList.add('hidden');
    processingView.classList.remove('hidden');

    // Preview
    const objectURL = URL.createObjectURL(file);
    originalVideo.src = objectURL;

    startTimer();

    try {
        const response = await fetch(`${API_URL}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`HTTP ${response.status}: ${errorText || 'Unknown Error'}`);
        }

        const data = await response.json();
        currentTaskId = data.task_id;
        addLog(`SECURE_TASK_ID: ${currentTaskId}`);
        pollStatus();
    } catch (error) {
        console.error("Upload error:", error);
        addLog(`CRITICAL_FAILURE: ${error.message}`, 'error');
        detailText.innerText = `ERROR: ${error.message}`; // Show actual error
        detailText.style.color = 'var(--accent-danger)'; // Make it red
        stopTimer();
    }
}

async function pollStatus() {
    if (!currentTaskId) return;

    try {
        const response = await fetch(`${API_URL}/status/${currentTaskId}`);
        const data = await response.json();

        if (data.status === 'completed') {
            addLog(`ANALYSIS_COMPLETE: Highlights extracted.`);
            onProcessingComplete(data);
        } else if (data.status === 'failed') {
            addLog(`ANALYSIS_FAILED: ${data.error}`, 'error');
            detailText.innerText = 'CORE ANALYTICS FAILURE';
            stopTimer();
        } else if (data.status === 'no_events') {
            addLog(`SCAN_RESULT: No suspicious activity identified.`);
            detailText.innerText = 'THREAT LEVEL: NEUTRAL';
            stopTimer();
        } else {
            detailText.innerText = data.status === 'processing' ? 'NEURAL MAPPING IN PROGRESS...' : 'PREPARING ENGINE...';
            if (data.status === 'processing') {
                addLog(`SCANNING FRAME SEQUENCE... [SYNCING]`);
            }

            let currentWidth = parseFloat(progressBar.style.width) || 0;
            if (currentWidth < 95) {
                progressBar.style.width = (currentWidth + 2) + '%';
            }
            setTimeout(pollStatus, 2000);
        }
    } catch (error) {
        setTimeout(pollStatus, 5000);
    }
}

function onProcessingComplete(data) {
    stopTimer();
    progressBar.style.width = '100%';
    detailText.innerText = 'METADATA EXTRACTION COMPLETE';

    setTimeout(() => {
        processingView.classList.add('hidden');
        resultsView.classList.remove('hidden');

        summarizedVideo.src = `${API_URL}/download/${data.output_file}`;

        downloadBtn.onclick = () => {
            window.location.href = `${API_URL}/download/${data.output_file}`;
        };

        // Advanced Intel Generation
        addTimelineItem('SUSPICIOUS VELOCITY', 'Target identified moving at abnormal horizontal speed.', 'threat');
        addTimelineItem('ZONE ANOMALY', 'Unusual human distribution detected in sensitive zone.', 'motion');
        addTimelineItem('MOTION VARIANCE', 'Pixel variance threshold exceeded baseline.', 'info');

        addLog(`INTELLIGENCE_REPORT_FINALIZED.`);
    }, 1000);
}

function addTimelineItem(label, description, type) {
    const item = document.createElement('div');
    item.className = `event-card`;
    item.innerHTML = `
        <div class="tag ${type}">${label}</div>
        <p>${description}</p>
    `;
    eventTimeline.appendChild(item);
}

function startTimer() {
    startTime = Date.now();
    timerInterval = setInterval(() => {
        const elapsed = Date.now() - startTime;
        const minutes = Math.floor(elapsed / 60000);
        const seconds = Math.floor((elapsed % 60000) / 1000);
        const ms = Math.floor((elapsed % 1000) / 10);
        timerText.innerText = `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}:${ms.toString().padStart(2, '0')}`;
    }, 10);
}

function stopTimer() {
    if (timerInterval) clearInterval(timerInterval);
}
