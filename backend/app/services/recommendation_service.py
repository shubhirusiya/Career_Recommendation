from pathlib import Path
import json
import re
from app.services.semantic_service import cosine_similarity_scores

DATA = Path(__file__).resolve().parents[1] / "data" / "careers.json"
CAREERS = json.loads(DATA.read_text(encoding="utf-8"))

SKILL_ALIASES = {
    "programming": "Programming", "problem_solving": "Problem Solving",
    "communication": "Communication", "mathematics": "Mathematics",
    "data_analysis": "Data Analysis", "leadership": "Leadership",
    "creativity": "Creativity", "business": "Business Knowledge",
    "finance": "Financial Analysis", "sql": "SQL", "excel": "Excel",
    "statistics": "Statistics", "power_bi": "Power BI",
    "machine_learning": "Machine Learning", "networking": "Networking",
    "design": "Design", "python": "Python"
}
INTEREST_DOMAINS = {
    "technology": {"Technology"}, "programming": {"Technology"}, "software": {"Technology"},
    "analytics": {"Analytics", "Technology"}, "data": {"Analytics", "Technology"},
    "business": {"Business"}, "management": {"Business"}, "entrepreneurship": {"Business"},
    "finance": {"Finance"}, "marketing": {"Marketing"}, "design": {"Design"},
    "research": {"Research", "Technology"}, "security": {"Technology"}, "cybersecurity": {"Technology"}
}
RESUME_TERMS = {
    "Python": ["python"], "SQL": ["sql", "postgres", "mysql"], "Excel": ["excel", "spreadsheet"],
    "Power BI": ["power bi", "powerbi"], "Programming": ["programming", "c++", "java", "python"],
    "Data Analysis": ["data analysis", "pandas", "analytics"], "Machine Learning": ["machine learning", "scikit-learn", "tensorflow"],
    "Design": ["figma", "ui/ux", "user experience"], "Networking": ["networking", "tcp/ip"]
}

def _profile_skill_map(profile):
    raw = profile.get("skills", {}) or {}
    result = {}
    for key, value in raw.items():
        name = SKILL_ALIASES.get(key.lower(), key.replace("_", " ").title())
        try:
            result[name] = max(0, min(10, float(value)))
        except (TypeError, ValueError):
            continue
    resume = (profile.get("resume_text") or "").lower()
    for skill, terms in RESUME_TERMS.items():
        if any(term in resume for term in terms):
            result[skill] = max(result.get(skill, 0), 6)
    # Resume parser returns named skill list. Treat each detected skill as evidence, not proof of proficiency.
    for skill in profile.get("resume_skills", []) or []:
        result[skill] = max(result.get(skill, 0), 6)
    return result

def recommend(profile):
    skills = _profile_skill_map(profile)
    interests = {str(x).strip().lower() for x in (profile.get("interests") or [])}
    resume = (profile.get("resume_text") or "")
    specialization = profile.get("specialization", "")
    education = profile.get("education_level", "")
    goal = profile.get("career_goal", "")
    work_style = profile.get("work_style", "")
    skill_summary = ", ".join(f"{k} level {v}/10" for k,v in skills.items()) or "skills not provided"
    interest_summary = ", ".join(profile.get("interests") or [])
    query = f"Student profile. Education: {education}. Specialization: {specialization}. Career goal: {goal}. Work style: {work_style}. Interests: {interest_summary}. Skills: {skill_summary}. Resume: {resume[:5000]}"
    documents = [
        f"Career: {c['career']}. Domain: {c.get('domain','')}. Description: {c.get('description','')}. Required skills: " +
        ", ".join(f"{k} level {v}" for k,v in c.get("required_skills",{}).items())
        for c in CAREERS
    ]
    similarities, semantic_method = cosine_similarity_scores(query, documents)
    scored = []
    for idx, item in enumerate(CAREERS):
        required = item.get("required_skills", {})
        if required:
            # Normalize each required skill's self-rating by the role's expected proficiency.
            skill_score = sum(min(10, skills.get(s, 5)) / 10 * level for s, level in required.items()) / sum(required.values()) * 100
        else:
            skill_score = 50
        domain = item.get("domain", "")
        interest_hit = any(domain.lower() in {d.lower() for d in INTEREST_DOMAINS.get(i, {i.title()})} for i in interests)
        interest_score = 100 if interest_hit else 40
        semantic_raw = similarities[idx] if idx < len(similarities) else 0
        # Similarity values are corpus-dependent; scaling keeps this a contributing signal, not a probability.
        semantic_score = min(100, semantic_raw * 180)
        gaps = [s for s, level in required.items() if skills.get(s, 5) < level]
        strengths = [s for s, level in required.items() if skills.get(s, 5) >= level]
        resume_hits = sum(1 for skill in required if skill.lower() in resume.lower())
        total = round(skill_score * .55 + interest_score * .20 + semantic_score * .25 + min(resume_hits, 3), 1)
        reasons = []
        if interest_hit: reasons.append(f"matches your interest in {domain.lower()}")
        if strengths: reasons.append("uses your strengths in " + ", ".join(strengths[:2]))
        if semantic_raw > 0.12: reasons.append("has relevant language/skill overlap with your profile")
        if not reasons: reasons.append("offers a practical path to build the listed skills")
        scored.append({
            "career": item["career"], "domain": domain, "description": item.get("description", ""),
            "match_score": min(98, max(25, round(total))), "reason": "; ".join(reasons) + ".",
            "top_skills": list(required.keys())[:4], "skill_gaps": gaps[:4],
            "skill_score": round(skill_score,1), "interest_score": interest_score,
            "semantic_similarity": semantic_raw, "semantic_score": round(semantic_score,1)
        })
    scored.sort(key=lambda x: x["match_score"], reverse=True)
    return {
        "recommendations": scored[:6],
        "method": "Weighted ranking: skill compatibility 55%, interest/domain fit 20%, semantic profile-to-career similarity 25%, plus a small resume keyword bonus. Scores are relative prototype match scores, not probabilities.",
        "semantic_method": semantic_method
    }

def career(name):
    return next((x for x in CAREERS if x["career"].lower() == name.lower()), None)

def skill_gap(req):
    c = career(req.career)
    if not c: return None
    user = _profile_skill_map({"skills": req.skills})
    out = []
    for skill, required in c["required_skills"].items():
        level = user.get(skill, 5)
        out.append({"skill": skill, "user_level": level, "required_level": required,
                    "status": "Matched" if level >= required else "Needs Improvement"})
    return {"career": c["career"], "skills": out}

def roadmap(name):
    c = career(name)
    if not c: return None
    items = c.get("roadmap", [])
    chunks = [items[i:i + 2] for i in range(0, len(items), 2)]
    labels = ["Build Foundations", "Core Skills", "Tools & Practice", "Portfolio Project", "Career Preparation"]
    durations = ["2 weeks", "3 weeks", "2 weeks", "3 weeks", "2 weeks"]
    phases = [{"phase": labels[min(i, len(labels)-1)], "items": chunk, "duration": durations[min(i, len(durations)-1)]} for i, chunk in enumerate(chunks)]
    phases.append({"phase": "Career Preparation", "items": ["Resume review", "Mock interviews", "Apply to relevant roles"], "duration": "2 weeks"})
    return {"career": c["career"], "phases": phases, "higher_education": c.get("higher_education", [])}
