from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from ..database import Base


class Definition(Base):
    """
    Logic terminology definitions based on forallx Cambridge glossary.
    """
    __tablename__ = "definitions"

    id = Column(Integer, primary_key=True, index=True)
    term = Column(String(100), unique=True, nullable=False, index=True)
    definition = Column(Text, nullable=False)
    category = Column(String(50))  # basic, TFL, FOL, proof_theory, model_theory
    related_terms = Column(JSON, default=list)  # Links to other terms
    examples = Column(JSON, default=list)  # Example usages
    chapter_reference = Column(String(20))  # e.g., "Ch. 3" where introduced


class Formula(Base):
    """
    Important logical formulas and laws.
    """
    __tablename__ = "formulas"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)  # e.g., "De Morgan's Law"
    formula_tfl = Column(String(500))  # TFL representation
    formula_fol = Column(String(500))  # FOL representation (if applicable)
    latex = Column(String(500))  # LaTeX representation
    description = Column(Text)
    category = Column(String(50))  # equivalence, tautology, contradiction, etc.


class InferenceRule(Base):
    """
    Inference rules for natural deduction proofs.
    Based on forallx Cambridge proof system.
    """
    __tablename__ = "inference_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)  # Full name
    abbreviation = Column(String(10), unique=True, nullable=False)  # e.g., "MP", "∧I"
    rule_type = Column(String(20))  # basic, derived, TFL, FOL
    premise_pattern = Column(JSON)  # Pattern for premises
    conclusion_pattern = Column(String(200))  # Pattern for conclusion
    description = Column(Text)
    example = Column(JSON)  # Example usage
    chapter_reference = Column(String(20))  # Where introduced in forallx


class LearningModule(Base):
    """
    Learning modules following forallx Cambridge structure.

    Part I: Key Notions
    Part II: Truth-Functional Logic (TFL)
    Part III: First-Order Logic (FOL)
    Part IV: Modal Logic (optional)
    """
    __tablename__ = "learning_modules"

    id = Column(Integer, primary_key=True, index=True)
    order = Column(Integer, nullable=False)  # Display order
    part = Column(String(10))  # I, II, III, IV
    chapter = Column(Integer)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    content = Column(JSON)  # Structured lesson content
    objectives = Column(JSON, default=list)  # Learning objectives
    prerequisites = Column(JSON, default=list)  # Required modules
    exercises = Column(JSON, default=list)  # Linked problem IDs


class LearningProgress(Base):
    """
    Track user progress through learning modules.
    """
    __tablename__ = "learning_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    module_id = Column(Integer, ForeignKey("learning_modules.id"))
    completed_lessons = Column(JSON, default=list)  # List of completed lesson IDs
    score = Column(Integer, default=0)  # Quiz/exercise score
    last_accessed = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="learning_progress")
