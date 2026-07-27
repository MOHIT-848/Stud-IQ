from flask import Flask, jsonify, request
import json
import random
import os
from flask_cors import CORS
import webbrowser
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
CORS(app)

# Load data
def load_questions():
    with open(r"D:\hackathon\studiq\question.json") as f:
        return json.load(f)

def load_performance():
    with open(os.path.join(BASE_DIR, r"D:\hackathon\studiq\performance.json")) as f:
        return json.load(f)

def save_performance(data):
    with open(os.path.join(BASE_DIR, r"D:\hackathon\studiq\performance.json"), "w") as f:
        json.dump(data, f, indent=4)       
# -------------------------------
# AI LOGIC
# -------------------------------

def detect_gaps(performance):
    gaps = []

    for topic, data in performance.items():
        if data["attempted"] == 0:
            continue

        accuracy = data["correct"] / data["attempted"]
        speed = data["avg_time"] if data["avg_time"] > 0 else 1

        score = (accuracy * 0.7) + (1/speed * 0.3)

        if score < 0.5:
            gaps.append({
                "topic": topic,
                "score": score
            })

    return gaps

def get_difficulty(score):
    if score < 0.3:
        return "easy"
    elif score < 0.6:
        return "medium"
    return "hard"

def recommend_questions():
    questions = load_questions()
    performance = load_performance()

    gaps = detect_gaps(performance)
    recommended = []

    for gap in gaps:
        topic = gap["topic"]
        level = get_difficulty(gap["score"])

        filtered = [
            q for q in questions
            if q["topic"] == topic and q["difficulty"] == level
        ]

        if filtered:
            recommended.append(random.choice(filtered))

    return recommended, gaps

def generate_explanation(gaps, performance):
    output = []

    for gap in gaps:
        topic = gap["topic"]
        data = performance[topic]

        acc = data["correct"] / data["attempted"]

        output.append({
            "topic": topic,
            "message": f"Weak in {topic} (Accuracy {acc*100:.1f}%). Practice recommended."
        })

    return output

# -------------------------------
# API ROUTES
# -------------------------------

from flask import render_template

@app.route("/")
def home():
    return render_template("ui.html")

@app.route("/question", methods=["GET"])
def get_question():
    questions = load_questions()
    return jsonify(random.choice(questions))

@app.route("/recommend", methods=["GET"])
def recommend():
    performance = load_performance()
    rec, gaps = recommend_questions()
    explanation = generate_explanation(gaps, performance)

    return jsonify({
        "recommended": rec,
        "analysis": explanation
    })

# Update performance after answer
@app.route("/submit", methods=["POST"])
def submit():
    data = request.json

    topic = data["topic"]
    correct = data["correct"]
    time_taken = data["time"]

    performance = load_performance()

    if topic not in performance:
        performance[topic] = {"attempted": 0, "correct": 0, "avg_time": 0}

    perf = performance[topic]

    perf["attempted"] += 1
    if correct:
        perf["correct"] += 1

    # better avg time calculation
    if perf["attempted"] == 1:
        perf["avg_time"] = time_taken
    else:
        perf["avg_time"] = (
            (perf["avg_time"] * (perf["attempted"] - 1)) + time_taken
        ) / perf["attempted"]

    save_performance(performance)

    return jsonify({"message": "Updated"})

# -------------------------------

if __name__ == "__main__":
    webbrowser.open(r"D:\hackathon\studiq\ui.html")  # or full path
    app.run(debug=True)