"""
Workout Recommendation Engine
Implements Section VII-B from:
'AI PERSONAL FITNESS COACH: AN INTELLIGENT SYSTEM FOR PERSONALIZED WORKOUT,
EXERCISE FORM CORRECTION, AND NUTRITION GUIDANCE' (Arsh Mittal, 2026)

Formula:
S(e) = w_g * G(e) + w_l * L(e) + w_p * P(e) + w_q * Q(e) - w_r * R(e)
"""

from typing import List, Dict, Any
from .user_profile import UserProfile

EXERCISE_DATABASE = [
    {
        "id": "bodyweight_squat",
        "name": "Bodyweight Squat",
        "movement_pattern": "squat",
        "primary_muscles": ["Quadriceps", "Glutes", "Core"],
        "difficulty": "beginner",
        "equipment": "bodyweight",
        "supported_cv": True,
        "goal_suitability": {"fat_loss": 0.85, "muscle_gain": 0.70, "general_fitness": 0.95, "endurance": 0.90, "strength": 0.60},
        "instructions": "Stand with feet shoulder-width apart. Hips back, knees bend to parallel, drive up keeping heels planted.",
        "safety_notes": "Avoid letting knees collapse inward; keep torso upright.",
        "default_sets": 3,
        "default_reps": "12-15"
    },
    {
        "id": "goblet_squat",
        "name": "Goblet Squat (Dumbbell/Kettlebell)",
        "movement_pattern": "squat",
        "primary_muscles": ["Quadriceps", "Glutes", "Upper Back", "Core"],
        "difficulty": "intermediate",
        "equipment": "bodyweight_and_dumbbells",
        "supported_cv": True,
        "goal_suitability": {"fat_loss": 0.90, "muscle_gain": 0.88, "general_fitness": 0.90, "endurance": 0.80, "strength": 0.85},
        "instructions": "Hold a dumbbell vertically against your sternum. Squat between your elbows to parallel depth.",
        "safety_notes": "Keep chest proud, do not round upper spine.",
        "default_sets": 4,
        "default_reps": "10-12"
    },
    {
        "id": "barbell_back_squat",
        "name": "Barbell Back Squat",
        "movement_pattern": "squat",
        "primary_muscles": ["Quadriceps", "Gluteus Maximus", "Hamstrings", "Spinal Erectors"],
        "difficulty": "advanced",
        "equipment": "full_gym",
        "supported_cv": True,
        "goal_suitability": {"fat_loss": 0.75, "muscle_gain": 0.98, "general_fitness": 0.80, "endurance": 0.60, "strength": 1.00},
        "instructions": "Rest barbell on upper traps. Unrack, brace core, descend until hip crease is below knee top, press up.",
        "safety_notes": "Requires spotter or safety pins. Avoid butt wink and excessive lumbar flexion.",
        "default_sets": 4,
        "default_reps": "6-8"
    },
    {
        "id": "pushup",
        "name": "Standard Push-Up",
        "movement_pattern": "horizontal_push",
        "primary_muscles": ["Pectorals", "Triceps", "Anterior Deltoids", "Core"],
        "difficulty": "beginner",
        "equipment": "bodyweight",
        "supported_cv": False,
        "goal_suitability": {"fat_loss": 0.80, "muscle_gain": 0.75, "general_fitness": 0.90, "endurance": 0.85, "strength": 0.70},
        "instructions": "Plank position with hands slightly wider than shoulder width. Lower chest to floor, push back up.",
        "safety_notes": "Maintain neutral neck, do not let hips sag.",
        "default_sets": 3,
        "default_reps": "10-15"
    },
    {
        "id": "romanian_deadlift",
        "name": "Dumbbell Romanian Deadlift (RDL)",
        "movement_pattern": "hip_hinge",
        "primary_muscles": ["Hamstrings", "Glutes", "Lower Back"],
        "difficulty": "intermediate",
        "equipment": "bodyweight_and_dumbbells",
        "supported_cv": False,
        "goal_suitability": {"fat_loss": 0.75, "muscle_gain": 0.92, "general_fitness": 0.85, "endurance": 0.70, "strength": 0.90},
        "instructions": "Hinge at hips pushing buttocks backwards with soft knees. Lower dumbbells along shins until hamstring stretch.",
        "safety_notes": "Maintain flat back; do not round lumbar spine.",
        "default_sets": 3,
        "default_reps": "10-12"
    },
    {
        "id": "plank",
        "name": "Forearm Plank Hold",
        "movement_pattern": "core_stability",
        "primary_muscles": ["Rectus Abdominis", "Transverse Abdominis", "Shoulders"],
        "difficulty": "beginner",
        "equipment": "bodyweight",
        "supported_cv": False,
        "goal_suitability": {"fat_loss": 0.70, "muscle_gain": 0.60, "general_fitness": 0.90, "endurance": 0.95, "strength": 0.70},
        "instructions": "Rest on forearms and toes. Engage core, glutes, and quadriceps in a rigid straight line.",
        "safety_notes": "Breathe steadily; avoid sagging lower back.",
        "default_sets": 3,
        "default_reps": "45-60s"
    },
    {
        "id": "lunges",
        "name": "Walking / Reverse Lunges",
        "movement_pattern": "unilateral_leg",
        "primary_muscles": ["Quadriceps", "Glutes", "Calves", "Core"],
        "difficulty": "beginner",
        "equipment": "bodyweight",
        "supported_cv": False,
        "goal_suitability": {"fat_loss": 0.85, "muscle_gain": 0.80, "general_fitness": 0.90, "endurance": 0.85, "strength": 0.75},
        "instructions": "Step backward or forward, lowering back knee towards floor with 90 degree front knee angle.",
        "safety_notes": "Keep front knee aligned over second toe.",
        "default_sets": 3,
        "default_reps": "10 per leg"
    }
]

class WorkoutRecommendationEngine:
    def __init__(
        self,
        weight_goal: float = 0.35,
        weight_level: float = 0.25,
        weight_pref: float = 0.25,
        weight_history: float = 0.15,
        weight_risk: float = 0.20
    ):
        self.wg = weight_goal
        self.wl = weight_level
        self.wp = weight_pref
        self.wq = weight_history
        self.wr = weight_risk

    def score_exercise(self, exercise: Dict[str, Any], user: UserProfile, history: Dict[str, Any] = None) -> float:
        """
        Computes ranking score S(e) = wg*G(e) + wl*L(e) + wp*P(e) + wq*Q(e) - wr*R(e)
        """
        # G(e): Goal suitability
        G_e = exercise["goal_suitability"].get(user.goal, 0.7)

        # L(e): Experience level suitability
        exp_hierarchy = {"beginner": 1, "intermediate": 2, "advanced": 3}
        user_lvl = exp_hierarchy.get(user.experience, 2)
        ex_lvl = exp_hierarchy.get(exercise["difficulty"], 2)

        if user_lvl == ex_lvl:
            L_e = 1.0
        elif user_lvl > ex_lvl:
            L_e = 0.85  # advanced user can do beginner easily
        else:
            L_e = 0.40  # beginner doing advanced has lower suitability

        # P(e): Equipment compatibility
        equip_levels = {"bodyweight": 1, "bodyweight_and_dumbbells": 2, "full_gym": 3}
        user_eq = equip_levels.get(user.available_equipment, 2)
        ex_eq = equip_levels.get(exercise["equipment"], 1)
        P_e = 1.0 if user_eq >= ex_eq else 0.1

        # Q(e): Historical performance suitability
        Q_e = 0.8
        if history and exercise["id"] in history.get("exercise_ratings", {}):
            Q_e = history["exercise_ratings"][exercise["id"]]

        # R(e): Risk or constraint penalty
        R_e = 0.0
        # If user has low experience attempting advanced heavy compound movement
        if user.experience == "beginner" and exercise["difficulty"] == "advanced":
            R_e += 0.5
        # If BMI indicates class 2+ obesity, penalize high joint impact
        if user.bmi >= 32.0 and exercise["movement_pattern"] in ["unilateral_leg", "plyometric"]:
            R_e += 0.3

        score = (self.wg * G_e) + (self.wl * L_e) + (self.wp * P_e) + (self.wq * Q_e) - (self.wr * R_e)
        return round(max(0.0, score), 3)

    def generate_recommendations(self, user: UserProfile, history: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        ranked = []
        for ex in EXERCISE_DATABASE:
            score = self.score_exercise(ex, user, history)
            ranked.append({
                **ex,
                "recommendation_score": score,
                "score_components": {
                    "goal_fit": round(ex["goal_suitability"].get(user.goal, 0.7), 2),
                    "difficulty_fit": ex["difficulty"],
                    "equipment_fit": ex["equipment"]
                }
            })
        ranked.sort(key=lambda x: x["recommendation_score"], reverse=True)
        return ranked
