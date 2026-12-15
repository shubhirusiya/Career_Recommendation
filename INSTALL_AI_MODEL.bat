@echo off
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo Please run START_BACKEND.bat once first so the virtual environment exists.
  pause
  exit /b 1
)
echo Installing Sentence Transformers dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements-ai.txt
if errorlevel 1 (
  echo Installation failed. Check your internet connection and Python version.
  pause
  exit /b 1
)
echo.
echo Downloading/loading all-MiniLM-L6-v2 and verifying a real embedding...
".venv\Scripts\python.exe" -c "from sentence_transformers import SentenceTransformer; m=SentenceTransformer('all-MiniLM-L6-v2'); v=m.encode(['CareerAI semantic model verification'], normalize_embeddings=True); print('SUCCESS: model loaded; embedding shape =', v.shape)"
if errorlevel 1 (
  echo.
  echo Model verification failed. Check internet access, Hugging Face availability, and available disk space.
  pause
  exit /b 1
)
echo.
echo Sentence Transformers is installed and the model generated an embedding successfully.
echo Restart the backend if it is currently running.
pause
