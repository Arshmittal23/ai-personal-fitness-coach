"""
FastAPI Server for AI Personal Fitness Coach
Implements the 7 Modular Components from Arsh Mittal's 2026 Paper:
1. User Profile & Assessment (BMI = W / H^2)
2. Workout Recommendation Engine (S(e) ranking)
3. Computer-Vision Exercise Analyzer (Squat depth, knee valgus, trunk lean)
4. Nutrition Guidance (Mifflin–St Jeor BMR & TDEE)
5. Progress Tracking (Rep counts, sets, longitudinal charts)
6. Conversational AI Assistant
7. Safety, Privacy & Evaluation Layer (IEEE Section IX metrics)
"""

import os
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from pydantic import BaseModel

from modules.user_profile import UserProfile
from modules.workout_engine import WorkoutRecommendationEngine, EXERCISE_DATABASE
from modules.squat_geometry import SquatFormAnalyzer
from modules.nutrition_engine import NutritionEngine
from modules.progress_tracker import ProgressTracker
from modules.ai_assistant import ConversationalCoach
from modules.evaluation import SystemEvaluator

app = FastAPI(
    title="AI Personal Fitness Coach & Squat Analyzer",
    description="Intelligent system for workout personalization, real-time squat form analysis, and nutrition guidance",
    version="1.0.0"
)

# Current in-memory active user profile & squat analyzer session
current_user = UserProfile()
workout_engine = WorkoutRecommendationEngine()
squat_analyzer = SquatFormAnalyzer(confidence_threshold=0.65)

# Pydantic Request Models
class UserProfileRequest(BaseModel):
    name: Optional[str] = "Arsh"
    age: Optional[int] = 22
    gender: Optional[str] = "male"
    height_cm: Optional[float] = 178.0
    weight_kg: Optional[float] = 72.0
    goal: Optional[str] = "muscle_gain"
    experience: Optional[str] = "intermediate"
    available_equipment: Optional[str] = "bodyweight_and_dumbbells"
    preferred_schedule_days: Optional[int] = 4
    activity_level: Optional[str] = "moderately_active"

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    full_name: Optional[str] = "Athlete"

class ChatRequest(BaseModel):
    message: str
    history: Optional[list] = []   # prior turns: [{"role": "user"|"assistant", "content": "..."}]

class WorkoutSessionLogRequest(BaseModel):
    exercise_id: str = "bodyweight_squat"
    exercise_name: str = "Bodyweight Squat"
    total_reps: int
    clean_reps: int
    form_accuracy_pct: float
    avg_knee_depth: float
    duration_seconds: int
    feedback_summary: list = []
    rep_details: list = []

class FrameLandmarksRequest(BaseModel):
    landmarks: Dict[str, Dict[str, float]]

# API Routes
@app.post("/api/auth/login")
def login(req: LoginRequest):
    user = ProgressTracker.authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    # Update current in-memory user name
    current_user.name = user["full_name"]
    return {
        "status": "SUCCESS",
        "message": f"Welcome back, {user['full_name']}!",
        "user": user
    }

@app.post("/api/auth/register")
def register(req: RegisterRequest):
    res = ProgressTracker.register_user(req.username, req.password, req.full_name)
    if not res["success"]:
        raise HTTPException(status_code=400, detail=res["message"])
    current_user.name = res["user"]["full_name"]
    return {
        "status": "SUCCESS",
        "message": f"Account created! Welcome, {res['user']['full_name']}.",
        "user": res["user"]
    }

@app.get("/api/profile")
def get_profile():
    return current_user.to_dict()

@app.post("/api/profile")
def update_profile(req: UserProfileRequest):
    global current_user
    current_user = UserProfile(
        name=req.name,
        age=req.age,
        gender=req.gender,
        height_cm=req.height_cm,
        weight_kg=req.weight_kg,
        goal=req.goal,
        experience=req.experience,
        available_equipment=req.available_equipment,
        preferred_schedule_days=req.preferred_schedule_days,
        activity_level=req.activity_level
    )
    return {
        "message": "User profile successfully updated",
        "profile": current_user.to_dict()
    }

@app.get("/api/workout/recommendations")
def get_workout_recommendations():
    recommendations = workout_engine.generate_recommendations(current_user)
    return {
        "goal": current_user.goal,
        "experience": current_user.experience,
        "equipment": current_user.available_equipment,
        "recommendations": recommendations
    }

@app.get("/api/nutrition")
def get_nutrition_guidance():
    return NutritionEngine.get_nutrition_plan(current_user)

@app.post("/api/squat/analyze-frame")
def analyze_squat_frame(payload: FrameLandmarksRequest):
    """
    Evaluates joint angles, phase transitions, and form rules for a frame.
    """
    result = squat_analyzer.analyze_frame(payload.landmarks)
    return result

@app.post("/api/squat/reset")
def reset_squat_session():
    squat_analyzer.reset()
    return {"status": "RESET_SUCCESSFUL", "message": "Squat counter & state reset to standing"}

@app.post("/api/progress/session")
def save_workout_session(session: WorkoutSessionLogRequest):
    session_id = ProgressTracker.log_workout_session(session.dict())
    return {
        "status": "SAVED",
        "session_id": session_id,
        "summary": ProgressTracker.get_summary_statistics()
    }

@app.get("/api/progress/history")
def get_progress_history():
    sessions = ProgressTracker.get_session_history(limit=20)
    summary = ProgressTracker.get_summary_statistics()
    return {
        "summary": summary,
        "sessions": sessions
    }

@app.post("/api/ai/chat")
def ai_chat(req: ChatRequest):
    # Ground the LLM in the user's real data (profile, plan, nutrition, progress)
    top_workouts = [
        r["name"] for r in workout_engine.generate_recommendations(current_user)[:3]
    ]
    nutrition = NutritionEngine.get_nutrition_plan(current_user)
    progress = ProgressTracker.get_summary_statistics()
    context = {
        "user_name": current_user.name,
        "age": current_user.age,
        "goal": current_user.goal,
        "experience": current_user.experience,
        "equipment": current_user.available_equipment,
        "bmi": current_user.bmi,
        "top_recommended_exercises": top_workouts,
        "daily_calorie_target_kcal": nutrition.get("target_calories"),
        "macros": nutrition.get("macronutrients"),
        "progress_summary": progress,
    }
    return ConversationalCoach.answer_query(req.message, context, req.history)

@app.get("/api/evaluation/metrics")
def get_evaluation_metrics():
    """
    Returns IEEE Section IX Benchmark metrics
    """
    return SystemEvaluator.run_benchmark_summary()

# Mount Static Files (Frontend UI)
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
os.makedirs(os.path.join(static_dir, "css"), exist_ok=True)
os.makedirs(os.path.join(static_dir, "js"), exist_ok=True)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/", response_class=HTMLResponse)
@app.get("/app", response_class=HTMLResponse)
def serve_index():
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        with open(index_file, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>AI Fitness Coach UI</h1>"

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8001))
    print(f"\n🚀 AI Personal Fitness Coach is running at: http://localhost:{port}\n")
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
