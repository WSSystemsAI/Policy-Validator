from pydantic import BaseModel
from typing import Optional


class ProofStep(BaseModel):
    line_number: int
    formula: str
    justification: str  # e.g., "MP 1,2" or "Premise"
    dependencies: list[int] = []  # Line numbers this step depends on
    subproof_level: int = 0  # For nested subproofs


class ProofCheckRequest(BaseModel):
    premises: list[str]
    conclusion: str
    proof_steps: list[ProofStep]
    logic_type: str = "TFL"  # TFL or FOL


class StepValidation(BaseModel):
    line_number: int
    is_valid: bool
    error_message: Optional[str] = None


class ProofCheckResponse(BaseModel):
    is_valid: bool
    step_validations: list[StepValidation]
    error_message: Optional[str] = None
    suggestions: list[str] = []


class ProofAttemptCreate(BaseModel):
    problem_id: Optional[int] = None
    proof_text: str
    is_valid: bool
    feedback: Optional[str] = None


class TruthTableRow(BaseModel):
    values: dict[str, bool]  # Variable assignments
    result: bool  # Formula result


class TruthTableResponse(BaseModel):
    formula: str
    variables: list[str]
    rows: list[TruthTableRow]
    is_tautology: bool
    is_contradiction: bool
    is_contingent: bool
