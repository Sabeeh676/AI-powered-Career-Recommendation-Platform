from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime


class ProfileResponse(BaseModel):
    id: int
    user_id: int
    name: Optional[str] = None
    age: Optional[int] = None
    location: Optional[str] = None
    education_level: Optional[str] = None
    degree: Optional[str] = None
    institution: Optional[str] = None
    graduation_year: Optional[int] = None
    skills: Optional[List[str]] = []
    interests: Optional[List[str]] = []
    strengths: Optional[List[str]] = []
    weaknesses: Optional[List[str]] = []
    career_goals: Optional[str] = None
    work_preference: Optional[str] = None
    profile_complete: bool = False
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CareerItem(BaseModel):
    career_name: str
    match_score: int
    reason: str
    strength_analysis: str
    weakness_analysis: str
    learning_roadmap: List[str]
    roadmap_description: Optional[str] = None


class RecommendationResponse(BaseModel):
    id: int
    uuid: str
    user_id: int
    recommendations: List[CareerItem]
    generated_at: datetime
    is_latest: bool

    class Config:
        from_attributes = True


class RecommendationHistoryItem(BaseModel):
    id: int
    recommendation_id: int
    action: str
    created_at: datetime
    recommendations: Optional[List[CareerItem]] = None

    class Config:
        from_attributes = True


class GenerateRecommendationRequest(BaseModel):
    session_id: Optional[int] = None
    regenerate: bool = False
