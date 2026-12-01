"""
Pose Geometry and Squat Analysis Engine
Implements Section VII-C & VII-D from:
'AI PERSONAL FITNESS COACH: AN INTELLIGENT SYSTEM FOR PERSONALIZED WORKOUT,
EXERCISE FORM CORRECTION, AND NUTRITION GUIDANCE' (Arsh Mittal, 2026)
"""

import math
from typing import Dict, List, Tuple, Optional

class LandmarkPoint:
    def __init__(self, x: float, y: float, z: float = 0.0, visibility: float = 1.0):
        self.x = x
        self.y = y
        self.z = z
        self.visibility = visibility

def calculate_angle_3d(a: LandmarkPoint, b: LandmarkPoint, c: LandmarkPoint) -> float:
    """
    Computes joint angle θ for points A, B, and C with B as the vertex:
    θ = arccos( ((A-B) · (C-B)) / (||A-B|| ||C-B||) )
    Returns angle in degrees [0, 180].
    """
    v_ba = (a.x - b.x, a.y - b.y, a.z - b.z)
    v_bc = (c.x - b.x, c.y - b.y, c.z - b.z)

    dot_product = (v_ba[0] * v_bc[0]) + (v_ba[1] * v_bc[1]) + (v_ba[2] * v_bc[2])
    mag_ba = math.sqrt(v_ba[0]**2 + v_ba[1]**2 + v_ba[2]**2)
    mag_bc = math.sqrt(v_bc[0]**2 + v_bc[1]**2 + v_bc[2]**2)

    if mag_ba == 0 or mag_bc == 0:
        return 0.0

    cosine = dot_product / (mag_ba * mag_bc)
    # Clamp to avoid numerical floating-point inaccuracies
    cosine = max(-1.0, min(1.0, cosine))
    return math.degrees(math.acos(cosine))

def calculate_angle_2d(a: Tuple[float, float], b: Tuple[float, float], c: Tuple[float, float]) -> float:
    """
    Computes 2D joint angle θ for points A, B, C with B as joint.
    """
    ba_x = a[0] - b[0]
    ba_y = a[1] - b[1]
    bc_x = c[0] - b[0]
    bc_y = c[1] - b[1]

    dot = (ba_x * bc_x) + (ba_y * bc_y)
    mag_ba = math.hypot(ba_x, ba_y)
    mag_bc = math.hypot(bc_x, bc_y)

    if mag_ba == 0 or mag_bc == 0:
        return 0.0

    cosine = max(-1.0, min(1.0, dot / (mag_ba * mag_bc)))
    return math.degrees(math.acos(cosine))

def calculate_vertical_angle(top: Tuple[float, float], bottom: Tuple[float, float]) -> float:
    """
    Calculates angle of a segment (e.g., torso or tibia) relative to vertical axis (degrees).
    0° = purely vertical.
    """
    dx = top[0] - bottom[0]
    dy = bottom[1] - top[1] # in computer vision y increases downwards
    angle_rad = math.atan2(abs(dx), max(dy, 1e-6))
    return math.degrees(angle_rad)

class SquatState:
    STANDING = "STANDING"         # Knee angle > 160°
    DESCENDING = "DESCENDING"     # Knee angle decreasing
    BOTTOM = "BOTTOM"             # Knee angle at peak inflection (depth)
    ASCENDING = "ASCENDING"       # Knee angle increasing back to standing

class SquatFormAnalyzer:
    """
    Evaluates biomechanical parameters for squat repetitions:
    1. Repetition counting via state machine
    2. Depth checking (knee flexion <= 95°)
    3. Knee cave / valgus vs ankle alignment
    4. Trunk inclination / excessive forward lean
    5. Joint symmetry (left vs right)
    6. Landmark confidence / occlusion check
    """

    def __init__(self, confidence_threshold: float = 0.65):
        self.confidence_threshold = confidence_threshold
        self.state = SquatState.STANDING
        self.rep_count = 0
        self.current_rep_min_knee_angle = 180.0
        self.current_rep_min_hip_angle = 180.0
        self.current_rep_max_trunk_angle = 0.0
        self.last_rep_form_feedback: List[str] = []
        self.rep_history: List[Dict] = []
        self.total_reps_attempted = 0
        self.correct_form_reps = 0

    def analyze_frame(self, landmarks: Dict[str, Dict[str, float]]) -> Dict:
        """
        landmarks is expected to contain at minimum:
        'left_shoulder', 'right_shoulder',
        'left_hip', 'right_hip',
        'left_knee', 'right_knee',
        'left_ankle', 'right_ankle'
        with keys 'x', 'y', 'z', and 'visibility'.
        """
        # Step 1: Occlusion & Confidence verification
        required_keys = [
            'left_hip', 'right_hip',
            'left_knee', 'right_knee',
            'left_ankle', 'right_ankle',
            'left_shoulder', 'right_shoulder'
        ]
        missing_or_low_conf = []
        for key in required_keys:
            if key not in landmarks or landmarks[key].get('visibility', 0.0) < self.confidence_threshold:
                missing_or_low_conf.append(key)

        if len(missing_or_low_conf) > 2:
            return {
                "status": "LOW_CONFIDENCE",
                "feedback": ["Please adjust camera position. Full body (shoulders to ankles) must be visible."],
                "rep_count": self.rep_count,
                "current_phase": self.state,
                "angles": {},
                "is_good_form": False
            }

        # Step 2: Compute joint coordinates
        l_sh = LandmarkPoint(**landmarks['left_shoulder'])
        r_sh = LandmarkPoint(**landmarks['right_shoulder'])
        l_hip = LandmarkPoint(**landmarks['left_hip'])
        r_hip = LandmarkPoint(**landmarks['right_hip'])
        l_knee = LandmarkPoint(**landmarks['left_knee'])
        r_knee = LandmarkPoint(**landmarks['right_knee'])
        l_ank = LandmarkPoint(**landmarks['left_ankle'])
        r_ank = LandmarkPoint(**landmarks['right_ankle'])

        # Compute Knee Angles (Hip - Knee - Ankle)
        left_knee_angle = calculate_angle_3d(l_hip, l_knee, l_ank)
        right_knee_angle = calculate_angle_3d(r_hip, r_knee, r_ank)
        avg_knee_angle = (left_knee_angle + right_knee_angle) / 2.0

        # Compute Hip Angles (Shoulder - Hip - Knee)
        left_hip_angle = calculate_angle_3d(l_sh, l_hip, l_knee)
        right_hip_angle = calculate_angle_3d(r_sh, r_hip, r_knee)
        avg_hip_angle = (left_hip_angle + right_hip_angle) / 2.0

        # Compute Torso Inclination (Mid-Shoulder to Mid-Hip vs vertical)
        mid_sh = ((l_sh.x + r_sh.x) / 2.0, (l_sh.y + r_sh.y) / 2.0)
        mid_hip = ((l_hip.x + r_hip.x) / 2.0, (l_hip.y + r_hip.y) / 2.0)
        trunk_inclination = calculate_vertical_angle(mid_sh, mid_hip)

        # Knee Valgus metric (relative normalized width between knees vs hips)
        knee_dist = math.hypot(l_knee.x - r_knee.x, l_knee.y - r_knee.y)
        hip_dist = max(math.hypot(l_hip.x - r_hip.x, l_hip.y - r_hip.y), 1e-4)
        knee_hip_ratio = knee_dist / hip_dist

        # Real-time state machine for repetition counting & phase tracking
        realtime_feedback = []
        rep_completed_this_frame = False
        rep_detail = None

        if self.state == SquatState.STANDING:
            if avg_knee_angle < 155.0:
                self.state = SquatState.DESCENDING
                self.current_rep_min_knee_angle = avg_knee_angle
                self.current_rep_min_hip_angle = avg_hip_angle
                self.current_rep_max_trunk_angle = trunk_inclination
        elif self.state == SquatState.DESCENDING:
            self.current_rep_min_knee_angle = min(self.current_rep_min_knee_angle, avg_knee_angle)
            self.current_rep_min_hip_angle = min(self.current_rep_min_hip_angle, avg_hip_angle)
            self.current_rep_max_trunk_angle = max(self.current_rep_max_trunk_angle, trunk_inclination)

            if avg_knee_angle <= 95.0:
                self.state = SquatState.BOTTOM
            elif avg_knee_angle > self.current_rep_min_knee_angle + 10.0:
                # Early ascent without reaching full depth
                self.state = SquatState.ASCENDING
        elif self.state == SquatState.BOTTOM:
            self.current_rep_min_knee_angle = min(self.current_rep_min_knee_angle, avg_knee_angle)
            self.current_rep_max_trunk_angle = max(self.current_rep_max_trunk_angle, trunk_inclination)

            if avg_knee_angle > 110.0:
                self.state = SquatState.ASCENDING
        elif self.state == SquatState.ASCENDING:
            if avg_knee_angle >= 160.0:
                # Repetition finished! Run form validation
                self.state = SquatState.STANDING
                self.rep_count += 1
                self.total_reps_attempted += 1
                rep_completed_this_frame = True

                form_issues = []
                # Rule 1: Depth validation
                if self.current_rep_min_knee_angle > 105.0:
                    form_issues.append("Shallow depth: Aim for thighs parallel to ground (knee angle ≤ 95°).")
                elif self.current_rep_min_knee_angle <= 95.0:
                    realtime_feedback.append("Excellent squat depth achieved!")

                # Rule 2: Excessive forward trunk lean
                if self.current_rep_max_trunk_angle > 42.0:
                    form_issues.append("Excessive forward lean: Keep chest lifted and core braced.")

                # Rule 3: Knee cave check during ascent
                if knee_hip_ratio < 0.85:
                    form_issues.append("Knee valgus detected: Drive knees outward over middle toes.")

                # Rule 4: Bilateral knee asymmetry
                knee_diff = abs(left_knee_angle - right_knee_angle)
                if knee_diff > 18.0:
                    form_issues.append("Asymmetric knee bend: Distribute weight evenly across both legs.")

                is_correct = len(form_issues) == 0
                if is_correct:
                    self.correct_form_reps += 1
                    form_issues.append("Clean repetition! Perfect form maintained.")

                self.last_rep_form_feedback = form_issues

                rep_detail = {
                    "rep_number": self.rep_count,
                    "min_knee_angle": round(self.current_rep_min_knee_angle, 1),
                    "min_hip_angle": round(self.current_rep_min_hip_angle, 1),
                    "max_trunk_angle": round(self.current_rep_max_trunk_angle, 1),
                    "is_correct": is_correct,
                    "feedback": form_issues
                }
                self.rep_history.append(rep_detail)

        # Real-time cues while in motion
        if self.state in [SquatState.DESCENDING, SquatState.BOTTOM]:
            if avg_knee_angle > 100.0:
                realtime_feedback.append("Going down... push hips back and bend knees.")
            else:
                realtime_feedback.append("Great depth! Now drive up through your midfoot.")
            if trunk_inclination > 42.0:
                realtime_feedback.append("Lift your chest up!")
        elif self.state == SquatState.ASCENDING:
            realtime_feedback.append("Power up! Squeeze glutes at top.")

        accuracy_rate = (self.correct_form_reps / max(1, self.total_reps_attempted)) * 100.0

        return {
            "status": "TRACKING",
            "rep_count": self.rep_count,
            "current_phase": self.state,
            "rep_completed": rep_completed_this_frame,
            "last_rep_detail": rep_detail,
            "accuracy_percentage": round(accuracy_rate, 1),
            "angles": {
                "left_knee": round(left_knee_angle, 1),
                "right_knee": round(right_knee_angle, 1),
                "avg_knee": round(avg_knee_angle, 1),
                "avg_hip": round(avg_hip_angle, 1),
                "trunk_inclination": round(trunk_inclination, 1),
                "knee_hip_ratio": round(knee_hip_ratio, 2)
            },
            "realtime_feedback": realtime_feedback,
            "last_rep_feedback": self.last_rep_form_feedback
        }

    def reset(self):
        """Resets the tracker for a new set."""
        self.state = SquatState.STANDING
        self.rep_count = 0
        self.current_rep_min_knee_angle = 180.0
        self.current_rep_min_hip_angle = 180.0
        self.current_rep_max_trunk_angle = 0.0
        self.last_rep_form_feedback = []
        self.rep_history = []
        self.total_reps_attempted = 0
        self.correct_form_reps = 0
