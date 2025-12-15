from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from ..database import Base


class ForumPost(Base):
    """
    Forum posts/questions from users.
    """
    __tablename__ = "forum_posts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(JSON, default=list)  # ["TFL", "proof", "chapter-3"]
    upvotes = Column(Integer, default=0)
    views = Column(Integer, default=0)
    is_solved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="forum_posts")
    answers = relationship("ForumAnswer", back_populates="post")
    comments = relationship(
        "ForumComment",
        primaryjoin="and_(ForumComment.parent_type=='post', foreign(ForumComment.parent_id)==ForumPost.id)"
    )


class ForumAnswer(Base):
    """
    Answers to forum posts.
    """
    __tablename__ = "forum_answers"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("forum_posts.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    content = Column(Text, nullable=False)
    is_accepted = Column(Boolean, default=False)
    upvotes = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    post = relationship("ForumPost", back_populates="answers")
    user = relationship("User", back_populates="forum_answers")
    comments = relationship(
        "ForumComment",
        primaryjoin="and_(ForumComment.parent_type=='answer', foreign(ForumComment.parent_id)==ForumAnswer.id)"
    )


class ForumComment(Base):
    """
    Comments on posts or answers.
    """
    __tablename__ = "forum_comments"

    id = Column(Integer, primary_key=True, index=True)
    parent_type = Column(String(10), nullable=False)  # "post" or "answer"
    parent_id = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
