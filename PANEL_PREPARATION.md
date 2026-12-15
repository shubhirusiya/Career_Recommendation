# CareerAI — Panel Preparation (read before the demo)

## Honest one-line description
CareerAI is a hybrid, explainable career-recommendation prototype. It extracts text from a resume, detects skill mentions, compares the student profile with a JSON career knowledge base, uses semantic similarity when the Sentence Transformers model is available, and ranks roles with a weighted scoring formula. It is not a generative LLM and it is not a validated hiring predictor.

## What actually runs
1. **Resume upload** — `POST /api/resume/parse` accepts PDF, DOCX, or TXT, enforces a 5 MB limit, extracts text, detects skill mentions with spaCy PhraseMatcher plus regex aliases, and returns detected contact/section flags. For scanned PDF pages it attempts OCR with Tesseract if the local Tesseract executable is installed.
2. **Profile-to-career semantic match** — `backend/app/services/semantic_service.py` attempts `SentenceTransformer("all-MiniLM-L6-v2")`, encodes the profile and each career description/required-skill text, then uses cosine similarity. If the package/model cannot load, it falls back to scikit-learn TF-IDF vectors and cosine similarity. The response tells you which path was used.
3. **Weighted ranking** — `backend/app/services/recommendation_service.py` combines skill compatibility (55%), interest/domain fit (20%), and semantic score (25%), with a small resume keyword bonus. The displayed score is a relative prototype match score, **not a probability or measured accuracy**.
4. **Skill gaps** — compares the profile's self-ratings against the required proficiency levels in `backend/app/data/careers.json`.
5. **Learning roadmap** — uses the selected career's roadmap entries in the same JSON file.

## Formula to explain
For each career:
- Skill score = weighted average of `student_skill / 10` against each career's required-skill weight, multiplied by 100.
- Interest score = 100 when selected interests map to the career domain; otherwise 40.
- Semantic score = cosine similarity scaled by 180 and capped at 100.
- Base score = `0.55 × skill_score + 0.20 × interest_score + 0.25 × semantic_score + small resume keyword bonus`.
- The final displayed score is rounded and capped to a UI-friendly range.

The scaling factor and weights are prototype design choices, not trained parameters. TF-IDF cosine values are corpus-dependent; do not claim these scores have been scientifically calibrated.

## Likely questions and concise answers

**Q: Is this a full-stack project or an AI project?**  
A: It has a React/FastAPI application layer plus an NLP recommendation pipeline. Resume text extraction, skill phrase matching, vectorization/embeddings, cosine similarity and weighted ranking are implemented in the backend.

**Q: What is an embedding?**  
A: An embedding represents text as a numeric vector. Sentence Transformers generates dense contextual sentence vectors so related wording can be close in vector space.

**Q: What is cosine similarity?**  
A: It compares the angle between two vectors: `cos(θ) = (A · B) / (||A|| ||B||)`. A value closer to 1 indicates a more similar direction.

**Q: Why `all-MiniLM-L6-v2`?**  
A: It is a compact sentence-embedding model suitable for semantic similarity and small prototypes. It is not a generative model.

**Q: Why have a TF-IDF fallback?**  
A: The app remains usable if Sentence Transformers is not installed or model weights cannot be downloaded. TF-IDF is lexical similarity, not contextual embeddings.

**Q: Is Tesseract included in pip requirements?**  
A: `pytesseract` is the Python wrapper; the Tesseract OCR executable must be installed separately. Normal text-based PDFs do not need OCR.

**Q: How is resume parsing done?**  
A: PyMuPDF extracts PDF text; python-docx extracts DOCX paragraphs/tables; TXT is decoded directly. For scanned PDF pages with little text, OCR is attempted. spaCy PhraseMatcher and regex aliases detect mentions of known skills. It is a lightweight parser, not a commercial-grade resume parser.

**Q: Is the recommendation score an accuracy percentage?**  
A: No. It is a relative match score for ranking prototype recommendations. The project does not currently have a labeled evaluation dataset or validated accuracy metric.

**Q: Does it use an LLM or chatbot?**  
A: No generative LLM/chatbot is implemented in this version. Sentence Transformers is an embedding model, not an LLM. The CareerAI Coach now provides a profile-grounded chat interface. It uses the same recommendation engine and career knowledge base for match explanations, skill-gap analysis and roadmaps. If `GROQ_API_KEY` is configured, it can use Groq for natural-language responses; otherwise, local deterministic tools keep it functional. It is not a trained career predictor.

**Q: What are limitations?**  
A: Skill extraction can miss synonyms or infer a skill from a mere mention; resume sections/contact flags are heuristic; model results depend on model availability; the JSON career catalogue is small; scoring weights need evaluation with labeled student/career examples; no user database or trained classifier is included.

## Demo sequence
1. Start backend and frontend using `START_BACKEND.bat` and `START_FRONTEND.bat`.
2. Open `http://localhost:5173`.
3. Go to assessment and upload a text-based PDF/DOCX/TXT resume.
4. Confirm the UI reports extracted character count and detected skills.
5. Complete interests and skill ratings, submit recommendations.
6. Open backend `http://127.0.0.1:8000/docs` and show `/api/resume/parse`, `/api/recommend`, `/api/skill-gap`, and `/api/roadmap`.
7. In the recommendation response, point to `semantic_method`, `skill_score`, `interest_score`, `semantic_similarity`, and `semantic_score`.
8. Open `/agent`, ask “Explain my top career match” or “Analyse my skill gap for Data Analyst”, and show that the assistant uses the saved assessment profile.
9. For a natural-language LLM demo, configure `GROQ_API_KEY` in the backend terminal before starting FastAPI. The assistant has a local fallback if Groq is not configured.

## Install optional true sentence embeddings
For the Sentence Transformers path, in the backend virtual environment run:
```powershell
python -m pip install -r requirements-ai.txt
```
The first run may download model weights from Hugging Face and therefore needs network access. If it cannot download, the project uses TF-IDF fallback. For scanned PDFs, separately install Tesseract OCR for Windows and ensure `tesseract.exe` is on PATH.
