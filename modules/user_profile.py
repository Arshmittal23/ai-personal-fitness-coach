"""
User Profile and Fitness Assessment Module
Implements Section VII-A from:
'AI PERSONAL FITNESS COACH: AN INTELLIGENT SYSTEM FOR PERSONALIZED WORKOUT,
EXERCISE FORM CORRECTION, AND NUTRITION GUIDANCE' (Arsh Mittal, 2026)
"""

from typing import Dict, Any, Optional

class UserProfile:
    def __init__(
        self,
        name: str = "Athlete",
        age: int = 25,
        gender: str = "male",
        height_cm: float = 175.0,
        weight_kg: float = 70.0,
        goal: str = "muscle_gain",          # fat_loss, muscle_gain, general_fitness, endurance, strength
        experience: str = "intermediate",    # beginner, intermediate, advanced
        available_equipment: str = "bodyweight_and_dumbbells", # bodyweight, bodyweight_and_dumbbells, full_gym
        preferred_schedule_days: int = 4,
        activity_level: str = "moderately_active" # sedentary, lightly_active, moderately_active, very_active
    ):
        self.name = name
        self.age = age
        self.gender = gender.lower()
        self.height_cm = height_cm
        self.weight_kg = weight_kg
        self.goal = goal.lower()
        self.experience = experience.lower()
        self.available_equipment = available_equipment.lower()
        self.preferred_schedule_days = preferred_schedule_days
        self.activity_level = activity_level.lower()

    @property
    def height_m(self) -> float:
        return self.height_cm / 100.0

    @property
    def bmi(self) -> float:
        """
        BMI = W / H^2, where W is weight in kg, H is height in meters.
        Treated strictly as a coarse screening variable.
        """
        if self.height_m <= 0:
            return 0.0
        return round(self.weight_kg / (self.height_m ** 2), 2)

    @property
    def bmi_category(self) -> str:
        bmi_val = self.bmi
        if bmi_val < 18.5:
            return "Underweight"
        elif bmi_val < 25.0:
            return "Normal weight"
        elif bmi_val < 30.0:
            return "Overweight"
        else:
            return "Obese class"

    def get_goal_vector(self) -> Dict[str, float]:
        """
        Normalized goal vector mapping for workout and nutrition engines.
        """
        vectors = {
            "fat_loss":        {"hypertrophy": 0.3, "strength": 0.2, "metabolic": 0.9, "caloric_deficit": 1.0},
            "muscle_gain":     {"hypertrophy": 1.0, "strength": 0.7, "metabolic": 0.4, "caloric_deficit": 0.0},
            "general_fitness": {"hypertrophy": 0.5, "strength": 0.5, "metabolic": 0.6, "caloric_deficit": 0.2},
            "endurance":       {"hypertrophy": 0.2, "strength": 0.3, "metabolic": 1.0, "caloric_deficit": 0.3},
            "strength":        {"hypertrophy": 0.7, "strength": 1.0, "metabolic": 0.3, "caloric_deficit": 0.0}
        }
        return vectors.get(self.goal, vectors["general_fitness"])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "height_cm": self.height_cm,
            "weight_kg": self.weight_kg,
            "bmi": self.bmi,
            "bmi_category": self.bmi_category,
            "goal": self.goal,
            "experience": self.experience,
            "available_equipment": self.available_equipment,
            "preferred_schedule_days": self.preferred_schedule_days,
            "activity_level": self.activity_level,
            "goal_vector": self.get_goal_vector()
        }
