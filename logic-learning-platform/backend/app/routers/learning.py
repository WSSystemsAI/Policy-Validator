from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from ..database import get_db
from ..schemas.learning import (
    DefinitionResponse, FormulaResponse,
    ModuleResponse, ProgressUpdate, ProblemResponse
)
from ..routers.auth import get_current_user
from ..models import User, Definition, Formula, InferenceRule, LearningModule, LearningProgress, Problem

router = APIRouter()


# Definitions
@router.get("/definitions")
async def list_definitions(
    db: AsyncSession = Depends(get_db),
    category: Optional[str] = None,
    search: Optional[str] = None
):
    """List all definitions with optional filtering."""
    query = select(Definition)

    if category:
        query = query.where(Definition.category == category)

    if search:
        query = query.where(
            Definition.term.ilike(f"%{search}%") |
            Definition.definition.ilike(f"%{search}%")
        )

    result = await db.execute(query.order_by(Definition.term))
    return result.scalars().all()


@router.get("/definitions/{term}", response_model=DefinitionResponse)
async def get_definition(term: str, db: AsyncSession = Depends(get_db)):
    """Get a specific definition by term."""
    query = select(Definition).where(Definition.term.ilike(term))
    result = await db.execute(query)
    definition = result.scalar_one_or_none()

    if not definition:
        raise HTTPException(status_code=404, detail="Definition not found")
    return definition


# Formulas
@router.get("/formulas")
async def list_formulas(
    db: AsyncSession = Depends(get_db),
    category: Optional[str] = None
):
    """List all formulas/laws."""
    query = select(Formula)

    if category:
        query = query.where(Formula.category == category)

    result = await db.execute(query.order_by(Formula.name))
    return result.scalars().all()


# Inference Rules
@router.get("/inference-rules")
async def list_inference_rules(db: AsyncSession = Depends(get_db)):
    """List all inference rules."""
    result = await db.execute(select(InferenceRule).order_by(InferenceRule.name))
    return result.scalars().all()


@router.get("/inference-rules/{abbreviation}")
async def get_inference_rule(abbreviation: str, db: AsyncSession = Depends(get_db)):
    """Get a specific inference rule by abbreviation (e.g., MP, MT)."""
    query = select(InferenceRule).where(InferenceRule.abbreviation == abbreviation.upper())
    result = await db.execute(query)
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="Inference rule not found")
    return rule


# Learning Modules
@router.get("/modules")
async def list_modules(db: AsyncSession = Depends(get_db)):
    """List all learning modules."""
    result = await db.execute(select(LearningModule).order_by(LearningModule.order))
    return result.scalars().all()


@router.get("/modules/{module_id}", response_model=ModuleResponse)
async def get_module(module_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific learning module with content."""
    module = await db.get(LearningModule, module_id)
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    return module


@router.get("/modules/{module_id}/progress")
async def get_module_progress(
    module_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user's progress in a module."""
    query = select(LearningProgress).where(
        LearningProgress.user_id == current_user.id,
        LearningProgress.module_id == module_id
    )
    result = await db.execute(query)
    progress = result.scalar_one_or_none()

    if not progress:
        return {"module_id": module_id, "completed_lessons": [], "score": 0}
    return progress


@router.post("/modules/{module_id}/progress")
async def update_progress(
    module_id: int,
    update: ProgressUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update user's progress in a module."""
    query = select(LearningProgress).where(
        LearningProgress.user_id == current_user.id,
        LearningProgress.module_id == module_id
    )
    result = await db.execute(query)
    progress = result.scalar_one_or_none()

    if not progress:
        progress = LearningProgress(
            user_id=current_user.id,
            module_id=module_id,
            completed_lessons=[],
            score=0
        )
        db.add(progress)

    if update.completed_lesson and update.completed_lesson not in progress.completed_lessons:
        progress.completed_lessons = progress.completed_lessons + [update.completed_lesson]

    if update.score is not None:
        progress.score = update.score

    await db.commit()
    await db.refresh(progress)
    return progress


# Problems
@router.get("/problems")
async def list_problems(
    db: AsyncSession = Depends(get_db),
    chapter: Optional[int] = None,
    difficulty: Optional[str] = None,
    problem_type: Optional[str] = None
):
    """List problems with filtering."""
    query = select(Problem)

    if chapter:
        query = query.where(Problem.chapter == chapter)
    if difficulty:
        query = query.where(Problem.difficulty == difficulty)
    if problem_type:
        query = query.where(Problem.problem_type == problem_type)

    result = await db.execute(query.order_by(Problem.chapter, Problem.section))
    return result.scalars().all()


@router.get("/problems/{problem_id}", response_model=ProblemResponse)
async def get_problem(problem_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific problem."""
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    return problem


@router.get("/problems/{problem_id}/solution")
async def get_solution(
    problem_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get the solution for a problem (requires authentication)."""
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")

    if not problem.solutions:
        raise HTTPException(status_code=404, detail="Solution not available")

    return {"problem_id": problem_id, "solutions": problem.solutions}
