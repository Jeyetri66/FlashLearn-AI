

import os
import json
import re

from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

client = genai.Client(api_key=api_key) if api_key else None


def extract_json(text):
    """Extract a JSON array from Gemini's response."""

    text = (text or "").strip()

    # Remove Markdown code fences
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    # Find the JSON array if extra text is present
    start = text.find("[")
    end = text.rfind("]")

    if start == -1 or end == -1 or end < start:
        raise ValueError("Gemini did not return a JSON question list.")

    return json.loads(text[start:end + 1])


def validate_questions(data):

    if not isinstance(data, list):
        return []

    valid_cards = []

    for card in data:

        if not isinstance(card, dict):
            continue

        question = card.get("question")
        options = card.get("options")
        correct_answer = card.get("correct_answer")
        difficulty = card.get("difficulty")
        explanation = card.get("explanation", "")

        if not isinstance(question, str) or not question.strip():
            continue

        if not isinstance(options, list) or len(options) != 4:
            continue

        if not all(isinstance(option, str) and option.strip() for option in options):
            continue

        if len(set(options)) != 4:
            continue

        if not isinstance(correct_answer, str):
            continue

        if correct_answer not in options:
            continue

        if difficulty not in ["Easy", "Medium", "Hard"]:
            difficulty = "Medium"

        if not isinstance(explanation, str):
            explanation = ""

        valid_cards.append({
            "question": question.strip(),
            "options": options,
            "correct_answer": correct_answer,
            "explanation": explanation,
            "difficulty": difficulty
        })

    return valid_cards


def generate_flashcards(
    topic,
    recommended_difficulty="Medium",
    number_of_questions=5
):

    if client is None:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Check your .env file."
        )

    if not isinstance(number_of_questions, int) or number_of_questions not in [5, 10, 15, 20]:
        raise ValueError("Choose 5, 10, 15 or 20 questions.")

    prompt = f"""
Generate exactly {number_of_questions} unique MCQs about: {topic}.

Target learner: College student.
Difficulty: {recommended_difficulty}.

Each question must have:
- One clear question.
- Exactly four different options.
- Exactly one correct answer.
- A short explanation.
- Difficulty: Easy, Medium or Hard.

Return a JSON array with this exact structure:

[
  {{
    "question": "What is ...?",
    "options": [
      "First option",
      "Second option",
      "Third option",
      "Fourth option"
    ],
    "correct_answer": "First option",
    "explanation": "This is correct because ...",
    "difficulty": "Medium"
  }}
]

Important:
- Generate exactly {number_of_questions} objects.
- correct_answer must exactly match one option.
- Do not include Markdown.
- Do not include text before or after the JSON array.
"""

    last_error = None

    # Retry once if the response is incomplete or invalid
    for attempt in range(2):

        try:

            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.3,
                    max_output_tokens=8192
                )
            )

            response_text = response.text

            if not response_text:
                raise ValueError("Gemini returned an empty response.")

            data = extract_json(response_text)

            valid_cards = validate_questions(data)

            if len(valid_cards) >= number_of_questions:
                return valid_cards[:number_of_questions]

            last_error = (
                f"Gemini returned {len(valid_cards)} valid questions, "
                f"but {number_of_questions} were requested."
            )

        except Exception as error:

            last_error = str(error)
            print("Gemini generation attempt failed:", last_error)

    raise RuntimeError(
        "Could not generate the requested number of valid questions. "
        f"Details: {last_error}"
    )
