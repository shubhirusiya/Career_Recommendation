from fastapi import APIRouter, HTTPException
from app.schemas.student import StudentProfile, SkillGapRequest, RoadmapRequest
from app.services.recommendation_service import recommend, skill_gap, roadmap
router=APIRouter(prefix="/api")
@router.post("/recommend")
def recommendation(profile: StudentProfile): return recommend(profile.model_dump())
@router.post("/skill-gap")
def skillgap(req: SkillGapRequest):
    data=skill_gap(req)
    if not data: raise HTTPException(404,"Career not found")
    return data
@router.post("/roadmap")
def roadmap_route(req: RoadmapRequest):
    data=roadmap(req.career)
    if not data: raise HTTPException(404,"Career not found")
    return data
