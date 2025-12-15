"""
Logic Translator

Translates between formal logic notation and natural English.
Provides rule-based translation for basic cases, with AI enhancement available.
"""

from typing import Optional
from .tfl_parser import TFLParser, ASTNode, Atom, TruthValue, Negation, BinaryOp
from .fol_parser import (
    FOLParser, Variable, Constant, Predicate, Function,
    Identity, UniversalQuantifier, ExistentialQuantifier
)


class LogicTranslator:
    """Translates between logical formulas and English."""

    def __init__(self):
        self.tfl_parser = TFLParser()
        self.fol_parser = FOLParser()

    def to_english(
        self,
        formula: str,
        logic_type: str = "TFL",
        symbol_meanings: Optional[dict[str, str]] = None
    ) -> str:
        """
        Translate a logical formula to English.

        Args:
            formula: The formula to translate
            logic_type: "TFL" or "FOL"
            symbol_meanings: Optional mapping of symbols to their meanings
                            e.g., {"P": "it is raining", "Q": "the ground is wet"}

        Returns:
            English translation
        """
        if logic_type == "TFL":
            parsed = self.tfl_parser.parse(formula)
        else:
            parsed = self.fol_parser.parse(formula)

        return self._ast_to_english(parsed, symbol_meanings or {})

    def _ast_to_english(self, node: ASTNode, meanings: dict[str, str]) -> str:
        """Convert AST node to English."""

        if isinstance(node, Atom):
            # Use meaning if provided, otherwise use the letter
            return meanings.get(node.name, node.name)

        elif isinstance(node, TruthValue):
            return "it is true" if node.value else "it is false"

        elif isinstance(node, Negation):
            inner = self._ast_to_english(node.operand, meanings)
            if isinstance(node.operand, Atom):
                return f"it is not the case that {inner}"
            return f"it is not the case that ({inner})"

        elif isinstance(node, BinaryOp):
            left = self._ast_to_english(node.left, meanings)
            right = self._ast_to_english(node.right, meanings)

            if node.operator == "and":
                return f"{left} and {right}"
            elif node.operator == "or":
                return f"either {left} or {right}"
            elif node.operator == "implies":
                return f"if {left}, then {right}"
            elif node.operator == "iff":
                return f"{left} if and only if {right}"

        elif isinstance(node, Variable):
            return node.name

        elif isinstance(node, Constant):
            return meanings.get(node.name, node.name)

        elif isinstance(node, Predicate):
            pred_meaning = meanings.get(node.name, node.name)
            args = [self._ast_to_english(arg, meanings) for arg in node.arguments]

            if len(args) == 1:
                return f"{args[0]} is {pred_meaning}"
            elif len(args) == 2:
                return f"{args[0]} {pred_meaning} {args[1]}"
            else:
                return f"{pred_meaning}({', '.join(args)})"

        elif isinstance(node, Identity):
            left = self._ast_to_english(node.left, meanings)
            right = self._ast_to_english(node.right, meanings)
            return f"{left} is identical to {right}"

        elif isinstance(node, UniversalQuantifier):
            inner = self._ast_to_english(node.formula, meanings)
            return f"for all {node.variable}, {inner}"

        elif isinstance(node, ExistentialQuantifier):
            inner = self._ast_to_english(node.formula, meanings)
            return f"there exists some {node.variable} such that {inner}"

        return str(node)

    def validate_formula(self, formula: str, logic_type: str = "TFL") -> dict:
        """Validate a formula and return result."""
        try:
            if logic_type == "TFL":
                result = self.tfl_parser.validate(formula)
            else:
                result = self.fol_parser.validate(formula)

            return {
                "is_valid": result.get("is_valid", False),
                "message": "Valid formula" if result.get("is_valid") else result.get("error", "Invalid formula")
            }
        except Exception as e:
            return {
                "is_valid": False,
                "message": str(e)
            }

    def get_connective_info(self) -> dict:
        """Get information about logical connectives."""
        return {
            "negation": {
                "symbol": "¬",
                "alternatives": ["~", "!", "not"],
                "name": "negation",
                "english": "not",
                "latex": "\\neg",
                "truth_condition": "¬P is true iff P is false"
            },
            "conjunction": {
                "symbol": "∧",
                "alternatives": ["&", "^", "and", "."],
                "name": "conjunction",
                "english": "and",
                "latex": "\\land",
                "truth_condition": "P ∧ Q is true iff both P and Q are true"
            },
            "disjunction": {
                "symbol": "∨",
                "alternatives": ["|", "v", "or", "+"],
                "name": "disjunction",
                "english": "or",
                "latex": "\\lor",
                "truth_condition": "P ∨ Q is true iff at least one of P or Q is true"
            },
            "conditional": {
                "symbol": "→",
                "alternatives": ["->", ">", "=>", "implies"],
                "name": "conditional",
                "english": "if...then",
                "latex": "\\rightarrow",
                "truth_condition": "P → Q is false iff P is true and Q is false"
            },
            "biconditional": {
                "symbol": "↔",
                "alternatives": ["<->", "=", "<=>", "iff"],
                "name": "biconditional",
                "english": "if and only if",
                "latex": "\\leftrightarrow",
                "truth_condition": "P ↔ Q is true iff P and Q have the same truth value"
            }
        }

    def get_quantifier_info(self) -> dict:
        """Get information about quantifiers."""
        return {
            "universal": {
                "symbol": "∀",
                "alternatives": ["A", "All", "(x)"],
                "name": "universal quantifier",
                "english": "for all",
                "latex": "\\forall",
                "semantics": "∀xF(x) is true iff F(x) is true for every object in the domain"
            },
            "existential": {
                "symbol": "∃",
                "alternatives": ["E", "Exists", "[x]"],
                "name": "existential quantifier",
                "english": "there exists",
                "latex": "\\exists",
                "semantics": "∃xF(x) is true iff F(x) is true for at least one object in the domain"
            }
        }

    def parse_english_connectives(self, text: str) -> list[dict]:
        """
        Identify logical connectives in English text.
        Useful for helping users translate English to logic.
        """
        connective_patterns = [
            {"pattern": "not", "connective": "¬", "type": "negation"},
            {"pattern": "it is not the case that", "connective": "¬", "type": "negation"},
            {"pattern": "and", "connective": "∧", "type": "conjunction"},
            {"pattern": "but", "connective": "∧", "type": "conjunction"},
            {"pattern": "or", "connective": "∨", "type": "disjunction"},
            {"pattern": "either...or", "connective": "∨", "type": "disjunction"},
            {"pattern": "if...then", "connective": "→", "type": "conditional"},
            {"pattern": "only if", "connective": "→", "type": "conditional"},
            {"pattern": "unless", "connective": "∨/→", "type": "conditional/disjunction"},
            {"pattern": "if and only if", "connective": "↔", "type": "biconditional"},
            {"pattern": "just in case", "connective": "↔", "type": "biconditional"},
            {"pattern": "necessary and sufficient", "connective": "↔", "type": "biconditional"},
        ]

        found = []
        text_lower = text.lower()

        for pattern_info in connective_patterns:
            if pattern_info["pattern"] in text_lower:
                found.append(pattern_info)

        return found
