from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from ..schemas.chat import (
    ChatRequest, ChatResponse, HintRequest, ExplanationRequest
)
from ..services.claude_service import ClaudeService, ClaudeServiceError
from ..routers.auth import get_current_user
from ..models import User

router = APIRouter()

# Initialize service with error handling
try:
    claude_service = ClaudeService()
except ClaudeServiceError as e:
    import warnings
    warnings.warn(f"Claude service not available: {e}")
    claude_service = None


def require_claude_service():
    """Dependency to ensure Claude service is available."""
    if claude_service is None:
        raise HTTPException(
            status_code=503,
            detail="AI chat service is not available. Please check ANTHROPIC_API_KEY configuration."
        )
    return claude_service


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    service: ClaudeService = Depends(require_claude_service)
):
    """
    Send a message to the AI assistant and get a response.
    Context-aware for logic tutoring.
    """
    try:
        response = await service.chat(
            message=request.message,
            conversation_history=request.conversation_history,
            context=request.context
        )
        return ChatResponse(
            message=response["message"],
            hints=response.get("hints", []),
            related_concepts=response.get("related_concepts", [])
        )
    except ClaudeServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.post("/stream")
async def stream_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    service: ClaudeService = Depends(require_claude_service)
):
    """
    Stream a response from the AI assistant.
    Context-aware for logic tutoring with real-time streaming.
    """
    async def generate():
        try:
            async for chunk in service.chat_stream(
                message=request.message,
                conversation_history=request.conversation_history,
                context=request.context
            ):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: [ERROR: {str(e)}]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/explain-proof")
async def explain_proof(
    proof_text: str,
    logic_type: str = "TFL",
    current_user: User = Depends(get_current_user),
    service: ClaudeService = Depends(require_claude_service)
):
    """
    Get an AI explanation of a proof.
    Requires authentication.
    """
    try:
        explanation = await service.explain_proof(
            proof_text=proof_text,
            logic_type=logic_type
        )
        return {"explanation": explanation}
    except ClaudeServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.post("/hint")
async def get_hint(
    request: HintRequest,
    current_user: User = Depends(get_current_user),
    service: ClaudeService = Depends(require_claude_service)
):
    """
    Get a progressive hint for a problem.
    hint_level: 1=subtle, 2=moderate, 3=direct
    Requires authentication.
    """
    # Validate hint level
    if request.hint_level not in [1, 2, 3]:
        raise HTTPException(
            status_code=400,
            detail="hint_level must be 1, 2, or 3"
        )

    try:
        hint = await service.get_hint(
            problem_description=request.problem_description,
            current_progress=request.current_progress,
            hint_level=request.hint_level
        )
        return {"hint": hint, "level": request.hint_level}
    except ClaudeServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.post("/explain-concept")
async def explain_concept(
    request: ExplanationRequest,
    current_user: User = Depends(get_current_user),
    service: ClaudeService = Depends(require_claude_service)
):
    """
    Get an explanation of a logic concept.
    level: beginner, intermediate, advanced
    Requires authentication.
    """
    # Validate level
    valid_levels = ["beginner", "intermediate", "advanced"]
    if request.level not in valid_levels:
        raise HTTPException(
            status_code=400,
            detail=f"level must be one of: {', '.join(valid_levels)}"
        )

    try:
        explanation = await service.explain_concept(
            concept=request.concept,
            level=request.level
        )
        return {"concept": request.concept, "explanation": explanation}
    except ClaudeServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")
