/* 
   AURA Discipline OS - Master JavaScript Application Engine
   Integrates REST APIs, Web Speech Alexa Voice Engine, Pomodoro Timers,
   Dynamic UI Renderers & Interactive Trackers.
*/

document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

let state = {
    activeView: 'dashboard',
    alexaVoiceEnabled: true,
    speechSynth: window.speechSynthesis,
    pomodoroInterval: null,
    pomodoroSeconds: 25 * 60,
    pomodoroRunning: false
};

function initApp() {
    lucide.createIcons();
    initNavigation();
    startClock();
    checkCurrentUser();
    loadDashboard();
    pollVoiceNotifications();

    setInterval(pollVoiceNotifications, 10000);
}

async function checkCurrentUser() {
    try {
        const res = await fetch('/api/auth/me');
        const user = await res.json();
        if (user && user.name) {
            if (document.getElementById('profile-name')) document.getElementById('profile-name').innerText = user.name;
            if (document.getElementById('sidebar-avatar')) document.getElementById('sidebar-avatar').innerText = user.name.charAt(0).toUpperCase();
            if (document.getElementById('profile-level')) document.getElementById('profile-level').innerText = `@${user.username || 'user'}`;
        }
    } catch (e) {
        console.error("Auth check error:", e);
    }
}


// ---------------- 1. NAVIGATION & VIEWS ----------------

function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const targetView = item.getAttribute('data-view');
            switchView(targetView);
        });
    });

    // SHA Voice toggle button
    const shaBtn = document.getElementById('alexa-toggle-btn');
    if (shaBtn) {
        shaBtn.addEventListener('click', () => {
            toggleShaVoiceMode();
        });
    }

}

function switchView(viewName) {
    state.activeView = viewName;

    // Nav active state
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.getAttribute('data-view') === viewName);
    });

    // View content visibility
    document.querySelectorAll('.view-content').forEach(view => {
        view.classList.toggle('active', view.id === `view-${viewName}`);
    });

    // Update Title
    const titles = {
        dashboard: "Personal Dashboard",
        scheduler: "Smart Daily Scheduler & Calendar",
        goals: "Goal Management Pyramid",
        habits: "Habit Tracker & Matrix",
        workout: "Workout Planner & Yoga Studio",
        diet: "Diet Planner & Hydration Log",
        sleep: "Sleep & Wind-Down Planner",
        avoidance: "Avoidance & Digital Detox Shield",
        focus: "Deep Work Pomodoro Studio",
        mind: "Mood Tracking & Daily Journal",
        finance: "Financial Discipline",
        coach: "AI Personal Life Coach"
    };

    document.getElementById('page-title').innerText = titles[viewName] || "Discipline OS";

    // Load View Data
    if (viewName === 'dashboard') loadDashboard();
    else if (viewName === 'scheduler') loadScheduler();
    else if (viewName === 'goals') loadGoals();
    else if (viewName === 'habits') loadHabits();
    else if (viewName === 'workout') loadWorkout();
    else if (viewName === 'diet') loadDiet();
    else if (viewName === 'sleep') loadSleep();
    else if (viewName === 'avoidance') loadAvoidance();
    else if (viewName === 'focus') loadFocus();
    else if (viewName === 'mind') loadMind();
    else if (viewName === 'finance') loadFinance();
    else if (viewName === 'coach') loadCoach();
}

function startClock() {
    function update() {
        const now = new Date();
        document.getElementById('live-clock').innerText = now.toLocaleTimeString();
        document.getElementById('live-date').innerText = now.toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric', year: 'numeric' });
    }
    update();
    setInterval(update, 1000);
}

// ---------------- 2. SHA FEMALE AI VOICE AGENT (2-WAY VOICE ENGINE) ----------------

let shaRecognition = null;
let isShaListening = false;

function speakShaText(text) {
    if (!state.alexaVoiceEnabled || !('speechSynthesis' in window)) return;

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.15; // Natural pleasant female tone

    const voices = window.speechSynthesis.getVoices();
    // Prioritize female voices (Zira, Google US English Female, Samantha, Victoria, Karen, Jenny, etc.)
    const femaleVoice = voices.find(v => 
        v.name.includes('Zira') || 
        v.name.includes('Female') || 
        v.name.includes('Samantha') || 
        v.name.includes('Victoria') || 
        v.name.includes('Karen') || 
        v.name.includes('Jenny') || 
        (v.lang.includes('en') && v.name.toLowerCase().includes('female'))
    ) || voices.find(v => v.lang.includes('en'));

    if (femaleVoice) utterance.voice = femaleVoice;

    window.speechSynthesis.speak(utterance);
}

function initShaVoiceRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        console.warn("Speech Recognition API not supported in this browser.");
        return;
    }

    shaRecognition = new SpeechRecognition();
    shaRecognition.continuous = true;
    shaRecognition.interimResults = false;
    shaRecognition.lang = 'en-US';

    shaRecognition.onstart = () => {
        isShaListening = true;
        updateShaUIStatus(true, "🎙️ SHA is Listening... Say 'SHA, log 500ml water' or 'SHA, what is my score?'");
    };

    shaRecognition.onerror = (event) => {
        console.error("SHA Voice Error:", event.error);
        if (event.error === 'not-allowed') {
            updateShaUIStatus(false, "⚠️ Microphone access denied. Click button to retry.");
        }
    };

    shaRecognition.onend = () => {
        // Auto-restart if voice mode is enabled
        if (state.alexaVoiceEnabled && isShaListening) {
            try { shaRecognition.start(); } catch(e) {}
        } else {
            isShaListening = false;
            updateShaUIStatus(false, "");
        }
    };

    shaRecognition.onresult = (event) => {
        const lastResultIndex = event.results.length - 1;
        const transcript = event.results[lastResultIndex][0].transcript.trim().toLowerCase();
        console.log("[SHA Voice Input]:", transcript);

        // Check for wake word "SHA", "HEY SHA", "HI SHA"
        if (transcript.includes('sha') || transcript.includes('shah') || transcript.includes('shaw')) {
            handleShaVoiceCommand(transcript);
        }
    };
}

function toggleShaVoiceMode() {
    state.alexaVoiceEnabled = !state.alexaVoiceEnabled;
    const btn = document.getElementById('alexa-toggle-btn');

    if (state.alexaVoiceEnabled) {
        btn.classList.add('listening');
        speakShaText("Hi! I'm Sha, your AI personal discipline assistant. How can I help you today?");
        if (shaRecognition) {
            try { shaRecognition.start(); } catch(e) {}
        } else {
            initShaVoiceRecognition();
            try { shaRecognition.start(); } catch(e) {}
        }
    } else {
        btn.classList.remove('listening');
        if (shaRecognition) {
            try { shaRecognition.stop(); } catch(e) {}
        }
        isShaListening = false;
        speakShaText("Sha voice assistant paused.");
        updateShaUIStatus(false, "");
    }
}

function updateShaUIStatus(active, text) {
    const statusBar = document.getElementById('sha-voice-status-bar');
    const statusText = document.getElementById('sha-status-text');
    if (statusBar && statusText) {
        statusBar.style.display = active ? 'flex' : 'none';
        statusText.innerText = text;
    }
}

async function handleShaVoiceCommand(commandText) {
    const statusText = document.getElementById('sha-status-text');
    if (statusText) statusText.innerText = `🗣️ Heard: "${commandText}"`;

    // 1. SCORE & LIFE TREE STATS
    if (commandText.includes('score') || commandText.includes('how am i doing') || commandText.includes('tree') || commandText.includes('status')) {
        try {
            const res = await fetch('/api/dashboard');
            const data = await res.json();
            const reply = `Your current discipline score is ${data.discipline_score} percent, and your Life Tree health is at ${data.life_tree.health_pct} percent.`;
            speakShaText(reply);
        } catch (e) {
            speakShaText("You are doing great! Keep building your consistency.");
        }
    }
    // 2. LOG WATER INTAKE
    else if (commandText.includes('water') || commandText.includes('drink')) {
        let amount = 500;
        if (commandText.includes('250')) amount = 250;
        if (commandText.includes('750')) amount = 750;
        if (commandText.includes('1000') || commandText.includes('liter') || commandText.includes('litre')) amount = 1000;

        await addWater(amount);
        speakShaText(`Logged ${amount} milliliters of water for you. Stay hydrated!`);
    }
    // 3. AUTO PLAN DAY
    else if (commandText.includes('plan') || commandText.includes('schedule') || commandText.includes('timetable')) {
        await autoGenerateSchedule();
        speakShaText("I have auto-planned your daily schedule with time-blocked sessions.");
    }
    // 4. FOCUS / POMODORO TIMER
    else if (commandText.includes('focus') || commandText.includes('pomodoro') || commandText.includes('timer')) {
        switchView('focus');
        togglePomodoroTimer();
        speakShaText("Starting your 25 minute deep work Pomodoro session. Stay focused!");
    }
    // 5. SAVE TODAY'S PROGRESS
    else if (commandText.includes('save') || commandText.includes('progress')) {
        await saveTreeProgress();
    }
    // 6. LOG WORKOUT
    else if (commandText.includes('workout') || commandText.includes('exercise')) {
        await logWorkoutSession();
        speakShaText("Awesome workout logged! You earned 50 XP.");
    }
    // 7. NAVIGATION COMMANDS
    else if (commandText.includes('open') || commandText.includes('show') || commandText.includes('go to')) {
        if (commandText.includes('habit')) { switchView('habits'); speakShaText("Opening your Habit Tracker."); }
        else if (commandText.includes('goal')) { switchView('goals'); speakShaText("Opening your Goal Pyramid."); }
        else if (commandText.includes('diet') || commandText.includes('food')) { switchView('diet'); speakShaText("Opening your Diet and Nutrition Hub."); }
        else if (commandText.includes('sleep')) { switchView('sleep'); speakShaText("Opening your Sleep Planner."); }
        else if (commandText.includes('coach')) { switchView('coach'); speakShaText("Opening your AI Life Coach."); }
        else if (commandText.includes('avoidance') || commandText.includes('detox')) { switchView('avoidance'); speakShaText("Opening Avoidance and Digital Detox Shield."); }
        else { switchView('dashboard'); speakShaText("Opening your Dashboard."); }
    }
    // 8. DEFAULT FRIENDLY RESPONSE
    else {
        speakShaText("I am listening! You can ask me to check your score, log water, start focus timer, or auto plan your day.");
    }
}

async function pollVoiceNotifications() {
    try {
        const res = await fetch('/api/voice/unread');
        const msgs = await res.json();
        if (msgs && msgs.length > 0) {
            msgs.forEach(m => {
                speakShaText(m.message);
                showToastNotification(m.message);
            });
        }
    } catch (e) {
        console.error("Voice poll error:", e);
    }
}

function showToastNotification(message) {
    const container = document.getElementById('alerts-container');
    const alertBox = document.createElement('div');
    alertBox.className = 'card';
    alertBox.style.background = 'linear-gradient(135deg, rgba(244,63,94,0.2), rgba(139,92,246,0.2))';
    alertBox.style.border = '1px solid var(--accent-rose)';
    alertBox.style.padding = '12px 18px';
    alertBox.style.marginBottom = '16px';
    alertBox.style.display = 'flex';
    alertBox.style.alignItems = 'center';
    alertBox.style.gap = '12px';

    alertBox.innerHTML = `
        <i data-lucide="volume-2" style="color: var(--accent-rose);"></i>
        <div style="flex:1;">
            <strong style="display:block; font-size:12px; color:var(--accent-rose);">SHA AI ASSISTANT</strong>
            <span style="font-size:13px;">${message}</span>
        </div>
        <button onclick="this.parentElement.remove()" style="background:transparent; border:none; color:var(--text-muted); cursor:pointer;">✕</button>
    `;

    container.appendChild(alertBox);
    lucide.createIcons();
    setTimeout(() => { if (alertBox.parentElement) alertBox.remove(); }, 8000);
}


// ---------------- 3. DASHBOARD & LIFE TREE MODULE ----------------

async function loadDashboard() {
    try {
        const res = await fetch('/api/dashboard');
        const data = await res.json();

        // Render My Life Tree Hero Component
        if (data.life_tree) {
            renderLifeTree(data.life_tree);
        }

        // Render Graphical Analytics & Performance Studio Charts
        loadAnalyticsCharts();


        document.getElementById('dash-water-val').innerText = `${(data.water.logged_ml / 1000).toFixed(1)} / ${(data.water.target_ml / 1000).toFixed(1)} L`;

        document.getElementById('dash-water-bar').style.width = `${data.water.percentage}%`;
        document.getElementById('dash-workout-val').innerText = data.workout_completed ? "Completed ✓" : "Pending ⏳";
        document.getElementById('dash-sleep-val').innerText = `${data.sleep_hours}h REST`;
        document.getElementById('dash-streak-val').innerText = `${data.streak_days} Days 🔥`;
        document.getElementById('dash-habit-pct').innerText = `${data.habit_completion_pct}% Done`;

        // Render Timeline
        const timelineList = document.getElementById('dash-timeline-list');
        timelineList.innerHTML = '';
        data.tasks.forEach(t => {
            const item = document.createElement('div');
            item.className = `timeline-item ${t.status === 'Completed' ? 'completed' : ''}`;
            item.innerHTML = `
                <div class="timeline-left">
                    <input type="checkbox" ${t.status === 'Completed' ? 'checked' : ''} onchange="toggleTask(${t.id})">
                    <span class="task-time">${t.start_time || '09:00'}</span>
                    <div>
                        <div class="task-title">${t.title}</div>
                        <div class="task-notes">${t.notes || ''}</div>
                    </div>
                </div>
                <span class="badge ${t.priority === 'High' ? 'badge-accent' : 'badge-info'}">${t.category}</span>
            `;
            timelineList.appendChild(item);
        });

        // Score Breakdown
        const breakdownList = document.getElementById('dash-breakdown-list');
        breakdownList.innerHTML = '';
        const bd = data.score_breakdown;
        Object.keys(bd).forEach(k => {
            const row = document.createElement('div');
            row.style.display = 'flex';
            row.style.justifyContent = 'space-between';
            row.style.padding = '6px 0';
            row.style.fontSize = '13px';
            row.innerHTML = `<span style="text-transform:capitalize;">${k}</span><strong>${bd[k]}%</strong>`;
            breakdownList.appendChild(row);
        });

    } catch (e) {
        console.error("Dashboard error:", e);
    }
}

// ---------------- 📊 GRAPHICAL ANALYTICS & CHARTS RENDERER ----------------
let chartsCache = {};

async function loadAnalyticsCharts() {
    try {
        const res = await fetch('/api/analytics');
        const data = await res.json();

        // 1. CHART 1: 7-DAY DISCIPLINE & TASK TREND (Line Chart)
        const ctx1 = document.getElementById('chart-discipline-trend');
        if (ctx1) {
            if (chartsCache['trend']) chartsCache['trend'].destroy();
            chartsCache['trend'] = new Chart(ctx1, {
                type: 'line',
                data: {
                    labels: data.days,
                    datasets: [
                        {
                            label: 'Discipline Score (%)',
                            data: data.scores_trend,
                            borderColor: '#10B981',
                            backgroundColor: 'rgba(16, 185, 129, 0.15)',
                            fill: true,
                            tension: 0.4,
                            borderWidth: 3
                        },
                        {
                            label: 'Task Completion Rate (%)',
                            data: data.tasks_completion_trend,
                            borderColor: '#06B6D4',
                            borderDash: [5, 5],
                            tension: 0.4,
                            borderWidth: 2
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: { min: 0, max: 100, grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#9CA3AF' } },
                        x: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#9CA3AF' } }
                    },
                    plugins: { legend: { labels: { color: '#F9FAFB' } } }
                }
            });
        }

        // 2. CHART 2: LIFE TREE 6 MINERAL PILLARS (Radar Chart)
        const ctx2 = document.getElementById('chart-minerals-radar');
        if (ctx2) {
            if (chartsCache['radar']) chartsCache['radar'].destroy();
            chartsCache['radar'] = new Chart(ctx2, {
                type: 'radar',
                data: {
                    labels: Object.keys(data.minerals),
                    datasets: [{
                        label: 'Mineral Strength (%)',
                        data: Object.values(data.minerals),
                        borderColor: '#8B5CF6',
                        backgroundColor: 'rgba(139, 92, 246, 0.25)',
                        borderWidth: 2,
                        pointBackgroundColor: '#8B5CF6'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        r: {
                            angleLines: { color: 'rgba(255,255,255,0.1)' },
                            grid: { color: 'rgba(255,255,255,0.1)' },
                            pointLabels: { color: '#F9FAFB', font: { size: 11 } },
                            ticks: { display: false }
                        }
                    },
                    plugins: { legend: { display: false } }
                }
            });
        }

        // 3. CHART 3: TRI-STATE ACHIEVEMENTS BREAKDOWN (Bar Chart)
        const ctx3 = document.getElementById('chart-achievements-bar');
        if (ctx3) {
            if (chartsCache['achievements']) chartsCache['achievements'].destroy();
            chartsCache['achievements'] = new Chart(ctx3, {
                type: 'bar',
                data: {
                    labels: ['Achieved ✅', 'Partial 🟡', 'Missed ❌'],
                    datasets: [{
                        data: [
                            data.achievements_distribution.achieved,
                            data.achievements_distribution.partial,
                            data.achievements_distribution.missed
                        ],
                        backgroundColor: ['#10B981', '#F59E0B', '#F43F5E'],
                        borderRadius: 8
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#9CA3AF', precision: 0 } },
                        x: { grid: { display: false }, ticks: { color: '#F9FAFB' } }
                    },
                    plugins: { legend: { display: false } }
                }
            });
        }

        // 4. CHART 4: DISCIPLINE PILLARS WEIGHT DISTRIBUTION (Doughnut Chart)
        const ctx4 = document.getElementById('chart-pillars-doughnut');
        if (ctx4) {
            if (chartsCache['doughnut']) chartsCache['doughnut'].destroy();
            const keys = Object.keys(data.score_breakdown);
            const vals = Object.values(data.score_breakdown);

            chartsCache['doughnut'] = new Chart(ctx4, {
                type: 'doughnut',
                data: {
                    labels: keys,
                    datasets: [{
                        data: vals,
                        backgroundColor: ['#10B981', '#06B6D4', '#8B5CF6', '#F59E0B', '#3B82F6'],
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'right', labels: { color: '#F9FAFB', font: { size: 10 } } }
                    }
                }
            });
        }

    } catch (e) {
        console.error("Error loading analytics charts:", e);
    }
}

function renderLifeTree(tree) {

    document.getElementById('tree-type-badge').innerText = tree.tree_name;
    document.getElementById('tree-streak-badge').innerText = `🔥 ${tree.streak_multiplier}× Streak Boost (${tree.streak_days} Days)`;
    document.getElementById('tree-stage-name').innerText = tree.stage;
    document.getElementById('tree-health-val').innerText = `${tree.health_pct}%`;
    document.getElementById('tree-water-val').innerText = `${tree.water_earned} / ${tree.water_target}`;

    // Render SVG visual tree according to growth stage
    const svgBox = document.getElementById('tree-svg-container');
    let svgContent = '';

    const lvl = tree.stage_level || 4;
    if (lvl === 1) { // Seed
        svgContent = `
            <svg class="tree-svg" viewBox="0 0 100 100" width="140">
                <path d="M 20 80 Q 50 70 80 80 L 80 90 L 20 90 Z" fill="#4B5563"/>
                <ellipse cx="50" cy="78" rx="8" ry="4" fill="#9CA3AF"/>
                <path d="M 50 76 Q 52 68 55 64 Q 57 66 54 70" fill="none" stroke="#10B981" stroke-width="3"/>
                <circle cx="56" cy="63" r="3" fill="#34D399"/>
            </svg>
        `;
    } else if (lvl === 2) { // Sprout
        svgContent = `
            <svg class="tree-svg" viewBox="0 0 100 100" width="140">
                <path d="M 20 82 Q 50 74 80 82" fill="none" stroke="#4B5563" stroke-width="4"/>
                <path d="M 50 80 Q 50 60 48 50" fill="none" stroke="#059669" stroke-width="4"/>
                <path d="M 48 50 Q 35 40 30 52 Q 42 55 48 50 Z" fill="#10B981"/>
                <path d="M 48 50 Q 60 38 65 50 Q 55 54 48 50 Z" fill="#34D399"/>
            </svg>
        `;
    } else if (lvl === 3) { // Young Plant
        svgContent = `
            <svg class="tree-svg" viewBox="0 0 100 100" width="150">
                <path d="M 15 85 Q 50 78 85 85" fill="none" stroke="#4B5563" stroke-width="5"/>
                <path d="M 50 82 Q 50 45 46 30" fill="none" stroke="#047857" stroke-width="5"/>
                <path d="M 48 60 Q 30 50 25 62 Q 40 65 48 60 Z" fill="#10B981"/>
                <path d="M 49 50 Q 68 40 72 54 Q 58 58 49 50 Z" fill="#059669"/>
                <path d="M 46 30 Q 30 18 22 30 Q 38 34 46 30 Z" fill="#34D399"/>
                <path d="M 46 30 Q 62 16 70 28 Q 56 32 46 30 Z" fill="#10B981"/>
            </svg>
        `;
    } else if (lvl === 4) { // Growing Tree
        svgContent = `
            <svg class="tree-svg" viewBox="0 0 100 100" width="160">
                <path d="M 10 90 Q 50 84 90 90" fill="none" stroke="#374151" stroke-width="6"/>
                <path d="M 47 88 Q 52 50 44 35 L 56 35 Q 48 50 53 88 Z" fill="#78350F"/>
                <circle cx="50" cy="35" r="28" fill="#10B981" opacity="0.9"/>
                <circle cx="36" cy="40" r="20" fill="#059669"/>
                <circle cx="64" cy="40" r="20" fill="#34D399"/>
                <circle cx="50" cy="22" r="18" fill="#6EE7B7"/>
            </svg>
        `;
    } else { // Healthy / Legendary Tree
        svgContent = `
            <svg class="tree-svg" viewBox="0 0 100 100" width="175">
                <filter id="glow"><feGaussianBlur stdDeviation="3" result="coloredBlur"/><feMerge><feMergeNode in="coloredBlur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
                <path d="M 44 90 Q 52 48 42 28 L 58 28 Q 48 48 56 90 Z" fill="#92400E"/>
                <path d="M 44 85 Q 25 90 15 94" fill="none" stroke="#92400E" stroke-width="3"/>
                <path d="M 56 85 Q 75 90 85 94" fill="none" stroke="#92400E" stroke-width="3"/>
                <circle cx="50" cy="32" r="34" fill="#059669" filter="url(#glow)"/>
                <circle cx="30" cy="38" r="24" fill="#10B981"/>
                <circle cx="70" cy="38" r="24" fill="#34D399"/>
                <circle cx="50" cy="16" r="22" fill="#A7F3D0"/>
                <circle cx="38" cy="24" r="5" fill="#F43F5E"/>
                <circle cx="62" cy="28" r="5" fill="#F43F5E"/>
                <circle cx="48" cy="42" r="5" fill="#FBBF24"/>
            </svg>
        `;
    }

    svgBox.innerHTML = svgContent;

    // Render 7 Minerals Breakdown Pills
    const mineralsGrid = document.getElementById('minerals-grid-container');
    mineralsGrid.innerHTML = '';
    const mins = tree.minerals || {};
    const mineralIcons = {
        strength: '🪨',
        learning: '🌿',
        energy: '☀️',
        vitality: '❤️',
        mind: '🧠',
        discipline: '🌱'
    };

    Object.keys(mins).forEach(k => {
        const pill = document.createElement('div');
        pill.className = 'mineral-pill';
        pill.innerHTML = `
            <span>${mineralIcons[k] || '✨'} ${k.toUpperCase()}</span>
            <strong>${mins[k]}%</strong>
        `;
        mineralsGrid.appendChild(pill);
    });

    // Render Daily Achievement Checklist
    renderAchievementChecklist(tree.achievements || []);
}

function renderAchievementChecklist(achievements) {
    const container = document.getElementById('achievement-list-container');
    container.innerHTML = '';

    let completedCount = 0;

    achievements.forEach(a => {
        if (a.status === 'full') completedCount++;

        const item = document.createElement('div');
        item.className = 'achievement-item';
        item.innerHTML = `
            <div>
                <span class="achievement-title">${a.title}</span>
                <div class="achievement-rewards">💧 +${a.water_reward} Water | 🪨 +${a.mineral_reward} ${a.mineral}</div>
            </div>
            <div class="tristate-controls">
                <button class="tristate-btn ${a.status === 'none' ? 'active none' : ''}" onclick="toggleAchievementStatus(${a.id}, 'none')">❌</button>
                <button class="tristate-btn ${a.status === 'partial' ? 'active partial' : ''}" onclick="toggleAchievementStatus(${a.id}, 'partial')">🟡</button>
                <button class="tristate-btn ${a.status === 'full' ? 'active full' : ''}" onclick="toggleAchievementStatus(${a.id}, 'full')">✅</button>
            </div>
        `;
        container.appendChild(item);
    });

    document.getElementById('checklist-progress-text').innerText = `${completedCount} / ${achievements.length} Completed`;
}

async function toggleAchievementStatus(achievementId, status) {
    try {
        const res = await fetch('/api/tree/achievement/toggle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ achievement_id: achievementId, status: status })
        });
        const data = await res.json();
        renderLifeTree(data.tree);
    } catch (e) {
        console.error(e);
    }
}

async function saveTreeProgress() {
    try {
        const res = await fetch('/api/tree/save-progress', { method: 'POST' });
        const data = await res.json();
        renderLifeTree(data.tree);
        speakAlexaText(`Your daily progress has been saved. Your Life Tree health is at ${data.tree.health_pct}%.`);
        alert(`🌱 Progress Saved! Water earned: ${data.tree.water_earned}. Tree Health: ${data.tree.health_pct}%`);
    } catch (e) {
        console.error(e);
    }
}


async function autoGenerateSchedule() {
    try {
        const res = await fetch('/api/schedule/auto-generate', { method: 'POST' });
        const data = await res.json();
        speakAlexaText("Your daily time-blocked schedule has been generated successfully.");
        loadDashboard();
        if (state.activeView === 'scheduler') loadScheduler();
    } catch (e) {
        console.error(e);
    }
}

async function toggleTask(taskId) {
    try {
        await fetch(`/api/schedule/${taskId}/toggle`, { method: 'POST' });
        loadDashboard();
        if (state.activeView === 'scheduler') loadScheduler();
    } catch (e) {
        console.error(e);
    }
}

// ---------------- 4. SCHEDULER MODULE ----------------

async function loadScheduler() {
    try {
        const res = await fetch('/api/schedule');
        const tasks = await res.json();

        const tbody = document.getElementById('scheduler-table-body');
        tbody.innerHTML = '';
        tasks.forEach(t => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><input type="checkbox" ${t.status === 'Completed' ? 'checked' : ''} onchange="toggleTask(${t.id})"></td>
                <td><strong>${t.start_time} - ${t.end_time}</strong></td>
                <td>${t.title}</td>
                <td><span class="badge badge-info">${t.category}</span></td>
                <td><span class="badge ${t.priority === 'High' ? 'badge-accent' : 'badge-success'}">${t.priority}</span></td>
                <td>${t.location || 'Home'}</td>
                <td>
                    <button class="btn btn-sm btn-outline" onclick="postponeTask(${t.id})">Postpone</button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error(e);
    }
}

async function postponeTask(id) {
    await fetch(`/api/schedule/${id}/postpone`, { method: 'POST' });
    loadScheduler();
}

// ---------------- 5. GOALS MODULE ----------------

async function loadGoals() {
    try {
        const res = await fetch('/api/goals');
        const goals = await res.json();
        const container = document.getElementById('goals-container');
        container.innerHTML = '';

        goals.forEach(g => {
            const pct = Math.min(100, Math.round((g.current_value / (g.target_value || 1)) * 100));
            const card = document.createElement('div');
            card.className = 'card';
            card.innerHTML = `
                <div class="card-header">
                    <div>
                        <span class="badge badge-accent">${g.timeframe} GOAL</span>
                        <h3 style="margin-top:4px;">${g.title}</h3>
                    </div>
                    <span class="badge badge-success">${pct}%</span>
                </div>
                <p style="font-size:13px; color:var(--text-muted);">Target: ${g.target_value} ${g.unit} | Current: ${g.current_value} ${g.unit}</p>
                <div class="progress-bar-bg" style="margin-top:12px;"><div class="progress-fill water" style="width: ${pct}%;"></div></div>
            `;
            container.appendChild(card);
        });
    } catch (e) {
        console.error(e);
    }
}

// ---------------- 6. HABITS MODULE ----------------

async function loadHabits() {
    try {
        const res = await fetch('/api/habits');
        const habits = await res.json();
        const container = document.getElementById('habits-container');
        container.innerHTML = '';

        habits.forEach(h => {
            const card = document.createElement('div');
            card.className = 'card';
            card.style.display = 'flex';
            card.style.alignItems = 'center';
            card.style.justifyContent = 'space-between';
            card.innerHTML = `
                <div style="display:flex; align-items:center; gap:14px;">
                    <span style="font-size:28px;">${h.icon || '🔥'}</span>
                    <div>
                        <strong style="display:block; font-size:16px;">${h.title}</strong>
                        <span style="font-size:12px; color:var(--text-muted);">${h.category} | Streak: ${h.current_streak} days</span>
                    </div>
                </div>
                <button class="btn ${h.completed_today ? 'btn-success' : 'btn-outline'}" onclick="checkinHabit(${h.id})">
                    ${h.completed_today ? '✓ Done Today' : 'Mark Done'}
                </button>
            `;
            container.appendChild(card);
        });
    } catch (e) {
        console.error(e);
    }
}

async function checkinHabit(id) {
    await fetch(`/api/habits/${id}/checkin`, { method: 'POST' });
    loadHabits();
}

// ---------------- 7. WORKOUT MODULE ----------------

async function loadWorkout() {
    try {
        const res = await fetch('/api/workout');
        const data = await res.json();

        document.getElementById('workout-plan-title').innerText = data.plan.title;
        const exContainer = document.getElementById('exercise-list-container');
        exContainer.innerHTML = '';

        data.exercises.forEach(ex => {
            const div = document.createElement('div');
            div.style.padding = '14px 0';
            div.style.borderBottom = '1px solid var(--border-color)';
            div.innerHTML = `
                <div style="display:flex; justify-between; align-items:center;">
                    <strong style="font-size:15px; color:var(--primary-cyan);">${ex.name}</strong>
                    <span class="badge badge-info">${ex.target_muscle}</span>
                </div>
                <p style="font-size:13px; margin-top:4px;">${ex.sets} Sets × ${ex.reps} Reps @ ${ex.weight_kg} kg | Rest: ${ex.rest_sec}s</p>
                <p style="font-size:12px; color:var(--text-muted); margin-top:2px;">${ex.instructions || ''}</p>
            `;
            exContainer.appendChild(div);
        });

        const yogaContainer = document.getElementById('yoga-list-container');
        yogaContainer.innerHTML = '';
        data.yoga_routines.forEach(y => {
            const div = document.createElement('div');
            div.style.padding = '10px 0';
            div.style.borderBottom = '1px solid var(--border-color)';
            div.innerHTML = `
                <strong>${y.name}</strong> (${y.duration_min} min)
                <p style="font-size:12px; color:var(--text-muted);">${y.benefits}</p>
            `;
            yogaContainer.appendChild(div);
        });
    } catch (e) {
        console.error(e);
    }
}

async function logWorkoutSession() {
    await fetch('/api/workout/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ workout_title: "Chest & Triceps Power", duration_min: 45, calories_burned: 380 })
    });
    speakAlexaText("Great work! Your workout session has been logged. You gained 50 XP!");
    loadDashboard();
}

// ---------------- 8. DIET & WATER MODULE ----------------

async function loadDiet() {
    try {
        const res = await fetch('/api/nutrition');
        const data = await res.json();

        document.getElementById('diet-water-text').innerText = `${(data.water_logged_ml / 1000).toFixed(1)} / ${(data.water_target_ml / 1000).toFixed(1)} L`;
        const pct = Math.min(100, Math.round((data.water_logged_ml / data.water_target_ml) * 100));
        document.getElementById('diet-water-pct').innerText = `${pct}%`;
        document.getElementById('water-fill-level').style.height = `${pct}%`;

        document.getElementById('macro-cals').innerText = data.totals.calories;
        document.getElementById('macro-protein').innerText = `${data.totals.protein_g}g`;
        document.getElementById('macro-carbs').innerText = `${data.totals.carbs_g}g`;
        document.getElementById('macro-fat').innerText = `${data.totals.fat_g}g`;
    } catch (e) {
        console.error(e);
    }
}

async function addWater(amount) {
    await fetch('/api/nutrition/water', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ amount_ml: amount })
    });
    speakAlexaText(`Logged ${amount} milliliters of water.`);
    loadDiet();
    loadDashboard();
}

async function generateSmartMealPlanUI() {
    const res = await fetch('/api/nutrition/smart-meal-plan');
    const plan = await res.json();
    speakAlexaText("7-Day smart nutrition meal plan generated with customized clean macros.");
    alert("7-Day Meal Plan generated successfully! Check Monday: " + plan.Monday.breakfast.name);
}

// ---------------- 9. SLEEP MODULE ----------------

async function loadSleep() {
    try {
        const res = await fetch('/api/sleep');
        const data = await res.json();

        const container = document.getElementById('winddown-items-container');
        container.innerHTML = '';
        data.wind_down_checklist.forEach(item => {
            const div = document.createElement('div');
            div.style.display = 'flex';
            div.style.alignItems = 'center';
            div.style.gap = '12px';
            div.style.padding = '10px 0';
            div.innerHTML = `
                <input type="checkbox" ${item.done ? 'checked' : ''}>
                <span><strong>${item.time}</strong> - ${item.step}</span>
            `;
            container.appendChild(div);
        });
    } catch (e) {
        console.error(e);
    }
}

// ---------------- 10. AVOIDANCE MODULE ----------------

async function loadAvoidance() {
    try {
        const res = await fetch('/api/avoidance');
        const data = await res.json();

        const container = document.getElementById('detox-limits-container');
        container.innerHTML = '';
        data.detox_limits.forEach(d => {
            const pct = Math.min(100, Math.round((d.used_minutes / d.limit_minutes) * 100));
            const div = document.createElement('div');
            div.style.padding = '12px 0';
            div.style.borderBottom = '1px solid var(--border-color)';
            div.innerHTML = `
                <div style="display:flex; justify-content:space-between;">
                    <strong>${d.app_name}</strong>
                    <span style="color:${pct > 100 ? 'var(--accent-rose)' : 'var(--text-muted)'}">${d.used_minutes} / ${d.limit_minutes} min</span>
                </div>
                <div class="progress-bar-bg" style="margin-top:6px;"><div class="progress-fill ${pct > 100 ? 'water' : 'water'}" style="width: ${pct}%; background:${pct > 100 ? 'var(--accent-rose)' : 'var(--primary-cyan)'};"></div></div>
            `;
            container.appendChild(div);
        });
    } catch (e) {
        console.error(e);
    }
}

async function checkImpulsePurchase() {
    const name = document.getElementById('imp-name').value;
    const price = parseFloat(document.getElementById('imp-price').value) || 0;
    const needed = document.getElementById('imp-needed').checked;
    const budgeted = document.getElementById('imp-budgeted').checked;
    const urgent = document.getElementById('imp-urgent').checked;

    if (!name || price <= 0) {
        alert("Please enter item name and price.");
        return;
    }

    const res = await fetch('/api/avoidance/impulse-check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ item_name: name, price: price, is_needed: needed, is_budgeted: budgeted, is_urgent: urgent })
    });
    const result = await res.json();

    const box = document.getElementById('impulse-result');
    box.style.display = 'block';
    box.style.marginTop = '16px';
    box.style.padding = '16px';
    box.style.borderRadius = 'var(--radius-md)';
    box.style.background = result.financial_score >= 80 ? 'rgba(16,185,129,0.15)' : 'rgba(244,63,94,0.15)';
    box.style.border = `1px solid ${result.financial_score >= 80 ? 'var(--accent-emerald)' : 'var(--accent-rose)'}`;

    box.innerHTML = `
        <strong style="font-size:16px; display:block;">${result.decision}</strong>
        <p style="font-size:13px; margin-top:4px;">${result.advice}</p>
    `;

    speakAlexaText(`Impulse evaluation result: ${result.decision}. ${result.advice}`);
}

// ---------------- 11. POMODORO STUDIO ----------------

async function loadFocus() {
    try {
        const res = await fetch('/api/focus');
        const data = await res.json();
        updatePomodoroDisplay();
    } catch (e) {
        console.error(e);
    }
}

function togglePomodoroTimer() {
    const btn = document.getElementById('pomo-start-btn');
    if (!state.pomodoroRunning) {
        state.pomodoroRunning = true;
        btn.innerText = "Pause Session";
        btn.className = "btn btn-lg btn-outline";
        speakAlexaText("Deep work Pomodoro session started. Stay focused!");

        state.pomodoroInterval = setInterval(() => {
            if (state.pomodoroSeconds > 0) {
                state.pomodoroSeconds--;
                updatePomodoroDisplay();
            } else {
                clearInterval(state.pomodoroInterval);
                state.pomodoroRunning = false;
                btn.innerText = "Start Focus Session";
                speakAlexaText("Pomodoro session completed! Excellent focus. Take a 5 minute break.");
                alert("Pomodoro Complete! +30 XP");
            }
        }, 1000);
    } else {
        clearInterval(state.pomodoroInterval);
        state.pomodoroRunning = false;
        btn.innerText = "Resume Session";
        btn.className = "btn btn-lg btn-success";
    }
}

function resetPomodoroTimer() {
    clearInterval(state.pomodoroInterval);
    state.pomodoroRunning = false;
    state.pomodoroSeconds = 25 * 60;
    updatePomodoroDisplay();
    document.getElementById('pomo-start-btn').innerText = "Start Focus Session";
}

function updatePomodoroDisplay() {
    const mins = Math.floor(state.pomodoroSeconds / 60);
    const secs = state.pomodoroSeconds % 60;
    document.getElementById('pomodoro-timer').innerText = `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

// ---------------- 12. MIND & JOURNAL MODULE ----------------

async function loadMind() {
    try {
        const res = await fetch('/api/mind');
        const data = await res.json();
        if (data.today_journal) {
            if (document.getElementById('j-well')) document.getElementById('j-well').value = data.today_journal.what_went_well || '';
            if (document.getElementById('j-wrong')) document.getElementById('j-wrong').value = data.today_journal.what_went_wrong || '';
            if (document.getElementById('j-gratitude')) document.getElementById('j-gratitude').value = data.today_journal.gratitude || '';
        }
    } catch (e) {
        console.error(e);
    }
}

let selectedMoodVal = "Good";
function selectMood(mood) {
    selectedMoodVal = mood;
    fetch('/api/mind/mood', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mood: mood, energy_level: 4, stress_level: 2 })
    });
    speakAlexaText(`Logged mood as ${mood}.`);
    alert(`Mood recorded: ${mood}`);
}

async function saveJournalEntry() {
    const well = document.getElementById('j-well').value;
    const wrong = document.getElementById('j-wrong').value;
    const gratitude = document.getElementById('j-gratitude').value;

    await fetch('/api/mind/journal', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            what_went_well: well,
            what_went_wrong: wrong,
            what_learned: "Consistency beats intensity.",
            gratitude: gratitude,
            tomorrow_priority: "Execute core goals early."
        })
    });
    speakAlexaText("Daily reflection journal saved successfully.");
    alert("Journal Entry Saved!");
}

// ---------------- 13. FINANCE MODULE ----------------

async function loadFinance() {
    try {
        const res = await fetch('/api/finance');
        const data = await res.json();

        document.getElementById('fin-budget').innerText = `₹${data.monthly_budget.toLocaleString()}`;
        document.getElementById('fin-expenses').innerText = `₹${data.total_expenses.toLocaleString()}`;
        document.getElementById('fin-remaining').innerText = `₹${data.remaining.toLocaleString()}`;
    } catch (e) {
        console.error(e);
    }
}

// ---------------- 14. AI LIFE COACH MODULE ----------------

async function loadCoach() {
    try {
        const res = await fetch('/api/coach');
        const data = await res.json();

        const container = document.getElementById('coach-insights-container');
        container.innerHTML = `
            <div style="margin-bottom:20px;">
                <span class="badge badge-accent">SCORE: ${data.discipline_score}% (${data.status})</span>
            </div>
        `;

        data.insights.forEach(ins => {
            const card = document.createElement('div');
            card.style.background = 'rgba(255,255,255,0.04)';
            card.style.border = '1px solid var(--border-color)';
            card.style.padding = '14px 18px';
            card.style.borderRadius = 'var(--radius-md)';
            card.style.marginBottom = '12px';
            card.innerText = ins;
            container.appendChild(card);
        });
    } catch (e) {
        console.error(e);
    }
}

// ---------------- MODAL HELPERS ----------------
function openAddTaskModal() {
    const title = prompt("Enter Task Title:");
    if (!title) return;
    const cat = prompt("Enter Category (Work, Study, Workout, Personal):", "Personal");
    const st = prompt("Enter Start Time (HH:MM):", "10:00");
    const et = prompt("Enter End Time (HH:MM):", "11:00");

    fetch('/api/schedule', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title, category: cat || 'Personal', start_time: st || '10:00', end_time: et || '11:00' })
    }).then(() => {
        speakAlexaText(`Task ${title} added to your schedule.`);
        loadScheduler();
    });
}

function openAddGoalModal() {
    const title = prompt("Enter Goal Title:");
    if (!title) return;
    const target = parseFloat(prompt("Target Value:", "100")) || 100;
    fetch('/api/goals', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title, category: "Productivity", timeframe: "Monthly", target_value: target, current_value: 0, unit: "%" })
    }).then(() => loadGoals());
}

function openAddHabitModal() {
    const title = prompt("Enter Habit Name:");
    if (!title) return;
    fetch('/api/habits', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title, type: "Good", category: "Health", icon: "⚡" })
    }).then(() => loadHabits());
}

function logSleepModal() {
    const hours = parseFloat(prompt("Enter hours slept last night:", "7.5")) || 7.5;
    fetch('/api/sleep/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ bedtime: "22:30", wake_time: "06:00", duration_hours: hours, sleep_quality: 4 })
    }).then(() => {
        speakAlexaText(`Logged ${hours} hours of sleep.`);
        loadSleep();
    });
}

function closeModal() {
    document.getElementById('generic-modal').style.display = 'none';
}

// ---------------- AUTH MODAL & PROFILE HELPERS ----------------
function showAuthModal() {
    document.getElementById('auth-modal').style.display = 'flex';
}

function closeAuthModal() {
    document.getElementById('auth-modal').style.display = 'none';
}

function switchAuthTab(tab) {
    document.getElementById('tab-login-btn').classList.toggle('active', tab === 'login');
    document.getElementById('tab-register-btn').classList.toggle('active', tab === 'register');
    document.getElementById('auth-form-login').style.display = tab === 'login' ? 'block' : 'none';
    document.getElementById('auth-form-register').style.display = tab === 'register' ? 'block' : 'none';
}

async function handleLoginSubmit() {
    const un = document.getElementById('login-username').value.trim();
    const pw = document.getElementById('login-password').value.trim();

    if (!un || !pw) {
        alert("Please enter username and password.");
        return;
    }

    try {
        const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: un, password: pw })
        });
        const data = await res.json();
        if (res.ok) {
            closeAuthModal();
            speakAlexaText(`Welcome back ${data.user.name}! Accessing your profile.`);
            checkCurrentUser();
            loadDashboard();
        } else {
            alert(data.detail || "Login failed.");
        }
    } catch (e) {
        console.error(e);
    }
}

async function handleRegisterSubmit() {
    const name = document.getElementById('reg-name').value.trim();
    const un = document.getElementById('reg-username').value.trim();
    const pw = document.getElementById('reg-password').value.trim();
    const wt = document.getElementById('reg-waketime').value.trim();
    const st = document.getElementById('reg-sleeptime').value.trim();
    const water = parseInt(document.getElementById('reg-water').value) || 3000;
    const budget = parseFloat(document.getElementById('reg-budget').value) || 50000;

    if (!name || !un || !pw) {
        alert("Please enter your name, username, and password.");
        return;
    }

    try {
        const res = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name: name,
                username: un,
                password: pw,
                wake_time: wt,
                sleep_time: st,
                daily_water_target_ml: water,
                monthly_budget: budget
            })
        });
        const data = await res.json();
        if (res.ok) {
            closeAuthModal();
            speakAlexaText(`Welcome ${name}! Your personal journey starts today from a fresh Seed.`);
            alert("🌱 Registration Successful! Your Life Tree has been planted as a SEED.");
            checkCurrentUser();
            loadDashboard();
        } else {
            alert(data.detail || "Registration failed.");
        }
    } catch (e) {
        console.error(e);
    }
}


