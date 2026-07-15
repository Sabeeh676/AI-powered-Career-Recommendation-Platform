from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from backend.database.db import Base


class CareerRecommendation(Base):
    __tablename__ = "career_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"))
    recommendations = Column(JSONB, nullable=False)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    is_latest = Column(Boolean, default=True)

    # Relationships
    user = relationship("User", back_populates="recommendations")
    session = relationship("ChatSession", back_populates="recommendations")
    history_entries = relationship("RecommendationHistory", back_populates="recommendation")


class RecommendationHistory(Base):
    __tablename__ = "recommendation_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    recommendation_id = Column(Integer, ForeignKey("career_recommendations.id", ondelete="CASCADE"))
    action = Column(String(100), default="generated")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="recommendation_history")
    recommendation = relationship("CareerRecommendation", back_populates="history_entries")
