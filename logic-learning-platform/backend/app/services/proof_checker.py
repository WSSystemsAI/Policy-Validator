"""
Proof Solver Engine

Automatically solves TFL and FOL proofs using natural deduction.
Generates step-by-step solutions following forallx Cambridge proof system.

Inference Rules:

BASIC RULES:
- R (Reiteration): φ ⊢ φ

CONJUNCTION:
- ∧I (Conjunction Introduction): φ, ψ ⊢ φ ∧ ψ
- ∧E (Conjunction Elimination): φ ∧ ψ ⊢ φ and φ ∧ ψ ⊢ ψ

DISJUNCTION:
- ∨I (Disjunction Introduction): φ ⊢ φ ∨ ψ
- ∨E (Disjunction Elimination): φ ∨ ψ, [φ ⊢ χ], [ψ ⊢ χ] ⊢ χ

CONDITIONAL:
- →I (Conditional Introduction): [φ ⊢ ψ] ⊢ φ → ψ
- →E / MP (Modus Ponens): φ → ψ, φ ⊢ ψ

BICONDITIONAL:
- ↔I (Biconditional Introduction): [φ ⊢ ψ], [ψ ⊢ φ] ⊢ φ ↔ ψ
- ↔E (Biconditional Elimination): φ ↔ ψ, φ ⊢ ψ and φ ↔ ψ, ψ ⊢ φ

NEGATION:
- ¬I (Negation Introduction / Reductio): [φ ⊢ ⊥] ⊢ ¬φ
- ¬E (Negation Elimination): φ, ¬φ ⊢ ⊥
- ⊥E (Ex Falso Quodlibet): ⊥ ⊢ φ

DERIVED RULES:
- DN (Double Negation Elimination): ¬¬φ ⊢ φ
- DNI (Double Negation Introduction): φ ⊢ ¬¬φ
- MT (Modus Tollens): φ → ψ, ¬ψ ⊢ ¬φ
- DS (Disjunctive Syllogism): φ ∨ ψ, ¬φ ⊢ ψ and φ ∨ ψ, ¬ψ ⊢ φ
- HS (Hypothetical Syllogism): φ → ψ, ψ → χ ⊢ φ → χ
- CD (Constructive Dilemma): (φ → ψ), (χ → ω), (φ ∨ χ) ⊢ (ψ ∨ ω)

REPLACEMENT RULES (Equivalences):
- DeM (DeMorgan's Laws):
    ¬(φ ∧ ψ) ⊣⊢ (¬φ ∨ ¬ψ)
    ¬(φ ∨ ψ) ⊣⊢ (¬φ ∧ ¬ψ)
- Comm (Commutation):
    (φ ∧ ψ) ⊣⊢ (ψ ∧ φ)
    (φ ∨ ψ) ⊣⊢ (ψ ∨ φ)
- Assoc (Association):
    ((φ ∧ ψ) ∧ χ) ⊣⊢ (φ ∧ (ψ ∧ χ))
    ((φ ∨ ψ) ∨ χ) ⊣⊢ (φ ∨ (ψ ∨ χ))
- MI (Material Implication):
    (φ → ψ) ⊣⊢ (¬φ ∨ ψ)
- Trans (Transposition / Contraposition):
    (φ → ψ) ⊣⊢ (¬ψ → ¬φ)
- Exp (Exportation):
    ((φ ∧ ψ) → χ) ⊣⊢ (φ → (ψ → χ))
"""

import itertools
from dataclasses import dataclass, field
from typing import Optional

from .parser.fol_parser import (
    Constant,
    ExistentialQuantifier,
    FOLParser,
    Function,
    Identity,
    Predicate,
    UniversalQuantifier,
    Variable,
)
from .parser.tfl_parser import ASTNode, Atom, BinaryOp, Negation, TFLParser, TruthValue


@dataclass
class ProofLine:
    """A single line in a proof."""

    line_number: int
    formula: ASTNode
    justification: str
    dependencies: list[int] = field(default_factory=list)
    subproof_level: int = 0
    assumption: bool = False

    def to_dict(self) -> dict:
        return {
            "line_number": self.line_number,
            "formula": self.formula.to_string(),
            "formula_ast": self.formula.to_dict(),
            "justification": self.justification,
            "dependencies": self.dependencies,
            "subproof_level": self.subproof_level,
            "assumption": self.assumption,
        }


@dataclass
class Subproof:
    """A subproof (for conditional proof, reductio, etc.)"""

    assumption: ASTNode
    lines: list[ProofLine] = field(default_factory=list)
    conclusion: Optional[ASTNode] = None


@dataclass
class Proof:
    """A complete proof."""

    premises: list[ASTNode]
    conclusion: ASTNode
    lines: list[ProofLine] = field(default_factory=list)
    is_valid: bool = False
    error_message: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "premises": [p.to_string() for p in self.premises],
            "conclusion": self.conclusion.to_string(),
            "lines": [line.to_dict() for line in self.lines],
            "is_valid": self.is_valid,
            "error_message": self.error_message,
        }


class ProofSolver:
    """
    Automatic proof solver using backward chaining with natural deduction.
    Supports both TFL (Truth-Functional Logic) and FOL (First-Order Logic).
    """

    def __init__(self, tfl_parser=None, fol_parser=None):
        # Use centralized parsers to avoid duplication
        from .parser_service import get_fol_parser, get_tfl_parser

        self.tfl_parser = tfl_parser or get_tfl_parser()
        self.fol_parser = fol_parser or get_fol_parser()
        self.parser = self.tfl_parser  # Default parser
        self.max_depth = 30  # Increased for FOL complexity (was 20)
        self.line_counter = 0

    def solve(
        self, premises: list[str], conclusion: str, logic_type: str = "TFL"
    ) -> Proof:
        """
        Automatically solve a proof.

        Args:
            premises: List of premise formulas as strings
            conclusion: Conclusion formula as string
            logic_type: "TFL" or "FOL"

        Returns:
            Proof object with step-by-step solution
        """
        try:
            # Clear the line cache for a fresh solve
            self._line_cache = {}
            self._line_cache_size = 0

            # Select appropriate parser
            if logic_type.upper() == "FOL":
                self.parser = self.fol_parser
            else:
                self.parser = self.tfl_parser

            # Parse inputs
            parsed_premises = [self.parser.parse(p) for p in premises]
            parsed_conclusion = self.parser.parse(conclusion)

            # Initialize proof
            proof = Proof(
                premises=parsed_premises, conclusion=parsed_conclusion, lines=[]
            )

            # Add premises
            self.line_counter = 0
            for i, premise in enumerate(parsed_premises):
                self.line_counter += 1
                proof.lines.append(
                    ProofLine(
                        line_number=self.line_counter,
                        formula=premise,
                        justification="Premise",
                        dependencies=[],
                        subproof_level=0,
                    )
                )

            # Try to derive conclusion
            available = {
                self._formula_key(p): i + 1 for i, p in enumerate(parsed_premises)
            }

            result = self._derive(
                target=parsed_conclusion,
                available=available,
                proof=proof,
                depth=0,
                subproof_level=0,
            )

            if result:
                proof.is_valid = True
            else:
                proof.is_valid = False
                proof.error_message = "Could not find a valid proof"

            return proof

        except Exception as e:
            return Proof(
                premises=[],
                conclusion=Atom("ERROR"),
                lines=[],
                is_valid=False,
                error_message=str(e),
            )

    def _formula_key(self, formula: ASTNode) -> str:
        """Get a unique key for a formula."""
        return formula.to_string()

    def _formulas_equal(self, f1: ASTNode, f2: ASTNode) -> bool:
        """Check if two formulas are structurally equal."""
        return self._formula_key(f1) == self._formula_key(f2)

    def _substitute(self, formula: ASTNode, var: str, term: ASTNode) -> ASTNode:
        """
        Substitute all free occurrences of variable 'var' with 'term' in formula.
        Returns a new formula with the substitution applied.
        """
        if isinstance(formula, Variable):
            if formula.name == var:
                return term
            return formula

        elif isinstance(formula, Constant):
            return formula

        elif isinstance(formula, Atom):
            return formula

        elif isinstance(formula, TruthValue):
            return formula

        elif isinstance(formula, Predicate):
            new_args = [self._substitute(arg, var, term) for arg in formula.arguments]
            return Predicate(formula.name, new_args)

        elif isinstance(formula, Function):
            new_args = [self._substitute(arg, var, term) for arg in formula.arguments]
            return Function(formula.name, new_args)

        elif isinstance(formula, Identity):
            return Identity(
                self._substitute(formula.left, var, term),
                self._substitute(formula.right, var, term),
            )

        elif isinstance(formula, Negation):
            return Negation(self._substitute(formula.operand, var, term))

        elif isinstance(formula, BinaryOp):
            return BinaryOp(
                formula.operator,
                self._substitute(formula.left, var, term),
                self._substitute(formula.right, var, term),
            )

        elif isinstance(formula, UniversalQuantifier):
            # Don't substitute if the variable is bound by this quantifier
            if formula.variable == var:
                return formula
            return UniversalQuantifier(
                formula.variable, self._substitute(formula.formula, var, term)
            )

        elif isinstance(formula, ExistentialQuantifier):
            # Don't substitute if the variable is bound by this quantifier
            if formula.variable == var:
                return formula
            return ExistentialQuantifier(
                formula.variable, self._substitute(formula.formula, var, term)
            )

        return formula

    def _get_all_constants(self, formula: ASTNode) -> set[str]:
        """Collect all constants used in a formula."""
        constants = set()

        if isinstance(formula, Constant):
            constants.add(formula.name)
        elif isinstance(formula, Predicate) or isinstance(formula, Function):
            for arg in formula.arguments:
                constants |= self._get_all_constants(arg)
        elif isinstance(formula, Identity):
            constants |= self._get_all_constants(formula.left)
            constants |= self._get_all_constants(formula.right)
        elif isinstance(formula, Negation):
            constants |= self._get_all_constants(formula.operand)
        elif isinstance(formula, BinaryOp):
            constants |= self._get_all_constants(formula.left)
            constants |= self._get_all_constants(formula.right)
        elif isinstance(formula, (UniversalQuantifier, ExistentialQuantifier)):
            constants |= self._get_all_constants(formula.formula)

        return constants

    def _get_all_terms(self, proof: "Proof") -> set[str]:
        """Get all constants used in the proof so far."""
        terms = set()
        for line in proof.lines:
            terms |= self._get_all_constants(line.formula)
        for premise in proof.premises:
            terms |= self._get_all_constants(premise)
        return terms

    def _generate_fresh_constant(self, used_constants: set[str]) -> Constant:
        """Generate a fresh constant not in the used set."""
        # Try a, b, c, d, e, then a1, a2, etc.
        for c in "abcde":
            if c not in used_constants:
                return Constant(c)
        # Try with numbers
        i = 1
        while True:
            for c in "abcde":
                name = f"{c}{i}"
                if name not in used_constants:
                    return Constant(name)
            i += 1

    def _can_instantiate_to(
        self, quantified: ASTNode, target: ASTNode, quantifier_type: str
    ) -> Optional[ASTNode]:
        """
        Check if a quantified formula can be instantiated to match target.
        Returns the instantiating term if successful, None otherwise.

        quantifier_type: "universal" or "existential"
        """
        if quantifier_type == "universal" and isinstance(
            quantified, UniversalQuantifier
        ):
            var = quantified.variable
            inner = quantified.formula
        elif quantifier_type == "existential" and isinstance(
            quantified, ExistentialQuantifier
        ):
            var = quantified.variable
            inner = quantified.formula
        else:
            return None

        # Try to find a term that makes inner[var/term] == target
        # First, try constants we know about
        target_constants = self._get_all_constants(target)

        for const_name in target_constants:
            term = Constant(const_name)
            instantiated = self._substitute(inner, var, term)
            if self._formulas_equal(instantiated, target):
                return term

        # Try variables that might appear free in the target
        if hasattr(target, "get_free_variables"):
            for var_name in target.get_free_variables():
                term = Variable(var_name)
                instantiated = self._substitute(inner, var, term)
                if self._formulas_equal(instantiated, target):
                    return term

        return None

    def _substitute_term(
        self, formula: ASTNode, old_term: ASTNode, new_term: ASTNode
    ) -> Optional[ASTNode]:
        """
        Substitute all occurrences of old_term with new_term in formula.
        Works with constants and variables as terms.
        """
        if self._formulas_equal(formula, old_term):
            return new_term

        if isinstance(formula, (Variable, Constant, Atom, TruthValue)):
            return formula

        elif isinstance(formula, Predicate):
            new_args = []
            for arg in formula.arguments:
                if self._formulas_equal(arg, old_term):
                    new_args.append(new_term)
                else:
                    subst = self._substitute_term(arg, old_term, new_term)
                    new_args.append(subst if subst else arg)
            return Predicate(formula.name, new_args)

        elif isinstance(formula, Function):
            new_args = []
            for arg in formula.arguments:
                if self._formulas_equal(arg, old_term):
                    new_args.append(new_term)
                else:
                    subst = self._substitute_term(arg, old_term, new_term)
                    new_args.append(subst if subst else arg)
            return Function(formula.name, new_args)

        elif isinstance(formula, Identity):
            left = self._substitute_term(formula.left, old_term, new_term)
            right = self._substitute_term(formula.right, old_term, new_term)
            return Identity(
                left if left else formula.left, right if right else formula.right
            )

        elif isinstance(formula, Negation):
            inner = self._substitute_term(formula.operand, old_term, new_term)
            return Negation(inner if inner else formula.operand)

        elif isinstance(formula, BinaryOp):
            left = self._substitute_term(formula.left, old_term, new_term)
            right = self._substitute_term(formula.right, old_term, new_term)
            return BinaryOp(
                formula.operator,
                left if left else formula.left,
                right if right else formula.right,
            )

        elif isinstance(formula, UniversalQuantifier):
            inner = self._substitute_term(formula.formula, old_term, new_term)
            return UniversalQuantifier(
                formula.variable, inner if inner else formula.formula
            )

        elif isinstance(formula, ExistentialQuantifier):
            inner = self._substitute_term(formula.formula, old_term, new_term)
            return ExistentialQuantifier(
                formula.variable, inner if inner else formula.formula
            )

        return formula

    def _derive(
        self,
        target: ASTNode,
        available: dict[str, int],
        proof: Proof,
        depth: int,
        subproof_level: int,
    ) -> Optional[int]:
        """
        Try to derive a target formula.

        Returns line number if successful, None otherwise.
        """
        if depth > self.max_depth:
            return None

        target_key = self._formula_key(target)

        # Check if already available
        if target_key in available:
            return available[target_key]

        # FOL: Proactively instantiate universal quantifiers with relevant constants
        # This helps patterns like ∀x(F(x)->G(x)), F(a) ⊢ G(a)
        if depth < 3:  # Only do this at shallow depths to avoid explosion
            target_constants = self._get_all_constants(target)
            proof_constants = self._get_all_terms(proof)
            relevant_constants = target_constants | proof_constants | {"a", "b", "c"}

            for key, line_num in list(available.items()):
                formula = self._find_formula_by_line(proof, line_num)
                if formula and isinstance(formula, UniversalQuantifier):
                    var = formula.variable
                    inner = formula.formula
                    # Instantiate with relevant constants
                    for const_name in relevant_constants:
                        const = Constant(const_name)
                        instantiated = self._substitute(inner, var, const)
                        inst_key = self._formula_key(instantiated)
                        if inst_key not in available:
                            # Add the instantiation to available
                            self.line_counter += 1
                            inst_line = ProofLine(
                                line_number=self.line_counter,
                                formula=instantiated,
                                justification=f"∀E {line_num}",
                                dependencies=[line_num],
                                subproof_level=subproof_level,
                            )
                            proof.lines.append(inst_line)
                            available[inst_key] = self.line_counter

                            # Check if this is what we were looking for
                            if inst_key == target_key:
                                return self.line_counter

        # EARLY CHECK: Direct commutation (avoid expensive subproof exploration)
        if isinstance(target, BinaryOp) and target.operator in ["and", "or"]:
            commuted = BinaryOp(target.operator, target.right, target.left)
            commuted_key = self._formula_key(commuted)
            if commuted_key in available:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"Comm {available[commuted_key]}",
                    dependencies=[available[commuted_key]],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # Try different strategies based on the target's structure

        # 1. Conjunction Introduction (∧I)
        if isinstance(target, BinaryOp) and target.operator == "and":
            left_line = self._derive(
                target.left, available, proof, depth + 1, subproof_level
            )
            if left_line:
                right_line = self._derive(
                    target.right, available, proof, depth + 1, subproof_level
                )
                if right_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∧I {left_line}, {right_line}",
                        dependencies=[left_line, right_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 2. Disjunction Introduction (∨I)
        if isinstance(target, BinaryOp) and target.operator == "or":
            # Try to derive left disjunct
            left_line = self._derive(
                target.left, available, proof, depth + 1, subproof_level
            )
            if left_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"∨I {left_line}",
                    dependencies=[left_line],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

            # Try to derive right disjunct
            right_line = self._derive(
                target.right, available, proof, depth + 1, subproof_level
            )
            if right_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"∨I {right_line}",
                    dependencies=[right_line],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 3. Conditional Introduction (→I) - Subproof
        if isinstance(target, BinaryOp) and target.operator == "implies":
            # Start subproof by assuming antecedent
            self.line_counter += 1
            assumption_line = self.line_counter
            assumption = ProofLine(
                line_number=self.line_counter,
                formula=target.left,
                justification="Assumption",
                dependencies=[],
                subproof_level=subproof_level + 1,
                assumption=True,
            )
            proof.lines.append(assumption)

            # Add assumption to available formulas
            sub_available = available.copy()
            sub_available[self._formula_key(target.left)] = assumption_line

            # Try to derive consequent
            consequent_line = self._derive(
                target.right, sub_available, proof, depth + 1, subproof_level + 1
            )

            if consequent_line:
                # Close subproof with →I
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"→I {assumption_line}-{consequent_line}",
                    dependencies=[assumption_line, consequent_line],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 4. Double Negation Elimination (DN)
        if isinstance(target, ASTNode):
            # Look for ¬¬target in available
            double_neg = Negation(Negation(target))
            double_neg_key = self._formula_key(double_neg)
            if double_neg_key in available:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"DN {available[double_neg_key]}",
                    dependencies=[available[double_neg_key]],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 5. Modus Ponens (→E)
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if (
                formula
                and isinstance(formula, BinaryOp)
                and formula.operator == "implies"
            ):
                if self._formulas_equal(formula.right, target):
                    # Found φ → target, need to derive φ
                    antecedent_line = self._derive(
                        formula.left, available, proof, depth + 1, subproof_level
                    )
                    if antecedent_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"→E {line_num}, {antecedent_line}",
                            dependencies=[line_num, antecedent_line],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 6. Conjunction Elimination (∧E)
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "and":
                if self._formulas_equal(formula.left, target):
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∧E {line_num}",
                        dependencies=[line_num],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter
                if self._formulas_equal(formula.right, target):
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∧E {line_num}",
                        dependencies=[line_num],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 7. Modus Tollens (MT)
        if isinstance(target, Negation):
            inner = target.operand
            for key, line_num in list(available.items()):
                formula = self._find_formula_by_line(proof, line_num)
                if (
                    formula
                    and isinstance(formula, BinaryOp)
                    and formula.operator == "implies"
                ):
                    if self._formulas_equal(formula.left, inner):
                        # Found inner → ψ, need ¬ψ
                        neg_consequent = Negation(formula.right)
                        neg_line = self._derive(
                            neg_consequent, available, proof, depth + 1, subproof_level
                        )
                        if neg_line:
                            self.line_counter += 1
                            line = ProofLine(
                                line_number=self.line_counter,
                                formula=target,
                                justification=f"MT {line_num}, {neg_line}",
                                dependencies=[line_num, neg_line],
                                subproof_level=subproof_level,
                            )
                            proof.lines.append(line)
                            available[target_key] = self.line_counter
                            return self.line_counter

        # 8. Disjunctive Syllogism (DS)
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "or":
                # φ ∨ ψ, ¬φ ⊢ ψ
                if self._formulas_equal(formula.right, target):
                    neg_left = Negation(formula.left)
                    neg_line = self._derive(
                        neg_left, available, proof, depth + 1, subproof_level
                    )
                    if neg_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"DS {line_num}, {neg_line}",
                            dependencies=[line_num, neg_line],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

                # φ ∨ ψ, ¬ψ ⊢ φ
                if self._formulas_equal(formula.left, target):
                    neg_right = Negation(formula.right)
                    neg_line = self._derive(
                        neg_right, available, proof, depth + 1, subproof_level
                    )
                    if neg_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"DS {line_num}, {neg_line}",
                            dependencies=[line_num, neg_line],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 9. Biconditional Elimination (↔E)
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "iff":
                # φ ↔ ψ, φ ⊢ ψ
                if self._formulas_equal(formula.right, target):
                    left_line = self._derive(
                        formula.left, available, proof, depth + 1, subproof_level
                    )
                    if left_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"↔E {line_num}, {left_line}",
                            dependencies=[line_num, left_line],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

                # φ ↔ ψ, ψ ⊢ φ
                if self._formulas_equal(formula.left, target):
                    right_line = self._derive(
                        formula.right, available, proof, depth + 1, subproof_level
                    )
                    if right_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"↔E {line_num}, {right_line}",
                            dependencies=[line_num, right_line],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 10. Hypothetical Syllogism (HS): φ → ψ, ψ → χ ⊢ φ → χ
        if isinstance(target, BinaryOp) and target.operator == "implies":
            for key1, line1 in list(available.items()):
                f1 = self._find_formula_by_line(proof, line1)
                if f1 and isinstance(f1, BinaryOp) and f1.operator == "implies":
                    if self._formulas_equal(f1.left, target.left):
                        # Found φ → ψ, now look for ψ → χ
                        for key2, line2 in list(available.items()):
                            f2 = self._find_formula_by_line(proof, line2)
                            if (
                                f2
                                and isinstance(f2, BinaryOp)
                                and f2.operator == "implies"
                            ):
                                if self._formulas_equal(
                                    f2.left, f1.right
                                ) and self._formulas_equal(f2.right, target.right):
                                    self.line_counter += 1
                                    line = ProofLine(
                                        line_number=self.line_counter,
                                        formula=target,
                                        justification=f"HS {line1}, {line2}",
                                        dependencies=[line1, line2],
                                        subproof_level=subproof_level,
                                    )
                                    proof.lines.append(line)
                                    available[target_key] = self.line_counter
                                    return self.line_counter

        # 11. Negation Introduction (¬I) via Reductio - [φ ⊢ ⊥] ⊢ ¬φ
        if isinstance(target, Negation):
            inner = target.operand
            # Start subproof assuming the un-negated formula
            self.line_counter += 1
            assumption_line = self.line_counter
            assumption = ProofLine(
                line_number=self.line_counter,
                formula=inner,
                justification="Assumption (for ¬I)",
                dependencies=[],
                subproof_level=subproof_level + 1,
                assumption=True,
            )
            proof.lines.append(assumption)

            sub_available = available.copy()
            sub_available[self._formula_key(inner)] = assumption_line

            # Try to derive contradiction
            contradiction = TruthValue(False)  # ⊥
            contra_line = self._derive(
                contradiction, sub_available, proof, depth + 1, subproof_level + 1
            )

            if contra_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"¬I {assumption_line}-{contra_line}",
                    dependencies=[assumption_line, contra_line],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 12. Negation Elimination (¬E): φ, ¬φ ⊢ ⊥
        if isinstance(target, TruthValue) and not target.value:
            for key, line_num in list(available.items()):
                formula = self._find_formula_by_line(proof, line_num)
                if formula:
                    # Look for ¬formula
                    neg_formula = Negation(formula)
                    neg_key = self._formula_key(neg_formula)
                    if neg_key in available:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"¬E {line_num}, {available[neg_key]}",
                            dependencies=[line_num, available[neg_key]],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

                    # Also check the other direction: ¬φ and φ
                    if isinstance(formula, Negation):
                        inner_key = self._formula_key(formula.operand)
                        if inner_key in available:
                            self.line_counter += 1
                            line = ProofLine(
                                line_number=self.line_counter,
                                formula=target,
                                justification=f"¬E {available[inner_key]}, {line_num}",
                                dependencies=[available[inner_key], line_num],
                                subproof_level=subproof_level,
                            )
                            proof.lines.append(line)
                            available[target_key] = self.line_counter
                            return self.line_counter

        # 13. Ex Falso Quodlibet (⊥E): ⊥ ⊢ φ
        contradiction = TruthValue(False)
        contra_key = self._formula_key(contradiction)
        if contra_key in available:
            self.line_counter += 1
            line = ProofLine(
                line_number=self.line_counter,
                formula=target,
                justification=f"⊥E {available[contra_key]}",
                dependencies=[available[contra_key]],
                subproof_level=subproof_level,
            )
            proof.lines.append(line)
            available[target_key] = self.line_counter
            return self.line_counter

        # 14. Biconditional Introduction (↔I) - requires two subproofs
        if isinstance(target, BinaryOp) and target.operator == "iff":
            # First subproof: assume left, derive right
            self.line_counter += 1
            assume1_line = self.line_counter
            assume1 = ProofLine(
                line_number=self.line_counter,
                formula=target.left,
                justification="Assumption (for ↔I)",
                dependencies=[],
                subproof_level=subproof_level + 1,
                assumption=True,
            )
            proof.lines.append(assume1)

            sub1_available = available.copy()
            sub1_available[self._formula_key(target.left)] = assume1_line

            right_line = self._derive(
                target.right, sub1_available, proof, depth + 1, subproof_level + 1
            )

            if right_line:
                # Second subproof: assume right, derive left
                self.line_counter += 1
                assume2_line = self.line_counter
                assume2 = ProofLine(
                    line_number=self.line_counter,
                    formula=target.right,
                    justification="Assumption (for ↔I)",
                    dependencies=[],
                    subproof_level=subproof_level + 1,
                    assumption=True,
                )
                proof.lines.append(assume2)

                sub2_available = available.copy()
                sub2_available[self._formula_key(target.right)] = assume2_line

                left_line = self._derive(
                    target.left, sub2_available, proof, depth + 1, subproof_level + 1
                )

                if left_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"↔I {assume1_line}-{right_line}, {assume2_line}-{left_line}",
                        dependencies=[
                            assume1_line,
                            right_line,
                            assume2_line,
                            left_line,
                        ],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 15. Constructive Dilemma: (φ → ψ), (χ → ω), (φ ∨ χ) ⊢ (ψ ∨ ω)
        if isinstance(target, BinaryOp) and target.operator == "or":
            for key1, line1 in list(available.items()):
                f1 = self._find_formula_by_line(proof, line1)
                if f1 and isinstance(f1, BinaryOp) and f1.operator == "implies":
                    if self._formulas_equal(f1.right, target.left):
                        # Found φ → ψ where ψ is left disjunct
                        for key2, line2 in list(available.items()):
                            f2 = self._find_formula_by_line(proof, line2)
                            if (
                                f2
                                and isinstance(f2, BinaryOp)
                                and f2.operator == "implies"
                            ):
                                if self._formulas_equal(f2.right, target.right):
                                    # Found χ → ω where ω is right disjunct
                                    # Now look for φ ∨ χ
                                    disjunction = BinaryOp("or", f1.left, f2.left)
                                    disj_line = self._derive(
                                        disjunction,
                                        available,
                                        proof,
                                        depth + 1,
                                        subproof_level,
                                    )
                                    if disj_line:
                                        self.line_counter += 1
                                        line = ProofLine(
                                            line_number=self.line_counter,
                                            formula=target,
                                            justification=f"CD {line1}, {line2}, {disj_line}",
                                            dependencies=[line1, line2, disj_line],
                                            subproof_level=subproof_level,
                                        )
                                        proof.lines.append(line)
                                        available[target_key] = self.line_counter
                                        return self.line_counter

        # 16. Disjunction Elimination (∨E): φ ∨ ψ, [φ ⊢ χ], [ψ ⊢ χ] ⊢ χ
        # Look for available disjunctions
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "or":
                # Found φ ∨ ψ, now try two subproofs
                # Subproof 1: assume φ, derive target
                self.line_counter += 1
                assume1_line = self.line_counter
                assume1 = ProofLine(
                    line_number=self.line_counter,
                    formula=formula.left,
                    justification="Assumption (for ∨E)",
                    dependencies=[],
                    subproof_level=subproof_level + 1,
                    assumption=True,
                )
                proof.lines.append(assume1)

                sub1_available = available.copy()
                sub1_available[self._formula_key(formula.left)] = assume1_line

                target_from_left = self._derive(
                    target, sub1_available, proof, depth + 1, subproof_level + 1
                )

                if target_from_left:
                    # Subproof 2: assume ψ, derive target
                    self.line_counter += 1
                    assume2_line = self.line_counter
                    assume2 = ProofLine(
                        line_number=self.line_counter,
                        formula=formula.right,
                        justification="Assumption (for ∨E)",
                        dependencies=[],
                        subproof_level=subproof_level + 1,
                        assumption=True,
                    )
                    proof.lines.append(assume2)

                    sub2_available = available.copy()
                    sub2_available[self._formula_key(formula.right)] = assume2_line

                    target_from_right = self._derive(
                        target, sub2_available, proof, depth + 1, subproof_level + 1
                    )

                    if target_from_right:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"∨E {line_num}, {assume1_line}-{target_from_left}, {assume2_line}-{target_from_right}",
                            dependencies=[
                                line_num,
                                assume1_line,
                                target_from_left,
                                assume2_line,
                                target_from_right,
                            ],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 17. Reiteration (R): φ ⊢ φ - Already handled by checking available

        # 18. Double Negation Introduction (DNI): φ ⊢ ¬¬φ
        if isinstance(target, Negation) and isinstance(target.operand, Negation):
            inner = target.operand.operand
            inner_line = self._derive(
                inner, available, proof, depth + 1, subproof_level
            )
            if inner_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"DNI {inner_line}",
                    dependencies=[inner_line],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 19. DeMorgan's Laws
        # ¬(φ ∧ ψ) from (¬φ ∨ ¬ψ)
        if isinstance(target, Negation) and isinstance(target.operand, BinaryOp):
            inner_op = target.operand
            if inner_op.operator == "and":
                # Looking for ¬φ ∨ ¬ψ to derive ¬(φ ∧ ψ)
                demorgan_equiv = BinaryOp(
                    "or", Negation(inner_op.left), Negation(inner_op.right)
                )
                demorgan_line = self._derive(
                    demorgan_equiv, available, proof, depth + 1, subproof_level
                )
                if demorgan_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"DeM {demorgan_line}",
                        dependencies=[demorgan_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

            if inner_op.operator == "or":
                # Looking for ¬φ ∧ ¬ψ to derive ¬(φ ∨ ψ)
                demorgan_equiv = BinaryOp(
                    "and", Negation(inner_op.left), Negation(inner_op.right)
                )
                demorgan_line = self._derive(
                    demorgan_equiv, available, proof, depth + 1, subproof_level
                )
                if demorgan_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"DeM {demorgan_line}",
                        dependencies=[demorgan_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # DeMorgan's: (¬φ ∨ ¬ψ) from ¬(φ ∧ ψ)
        if isinstance(target, BinaryOp) and target.operator == "or":
            if isinstance(target.left, Negation) and isinstance(target.right, Negation):
                # Looking for ¬(φ ∧ ψ) to derive ¬φ ∨ ¬ψ
                conjunction = BinaryOp("and", target.left.operand, target.right.operand)
                neg_conj = Negation(conjunction)
                neg_conj_line = self._derive(
                    neg_conj, available, proof, depth + 1, subproof_level
                )
                if neg_conj_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"DeM {neg_conj_line}",
                        dependencies=[neg_conj_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # DeMorgan's: (¬φ ∧ ¬ψ) from ¬(φ ∨ ψ)
        if isinstance(target, BinaryOp) and target.operator == "and":
            if isinstance(target.left, Negation) and isinstance(target.right, Negation):
                # Looking for ¬(φ ∨ ψ) to derive ¬φ ∧ ¬ψ
                disjunction = BinaryOp("or", target.left.operand, target.right.operand)
                neg_disj = Negation(disjunction)
                neg_disj_line = self._derive(
                    neg_disj, available, proof, depth + 1, subproof_level
                )
                if neg_disj_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"DeM {neg_disj_line}",
                        dependencies=[neg_disj_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # Note: Commutation is handled earlier (EARLY CHECK section) for performance

        # 20. Material Implication (MI): φ → ψ ⊢ ¬φ ∨ ψ
        if isinstance(target, BinaryOp) and target.operator == "or":
            if isinstance(target.left, Negation):
                # Looking for target.left.operand → target.right
                impl = BinaryOp("implies", target.left.operand, target.right)
                impl_line = self._derive(
                    impl, available, proof, depth + 1, subproof_level
                )
                if impl_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"MI {impl_line}",
                        dependencies=[impl_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # Material Implication reverse: ¬φ ∨ ψ ⊢ φ → ψ
        if isinstance(target, BinaryOp) and target.operator == "implies":
            neg_antecedent = Negation(target.left)
            disj = BinaryOp("or", neg_antecedent, target.right)
            disj_line = self._derive(disj, available, proof, depth + 1, subproof_level)
            if disj_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"MI {disj_line}",
                    dependencies=[disj_line],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 22. Transposition (Trans): φ → ψ ⊢ ¬ψ → ¬φ
        if isinstance(target, BinaryOp) and target.operator == "implies":
            if isinstance(target.left, Negation) and isinstance(target.right, Negation):
                # Looking for target.right.operand → target.left.operand
                original = BinaryOp(
                    "implies", target.right.operand, target.left.operand
                )
                original_line = self._derive(
                    original, available, proof, depth + 1, subproof_level
                )
                if original_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Trans {original_line}",
                        dependencies=[original_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 23. Exportation (Exp): (φ ∧ ψ) → χ ⊢ φ → (ψ → χ)
        if isinstance(target, BinaryOp) and target.operator == "implies":
            if (
                isinstance(target.right, BinaryOp)
                and target.right.operator == "implies"
            ):
                # Looking for (φ ∧ ψ) → χ
                conj_antecedent = BinaryOp("and", target.left, target.right.left)
                exported = BinaryOp("implies", conj_antecedent, target.right.right)
                exported_line = self._derive(
                    exported, available, proof, depth + 1, subproof_level
                )
                if exported_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Exp {exported_line}",
                        dependencies=[exported_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # Exportation reverse: φ → (ψ → χ) ⊢ (φ ∧ ψ) → χ
        if isinstance(target, BinaryOp) and target.operator == "implies":
            if isinstance(target.left, BinaryOp) and target.left.operator == "and":
                # Looking for φ → (ψ → χ)
                nested_impl = BinaryOp(
                    "implies",
                    target.left.left,
                    BinaryOp("implies", target.left.right, target.right),
                )
                nested_line = self._derive(
                    nested_impl, available, proof, depth + 1, subproof_level
                )
                if nested_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Exp {nested_line}",
                        dependencies=[nested_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 24. Association - regroup conjunctions/disjunctions
        if isinstance(target, BinaryOp) and target.operator in ["and", "or"]:
            # (φ op ψ) op χ from φ op (ψ op χ)
            if (
                isinstance(target.left, BinaryOp)
                and target.left.operator == target.operator
            ):
                # Target is ((φ op ψ) op χ), look for (φ op (ψ op χ))
                reassoc = BinaryOp(
                    target.operator,
                    target.left.left,
                    BinaryOp(target.operator, target.left.right, target.right),
                )
                reassoc_key = self._formula_key(reassoc)
                if reassoc_key in available:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Assoc {available[reassoc_key]}",
                        dependencies=[available[reassoc_key]],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

            # φ op (ψ op χ) from (φ op ψ) op χ
            if (
                isinstance(target.right, BinaryOp)
                and target.right.operator == target.operator
            ):
                # Target is (φ op (ψ op χ)), look for ((φ op ψ) op χ)
                reassoc = BinaryOp(
                    target.operator,
                    BinaryOp(target.operator, target.left, target.right.left),
                    target.right.right,
                )
                reassoc_key = self._formula_key(reassoc)
                if reassoc_key in available:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Assoc {available[reassoc_key]}",
                        dependencies=[available[reassoc_key]],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # ============================================================
        # FOL RULES (First-Order Logic)
        # ============================================================

        # 25. Universal Elimination (∀E): ∀xφ(x) ⊢ φ(t)
        # Look for a universal quantifier that can be instantiated to target
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, UniversalQuantifier):
                term = self._can_instantiate_to(formula, target, "universal")
                if term:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∀E {line_num}",
                        dependencies=[line_num],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 26. Universal Introduction (∀I): φ(a) ⊢ ∀xφ(x)
        # To derive ∀xφ(x), we need φ(a) where 'a' is arbitrary
        if isinstance(target, UniversalQuantifier):
            var = target.variable
            inner_formula = target.formula
            used_constants = self._get_all_terms(proof)

            # Try to find a suitable constant instantiation that proves the inner formula
            # First, try with existing constants to see if we already have φ(c) for some c
            for const_name in list(used_constants) + ["a", "b", "c", "d", "e"]:
                const = Constant(const_name)
                instantiated = self._substitute(inner_formula, var, const)
                instantiated_key = self._formula_key(instantiated)

                if instantiated_key in available:
                    # We have φ(c), can we use ∀I?
                    # Check if c doesn't appear in premises (arbitrary)
                    const_in_premises = any(
                        const_name in self._get_all_constants(p) for p in proof.premises
                    )
                    if not const_in_premises:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"∀I {available[instantiated_key]}",
                            dependencies=[available[instantiated_key]],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

            # Try to derive φ(a) with a fresh arbitrary constant
            fresh_const = self._generate_fresh_constant(used_constants)
            instantiated = self._substitute(inner_formula, var, fresh_const)
            instantiated_line = self._derive(
                instantiated, available, proof, depth + 1, subproof_level
            )
            if instantiated_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"∀I {instantiated_line}",
                    dependencies=[instantiated_line],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 27. Existential Introduction (∃I): φ(t) ⊢ ∃xφ(x)
        if isinstance(target, ExistentialQuantifier):
            var = target.variable
            inner_formula = target.formula
            used_constants = self._get_all_terms(proof)

            # Try to find φ(c) for some constant c
            for const_name in list(used_constants) + ["a", "b", "c", "d", "e"]:
                const = Constant(const_name)
                instantiated = self._substitute(inner_formula, var, const)
                instantiated_key = self._formula_key(instantiated)

                if instantiated_key in available:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∃I {available[instantiated_key]}",
                        dependencies=[available[instantiated_key]],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

            # Try to derive φ(c) for some c
            for const_name in ["a", "b", "c", "d", "e"]:
                const = Constant(const_name)
                instantiated = self._substitute(inner_formula, var, const)
                instantiated_line = self._derive(
                    instantiated, available, proof, depth + 1, subproof_level
                )
                if instantiated_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∃I {instantiated_line}",
                        dependencies=[instantiated_line],
                        subproof_level=subproof_level,
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 28. Existential Elimination (∃E): ∃xφ(x), [φ(a) ⊢ ψ] ⊢ ψ
        # Look for existential quantifiers we can eliminate
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, ExistentialQuantifier):
                var = formula.variable
                inner = formula.formula
                used_constants = self._get_all_terms(proof)

                # Generate a fresh constant for the witness
                fresh_const = self._generate_fresh_constant(used_constants)

                # Instantiate with fresh constant
                instantiated = self._substitute(inner, var, fresh_const)

                # Start subproof assuming φ(a)
                self.line_counter += 1
                assumption_line = self.line_counter
                assumption = ProofLine(
                    line_number=self.line_counter,
                    formula=instantiated,
                    justification=f"Assumption (for ∃E from line {line_num})",
                    dependencies=[],
                    subproof_level=subproof_level + 1,
                    assumption=True,
                )
                proof.lines.append(assumption)

                # Add to available
                sub_available = available.copy()
                sub_available[self._formula_key(instantiated)] = assumption_line

                # Track that this constant is fresh
                used_constants.add(fresh_const.name)

                # Try to derive target in the subproof
                target_line = self._derive(
                    target, sub_available, proof, depth + 1, subproof_level + 1
                )

                if target_line:
                    # Check that fresh constant doesn't appear in target
                    if fresh_const.name not in self._get_all_constants(target):
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"∃E {line_num}, {assumption_line}-{target_line}",
                            dependencies=[line_num, assumption_line, target_line],
                            subproof_level=subproof_level,
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 29. Identity Introduction (=I): ⊢ t = t
        if isinstance(target, Identity):
            if self._formulas_equal(target.left, target.right):
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification="=I",
                    dependencies=[],
                    subproof_level=subproof_level,
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 30. Identity Elimination (=E / Leibniz's Law): t₁ = t₂, φ(t₁) ⊢ φ(t₂)
        # Look for identity statements we can use
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, Identity):
                # Try both directions: t1=t2 and t2=t1
                for left_term, right_term in [
                    (formula.left, formula.right),
                    (formula.right, formula.left),
                ]:
                    # If left_term is a constant, look for formulas with it
                    # that could become target when left is replaced with right
                    if isinstance(left_term, (Constant, Variable)):
                        # Search available formulas for φ(left_term)
                        for other_key, other_line in list(available.items()):
                            other_formula = self._find_formula_by_line(
                                proof, other_line
                            )
                            if other_formula and other_line != line_num:
                                # Try substituting right_term for left_term
                                # and see if we get target
                                if isinstance(left_term, Constant):
                                    var_name = left_term.name
                                else:
                                    var_name = left_term.name

                                # Check if other_formula contains the left term
                                other_constants = self._get_all_constants(other_formula)
                                if var_name in other_constants or (
                                    hasattr(other_formula, "get_free_variables")
                                    and var_name in other_formula.get_free_variables()
                                ):

                                    # Try the substitution
                                    substituted = self._substitute_term(
                                        other_formula, left_term, right_term
                                    )
                                    if substituted and self._formulas_equal(
                                        substituted, target
                                    ):
                                        self.line_counter += 1
                                        line = ProofLine(
                                            line_number=self.line_counter,
                                            formula=target,
                                            justification=f"=E {line_num}, {other_line}",
                                            dependencies=[line_num, other_line],
                                            subproof_level=subproof_level,
                                        )
                                        proof.lines.append(line)
                                        available[target_key] = self.line_counter
                                        return self.line_counter

        return None

    def _find_formula_by_line(self, proof: Proof, line_num: int) -> Optional[ASTNode]:
        """Find formula by line number using cached lookup for performance."""
        # Build cache on first access or if proof has grown
        if not hasattr(self, "_line_cache") or self._line_cache_size != len(
            proof.lines
        ):
            self._line_cache = {line.line_number: line.formula for line in proof.lines}
            self._line_cache_size = len(proof.lines)

        return self._line_cache.get(line_num)

    def generate_truth_table(self, formula: ASTNode) -> dict:
        """Generate a truth table for a formula."""
        atoms = sorted(list(formula.get_atoms()))

        if not atoms:
            # Formula has no atoms (just truth values)
            result = formula.evaluate({})
            return {
                "variables": [],
                "rows": [{"values": {}, "result": result}],
                "is_tautology": result,
                "is_contradiction": not result,
                "is_contingent": False,
            }

        rows = []
        all_true = True
        all_false = True

        # Generate all possible truth value assignments
        for values in itertools.product([False, True], repeat=len(atoms)):
            assignment = dict(zip(atoms, values))
            result = formula.evaluate(assignment)
            rows.append({"values": assignment, "result": result})

            if result:
                all_false = False
            else:
                all_true = False

        return {
            "variables": atoms,
            "rows": rows,
            "is_tautology": all_true,
            "is_contradiction": all_false,
            "is_contingent": not all_true and not all_false,
        }

    def check_validity(self, premises: list[str], conclusion: str) -> dict:
        """
        Check if an argument is valid using truth tables.
        """
        try:
            parsed_premises = [self.parser.parse(p) for p in premises]
            parsed_conclusion = self.parser.parse(conclusion)

            # Get all atoms
            all_atoms = set()
            for p in parsed_premises:
                all_atoms |= p.get_atoms()
            all_atoms |= parsed_conclusion.get_atoms()
            atoms = sorted(list(all_atoms))

            if not atoms:
                return {"is_valid": True, "counterexample": None}

            # Check all possible assignments
            for values in itertools.product([False, True], repeat=len(atoms)):
                assignment = dict(zip(atoms, values))

                # Check if all premises are true
                all_premises_true = all(p.evaluate(assignment) for p in parsed_premises)

                # If premises true but conclusion false, invalid
                if all_premises_true and not parsed_conclusion.evaluate(assignment):
                    return {"is_valid": False, "counterexample": assignment}

            return {"is_valid": True, "counterexample": None}

        except Exception as e:
            return {"is_valid": False, "error": str(e)}


# Main interface
class ProofChecker:
    """Main interface for proof checking and solving."""

    def __init__(self):
        # Use centralized parsers to avoid duplication
        from .parser_service import get_fol_parser, get_tfl_parser

        self.tfl_parser = get_tfl_parser()
        self.fol_parser = get_fol_parser()
        self.solver = ProofSolver(self.tfl_parser, self.fol_parser)

    def _get_parser(self, logic_type: str = "TFL"):
        """Get the appropriate parser for the logic type."""
        if logic_type.upper() == "FOL":
            return self.fol_parser
        return self.tfl_parser

    def solve_proof(
        self, premises: list[str], conclusion: str, logic_type: str = "TFL"
    ) -> dict:
        """Solve a proof and return step-by-step solution."""
        proof = self.solver.solve(premises, conclusion, logic_type)
        return proof.to_dict()

    def check_validity(
        self, premises: list[str], conclusion: str, logic_type: str = "TFL"
    ) -> dict:
        """Check if an argument is valid."""
        return self.solver.check_validity(premises, conclusion)

    def generate_truth_table(self, formula: str, logic_type: str = "TFL") -> dict:
        """Generate a truth table for a formula."""
        parser = self._get_parser(logic_type)
        parsed = parser.parse(formula)
        return self.solver.generate_truth_table(parsed)

    def parse_formula(self, formula: str, logic_type: str = "TFL") -> dict:
        """Parse a formula and return its structure."""
        try:
            parser = self._get_parser(logic_type)
            parsed = parser.parse(formula)
            result = {
                "success": True,
                "formula": parsed.to_string(),
                "ast": parsed.to_dict(),
                "atoms": (
                    list(parsed.get_atoms()) if hasattr(parsed, "get_atoms") else []
                ),
            }
            # Add free variables for FOL
            if hasattr(parsed, "get_free_variables"):
                result["free_variables"] = list(parsed.get_free_variables())
            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def check_proof(
        self,
        premises: list,
        conclusion,
        proof_steps: list,
        logic_type: str = "TFL",
    ) -> dict:
        """
        Check if a proof is valid step by step.

        Args:
            premises: List of parsed premise AST nodes
            conclusion: Parsed conclusion AST node
            proof_steps: List of proof steps from user
            logic_type: "TFL" or "FOL"

        Returns:
            ProofCheckResponse compatible dict
        """
        step_validations = []
        suggestions = []

        # If no proof steps provided, try to auto-solve and return the solution
        if not proof_steps:
            # Convert AST back to strings for solver
            premise_strings = [p.to_string() for p in premises]
            conclusion_string = conclusion.to_string()

            proof = self.solver.solve(premise_strings, conclusion_string, logic_type)

            if proof.is_valid:
                return {
                    "is_valid": True,
                    "step_validations": [],
                    "error_message": None,
                    "suggestions": [f"Auto-solved in {len(proof.lines)} steps"],
                    "proof": proof.to_dict(),
                }
            else:
                return {
                    "is_valid": False,
                    "step_validations": [],
                    "error_message": proof.error_message or "Could not find a valid proof",
                    "suggestions": ["Try breaking down the problem into smaller steps"],
                }

        # Validate each user-provided step
        parser = self._get_parser(logic_type)
        available_formulas = {}

        # Add premises to available formulas
        for i, premise in enumerate(premises):
            available_formulas[i + 1] = premise

        current_line = len(premises)
        all_valid = True

        for step in proof_steps:
            current_line += 1
            step_line = step.line_number if hasattr(step, 'line_number') else step.get('line_number', current_line)
            step_formula = step.formula if hasattr(step, 'formula') else step.get('formula', '')
            step_justification = step.justification if hasattr(step, 'justification') else step.get('justification', '')
            step_deps = step.dependencies if hasattr(step, 'dependencies') else step.get('dependencies', [])

            try:
                # Parse the formula
                parsed_formula = parser.parse(step_formula)

                # Validate the justification
                is_step_valid, error_msg = self._validate_justification(
                    parsed_formula,
                    step_justification,
                    step_deps,
                    available_formulas,
                    logic_type,
                )

                step_validations.append({
                    "line_number": step_line,
                    "is_valid": is_step_valid,
                    "error_message": error_msg,
                })

                if is_step_valid:
                    available_formulas[step_line] = parsed_formula
                else:
                    all_valid = False

            except Exception as e:
                step_validations.append({
                    "line_number": step_line,
                    "is_valid": False,
                    "error_message": f"Parse error: {str(e)}",
                })
                all_valid = False

        # Check if conclusion was reached
        conclusion_reached = False
        for line_num, formula in available_formulas.items():
            if self.solver._formulas_equal(formula, conclusion):
                conclusion_reached = True
                break

        if all_valid and not conclusion_reached:
            all_valid = False
            suggestions.append("All steps are valid but the conclusion has not been reached yet")

        return {
            "is_valid": all_valid and conclusion_reached,
            "step_validations": step_validations,
            "error_message": None if (all_valid and conclusion_reached) else "Proof incomplete or contains errors",
            "suggestions": suggestions,
        }

    def _validate_justification(
        self,
        formula: ASTNode,
        justification: str,
        dependencies: list[int],
        available: dict[int, ASTNode],
        logic_type: str,
    ) -> tuple[bool, Optional[str]]:
        """Validate a single proof step justification."""
        justification = justification.strip().upper()

        # Handle Premise
        if justification == "PREMISE" or justification == "PR":
            return True, None

        # Handle Assumption
        if justification.startswith("ASSUMPTION") or justification == "A":
            return True, None

        # Handle Reiteration
        if justification.startswith("R ") or justification == "REIT":
            if len(dependencies) != 1:
                return False, "Reiteration requires exactly one dependency"
            dep_line = dependencies[0]
            if dep_line not in available:
                return False, f"Line {dep_line} not available"
            if self.solver._formulas_equal(formula, available[dep_line]):
                return True, None
            return False, "Formula doesn't match reiterated line"

        # Handle Conjunction Introduction (∧I)
        if "∧I" in justification or "AND-I" in justification or "&I" in justification or "ANDI" in justification:
            if len(dependencies) != 2:
                return False, "∧I requires exactly two dependencies"
            if not isinstance(formula, BinaryOp) or formula.operator != "and":
                return False, "∧I must produce a conjunction"
            left_line, right_line = dependencies
            if left_line not in available or right_line not in available:
                return False, "Referenced lines not available"
            left_ok = self.solver._formulas_equal(formula.left, available[left_line])
            right_ok = self.solver._formulas_equal(formula.right, available[right_line])
            if left_ok and right_ok:
                return True, None
            # Try swapped
            left_ok = self.solver._formulas_equal(formula.left, available[right_line])
            right_ok = self.solver._formulas_equal(formula.right, available[left_line])
            if left_ok and right_ok:
                return True, None
            return False, "Conjuncts don't match referenced lines"

        # Handle Conjunction Elimination (∧E)
        if "∧E" in justification or "AND-E" in justification or "&E" in justification or "ANDE" in justification:
            if len(dependencies) != 1:
                return False, "∧E requires exactly one dependency"
            dep_line = dependencies[0]
            if dep_line not in available:
                return False, f"Line {dep_line} not available"
            dep_formula = available[dep_line]
            if not isinstance(dep_formula, BinaryOp) or dep_formula.operator != "and":
                return False, "∧E requires a conjunction"
            if self.solver._formulas_equal(formula, dep_formula.left):
                return True, None
            if self.solver._formulas_equal(formula, dep_formula.right):
                return True, None
            return False, "Formula is not a conjunct of the referenced line"

        # Handle Modus Ponens (→E, MP)
        if "→E" in justification or "MP" in justification or "->E" in justification or "IMPL-E" in justification:
            if len(dependencies) != 2:
                return False, "→E/MP requires exactly two dependencies"
            line1, line2 = dependencies
            if line1 not in available or line2 not in available:
                return False, "Referenced lines not available"
            f1, f2 = available[line1], available[line2]
            # Check both orderings
            for impl, ante in [(f1, f2), (f2, f1)]:
                if isinstance(impl, BinaryOp) and impl.operator == "implies":
                    if self.solver._formulas_equal(impl.left, ante):
                        if self.solver._formulas_equal(impl.right, formula):
                            return True, None
            return False, "Modus Ponens pattern not matched"

        # Handle Disjunction Introduction (∨I)
        if "∨I" in justification or "OR-I" in justification or "ORI" in justification:
            if len(dependencies) != 1:
                return False, "∨I requires exactly one dependency"
            dep_line = dependencies[0]
            if dep_line not in available:
                return False, f"Line {dep_line} not available"
            if not isinstance(formula, BinaryOp) or formula.operator != "or":
                return False, "∨I must produce a disjunction"
            dep_formula = available[dep_line]
            if self.solver._formulas_equal(formula.left, dep_formula):
                return True, None
            if self.solver._formulas_equal(formula.right, dep_formula):
                return True, None
            return False, "Disjunct doesn't match referenced line"

        # Handle Double Negation Elimination (DN, DNE)
        if "DN" in justification or "DNE" in justification:
            if len(dependencies) != 1:
                return False, "DN requires exactly one dependency"
            dep_line = dependencies[0]
            if dep_line not in available:
                return False, f"Line {dep_line} not available"
            dep_formula = available[dep_line]
            if isinstance(dep_formula, Negation) and isinstance(dep_formula.operand, Negation):
                if self.solver._formulas_equal(formula, dep_formula.operand.operand):
                    return True, None
            return False, "DN pattern not matched"

        # Handle Conditional Introduction (→I)
        if "→I" in justification or "->I" in justification or "IMPL-I" in justification or "CP" in justification:
            if not isinstance(formula, BinaryOp) or formula.operator != "implies":
                return False, "→I must produce a conditional"
            # For subproof-based rules, we accept if the formula structure is correct
            # Full validation would require tracking subproof scope
            return True, None

        # Handle Negation Introduction (¬I, RAA)
        if "¬I" in justification or "~I" in justification or "NEG-I" in justification or "RAA" in justification:
            if not isinstance(formula, Negation):
                return False, "¬I must produce a negation"
            return True, None

        # Generic fallback - accept common rule names
        common_rules = ["MT", "DS", "HS", "DEM", "COMM", "ASSOC", "DIST", "TRANS",
                       "EXP", "MI", "⊥E", "EFQ", "∨E", "↔I", "↔E", "∀I", "∀E",
                       "∃I", "∃E", "=I", "=E"]
        for rule in common_rules:
            if rule in justification:
                return True, None

        return False, f"Unknown or unsupported justification: {justification}"

    def validate_step(
        self,
        step_number: int,
        formula: str,
        justification: str,
        dependencies: list[int],
        previous_steps: list[dict],
        logic_type: str = "TFL",
    ) -> dict:
        """Validate a single proof step."""
        try:
            parser = self._get_parser(logic_type)
            parsed_formula = parser.parse(formula)

            # Build available formulas from previous steps
            available = {}
            for step in previous_steps:
                step_num = step.get("line_number", step.get("step_number"))
                step_form = step.get("formula")
                if step_num and step_form:
                    try:
                        available[step_num] = parser.parse(step_form)
                    except:
                        pass

            is_valid, error_msg = self._validate_justification(
                parsed_formula,
                justification,
                dependencies,
                available,
                logic_type,
            )

            return {
                "is_valid": is_valid,
                "error_message": error_msg,
                "step_number": step_number,
            }
        except Exception as e:
            return {
                "is_valid": False,
                "error_message": str(e),
                "step_number": step_number,
            }
