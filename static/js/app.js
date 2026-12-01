/**
 * Main Application Logic & UI Manager
 * Ties together all modules according to Arsh Mittal (2026) paper architecture.
 */

let visionAnalyzer = null;
let currentProfile = null;
let workoutChart = null;
let activeUser = {
    username: "arsh",
    fullName: "Arsh Mittal",
    isLoggedIn: true
};

document.addEventListener("DOMContentLoaded", async () => {
    initNavigation();
    initAuthSystem();
    initVisionAnalyzer();
    await loadUserProfile();
    await loadWorkoutRecommendations();
    await loadNutritionPlan();
    await loadProgressHistory();
    await loadEvaluationBenchmarks();
    initChatInterface();
});

// Programmatic Tab Switcher
function switchTab(targetTab) {
    const navButtons = document.querySelectorAll(".nav-tab-btn");
    const tabPanels = document.querySelectorAll(".tab-panel");

    navButtons.forEach(b => {
        if (b.dataset.tab === targetTab) {
            b.classList.add("active", "bg-indigo-600", "text-white");
            b.classList.remove("text-slate-400");
        } else {
            b.classList.remove("active", "bg-indigo-600", "text-white");
            b.classList.add("text-slate-400", "hover:text-white");
        }
    });

    tabPanels.forEach(panel => {
        if (panel.id === `tab-${targetTab}`) {
            panel.classList.remove("hidden");
        } else {
            panel.classList.add("hidden");
        }
    });
}

// Tab Navigation
function initNavigation() {
    const navButtons = document.querySelectorAll(".nav-tab-btn");

    navButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            switchTab(btn.dataset.tab);
        });
    });

    // Launch Squat from Intro CTA
    const btnLaunchIntro = document.getElementById("btnLaunchSquatFromIntro");
    if (btnLaunchIntro) {
        btnLaunchIntro.addEventListener("click", () => switchTab("squat"));
    }
}

// Authentication & Modal Logic
function initAuthSystem() {
    const modal = document.getElementById("authModal");
    const btnOpenAuth = document.getElementById("btnOpenAuthModal");
    const btnCloseAuth = document.getElementById("btnCloseAuthModal");
    const btnOpenFromIntro = document.getElementById("btnOpenAuthFromIntro");
    const btnContinueGuest = document.getElementById("btnContinueGuest");
    const btnQuickDemo = document.getElementById("btnQuickDemoLogin");

    const tabLogin = document.getElementById("authTabLogin");
    const tabRegister = document.getElementById("authTabRegister");
    const loginForm = document.getElementById("loginForm");
    const registerForm = document.getElementById("registerForm");
    const navUserName = document.getElementById("navUserName");

    function openModal() {
        modal.classList.remove("hidden");
    }

    function closeModal() {
        modal.classList.add("hidden");
    }

    if (btnOpenAuth) btnOpenAuth.addEventListener("click", openModal);
    if (btnOpenFromIntro) btnOpenFromIntro.addEventListener("click", openModal);
    if (btnCloseAuth) btnCloseAuth.addEventListener("click", closeModal);

    // Switch between Login and Register tabs inside modal
    tabLogin.addEventListener("click", () => {
        tabLogin.classList.add("bg-indigo-600", "text-white");
        tabLogin.classList.remove("text-slate-400");
        tabRegister.classList.remove("bg-indigo-600", "text-white");
        tabRegister.classList.add("text-slate-400");
        loginForm.classList.remove("hidden");
        registerForm.classList.add("hidden");
    });

    tabRegister.addEventListener("click", () => {
        tabRegister.classList.add("bg-indigo-600", "text-white");
        tabRegister.classList.remove("text-slate-400");
        tabLogin.classList.remove("bg-indigo-600", "text-white");
        tabLogin.classList.add("text-slate-400");
        registerForm.classList.remove("hidden");
        loginForm.classList.add("hidden");
    });

    // Continue as Guest
    btnContinueGuest.addEventListener("click", () => {
        activeUser = {
            username: "guest",
            fullName: "Guest Athlete",
            isLoggedIn: false
        };
        navUserName.innerText = activeUser.fullName;
        closeModal();
    });

    // Quick 1-Click Demo Login as Arsh Mittal
    btnQuickDemo.addEventListener("click", async () => {
        document.getElementById("loginUsername").value = "arsh";
        document.getElementById("loginPassword").value = "fitness2026";
        await submitLogin("arsh", "fitness2026");
    });

    // Login Form Submit
    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const u = document.getElementById("loginUsername").value.trim();
        const p = document.getElementById("loginPassword").value.trim();
        await submitLogin(u, p);
    });

    async function submitLogin(username, password) {
        const errorEl = document.getElementById("loginErrorMsg");
        errorEl.classList.add("hidden");

        try {
            const res = await fetch("/api/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username, password })
            });

            const data = await res.json();
            if (!res.ok) {
                errorEl.innerText = data.detail || "Authentication failed.";
                errorEl.classList.remove("hidden");
                return;
            }

            activeUser = {
                username: data.user.username,
                fullName: data.user.full_name,
                isLoggedIn: true
            };
            navUserName.innerText = activeUser.fullName;
            closeModal();
            alert(`Welcome back, ${activeUser.fullName}!`);
            await loadUserProfile();
            switchTab("squat");
        } catch (err) {
            console.error("Login error:", err);
            errorEl.innerText = "Network error connecting to auth service.";
            errorEl.classList.remove("hidden");
        }
    }

    // Register Form Submit
    registerForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fullName = document.getElementById("regFullName").value.trim();
        const username = document.getElementById("regUsername").value.trim();
        const password = document.getElementById("regPassword").value.trim();
        const errorEl = document.getElementById("regErrorMsg");
        errorEl.classList.add("hidden");

        try {
            const res = await fetch("/api/auth/register", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username, password, full_name: fullName })
            });

            const data = await res.json();
            if (!res.ok) {
                errorEl.innerText = data.detail || "Registration failed.";
                errorEl.classList.remove("hidden");
                return;
            }

            activeUser = {
                username: data.user.username,
                fullName: data.user.full_name,
                isLoggedIn: true
            };
            navUserName.innerText = activeUser.fullName;
            closeModal();
            alert(`Account registered successfully! Welcome, ${activeUser.fullName}.`);
            await loadUserProfile();
            switchTab("profile");
        } catch (err) {
            console.error("Register error:", err);
            errorEl.innerText = "Error creating account.";
            errorEl.classList.remove("hidden");
        }
    });
}

// Vision Analyzer Setup
function initVisionAnalyzer() {
    const video = document.getElementById("webcamVideo");
    const canvas = document.getElementById("outputCanvas");

    visionAnalyzer = new SquatVisionAnalyzer(video, canvas, {
        confidenceThreshold: 0.65,
        voiceFeedback: true,
        onStatsUpdate: (stats) => {
            document.getElementById("statReps").innerText = stats.repCount;
            document.getElementById("statCleanReps").innerText = stats.cleanReps;
            document.getElementById("statAccuracy").innerText = `${stats.accuracyPct}%`;
            document.getElementById("statKneeAngle").innerText = `${stats.avgKneeAngle}°`;
            document.getElementById("statTrunkAngle").innerText = `${stats.trunkAngle}°`;

            const phaseEl = document.getElementById("statPhase");
            phaseEl.innerText = stats.phase;

            const cueEl = document.getElementById("statLiveCue");
            cueEl.innerText = stats.realtimeCue;
        },
        onRepComplete: async (rep) => {
            addRepToLiveTable(rep);
        }
    });

    // Button event listeners
    document.getElementById("btnStartCamera").addEventListener("click", async () => {
        const success = await visionAnalyzer.startCamera();
        if (!success) {
            alert("Could not access camera. Please allow webcam permissions or use 'Simulation Mode' to test.");
        }
    });

    document.getElementById("btnStartSim").addEventListener("click", () => {
        visionAnalyzer.startSimulation();
    });

    document.getElementById("btnStopCamera").addEventListener("click", () => {
        visionAnalyzer.stop();
        document.getElementById("statLiveCue").innerText = "Camera stopped.";
    });

    document.getElementById("btnResetSquat").addEventListener("click", () => {
        visionAnalyzer.resetSession();
        document.getElementById("liveRepTableBody").innerHTML = "";
    });

    // Voice toggle
    const voiceToggle = document.getElementById("voiceToggle");
    if (voiceToggle) {
        voiceToggle.addEventListener("change", (e) => {
            visionAnalyzer.options.voiceFeedback = e.target.checked;
        });
    }

    // Save Workout Set to Database
    document.getElementById("btnSaveWorkout").addEventListener("click", async () => {
        if (visionAnalyzer.repCount === 0) {
            alert("Complete at least 1 repetition before saving the session.");
            return;
        }

        const payload = {
            exercise_id: "bodyweight_squat",
            exercise_name: "Bodyweight Squat",
            total_reps: visionAnalyzer.repCount,
            clean_reps: visionAnalyzer.correctReps,
            form_accuracy_pct: Math.round((visionAnalyzer.correctReps / Math.max(1, visionAnalyzer.repCount)) * 100),
            avg_knee_depth: visionAnalyzer.repHistory.length > 0
                ? Math.round(visionAnalyzer.repHistory.reduce((a, b) => a + b.minKneeDepth, 0) / visionAnalyzer.repHistory.length)
                : 90.0,
            duration_seconds: 90,
            rep_details: visionAnalyzer.repHistory,
            feedback_summary: [visionAnalyzer.lastFeedback]
        };

        try {
            const res = await fetch("/api/progress/session", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            alert(`✅ Session successfully logged in Database! Session ID: #${data.session_id}`);
            await loadProgressHistory();
        } catch (err) {
            console.error("Save session failed:", err);
            alert("Failed to save session to database.");
        }
    });
}

function addRepToLiveTable(rep) {
    const tbody = document.getElementById("liveRepTableBody");
    const tr = document.createElement("tr");
    tr.className = "border-b border-slate-700/60 text-xs";
    tr.innerHTML = `
        <td class="py-2 font-mono font-bold text-white">#${rep.repNumber}</td>
        <td class="py-2 text-slate-300">${rep.minKneeDepth}°</td>
        <td class="py-2 text-slate-300">${rep.maxTrunkLean}°</td>
        <td class="py-2">
            <span class="px-2 py-0.5 rounded ${rep.isClean ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40' : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'}">
                ${rep.isClean ? 'Clean' : 'Correction Needed'}
            </span>
        </td>
        <td class="py-2 text-slate-400 truncate max-w-[150px]">${rep.feedback.join(", ") || "None"}</td>
    `;
    tbody.prepend(tr);
}

// User Profile Module
async function loadUserProfile() {
    try {
        const res = await fetch("/api/profile");
        const data = await res.json();
        currentProfile = data;
        populateProfileForm(data);
        renderProfileSummary(data);
    } catch (e) {
        console.error("Error loading profile:", e);
    }
}

function populateProfileForm(data) {
    document.getElementById("profName").value = data.name || "Arsh";
    document.getElementById("profAge").value = data.age || 22;
    document.getElementById("profGender").value = data.gender || "male";
    document.getElementById("profHeight").value = data.height_cm || 178;
    document.getElementById("profWeight").value = data.weight_kg || 72;
    document.getElementById("profGoal").value = data.goal || "muscle_gain";
    document.getElementById("profExperience").value = data.experience || "intermediate";
    document.getElementById("profEquipment").value = data.available_equipment || "bodyweight_and_dumbbells";
    document.getElementById("profActivity").value = data.activity_level || "moderately_active";
}

function renderProfileSummary(data) {
    document.getElementById("dispBmi").innerText = data.bmi;
    document.getElementById("dispBmiCat").innerText = data.bmi_category;
    document.getElementById("dispGoal").innerText = data.goal.replace("_", " ").toUpperCase();
    document.getElementById("dispExp").innerText = data.experience.toUpperCase();
}

document.getElementById("profileForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
        name: document.getElementById("profName").value,
        age: parseInt(document.getElementById("profAge").value),
        gender: document.getElementById("profGender").value,
        height_cm: parseFloat(document.getElementById("profHeight").value),
        weight_kg: parseFloat(document.getElementById("profWeight").value),
        goal: document.getElementById("profGoal").value,
        experience: document.getElementById("profExperience").value,
        available_equipment: document.getElementById("profEquipment").value,
        activity_level: document.getElementById("profActivity").value
    };

    const res = await fetch("/api/profile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const result = await res.json();
    currentProfile = result.profile;
    renderProfileSummary(result.profile);
    alert("Profile and anthropometrics updated successfully!");

    // Refresh dependent modules
    await loadWorkoutRecommendations();
    await loadNutritionPlan();
});

// Workout Engine Module
async function loadWorkoutRecommendations() {
    try {
        const res = await fetch("/api/workout/recommendations");
        const data = await res.json();
        const container = document.getElementById("workoutListContainer");
        container.innerHTML = "";

        data.recommendations.forEach((ex, idx) => {
            const card = document.createElement("div");
            card.className = "bg-slate-800/80 border border-slate-700 rounded-xl p-5 hover:border-indigo-500 transition shadow-lg";
            card.innerHTML = `
                <div class="flex items-start justify-between">
                    <div>
                        <div class="flex items-center gap-2">
                            <span class="bg-indigo-500/20 text-indigo-400 text-xs px-2.5 py-0.5 rounded font-mono font-semibold">Rank #${idx + 1}</span>
                            ${ex.supported_cv ? '<span class="bg-emerald-500/20 text-emerald-400 text-xs px-2 py-0.5 rounded flex items-center gap-1">📹 AI Pose Tracking Supported</span>' : ''}
                        </div>
                        <h4 class="text-lg font-bold text-white mt-1">${ex.name}</h4>
                        <p class="text-xs text-slate-400">Pattern: <span class="text-slate-300 font-medium">${ex.movement_pattern}</span> | Level: <span class="text-slate-300 font-medium">${ex.difficulty}</span></p>
                    </div>
                    <div class="text-right">
                        <span class="text-2xl font-black text-indigo-400">${Math.round(ex.recommendation_score * 100)}</span>
                        <span class="text-xs text-slate-400 block">S(e) Score</span>
                    </div>
                </div>

                <p class="text-sm text-slate-300 mt-3">${ex.instructions}</p>

                <div class="mt-3 bg-slate-900/60 p-2.5 rounded-lg border border-slate-800 text-xs flex justify-between items-center text-slate-300">
                    <div><strong>Target:</strong> ${ex.default_sets} Sets × ${ex.default_reps}</div>
                    <div class="text-amber-400/90 font-medium">⚠️ ${ex.safety_notes}</div>
                </div>
            `;
            container.appendChild(card);
        });
    } catch (e) {
        console.error("Workout recommendation error:", e);
    }
}

// Nutrition Module
async function loadNutritionPlan() {
    try {
        const res = await fetch("/api/nutrition");
        const data = await res.json();

        document.getElementById("nutriBmr").innerText = `${data.bmr} kcal`;
        document.getElementById("nutriTdee").innerText = `${data.tdee} kcal`;
        document.getElementById("nutriTargetCal").innerText = `${data.target_calories} kcal`;

        document.getElementById("nutriProtein").innerText = `${data.macronutrients.protein_g}g`;
        document.getElementById("nutriCarbs").innerText = `${data.macronutrients.carbs_g}g`;
        document.getElementById("nutriFats").innerText = `${data.macronutrients.fats_g}g`;
        document.getElementById("nutriWater").innerText = `${data.hydration_liters} L/day`;

        // Render Meals
        const mealContainer = document.getElementById("mealListContainer");
        mealContainer.innerHTML = "";
        data.meal_suggestions.forEach(m => {
            const card = document.createElement("div");
            card.className = "bg-slate-800/60 border border-slate-700/80 rounded-xl p-4";
            card.innerHTML = `
                <div class="flex justify-between items-center mb-1">
                    <span class="text-xs uppercase tracking-wider text-indigo-400 font-bold">${m.category}</span>
                    <span class="text-xs font-mono font-semibold text-emerald-400">${m.calories} kcal</span>
                </div>
                <h5 class="text-white font-bold text-sm">${m.name}</h5>
                <div class="text-xs text-slate-400 mt-1">P: <span class="text-white">${m.protein_g}g</span> | C: <span class="text-white">${m.carbs_g}g</span> | F: <span class="text-white">${m.fats_g}g</span></div>
                <div class="mt-2 text-xs text-slate-400 italic">${m.ingredients.join(" • ")}</div>
            `;
            mealContainer.appendChild(card);
        });
    } catch (e) {
        console.error("Nutrition loading error:", e);
    }
}

// Progress Tracker Module
async function loadProgressHistory() {
    try {
        const res = await fetch("/api/progress/history");
        const data = await res.json();

        document.getElementById("statTotalSessions").innerText = data.summary.total_sessions;
        document.getElementById("statLifetimeReps").innerText = data.summary.lifetime_reps;
        document.getElementById("statOverallAccuracy").innerText = `${data.summary.overall_accuracy_pct}%`;
        document.getElementById("statAvgDepth").innerText = `${data.summary.overall_avg_depth_deg}°`;

        const tbody = document.getElementById("historyTableBody");
        tbody.innerHTML = "";

        data.sessions.forEach(s => {
            const tr = document.createElement("tr");
            tr.className = "border-b border-slate-700/60 text-xs";
            const dateStr = new Date(s.timestamp).toLocaleDateString() + " " + new Date(s.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            tr.innerHTML = `
                <td class="py-2.5 font-mono text-slate-400">${dateStr}</td>
                <td class="py-2.5 font-semibold text-white">${s.exercise_name}</td>
                <td class="py-2.5 font-bold text-indigo-400">${s.total_reps}</td>
                <td class="py-2.5 text-emerald-400 font-semibold">${s.clean_reps}</td>
                <td class="py-2.5">${s.form_accuracy_pct}%</td>
                <td class="py-2.5">${s.avg_knee_depth}°</td>
            `;
            tbody.appendChild(tr);
        });

        renderProgressChart(data.sessions);
    } catch (e) {
        console.error("Progress history error:", e);
    }
}

function renderProgressChart(sessions) {
    const ctx = document.getElementById("progressChart");
    if (!ctx) return;

    const reversed = [...sessions].reverse();
    const labels = reversed.map((s, idx) => `Session #${idx + 1}`);
    const accuracyData = reversed.map(s => s.form_accuracy_pct);
    const repsData = reversed.map(s => s.total_reps);

    if (workoutChart) {
        workoutChart.destroy();
    }

    if (typeof Chart === 'undefined') return;

    workoutChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels.length ? labels : ['Demo 1', 'Demo 2', 'Demo 3', 'Demo 4'],
            datasets: [
                {
                    label: 'Form Accuracy (%)',
                    data: accuracyData.length ? accuracyData : [80, 85, 90, 95],
                    borderColor: '#22c55e',
                    backgroundColor: 'rgba(34, 197, 94, 0.1)',
                    yAxisID: 'y',
                    tension: 0.3
                },
                {
                    label: 'Total Repetitions',
                    data: repsData.length ? repsData : [10, 12, 15, 18],
                    borderColor: '#6366f1',
                    backgroundColor: 'rgba(99, 102, 241, 0.1)',
                    yAxisID: 'y1',
                    tension: 0.3
                }
            ]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    min: 0,
                    max: 100,
                    grid: { color: 'rgba(100, 116, 139, 0.15)' }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    min: 0,
                    grid: { drawOnChartArea: false }
                }
            }
        }
    });
}

// Conversational AI Coach Interface
function initChatInterface() {
    const chatHistory = [];  // multi-turn memory sent to the LLM
    const esc = (t) => String(t).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
    const chatInput = document.getElementById("chatInput");
    const chatBtn = document.getElementById("btnSendChat");
    const chatWindow = document.getElementById("chatMessages");

    async function sendMsg() {
        const text = chatInput.value.trim();
        if (!text) return;

        // Render User Bubble
        const userMsg = document.createElement("div");
        userMsg.className = "flex justify-end mb-3";
        userMsg.innerHTML = `
            <div class="bg-indigo-600 text-white rounded-2xl rounded-tr-sm px-4 py-2.5 max-w-[80%] text-sm shadow">
                ${esc(text)}
            </div>
        `;
        chatWindow.appendChild(userMsg);
        chatInput.value = "";
        chatWindow.scrollTop = chatWindow.scrollHeight;

        try {
            const res = await fetch("/api/ai/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text, history: chatHistory.slice(-8) })
            });
            const data = await res.json();
            chatHistory.push({ role: "user", content: text });
            chatHistory.push({ role: "assistant", content: data.response });
            const badge = { llm: "LLM", rule_based: "offline", safety_filter: "safety" }[data.source] || "";

            // Render Bot Bubble
            const botMsg = document.createElement("div");
            botMsg.className = "flex justify-start mb-3";
            botMsg.innerHTML = `
                <div class="bg-slate-800 border border-slate-700 text-slate-200 rounded-2xl rounded-tl-sm px-4 py-2.5 max-w-[85%] text-sm shadow">
                    <div class="text-xs font-bold text-indigo-400 mb-1 flex items-center gap-1">
                        🤖 AI Coach Assistant ${badge ? `<span class="text-[10px] font-normal text-slate-500">(${badge})</span>` : ""}
                    </div>
                    <div class="whitespace-pre-line">${esc(data.response)}</div>
                </div>
            `;
            chatWindow.appendChild(botMsg);
            chatWindow.scrollTop = chatWindow.scrollHeight;
        } catch (e) {
            console.error("Chat error:", e);
        }
    }

    chatBtn.addEventListener("click", sendMsg);
    chatInput.addEventListener("keypress", (e) => {
        if (e.key === "Enter") sendMsg();
    });
}

// Research & Evaluation Metrics Module
async function loadEvaluationBenchmarks() {
    try {
        const res = await fetch("/api/evaluation/metrics");
        const data = await res.json();

        document.getElementById("evalMae").innerText = data.rep_count_mae;
        document.getElementById("evalPrecision").innerText = data.precision;
        document.getElementById("evalRecall").innerText = data.recall;
        document.getElementById("evalF1").innerText = data.f1_score;
        document.getElementById("evalFormAcc").innerText = `${data.form_accuracy_pct}%`;
        document.getElementById("evalLatency").innerText = `${data.average_latency_ms} ms`;
        document.getElementById("evalAdherence").innerText = `${data.plan_adherence_pct}%`;
    } catch (e) {
        console.error("Evaluation metrics loading error:", e);
    }
}
