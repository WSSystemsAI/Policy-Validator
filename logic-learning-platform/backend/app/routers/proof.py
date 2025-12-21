from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import ProofAttempt, User
from ..routers.auth import get_current_user
from ..schemas.proof import ProofAttemptCreate, ProofCheckRequest, ProofCheckResponse, ProofSolveRequest
from ..services.parser_service import get_parser
from ..services.proof_checker import ProofChecker

router = APIRouter()
proof_checker = ProofChecker()


@router.post("/check", response_model=ProofCheckResponse)
async def check_proof(request: ProofCheckRequest):
    """
    Check if a proof is valid.
    Supports TFL and FOL proofs.
    """
    try:
        # Use centralized parser
        parser = get_parser(request.logic_type)

        # Parse premises
        parsed_premises = [parser.parse(p) for p in request.premises]

        # Parse conclusion
        parsed_conclusion = parser.parse(request.conclusion)

        # Check the proof
        result = proof_checker.check_proof(
            premises=parsed_premises,
            conclusion=parsed_conclusion,
            proof_steps=request.proof_steps,
            logic_type=request.logic_type,
        )

        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/solve")
async def solve_proof(request: ProofSolveRequest):
    """
    Automatically solve a proof.
    Returns step-by-step solution with justifications.
    Supports TFL and FOL proofs.
    """
    try:
        result = proof_checker.solve_proof(
            premises=request.premises,
            conclusion=request.conclusion,
            logic_type=request.logic_type,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/parse")
async def parse_formula(formula: str, logic_type: str = "TFL"):
    """
    Parse a logical formula and return its AST.
    """
    try:
        # Use centralized parser
        parser = get_parser(logic_type)
        ast = parser.parse(formula)
        return {"success": True, "ast": ast.to_dict()}
    except ValueError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post("/validate-step")
async def validate_step(
    step_number: int,
    formula: str,
    justification: str,
    dependencies: list[int],
    previous_steps: list[dict],
    logic_type: str = "TFL",
):
    """
    Validate a single proof step.
    """
    try:
        result = proof_checker.validate_step(
            step_number=step_number,
            formula=formula,
            justification=justification,
            dependencies=dependencies,
            previous_steps=previous_steps,
            logic_type=logic_type,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/truth-table")
async def generate_truth_table(formula: str):
    """
    Generate a truth table for a TFL formula.
    """
    try:
        # Use centralized TFL parser
        parser = get_parser("TFL")
        ast = parser.parse(formula)
        table = proof_checker.generate_truth_table(ast)
        return {"formula": formula, "truth_table": table}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/save-attempt")
async def save_proof_attempt(
    attempt: ProofAttemptCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Save a user's proof attempt.
    """
    proof_attempt = ProofAttempt(
        user_id=current_user.id,
        problem_id=attempt.problem_id,
        proof_text=attempt.proof_text,
        is_valid=attempt.is_valid,
        feedback=attempt.feedback,
    )
    db.add(proof_attempt)
    await db.commit()
    await db.refresh(proof_attempt)
    return {"id": proof_attempt.id, "message": "Proof attempt saved"}
