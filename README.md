# Code Analyzer + Review Tool

A full-stack AI code review application built with Python, HTML, CSS, and JavaScript.
Paste or drop source code and receive a structured technical review powered by Gemini.

## Features

- Explains code logic in clear language
- Detects flaws and risks with severity labeling
- Suggests robustness and maintainability improvements
- Estimates time complexity (overall and per function)
- Recommends optimization opportunities with tradeoffs
- Suggests high-value tests to add
- Supports optional model override from UI

## Tech Stack

- Backend: Python + Flask
- Frontend: HTML + CSS + JavaScript (vanilla)
- AI Model: Gemini (default `gemini-3-flash-preview`)

## Project Structure

```text
backend/
  app.py
  gemini_client.py
  requirements.txt
  tests/
frontend/
  index.html
  styles.css
  app.js
README.md
```

## Getting Started

### 1) Create and activate virtual environment

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2) Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3) Start backend server

```powershell
python app.py
```

Backend runs at `http://127.0.0.1:5000`.

### 4) Open frontend

Open `frontend/index.html` in your browser.

### 5) Analyze code

- Enter `Gemini API Key`
- Optional: set `Model override`
- Paste or drop code file
- Click **Analyze Code**

## API Overview

### `GET /api/health`
Health check endpoint.

### `GET /api/models?gemini_api_key=...&model_override=...`
Returns selected model and candidate models.

### `POST /api/analyze`
Request JSON:

```json
{
  "gemini_api_key": "your-key",
  "model_override": "",
  "filename": "example.py",
  "language": "python",
  "code": "print('hello')"
}
```

## Model Behavior

- Default model is `gemini-3-flash-preview`
- If `model_override` is provided, it is used first
- On quota/rate-limit failure, backend retries and can fall back to other candidate Gemini models

## Run Tests

From `backend`:

```powershell
python -m unittest discover -s tests -v
```

## Developer

Developed by **Shalini Das**.

- LinkedIn: [https://www.linkedin.com/in/shalini-d-b94919320/](https://www.linkedin.com/in/shalini-d-b94919320/)
- GitHub: [https://github.com/dshalini11](https://github.com/dshalini11)
