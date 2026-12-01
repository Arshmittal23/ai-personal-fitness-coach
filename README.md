# AI Personal Fitness Coach & Squat Biomechanics Analyzer

> **Based on Research Paper:**
> *"AI Personal Fitness Coach: An Intelligent System for Personalized Workout, Exercise Form Correction, and Nutrition Guidance"*
> By **Arsh Mittal (2026)**, Department of Computer Science and Engineering.

An end-to-end intelligent fitness platform that integrates **computer vision pose estimation**, **algorithmic exercise recommendation**, **Mifflin–St Jeor clinical nutrition guidance**, **longitudinal progress tracking**, and a **safety-guarded conversational AI coach**.

---

## 🌟 Key Modules Implemented (Paper Specification)

| Module | Paper Section | Mathematical Formulation / Implementation |
| :--- | :--- | :--- |
| **1. Squat Analyzer** | Section VII-C, VII-D | $\theta = \arccos\left(\frac{(A-B)\cdot(C-B)}{\|A-B\|\|C-B\|}\right)$ via MediaPipe Pose (33 3D landmarks). Evaluates depth ($\le 95^\circ$), trunk inclination ($\le 42^\circ$), and knee valgus. |
| **2. User Profile & Assessment** | Section VII-A | Anthropometric profiling, $BMI = \frac{W}{H^2}$ coarse screening, goal vectors (fat loss, muscle gain, endurance, strength). |
| **3. Workout Recommendation Engine** | Section VII-B | Multi-factor ranking: $S(e) = w_g G(e) + w_l L(e) + w_p P(e) + w_q Q(e) - w_r R(e)$ across structured exercise database. |
| **4. Nutrition Guidance Engine** | Section VII-E | Mifflin–St Jeor BMR equation ($BMR = 10W + 6.25H - 5A + s$), TDEE multipliers, macronutrient splits (P/C/F), hydration targets, tailored meal suggestions. |
| **5. Progress Tracker** | Section V, VII, VIII | Persisted workout sets, clean vs erroneous reps, accuracy trends, SQLite database storage, Chart.js analytics. |
| **6. Conversational AI Assistant** | Section VII-F, X | Hybrid LLM coach (Claude) grounded in the user's profile, workout plan, nutrition targets and progress stats. 3 layers: deterministic safety filter → LLM → offline keyword fallback. |
| **7. Evaluation & Benchmark Suite** | Section IX | Implements paper's 7 evaluation metrics: Rep-count MAE, Precision, Recall, F1-score, Form Accuracy, Latency (ms), Plan Adherence. |

---

## 🚀 Quick Start Guide

### 1. Requirements
- Python 3.10+
- Modern Web Browser (Chrome, Safari, Edge, Firefox) with WebGL support

### 2. Run the Application
Navigate to the project directory and launch the server:

```bash
cd /Users/arshmittal/.gemini/antigravity/scratch/ai-fitness-coach
python3 app.py
```

Or using uvicorn directly:
```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

### 2b. Enable the LLM coach (optional)
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-key"     # never commit the key
python3 app.py
```
Without a key the chatbot automatically falls back to the offline rule-based coach. The chat bubble shows `(LLM)`, `(offline)` or `(safety)` so you can see which layer answered.

### 3. Open in Browser
Open [http://localhost:8000](http://localhost:8000) in your web browser.

### 4. Squat Biomechanics Analyzer Features
- **Start Webcam:** Grants real-time browser webcam access with MediaPipe Pose tracking directly on-device in WebGL (0 server upload latency, 100% private).
- **Simulation Mode:** Don't have a webcam handy or testing indoors? Click **"⚡ Simulation Mode"** to run a synthetic biomechanical squat animation that tests the full state machine, angles, and repetition counter!
- **Voice Coach:** Real-time speech synthesis (`SpeechSynthesisUtterance`) that vocalizes coaching cues (*"Good depth, drive up!"*, *"Chest up!"*, *"Drive knees out"*).
- **Save Set:** Persists set repetitions, minimum knee depth, trunk lean angle, and timestamp to SQLite.

---

## 🔬 Biomechanical Angles & Form Rules

1. **Squat Depth Check:**
   - Hip crease level with or below knee joint: $\text{Knee Angle } \theta \le 95^\circ$
   - Parallel or below considered **Clean Repetition**.
   - Knee angle $> 105^\circ$ flags **Shallow Depth**.
2. **Torso & Trunk Inclination:**
   - Mid-shoulder to mid-hip angle with vertical $\le 42^\circ$.
   - Trunk angle $> 42^\circ$ flags **Excessive Forward Lean**.
3. **Knee Valgus (Knee Cave):**
   - Lateral knee width relative to hip width: $\frac{\text{Knee Distance}}{\text{Hip Distance}} \ge 0.85$.
   - Value $< 0.85$ flags **Knee Cave** warning.
4. **Occlusion & Low Confidence Handling:**
   - Frame landmarks visibility $< 0.65$ triggers repositioning request banner rather than erratic corrections.

---

## 🧪 Testing

Run unit tests verifying geometry vector math, state machine cycles, BMR equations, and scoring functions:

```bash
PYTHONPATH=. python3 tests/test_modules.py
```

---

## 📄 License & Attribution
Designed and implemented in accordance with Arsh Mittal's 2026 IEEE Conference Format Research Paper: *"AI PERSONAL FITNESS COACH: AN INTELLIGENT SYSTEM FOR PERSONALIZED WORKOUT, EXERCISE FORM CORRECTION, AND NUTRITION GUIDANCE"*.
