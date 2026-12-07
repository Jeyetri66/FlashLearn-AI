# FlashLearn AI

An AI-powered adaptive learning platform built with Flask, SQLite and the Google Gemini API.

## Features
- Generate 5, 10, 15 or 20 MCQs on a topic.
- Choose Easy, Medium or Hard difficulty.
- AI-generated explanations for answers.
- Server-side answer validation (the browser does not decide correctness).
- Confidence tracking and response-time recording.
- Spaced repetition intervals: Again (10 minutes), Hard (1 day), Good (3 days), Easy (7 days).
- Due-review page for new and due cards.
- Topic accuracy, weak-topic recommendations and progress dashboard.
- Safe SQLite migrations that preserve existing flashcards and study records.

## Setup (Windows PowerShell)
1. Extract the ZIP and open the inner `FlashLearn-AI` folder in VS Code (the folder containing `app.py`).
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and add your Gemini API key. Do not share or commit `.env`.
5. Run:
   ```powershell
   python app.py
   ```
6. Visit http://127.0.0.1:5000

## Pages
- `/` Generate and answer MCQs.
- `/flashcards` Browse saved cards.
- `/review` Study new or due cards.
- `/progress` View learning statistics.

## Configuration
Set `GEMINI_MODEL` in `.env` to a model currently available to your Google AI Studio API key. The default is `gemini-2.5-flash`. Temporary Gemini 503/429 errors are retried up to three times.

The SQLite database is stored at `database/flashlearn.db`. Do not delete this file if you want to keep your saved cards and study history.

## Important
This is a single-user local project. Authentication and multi-user account separation are not included in this version. The spaced-repetition intervals are a simple configurable schedule, not a full implementation of SM-2.
