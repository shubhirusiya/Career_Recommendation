"""Profile-grounded CareerAI assistant with deterministic tools and optional Groq generation."""
from typing import Any, Dict, List, Optional
import os
import re

import requests
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.recommendation_service import CAREERS, recommend, career, roadmap

router = APIRouter(prefix="/api/agent", tags=["career-agent"])

class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    profile: Dict[str, Any] = Field(default_factory=dict)
    selected_career: Optional[str] = None
    history: List[Dict[str, str]] = Field(default_factory=list, max_length=12)


def _profile_context(profile: dict) -> dict:
    safe = dict(profile or {})
    safe.setdefault("skills", {})
    safe.setdefault("interests", [])
    safe.setdefault("resume_text", "")
    safe.setdefault("resume_skills", [])
    return safe


def _local_answer(message: str, profile: dict, rec_data: dict, selected_career: str | None):
    q = message.lower()
    recs = rec_data.get("recommendations", [])
    career_name = selected_career
    for c in CAREERS:
        if c["career"].lower() in q:
            career_name = c["career"]
            break
    if not career_name and recs:
        career_name = recs[0]["career"]

    if any(x in q for x in ["recommend", "career", "role", "which path", "best fit", "suitable"]) and not any(x in q for x in ["why", "explain", "score", "match", "similarity"]):
        if not recs:
            return "I couldn't generate a match from the current profile yet. Complete the assessment or add your skills and interests, then ask me again."
        lines = ["Based on the profile you shared, these are your strongest prototype matches:"]
        for r in recs[:3]:
            gaps = ", ".join(r.get("skill_gaps", [])[:3]) or "no major listed gaps"
            lines.append(f"• **{r['career']}** — {r['match_score']} relative match. {r.get('reason','')} Main growth areas: {gaps}.")
        lines.append("These are heuristic match scores, not probabilities or guarantees. I use your existing skill ratings, interests and semantic profile-to-career similarity.")
        return "\n\n".join(lines)

    if any(x in q for x in ["gap", "missing skill", "improve", "weakness", "learn first", "skill"]):
        c = career(career_name) if career_name else None
        if not c:
            return "Tell me which role you want to target (for example, Data Analyst or Software Engineer), and I’ll compare its required skills with your profile."
        skill_map = {str(k).replace("_", " ").title(): float(v) for k, v in (profile.get("skills") or {}).items() if str(v).replace('.', '', 1).isdigit()}
        skill_map.update({str(s): max(float(skill_map.get(str(s), 0)), 6) for s in (profile.get("resume_skills") or [])})
        gaps=[]; matched=[]
        for skill, target in c.get("required_skills", {}).items():
            current = skill_map.get(skill, 5)
            (matched if current >= target else gaps).append((skill, current, target))
        if not gaps:
            gap_text = "Your supplied ratings meet all listed target levels for this role. Validate them with projects or practice rather than relying only on self-ratings."
        else:
            gaps.sort(key=lambda x: x[2]-x[1], reverse=True)
            gap_text = "**Prioritise these gaps:**\n" + "\n".join(f"• {s}: current {v:g}/10 → suggested {t}/10 (gap {t-v:g})." for s,v,t in gaps[:6])
        return f"For **{c['career']}**, I compared your profile with the career knowledge base.\n\n{gap_text}\n\nResume-detected skills count as evidence that a skill is mentioned, not proof of proficiency. Update your self-ratings if they are inaccurate."

    if any(x in q for x in ["roadmap", "plan", "study", "week", "start learning", "sequence"]):
        c = career(career_name) if career_name else None
        if not c:
            return "Which career should the roadmap target? You can name a role such as Data Analyst, Business Analyst or Software Engineer."
        items = c.get("roadmap", [])
        if not items:
            return f"The knowledge base has no detailed roadmap entries for {c['career']} yet. Start by choosing two required skills, practising them, and building one small portfolio project."
        numbered = "\n".join(f"{i+1}. {item}" for i,item in enumerate(items))
        return f"Here’s the current knowledge-base sequence for **{c['career']}**. Treat it as a flexible plan, not a fixed deadline:\n\n{numbered}\n\nA practical routine: learn one concept, practise it, and produce a small project artifact before moving on. I can break any item into a weekly plan."

    if any(x in q for x in ["why", "explain", "score", "match", "similarity"]):
        target = next((r for r in recs if r["career"].lower() == (career_name or "").lower()), recs[0] if recs else None)
        if not target:
            return "I need your assessment profile first. Upload your resume and complete the assessment to get an explainable match breakdown."
        return (f"**Why {target['career']} appears in your results**\n\n"
                f"• Skill compatibility: **{target.get('skill_score', 0)}/100**\n"
                f"• Interest/domain fit: **{target.get('interest_score', 0)}/100**\n"
                f"• Semantic similarity: **{target.get('semantic_similarity', 0)} raw cosine score** (scaled contribution: {target.get('semantic_score', 0)}/100)\n"
                f"• Listed skill gaps: {', '.join(target.get('skill_gaps', [])[:5]) or 'none in the displayed list'}\n\n"
                f"The system combines these signals with weights of 55%, 20% and 25%, plus a small resume keyword bonus. This is a prototype ranking score, not a probability. Semantic method currently reported by the backend: {rec_data.get('semantic_method', 'not reported')}.")

    skills = ", ".join(profile.get("resume_skills", []) or []) or "no resume skills extracted"
    interests = ", ".join(profile.get("interests", []) or []) or "no interests selected"
    top = ", ".join(r["career"] for r in recs[:3]) or "no matches yet"
    return (f"I’m your CareerAI guide. I can use your current profile, resume-extracted skills and the career knowledge base—not just give generic career advice.\n\n"
            f"**What I can see:** resume skills: {skills}; interests: {interests}.\n\n"
            f"**Current leading matches:** {top}.\n\n"
            "Try asking: **‘Why is this my top match?’**, **‘Analyse my skill gap for Data Analyst’**, **‘Make me a 6-week roadmap for Software Engineer’**, or **‘Which skill should I learn first?’**")


def _groq_answer(message: str, profile: dict, rec_data: dict, selected_career: str | None, history: list):
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        return None
    # Send only the context needed for career guidance; omit contact fields and full raw resume.
    context = {
        "education_level": profile.get("education_level"), "specialization": profile.get("specialization"),
        "cgpa": profile.get("cgpa"), "interests": profile.get("interests", []),
        "skills": profile.get("skills", {}), "resume_skills": profile.get("resume_skills", []),
        "resume_excerpt": (profile.get("resume_text", "") or "")[:3500],
        "recommendations": rec_data.get("recommendations", [])[:6],
        "semantic_method": rec_data.get("semantic_method"), "selected_career": selected_career,
        "career_knowledge_base": [{"career": c["career"], "domain": c.get("domain"), "required_skills": c.get("required_skills", {}), "roadmap": c.get("roadmap", [])} for c in CAREERS]
    }
    messages = [{"role":"system", "content": (
        "You are CareerAI, a practical career coach. Answer using ONLY the supplied profile and career knowledge base. "
        "Use clear, friendly English; concise but useful markdown. Never invent resume facts, skill levels, salary data, job-market facts, or certifications. "
        "When analysing gaps, compare the supplied skill ratings with required skill levels. Treat resume skill mentions as evidence of mention, not proficiency. "
        "Match scores are heuristic prototype ranking signals, never probabilities. Explain uncertainty and ask a focused follow-up if essential context is missing. "
        "Give actionable steps and prioritise a few skills. Do not expose contact details. Context JSON follows:\n" + __import__('json').dumps(context, ensure_ascii=False)
    )}]
    for item in history[-8:]:
        role = item.get("role")
        content = str(item.get("content", ""))[:1500]
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({"role":"user", "content": message})
    try:
        response = requests.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"}, json={"model":os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),"messages":messages,"temperature":0.25,"max_tokens":900}, timeout=25)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None

@router.post("/chat")
def chat(req: AgentChatRequest):
    profile = _profile_context(req.profile)
    try:
        rec_data = recommend(profile)
    except Exception:
        rec_data = {"recommendations": [], "semantic_method": "unavailable"}
    answer = _groq_answer(req.message, profile, rec_data, req.selected_career, req.history)
    mode = "groq-grounded" if answer else "knowledge-base tools"
    if not answer:
        answer = _local_answer(req.message, profile, rec_data, req.selected_career)
    return {
        "answer": answer,
        "mode": mode,
        "semantic_method": rec_data.get("semantic_method", "not reported"),
        "context_used": {"resume_attached": bool(profile.get("resume_text")), "resume_skill_count": len(profile.get("resume_skills") or []), "recommendation_count": len(rec_data.get("recommendations") or [])},
        "suggested_prompts": ["Explain my top career match", "Analyse my skill gap for Data Analyst", "Create a roadmap for Software Engineer"]
    }
