# CareerAI — AI-Based Career Recommendation Platform

A student project prototype combining a React/Vite interface and FastAPI services with resume text extraction, skill phrase matching, semantic similarity and explainable weighted career ranking.

## Implemented features
- Multi-step student profile assessment and career dashboard.
- Resume text extraction from PDF (PyMuPDF), DOCX (python-docx), and TXT.
- OCR attempt for scanned PDF pages using Tesseract (requires a separate local Tesseract installation).
- Skill mention extraction using spaCy PhraseMatcher and a regex/alias dictionary.
- Semantic profile-to-career similarity using Sentence Transformers `all-MiniLM-L6-v2` when installed and its model weights are available.
- TF-IDF + cosine similarity fallback if Sentence Transformers cannot load.
- Weighted career ranking, skill-gap comparison, JSON career knowledge base and roadmap.
- Profile-aware CareerAI Coach chat interface (`/agent`) for explainable matches, skill-gap analysis and roadmap guidance.
- Optional Groq-powered grounded responses via `GROQ_API_KEY`; without a key, the assistant uses deterministic tools and the JSON career knowledge base.
- FastAPI Swagger documentation and service health endpoint.

## Important limitations
This is an explainable student prototype, not a validated hiring predictor. Its match score is not a probability or model-accuracy metric. Resume skill extraction is heuristic and should be verified. The project does not include a trained career-prediction model or persistent user database. The CareerAI Coach is grounded in the profile and career knowledge base; optional LLM responses require a Groq API key. The PPT describes a chatbot as future work. The Sentence Transformers model may need a one-time download.

## Requirements
- Python 3.10+ (3.11 recommended)
- Node.js 18+ and npm
- Optional: Tesseract OCR executable for scanned/image-only PDF resumes
- Optional but recommended for actual dense sentence embeddings: network access on first model download

## Run in VS Code on Windows
Extract the ZIP and open `career-recommendation-platform` as the VS Code folder.

### 1. Backend
Double-click `START_BACKEND.bat`, or use a terminal:
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
Backend: http://127.0.0.1:8000  
Swagger/API docs: http://127.0.0.1:8000/docs  
Health check: http://127.0.0.1:8000/api/health

### 2. Enable Sentence Transformers (recommended)
After the backend has been started once, you can double-click `INSTALL_AI_MODEL.bat`, or activate `.venv` and run:
```powershell
python -m pip install -r requirements-ai.txt
```
The first recommendation request may download `all-MiniLM-L6-v2`. If this package or model is unavailable, the service automatically falls back to TF-IDF cosine similarity and identifies the method in the response.

### 3. Optional conversational AI (Groq)
The CareerAI Coach works without an API key using the project's recommendation engine and career knowledge base. To enable more natural, multi-turn answers, set a Groq key in the environment before starting the backend:

```powershell
$env:GROQ_API_KEY="your_groq_api_key"
# Optional model override; default is llama-3.3-70b-versatile
$env:GROQ_MODEL="llama-3.3-70b-versatile"
python -m uvicorn app.main:app --reload
```

Keep the key private; do not commit it to Git or place it in frontend code. The agent sends a limited profile context and career knowledge-base data to Groq when configured. If the call fails, it automatically falls back to local knowledge-base tools. Open `/agent` in the frontend to chat.

### 4. Frontend
Double-click `START_FRONTEND.bat`, or:
```powershell
cd frontend
npm install
npm run dev
```
Open the URL Vite prints (normally http://localhost:5173).

## Resume parsing notes
Upload a PDF, DOCX, or TXT file in the assessment. The backend returns extracted text, detected skill mentions, whether an email/phone pattern was found, and whether common section headings were found. Contact information is not displayed by the UI. Scanned PDFs require Tesseract OCR installed separately; normal text-based PDFs can be parsed by PyMuPDF without Tesseract.

## API endpoints
- `GET /api/health`
- `GET /api/careers`
- `GET /api/careers/{career_name}`
- `POST /api/resume/parse` — multipart form field `file`
- `POST /api/recommend`
- `POST /api/skill-gap`
- `POST /api/roadmap`
- `POST /api/agent/chat` — profile-aware career coach; uses Groq when configured and local grounded tools otherwise

## Test
From `backend` with dependencies installed:
```powershell
python -m pip install pytest
python -m pytest -q
```

## Project structure
```text
career-recommendation-platform/
├── backend/
│   ├── app/data/careers.json
│   ├── app/routes/resume.py
│   ├── app/routes/recommendation.py
│   ├── app/services/resume_service.py
│   ├── app/services/semantic_service.py
│   ├── app/services/recommendation_service.py
│   ├── app/schemas/student.py
│   └── requirements-ai.txt
├── frontend/src/main.jsx
├── frontend/src/index.css
├── sample_data/sample_resume.txt
├── PANEL_PREPARATION.md
└── README.md
```


## Troubleshooting: resume upload / backend port

1. Start `START_BACKEND.bat` and wait until Uvicorn says it is running on `http://127.0.0.1:8000`.
2. Open `http://127.0.0.1:8000/api/health`; it should show `{"status":"ok","service":"CareerAI API"}`. Open `http://127.0.0.1:8000/docs` to inspect the API.
3. If the terminal says port 8000 is already in use, close the other backend terminal/window first. In PowerShell, run `netstat -ano | findstr :8000`, then `taskkill /PID <PID> /F` using the PID shown (only if you know it is the old CareerAI process).
4. If the resume is a scanned/image-only PDF, text extraction needs the separate Tesseract OCR application. Prefer a text-selectable PDF or upload DOCX/TXT.
5. The frontend now lets the browser set the multipart upload boundary automatically.
6. Keep the backend terminal open while using the frontend. If the UI says it cannot reach FastAPI, check `/api/health` first.
