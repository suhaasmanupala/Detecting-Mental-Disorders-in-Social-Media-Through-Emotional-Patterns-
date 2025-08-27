// Theme Toggle Functionality
function initializeTheme() {
    const themeToggle = document.getElementById('themeToggle');
    const savedTheme = localStorage.getItem('theme') || 'dark';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateToggleIcon(savedTheme);

    themeToggle.addEventListener('click', () => {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        updateToggleIcon(newTheme);
        // Re-render charts to update text colors
        displayMoodHistory();
        const resultsDiv = document.getElementById('results');
        if (resultsDiv.innerHTML.includes('barChart')) {
            const data = JSON.parse(localStorage.getItem('lastAnalysisResult') || '{}');
            if (data && Object.keys(data).length) {
                displayResults(data);
            }
        }
    });
}

function updateToggleIcon(theme) {
    const themeToggle = document.getElementById('themeToggle');
    themeToggle.innerHTML = theme === 'dark' ? '<i class="fas fa-moon"></i>' : '<i class="fas fa-sun"></i>';
    themeToggle.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`);
}

// Navbar Toggle for Mobile View
function handleNavbarToggle() {
    const toggle = document.getElementById('navbarToggle');
    const navLinks = document.getElementById('navbarLinks');
    toggle.addEventListener('click', () => {
        navLinks.classList.toggle('active');
        toggle.classList.toggle('open');
    });
}

// Handle Scroll Animations
function handleScrollAnimations() {
    const elements = document.querySelectorAll('.animate-on-scroll');
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1 });
    elements.forEach(element => observer.observe(element));
}

// Mood Tracker Functionality
const MOOD_VALUES = {
    'Happy': 4,
    'Excited': 3,
    'Calm': 2,
    'Stressed': 1,
    'Anxious': 0,
    'Sad': -1,
    'Angry': -2
};

function initializeMoodTracker() {
    const moodForm = document.getElementById('moodForm');
    const clearHistoryBtn = document.getElementById('clearMoodHistory');
    if (!moodForm) return;

    moodForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const mood = document.getElementById('moodSelect').value;
        const note = document.getElementById('moodNote').value.trim();
        if (!mood) {
            showError('moodHistory', 'Please select a mood.');
            return;
        }

        try {
            const moods = JSON.parse(localStorage.getItem('moods') || '[]');
            moods.push({ date: new Date().toLocaleString(), mood, note });
            localStorage.setItem('moods', JSON.stringify(moods));
            displayMoodHistory();
            moodForm.reset();
        } catch (error) {
            console.error('Error saving mood:', error);
            showError('moodHistory', 'Failed to save mood. Please try again.');
        }
    });

    clearHistoryBtn.addEventListener('click', () => {
        if (confirm('Are you sure you want to clear your mood history?')) {
            try {
                localStorage.removeItem('moods');
                displayMoodHistory();
            } catch (error) {
                console.error('Error clearing mood history:', error);
                showError('moodHistory', 'Failed to clear history. Please try again.');
            }
        }
    });

    displayMoodHistory();
}

function displayMoodHistory() {
    const moodHistory = document.getElementById('moodHistory');
    if (!moodHistory) return;

    try {
        const moods = JSON.parse(localStorage.getItem('moods') || '[]');
        moodHistory.innerHTML = `
            <h3>Your Mood History</h3>
            ${moods.length ? `
                <div class="chart-container"><canvas id="moodChart"></canvas></div>
                ${moods.map(m => `
                    <div class="condition-box">
                        <strong>${m.date}</strong>: ${m.mood}<br>
                        ${m.note ? `<em>Note: ${m.note}</em>` : ''}
                    </div>
                `).join('')}
            ` : '<p>No moods logged yet.</p>'}
        `;
        if (moods.length) {
            renderMoodChart(moods);
        }
    } catch (error) {
        console.error('Error displaying mood history:', error);
        moodHistory.innerHTML = '<p style="color: var(--accent-light);">Error loading mood history.</p>';
    }
}

function renderMoodChart(moods) {
    const ctx = document.getElementById('moodChart').getContext('2d');
    const theme = document.documentElement.getAttribute('data-theme');
    const labels = moods.map(m => m.date);
    const data = moods.map(m => MOOD_VALUES[m.mood] || 0);

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Mood Trend',
                data: data,
                borderColor: '#0077b6',
                backgroundColor: 'rgba(0, 119, 182, 0.2)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            scales: {
                y: {
                    beginAtZero: true,
                    min: -2,
                    max: 4,
                    ticks: {
                        callback: value => {
                            for (let [mood, val] of Object.entries(MOOD_VALUES)) {
                                if (val === value) return mood;
                            }
                            return '';
                        },
                        color: theme === 'dark' ? '#ffffff' : '#000000',
                        font: { size: 12 }
                    },
                    grid: { color: theme === 'dark' ? '#444444' : '#cccccc' },
                    title: { display: true, text: 'Mood', color: theme === 'dark' ? '#ffffff' : '#000000', font: { size: 14 } }
                },
                x: {
                    ticks: { color: theme === 'dark' ? '#ffffff' : '#000000', maxRotation: 45, minRotation: 45, font: { size: 10 } },
                    grid: { display: false }
                }
            },
            plugins: {
                legend: { labels: { color: theme === 'dark' ? '#ffffff' : '#000000', font: { size: 14 } } },
                title: { display: true, text: 'Mood Trend Over Time', color: theme === 'dark' ? '#ffffff' : '#000000', font: { size: 16 } }
            },
            responsive: true,
            maintainAspectRatio: false
        }
    });
}

// Symptom Checker Functionality
const questions = [
    { question: "Do you often feel sad, hopeless, or lose interest in activities?", options: ["Yes", "No"] },
    { question: "Do you experience excessive worry, fear, or panic attacks?", options: ["Yes", "No"] },
    { question: "Do you have trouble sleeping or sleep too much?", options: ["Yes", "No"] },
    { question: "Do you feel constantly tired or lack energy?", options: ["Yes", "No"] },
    { question: "Do you have intrusive thoughts or repetitive behaviors?", options: ["Yes", "No"] },
    { question: "Do you struggle to focus or stay organized?", options: ["Yes", "No"] }
];
let currentQuestion = 0;
let answers = [];

function initializeSymptomChecker() {
    const symptomForm = document.getElementById('symptomForm');
    if (!symptomForm) return;

    document.getElementById('nextQuestion').addEventListener('click', () => {
        const selected = document.querySelector('input[name="answer"]:checked');
        if (!selected) {
            showError('symptomResults', 'Please select an option.');
            return;
        }
        answers[currentQuestion] = selected.value;
        currentQuestion++;
        displayQuestion();
    });

    document.getElementById('backQuestion').addEventListener('click', () => {
        if (currentQuestion > 0) {
            currentQuestion--;
            displayQuestion();
        }
    });

    displayQuestion();
}

function displayQuestion() {
    const questionDiv = document.getElementById('question');
    const optionsDiv = document.getElementById('options');
    const backBtn = document.getElementById('backQuestion');
    const nextBtn = document.getElementById('nextQuestion');
    const progressPath = document.querySelector('.progress-line path');

    if (currentQuestion < questions.length) {
        questionDiv.innerHTML = `<h3>${questions[currentQuestion].question}</h3>`;
        optionsDiv.innerHTML = questions[currentQuestion].options.map(opt => `
            <label><input type="radio" name="answer" value="${opt}" required> ${opt}</label>
        `).join('');
        backBtn.style.display = currentQuestion > 0 ? 'inline-block' : 'none';
        nextBtn.textContent = currentQuestion === questions.length - 1 ? 'Submit' : 'Next';
        progressPath.style.strokeDashoffset = 100 - (currentQuestion / questions.length) * 100;
    } else {
        submitSymptoms();
    }
}

async function submitSymptoms() {
    const symptomResults = document.getElementById('symptomResults');
    showLoading(symptomResults);
    try {
        const response = await fetch('/symptom_check', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ answers })
        });
        if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
        const data = await response.json();
        if (data.error) throw new Error(data.error);
        document.getElementById('symptomForm').style.display = 'none';
        symptomResults.innerHTML = `
            <h3>Symptom Checker Results</h3>
            <p>${data.message}</p>
            <p><strong>Recommendation:</strong> ${data.recommendation}</p>
            ${data.top_condition ? `<p><strong>Possible Condition:</strong> ${data.top_condition}</p>` : ''}
        `;
    } catch (error) {
        console.error('Error submitting symptoms:', error);
        showError('symptomResults', `Failed to process symptoms: ${error.message}`);
    }
}

// Text Analysis
async function analyzeText() {
    const text = document.getElementById('textInput').value.trim();
    if (!text) {
        showError('results', 'Please enter some text.');
        return;
    }
    showLoading(document.getElementById('results'));
    const formData = new FormData();
    formData.append('text', text);
    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData
        });
        if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
        const data = await response.json();
        if (data.error) throw new Error(data.error);
        localStorage.setItem('lastAnalysisResult', JSON.stringify(data));
        displayResults(data);
    } catch (error) {
        console.error('Text analysis error:', error);
        showError('results', `Failed to process request: ${error.message}`);
    }
}

// Image Analysis
async function analyzeImage() {
    const fileInput = document.getElementById('imageInput');
    if (!fileInput.files[0]) {
        showError('results', 'Please select an image.');
        return;
    }
    showLoading(document.getElementById('results'));
    const formData = new FormData();
    formData.append('image', fileInput.files[0]);
    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData
        });
        if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
        const data = await response.json();
        if (data.error) throw new Error(data.error);
        localStorage.setItem('lastAnalysisResult', JSON.stringify(data));
        displayResults(data);
    } catch (error) {
        console.error('Image analysis error:', error);
        showError('results', `Failed to process request: ${error.message}`);
    }
}

// Display Analysis Results
function displayResults(data) {
    const resultsDiv = document.getElementById('results');
    if (!data.top_condition || !data.top_score || !data.condition_scores) {
        showError('results', 'Invalid response from server.');
        return;
    }

    const theme = document.documentElement.getAttribute('data-theme');
    let html = `
        <h2 style="color: ${data.colors[data.top_condition] || '#0077b6'}">
            Primary Indicator: ${data.top_condition} (${(data.top_score * 100).toFixed(1)}% confidence)
        </h2>
    `;
    if (data.input_type === 'image' && data.content) {
        html += `<img src="data:image/jpeg;base64,${data.content}" alt="Uploaded image" style="max-width: 300px; margin: 20px 0;">`;
    } else if (data.content) {
        html += `<p style="font-style: italic; margin: 20px 0;">"${data.content}"</p>`;
    }
    if (data.radar_chart) {
        html += `<img src="data:image/png;base64,${data.radar_chart}" alt="Radar chart of condition scores" style="max-width: 400px; margin: 20px 0;">`;
    }
    html += `<div class="chart-container"><canvas id="barChart"></canvas></div>`;
    html += '<div>';
    for (const [condition, score] of Object.entries(data.condition_scores)) {
        html += `
            <div class="condition-box" style="background: ${data.colors[condition] || '#0077b6'}">
                ${condition}<br>${(score * 100).toFixed(1)}%
            </div>
        `;
    }
    html += '</div>';
    const doctorCard = document.querySelector(`.doctor-card[data-condition="${data.top_condition}"]`);
    if (doctorCard) {
        html += `
            <div class="specialist">
                <h3>Recommended Specialist</h3>
                ${doctorCard.innerHTML}
            </div>
        `;
    }
    if (data.remedies && Array.isArray(data.remedies)) {
        html += `
            <div class="remedies">
                <h3>Recommended Resources & Remedies</h3>
                <ul>
                    ${data.remedies.map(remedy => `
                        <li>
                            <a href="${remedy.link}" target="_blank" rel="noopener">${remedy.text}</a>
                            ${remedy.phone ? `<br><span>${remedy.phone}</span>` : ''}
                        </li>
                    `).join('')}
                </ul>
            </div>
        `;
    }

    resultsDiv.innerHTML = html;

    // Render Bar Chart
    const ctx = document.getElementById('barChart').getContext('2d');
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: Object.keys(data.condition_scores),
            datasets: [{
                label: 'Condition Scores (%)',
                data: Object.values(data.condition_scores).map(score => (score * 100).toFixed(1)),
                backgroundColor: Object.keys(data.condition_scores).map(condition => data.colors[condition] || '#0077b6'),
                borderColor: '#90e0ef',
                borderWidth: 1
            }]
        },
        options: {
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    title: { display: true, text: 'Percentage (%)', color: theme === 'dark' ? '#ffffff' : '#000000', font: { size: 14 } },
                    ticks: { color: theme === 'dark' ? '#ffffff' : '#000000', font: { size: 12 } },
                    grid: { color: theme === 'dark' ? '#444444' : '#cccccc' }
                },
                x: {
                    ticks: { color: theme === 'dark' ? '#ffffff' : '#000000', maxRotation: 45, minRotation: 45, font: { size: 12 } },
                    grid: { display: false }
                }
            },
            plugins: {
                legend: { labels: { color: theme === 'dark' ? '#ffffff' : '#000000', font: { size: 14 } } },
                title: { display: true, text: 'Condition Probability Distribution', color: theme === 'dark' ? '#ffffff' : '#000000', font: { size: 18 } }
            },
            responsive: true,
            maintainAspectRatio: false,
            layout: { padding: { bottom: 20 } }
        }
    });
}

// Utility Functions
function showLoading(target) {
    target.innerHTML = '<div class="loading" role="status">Analyzing...</div>';
}

function showError(targetId, message) {
    const target = document.getElementById(targetId);
    target.innerHTML = `
        <div style="color: var(--accent-light); text-align: center; padding: 20px;" role="alert">
            <strong>Error:</strong> ${message}
        </div>
    `;
}

// Initialize Event Listeners
document.addEventListener('DOMContentLoaded', () => {
    initializeTheme();
    handleNavbarToggle();
    handleScrollAnimations();
    initializeMoodTracker();
    initializeSymptomChecker();
    const analyzeTextBtn = document.getElementById('analyzeTextBtn');
    const analyzeImageBtn = document.getElementById('analyzeImageBtn');
    if (analyzeTextBtn) analyzeTextBtn.addEventListener('click', analyzeText);
    if (analyzeImageBtn) analyzeImageBtn.addEventListener('click', analyzeImage);
});