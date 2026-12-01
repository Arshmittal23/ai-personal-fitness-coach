"""
Unit Tests for AI Personal Fitness Coach Modules
Validates paper formulas, biomechanics, nutrition, and workout scoring.
"""

import math
from modules.squat_geometry import (
    LandmarkPoint,
    calculate_angle_3d,
    calculate_angle_2d,
    SquatFormAnalyzer,
    SquatState
)
from modules.user_profile import UserProfile
from modules.workout_engine import WorkoutRecommendationEngine, EXERCISE_DATABASE
from modules.nutrition_engine import NutritionEngine
from modules.evaluation import SystemEvaluator

def test_joint_angle_right_triangle():
    """Points forming a 90-degree right angle (e.g. (0,1), (0,0), (1,0))"""
    p_a = LandmarkPoint(0.0, 1.0, 0.0)
    p_b = LandmarkPoint(0.0, 0.0, 0.0) # Vertex
    p_c = LandmarkPoint(1.0, 0.0, 0.0)

    angle = calculate_angle_3d(p_a, p_b, p_c)
    assert abs(angle - 90.0) < 1e-4

def test_joint_angle_straight_line():
    """Straight line 180 degrees"""
    p_a = LandmarkPoint(0.0, -1.0, 0.0)
    p_b = LandmarkPoint(0.0, 0.0, 0.0)
    p_c = LandmarkPoint(0.0, 1.0, 0.0)

    angle = calculate_angle_3d(p_a, p_b, p_c)
    assert abs(angle - 180.0) < 1e-4

def test_user_profile_bmi():
    # Weight 70kg, Height 175cm -> 70 / (1.75^2) = 22.86
    user = UserProfile(height_cm=175.0, weight_kg=70.0)
    assert user.bmi == 22.86
    assert user.bmi_category == "Normal weight"

def test_nutrition_mifflin_st_jeor():
    # Male: BMR = 10 * 70 + 6.25 * 175 - 5 * 25 + 5 = 700 + 1093.75 - 125 + 5 = 1673.75 -> 1673.8
    user = UserProfile(age=25, gender="male", height_cm=175.0, weight_kg=70.0, activity_level="moderately_active")
    plan = NutritionEngine.get_nutrition_plan(user)
    assert abs(plan["bmr"] - 1673.8) < 0.2
    assert plan["tdee"] > plan["bmr"]
    assert plan["macronutrients"]["protein_g"] > 0
    assert plan["macronutrients"]["carbs_g"] > 0
    assert plan["macronutrients"]["fats_g"] > 0

def test_workout_recommendation_scoring():
    user = UserProfile(goal="muscle_gain", experience="intermediate", available_equipment="bodyweight_and_dumbbells")
    engine = WorkoutRecommendationEngine()
    recommendations = engine.generate_recommendations(user)
    assert len(recommendations) > 0
    # Top exercises should have highest scores
    for i in range(len(recommendations) - 1):
        assert recommendations[i]["recommendation_score"] >= recommendations[i+1]["recommendation_score"]

def test_squat_state_machine_cycle():
    analyzer = SquatFormAnalyzer(confidence_threshold=0.5)

    def make_frame(knee_y, knee_x_l=0.45, knee_x_r=0.55):
        return {
            'left_shoulder': {'x': 0.45, 'y': 0.2, 'z': 0.0, 'visibility': 0.9},
            'right_shoulder': {'x': 0.55, 'y': 0.2, 'z': 0.0, 'visibility': 0.9},
            'left_hip': {'x': 0.45, 'y': 0.5, 'z': 0.0, 'visibility': 0.9},
            'right_hip': {'x': 0.55, 'y': 0.5, 'z': 0.0, 'visibility': 0.9},
            'left_knee': {'x': knee_x_l, 'y': knee_y, 'z': 0.0, 'visibility': 0.9},
            'right_knee': {'x': knee_x_r, 'y': knee_y, 'z': 0.0, 'visibility': 0.9},
            'left_ankle': {'x': 0.45, 'y': 0.9, 'z': 0.0, 'visibility': 0.9},
            'right_ankle': {'x': 0.55, 'y': 0.9, 'z': 0.0, 'visibility': 0.9}
        }

    # Frame 1: Standing
    res1 = analyzer.analyze_frame(make_frame(0.70))
    assert res1["status"] == "TRACKING"
    assert analyzer.rep_count == 0

def test_evaluation_metrics():
    gt = [10, 12, 10]
    pred = [10, 11, 10]
    mae = SystemEvaluator.calculate_rep_count_mae(gt, pred)
    assert abs(mae - 0.333) < 0.01

    class_metrics = SystemEvaluator.calculate_classification_metrics(tp=90, fp=5, fn=5)
    assert class_metrics["precision"] > 0.9
    assert class_metrics["recall"] > 0.9
    assert class_metrics["f1_score"] > 0.9

# ---- Conversational AI coach (LLM + safety + fallback) ----
def test_ai_coach_safety_filter_blocks_llm():
    from modules.ai_assistant import ConversationalCoach
    res = ConversationalCoach.answer_query("I felt a sharp pain in my knee")
    assert res["safety_escalation"] is True
    assert res["source"] == "safety_filter"

def test_ai_coach_offline_fallback(monkeypatch=None):
    import os
    import modules.ai_assistant as ai
    ai._client = None
    saved = os.environ.pop("ANTHROPIC_API_KEY", None)
    try:
        res = ai.ConversationalCoach.answer_query("how deep should I squat?", {"user_name": "Arsh"})
        assert res["source"] == "rule_based"
        assert "95 degrees" in res["response"]
    finally:
        if saved: os.environ["ANTHROPIC_API_KEY"] = saved

def test_ai_coach_llm_path_with_mock():
    import modules.ai_assistant as ai
    class Block:  type = "text"; text = "Great depth! Keep your chest up."
    class Reply:  content = [Block()]
    class Msgs:
        def create(self, **kw):
            assert "USER CONTEXT" in kw["system"] and kw["messages"][-1]["role"] == "user"
            return Reply()
    class Fake:   messages = Msgs()
    ai._client = Fake()
    try:
        res = ai.ConversationalCoach.answer_query(
            "any tips?", {"goal": "muscle_gain"},
            [{"role": "assistant", "content": "orphan"}, {"role": "user", "content": "hi"}])
        assert res["source"] == "llm" and "chest up" in res["response"]
    finally:
        ai._client = None


if __name__ == "__main__":
    test_joint_angle_right_triangle()
    test_joint_angle_straight_line()
    test_user_profile_bmi()
    test_nutrition_mifflin_st_jeor()
    test_workout_recommendation_scoring()
    test_squat_state_machine_cycle()
    test_evaluation_metrics()
    test_ai_coach_safety_filter_blocks_llm()
    test_ai_coach_offline_fallback()
    test_ai_coach_llm_path_with_mock()
    print("All tests passed successfully!")
