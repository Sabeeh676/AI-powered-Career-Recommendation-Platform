from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from backend.database.db import get_db
from backend.auth.jwt_handler import get_current_user
from backend.models.user import User
from backend.models.chat import ChatSession, Message
from backend.models.profile import UserProfile
from backend.models.recommendation import CareerRecommendation, RecommendationHistory
from backend.schemas.recommendation import (
    ProfileResponse,
    RecommendationResponse,
    GenerateRecommendationRequest,
    CareerItem,
)
from backend.services.gemini_service import (
    extract_profile_from_conversation,
    generate_career_recommendations,
)

router = APIRouter(prefix="/api", tags=["Profile & Recommendations"])


@router.post("/extract-profile", response_model=ProfileResponse)
async def extract_profile(
    request: GenerateRecommendationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Extract structured profile from conversation and save to DB."""
    if request.session_id:
        messages = (
            db.query(Message)
            .filter(
                Message.session_id == request.session_id,
                Message.user_id == current_user.id,
            )
            .order_by(Message.created_at)
            .all()
        )
    else:
        session = (
            db.query(ChatSession)
            .filter(ChatSession.user_id == current_user.id)
            .order_by(ChatSession.updated_at.desc())
            .first()
        )
        if not session:
            raise HTTPException(status_code=404, detail="No chat sessions found. Please chat first.")
        messages = (
            db.query(Message)
            .filter(Message.session_id == session.id)
            .order_by(Message.created_at)
            .all()
        )

    if not messages:
        raise HTTPException(status_code=400, detail="No messages found. Please chat with CareerBot first.")

    msg_dicts = [{"role": m.role, "content": m.content} for m in messages]
    extracted = await extract_profile_from_conversation(msg_dicts)

    if not extracted:
        raise HTTPException(
            status_code=500,
            detail="Could not extract profile from the conversation. Please chat a bit more and try again."
        )

    # Upsert profile
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if profile:
        for field, value in extracted.items():
            if value is not None and hasattr(profile, field):
                setattr(profile, field, value)
        profile.profile_complete = True
        profile.raw_profile_data = extracted
    else:
        profile = UserProfile(
            user_id=current_user.id,
            name=extracted.get("name"),
            age=extracted.get("age"),
            location=extracted.get("location"),
            education_level=extracted.get("education_level"),
            degree=extracted.get("degree"),
            institution=extracted.get("institution"),
            graduation_year=extracted.get("graduation_year"),
            skills=extracted.get("skills", []),
            interests=extracted.get("interests", []),
            strengths=extracted.get("strengths", []),
            weaknesses=extracted.get("weaknesses", []),
            career_goals=extracted.get("career_goals"),
            work_preference=extracted.get("work_preference"),
            personality_indicators=extracted.get("personality_indicators"),
            raw_profile_data=extracted,
            profile_complete=True,
        )
        db.add(profile)

    # Mark session as extracted
    if request.session_id:
        session = db.query(ChatSession).filter(ChatSession.id == request.session_id).first()
        if session:
            session.profile_extracted = True

    db.commit()
    db.refresh(profile)
    return profile


@router.get("/profile", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found. Complete the chat first.")
    return profile


@router.post("/generate-recommendation", response_model=RecommendationResponse)
async def generate_recommendation(
    request: GenerateRecommendationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate AI career recommendations. If no profile exists, extract it first."""

    # ── Try to get existing profile ─────────────────────────────────────────
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()

    # ── No profile yet? Auto-extract from latest session ────────────────────
    if not profile:
        session_id = request.session_id
        if not session_id:
            latest = (
                db.query(ChatSession)
                .filter(ChatSession.user_id == current_user.id)
                .order_by(ChatSession.updated_at.desc())
                .first()
            )
            if latest:
                session_id = latest.id

        if session_id:
            messages = (
                db.query(Message)
                .filter(Message.session_id == session_id)
                .order_by(Message.created_at)
                .all()
            )
            if messages:
                msg_dicts = [{"role": m.role, "content": m.content} for m in messages]
                extracted = await extract_profile_from_conversation(msg_dicts)
                if extracted:
                    profile = UserProfile(
                        user_id=current_user.id,
                        name=extracted.get("name"),
                        age=extracted.get("age"),
                        location=extracted.get("location"),
                        education_level=extracted.get("education_level"),
                        degree=extracted.get("degree"),
                        institution=extracted.get("institution"),
                        graduation_year=extracted.get("graduation_year"),
                        skills=extracted.get("skills", []),
                        interests=extracted.get("interests", []),
                        strengths=extracted.get("strengths", []),
                        weaknesses=extracted.get("weaknesses", []),
                        career_goals=extracted.get("career_goals"),
                        work_preference=extracted.get("work_preference"),
                        personality_indicators=extracted.get("personality_indicators"),
                        raw_profile_data=extracted,
                        profile_complete=True,
                    )
                    db.add(profile)
                    db.commit()
                    db.refresh(profile)

    if not profile:
        raise HTTPException(
            status_code=400,
            detail="Please complete the career chat first so we can build your profile."
        )

    profile_dict = {
        "name": profile.name,
        "age": profile.age,
        "location": profile.location,
        "education_level": profile.education_level,
        "degree": profile.degree,
        "institution": profile.institution,
        "graduation_year": profile.graduation_year,
        "skills": profile.skills or [],
        "interests": profile.interests or [],
        "strengths": profile.strengths or [],
        "weaknesses": profile.weaknesses or [],
        "career_goals": profile.career_goals,
        "work_preference": profile.work_preference,
        "personality_indicators": profile.personality_indicators or {},
    }

    raw_recs = await generate_career_recommendations(profile_dict)
    if not raw_recs:
        raise HTTPException(
            status_code=500,
            detail="Failed to generate recommendations. Please try again in a moment."
        )

    # Mark previous as not latest
    db.query(CareerRecommendation).filter(
        CareerRecommendation.user_id == current_user.id
    ).update({"is_latest": False})

    rec = CareerRecommendation(
        user_id=current_user.id,
        session_id=request.session_id,
        recommendations=raw_recs,
        is_latest=True,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    db.add(RecommendationHistory(
        user_id=current_user.id,
        recommendation_id=rec.id,
        action="regenerated" if request.regenerate else "generated",
    ))
    db.commit()

    return RecommendationResponse(
        id=rec.id,
        uuid=str(rec.uuid),
        user_id=rec.user_id,
        recommendations=[CareerItem(**r) for r in raw_recs],
        generated_at=rec.generated_at,
        is_latest=rec.is_latest,
    )


@router.get("/recommendation-history")
def get_recommendation_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    records = (
        db.query(CareerRecommendation)
        .filter(CareerRecommendation.user_id == current_user.id)
        .order_by(CareerRecommendation.generated_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "uuid": str(r.uuid),
            "generated_at": r.generated_at,
            "is_latest": r.is_latest,
            "recommendations": r.recommendations,
        }
        for r in records
    ]


@router.get("/latest-recommendation", response_model=RecommendationResponse)
def get_latest_recommendation(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(CareerRecommendation).filter(
        CareerRecommendation.user_id == current_user.id,
        CareerRecommendation.is_latest == True,
    ).first()

    if not rec:
        raise HTTPException(status_code=404, detail="No recommendations found yet.")

    return RecommendationResponse(
        id=rec.id,
        uuid=str(rec.uuid),
        user_id=rec.user_id,
        recommendations=[CareerItem(**r) for r in rec.recommendations],
        generated_at=rec.generated_at,
        is_latest=rec.is_latest,
    )
