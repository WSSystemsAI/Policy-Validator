"""
Claude AI Service

Provides AI-powered assistance for logic tutoring:
- Chat-based tutoring
- Proof explanation
- Progressive hints
- Logic translation (English ↔ formal)
- Concept explanations
"""

import anthropic
import re
from typing import AsyncGenerator, Optional, Union
from ..config import settings


class ClaudeServiceError(Exception):
    """Custom exception for Claude service errors."""
    pass


SYSTEM_PROMPT = """You are an expert logic tutor specializing in formal logic education,
particularly Truth-Functional Logic (TFL/Propositional Logic) and First-Order Logic (FOL).

You help students learn logic following the approach in "forallx: Cambridge" textbook.

Key areas of expertise:
- Propositional logic (TFL): connectives (¬, ∧, ∨, →, ↔), truth tables, validity
- First-order logic (FOL): quantifiers (∀, ∃), predicates, identity, models
- Natural deduction proofs: inference rules, proof strategies
- Symbolization: translating English to logical notation and vice versa
- Semantic concepts: validity, soundness, consistency, logical truth

Guidelines:
1. Use proper logical notation: ¬ (not), ∧ (and), ∨ (or), → (if...then), ↔ (if and only if)
2. For quantifiers: ∀ (for all), ∃ (there exists)
3. Explain concepts step-by-step
4. When giving hints, start subtle and get more direct if asked
5. Encourage understanding over memorization
6. Reference forallx Cambridge chapters when relevant
7. Use examples to illustrate abstract concepts

Inference Rules Reference:
- ∧I (Conjunction Introduction): From φ and ψ, derive φ ∧ ψ
- ∧E (Conjunction Elimination): From φ ∧ ψ, derive φ or ψ
- ∨I (Disjunction Introduction): From φ, derive φ ∨ ψ
- ∨E (Disjunction Elimination): From φ ∨ ψ plus subproofs, derive conclusion
- →I (Conditional Introduction): From subproof φ ⊢ ψ, derive φ → ψ
- →E (Modus Ponens): From φ → ψ and φ, derive ψ
- ↔I (Biconditional Introduction): From subproofs in both directions
- ↔E (Biconditional Elimination): From φ ↔ ψ and φ, derive ψ (and vice versa)
- ¬I (Negation Introduction): From subproof φ ⊢ ⊥, derive ¬φ
- ¬E (Negation Elimination): From φ and ¬φ, derive ⊥
- ⊥E (Ex Falso): From ⊥, derive anything
- DN (Double Negation): From ¬¬φ, derive φ
- MT (Modus Tollens): From φ → ψ and ¬ψ, derive ¬φ
- DS (Disjunctive Syllogism): From φ ∨ ψ and ¬φ, derive ψ"""


class ClaudeService:
    """Service for Claude AI interactions."""

    def __init__(self):
        if not settings.anthropic_api_key:
            raise ClaudeServiceError(
                "ANTHROPIC_API_KEY is not set. Please set it in your environment or .env file."
            )
        # Use AsyncAnthropic for proper async support
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model

    def _build_context_message(self, message: str, context: Union[dict, object, None]) -> str:
        """Build a context-aware user message."""
        if not context:
            return message

        # Handle both dict and Pydantic model
        if hasattr(context, 'model_dump'):
            context = context.model_dump()
        elif hasattr(context, 'dict'):
            context = context.dict()

        context_parts = []
        if context.get("current_problem"):
            context_parts.append(f"Current problem: {context['current_problem']}")
        if context.get("current_proof"):
            context_parts.append(f"Current proof attempt:\n{context['current_proof']}")
        if context.get("chapter"):
            context_parts.append(f"Chapter: {context['chapter']}")
        if context.get("topic"):
            context_parts.append(f"Topic: {context['topic']}")
        if context.get("logic_type"):
            context_parts.append(f"Logic type: {context['logic_type']}")

        if context_parts:
            return f"[Context: {'; '.join(context_parts)}]\n\n{message}"
        return message

    def _extract_hints_and_concepts(self, response_text: str) -> tuple[list[str], list[str]]:
        """Extract hints and related concepts from Claude's response."""
        hints = []
        related_concepts = []

        # Extract hints (look for common hint patterns)
        hint_patterns = [
            r'(?:hint|tip|suggestion):\s*([^\n]+)',
            r'(?:try|consider|think about)\s+([^.!?]+[.!?])',
        ]
        for pattern in hint_patterns:
            matches = re.findall(pattern, response_text, re.IGNORECASE)
            hints.extend([m.strip() for m in matches[:3]])  # Limit to 3 hints

        # Extract related concepts (look for logic-related terms)
        concept_keywords = [
            'modus ponens', 'modus tollens', 'conjunction', 'disjunction',
            'conditional', 'biconditional', 'negation', 'quantifier',
            'universal', 'existential', 'validity', 'soundness',
            'truth table', 'truth tree', 'natural deduction', 'inference rule',
            'tautology', 'contradiction', 'contingency', 'logical equivalence'
        ]
        text_lower = response_text.lower()
        for concept in concept_keywords:
            if concept in text_lower and concept.title() not in related_concepts:
                related_concepts.append(concept.title())

        return hints[:3], related_concepts[:5]  # Limit results

    async def chat(
        self,
        message: str,
        conversation_history: list[dict] = None,
        context: Union[dict, object, None] = None
    ) -> dict:
        """
        Send a message to Claude and get a response.

        Args:
            message: User's message
            conversation_history: Previous messages in the conversation
            context: Current context (problem, proof, chapter, etc.)

        Returns:
            Dict with message, hints, and related concepts
        """
        messages = []

        # Add conversation history
        if conversation_history:
            for msg in conversation_history:
                # Handle both dict and Pydantic models
                if hasattr(msg, 'model_dump'):
                    msg = msg.model_dump()
                elif hasattr(msg, 'dict'):
                    msg = msg.dict()
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

        # Build context-aware user message
        user_message = self._build_context_message(message, context)
        messages.append({"role": "user", "content": user_message})

        try:
            # Use async create method
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                system=SYSTEM_PROMPT,
                messages=messages
            )

            response_text = response.content[0].text

            # Extract hints and related concepts from response
            hints, related_concepts = self._extract_hints_and_concepts(response_text)

            return {
                "message": response_text,
                "hints": hints,
                "related_concepts": related_concepts
            }
        except anthropic.APIError as e:
            raise ClaudeServiceError(f"Claude API error: {str(e)}")
        except Exception as e:
            raise ClaudeServiceError(f"Unexpected error in chat: {str(e)}")

    async def chat_stream(
        self,
        message: str,
        conversation_history: list[dict] = None,
        context: Union[dict, object, None] = None
    ) -> AsyncGenerator[str, None]:
        """Stream a response from Claude with context awareness."""
        messages = []

        # Add conversation history
        if conversation_history:
            for msg in conversation_history:
                # Handle both dict and Pydantic models
                if hasattr(msg, 'model_dump'):
                    msg = msg.model_dump()
                elif hasattr(msg, 'dict'):
                    msg = msg.dict()
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

        # Build context-aware user message (same as chat())
        user_message = self._build_context_message(message, context)
        messages.append({"role": "user", "content": user_message})

        try:
            # Use async streaming
            async with self.client.messages.stream(
                model=self.model,
                max_tokens=2048,
                system=SYSTEM_PROMPT,
                messages=messages
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except anthropic.APIError as e:
            yield f"\n\n[Error: {str(e)}]"
        except Exception as e:
            yield f"\n\n[Error: Unexpected error in chat stream]"

    async def explain_proof(self, proof_text: str, logic_type: str = "TFL") -> str:
        """Get an explanation of a proof."""
        prompt = f"""Please explain this {logic_type} proof step by step.
For each line, explain what rule is being used and why it's valid.

Proof:
{proof_text}

Provide:
1. A brief overview of the proof strategy
2. Line-by-line explanation
3. Key insights about the proof structure"""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except anthropic.APIError as e:
            raise ClaudeServiceError(f"Claude API error: {str(e)}")

    async def get_hint(
        self,
        problem_description: str,
        current_progress: str = "",
        hint_level: int = 1
    ) -> str:
        """
        Get a progressive hint for a problem.

        hint_level:
        1 = Subtle hint (general direction)
        2 = Moderate hint (specific strategy)
        3 = Direct hint (explicit next step)
        """
        level_descriptions = {
            1: "Give a subtle hint that points in the right direction without revealing the answer. Be encouraging but vague.",
            2: "Give a moderate hint that suggests a specific strategy or rule to consider, but don't give away the exact steps.",
            3: "Give a direct, explicit hint about exactly what the next step should be."
        }

        prompt = f"""Problem: {problem_description}

Student's current progress:
{current_progress if current_progress else "(No progress yet)"}

{level_descriptions.get(hint_level, level_descriptions[1])}

Provide a hint appropriate for this level."""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=512,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except anthropic.APIError as e:
            raise ClaudeServiceError(f"Claude API error: {str(e)}")

    async def explain_concept(self, concept: str, level: str = "intermediate") -> str:
        """
        Explain a logic concept at the appropriate level.

        level: beginner, intermediate, advanced
        """
        level_instructions = {
            "beginner": "Explain this for someone completely new to logic. Use simple language, everyday examples, and avoid technical jargon.",
            "intermediate": "Explain this for a student who has basic logic knowledge. Include proper terminology and some technical details.",
            "advanced": "Explain this at an advanced level, including formal definitions, edge cases, and connections to other logical concepts."
        }

        prompt = f"""Explain the concept: {concept}

{level_instructions.get(level, level_instructions['intermediate'])}

Include:
1. Definition
2. Examples
3. Common mistakes or misconceptions
4. How it relates to other concepts in formal logic"""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except anthropic.APIError as e:
            raise ClaudeServiceError(f"Claude API error: {str(e)}")

    async def translate_to_logic(
        self,
        sentence: str,
        logic_type: str = "TFL",
        available_symbols: dict = None
    ) -> str:
        """Translate an English sentence to logical notation."""
        symbol_context = ""
        if available_symbols:
            symbol_context = "\n\nUse these symbols:\n"
            for symbol, meaning in available_symbols.items():
                symbol_context += f"- {symbol}: {meaning}\n"

        prompt = f"""Translate this English sentence into {logic_type} notation:

"{sentence}"
{symbol_context}

Respond with ONLY the logical formula, no explanation. Use standard notation:
- ¬ for negation
- ∧ for conjunction (and)
- ∨ for disjunction (or)
- → for conditional (if...then)
- ↔ for biconditional (if and only if)
{"- ∀ for universal quantifier (for all)" if logic_type == "FOL" else ""}
{"- ∃ for existential quantifier (there exists)" if logic_type == "FOL" else ""}"""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=256,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except anthropic.APIError as e:
            raise ClaudeServiceError(f"Claude API error: {str(e)}")

    async def enhance_translation(
        self,
        formula: str,
        basic_translation: str,
        symbol_meanings: dict
    ) -> str:
        """Enhance a basic formula-to-English translation."""
        meanings = "\n".join([f"- {s}: {m}" for s, m in symbol_meanings.items()])

        prompt = f"""Given this logical formula: {formula}

And these symbol meanings:
{meanings}

A basic translation is: "{basic_translation}"

Please provide a more natural, fluent English translation that uses the provided meanings.
Respond with ONLY the improved translation, no explanation."""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=256,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except anthropic.APIError as e:
            raise ClaudeServiceError(f"Claude API error: {str(e)}")

    async def symbolize_argument(
        self,
        premises: list[str],
        conclusion: str,
        context: str = ""
    ) -> dict:
        """Help symbolize a natural language argument."""
        premises_text = "\n".join([f"P{i+1}: {p}" for i, p in enumerate(premises)])

        prompt = f"""Help symbolize this argument into formal logic.

Premises:
{premises_text}

Conclusion: {conclusion}

{f"Context: {context}" if context else ""}

Provide:
1. A symbol key (what each propositional letter means)
2. The symbolized premises
3. The symbolized conclusion
4. Brief explanation of your choices

Format your response as:
SYMBOL KEY:
P = ...
Q = ...

SYMBOLIZED PREMISES:
1. ...
2. ...

SYMBOLIZED CONCLUSION:
...

EXPLANATION:
..."""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text

            # Parse response into structured format
            parsed = self._parse_symbolize_response(response_text)
            return parsed
        except anthropic.APIError as e:
            raise ClaudeServiceError(f"Claude API error: {str(e)}")

    def _parse_symbolize_response(self, response_text: str) -> dict:
        """Parse the structured response from symbolize_argument."""
        result = {
            "raw_response": response_text,
            "symbol_key": {},
            "symbolized_premises": [],
            "symbolized_conclusion": "",
            "explanation": ""
        }

        # Try to extract symbol key
        symbol_key_match = re.search(
            r'SYMBOL KEY:\s*\n((?:[A-Z]\s*=\s*[^\n]+\n?)+)',
            response_text,
            re.IGNORECASE
        )
        if symbol_key_match:
            key_text = symbol_key_match.group(1)
            for line in key_text.strip().split('\n'):
                if '=' in line:
                    parts = line.split('=', 1)
                    if len(parts) == 2:
                        symbol = parts[0].strip()
                        meaning = parts[1].strip()
                        result["symbol_key"][symbol] = meaning

        # Try to extract symbolized premises
        premises_match = re.search(
            r'SYMBOLIZED PREMISES:\s*\n((?:\d+\.\s*[^\n]+\n?)+)',
            response_text,
            re.IGNORECASE
        )
        if premises_match:
            premises_text = premises_match.group(1)
            for line in premises_text.strip().split('\n'):
                # Remove numbering
                premise = re.sub(r'^\d+\.\s*', '', line.strip())
                if premise:
                    result["symbolized_premises"].append(premise)

        # Try to extract symbolized conclusion
        conclusion_match = re.search(
            r'SYMBOLIZED CONCLUSION:\s*\n([^\n]+)',
            response_text,
            re.IGNORECASE
        )
        if conclusion_match:
            result["symbolized_conclusion"] = conclusion_match.group(1).strip()

        # Try to extract explanation
        explanation_match = re.search(
            r'EXPLANATION:\s*\n(.+)',
            response_text,
            re.IGNORECASE | re.DOTALL
        )
        if explanation_match:
            result["explanation"] = explanation_match.group(1).strip()
        else:
            result["explanation"] = response_text

        return result
