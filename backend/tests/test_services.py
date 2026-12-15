import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.resume_service import extract_resume
from app.services.recommendation_service import recommend, career

def test_txt_resume_extracts_skills():
    result = extract_resume("sample.txt", b"Education\nB.Tech\nSkills\nPython SQL Power BI data analysis")
    assert "Python" in result["skills"]
    assert "SQL" in result["skills"]
    assert result["character_count"] > 0

def test_recommendations_return_ranked_roles():
    result = recommend({
        "education_level": "Bachelor's",
        "specialization": "Computer Science",
        "skills": {"python": 8, "sql": 8, "data_analysis": 8},
        "interests": ["Analytics", "Technology"],
        "resume_text": "Python SQL data analysis pandas"
    })
    assert len(result["recommendations"]) > 0
    assert result["recommendations"][0]["match_score"] >= result["recommendations"][-1]["match_score"]
    assert result["semantic_method"]

def test_career_lookup():
    assert career("Data Analyst") is not None

def test_agent_uses_profile_and_returns_grounded_guidance():
    from app.routes.agent import chat, AgentChatRequest
    result = chat(AgentChatRequest(
        message="Analyse my skill gap for Data Analyst",
        profile={"skills": {"sql": 3, "statistics": 4}, "interests": ["Analytics"], "resume_skills": ["Python"]}
    ))
    assert result["answer"]
    assert result["mode"] in {"groq-grounded", "knowledge-base tools"}
    assert "Data Analyst" in result["answer"]
    assert result["context_used"]["recommendation_count"] > 0
