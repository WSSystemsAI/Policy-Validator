"""
Truth Tree (Semantic Tableaux) Solver

Implements the method of semantic tableaux for checking validity and
finding counterexamples in TFL and FOL.

A truth tree systematically explores all possible truth value assignments.
- If all branches close (contain a contradiction), the argument is valid.
- If any branch remains open, it provides a counterexample.

FOL Decomposition Rules:
- T:∀xφ(x) → T:φ(t) for any term t (gamma rule - can repeat)
- F:∀xφ(x) → F:φ(c) where c is fresh (delta rule - one time)
- T:∃xφ(x) → T:φ(c) where c is fresh (delta rule - one time)
- F:∃xφ(x) → F:φ(t) for any term t (gamma rule - can repeat)
"""

from dataclasses import dataclass, field
from enum import Enum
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


class NodeStatus(Enum):
    OPEN = "open"
    CLOSED = "closed"
    CHECKED = "checked"


@dataclass
class TreeNode:
    """A node in the truth tree."""

    formula: ASTNode
    signed: bool  # True = formula is TRUE, False = formula is FALSE
    line_number: int
    source: str = ""  # Where this node came from
    status: NodeStatus = NodeStatus.OPEN
    checked: bool = False
    is_gamma: bool = False  # Gamma rules (T:∀x, F:∃x) can be reused
    instantiated_with: set = field(default_factory=set)  # Track which constants used

    def to_dict(self) -> dict:
        sign = "T" if self.signed else "F"
        return {
            "line_number": self.line_number,
            "formula": f"{sign}: {self.formula.to_string()}",
            "source": self.source,
            "status": self.status.value,
            "checked": self.checked,
            "is_gamma": self.is_gamma,
        }


@dataclass
class Branch:
    """A branch in the truth tree."""

    nodes: list[TreeNode] = field(default_factory=list)
    is_closed: bool = False
    closure_reason: Optional[str] = None
    constants: set = field(default_factory=set)  # Track all constants in branch
    fresh_constant_counter: int = 0  # For generating fresh constants

    def add_node(self, node: TreeNode):
        self.nodes.append(node)
        # Extract constants from the formula
        self._extract_constants(node.formula)

    def _extract_constants(self, formula: ASTNode):
        """Extract all constants from a formula and add to branch's constant set."""
        if isinstance(formula, Constant):
            self.constants.add(formula.name)
        elif isinstance(formula, Predicate) or isinstance(formula, Function):
            for arg in formula.arguments:
                self._extract_constants(arg)
        elif isinstance(formula, Identity):
            self._extract_constants(formula.left)
            self._extract_constants(formula.right)
        elif isinstance(formula, Negation):
            self._extract_constants(formula.operand)
        elif isinstance(formula, BinaryOp):
            self._extract_constants(formula.left)
            self._extract_constants(formula.right)
        elif isinstance(formula, (UniversalQuantifier, ExistentialQuantifier)):
            self._extract_constants(formula.formula)

    def generate_fresh_constant(self) -> str:
        """Generate a fresh constant name not used in this branch."""
        while True:
            # Use c1, c2, c3, etc. for fresh constants
            self.fresh_constant_counter += 1
            name = f"c{self.fresh_constant_counter}"
            if name not in self.constants:
                self.constants.add(name)
                return name

    def get_constants(self) -> set:
        """Get all constants in this branch."""
        if not self.constants:
            # Ensure we have at least one constant for instantiation
            self.constants.add("a")
        return self.constants

    def check_closure(self) -> bool:
        """Check if branch contains a contradiction."""
        # Look for P and ¬P, or T:φ and F:φ
        for i, node1 in enumerate(self.nodes):
            for node2 in self.nodes[i + 1 :]:
                # Same formula with opposite signs
                if (
                    self._formulas_equal(node1.formula, node2.formula)
                    and node1.signed != node2.signed
                ):
                    self.is_closed = True
                    self.closure_reason = (
                        f"Lines {node1.line_number} and {node2.line_number} contradict"
                    )
                    return True

                # Explicit contradiction: T:⊥ or F:⊤
                if isinstance(node1.formula, TruthValue):
                    if (node1.formula.value and not node1.signed) or (
                        not node1.formula.value and node1.signed
                    ):
                        self.is_closed = True
                        self.closure_reason = (
                            f"Line {node1.line_number} is a contradiction"
                        )
                        return True

            # FOL: Check for identity contradictions F:t=t
            if isinstance(node1.formula, Identity):
                if not node1.signed:  # F: t = t is a contradiction
                    if self._formulas_equal(node1.formula.left, node1.formula.right):
                        self.is_closed = True
                        self.closure_reason = f"Line {node1.line_number}: F:{node1.formula.to_string()} is a contradiction"
                        return True

        return False

    def _formulas_equal(self, f1: ASTNode, f2: ASTNode) -> bool:
        return f1.to_string() == f2.to_string()

    def get_atoms(self) -> dict[str, bool]:
        """Get truth value assignments from an open branch."""
        assignments = {}
        for node in self.nodes:
            if isinstance(node.formula, Atom):
                assignments[node.formula.name] = node.signed
        return assignments

    def get_predicate_assignments(self) -> dict:
        """Get predicate extensions from an open branch (for FOL)."""
        predicates = {}
        for node in self.nodes:
            if isinstance(node.formula, Predicate):
                name = node.formula.name
                args = tuple(arg.to_string() for arg in node.formula.arguments)
                if name not in predicates:
                    predicates[name] = {"true": set(), "false": set()}
                if node.signed:
                    predicates[name]["true"].add(args)
                else:
                    predicates[name]["false"].add(args)
        return predicates

    def copy(self) -> "Branch":
        """Create a copy of this branch."""
        new_branch = Branch(
            nodes=self.nodes.copy(),
            is_closed=self.is_closed,
            closure_reason=self.closure_reason,
            constants=self.constants.copy(),
            fresh_constant_counter=self.fresh_constant_counter,
        )
        return new_branch

    def to_dict(self) -> dict:
        return {
            "nodes": [n.to_dict() for n in self.nodes],
            "is_closed": self.is_closed,
            "closure_reason": self.closure_reason,
            "assignments": self.get_atoms() if not self.is_closed else None,
            "predicates": (
                self.get_predicate_assignments() if not self.is_closed else None
            ),
            "constants": list(self.constants),
        }


@dataclass
class TruthTree:
    """Complete truth tree structure."""

    branches: list[Branch] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)

    def is_valid(self) -> bool:
        """Tree shows validity if all branches are closed."""
        return all(branch.is_closed for branch in self.branches)

    def get_counterexample(self) -> Optional[dict[str, bool]]:
        """Get a counterexample from an open branch."""
        for branch in self.branches:
            if not branch.is_closed:
                return branch.get_atoms()
        return None

    def to_dict(self) -> dict:
        return {
            "branches": [b.to_dict() for b in self.branches],
            "steps": self.steps,
            "is_valid": self.is_valid(),
            "counterexample": self.get_counterexample(),
        }


class TruthTreeSolver:
    """
    Builds and solves truth trees for TFL and FOL arguments.
    """

    def __init__(self, tfl_parser=None, fol_parser=None):
        # Use centralized parsers to avoid duplication
        from .parser_service import get_fol_parser, get_tfl_parser

        self.tfl_parser = tfl_parser or get_tfl_parser()
        self.fol_parser = fol_parser or get_fol_parser()
        self.parser = self.tfl_parser  # Default
        self.line_counter = 0
        self.logic_type = "TFL"

    def _substitute(self, formula: ASTNode, var: str, term: ASTNode) -> ASTNode:
        """Substitute all free occurrences of variable 'var' with 'term'."""
        if isinstance(formula, Variable):
            if formula.name == var:
                return term
            return formula

        elif isinstance(formula, (Constant, Atom, TruthValue)):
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
            if formula.variable == var:
                return formula  # Variable is bound
            return UniversalQuantifier(
                formula.variable, self._substitute(formula.formula, var, term)
            )

        elif isinstance(formula, ExistentialQuantifier):
            if formula.variable == var:
                return formula  # Variable is bound
            return ExistentialQuantifier(
                formula.variable, self._substitute(formula.formula, var, term)
            )

        return formula

    def solve(
        self, premises: list[str], conclusion: str, logic_type: str = "TFL"
    ) -> TruthTree:
        """
        Build a truth tree to test validity of an argument.

        To test if premises ⊢ conclusion is valid:
        1. Assume premises are TRUE
        2. Assume conclusion is FALSE
        3. If all branches close, argument is valid
        """
        tree = TruthTree()
        self.line_counter = 0
        self.logic_type = logic_type.upper()

        # Select appropriate parser
        if self.logic_type == "FOL":
            self.parser = self.fol_parser
        else:
            self.parser = self.tfl_parser

        # Parse inputs
        parsed_premises = [self.parser.parse(p) for p in premises]
        parsed_conclusion = self.parser.parse(conclusion)

        # Create initial branch
        initial_branch = Branch()

        # Add premises as TRUE
        for premise in parsed_premises:
            self.line_counter += 1
            initial_branch.add_node(
                TreeNode(
                    formula=premise,
                    signed=True,
                    line_number=self.line_counter,
                    source="Premise",
                )
            )
            tree.steps.append(
                f"Line {self.line_counter}: T: {premise.to_string()} (Premise)"
            )

        # Add conclusion as FALSE (negation for reductio)
        self.line_counter += 1
        initial_branch.add_node(
            TreeNode(
                formula=parsed_conclusion,
                signed=False,
                line_number=self.line_counter,
                source="Negated Conclusion",
            )
        )
        tree.steps.append(
            f"Line {self.line_counter}: F: {parsed_conclusion.to_string()} (Negated Conclusion)"
        )

        tree.branches = [initial_branch]

        # Expand the tree
        self._expand_tree(tree)

        return tree

    def check_formula(self, formula: str, logic_type: str = "TFL") -> TruthTree:
        """
        Check if a formula is a tautology, contradiction, or contingent.
        """
        tree = TruthTree()
        self.line_counter = 0
        self.logic_type = logic_type.upper()

        # Select appropriate parser
        if self.logic_type == "FOL":
            self.parser = self.fol_parser
        else:
            self.parser = self.tfl_parser

        parsed = self.parser.parse(formula)

        # To check if φ is a tautology, assume F:φ and see if tree closes
        initial_branch = Branch()
        self.line_counter += 1
        initial_branch.add_node(
            TreeNode(
                formula=parsed,
                signed=False,
                line_number=self.line_counter,
                source="Assumption (testing for tautology)",
            )
        )
        tree.steps.append(
            f"Line {self.line_counter}: F: {parsed.to_string()} (Assumed false)"
        )

        tree.branches = [initial_branch]
        self._expand_tree(tree)

        return tree

    def _expand_tree(self, tree: TruthTree):
        """Expand all branches until complete."""
        changed = True
        iterations = 0
        max_iterations = 300  # Prevent infinite loops (increased for complex FOL proofs)

        while changed and iterations < max_iterations:
            changed = False
            iterations += 1

            new_branches = []
            for branch in tree.branches:
                if branch.is_closed:
                    new_branches.append(branch)
                    continue

                # Check for closure first
                if branch.check_closure():
                    new_branches.append(branch)
                    tree.steps.append(f"Branch closed: {branch.closure_reason}")
                    continue

                # Find an unchecked node to expand
                expanded = False

                # First, try to expand non-gamma rules (they are one-time only)
                for node in branch.nodes:
                    if (
                        not node.checked
                        and self._can_expand(node)
                        and not node.is_gamma
                    ):
                        result = self._expand_node(node, branch, tree)
                        node.checked = True
                        if result:
                            new_branches.extend(result)
                            changed = True
                            expanded = True
                            break
                        else:
                            new_branches.append(branch)
                            changed = True
                            expanded = True
                            break

                # If no non-gamma rules available, try gamma rules
                if not expanded:
                    for node in branch.nodes:
                        if node.is_gamma and self._can_expand_gamma(node, branch):
                            result = self._expand_gamma_node(node, branch, tree)
                            if result:
                                new_branches.extend(result)
                                changed = True
                                expanded = True
                                break
                            else:
                                new_branches.append(branch)
                                changed = True
                                expanded = True
                                break

                if not expanded:
                    new_branches.append(branch)

            tree.branches = new_branches

    def _can_expand(self, node: TreeNode) -> bool:
        """Check if a node can be expanded (non-gamma rules)."""
        formula = node.formula

        if isinstance(formula, (Atom, TruthValue)):
            return False

        # Predicates and Constants are atomic in FOL
        if isinstance(formula, Predicate):
            return False

        # Identity formulas: T:t=t needs no expansion, F:t=t closes
        if isinstance(formula, Identity):
            return False

        # Gamma rules (T:∀x, F:∃x) are handled separately
        if isinstance(formula, UniversalQuantifier) and node.signed:
            node.is_gamma = True
            return False
        if isinstance(formula, ExistentialQuantifier) and not node.signed:
            node.is_gamma = True
            return False

        return True

    def _can_expand_gamma(self, node: TreeNode, branch: Branch) -> bool:
        """Check if a gamma rule can be expanded with new constants."""
        constants = branch.get_constants()
        # Can expand if there are constants we haven't instantiated with yet
        return len(constants - node.instantiated_with) > 0

    def _expand_node(
        self, node: TreeNode, branch: Branch, tree: TruthTree
    ) -> Optional[list[Branch]]:
        """
        Expand a node according to tree rules.

        Returns list of new branches, or None if expansion just adds to current branch.
        """
        formula = node.formula
        signed = node.signed

        # Negation rules
        if isinstance(formula, Negation):
            inner = formula.operand
            self.line_counter += 1

            # T:¬φ becomes F:φ, F:¬φ becomes T:φ
            new_node = TreeNode(
                formula=inner,
                signed=not signed,
                line_number=self.line_counter,
                source=f"¬ from line {node.line_number}",
            )
            branch.add_node(new_node)
            tree.steps.append(
                f"Line {self.line_counter}: {'T' if new_node.signed else 'F'}: "
                f"{inner.to_string()} (¬ from line {node.line_number})"
            )
            return None

        # Binary operator rules
        if isinstance(formula, BinaryOp):
            left = formula.left
            right = formula.right

            if formula.operator == "and":
                if signed:  # T: φ ∧ ψ - non-branching
                    self.line_counter += 1
                    line1 = self.line_counter
                    branch.add_node(
                        TreeNode(
                            formula=left,
                            signed=True,
                            line_number=line1,
                            source=f"∧ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {line1}: T: {left.to_string()} (∧ from line {node.line_number})"
                    )

                    self.line_counter += 1
                    branch.add_node(
                        TreeNode(
                            formula=right,
                            signed=True,
                            line_number=self.line_counter,
                            source=f"∧ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: T: {right.to_string()} (∧ from line {node.line_number})"
                    )
                    return None

                else:  # F: φ ∧ ψ - branching
                    branch1 = branch.copy()
                    branch2 = branch.copy()

                    self.line_counter += 1
                    branch1.add_node(
                        TreeNode(
                            formula=left,
                            signed=False,
                            line_number=self.line_counter,
                            source=f"∧ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: F: {left.to_string()} (∧ branch 1)"
                    )

                    self.line_counter += 1
                    branch2.add_node(
                        TreeNode(
                            formula=right,
                            signed=False,
                            line_number=self.line_counter,
                            source=f"∧ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: F: {right.to_string()} (∧ branch 2)"
                    )

                    return [branch1, branch2]

            elif formula.operator == "or":
                if signed:  # T: φ ∨ ψ - branching
                    branch1 = branch.copy()
                    branch2 = branch.copy()

                    self.line_counter += 1
                    branch1.add_node(
                        TreeNode(
                            formula=left,
                            signed=True,
                            line_number=self.line_counter,
                            source=f"∨ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: T: {left.to_string()} (∨ branch 1)"
                    )

                    self.line_counter += 1
                    branch2.add_node(
                        TreeNode(
                            formula=right,
                            signed=True,
                            line_number=self.line_counter,
                            source=f"∨ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: T: {right.to_string()} (∨ branch 2)"
                    )

                    return [branch1, branch2]

                else:  # F: φ ∨ ψ - non-branching
                    self.line_counter += 1
                    branch.add_node(
                        TreeNode(
                            formula=left,
                            signed=False,
                            line_number=self.line_counter,
                            source=f"∨ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: F: {left.to_string()} (∨ from line {node.line_number})"
                    )

                    self.line_counter += 1
                    branch.add_node(
                        TreeNode(
                            formula=right,
                            signed=False,
                            line_number=self.line_counter,
                            source=f"∨ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: F: {right.to_string()} (∨ from line {node.line_number})"
                    )
                    return None

            elif formula.operator == "implies":
                if signed:  # T: φ → ψ - branching (same as F:φ ∨ T:ψ)
                    branch1 = branch.copy()
                    branch2 = branch.copy()

                    self.line_counter += 1
                    branch1.add_node(
                        TreeNode(
                            formula=left,
                            signed=False,
                            line_number=self.line_counter,
                            source=f"→ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: F: {left.to_string()} (→ branch 1)"
                    )

                    self.line_counter += 1
                    branch2.add_node(
                        TreeNode(
                            formula=right,
                            signed=True,
                            line_number=self.line_counter,
                            source=f"→ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: T: {right.to_string()} (→ branch 2)"
                    )

                    return [branch1, branch2]

                else:  # F: φ → ψ - non-branching (T:φ and F:ψ)
                    self.line_counter += 1
                    branch.add_node(
                        TreeNode(
                            formula=left,
                            signed=True,
                            line_number=self.line_counter,
                            source=f"→ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: T: {left.to_string()} (→ from line {node.line_number})"
                    )

                    self.line_counter += 1
                    branch.add_node(
                        TreeNode(
                            formula=right,
                            signed=False,
                            line_number=self.line_counter,
                            source=f"→ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Line {self.line_counter}: F: {right.to_string()} (→ from line {node.line_number})"
                    )
                    return None

            elif formula.operator == "iff":
                if signed:  # T: φ ↔ ψ - branching (both true or both false)
                    branch1 = branch.copy()
                    branch2 = branch.copy()

                    self.line_counter += 1
                    l1 = self.line_counter
                    branch1.add_node(
                        TreeNode(
                            formula=left,
                            signed=True,
                            line_number=l1,
                            source=f"↔ from line {node.line_number}",
                        )
                    )
                    self.line_counter += 1
                    branch1.add_node(
                        TreeNode(
                            formula=right,
                            signed=True,
                            line_number=self.line_counter,
                            source=f"↔ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Lines {l1}-{self.line_counter}: T: both (↔ branch 1)"
                    )

                    self.line_counter += 1
                    l2 = self.line_counter
                    branch2.add_node(
                        TreeNode(
                            formula=left,
                            signed=False,
                            line_number=l2,
                            source=f"↔ from line {node.line_number}",
                        )
                    )
                    self.line_counter += 1
                    branch2.add_node(
                        TreeNode(
                            formula=right,
                            signed=False,
                            line_number=self.line_counter,
                            source=f"↔ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Lines {l2}-{self.line_counter}: F: both (↔ branch 2)"
                    )

                    return [branch1, branch2]

                else:  # F: φ ↔ ψ - branching (one true, one false)
                    branch1 = branch.copy()
                    branch2 = branch.copy()

                    self.line_counter += 1
                    l1 = self.line_counter
                    branch1.add_node(
                        TreeNode(
                            formula=left,
                            signed=True,
                            line_number=l1,
                            source=f"↔ from line {node.line_number}",
                        )
                    )
                    self.line_counter += 1
                    branch1.add_node(
                        TreeNode(
                            formula=right,
                            signed=False,
                            line_number=self.line_counter,
                            source=f"↔ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Lines {l1}-{self.line_counter}: T:left, F:right (↔ branch 1)"
                    )

                    self.line_counter += 1
                    l2 = self.line_counter
                    branch2.add_node(
                        TreeNode(
                            formula=left,
                            signed=False,
                            line_number=l2,
                            source=f"↔ from line {node.line_number}",
                        )
                    )
                    self.line_counter += 1
                    branch2.add_node(
                        TreeNode(
                            formula=right,
                            signed=True,
                            line_number=self.line_counter,
                            source=f"↔ from line {node.line_number}",
                        )
                    )
                    tree.steps.append(
                        f"Lines {l2}-{self.line_counter}: F:left, T:right (↔ branch 2)"
                    )

                    return [branch1, branch2]

        # FOL Delta Rules (one-time use, introduce fresh constant)

        # F:∀xφ(x) → F:φ(c) where c is fresh (delta rule)
        if isinstance(formula, UniversalQuantifier) and not signed:
            var = formula.variable
            inner = formula.formula
            fresh_const_name = branch.generate_fresh_constant()
            fresh_const = Constant(fresh_const_name)

            instantiated = self._substitute(inner, var, fresh_const)

            self.line_counter += 1
            new_node = TreeNode(
                formula=instantiated,
                signed=False,
                line_number=self.line_counter,
                source=f"F:∀ from line {node.line_number} [{var}/{fresh_const_name}]",
            )
            branch.add_node(new_node)
            tree.steps.append(
                f"Line {self.line_counter}: F: {instantiated.to_string()} "
                f"(∀ δ-rule from line {node.line_number}, fresh constant {fresh_const_name})"
            )
            return None

        # T:∃xφ(x) → T:φ(c) where c is fresh (delta rule)
        if isinstance(formula, ExistentialQuantifier) and signed:
            var = formula.variable
            inner = formula.formula
            fresh_const_name = branch.generate_fresh_constant()
            fresh_const = Constant(fresh_const_name)

            instantiated = self._substitute(inner, var, fresh_const)

            self.line_counter += 1
            new_node = TreeNode(
                formula=instantiated,
                signed=True,
                line_number=self.line_counter,
                source=f"T:∃ from line {node.line_number} [{var}/{fresh_const_name}]",
            )
            branch.add_node(new_node)
            tree.steps.append(
                f"Line {self.line_counter}: T: {instantiated.to_string()} "
                f"(∃ δ-rule from line {node.line_number}, fresh constant {fresh_const_name})"
            )
            return None

        return None

    def _expand_gamma_node(
        self, node: TreeNode, branch: Branch, tree: TruthTree
    ) -> Optional[list[Branch]]:
        """
        Expand a gamma node (T:∀x or F:∃x) with available constants.

        Gamma rules can be applied multiple times with different constants.
        """
        formula = node.formula
        signed = node.signed

        # Get constants we haven't instantiated with yet
        available_constants = branch.get_constants() - node.instantiated_with

        if not available_constants:
            return None

        # Pick one constant to instantiate with
        const_name = sorted(available_constants)[0]  # Deterministic ordering
        node.instantiated_with.add(const_name)
        const = Constant(const_name)

        # T:∀xφ(x) → T:φ(c) (gamma rule)
        if isinstance(formula, UniversalQuantifier) and signed:
            var = formula.variable
            inner = formula.formula

            instantiated = self._substitute(inner, var, const)

            self.line_counter += 1
            new_node = TreeNode(
                formula=instantiated,
                signed=True,
                line_number=self.line_counter,
                source=f"T:∀ from line {node.line_number} [{var}/{const_name}]",
            )
            branch.add_node(new_node)
            tree.steps.append(
                f"Line {self.line_counter}: T: {instantiated.to_string()} "
                f"(∀ γ-rule from line {node.line_number}, constant {const_name})"
            )
            return None

        # F:∃xφ(x) → F:φ(c) (gamma rule)
        if isinstance(formula, ExistentialQuantifier) and not signed:
            var = formula.variable
            inner = formula.formula

            instantiated = self._substitute(inner, var, const)

            self.line_counter += 1
            new_node = TreeNode(
                formula=instantiated,
                signed=False,
                line_number=self.line_counter,
                source=f"F:∃ from line {node.line_number} [{var}/{const_name}]",
            )
            branch.add_node(new_node)
            tree.steps.append(
                f"Line {self.line_counter}: F: {instantiated.to_string()} "
                f"(∃ γ-rule from line {node.line_number}, constant {const_name})"
            )
            return None

        return None
