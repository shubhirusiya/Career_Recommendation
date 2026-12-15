from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.recommendation import router as recommendation_router
from app.routes.careers import router as careers_router
from app.routes.resume import router as resume_router
from app.routes.agent import router as agent_router

app=FastAPI(title="CareerAI API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
app.include_router(recommendation_router)
app.include_router(careers_router)
app.include_router(resume_router)
app.include_router(agent_router)

@app.get("/api/health")
def health(): return {"status":"ok","service":"CareerAI API"}
