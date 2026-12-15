from pydantic import BaseModel, Field
from typing import Dict, List

class StudentProfile(BaseModel):
    education_level: str = "Bachelor's"
    specialization: str = "Other"
    cgpa: float = Field(default=7.5, ge=0, le=10, description="CGPA out of 10")
    certifications: str = "None"
    skills: Dict[str, int] = Field(default_factory=dict)
    interests: List[str] = Field(default_factory=list)
    work_style: str = "Analytical"
    career_goal: str = "Start Working"
    resume_text: str = ""
    resume_skills: List[str] = Field(default_factory=list)

class SkillGapRequest(BaseModel):
    career: str
    skills: Dict[str, int] = Field(default_factory=dict)

class RoadmapRequest(BaseModel):
    career: str
