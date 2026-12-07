import sqlite3
import os
import json
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database", "flashlearn.db")


def get_connection():
    os.makedirs(os.path.dirname(DATABASE), exist_ok=True)
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS flashcards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT,
                options TEXT,
                correct_answer TEXT,
                difficulty TEXT NOT NULL,
                explanation TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS study_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                flashcard_id INTEGER NOT NULL,
                result TEXT NOT NULL,
                confidence INTEGER DEFAULT 2,
                response_time REAL DEFAULT 0,
                reviewed_at TEXT NOT NULL,
                next_review TEXT NOT NULL,
                FOREIGN KEY (flashcard_id) REFERENCES flashcards(id)
            )
        """)

        # Safe schema migrations: preserve existing flashcards and study history.
        flashcard_columns = {row["name"] for row in cursor.execute("PRAGMA table_info(flashcards)")}
        if "explanation" not in flashcard_columns:
            cursor.execute("ALTER TABLE flashcards ADD COLUMN explanation TEXT DEFAULT ''")

        study_columns = {row["name"] for row in cursor.execute("PRAGMA table_info(study_records)")}
        if "is_correct" not in study_columns:
            cursor.execute("ALTER TABLE study_records ADD COLUMN is_correct INTEGER")
        if "study_rating" not in study_columns:
            cursor.execute("ALTER TABLE study_records ADD COLUMN study_rating TEXT")


def save_flashcards(topic, flashcards):
    saved_cards = []
    with get_connection() as connection:
        cursor = connection.cursor()
        for card in flashcards:
            options = card.get("options", [])
            correct_answer = card.get("correct_answer", "")
            cursor.execute("""
                INSERT INTO flashcards
                (topic, question, answer, options, correct_answer, difficulty, explanation, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                topic, card["question"], correct_answer, json.dumps(options),
                correct_answer, card.get("difficulty", "Medium"),
                card.get("explanation", ""),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))
            saved = dict(card)
            saved["id"] = cursor.lastrowid
            saved["topic"] = topic
            saved_cards.append(saved)
    return saved_cards


def _row_to_card(row):
    card = dict(row)
    try:
        card["options"] = json.loads(card.get("options") or "[]")
    except (TypeError, json.JSONDecodeError):
        card["options"] = []
    return card


def get_flashcards():
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM flashcards ORDER BY id DESC").fetchall()
    return [_row_to_card(row) for row in rows]


def get_flashcard_by_id(flashcard_id):
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM flashcards WHERE id = ?", (flashcard_id,)).fetchone()
    return _row_to_card(row) if row else None


def save_study_record(flashcard_id, is_correct, study_rating, confidence, response_time):
    now = datetime.now()
    intervals = {
        "Again": timedelta(minutes=10),
        "Hard": timedelta(days=1),
        "Good": timedelta(days=3),
        "Easy": timedelta(days=7)
    }
    next_review = now + intervals[study_rating]
    result = "Correct" if is_correct else "Incorrect"

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO study_records
            (flashcard_id, result, confidence, response_time, reviewed_at,
             next_review, is_correct, study_rating)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            flashcard_id, result, confidence, response_time,
            now.strftime("%Y-%m-%d %H:%M:%S"),
            next_review.strftime("%Y-%m-%d %H:%M:%S"),
            1 if is_correct else 0, study_rating
        ))
    return next_review


def get_study_stats():
    with get_connection() as connection:
        row = connection.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct,
                   COUNT(DISTINCT flashcard_id) AS studied,
                   AVG(confidence) AS avg_confidence,
                   AVG(response_time) AS avg_time
            FROM study_records
        """).fetchone()

    total = row["total"] or 0
    correct = row["correct"] or 0
    return {
        "total_attempts": total,
        "correct": correct,
        "accuracy": round(correct / total * 100, 1) if total else 0,
        "cards_studied": row["studied"] or 0,
        "avg_confidence": round(row["avg_confidence"] or 0, 1),
        "avg_response_time": round(row["avg_time"] or 0, 1)
    }


def get_topic_performance():
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT f.topic AS topic,
                   COUNT(s.id) AS attempts,
                   SUM(CASE WHEN s.is_correct = 1 THEN 1 ELSE 0 END) AS correct,
                   AVG(s.confidence) AS confidence,
                   AVG(s.response_time) AS response_time
            FROM study_records s
            JOIN flashcards f ON s.flashcard_id = f.id
            GROUP BY f.topic
            ORDER BY attempts DESC
        """).fetchall()

    results = []
    for row in rows:
        attempts = row["attempts"] or 0
        correct = row["correct"] or 0
        accuracy = round(correct / attempts * 100, 1) if attempts else 0
        status = "Weak" if accuracy < 60 else "Needs Practice" if accuracy < 80 else "Strong"
        results.append({
            "topic": row["topic"],
            "attempts": attempts,
            "correct": correct,
            "accuracy": accuracy,
            "confidence": round(row["confidence"] or 0, 1),
            "response_time": round(row["response_time"] or 0, 1),
            "status": status
        })
    return results


def get_weak_topics():
    return [topic for topic in get_topic_performance() if topic["accuracy"] < 60]


def get_learning_recommendation():
    topics = get_topic_performance()
    if not topics:
        return {
            "title": "Start Learning",
            "message": "Generate and study flashcards to receive personalized recommendations.",
            "topic": None
        }

    weakest = min(topics, key=lambda item: item["accuracy"])
    topic, accuracy = weakest["topic"], weakest["accuracy"]
    if accuracy < 40:
        message = f"Your accuracy in {topic} is {accuracy}%. Revise the fundamentals and retry these questions."
    elif accuracy < 60:
        message = f"{topic} needs more practice. Review the topic and try another set of questions."
    elif accuracy < 80:
        message = f"You are improving in {topic}. Continue practicing to strengthen your understanding."
    else:
        message = f"You are performing well in {topic}. Try more challenging questions."
    return {"title": "Recommended Next Topic", "message": message, "topic": topic}



def get_due_flashcards(limit=100):
    """Return cards that have never been reviewed or are due for review."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT f.*,
                   (SELECT MAX(s.next_review) FROM study_records s
                    WHERE s.flashcard_id = f.id) AS next_review
            FROM flashcards f
            WHERE NOT EXISTS (
                SELECT 1 FROM study_records s
                WHERE s.flashcard_id = f.id
            )
            OR (
                SELECT MAX(s.next_review) FROM study_records s
                WHERE s.flashcard_id = f.id
            ) <= ?
            ORDER BY next_review IS NOT NULL, next_review ASC, f.id DESC
            LIMIT ?
        """, (now, limit)).fetchall()
    return [_row_to_card(row) for row in rows]
