from pydantic import BaseModel
from typing import Optional


class TranslationRequest(BaseModel):
    formula: str  # The formula or English sentence
    logic_type: str = "TFL"
    symbol_meanings: Optional[dict[str, str]] = None  # e.g., {"P": "it is raining", "Q": "the ground is wet"}
    use_ai_enhancement: bool = True


class TranslationResponse(BaseModel):
    original: str
    translation: str
    logic_type: str
    is_valid: Optional[bool] = None
    validation_message: Optional[str] = None


class SymbolizationRequest(BaseModel):
    premises: list[str]
    conclusion: str
    context: str = ""  # Additional context about the domain


class SymbolizationResponse(BaseModel):
    symbol_key: dict[str, str]  # Symbol -> meaning mapping
    symbolized_premises: list[str]
    symbolized_conclusion: str
    explanation: str
