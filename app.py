
import os

from flask import Flask, render_template, request, jsonify

from ai_service import generate_flashcards

from database import (
    init_db,
    save_flashcards,
    save_study_record,
    get_study_stats,
    get_topic_performance,
    get_weak_topics,
    get_learning_recommendation,
    get_flashcards,
    get_flashcard_by_id,
    get_due_flashcards
)


# Initialize Flask application
app = Flask(__name__)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "development-only-change-before-deployment"
)

# Initialize database without deleting existing records
init_db()


# --------------------------------------------------
# HOME PAGE - GENERATE AI FLASHCARDS
# --------------------------------------------------

@app.route("/", methods=["GET", "POST"])
def home():

    flashcards = []
    topic = ""
    error = None

    question_count = 5
    difficulty = "Medium"

    if request.method == "POST":

        topic = request.form.get("topic", "").strip()

        try:
            question_count = int(
                request.form.get("question_count", 5)
            )
        except (TypeError, ValueError):
            question_count = 5

        difficulty = request.form.get(
            "difficulty", "Medium"
        )

        # Validate user input
        if not topic:

            error = "Please enter a topic."

        elif len(topic) > 100:

            error = "Please keep the topic under 100 characters."

        elif question_count not in [5, 10, 15, 20]:

            error = "Choose 5, 10, 15 or 20 questions."

        elif difficulty not in ["Easy", "Medium", "Hard"]:

            error = "Please choose a valid difficulty."

        else:

            try:

                # Correct argument order:
                # topic, difficulty, number of questions
                generated = generate_flashcards(
                    topic,
                    difficulty,
                    question_count
                )

                if generated:

                    flashcards = save_flashcards(
                        topic,
                        generated
                    )

                else:

                    error = "No valid questions were generated. Please try again."

            except Exception as exc:

                app.logger.exception(
                    "Flashcard generation failed"
                )

                error = (
                    "Unable to generate questions. "
                    "Please check your Gemini API key, model name "
                    "and internet connection."
                )

                print("Generation error:", str(exc))

    return render_template(
        "index.html",
        flashcards=flashcards,
        topic=topic,
        error=error,
        question_count=question_count,
        difficulty=difficulty
    )


# --------------------------------------------------
# MY FLASHCARDS PAGE
# --------------------------------------------------

@app.route("/flashcards")
def my_flashcards():

    cards = get_flashcards()

    return render_template(
        "flashcards.html",
        flashcards=cards,
        review_mode=False
    )


# --------------------------------------------------
# DUE REVIEWS PAGE
# --------------------------------------------------

@app.route("/review")
def review():

    due_cards = get_due_flashcards()

    return render_template(
        "flashcards.html",
        flashcards=due_cards,
        review_mode=True
    )


# --------------------------------------------------
# CHECK ANSWER
# --------------------------------------------------

@app.route("/check-answer", methods=["POST"])
def check_answer():

    data = request.get_json(silent=True) or {}

    try:

        flashcard_id = int(data.get("flashcard_id"))

        selected_answer = data.get("selected_answer")

        if not isinstance(selected_answer, str) or not selected_answer:

            raise ValueError("Please select an answer.")

        card = get_flashcard_by_id(flashcard_id)

        if not card:

            return jsonify(
                success=False,
                message="Flashcard not found."
            ), 404

        is_correct = (
            selected_answer.strip()
            == (card.get("correct_answer") or "").strip()
        )

        return jsonify(
            success=True,
            is_correct=is_correct,
            correct_answer=card.get("correct_answer"),
            explanation=card.get("explanation", "")
        )

    except (TypeError, ValueError) as exc:

        return jsonify(
            success=False,
            message=str(exc)
        ), 400


# --------------------------------------------------
# SAVE STUDY PROGRESS
# --------------------------------------------------

@app.route("/study", methods=["POST"])
def study():

    data = request.get_json(silent=True) or {}

    try:

        flashcard_id = int(data.get("flashcard_id"))

        selected_answer = data.get("selected_answer")

        rating = data.get("study_rating")

        confidence = int(
            data.get("confidence", 2)
        )

        response_time = float(
            data.get("response_time", 0)
        )

        # Validate answer
        if not isinstance(selected_answer, str) or not selected_answer:

            raise ValueError("Please select an answer.")

        # Validate study rating
        if rating not in ["Again", "Hard", "Good", "Easy"]:

            raise ValueError("Choose a valid study rating.")

        # Validate confidence
        if confidence not in [1, 2, 3]:

            raise ValueError(
                "Confidence must be Low, Medium or High."
            )

        # Validate response time
        if not 0 <= response_time <= 86400:

            raise ValueError("Invalid response time.")

        # Find flashcard
        card = get_flashcard_by_id(flashcard_id)

        if not card:

            return jsonify(
                success=False,
                message="Flashcard not found."
            ), 404

        # Calculate correctness on the server
        is_correct = (
            selected_answer.strip()
            == (card.get("correct_answer") or "").strip()
        )

        # Save study record
        next_review = save_study_record(
            flashcard_id,
            is_correct,
            rating,
            confidence,
            response_time
        )

        return jsonify(
            success=True,
            is_correct=is_correct,
            correct_answer=card.get("correct_answer"),
            explanation=card.get("explanation", ""),
            message="Your study response has been saved.",
            next_review=next_review.strftime("%Y-%m-%d %H:%M")
        )

    except (TypeError, ValueError) as exc:

        return jsonify(
            success=False,
            message=str(exc)
        ), 400

    except Exception:

        app.logger.exception(
            "Could not save study record"
        )

        return jsonify(
            success=False,
            message="Unable to save your response. Please try again."
        ), 500


# --------------------------------------------------
# PROGRESS DASHBOARD
# --------------------------------------------------

@app.route("/progress")
def progress():

    stats = get_study_stats()

    topics = get_topic_performance()

    weak_topics = get_weak_topics()

    recommendation = get_learning_recommendation()

    due_count = len(get_due_flashcards())

    return render_template(
        "progress.html",
        stats=stats,
        topics=topics,
        weak_topics=weak_topics,
        recommendation=recommendation,
        due_count=due_count
    )


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=True
    )
