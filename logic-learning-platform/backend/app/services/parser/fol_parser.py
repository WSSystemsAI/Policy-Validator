"""
FOL (First-Order Logic) Parser

Parses first-order logic formulas following forallx Cambridge notation.

Syntax (extends TFL):
- Predicates: F(x), G(a,b), Loves(x,y) (capital letter followed by terms)
- Constants: a, b, c, d, e (lowercase letters at start of alphabet)
- Variables: x, y, z, w, v, u (lowercase letters at end of alphabet)
- Functions: f(x), g(a,b) (lowercase letter followed by terms)
- Universal quantifier: ∀x, Ax, (x)
- Existential quantifier: ∃x, Ex, [x]
- Identity: x = y, a = b

Plus all TFL connectives.
"""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional, Union
from .tfl_parser import (
    ASTNode, Atom, TruthValue, Negation, BinaryOp,
    Token, TokenType as TFLTokenType
)


class TokenType(Enum):
    # TFL tokens
    ATOM = auto()
    NOT = auto()
    AND = auto()
    OR = auto()
    IMPLIES = auto()
    IFF = auto()
    LPAREN = auto()
    RPAREN = auto()
    TRUE = auto()
    FALSE = auto()
    EOF = auto()

    # FOL-specific tokens
    FORALL = auto()      # ∀, A (as quantifier)
    EXISTS = auto()      # ∃, E (as quantifier)
    VARIABLE = auto()    # x, y, z, w, v, u
    CONSTANT = auto()    # a, b, c, d, e
    PREDICATE = auto()   # F, G, H, ... (followed by parentheses)
    FUNCTION = auto()    # f, g, h, ... (lowercase, followed by parentheses)
    COMMA = auto()       # ,
    EQUALS = auto()      # =
    LBRACKET = auto()    # [
    RBRACKET = auto()    # ]


# FOL AST Nodes

@dataclass
class Variable(ASTNode):
    """Variable: x, y, z"""
    name: str

    def to_dict(self) -> dict:
        return {"type": "variable", "name": self.name}

    def to_string(self) -> str:
        return self.name

    def get_atoms(self) -> set[str]:
        return set()

    def get_free_variables(self) -> set[str]:
        return {self.name}


@dataclass
class Constant(ASTNode):
    """Constant: a, b, c"""
    name: str

    def to_dict(self) -> dict:
        return {"type": "constant", "name": self.name}

    def to_string(self) -> str:
        return self.name

    def get_atoms(self) -> set[str]:
        return set()

    def get_free_variables(self) -> set[str]:
        return set()


@dataclass
class Predicate(ASTNode):
    """Predicate: F(x), G(a,b), Loves(x,y)"""
    name: str
    arguments: list[ASTNode]

    def to_dict(self) -> dict:
        return {
            "type": "predicate",
            "name": self.name,
            "arguments": [arg.to_dict() for arg in self.arguments]
        }

    def to_string(self) -> str:
        args = ", ".join(arg.to_string() for arg in self.arguments)
        return f"{self.name}({args})"

    def get_atoms(self) -> set[str]:
        return set()

    def get_free_variables(self) -> set[str]:
        result = set()
        for arg in self.arguments:
            if hasattr(arg, 'get_free_variables'):
                result |= arg.get_free_variables()
        return result


@dataclass
class Function(ASTNode):
    """Function: f(x), g(a,b)"""
    name: str
    arguments: list[ASTNode]

    def to_dict(self) -> dict:
        return {
            "type": "function",
            "name": self.name,
            "arguments": [arg.to_dict() for arg in self.arguments]
        }

    def to_string(self) -> str:
        args = ", ".join(arg.to_string() for arg in self.arguments)
        return f"{self.name}({args})"

    def get_atoms(self) -> set[str]:
        return set()

    def get_free_variables(self) -> set[str]:
        result = set()
        for arg in self.arguments:
            if hasattr(arg, 'get_free_variables'):
                result |= arg.get_free_variables()
        return result


@dataclass
class Identity(ASTNode):
    """Identity: x = y"""
    left: ASTNode
    right: ASTNode

    def to_dict(self) -> dict:
        return {
            "type": "identity",
            "left": self.left.to_dict(),
            "right": self.right.to_dict()
        }

    def to_string(self) -> str:
        return f"{self.left.to_string()} = {self.right.to_string()}"

    def get_atoms(self) -> set[str]:
        return set()

    def get_free_variables(self) -> set[str]:
        result = set()
        if hasattr(self.left, 'get_free_variables'):
            result |= self.left.get_free_variables()
        if hasattr(self.right, 'get_free_variables'):
            result |= self.right.get_free_variables()
        return result


@dataclass
class UniversalQuantifier(ASTNode):
    """Universal quantifier: ∀xF(x)"""
    variable: str
    formula: ASTNode

    def to_dict(self) -> dict:
        return {
            "type": "universal",
            "variable": self.variable,
            "formula": self.formula.to_dict()
        }

    def to_string(self) -> str:
        return f"∀{self.variable}{self.formula.to_string()}"

    def get_atoms(self) -> set[str]:
        return self.formula.get_atoms() if hasattr(self.formula, 'get_atoms') else set()

    def get_free_variables(self) -> set[str]:
        if hasattr(self.formula, 'get_free_variables'):
            return self.formula.get_free_variables() - {self.variable}
        return set()


@dataclass
class ExistentialQuantifier(ASTNode):
    """Existential quantifier: ∃xF(x)"""
    variable: str
    formula: ASTNode

    def to_dict(self) -> dict:
        return {
            "type": "existential",
            "variable": self.variable,
            "formula": self.formula.to_dict()
        }

    def to_string(self) -> str:
        return f"∃{self.variable}{self.formula.to_string()}"

    def get_atoms(self) -> set[str]:
        return self.formula.get_atoms() if hasattr(self.formula, 'get_atoms') else set()

    def get_free_variables(self) -> set[str]:
        if hasattr(self.formula, 'get_free_variables'):
            return self.formula.get_free_variables() - {self.variable}
        return set()


class FOLLexer:
    """Tokenizer for FOL formulas."""

    VARIABLES = set("xyzwvust")
    CONSTANTS = set("abcdemn")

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

            # Multi-character operators
            if self.peek(3) == "<->":
                tokens.append(Token(TokenType.IFF, "<->", start_pos))
                self.advance(3)
            elif self.peek(2) == "->":
                tokens.append(Token(TokenType.IMPLIES, "->", start_pos))
                self.advance(2)
            elif char == "(":
                tokens.append(Token(TokenType.LPAREN, "(", start_pos))
                self.advance()
            elif char == ")":
                tokens.append(Token(TokenType.RPAREN, ")", start_pos))
                self.advance()
            elif char == "[":
                tokens.append(Token(TokenType.LBRACKET, "[", start_pos))
                self.advance()
            elif char == "]":
                tokens.append(Token(TokenType.RBRACKET, "]", start_pos))
                self.advance()
            elif char == ",":
                tokens.append(Token(TokenType.COMMA, ",", start_pos))
                self.advance()
            elif char in {"¬", "~", "!"}:
                tokens.append(Token(TokenType.NOT, char, start_pos))
                self.advance()
            elif char in {"∧", "&", "^"}:
                tokens.append(Token(TokenType.AND, char, start_pos))
                self.advance()
            elif char in {"∨", "|"}:
                tokens.append(Token(TokenType.OR, char, start_pos))
                self.advance()
            elif char in {"→", ">"}:
                tokens.append(Token(TokenType.IMPLIES, char, start_pos))
                self.advance()
            elif char in {"↔"}:
                tokens.append(Token(TokenType.IFF, char, start_pos))
                self.advance()
            elif char == "=":
                tokens.append(Token(TokenType.EQUALS, char, start_pos))
                self.advance()
            elif char == "∀":
                tokens.append(Token(TokenType.FORALL, char, start_pos))
                self.advance()
            elif char == "∃":
                tokens.append(Token(TokenType.EXISTS, char, start_pos))
                self.advance()
            elif char == "⊤":
                tokens.append(Token(TokenType.TRUE, char, start_pos))
                self.advance()
            elif char == "⊥":
                tokens.append(Token(TokenType.FALSE, char, start_pos))
                self.advance()
            elif char.isupper():
                # Could be predicate or atomic variable
                name = ""
                while self.pos < self.length and self.text[self.pos].isalnum():
                    name += self.text[self.pos]
                    self.advance()

                # Check for quantifier-style notation
                if name == "A" or name == "All":
                    tokens.append(Token(TokenType.FORALL, name, start_pos))
                elif name == "E" or name == "Exists":
                    tokens.append(Token(TokenType.EXISTS, name, start_pos))
                else:
                    # Look ahead to see if it's a predicate
                    self.skip_whitespace()
                    if self.pos < self.length and self.text[self.pos] == "(":
                        tokens.append(Token(TokenType.PREDICATE, name, start_pos))
                    else:
                        # It's an atomic proposition (TFL style)
                        tokens.append(Token(TokenType.ATOM, name, start_pos))

            elif char.islower():
                # Could be variable, constant, or function
                name = char
                self.advance()

                # Variables and constants are single letters
                # Functions can be multi-character or single char followed by (
                # But single-char variables (xyzwvust) take precedence
                if char in self.VARIABLES:
                    tokens.append(Token(TokenType.VARIABLE, name, start_pos))
                elif char in self.CONSTANTS:
                    tokens.append(Token(TokenType.CONSTANT, name, start_pos))
                else:
                    # Look ahead to determine if it's a function
                    self.skip_whitespace()
                    if self.pos < self.length and self.text[self.pos] == "(":
                        tokens.append(Token(TokenType.FUNCTION, name, start_pos))
                    else:
                        # Default to variable
                        tokens.append(Token(TokenType.VARIABLE, name, start_pos))
            else:
                raise SyntaxError(f"Unexpected character '{char}' at position {start_pos}")

        tokens.append(Token(TokenType.EOF, "", self.pos))
        return tokens


class FOLParser:
    """
    Recursive descent parser for FOL formulas.
    Extends TFL parser with quantifiers and predicates.
    """

    def __init__(self):
        self.tokens: list[Token] = []
        self.pos = 0

    def current_token(self) -> Token:
        return self.tokens[self.pos]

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
        """Parse a FOL formula and return its AST."""
        lexer = FOLLexer(formula)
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
        left = self.parse_conditional()

        while self.current_token().type == TokenType.IFF:
            self.consume()
            right = self.parse_conditional()
            left = BinaryOp("iff", left, right)

        return left

    def parse_conditional(self) -> ASTNode:
        left = self.parse_disjunction()

        if self.current_token().type == TokenType.IMPLIES:
            self.consume()
            right = self.parse_conditional()
            return BinaryOp("implies", left, right)

        return left

    def parse_disjunction(self) -> ASTNode:
        left = self.parse_conjunction()

        while self.current_token().type == TokenType.OR:
            self.consume()
            right = self.parse_conjunction()
            left = BinaryOp("or", left, right)

        return left

    def parse_conjunction(self) -> ASTNode:
        left = self.parse_negation()

        while self.current_token().type == TokenType.AND:
            self.consume()
            right = self.parse_negation()
            left = BinaryOp("and", left, right)

        return left

    def parse_negation(self) -> ASTNode:
        if self.current_token().type == TokenType.NOT:
            self.consume()
            operand = self.parse_negation()
            return Negation(operand)

        return self.parse_quantifier()

    def parse_quantifier(self) -> ASTNode:
        if self.current_token().type == TokenType.FORALL:
            self.consume()
            var_token = self.consume(TokenType.VARIABLE)
            formula = self.parse_quantifier()  # Allow nested quantifiers
            return UniversalQuantifier(var_token.value, formula)

        elif self.current_token().type == TokenType.EXISTS:
            self.consume()
            var_token = self.consume(TokenType.VARIABLE)
            formula = self.parse_quantifier()
            return ExistentialQuantifier(var_token.value, formula)

        return self.parse_atomic()

    def parse_atomic(self) -> ASTNode:
        """Parse atomic formulas: predicates, identity, truth values, atoms."""
        token = self.current_token()

        if token.type == TokenType.PREDICATE:
            return self.parse_predicate()

        elif token.type == TokenType.FUNCTION:
            return self.parse_function()

        elif token.type in (TokenType.VARIABLE, TokenType.CONSTANT):
            # Could be identity: x = y
            left = self.parse_term()
            if self.current_token().type == TokenType.EQUALS:
                self.consume()
                right = self.parse_term()
                return Identity(left, right)
            # Standalone term isn't valid in FOL
            raise SyntaxError(f"Unexpected standalone term at position {token.position}")

        elif token.type == TokenType.ATOM:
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

    def parse_predicate(self) -> Predicate:
        """Parse predicate: F(x), G(a,b)"""
        name_token = self.consume(TokenType.PREDICATE)
        self.consume(TokenType.LPAREN)

        arguments = []
        if self.current_token().type != TokenType.RPAREN:
            arguments.append(self.parse_term())
            while self.current_token().type == TokenType.COMMA:
                self.consume()
                arguments.append(self.parse_term())

        self.consume(TokenType.RPAREN)
        return Predicate(name_token.value, arguments)

    def parse_function(self) -> Function:
        """Parse function: f(x), g(a,b)"""
        name_token = self.consume(TokenType.FUNCTION)
        self.consume(TokenType.LPAREN)

        arguments = []
        if self.current_token().type != TokenType.RPAREN:
            arguments.append(self.parse_term())
            while self.current_token().type == TokenType.COMMA:
                self.consume()
                arguments.append(self.parse_term())

        self.consume(TokenType.RPAREN)
        return Function(name_token.value, arguments)

    def parse_term(self) -> ASTNode:
        """Parse term: variable, constant, or function."""
        token = self.current_token()

        if token.type == TokenType.VARIABLE:
            self.consume()
            return Variable(token.value)

        elif token.type == TokenType.CONSTANT:
            self.consume()
            return Constant(token.value)

        elif token.type == TokenType.FUNCTION:
            return self.parse_function()

        else:
            raise SyntaxError(
                f"Expected term but got '{token.value}' at position {token.position}"
            )

    def validate(self, formula: str) -> dict:
        """Validate a formula and return result."""
        try:
            ast = self.parse(formula)
            free_vars = ast.get_free_variables() if hasattr(ast, 'get_free_variables') else set()
            return {
                "is_valid": True,
                "ast": ast.to_dict(),
                "normalized": ast.to_string(),
                "free_variables": list(free_vars)
            }
        except SyntaxError as e:
            return {
                "is_valid": False,
                "error": str(e)
            }
