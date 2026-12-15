from fastapi import APIRouter, HTTPException
from app.services.recommendation_service import CAREERS, career
router=APIRouter(prefix="/api")
@router.get("/careers")
def careers(): return [{"career":x["career"],"domain":x["domain"],"description":x["description"],"required_skills":list(x["required_skills"].keys())} for x in CAREERS]
@router.get("/careers/{career_name}")
def career_details(career_name:str):
    c=career(career_name)
    if not c: raise HTTPException(404,"Career not found")
    return c
