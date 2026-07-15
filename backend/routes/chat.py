from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from backend.database.db import get_db
from backend.models.user import User
from backend.models.chat import ChatSession, Message
from backend.models.profile import UserProfile
from backend.models.recommendation import CareerRecommendation, RecommendationHistory
from backend.schemas.chat import (
    ChatMessage, ChatResponse, ChatHistoryResponse,
    SessionResponse, MessageResponse,
)
from backend.auth.jwt_handler import get_current_user
from backend.services.gemini_service import (
    chat_with_bot,
    extract_profile_from_conversation,
    generate_career_recommendations,
    format_recommendations_for_chat,
)

router = APIRouter(prefix="/api/chat", tags=["Chat"])

# Phrases the bot uses when it has collected enough info
READY_PHRASES = [
    "career recommendation",
    "great picture",
    "generating your",
    "personalized recommendation",
    "enough information",
    "ready to generate",
    "let me generate",
    "generating their",
    "generate your personalized",
]


def _bot_signals_ready(text: str) -> bool:
    lower = text.lower()
    return any(phrase in lower for phrase in READY_PHRASES)


def get_or_create_session(user_id: int, session_id, db: Session) -> ChatSession:
    if session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
        ).first()
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        return session
    session = ChatSession(user_id=user_id)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


async def _auto_extract_and_recommend(session: ChatSession, user_id: int, db: Session):
    """
    Auto-triggered when bot signals readiness.
    Returns (formatted_text_for_chat, raw_recommendations_list).
    """
    messages = (
        db.query(Message)
        .filter(Message.session_id == session.id)
        .order_by(Message.created_at)
        .all()
    )
    msg_dicts = [{"role": m.role, "content": m.content} for m in messages]

    # 1. Extract profile
    extracted = await extract_profile_from_conversation(msg_dicts)
    if not extracted:
        print("[auto_recommend] profile extraction returned empty — skipping")
        return None, []

    # Upsert profile row
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if profile:
        for field, value in extracted.items():
            if value is not None and hasattr(profile, field):
                setattr(profile, field, value)
        profile.profile_complete = True
        profile.raw_profile_data = extracted
    else:
        profile = UserProfile(
            user_id=user_id,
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

    session.profile_extracted = True
    db.commit()
    db.refresh(profile)

    # 2. Generate recommendations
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
        print("[auto_recommend] recommendation generation returned empty")
        return None, []

    # Mark previous recs as not latest
    db.query(CareerRecommendation).filter(
        CareerRecommendation.user_id == user_id
    ).update({"is_latest": False})

    rec = CareerRecommendation(
        user_id=user_id,
        session_id=session.id,
        recommendations=raw_recs,
        is_latest=True,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    db.add(RecommendationHistory(
        user_id=user_id,
        recommendation_id=rec.id,
        action="generated",
    ))
    db.commit()

    return format_recommendations_for_chat(raw_recs), raw_recs


@router.post("/", response_model=ChatResponse)
async def send_message(
    chat_msg: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = get_or_create_session(current_user.id, chat_msg.session_id, db)

    # Save user message
    user_msg = Message(
        session_id=session.id,
        user_id=current_user.id,
        role="user",
        content=chat_msg.content,
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # Build history for Gemini context
    history = (
        db.query(Message)
        .filter(Message.session_id == session.id)
        .order_by(Message.created_at)
        .all()
    )
    history_dicts = [{"role": m.role, "content": m.content} for m in history]

    # Get bot reply
    bot_reply = await chat_with_bot(chat_msg.content, history_dicts)

    in_chat_recs = None

    # Auto extract + recommend when bot signals it has enough info
    if _bot_signals_ready(bot_reply) and not session.profile_extracted:
        try:
            rec_text, raw_recs = await _auto_extract_and_recommend(
                session, current_user.id, db
            )
            if rec_text:
                bot_reply = bot_reply.rstrip() + "\n\n" + rec_text
                in_chat_recs = raw_recs
        except Exception as e:
            print(f"[auto_recommend] unexpected error: {e}")
            # Don't crash the chat — just skip rec injection

    # Save bot message (with recs appended if any)
    bot_msg = Message(
        session_id=session.id,
        user_id=current_user.id,
        role="assistant",
        content=bot_reply,
    )
    db.add(bot_msg)
    db.commit()
    db.refresh(bot_msg)

    # Set session title from first user message
    if len(history) <= 1:
        session.title = chat_msg.content[:80] + ("..." if len(chat_msg.content) > 80 else "")
        db.commit()

    return ChatResponse(
        session_id=session.id,
        message=MessageResponse(
            id=user_msg.id,
            role=user_msg.role,
            content=user_msg.content,
            created_at=user_msg.created_at,
        ),
        bot_reply=bot_reply,
        profile_complete=session.profile_extracted,
        recommendations=in_chat_recs,
    )


@router.get("/sessions", response_model=List[SessionResponse])
def get_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )
    result = []
    for s in sessions:
        msg_count = db.query(Message).filter(Message.session_id == s.id).count()
        result.append(SessionResponse(
            id=s.id,
            uuid=str(s.uuid),
            title=s.title,
            is_active=s.is_active,
            profile_extracted=s.profile_extracted,
            created_at=s.created_at,
            message_count=msg_count,
        ))
    return result


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
def get_chat_history(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at)
        .all()
    )
    return ChatHistoryResponse(
        session=SessionResponse(
            id=session.id,
            uuid=str(session.uuid),
            title=session.title,
            is_active=session.is_active,
            profile_extracted=session.profile_extracted,
            created_at=session.created_at,
            message_count=len(messages),
        ),
        messages=[
            MessageResponse(id=m.id, role=m.role, content=m.content, created_at=m.created_at)
            for m in messages
        ],
    )


@router.post("/new-session", response_model=SessionResponse)
def new_session(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = ChatSession(user_id=current_user.id)
    db.add(session)
    db.commit()
    db.refresh(session)
    return SessionResponse(
        id=session.id,
        uuid=str(session.uuid),
        title=session.title,
        is_active=session.is_active,
        profile_extracted=session.profile_extracted,
        created_at=session.created_at,
        message_count=0,
    )
