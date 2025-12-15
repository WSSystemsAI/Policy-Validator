from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from ..database import Base


class Problem(Base):
    """
    Problems based on forallx Cambridge textbook structure.
    """
    __tablename__ = "problems"

    id = Column(Integer, primary_key=True, index=True)
    chapter = Column(Integer, nullable=False)  # Chapter number
    section = Column(String(10))  # e.g., "1.3", "A.2"
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    problem_type = Column(String(50))  # symbolization, truth_table, proof, model, validity
    difficulty = Column(String(20), default="medium")  # easy, medium, hard
    hints = Column(JSON, default=list)  # Progressive hints
    premises = Column(JSON, default=list)  # For proof problems
    conclusion = Column(String(500))  # For proof problems
    logic_type = Column(String(10), default="TFL")  # TFL, FOL
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    solutions = relationship("ProblemSolution", back_populates="problem")
    attempts = relationship("ProofAttempt", back_populates="problem")


class ProblemSolution(Base):
    """
    Solutions for problems - may have multiple valid solutions.
    """
    __tablename__ = "problem_solutions"

    id = Column(Integer, primary_key=True, index=True)
    problem_id = Column(Integer, ForeignKey("problems.id"))
    solution_steps = Column(JSON, nullable=False)  # List of proof steps
    explanation = Column(Text)  # Detailed explanation
    is_primary = Column(Boolean, default=True)  # Primary vs alternative solution

    # Relationships
    problem = relationship("Problem", back_populates="solutions")


class ProofAttempt(Base):
    """
    User attempts at solving proofs.
    """
    __tablename__ = "proof_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=True)
    proof_text = Column(Text, nullable=False)
    logic_type = Column(String(10), default="TFL")
    is_valid = Column(Boolean, default=False)
    feedback = Column(Text)  # AI-generated feedback
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="proof_attempts")
    problem = relationship("Problem", back_populates="attempts")
