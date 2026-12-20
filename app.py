import os
import json
import uuid
import random

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify
from groq import Groq

# Load .env from the same directory as app.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

if not GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY is missing. Create a .env file next to app.py "
        "and add GROQ_API_KEY=your_key"
    )

app = Flask(__name__)

client = Groq(api_key=GROQ_API_KEY)

# Per-difficulty rules: seconds per question and base points
DIFFICULTY = {
    "easy":   {"time": 30, "points": 10},
    "medium": {"time": 20, "points": 20},
    "hard":   {"time": 15, "points": 30},
}

# Answers stay on the server so they can't be read from the browser
QUIZZES = {}

ANGLES = [
    "real-world applications", "history and origins", "common misconceptions",
    "surprising facts", "key terminology", "famous people or events",
    "cause and effect", "comparisons", "practical scenarios", "lesser-known details",
]


def build_prompt(topic, difficulty, count):
    seed = uuid.uuid4().hex[:8]
    angles = ", ".join(random.sample(ANGLES, 3))
    return f"""Create {count} UNIQUE multiple-choice quiz questions about "{topic}".
Difficulty: {difficulty}.
Session seed: {seed} (use it to vary your questions; never repeat common textbook questions).
Focus on these angles: {angles}.

Rules:
- Exactly 4 options per question, only one correct.
- Randomize the position of the correct answer.
- Keep questions concise.

Return ONLY JSON in this exact shape:
{{"questions":[{{"question":"...","options":["A","B","C","D"],"answer_index":0,"explanation":"one short sentence"}}]}}"""


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/quiz", methods=["POST"])
def create_quiz():
    data = request.get_json(force=True)
    topic = (data.get("topic") or "General Knowledge").strip()[:80]
    difficulty = data.get("difficulty", "easy")
    count = max(3, min(int(data.get("count", 5)), 15))
    if difficulty not in DIFFICULTY:
        return jsonify(error="Invalid difficulty"), 400

    try:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are a quiz generator that outputs strict JSON only."},
                {"role": "user", "content": build_prompt(topic, difficulty, count)},
            ],
            temperature=1.0,
            response_format={"type": "json_object"},
        )
        raw = json.loads(resp.choices[0].message.content)
        questions = [
            q for q in raw["questions"]
            if len(q.get("options", [])) == 4 and q.get("answer_index") in (0, 1, 2, 3)
        ][:count]
        if not questions:
            raise ValueError("No valid questions returned")
    except Exception as e:
        return jsonify(error=f"Could not generate quiz: {e}"), 500

    quiz_id = uuid.uuid4().hex
    QUIZZES[quiz_id] = {"questions": questions, "difficulty": difficulty,
                        "answered": set(), "score": 0}

    return jsonify(
        quiz_id=quiz_id,
        topic=topic,
        difficulty=difficulty,
        time_per_question=DIFFICULTY[difficulty]["time"],
        questions=[{"question": q["question"], "options": q["options"]} for q in questions],
    )


@app.route("/api/answer", methods=["POST"])
def check_answer():
    data = request.get_json(force=True)
    quiz = QUIZZES.get(data.get("quiz_id"))
    if not quiz:
        return jsonify(error="Quiz not found"), 404

    idx = int(data.get("index", -1))
    choice = int(data.get("choice", -1))  # -1 = timed out
    time_left = max(0, float(data.get("time_left", 0)))

    if idx < 0 or idx >= len(quiz["questions"]) or idx in quiz["answered"]:
        return jsonify(error="Invalid or repeated question"), 400
    quiz["answered"].add(idx)

    q = quiz["questions"][idx]
    rules = DIFFICULTY[quiz["difficulty"]]
    correct = choice == q["answer_index"]
    points = 0
    if correct:
        bonus = round(rules["points"] * 0.5 * min(time_left / rules["time"], 1))
        points = rules["points"] + bonus
        quiz["score"] += points

    return jsonify(
        correct=correct,
        correct_index=q["answer_index"],
        explanation=q.get("explanation", ""),
        points=points,
        score=quiz["score"],
    )


if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes"}
    app.run(debug=debug)
