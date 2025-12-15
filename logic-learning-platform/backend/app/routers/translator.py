from fastapi import APIRouter, HTTPException
import warnings

from ..schemas.translator import TranslationRequest, TranslationResponse
from ..services.parser.translator import LogicTranslator
from ..services.claude_service import ClaudeService, ClaudeServiceError

router = APIRouter()
translator = LogicTranslator()

# Initialize Claude service with error handling
try:
    claude_service = ClaudeService()
except ClaudeServiceError as e:
    warnings.warn(f"Claude service not available for translator: {e}")
    claude_service = None


@router.post("/to-english", response_model=TranslationResponse)
async def translate_to_english(request: TranslationRequest):
    """
    Translate a logical formula to natural English.
    """
    try:
        # First try rule-based translation
        english = translator.to_english(
            formula=request.formula,
            logic_type=request.logic_type,
            symbol_meanings=request.symbol_meanings
        )

        # If symbol meanings provided and Claude is available, use AI for more natural phrasing
        if request.symbol_meanings and request.use_ai_enhancement and claude_service:
            english = await claude_service.enhance_translation(
                formula=request.formula,
                basic_translation=english,
                symbol_meanings=request.symbol_meanings
            )

        return TranslationResponse(
            original=request.formula,
            translation=english,
            logic_type=request.logic_type
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/to-logic", response_model=TranslationResponse)
async def translate_to_logic(request: TranslationRequest):
    """
    Translate natural English to a logical formula.
    Uses AI for complex sentences.
    """
    if not claude_service:
        raise HTTPException(
            status_code=503,
            detail="AI translation service is not available. Please configure ANTHROPIC_API_KEY."
        )

    try:
        # Use Claude for English -> Logic translation
        formula = await claude_service.translate_to_logic(
            sentence=request.formula,
            logic_type=request.logic_type,
            available_symbols=request.symbol_meanings
        )

        # Validate the generated formula
        validation = translator.validate_formula(formula, request.logic_type)

        return TranslationResponse(
            original=request.formula,
            translation=formula,
            logic_type=request.logic_type,
            is_valid=validation["is_valid"],
            validation_message=validation.get("message")
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/symbolize")
async def symbolize_argument(
    premises: list[str],
    conclusion: str,
    context: str = ""
):
    """
    Help symbolize a natural language argument into logical notation.
    """
    if not claude_service:
        raise HTTPException(
            status_code=503,
            detail="AI symbolization service is not available. Please configure ANTHROPIC_API_KEY."
        )

    try:
        result = await claude_service.symbolize_argument(
            premises=premises,
            conclusion=conclusion,
            context=context
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/symbols")
async def get_symbols():
    """
    Get all available logical symbols and their meanings.
    """
    return {
        "connectives": {
            "¬": {"name": "negation", "english": "not", "latex": "\\neg"},
            "∧": {"name": "conjunction", "english": "and", "latex": "\\land"},
            "∨": {"name": "disjunction", "english": "or", "latex": "\\lor"},
            "→": {"name": "conditional", "english": "if...then", "latex": "\\rightarrow"},
            "↔": {"name": "biconditional", "english": "if and only if", "latex": "\\leftrightarrow"},
        },
        "quantifiers": {
            "∀": {"name": "universal", "english": "for all", "latex": "\\forall"},
            "∃": {"name": "existential", "english": "there exists", "latex": "\\exists"},
        },
        "other": {
            "⊤": {"name": "tautology", "english": "true", "latex": "\\top"},
            "⊥": {"name": "contradiction", "english": "false", "latex": "\\bot"},
            "⊢": {"name": "turnstile", "english": "proves", "latex": "\\vdash"},
            "⊨": {"name": "double turnstile", "english": "models", "latex": "\\vDash"},
        }
    }
