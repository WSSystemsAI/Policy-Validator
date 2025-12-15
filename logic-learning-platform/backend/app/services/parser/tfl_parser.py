"""
TFL (Truth-Functional Logic) Parser

Parses propositional logic formulas following forallx Cambridge notation.

Syntax:
- Atomic sentences: A, B, C, ... P, Q, R, ... (capital letters)
- Negation: ¬A or ~A or !A
- Conjunction: A ∧ B or A & B or A ^ B
- Disjunction: A ∨ B or A | B or A v B
- Conditional: A → B or A -> B or A > B
- Biconditional: A ↔ B or A <-> B or A = B
- Parentheses: (A ∧ B) → C
"""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional, Union


class TokenType(Enum):
    ATOM = auto()         # Propositional variable (A, B, P, Q, etc.)
    NOT = auto()          # ¬, ~, !
    AND = auto()          # ∧, &, ^
    OR = auto()           # ∨, |, v
    IMPLIES = auto()      # →, ->, >
    IFF = auto()          # ↔, <->, =
    LPAREN = auto()       # (
    RPAREN = auto()       # )
    TRUE = auto()         # ⊤, T, 1
    FALSE = auto()        # ⊥, F, 0
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: str
    position: int


class ASTNode:
    """Base class for AST nodes."""

    def to_dict(self) -> dict:
        raise NotImplementedError

    def to_string(self) -> str:
        raise NotImplementedError

    def get_atoms(self) -> set[str]:
        raise NotImplementedError


@dataclass
class Atom(ASTNode):
    """Atomic proposition."""
    name: str

    def to_dict(self) -> dict:
        return {"type": "atom", "name": self.name}

    def to_string(self) -> str:
        return self.name

    def get_atoms(self) -> set[str]:
        return {self.name}

    def evaluate(self, assignment: dict[str, bool]) -> bool:
        return assignment[self.name]


@dataclass
class TruthValue(ASTNode):
    """Truth value constant (⊤ or ⊥)."""
    value: bool

    def to_dict(self) -> dict:
        return {"type": "truth_value", "value": self.value}

    def to_string(self) -> str:
        return "⊤" if self.value else "⊥"

    def get_atoms(self) -> set[str]:
        return set()

    def evaluate(self, assignment: dict[str, bool]) -> bool:
        return self.value


@dataclass
class Negation(ASTNode):
    """Negation: ¬A"""
    operand: ASTNode

    def to_dict(self) -> dict:
        return {"type": "negation", "operand": self.operand.to_dict()}

    def to_string(self) -> str:
        if isinstance(self.operand, Atom) or isinstance(self.operand, TruthValue):
            return f"¬{self.operand.to_string()}"
        return f"¬({self.operand.to_string()})"

    def get_atoms(self) -> set[str]:
        return self.operand.get_atoms()

    def evaluate(self, assignment: dict[str, bool]) -> bool:
        return not self.operand.evaluate(assignment)


@dataclass
class BinaryOp(ASTNode):
    """Binary operation: A ∧ B, A ∨ B, A → B, A ↔ B"""
    operator: str
    left: ASTNode
    right: ASTNode

    def to_dict(self) -> dict:
        return {
            "type": "binary",
            "operator": self.operator,
            "left": self.left.to_dict(),
            "right": self.right.to_dict()
        }

    def to_string(self) -> str:
        left_str = self.left.to_string()
        right_str = self.right.to_string()

        # Add parentheses for clarity
        if isinstance(self.left, BinaryOp):
            left_str = f"({left_str})"
        if isinstance(self.right, BinaryOp):
            right_str = f"({right_str})"

        op_symbols = {
            "and": "∧",
            "or": "∨",
            "implies": "→",
            "iff": "↔"
        }
        return f"{left_str} {op_symbols.get(self.operator, self.operator)} {right_str}"

    def get_atoms(self) -> set[str]:
        return self.left.get_atoms() | self.right.get_atoms()

    def evaluate(self, assignment: dict[str, bool]) -> bool:
        left_val = self.left.evaluate(assignment)
        right_val = self.right.evaluate(assignment)

        if self.operator == "and":
            return left_val and right_val
        elif self.operator == "or":
            return left_val or right_val
        elif self.operator == "implies":
            return (not left_val) or right_val
        elif self.operator == "iff":
            return left_val == right_val
        else:
            raise ValueError(f"Unknown operator: {self.operator}")


class TFLLexer:
    """Tokenizer for TFL formulas."""

    # Symbol mappings
    NOT_SYMBOLS = {"¬", "~", "!", "not", "NOT"}
    AND_SYMBOLS = {"∧", "&", "^", "and", "AND", "."}
    OR_SYMBOLS = {"∨", "|", "v", "or", "OR", "+"}
    IMPLIES_SYMBOLS = {"→", "->", ">", "implies", "IMPLIES", "=>"}
    IFF_SYMBOLS = {"↔", "<->", "=", "iff", "IFF", "<=>"}
    TRUE_SYMBOLS = {"⊤", "T", "1", "true", "TRUE"}
    FALSE_SYMBOLS = {"⊥", "F", "0", "false", "FALSE"}

    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.length = len(text)

    def peek(self, n: int = 1) -> str:
        return self.text[self.pos:self.pos + n]

    def advance(self, n: int = 1):
        self.pos += n

    def skip_whitespace(self):
        while self.pos < self.length and self.text[self.pos].isspace():
            self.pos += 1

    def tokenize(self) -> list[Token]:
        tokens = []

        while self.pos < self.length:
            self.skip_whitespace()
            if self.pos >= self.length:
                break

            start_pos = self.pos
            char = self.text[self.pos]

            # Check multi-character operators first
            if self.peek(3) == "<->":
                tokens.append(Token(TokenType.IFF, "<->", start_pos))
                self.advance(3)
            elif self.peek(3) == "<=>":
                tokens.append(Token(TokenType.IFF, "<=>", start_pos))
                self.advance(3)
            elif self.peek(2) == "->":
                tokens.append(Token(TokenType.IMPLIES, "->", start_pos))
                self.advance(2)
            elif self.peek(2) == "=>":
                tokens.append(Token(TokenType.IMPLIES, "=>", start_pos))
                self.advance(2)
            elif char == "(":
                tokens.append(Token(TokenType.LPAREN, "(", start_pos))
                self.advance()
            elif char == ")":
                tokens.append(Token(TokenType.RPAREN, ")", start_pos))
                self.advance()
            elif char in self.NOT_SYMBOLS or char in {"¬", "~", "!"}:
                tokens.append(Token(TokenType.NOT, char, start_pos))
                self.advance()
            elif char in {"∧", "&", "^", "."}:
                tokens.append(Token(TokenType.AND, char, start_pos))
                self.advance()
            elif char in {"∨", "|", "+"}:
                tokens.append(Token(TokenType.OR, char, start_pos))
                self.advance()
            elif char == "v" and (self.pos + 1 >= self.length or not self.text[self.pos + 1].isalpha()):
                # 'v' alone is OR
                tokens.append(Token(TokenType.OR, char, start_pos))
                self.advance()
            elif char in {"→", ">"}:
                tokens.append(Token(TokenType.IMPLIES, char, start_pos))
                self.advance()
            elif char in {"↔", "="}:
                tokens.append(Token(TokenType.IFF, char, start_pos))
                self.advance()
            elif char == "⊤":
                tokens.append(Token(TokenType.TRUE, char, start_pos))
                self.advance()
            elif char == "⊥":
                tokens.append(Token(TokenType.FALSE, char, start_pos))
                self.advance()
            elif char.isupper():
                # Propositional variable
                tokens.append(Token(TokenType.ATOM, char, start_pos))
                self.advance()
            elif char.isalpha():
                # Could be a word operator
                word = ""
                while self.pos < self.length and self.text[self.pos].isalpha():
                    word += self.text[self.pos]
                    self.advance()

                word_lower = word.lower()
                if word_lower == "not":
                    tokens.append(Token(TokenType.NOT, word, start_pos))
                elif word_lower == "and":
                    tokens.append(Token(TokenType.AND, word, start_pos))
                elif word_lower == "or":
                    tokens.append(Token(TokenType.OR, word, start_pos))
                elif word_lower == "implies":
                    tokens.append(Token(TokenType.IMPLIES, word, start_pos))
                elif word_lower == "iff":
                    tokens.append(Token(TokenType.IFF, word, start_pos))
                elif word_lower == "true":
                    tokens.append(Token(TokenType.TRUE, word, start_pos))
                elif word_lower == "false":
                    tokens.append(Token(TokenType.FALSE, word, start_pos))
                else:
                    raise SyntaxError(f"Unknown word '{word}' at position {start_pos}")
            else:
                raise SyntaxError(f"Unexpected character '{char}' at position {start_pos}")

        tokens.append(Token(TokenType.EOF, "", self.pos))
        return tokens


class TFLParser:
    """
    Recursive descent parser for TFL formulas.

    Operator precedence (lowest to highest):
    1. ↔ (biconditional)
    2. → (conditional)
    3. ∨ (disjunction)
    4. ∧ (conjunction)
    5. ¬ (negation)
    """

    def __init__(self):
        self.tokens: list[Token] = []
        self.pos = 0

    def current_token(self) -> Token:
        return self.tokens[self.pos]

    def peek_token(self) -> Token:
        if self.pos + 1 < len(self.tokens):
            return self.tokens[self.pos + 1]
        return self.tokens[-1]

    def consume(self, expected_type: Optional[TokenType] = None) -> Token:
        token = self.current_token()
        if expected_type and token.type != expected_type:
            raise SyntaxError(
                f"Expected {expected_type.name} but got {token.type.name} "
                f"at position {token.position}"
            )
        self.pos += 1
        return token

    def parse(self, formula: str) -> ASTNode:
        """Parse a TFL formula and return its AST."""
        lexer = TFLLexer(formula)
        self.tokens = lexer.tokenize()
        self.pos = 0

        result = self.parse_biconditional()

        if self.current_token().type != TokenType.EOF:
            raise SyntaxError(
                f"Unexpected token '{self.current_token().value}' "
                f"at position {self.current_token().position}"
            )

        return result

    def parse_biconditional(self) -> ASTNode:
        """Parse biconditional (lowest precedence)."""
        left = self.parse_conditional()

        while self.current_token().type == TokenType.IFF:
            self.consume()
            right = self.parse_conditional()
            left = BinaryOp("iff", left, right)

        return left

    def parse_conditional(self) -> ASTNode:
        """Parse conditional (right-associative)."""
        left = self.parse_disjunction()

        if self.current_token().type == TokenType.IMPLIES:
            self.consume()
            right = self.parse_conditional()  # Right-associative
            return BinaryOp("implies", left, right)

        return left

    def parse_disjunction(self) -> ASTNode:
        """Parse disjunction."""
        left = self.parse_conjunction()

        while self.current_token().type == TokenType.OR:
            self.consume()
            right = self.parse_conjunction()
            left = BinaryOp("or", left, right)

        return left

    def parse_conjunction(self) -> ASTNode:
        """Parse conjunction."""
        left = self.parse_negation()

        while self.current_token().type == TokenType.AND:
            self.consume()
            right = self.parse_negation()
            left = BinaryOp("and", left, right)

        return left

    def parse_negation(self) -> ASTNode:
        """Parse negation (highest precedence)."""
        if self.current_token().type == TokenType.NOT:
            self.consume()
            operand = self.parse_negation()  # Allow multiple negations
            return Negation(operand)

        return self.parse_primary()

    def parse_primary(self) -> ASTNode:
        """Parse primary expressions (atoms, parentheses, truth values)."""
        token = self.current_token()

        if token.type == TokenType.ATOM:
            self.consume()
            return Atom(token.value)

        elif token.type == TokenType.TRUE:
            self.consume()
            return TruthValue(True)

        elif token.type == TokenType.FALSE:
            self.consume()
            return TruthValue(False)

        elif token.type == TokenType.LPAREN:
            self.consume()
            expr = self.parse_biconditional()
            self.consume(TokenType.RPAREN)
            return expr

        else:
            raise SyntaxError(
                f"Unexpected token '{token.value}' at position {token.position}"
            )

    def validate(self, formula: str) -> dict:
        """Validate a formula and return result."""
        try:
            ast = self.parse(formula)
            return {
                "is_valid": True,
                "ast": ast.to_dict(),
                "normalized": ast.to_string(),
                "atoms": list(ast.get_atoms())
            }
        except SyntaxError as e:
            return {
                "is_valid": False,
                "error": str(e)
            }
