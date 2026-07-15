from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.database.db import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    name = Column(String(200))
    age = Column(Integer)
    location = Column(String(200))
    education_level = Column(String(100))
    degree = Column(String(200))
    institution = Column(String(200))
    graduation_year = Column(Integer)
    skills = Column(ARRAY(Text))
    interests = Column(ARRAY(Text))
    strengths = Column(ARRAY(Text))
    weaknesses = Column(ARRAY(Text))
    career_goals = Column(Text)
    work_preference = Column(String(100))
    personality_indicators = Column(JSONB)
    raw_profile_data = Column(JSONB)
    profile_complete = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="profile")
