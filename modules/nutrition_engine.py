"""
Nutrition Guidance Module
Implements Section VII-E from:
'AI PERSONAL FITNESS COACH: AN INTELLIGENT SYSTEM FOR PERSONALIZED WORKOUT,
EXERCISE FORM CORRECTION, AND NUTRITION GUIDANCE' (Arsh Mittal, 2026)

Formula (Mifflin–St Jeor equation):
BMR (Men)   = 10 * W + 6.25 * H - 5 * A + 5
BMR (Women) = 10 * W + 6.25 * H - 5 * A - 161
where W is weight in kg, H is height in cm, A is age in years.
"""

from typing import Dict, Any, List
from .user_profile import UserProfile

ACTIVITY_MULTIPLIERS = {
    "sedentary": 1.2,           # Little or no exercise
    "lightly_active": 1.375,    # Light exercise 1-3 days/week
    "moderately_active": 1.55,  # Moderate exercise 3-5 days/week
    "very_active": 1.725,       # Hard exercise 6-7 days/week
    "extra_active": 1.9         # Very hard exercise, physical job
}

MEAL_DATABASE = [
    {
        "name": "High-Protein Oatmeal with Berries & Whey",
        "category": "breakfast",
        "calories": 420,
        "protein_g": 32,
        "carbs_g": 52,
        "fats_g": 9,
        "tags": ["muscle_gain", "general_fitness", "quick"],
        "ingredients": ["Rolled oats (60g)", "Whey protein powder (30g)", "Mixed berries (80g)", "Almond milk (200ml)", "Chia seeds (10g)"]
    },
    {
        "name": "Grilled Chicken & Quinoa Mediterranean Bowl",
        "category": "lunch",
        "calories": 540,
        "protein_g": 48,
        "carbs_g": 55,
        "fats_g": 14,
        "tags": ["muscle_gain", "fat_loss", "strength"],
        "ingredients": ["Chicken breast (180g)", "Cooked quinoa (150g)", "Cucumbers, cherry tomatoes", "Olive oil (1 tsp)", "Low-fat feta (25g)"]
    },
    {
        "name": "Pan-Seared Salmon with Sweet Potato & Broccoli",
        "category": "dinner",
        "calories": 580,
        "protein_g": 42,
        "carbs_g": 46,
        "fats_g": 22,
        "tags": ["general_fitness", "muscle_gain", "endurance"],
        "ingredients": ["Salmon fillet (170g)", "Baked sweet potato (180g)", "Steamed broccoli (150g)", "Lemon herb seasoning"]
    },
    {
        "name": "Tofu & Mixed Veggie Stir-Fry with Brown Rice",
        "category": "dinner",
        "calories": 460,
        "protein_g": 26,
        "carbs_g": 60,
        "fats_g": 13,
        "tags": ["vegetarian", "fat_loss", "general_fitness"],
        "ingredients": ["Firm organic tofu (180g)", "Brown rice (140g cooked)", "Bell peppers, broccoli, snap peas", "Low-sodium soy sauce & sesame oil"]
    },
    {
        "name": "Greek Yogurt with Walnuts & Honey",
        "category": "snack",
        "calories": 250,
        "protein_g": 20,
        "carbs_g": 18,
        "fats_g": 10,
        "tags": ["muscle_gain", "fat_loss", "snack"],
        "ingredients": ["0% Greek yogurt (200g)", "Crushed walnuts (15g)", "Raw honey (1 tsp)"]
    }
]

class NutritionEngine:
    @staticmethod
    def calculate_bmr(user: UserProfile) -> float:
        """
        Calculates Basal Metabolic Rate using the Mifflin–St Jeor formula.
        """
        base = (10.0 * user.weight_kg) + (6.25 * user.height_cm) - (5.0 * user.age)
        if user.gender == "female":
            bmr = base - 161.0
        else:
            bmr = base + 5.0
        return round(bmr, 1)

    @staticmethod
    def calculate_tdee(bmr: float, activity_level: str) -> float:
        """
        Total Daily Energy Expenditure = BMR * Activity Multiplier.
        """
        mult = ACTIVITY_MULTIPLIERS.get(activity_level.lower(), 1.55)
        return round(bmr * mult, 1)

    @classmethod
    def get_nutrition_plan(cls, user: UserProfile) -> Dict[str, Any]:
        bmr = cls.calculate_bmr(user)
        tdee = cls.calculate_tdee(bmr, user.activity_level)

        # Goal adjustments
        goal = user.goal
        if goal == "fat_loss":
            target_calories = round(tdee - 450) # 20% healthy deficit
            protein_per_kg = 2.0
            fat_pct = 0.25
        elif goal == "muscle_gain":
            target_calories = round(tdee + 300) # lean surplus
            protein_per_kg = 2.2
            fat_pct = 0.25
        elif goal == "strength":
            target_calories = round(tdee + 200)
            protein_per_kg = 2.0
            fat_pct = 0.28
        elif goal == "endurance":
            target_calories = round(tdee + 100)
            protein_per_kg = 1.6
            fat_pct = 0.22
        else: # general_fitness
            target_calories = round(tdee)
            protein_per_kg = 1.7
            fat_pct = 0.25

        # Macronutrient calculations (Protein: 4 kcal/g, Carb: 4 kcal/g, Fat: 9 kcal/g)
        protein_g = round(user.weight_kg * protein_per_kg)
        protein_kcal = protein_g * 4

        fat_kcal = target_calories * fat_pct
        fat_g = round(fat_kcal / 9.0)

        carb_kcal = max(0, target_calories - (protein_kcal + fat_kcal))
        carb_g = round(carb_kcal / 4.0)

        # Hydration estimation (approx 35 ml per kg body weight + exercise compensation)
        water_liters = round((user.weight_kg * 0.035) + 0.5, 1)

        return {
            "bmr": bmr,
            "tdee": tdee,
            "target_calories": target_calories,
            "macronutrients": {
                "protein_g": protein_g,
                "protein_kcal": protein_kcal,
                "carbs_g": carb_g,
                "carbs_kcal": carb_kcal,
                "fats_g": fat_g,
                "fats_kcal": round(fat_kcal),
                "percentages": {
                    "protein": round((protein_kcal / target_calories) * 100),
                    "carbs": round((carb_kcal / target_calories) * 100),
                    "fats": round((fat_kcal / target_calories) * 100)
                }
            },
            "hydration_liters": water_liters,
            "meal_suggestions": MEAL_DATABASE,
            "disclaimer": "These calculations are estimates based on the Mifflin-St Jeor equation and general sports nutrition principles. They are not medical prescriptions. Consult a registered dietitian or physician for personalized medical nutrition therapy."
        }
