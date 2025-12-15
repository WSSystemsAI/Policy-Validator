"""
Model Checker

Checks FOL formulas against models (interpretations).
Helps students understand:
- Truth in a model
- Validity vs satisfiability
- Counterexamples
- Domain, interpretation, and variable assignments

A model M = (D, I) consists of:
- D: Domain (non-empty set of objects)
- I: Interpretation function
  - For constants: I(c) ∈ D
  - For predicates: I(P) ⊆ D^n
  - For functions: I(f): D^n → D
"""

from dataclasses import dataclass, field
from typing import Optional, Any, Callable
import itertools

from .parser.tfl_parser import ASTNode, Atom, TruthValue, Negation, BinaryOp
from .parser.fol_parser import (
    FOLParser, Variable, Constant, Predicate, Function,
    Identity, UniversalQuantifier, ExistentialQuantifier
)


@dataclass
class Model:
    """A first-order model/interpretation."""
    domain: list[str]  # The domain of discourse
    constants: dict[str, str]  # Constant -> domain element
    predicates: dict[str, set[tuple]]  # Predicate -> set of tuples
    functions: dict[str, dict[tuple, str]] = field(default_factory=dict)  # Function -> mapping

    def to_dict(self) -> dict:
        return {
            "domain": self.domain,
            "constants": self.constants,
            "predicates": {k: [list(t) for t in v] for k, v in self.predicates.items()},
            "functions": {k: {str(t): v for t, v in m.items()} for k, m in self.functions.items()}
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Model":
        predicates = {}
        for name, tuples in data.get("predicates", {}).items():
            predicates[name] = {tuple(t) for t in tuples}

        functions = {}
        for name, mapping in data.get("functions", {}).items():
            functions[name] = {eval(k): v for k, v in mapping.items()}

        return cls(
            domain=data["domain"],
            constants=data.get("constants", {}),
            predicates=predicates,
            functions=functions
        )


@dataclass
class VariableAssignment:
    """Assignment of variables to domain elements."""
    assignments: dict[str, str] = field(default_factory=dict)

    def assign(self, variable: str, value: str) -> "VariableAssignment":
        """Create a new assignment with variable mapped to value."""
        new_assignments = self.assignments.copy()
        new_assignments[variable] = value
        return VariableAssignment(new_assignments)

    def get(self, variable: str) -> Optional[str]:
        return self.assignments.get(variable)


class ModelChecker:
    """
    Evaluates FOL formulas in models.
    """

    def __init__(self):
        self.parser = FOLParser()

    def evaluate(
        self,
        formula: str,
        model: Model,
        assignment: Optional[VariableAssignment] = None
    ) -> dict:
        """
        Evaluate a formula in a model under an assignment.

        Returns evaluation result with explanation.
        """
        if assignment is None:
            assignment = VariableAssignment()

        try:
            parsed = self.parser.parse(formula)
            result, explanation = self._evaluate_node(parsed, model, assignment)

            return {
                "result": result,
                "formula": formula,
                "model": model.to_dict(),
                "assignment": assignment.assignments,
                "explanation": explanation,
                "success": True
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def _evaluate_node(
        self,
        node: ASTNode,
        model: Model,
        assignment: VariableAssignment
    ) -> tuple[bool, str]:
        """Recursively evaluate a node."""

        if isinstance(node, Atom):
            # TFL-style atomic proposition - treat as 0-ary predicate
            if node.name in model.predicates:
                result = () in model.predicates[node.name]
            else:
                result = False
            return result, f"{node.name} is {'true' if result else 'false'} in the model"

        elif isinstance(node, TruthValue):
            return node.value, f"⊤ is always true" if node.value else "⊥ is always false"

        elif isinstance(node, Variable):
            value = assignment.get(node.name)
            if value is None:
                raise ValueError(f"Unassigned variable: {node.name}")
            return value, f"{node.name} is assigned to {value}"

        elif isinstance(node, Constant):
            if node.name not in model.constants:
                raise ValueError(f"Constant {node.name} not in model")
            return model.constants[node.name], f"{node.name} denotes {model.constants[node.name]}"

        elif isinstance(node, Predicate):
            # Get denotations of arguments
            arg_values = []
            arg_explanations = []
            for arg in node.arguments:
                val = self._get_term_value(arg, model, assignment)
                arg_values.append(val)
                arg_explanations.append(f"{arg.to_string()} = {val}")

            # Check if tuple is in predicate extension
            arg_tuple = tuple(arg_values)
            if node.name not in model.predicates:
                raise ValueError(f"Predicate {node.name} not in model")

            result = arg_tuple in model.predicates[node.name]
            explanation = (
                f"{node.name}({', '.join(arg_values)}) is "
                f"{'in' if result else 'not in'} the extension of {node.name}"
            )
            return result, explanation

        elif isinstance(node, Identity):
            left_val = self._get_term_value(node.left, model, assignment)
            right_val = self._get_term_value(node.right, model, assignment)
            result = left_val == right_val
            explanation = f"{left_val} {'=' if result else '≠'} {right_val}"
            return result, explanation

        elif isinstance(node, Negation):
            inner_result, inner_exp = self._evaluate_node(node.operand, model, assignment)
            result = not inner_result
            explanation = f"¬({inner_exp}), so {'true' if result else 'false'}"
            return result, explanation

        elif isinstance(node, BinaryOp):
            left_result, left_exp = self._evaluate_node(node.left, model, assignment)
            right_result, right_exp = self._evaluate_node(node.right, model, assignment)

            if node.operator == "and":
                result = left_result and right_result
                explanation = f"({left_exp}) ∧ ({right_exp}) = {result}"
            elif node.operator == "or":
                result = left_result or right_result
                explanation = f"({left_exp}) ∨ ({right_exp}) = {result}"
            elif node.operator == "implies":
                result = (not left_result) or right_result
                explanation = f"({left_exp}) → ({right_exp}) = {result}"
            elif node.operator == "iff":
                result = left_result == right_result
                explanation = f"({left_exp}) ↔ ({right_exp}) = {result}"
            else:
                raise ValueError(f"Unknown operator: {node.operator}")

            return result, explanation

        elif isinstance(node, UniversalQuantifier):
            # True iff formula is true for all domain elements
            all_true = True
            explanations = []

            for d in model.domain:
                new_assignment = assignment.assign(node.variable, d)
                result, exp = self._evaluate_node(node.formula, model, new_assignment)
                explanations.append(f"When {node.variable}={d}: {result}")
                if not result:
                    all_true = False
                    explanation = f"∀{node.variable}: False when {node.variable}={d}"
                    return False, explanation

            explanation = f"∀{node.variable}: True for all values in domain"
            return True, explanation

        elif isinstance(node, ExistentialQuantifier):
            # True iff formula is true for at least one domain element
            explanations = []

            for d in model.domain:
                new_assignment = assignment.assign(node.variable, d)
                result, exp = self._evaluate_node(node.formula, model, new_assignment)
                explanations.append(f"When {node.variable}={d}: {result}")
                if result:
                    explanation = f"∃{node.variable}: True when {node.variable}={d}"
                    return True, explanation

            explanation = f"∃{node.variable}: False for all values in domain"
            return False, explanation

        else:
            raise ValueError(f"Unknown node type: {type(node)}")

    def _get_term_value(
        self,
        term: ASTNode,
        model: Model,
        assignment: VariableAssignment
    ) -> str:
        """Get the denotation of a term."""
        if isinstance(term, Variable):
            value = assignment.get(term.name)
            if value is None:
                raise ValueError(f"Unassigned variable: {term.name}")
            return value

        elif isinstance(term, Constant):
            if term.name not in model.constants:
                raise ValueError(f"Constant {term.name} not in model")
            return model.constants[term.name]

        elif isinstance(term, Function):
            arg_values = tuple(
                self._get_term_value(arg, model, assignment)
                for arg in term.arguments
            )
            if term.name not in model.functions:
                raise ValueError(f"Function {term.name} not in model")
            if arg_values not in model.functions[term.name]:
                raise ValueError(f"Function {term.name} undefined for {arg_values}")
            return model.functions[term.name][arg_values]

        else:
            raise ValueError(f"Not a term: {type(term)}")

    def find_counterexample(
        self,
        formula: str,
        max_domain_size: int = 3
    ) -> Optional[dict]:
        """
        Try to find a counterexample (model where formula is false).
        Uses brute-force search over small models.
        """
        parsed = self.parser.parse(formula)

        # Get predicates and constants from formula
        predicates = set()
        constants = set()
        self._collect_symbols(parsed, predicates, constants)

        # Try different domain sizes
        for size in range(1, max_domain_size + 1):
            domain = [f"d{i}" for i in range(1, size + 1)]

            # Generate all possible constant assignments
            constant_assignments = list(itertools.product(domain, repeat=len(constants)))

            for const_assign in constant_assignments:
                const_map = dict(zip(constants, const_assign))

                # Generate all possible predicate extensions
                for pred_name in predicates:
                    # This is a simplified search - a real implementation would be more sophisticated
                    for pred_size in range(0, size + 1):
                        for pred_ext in itertools.combinations(domain, pred_size):
                            predicates_map = {pred_name: {(x,) for x in pred_ext}}

                            model = Model(
                                domain=domain,
                                constants=const_map,
                                predicates=predicates_map
                            )

                            try:
                                result = self.evaluate(formula, model)
                                if result["success"] and not result["result"]:
                                    return {
                                        "found": True,
                                        "model": model.to_dict(),
                                        "explanation": result["explanation"]
                                    }
                            except:
                                continue

        return {"found": False, "message": f"No counterexample found with domain size ≤ {max_domain_size}"}

    def _collect_symbols(self, node: ASTNode, predicates: set, constants: set):
        """Collect all predicates and constants from a formula."""
        if isinstance(node, Constant):
            constants.add(node.name)
        elif isinstance(node, Predicate):
            predicates.add(node.name)
            for arg in node.arguments:
                self._collect_symbols(arg, predicates, constants)
        elif isinstance(node, Negation):
            self._collect_symbols(node.operand, predicates, constants)
        elif isinstance(node, BinaryOp):
            self._collect_symbols(node.left, predicates, constants)
            self._collect_symbols(node.right, predicates, constants)
        elif isinstance(node, (UniversalQuantifier, ExistentialQuantifier)):
            self._collect_symbols(node.formula, predicates, constants)

    def check_validity(self, formula: str, max_domain_size: int = 3) -> dict:
        """
        Check if a formula is logically valid (true in all models).
        """
        # A formula is valid iff its negation has no model
        negated = f"¬({formula})"
        counter = self.find_counterexample(negated, max_domain_size)

        if counter and counter.get("found"):
            return {
                "is_valid": True,
                "explanation": "Formula is valid (no counterexample to its negation)"
            }
        else:
            # Try to find counterexample to original
            counter_orig = self.find_counterexample(formula, max_domain_size)
            if counter_orig and counter_orig.get("found"):
                return {
                    "is_valid": False,
                    "counterexample": counter_orig["model"],
                    "explanation": "Found a model where formula is false"
                }
            return {
                "is_valid": None,  # Undetermined
                "explanation": f"Could not determine with domain size ≤ {max_domain_size}"
            }


def create_example_models() -> dict[str, Model]:
    """Create some example models for demonstration."""
    return {
        "family": Model(
            domain=["Alice", "Bob", "Carol"],
            constants={"a": "Alice", "b": "Bob", "c": "Carol"},
            predicates={
                "Parent": {("Alice", "Bob"), ("Alice", "Carol")},
                "Male": {("Bob",)},
                "Female": {("Alice",), ("Carol",)},
                "Older": {("Alice", "Bob"), ("Alice", "Carol"), ("Bob", "Carol")}
            }
        ),
        "numbers": Model(
            domain=["1", "2", "3"],
            constants={"a": "1", "b": "2", "c": "3"},
            predicates={
                "Even": {("2",)},
                "Odd": {("1",), ("3",)},
                "Greater": {("2", "1"), ("3", "1"), ("3", "2")},
                "Equal": {("1", "1"), ("2", "2"), ("3", "3")}
            }
        ),
        "simple": Model(
            domain=["a", "b"],
            constants={"c": "a"},
            predicates={
                "F": {("a",)},
                "G": {("a",), ("b",)},
                "R": {("a", "b"), ("b", "a")}
            }
        )
    }
