"""
Progress Tracking and Persistence Module
Implements Section V, VII & VIII from:
'AI PERSONAL FITNESS COACH: AN INTELLIGENT SYSTEM FOR PERSONALIZED WORKOUT,
EXERCISE FORM CORRECTION, AND NUTRITION GUIDANCE' (Arsh Mittal, 2026)
"""

import sqlite3
import json
import os
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional

DB_FILE = os.path.join(os.path.dirname(__file__), "fitness_coach.db")

def hash_password(password: str) -> str:
    return hashlib.sha256(f"agy_salt_{password}".encode("utf-8")).hexdigest()

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    # Seed default user if empty
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
        INSERT INTO users (username, password_hash, full_name, created_at)
        VALUES (?, ?, ?, ?)
        """, ("arsh", hash_password("fitness2026"), "Arsh Mittal", datetime.now().isoformat()))

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workout_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        exercise_id TEXT NOT NULL,
        exercise_name TEXT NOT NULL,
        total_reps INTEGER NOT NULL,
        clean_reps INTEGER NOT NULL,
        form_accuracy_pct REAL NOT NULL,
        avg_knee_depth REAL NOT NULL,
        duration_seconds INTEGER NOT NULL,
        feedback_summary TEXT,
        rep_details_json TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        name TEXT,
        age INTEGER,
        gender TEXT,
        height_cm REAL,
        weight_kg REAL,
        goal TEXT,
        experience TEXT,
        equipment TEXT,
        activity_level TEXT
    )
    """)

    conn.commit()
    conn.close()

# Initialize DB on module import
init_db()

class ProgressTracker:
    @staticmethod
    def register_user(username: str, password: str, full_name: str) -> Dict[str, Any]:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        username = username.strip().lower()
        if not username or not password:
            conn.close()
            return {"success": False, "message": "Username and password are required"}

        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            conn.close()
            return {"success": False, "message": "Username already taken. Please choose another or login."}

        pw_hash = hash_password(password)
        now_iso = datetime.now().isoformat()
        cursor.execute("""
        INSERT INTO users (username, password_hash, full_name, created_at)
        VALUES (?, ?, ?, ?)
        """, (username, pw_hash, full_name.strip() or username, now_iso))

        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return {
            "success": True,
            "user": {
                "id": user_id,
                "username": username,
                "full_name": full_name.strip() or username
            }
        }

    @staticmethod
    def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        username = username.strip().lower()
        pw_hash = hash_password(password)

        cursor.execute("SELECT id, username, full_name FROM users WHERE username = ? AND password_hash = ?", (username, pw_hash))
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                "id": row["id"],
                "username": row["username"],
                "full_name": row["full_name"]
            }
        return None

    @staticmethod
    def log_workout_session(session_data: Dict[str, Any]) -> int:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()

        timestamp = session_data.get("timestamp", datetime.now().isoformat())
        exercise_id = session_data.get("exercise_id", "bodyweight_squat")
        exercise_name = session_data.get("exercise_name", "Bodyweight Squat")
        total_reps = session_data.get("total_reps", 0)
        clean_reps = session_data.get("clean_reps", 0)
        form_accuracy = session_data.get("form_accuracy_pct", 0.0)
        avg_knee_depth = session_data.get("avg_knee_depth", 0.0)
        duration_sec = session_data.get("duration_seconds", 0)
        feedback_summary = json.dumps(session_data.get("feedback_summary", []))
        rep_details = json.dumps(session_data.get("rep_details", []))

        cursor.execute("""
        INSERT INTO workout_sessions (
            timestamp, exercise_id, exercise_name, total_reps, clean_reps,
            form_accuracy_pct, avg_knee_depth, duration_seconds, feedback_summary, rep_details_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            timestamp, exercise_id, exercise_name, total_reps, clean_reps,
            form_accuracy, avg_knee_depth, duration_sec, feedback_summary, rep_details
        ))

        session_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return session_id

    @staticmethod
    def get_session_history(limit: int = 15) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM workout_sessions ORDER BY id DESC LIMIT ?
        """, (limit,))

        rows = cursor.fetchall()
        sessions = []
        for row in rows:
            sessions.append({
                "id": row["id"],
                "timestamp": row["timestamp"],
                "exercise_id": row["exercise_id"],
                "exercise_name": row["exercise_name"],
                "total_reps": row["total_reps"],
                "clean_reps": row["clean_reps"],
                "form_accuracy_pct": row["form_accuracy_pct"],
                "avg_knee_depth": row["avg_knee_depth"],
                "duration_seconds": row["duration_seconds"],
                "feedback_summary": json.loads(row["feedback_summary"]) if row["feedback_summary"] else [],
                "rep_details": json.loads(row["rep_details_json"]) if row["rep_details_json"] else []
            })
        conn.close()
        return sessions

    @staticmethod
    def get_summary_statistics() -> Dict[str, Any]:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()

        cursor.execute("""
        SELECT
            COUNT(*) as total_sessions,
            COALESCE(SUM(total_reps), 0) as lifetime_reps,
            COALESCE(AVG(form_accuracy_pct), 0.0) as overall_accuracy,
            COALESCE(AVG(avg_knee_depth), 0.0) as overall_avg_depth,
            COALESCE(SUM(duration_seconds), 0) as total_workout_time_sec
        FROM workout_sessions
        """)

        row = cursor.fetchone()
        conn.close()

        return {
            "total_sessions": row[0],
            "lifetime_reps": row[1],
            "overall_accuracy_pct": round(row[2], 1),
            "overall_avg_depth_deg": round(row[3], 1),
            "total_workout_time_min": round(row[4] / 60.0, 1)
        }
