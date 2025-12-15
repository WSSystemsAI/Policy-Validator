from pydantic import BaseModel
from typing import Optional


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatContext(BaseModel):
    current_problem: Optional[str] = None
    current_proof: Optional[str] = None
    logic_type: str = "TFL"
    chapter: Optional[int] = None
    topic: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    conversation_history: list[ChatMessage] = []
    context: Optional[ChatContext] = None


class ChatResponse(BaseModel):
    message: str
    hints: list[str] = []
    related_concepts: list[str] = []
    suggested_rules: list[str] = []


class HintRequest(BaseModel):
    problem_description: str
    current_progress: str = ""
    hint_level: int = 1  # 1=subtle, 2=moderate, 3=direct


class ExplanationRequest(BaseModel):
    concept: str
    level: str = "intermediate"  # beginner, intermediate, advanced
