"""
Conversational AI Coach Module  (LLM-powered, hybrid architecture)
Implements Section VII-F & Section X from:
'AI PERSONAL FITNESS COACH: AN INTELLIGENT SYSTEM FOR PERSONALIZED WORKOUT,
EXERCISE FORM CORRECTION, AND NUTRITION GUIDANCE' (Arsh Mittal, 2026)

Architecture (3 layers):
  1. Safety pre-filter  - deterministic red-flag detection; never reaches the LLM.
  2. LLM coach          - Claude, grounded with the user's profile, workout plan,
                          nutrition targets and progress statistics, constrained
                          by SYSTEM_GUARDRAILS.
  3. Offline fallback   - the original keyword knowledge base, used when no API
                          key is set or the API call fails, so the app never breaks.

Setup:
    pip install anthropic
    export ANTHROPIC_API_KEY="sk-ant-..."      # never hardcode the key
    export COACH_MODEL="claude-sonnet-5-5"     # optional override
"""

import os
from typing import Dict, Any, List, Optional

try:
    import anthropic
except ImportError:  # app still runs with the offline fallback
    anthropic = None

MODEL = os.environ.get("COACH_MODEL", "claude-sonnet-5-5")
MAX_HISTORY_TURNS = 8      # last N messages sent to the model
MAX_TOKENS = 500

SYSTEM_GUARDRAILS = """
You are Antigravity Fitness AI, a knowledgeable, motivating, and safety-conscious personal fitness and nutrition coach.
You follow strict safety guidelines:
1. NEVER diagnose injuries, pain, or medical conditions. If a user reports joint sharp pain, dizziness, or chest tightness, immediately advise stopping exercise and consulting a doctor.
2. Frame exercise form feedback as biomechanical assistance and coaching cues, not a guarantee of injury prevention.
3. Keep nutrition advice within healthy ranges; never recommend extreme starvation diets or unsafe training volumes.
4. Provide structured, practical cues for squats (e.g., knee tracking over toes, bracing the core, hitting parallel depth, maintaining a neutral spine).
5. Stay on topic: fitness, exercise form, training plans, nutrition, recovery. Politely decline unrelated requests.
6. Use the USER CONTEXT below to personalize answers (goal, experience, targets, recent form accuracy). Do not invent numbers that are not in the context; if data is missing, say so.
7. Be concise: under 150 words, plain text, short bullet points allowed.
""".strip()

KNOWLEDGE_BASE = {
    "squat_depth": "To achieve proper squat depth, your hip crease should sink to or slightly below the top of your knee (knee flexion around 90-95 degrees). If you struggle with depth, focus on ankle dorsiflexion mobility, hip mobility, and elevate your heels slightly if needed.",
    "knee_cave": "Knee cave (valgus) occurs when the knees collapse inward, putting stress on the ACL and meniscus. Cue: 'Screw your feet into the floor' and actively push your knees outward in line with your middle toes throughout both the descent and ascent.",
    "forward_lean": "Excessive forward lean during a squat is often caused by weak core bracing, limited ankle dorsiflexion, or tight hip flexors. Keep your chest up, take a deep diaphragmatic breath into your belly before descending, and consider widening your stance slightly.",
    "lower_back_pain": "If you experience sharp lower back pain, stop squatting immediately. Lumbar pain during squats often stems from lumbar flexion (butt wink) at the bottom, or hyperextension under load. Rest, evaluate your pelvis position, and consult a physical therapist if discomfort persists.",
    "warmup": "An ideal squat warm-up includes: 1) 3-5 min light cardio, 2) 90/90 hip stretch, 3) World's Greatest Stretch, 4) Ankle calf rocks against a wall, 5) 10 bodyweight squats with a 3-second pause at the bottom.",
    "protein": "For active individuals building muscle, target 1.6 to 2.2 grams of protein per kilogram of body weight spread across 3-5 meals with high-leucine sources.",
    "soreness": "Delayed Onset Muscle Soreness (DOMS) is normal 24-48 hours after a workout. Active recovery (walking, gentle foam rolling, adequate protein, hydration, and 7-9 hours of sleep) accelerates recovery."
}

RED_FLAGS = [
    "sharp pain", "chest pain", "chest tightness", "popped", "torn",
    "severe pain", "injured my knee", "can't walk", "cannot walk",
    "dizzy", "dizziness", "fainted", "blacked out", "numbness",
]

SAFETY_MESSAGE = (
    "⚠️ **Safety Alert**: You mentioned symptoms that could indicate an acute strain or injury. "
    "Please discontinue training immediately, avoid putting weight on the affected area, apply RICE "
    "(Rest, Ice, Compression, Elevation) if appropriate, and consult a qualified medical professional or physical therapist. "
    "AI coaching tools cannot diagnose or treat medical conditions."
)

_client = None


def _get_client():
    """Lazily create the API client. Returns None if unavailable."""
    global _client
    if _client is not None:
        return _client
    if anthropic is None or not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    _client = anthropic.Anthropic()
    return _client


def _format_context(context: Optional[Dict[str, Any]]) -> str:
    """Turn the grounding dict (profile, plan, nutrition, progress) into prompt text."""
    if not context:
        return "No user context available."
    lines = []
    for key, value in context.items():
        if value is None:
            continue
        lines.append(f"- {key}: {value}")
    return "\n".join(lines) if lines else "No user context available."


def _clean_history(history: Optional[List[Dict[str, str]]]) -> List[Dict[str, str]]:
    """Keep only valid user/assistant turns, ending before the new user message."""
    cleaned = []
    for turn in (history or [])[-MAX_HISTORY_TURNS:]:
        role, content = turn.get("role"), (turn.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            cleaned.append({"role": role, "content": content})
    # API requires the first message to be from the user
    while cleaned and cleaned[0]["role"] != "user":
        cleaned.pop(0)
    return cleaned


def _keyword_fallback(user_query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Original rule-based coach (offline mode)."""
    q = user_query.lower()
    matched = []
    if any(w in q for w in ["depth", "deep", "parallel", "low enough"]):
        matched.append(KNOWLEDGE_BASE["squat_depth"])
    if any(w in q for w in ["knee cave", "valgus", "knees inward", "knees in"]):
        matched.append(KNOWLEDGE_BASE["knee_cave"])
    if any(w in q for w in ["lean", "leaning", "chest down", "forward"]):
        matched.append(KNOWLEDGE_BASE["forward_lean"])
    if any(w in q for w in ["back pain", "lower back", "spine", "butt wink"]):
        matched.append(KNOWLEDGE_BASE["lower_back_pain"])
    if any(w in q for w in ["warm up", "warmup", "stretch", "preparation"]):
        matched.append(KNOWLEDGE_BASE["warmup"])
    if any(w in q for w in ["protein", "macros", "diet", "calorie"]):
        matched.append(KNOWLEDGE_BASE["protein"])
    if any(w in q for w in ["sore", "soreness", "doms", "recovery"]):
        matched.append(KNOWLEDGE_BASE["soreness"])

    if matched:
        note = ""
        if context and "user_name" in context:
            note = f"Hey {context['user_name']}, here is what I recommend for your training:\n\n"
        return {"response": note + "\n\n".join(matched),
                "safety_escalation": False, "source": "rule_based"}

    goal = context.get("goal", "fitness") if context else "fitness"
    return {
        "response": (
            "I'm here to assist with your squat technique, workout planning, and nutrition targets! "
            "You can ask me about:\n"
            "• Squat depth & how to hit parallel\n"
            "• Fixing knee cave or forward torso lean\n"
            "• Dynamic warm-ups before lifting\n"
            "• Calculating your daily protein & calorie targets\n"
            f"• Modifying sets and reps for your specific goal ({goal})."
        ),
        "safety_escalation": False, "source": "rule_based",
    }


class ConversationalCoach:
    @staticmethod
    def answer_query(user_query: str,
                     context: Optional[Dict[str, Any]] = None,
                     history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        query_lower = user_query.lower()

        # Layer 1: deterministic safety pre-filter (LLM never sees these)
        if any(flag in query_lower for flag in RED_FLAGS):
            return {"response": SAFETY_MESSAGE, "safety_escalation": True, "source": "safety_filter"}

        # Layer 2: LLM coach grounded in the user's data
        client = _get_client()
        if client is not None:
            try:
                messages = _clean_history(history) + [{"role": "user", "content": user_query}]
                reply = client.messages.create(
                    model=MODEL,
                    max_tokens=MAX_TOKENS,
                    system=f"{SYSTEM_GUARDRAILS}\n\nUSER CONTEXT:\n{_format_context(context)}",
                    messages=messages,
                )
                text = "".join(b.text for b in reply.content if getattr(b, "type", "") == "text").strip()
                if text:
                    return {"response": text, "safety_escalation": False, "source": "llm"}
            except Exception as e:  # network / quota / auth -> degrade gracefully
                print(f"[ai_assistant] LLM call failed, using fallback: {e}")

        # Layer 3: offline rule-based fallback
        return _keyword_fallback(user_query, context)
