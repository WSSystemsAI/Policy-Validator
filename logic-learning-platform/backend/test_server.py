"""
Simple test server for the Proof Checker API
Run with: python test_server.py
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Import proof checker
import sys
sys.path.insert(0, '.')
from app.services.proof_checker import ProofChecker

app = FastAPI(
    title="Logic Proof Checker API",
    description="API for automated logic proof solving and verification",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize proof checker
checker = ProofChecker()


# Request/Response Models
class SolveProofRequest(BaseModel):
    premises: list[str]
    conclusion: str
    logic_type: str = "TFL"


class ParseFormulaRequest(BaseModel):
    formula: str


class TruthTableRequest(BaseModel):
    formula: str


class ValidityRequest(BaseModel):
    premises: list[str]
    conclusion: str


# Endpoints
@app.get("/")
async def root():
    return {
        "message": "Logic Proof Checker API",
        "version": "1.0.0",
        "endpoints": {
            "/solve": "Solve a proof automatically",
            "/parse": "Parse a logical formula",
            "/truth-table": "Generate a truth table",
            "/validity": "Check argument validity",
            "/docs": "API documentation"
        }
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/solve")
async def solve_proof(request: SolveProofRequest):
    """
    Automatically solve a proof using natural deduction.

    Example:
    - premises: ["P -> Q", "P"]
    - conclusion: "Q"
    """
    try:
        result = checker.solve_proof(
            premises=request.premises,
            conclusion=request.conclusion,
            logic_type=request.logic_type
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/parse")
async def parse_formula(request: ParseFormulaRequest):
    """
    Parse a logical formula and return its structure.

    Supported operators:
    - Negation: ~, !, ¬, not
    - Conjunction: &, &&, ∧, and
    - Disjunction: |, ||, ∨, or
    - Conditional: ->, →, implies
    - Biconditional: <->, ↔, iff
    """
    try:
        result = checker.parse_formula(request.formula)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/truth-table")
async def generate_truth_table(request: TruthTableRequest):
    """
    Generate a truth table for a formula.

    Returns whether the formula is a tautology, contradiction, or contingent.
    """
    try:
        result = checker.generate_truth_table(request.formula)
        return {
            "formula": request.formula,
            **result
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/validity")
async def check_validity(request: ValidityRequest):
    """
    Check if an argument is valid using truth tables.

    Returns whether the argument is valid and provides a counterexample if not.
    """
    try:
        result = checker.check_validity(
            premises=request.premises,
            conclusion=request.conclusion
        )
        return {
            "premises": request.premises,
            "conclusion": request.conclusion,
            **result
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


if __name__ == "__main__":
    print("\n" + "="*60)
    print("  LOGIC PROOF CHECKER API SERVER")
    print("="*60)
    print("\nStarting server at http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("\nPress Ctrl+C to stop\n")

    uvicorn.run(app, host="0.0.0.0", port=8000)
