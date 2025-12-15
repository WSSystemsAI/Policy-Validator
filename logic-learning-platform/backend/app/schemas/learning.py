from pydantic import BaseModel
from typing import Optional


class DefinitionResponse(BaseModel):
    id: int
    term: str
    definition: str
    category: Optional[str]
    related_terms: list[str]
    examples: list[str]
    chapter_reference: Optional[str]

    class Config:
        from_attributes = True


class FormulaResponse(BaseModel):
    id: int
    name: str
    formula_tfl: Optional[str]
    formula_fol: Optional[str]
    latex: Optional[str]
    description: Optional[str]
    category: Optional[str]

    class Config:
        from_attributes = True


class InferenceRuleResponse(BaseModel):
    id: int
    name: str
    abbreviation: str
    rule_type: Optional[str]
    premise_pattern: Optional[dict]
    conclusion_pattern: Optional[str]
    description: Optional[str]
    example: Optional[dict]

    class Config:
        from_attributes = True


class LessonContent(BaseModel):
    title: str
    type: str  # text, example, exercise, quiz
    content: str
    order: int


class ModuleResponse(BaseModel):
    id: int
    order: int
    part: Optional[str]
    chapter: Optional[int]
    title: str
    description: Optional[str]
    content: Optional[list[LessonContent]]
    objectives: list[str]
    prerequisites: list[int]

    class Config:
        from_attributes = True


class ProgressUpdate(BaseModel):
    completed_lesson: Optional[str] = None
    score: Optional[int] = None


class ProblemResponse(BaseModel):
    id: int
    chapter: int
    section: Optional[str]
    title: str
    description: str
    problem_type: Optional[str]
    difficulty: str
    hints: list[str]
    premises: list[str]
    conclusion: Optional[str]
    logic_type: str

    class Config:
        from_attributes = True
