from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from ..database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="student")  # student, instructor, admin
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    profile = relationship("UserProfile", back_populates="user", uselist=False)
    proof_attempts = relationship("ProofAttempt", back_populates="user")
    forum_posts = relationship("ForumPost", back_populates="user")
    forum_answers = relationship("ForumAnswer", back_populates="user")
    learning_progress = relationship("LearningProgress", back_populates="user")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    display_name = Column(String(100))
    bio = Column(Text)
    avatar_url = Column(String(500))
    reputation = Column(Integer, default=0)

    # Relationships
    user = relationship("User", back_populates="profile")
