"""
Database Seed Script

Seeds the database with content from forallx: Cambridge
including definitions, inference rules, formulas, and sample problems.
"""

import asyncio
import sys
sys.path.append('..')

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.models.learning import Definition, Formula, InferenceRule, LearningModule, Problem, ProblemSolution
from app.database import Base

DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/logic_platform"


# ============ DEFINITIONS ============
DEFINITIONS = [
    # Basic Concepts
    {
        "term": "Argument",
        "definition": "A connected series of sentences, divided into premises and conclusion. The premises are intended to provide support for the conclusion.",
        "category": "Basic",
        "related_terms": ["Premise", "Conclusion", "Validity", "Soundness"],
        "examples": ["All humans are mortal. Socrates is human. Therefore, Socrates is mortal."],
        "chapter_reference": "Ch. 1"
    },
    {
        "term": "Premise",
        "definition": "A sentence in an argument that is intended to provide support for the conclusion.",
        "category": "Basic",
        "related_terms": ["Argument", "Conclusion"],
        "examples": ["In 'If it rains, the ground is wet. It is raining. Therefore, the ground is wet.', the first two sentences are premises."],
        "chapter_reference": "Ch. 1"
    },
    {
        "term": "Conclusion",
        "definition": "The sentence in an argument that the premises are intended to support.",
        "category": "Basic",
        "related_terms": ["Argument", "Premise"],
        "examples": ["In 'All cats are mammals. Fluffy is a cat. Therefore, Fluffy is a mammal.', the conclusion is 'Fluffy is a mammal.'"],
        "chapter_reference": "Ch. 1"
    },
    {
        "term": "Valid Argument",
        "definition": "An argument where it is impossible for all the premises to be true while the conclusion is false. The conclusion follows necessarily from the premises.",
        "category": "Basic",
        "related_terms": ["Argument", "Soundness", "Invalid"],
        "examples": ["'All dogs bark. Fido is a dog. Therefore, Fido barks.' is valid, regardless of whether dogs actually bark."],
        "chapter_reference": "Ch. 1"
    },
    {
        "term": "Sound Argument",
        "definition": "An argument that is both valid and has all true premises. A sound argument guarantees a true conclusion.",
        "category": "Basic",
        "related_terms": ["Valid Argument", "Truth"],
        "examples": ["'All mammals are warm-blooded. Dogs are mammals. Therefore, dogs are warm-blooded.' is sound."],
        "chapter_reference": "Ch. 1"
    },
    # TFL Concepts
    {
        "term": "Atomic Sentence",
        "definition": "A sentence that contains no logical connectives. In TFL, represented by capital letters like P, Q, R.",
        "category": "TFL",
        "related_terms": ["Sentence", "Connective", "Compound Sentence"],
        "examples": ["'It is raining' might be symbolized as P"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Connective",
        "definition": "A logical operator that combines or modifies sentences. The five TFL connectives are ¬, ∧, ∨, →, and ↔.",
        "category": "TFL",
        "related_terms": ["Negation", "Conjunction", "Disjunction", "Conditional", "Biconditional"],
        "examples": ["¬ (negation), ∧ (conjunction), ∨ (disjunction), → (conditional), ↔ (biconditional)"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Negation",
        "definition": "The connective '¬' which inverts the truth value of a sentence. ¬P is true iff P is false.",
        "category": "TFL",
        "related_terms": ["Connective", "Truth-functional"],
        "examples": ["If P = 'It is raining', then ¬P = 'It is not raining'"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Conjunction",
        "definition": "The connective '∧' (and). P ∧ Q is true iff both P and Q are true.",
        "category": "TFL",
        "related_terms": ["Connective", "Conjunct"],
        "examples": ["'It is raining and it is cold' can be written as P ∧ Q"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Disjunction",
        "definition": "The connective '∨' (or). P ∨ Q is true iff at least one of P or Q is true. This is inclusive or.",
        "category": "TFL",
        "related_terms": ["Connective", "Disjunct", "Inclusive Or"],
        "examples": ["'It is raining or it is sunny' can be written as P ∨ Q"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Conditional",
        "definition": "The connective '→' (if...then). P → Q is false only when P is true and Q is false. P is the antecedent, Q is the consequent.",
        "category": "TFL",
        "related_terms": ["Connective", "Antecedent", "Consequent", "Material Conditional"],
        "examples": ["'If it rains, then the ground is wet' can be written as P → Q"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Biconditional",
        "definition": "The connective '↔' (if and only if). P ↔ Q is true iff P and Q have the same truth value.",
        "category": "TFL",
        "related_terms": ["Connective", "Equivalence"],
        "examples": ["'It is raining if and only if the ground is wet' can be written as P ↔ Q"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Tautology",
        "definition": "A sentence that is true under every possible interpretation. Also called a logical truth.",
        "category": "Semantics",
        "related_terms": ["Contradiction", "Contingent", "Logical Truth"],
        "examples": ["P ∨ ¬P (excluded middle)", "(P → Q) ∨ (Q → P)"],
        "chapter_reference": "Ch. 3"
    },
    {
        "term": "Contradiction",
        "definition": "A sentence that is false under every possible interpretation.",
        "category": "Semantics",
        "related_terms": ["Tautology", "Contingent"],
        "examples": ["P ∧ ¬P", "(P → Q) ∧ P ∧ ¬Q"],
        "chapter_reference": "Ch. 3"
    },
    {
        "term": "Contingent",
        "definition": "A sentence that is neither a tautology nor a contradiction. Its truth value depends on the interpretation.",
        "category": "Semantics",
        "related_terms": ["Tautology", "Contradiction"],
        "examples": ["P", "P → Q", "P ∧ Q"],
        "chapter_reference": "Ch. 3"
    },
    {
        "term": "Logical Equivalence",
        "definition": "Two sentences are logically equivalent iff they have the same truth value under every interpretation. Written as φ ⊨⊢ ψ.",
        "category": "Semantics",
        "related_terms": ["Tautology", "Biconditional"],
        "examples": ["P → Q is logically equivalent to ¬P ∨ Q", "¬(P ∧ Q) is logically equivalent to ¬P ∨ ¬Q"],
        "chapter_reference": "Ch. 3"
    },
    # FOL Concepts
    {
        "term": "Predicate",
        "definition": "An expression that, when combined with a name or variable, forms a sentence. Predicates express properties or relations.",
        "category": "FOL",
        "related_terms": ["Name", "Variable", "Relation"],
        "examples": ["F(x) might mean 'x is a philosopher', R(x,y) might mean 'x loves y'"],
        "chapter_reference": "Ch. 5"
    },
    {
        "term": "Domain",
        "definition": "The non-empty set of objects that quantifiers range over. Also called the universe of discourse.",
        "category": "FOL",
        "related_terms": ["Quantifier", "Model", "Interpretation"],
        "examples": ["The domain might be all people, all numbers, or all physical objects"],
        "chapter_reference": "Ch. 5"
    },
    {
        "term": "Universal Quantifier",
        "definition": "The symbol '∀' meaning 'for all'. ∀xF(x) is true iff F(x) is true for every object in the domain.",
        "category": "FOL",
        "related_terms": ["Quantifier", "Existential Quantifier", "Domain"],
        "examples": ["∀x(Human(x) → Mortal(x)) means 'All humans are mortal'"],
        "chapter_reference": "Ch. 5"
    },
    {
        "term": "Existential Quantifier",
        "definition": "The symbol '∃' meaning 'there exists'. ∃xF(x) is true iff F(x) is true for at least one object in the domain.",
        "category": "FOL",
        "related_terms": ["Quantifier", "Universal Quantifier", "Domain"],
        "examples": ["∃x(Human(x) ∧ Philosopher(x)) means 'Some human is a philosopher'"],
        "chapter_reference": "Ch. 5"
    },
    # Additional TFL Concepts
    {
        "term": "Antecedent",
        "definition": "In a conditional φ → ψ, the antecedent is φ (the 'if' part).",
        "category": "TFL",
        "related_terms": ["Conditional", "Consequent"],
        "examples": ["In P → Q, P is the antecedent"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Consequent",
        "definition": "In a conditional φ → ψ, the consequent is ψ (the 'then' part).",
        "category": "TFL",
        "related_terms": ["Conditional", "Antecedent"],
        "examples": ["In P → Q, Q is the consequent"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Conjunct",
        "definition": "One of the sentences joined by ∧ in a conjunction. In φ ∧ ψ, both φ and ψ are conjuncts.",
        "category": "TFL",
        "related_terms": ["Conjunction"],
        "examples": ["In P ∧ Q, both P and Q are conjuncts"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Disjunct",
        "definition": "One of the sentences joined by ∨ in a disjunction. In φ ∨ ψ, both φ and ψ are disjuncts.",
        "category": "TFL",
        "related_terms": ["Disjunction"],
        "examples": ["In P ∨ Q, both P and Q are disjuncts"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Main Connective",
        "definition": "The connective that governs the whole formula. Determines the formula's type (conjunction, disjunction, etc.).",
        "category": "TFL",
        "related_terms": ["Connective", "Scope"],
        "examples": ["In (P ∧ Q) → R, the main connective is →"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Scope",
        "definition": "The part of a formula that a connective or quantifier applies to.",
        "category": "TFL",
        "related_terms": ["Main Connective", "Brackets"],
        "examples": ["In ¬(P ∧ Q), the scope of ¬ is (P ∧ Q), not just P"],
        "chapter_reference": "Ch. 2"
    },
    {
        "term": "Well-Formed Formula (WFF)",
        "definition": "A syntactically correct formula that follows the grammar rules of the logical language.",
        "category": "TFL",
        "related_terms": ["Formula", "Syntax"],
        "examples": ["P → Q is well-formed; → P Q is not"],
        "chapter_reference": "Ch. 2"
    },
    # Proof Concepts
    {
        "term": "Natural Deduction",
        "definition": "A proof system that uses introduction and elimination rules for each connective to derive conclusions from premises.",
        "category": "Proof Theory",
        "related_terms": ["Proof", "Inference Rule", "Derivation"],
        "examples": ["Using →I and →E to work with conditionals in proofs"],
        "chapter_reference": "Ch. 4"
    },
    {
        "term": "Subproof",
        "definition": "A proof within a proof, used for rules like →I, ¬I, and ∨E that require assuming something temporarily.",
        "category": "Proof Theory",
        "related_terms": ["Assumption", "Discharge"],
        "examples": ["To prove P → Q, open a subproof assuming P, derive Q, then close it with →I"],
        "chapter_reference": "Ch. 4"
    },
    {
        "term": "Assumption",
        "definition": "A sentence temporarily taken as true for the purpose of a subproof.",
        "category": "Proof Theory",
        "related_terms": ["Subproof", "Discharge"],
        "examples": ["In →I, we assume the antecedent to derive the consequent"],
        "chapter_reference": "Ch. 4"
    },
    {
        "term": "Discharge",
        "definition": "Closing a subproof by applying a rule (like →I or ¬I) that makes use of the assumption.",
        "category": "Proof Theory",
        "related_terms": ["Assumption", "Subproof"],
        "examples": ["After assuming P and deriving Q, we discharge with →I to get P → Q"],
        "chapter_reference": "Ch. 4"
    },
    # FOL Additional
    {
        "term": "Free Variable",
        "definition": "A variable that is not bound by any quantifier. Free variables are like names that can refer to any object.",
        "category": "FOL",
        "related_terms": ["Bound Variable", "Quantifier", "Variable"],
        "examples": ["In F(x), x is free; in ∀xF(x), x is bound"],
        "chapter_reference": "Ch. 5"
    },
    {
        "term": "Bound Variable",
        "definition": "A variable that is within the scope of a quantifier. The quantifier 'binds' it.",
        "category": "FOL",
        "related_terms": ["Free Variable", "Quantifier", "Scope"],
        "examples": ["In ∀x(F(x) → G(x)), x is bound by ∀x"],
        "chapter_reference": "Ch. 5"
    },
    {
        "term": "Open Sentence",
        "definition": "A formula containing at least one free variable. Not a sentence until variables are replaced or quantified.",
        "category": "FOL",
        "related_terms": ["Free Variable", "Sentence"],
        "examples": ["F(x) is open; ∀xF(x) is closed"],
        "chapter_reference": "Ch. 5"
    },
    {
        "term": "Closed Sentence",
        "definition": "A formula with no free variables. Every variable is bound by some quantifier.",
        "category": "FOL",
        "related_terms": ["Bound Variable", "Sentence"],
        "examples": ["∀x∃y(R(x,y))"],
        "chapter_reference": "Ch. 5"
    },
]


# ============ INFERENCE RULES ============
INFERENCE_RULES = [
    # Basic Rules
    {
        "name": "Reiteration",
        "abbreviation": "R",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["φ"]},
        "conclusion_pattern": "φ",
        "description": "Any sentence can be reiterated within the same scope.",
        "example": {"premises": ["P"], "conclusion": "P"},
        "chapter_reference": "Ch. 4"
    },
    # Conjunction Rules
    {
        "name": "Conjunction Introduction",
        "abbreviation": "∧I",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["φ", "ψ"]},
        "conclusion_pattern": "φ ∧ ψ",
        "description": "From two sentences, derive their conjunction.",
        "example": {"premises": ["P", "Q"], "conclusion": "P ∧ Q"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Conjunction Elimination",
        "abbreviation": "∧E",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["φ ∧ ψ"]},
        "conclusion_pattern": "φ (or ψ)",
        "description": "From a conjunction, derive either conjunct.",
        "example": {"premises": ["P ∧ Q"], "conclusion": "P"},
        "chapter_reference": "Ch. 4"
    },
    # Conditional Rules
    {
        "name": "Conditional Introduction",
        "abbreviation": "→I",
        "rule_type": "Basic",
        "premise_pattern": {"subproof": ["assume φ", "...", "ψ"]},
        "conclusion_pattern": "φ → ψ",
        "description": "From a subproof assuming φ and deriving ψ, discharge the assumption to derive φ → ψ.",
        "example": {"premises": ["[Assume P, derive Q]"], "conclusion": "P → Q"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Conditional Elimination (Modus Ponens)",
        "abbreviation": "→E",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["φ → ψ", "φ"]},
        "conclusion_pattern": "ψ",
        "description": "From a conditional and its antecedent, derive the consequent.",
        "example": {"premises": ["P → Q", "P"], "conclusion": "Q"},
        "chapter_reference": "Ch. 4"
    },
    # Disjunction Rules
    {
        "name": "Disjunction Introduction",
        "abbreviation": "∨I",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["φ"]},
        "conclusion_pattern": "φ ∨ ψ",
        "description": "From any sentence, derive a disjunction containing it.",
        "example": {"premises": ["P"], "conclusion": "P ∨ Q"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Disjunction Elimination",
        "abbreviation": "∨E",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["φ ∨ ψ"], "subproofs": ["[φ → χ]", "[ψ → χ]"]},
        "conclusion_pattern": "χ",
        "description": "From a disjunction and subproofs showing both disjuncts lead to the same conclusion.",
        "example": {"premises": ["P ∨ Q", "[P → R]", "[Q → R]"], "conclusion": "R"},
        "chapter_reference": "Ch. 4"
    },
    # Negation Rules
    {
        "name": "Negation Introduction",
        "abbreviation": "¬I",
        "rule_type": "Basic",
        "premise_pattern": {"subproof": ["assume φ", "...", "⊥"]},
        "conclusion_pattern": "¬φ",
        "description": "From a subproof assuming φ and deriving a contradiction, derive ¬φ (reductio ad absurdum).",
        "example": {"premises": ["[Assume P, derive ⊥]"], "conclusion": "¬P"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Negation Elimination",
        "abbreviation": "¬E",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["φ", "¬φ"]},
        "conclusion_pattern": "⊥",
        "description": "From a sentence and its negation, derive a contradiction.",
        "example": {"premises": ["P", "¬P"], "conclusion": "⊥"},
        "chapter_reference": "Ch. 4"
    },
    # Biconditional Rules
    {
        "name": "Biconditional Introduction",
        "abbreviation": "↔I",
        "rule_type": "Basic",
        "premise_pattern": {"subproofs": ["[φ → ψ]", "[ψ → φ]"]},
        "conclusion_pattern": "φ ↔ ψ",
        "description": "From subproofs in both directions, derive the biconditional.",
        "example": {"premises": ["[P → Q]", "[Q → P]"], "conclusion": "P ↔ Q"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Biconditional Elimination",
        "abbreviation": "↔E",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["φ ↔ ψ", "φ (or ψ)"]},
        "conclusion_pattern": "ψ (or φ)",
        "description": "From a biconditional and one side, derive the other side.",
        "example": {"premises": ["P ↔ Q", "P"], "conclusion": "Q"},
        "chapter_reference": "Ch. 4"
    },
    # Derived Rules
    {
        "name": "Modus Tollens",
        "abbreviation": "MT",
        "rule_type": "Derived",
        "premise_pattern": {"premises": ["φ → ψ", "¬ψ"]},
        "conclusion_pattern": "¬φ",
        "description": "From a conditional and the negation of its consequent, derive the negation of the antecedent.",
        "example": {"premises": ["P → Q", "¬Q"], "conclusion": "¬P"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Double Negation Elimination",
        "abbreviation": "DN",
        "rule_type": "Derived",
        "premise_pattern": {"premises": ["¬¬φ"]},
        "conclusion_pattern": "φ",
        "description": "From a double negation, derive the original sentence.",
        "example": {"premises": ["¬¬P"], "conclusion": "P"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Disjunctive Syllogism",
        "abbreviation": "DS",
        "rule_type": "Derived",
        "premise_pattern": {"premises": ["φ ∨ ψ", "¬φ"]},
        "conclusion_pattern": "ψ",
        "description": "From a disjunction and the negation of one disjunct, derive the other.",
        "example": {"premises": ["P ∨ Q", "¬P"], "conclusion": "Q"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Hypothetical Syllogism",
        "abbreviation": "HS",
        "rule_type": "Derived",
        "premise_pattern": {"premises": ["φ → ψ", "ψ → χ"]},
        "conclusion_pattern": "φ → χ",
        "description": "From two conditionals where the consequent of one is the antecedent of the other, derive their chain.",
        "example": {"premises": ["P → Q", "Q → R"], "conclusion": "P → R"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Ex Falso Quodlibet",
        "abbreviation": "⊥E",
        "rule_type": "Basic",
        "premise_pattern": {"premises": ["⊥"]},
        "conclusion_pattern": "φ",
        "description": "From a contradiction, derive any sentence (explosion).",
        "example": {"premises": ["⊥"], "conclusion": "P"},
        "chapter_reference": "Ch. 4"
    },
    # FOL Rules
    {
        "name": "Universal Elimination",
        "abbreviation": "∀E",
        "rule_type": "FOL",
        "premise_pattern": {"premises": ["∀xφ(x)"]},
        "conclusion_pattern": "φ(t)",
        "description": "From a universal, derive any instance by substituting a term for the variable.",
        "example": {"premises": ["∀x(F(x) → G(x))"], "conclusion": "F(a) → G(a)"},
        "chapter_reference": "Ch. 6"
    },
    {
        "name": "Universal Introduction",
        "abbreviation": "∀I",
        "rule_type": "FOL",
        "premise_pattern": {"premises": ["φ(c) where c is arbitrary"]},
        "conclusion_pattern": "∀xφ(x)",
        "description": "From a sentence about an arbitrary constant, derive the universal (with restrictions).",
        "example": {"premises": ["F(c) → G(c) (c arbitrary)"], "conclusion": "∀x(F(x) → G(x))"},
        "chapter_reference": "Ch. 6"
    },
    {
        "name": "Existential Introduction",
        "abbreviation": "∃I",
        "rule_type": "FOL",
        "premise_pattern": {"premises": ["φ(t)"]},
        "conclusion_pattern": "∃xφ(x)",
        "description": "From an instance, derive an existential by generalizing on a term.",
        "example": {"premises": ["F(a)"], "conclusion": "∃xF(x)"},
        "chapter_reference": "Ch. 6"
    },
    {
        "name": "Existential Elimination",
        "abbreviation": "∃E",
        "rule_type": "FOL",
        "premise_pattern": {"premises": ["∃xφ(x)"], "subproof": ["assume φ(c)", "...", "ψ"]},
        "conclusion_pattern": "ψ",
        "description": "From an existential and a subproof using a witness, derive the conclusion (with restrictions).",
        "example": {"premises": ["∃xF(x)", "[F(c) → G(c)]"], "conclusion": "∃xG(x)"},
        "chapter_reference": "Ch. 6"
    },
    # Additional Derived Rules
    {
        "name": "Double Negation Introduction",
        "abbreviation": "DNI",
        "rule_type": "Derived",
        "premise_pattern": {"premises": ["φ"]},
        "conclusion_pattern": "¬¬φ",
        "description": "From any sentence, derive its double negation.",
        "example": {"premises": ["P"], "conclusion": "¬¬P"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Constructive Dilemma",
        "abbreviation": "CD",
        "rule_type": "Derived",
        "premise_pattern": {"premises": ["φ → ψ", "χ → ω", "φ ∨ χ"]},
        "conclusion_pattern": "ψ ∨ ω",
        "description": "From two conditionals and a disjunction of their antecedents, derive the disjunction of their consequents.",
        "example": {"premises": ["P → Q", "R → S", "P ∨ R"], "conclusion": "Q ∨ S"},
        "chapter_reference": "Ch. 4"
    },
    # Replacement Rules (Equivalences)
    {
        "name": "De Morgan (Conjunction)",
        "abbreviation": "DeM",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["¬(φ ∧ ψ)"]},
        "conclusion_pattern": "¬φ ∨ ¬ψ",
        "description": "The negation of a conjunction is equivalent to the disjunction of negations. Works both ways.",
        "example": {"premises": ["¬(P ∧ Q)"], "conclusion": "¬P ∨ ¬Q"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "De Morgan (Disjunction)",
        "abbreviation": "DeM",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["¬(φ ∨ ψ)"]},
        "conclusion_pattern": "¬φ ∧ ¬ψ",
        "description": "The negation of a disjunction is equivalent to the conjunction of negations. Works both ways.",
        "example": {"premises": ["¬(P ∨ Q)"], "conclusion": "¬P ∧ ¬Q"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Commutation (Conjunction)",
        "abbreviation": "Comm",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["φ ∧ ψ"]},
        "conclusion_pattern": "ψ ∧ φ",
        "description": "The order of conjuncts can be swapped.",
        "example": {"premises": ["P ∧ Q"], "conclusion": "Q ∧ P"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Commutation (Disjunction)",
        "abbreviation": "Comm",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["φ ∨ ψ"]},
        "conclusion_pattern": "ψ ∨ φ",
        "description": "The order of disjuncts can be swapped.",
        "example": {"premises": ["P ∨ Q"], "conclusion": "Q ∨ P"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Association (Conjunction)",
        "abbreviation": "Assoc",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["(φ ∧ ψ) ∧ χ"]},
        "conclusion_pattern": "φ ∧ (ψ ∧ χ)",
        "description": "Parentheses in a chain of conjunctions can be regrouped.",
        "example": {"premises": ["(P ∧ Q) ∧ R"], "conclusion": "P ∧ (Q ∧ R)"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Association (Disjunction)",
        "abbreviation": "Assoc",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["(φ ∨ ψ) ∨ χ"]},
        "conclusion_pattern": "φ ∨ (ψ ∨ χ)",
        "description": "Parentheses in a chain of disjunctions can be regrouped.",
        "example": {"premises": ["(P ∨ Q) ∨ R"], "conclusion": "P ∨ (Q ∨ R)"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Material Implication",
        "abbreviation": "MI",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["φ → ψ"]},
        "conclusion_pattern": "¬φ ∨ ψ",
        "description": "A conditional is equivalent to a disjunction with negated antecedent. Works both ways.",
        "example": {"premises": ["P → Q"], "conclusion": "¬P ∨ Q"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Transposition (Contraposition)",
        "abbreviation": "Trans",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["φ → ψ"]},
        "conclusion_pattern": "¬ψ → ¬φ",
        "description": "A conditional is equivalent to its contrapositive. Works both ways.",
        "example": {"premises": ["P → Q"], "conclusion": "¬Q → ¬P"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Exportation",
        "abbreviation": "Exp",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["(φ ∧ ψ) → χ"]},
        "conclusion_pattern": "φ → (ψ → χ)",
        "description": "A conditional with a conjunctive antecedent is equivalent to a nested conditional. Works both ways.",
        "example": {"premises": ["(P ∧ Q) → R"], "conclusion": "P → (Q → R)"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Distribution (∧ over ∨)",
        "abbreviation": "Dist",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["φ ∧ (ψ ∨ χ)"]},
        "conclusion_pattern": "(φ ∧ ψ) ∨ (φ ∧ χ)",
        "description": "Conjunction distributes over disjunction. Works both ways.",
        "example": {"premises": ["P ∧ (Q ∨ R)"], "conclusion": "(P ∧ Q) ∨ (P ∧ R)"},
        "chapter_reference": "Ch. 4"
    },
    {
        "name": "Distribution (∨ over ∧)",
        "abbreviation": "Dist",
        "rule_type": "Replacement",
        "premise_pattern": {"premises": ["φ ∨ (ψ ∧ χ)"]},
        "conclusion_pattern": "(φ ∨ ψ) ∧ (φ ∨ χ)",
        "description": "Disjunction distributes over conjunction. Works both ways.",
        "example": {"premises": ["P ∨ (Q ∧ R)"], "conclusion": "(P ∨ Q) ∧ (P ∨ R)"},
        "chapter_reference": "Ch. 4"
    },
]


# ============ FORMULAS / LAWS ============
FORMULAS = [
    # Equivalences
    {
        "name": "De Morgan's Law (Conjunction)",
        "formula_tfl": "¬(P ∧ Q) ↔ (¬P ∨ ¬Q)",
        "latex": "\\neg(P \\land Q) \\leftrightarrow (\\neg P \\lor \\neg Q)",
        "category": "Equivalence",
        "description": "The negation of a conjunction is equivalent to the disjunction of the negations."
    },
    {
        "name": "De Morgan's Law (Disjunction)",
        "formula_tfl": "¬(P ∨ Q) ↔ (¬P ∧ ¬Q)",
        "latex": "\\neg(P \\lor Q) \\leftrightarrow (\\neg P \\land \\neg Q)",
        "category": "Equivalence",
        "description": "The negation of a disjunction is equivalent to the conjunction of the negations."
    },
    {
        "name": "Contraposition",
        "formula_tfl": "(P → Q) ↔ (¬Q → ¬P)",
        "latex": "(P \\rightarrow Q) \\leftrightarrow (\\neg Q \\rightarrow \\neg P)",
        "category": "Equivalence",
        "description": "A conditional is equivalent to its contrapositive."
    },
    {
        "name": "Material Conditional",
        "formula_tfl": "(P → Q) ↔ (¬P ∨ Q)",
        "latex": "(P \\rightarrow Q) \\leftrightarrow (\\neg P \\lor Q)",
        "category": "Equivalence",
        "description": "A conditional is equivalent to a disjunction with a negated antecedent."
    },
    {
        "name": "Double Negation",
        "formula_tfl": "P ↔ ¬¬P",
        "latex": "P \\leftrightarrow \\neg\\neg P",
        "category": "Equivalence",
        "description": "A sentence is equivalent to its double negation."
    },
    {
        "name": "Commutativity of Conjunction",
        "formula_tfl": "(P ∧ Q) ↔ (Q ∧ P)",
        "latex": "(P \\land Q) \\leftrightarrow (Q \\land P)",
        "category": "Equivalence",
        "description": "Conjunction is commutative."
    },
    {
        "name": "Commutativity of Disjunction",
        "formula_tfl": "(P ∨ Q) ↔ (Q ∨ P)",
        "latex": "(P \\lor Q) \\leftrightarrow (Q \\lor P)",
        "category": "Equivalence",
        "description": "Disjunction is commutative."
    },
    {
        "name": "Associativity of Conjunction",
        "formula_tfl": "((P ∧ Q) ∧ R) ↔ (P ∧ (Q ∧ R))",
        "latex": "((P \\land Q) \\land R) \\leftrightarrow (P \\land (Q \\land R))",
        "category": "Equivalence",
        "description": "Conjunction is associative."
    },
    {
        "name": "Distribution (Conjunction over Disjunction)",
        "formula_tfl": "(P ∧ (Q ∨ R)) ↔ ((P ∧ Q) ∨ (P ∧ R))",
        "latex": "(P \\land (Q \\lor R)) \\leftrightarrow ((P \\land Q) \\lor (P \\land R))",
        "category": "Equivalence",
        "description": "Conjunction distributes over disjunction."
    },
    # Tautologies
    {
        "name": "Law of Excluded Middle",
        "formula_tfl": "P ∨ ¬P",
        "latex": "P \\lor \\neg P",
        "category": "Tautology",
        "description": "A sentence or its negation is always true."
    },
    {
        "name": "Law of Non-Contradiction",
        "formula_tfl": "¬(P ∧ ¬P)",
        "latex": "\\neg(P \\land \\neg P)",
        "category": "Tautology",
        "description": "A sentence and its negation cannot both be true."
    },
    {
        "name": "Identity",
        "formula_tfl": "P → P",
        "latex": "P \\rightarrow P",
        "category": "Tautology",
        "description": "Every sentence implies itself."
    },
    # FOL
    {
        "name": "Quantifier Negation (Universal)",
        "formula_tfl": "¬∀xF(x) ↔ ∃x¬F(x)",
        "formula_fol": "¬∀xF(x) ↔ ∃x¬F(x)",
        "latex": "\\neg\\forall x F(x) \\leftrightarrow \\exists x \\neg F(x)",
        "category": "FOL",
        "description": "Not everything is F iff something is not F."
    },
    {
        "name": "Quantifier Negation (Existential)",
        "formula_tfl": "¬∃xF(x) ↔ ∀x¬F(x)",
        "formula_fol": "¬∃xF(x) ↔ ∀x¬F(x)",
        "latex": "\\neg\\exists x F(x) \\leftrightarrow \\forall x \\neg F(x)",
        "category": "FOL",
        "description": "Nothing is F iff everything is not F."
    },
    # Additional Equivalences
    {
        "name": "Associativity of Disjunction",
        "formula_tfl": "((P ∨ Q) ∨ R) ↔ (P ∨ (Q ∨ R))",
        "latex": "((P \\lor Q) \\lor R) \\leftrightarrow (P \\lor (Q \\lor R))",
        "category": "Equivalence",
        "description": "Disjunction is associative."
    },
    {
        "name": "Distribution (Disjunction over Conjunction)",
        "formula_tfl": "(P ∨ (Q ∧ R)) ↔ ((P ∨ Q) ∧ (P ∨ R))",
        "latex": "(P \\lor (Q \\land R)) \\leftrightarrow ((P \\lor Q) \\land (P \\lor R))",
        "category": "Equivalence",
        "description": "Disjunction distributes over conjunction."
    },
    {
        "name": "Idempotence (Conjunction)",
        "formula_tfl": "(P ∧ P) ↔ P",
        "latex": "(P \\land P) \\leftrightarrow P",
        "category": "Equivalence",
        "description": "A sentence conjoined with itself is equivalent to itself."
    },
    {
        "name": "Idempotence (Disjunction)",
        "formula_tfl": "(P ∨ P) ↔ P",
        "latex": "(P \\lor P) \\leftrightarrow P",
        "category": "Equivalence",
        "description": "A sentence disjoined with itself is equivalent to itself."
    },
    {
        "name": "Absorption (Conjunction)",
        "formula_tfl": "(P ∧ (P ∨ Q)) ↔ P",
        "latex": "(P \\land (P \\lor Q)) \\leftrightarrow P",
        "category": "Equivalence",
        "description": "A conjunction with a disjunction that includes one conjunct absorbs."
    },
    {
        "name": "Absorption (Disjunction)",
        "formula_tfl": "(P ∨ (P ∧ Q)) ↔ P",
        "latex": "(P \\lor (P \\land Q)) \\leftrightarrow P",
        "category": "Equivalence",
        "description": "A disjunction with a conjunction that includes one disjunct absorbs."
    },
    {
        "name": "Biconditional Definition",
        "formula_tfl": "(P ↔ Q) ↔ ((P → Q) ∧ (Q → P))",
        "latex": "(P \\leftrightarrow Q) \\leftrightarrow ((P \\rightarrow Q) \\land (Q \\rightarrow P))",
        "category": "Equivalence",
        "description": "A biconditional is equivalent to conjuntion of both conditionals."
    },
    {
        "name": "Exportation",
        "formula_tfl": "((P ∧ Q) → R) ↔ (P → (Q → R))",
        "latex": "((P \\land Q) \\rightarrow R) \\leftrightarrow (P \\rightarrow (Q \\rightarrow R))",
        "category": "Equivalence",
        "description": "A conditional with a conjunctive antecedent can be 'exported' to nested conditionals."
    },
    # Additional Tautologies
    {
        "name": "Modus Ponens",
        "formula_tfl": "((P → Q) ∧ P) → Q",
        "latex": "((P \\rightarrow Q) \\land P) \\rightarrow Q",
        "category": "Tautology",
        "description": "The rule of modus ponens expressed as a tautology."
    },
    {
        "name": "Modus Tollens",
        "formula_tfl": "((P → Q) ∧ ¬Q) → ¬P",
        "latex": "((P \\rightarrow Q) \\land \\neg Q) \\rightarrow \\neg P",
        "category": "Tautology",
        "description": "The rule of modus tollens expressed as a tautology."
    },
    {
        "name": "Hypothetical Syllogism",
        "formula_tfl": "((P → Q) ∧ (Q → R)) → (P → R)",
        "latex": "((P \\rightarrow Q) \\land (Q \\rightarrow R)) \\rightarrow (P \\rightarrow R)",
        "category": "Tautology",
        "description": "The rule of hypothetical syllogism expressed as a tautology."
    },
    {
        "name": "Disjunctive Syllogism",
        "formula_tfl": "((P ∨ Q) ∧ ¬P) → Q",
        "latex": "((P \\lor Q) \\land \\neg P) \\rightarrow Q",
        "category": "Tautology",
        "description": "The rule of disjunctive syllogism expressed as a tautology."
    },
    {
        "name": "Constructive Dilemma",
        "formula_tfl": "((P → Q) ∧ (R → S) ∧ (P ∨ R)) → (Q ∨ S)",
        "latex": "((P \\rightarrow Q) \\land (R \\rightarrow S) \\land (P \\lor R)) \\rightarrow (Q \\lor S)",
        "category": "Tautology",
        "description": "The constructive dilemma expressed as a tautology."
    },
    {
        "name": "Peirce's Law",
        "formula_tfl": "((P → Q) → P) → P",
        "latex": "((P \\rightarrow Q) \\rightarrow P) \\rightarrow P",
        "category": "Tautology",
        "description": "A classical tautology that fails in intuitionistic logic."
    },
]


# ============ SAMPLE PROBLEMS ============
PROBLEMS = [
    # TFL Proofs
    {
        "chapter": 4,
        "section": "4.1",
        "title": "Modus Ponens Practice",
        "description": "Prove Q from the given premises using Modus Ponens.",
        "problem_type": "proof",
        "difficulty": "easy",
        "premises": ["P → Q", "P"],
        "conclusion": "Q",
        "logic_type": "TFL",
        "hints": ["Look at your conditional premise", "What does the antecedent match?", "Apply →E"],
        "solution_steps": [
            {"line": 1, "formula": "P → Q", "justification": "Premise"},
            {"line": 2, "formula": "P", "justification": "Premise"},
            {"line": 3, "formula": "Q", "justification": "→E 1, 2"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.2",
        "title": "Conjunction Practice",
        "description": "Prove P ∧ Q from the given premises.",
        "problem_type": "proof",
        "difficulty": "easy",
        "premises": ["P", "Q"],
        "conclusion": "P ∧ Q",
        "logic_type": "TFL",
        "hints": ["You have both conjuncts available", "Apply ∧I"],
        "solution_steps": [
            {"line": 1, "formula": "P", "justification": "Premise"},
            {"line": 2, "formula": "Q", "justification": "Premise"},
            {"line": 3, "formula": "P ∧ Q", "justification": "∧I 1, 2"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.3",
        "title": "Conditional Introduction",
        "description": "Prove P → P (identity).",
        "problem_type": "proof",
        "difficulty": "easy",
        "premises": [],
        "conclusion": "P → P",
        "logic_type": "TFL",
        "hints": ["You need a conditional, so use →I", "What should you assume?"],
        "solution_steps": [
            {"line": 1, "formula": "P", "justification": "Assumption"},
            {"line": 2, "formula": "P → P", "justification": "→I 1-1"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.4",
        "title": "Hypothetical Syllogism",
        "description": "Prove P → R from the given premises.",
        "problem_type": "proof",
        "difficulty": "medium",
        "premises": ["P → Q", "Q → R"],
        "conclusion": "P → R",
        "logic_type": "TFL",
        "hints": ["Use →I to build the conditional", "Assume P and try to derive R", "Use MP twice"],
        "solution_steps": [
            {"line": 1, "formula": "P → Q", "justification": "Premise"},
            {"line": 2, "formula": "Q → R", "justification": "Premise"},
            {"line": 3, "formula": "P", "justification": "Assumption"},
            {"line": 4, "formula": "Q", "justification": "→E 1, 3"},
            {"line": 5, "formula": "R", "justification": "→E 2, 4"},
            {"line": 6, "formula": "P → R", "justification": "→I 3-5"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.5",
        "title": "Modus Tollens",
        "description": "Prove ¬P from the given premises using MT.",
        "problem_type": "proof",
        "difficulty": "easy",
        "premises": ["P → Q", "¬Q"],
        "conclusion": "¬P",
        "logic_type": "TFL",
        "hints": ["You have a conditional and the negation of its consequent", "Apply MT"],
        "solution_steps": [
            {"line": 1, "formula": "P → Q", "justification": "Premise"},
            {"line": 2, "formula": "¬Q", "justification": "Premise"},
            {"line": 3, "formula": "¬P", "justification": "MT 1, 2"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.6",
        "title": "Disjunctive Syllogism",
        "description": "Prove Q from the given premises.",
        "problem_type": "proof",
        "difficulty": "easy",
        "premises": ["P ∨ Q", "¬P"],
        "conclusion": "Q",
        "logic_type": "TFL",
        "hints": ["Use DS with the disjunction and negation"],
        "solution_steps": [
            {"line": 1, "formula": "P ∨ Q", "justification": "Premise"},
            {"line": 2, "formula": "¬P", "justification": "Premise"},
            {"line": 3, "formula": "Q", "justification": "DS 1, 2"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.7",
        "title": "Contraposition",
        "description": "Prove (¬Q → ¬P) from P → Q.",
        "problem_type": "proof",
        "difficulty": "medium",
        "premises": ["P → Q"],
        "conclusion": "¬Q → ¬P",
        "logic_type": "TFL",
        "hints": ["Use →I to build the conditional", "Assume ¬Q and derive ¬P", "Use MT"],
        "solution_steps": [
            {"line": 1, "formula": "P → Q", "justification": "Premise"},
            {"line": 2, "formula": "¬Q", "justification": "Assumption"},
            {"line": 3, "formula": "¬P", "justification": "MT 1, 2"},
            {"line": 4, "formula": "¬Q → ¬P", "justification": "→I 2-3"}
        ]
    },
    # Truth Table Problems
    {
        "chapter": 3,
        "section": "3.1",
        "title": "Truth Table: Conditional",
        "description": "Generate a truth table for P → Q and determine if it's a tautology, contradiction, or contingent.",
        "problem_type": "truth_table",
        "difficulty": "easy",
        "premises": [],
        "conclusion": "P → Q",
        "logic_type": "TFL",
        "hints": ["P → Q is false only when P is true and Q is false"],
        "solution_steps": []
    },
    {
        "chapter": 3,
        "section": "3.2",
        "title": "Truth Table: De Morgan",
        "description": "Verify De Morgan's Law: ¬(P ∧ Q) ↔ (¬P ∨ ¬Q).",
        "problem_type": "truth_table",
        "difficulty": "medium",
        "premises": [],
        "conclusion": "¬(P ∧ Q) ↔ (¬P ∨ ¬Q)",
        "logic_type": "TFL",
        "hints": ["Both sides should have the same truth values"],
        "solution_steps": []
    },
    # Symbolization Problems
    {
        "chapter": 2,
        "section": "2.1",
        "title": "Symbolize: Conditional",
        "description": "Symbolize: 'If it rains, then the ground is wet.'",
        "problem_type": "symbolization",
        "difficulty": "easy",
        "premises": [],
        "conclusion": "P → Q",
        "logic_type": "TFL",
        "hints": ["'If...then' is →", "Let P = 'It rains' and Q = 'The ground is wet'"],
        "solution_steps": []
    },
    # More challenging proofs
    {
        "chapter": 4,
        "section": "4.8",
        "title": "Double Negation",
        "description": "Prove P from ¬¬P.",
        "problem_type": "proof",
        "difficulty": "easy",
        "premises": ["¬¬P"],
        "conclusion": "P",
        "logic_type": "TFL",
        "hints": ["Use DN (Double Negation Elimination)"],
        "solution_steps": [
            {"line": 1, "formula": "¬¬P", "justification": "Premise"},
            {"line": 2, "formula": "P", "justification": "DN 1"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.9",
        "title": "Negation Introduction",
        "description": "Prove ¬P from P → Q and P → ¬Q.",
        "problem_type": "proof",
        "difficulty": "medium",
        "premises": ["P → Q", "P → ¬Q"],
        "conclusion": "¬P",
        "logic_type": "TFL",
        "hints": ["Use ¬I: assume P and derive a contradiction", "If P, then both Q and ¬Q follow", "Q ∧ ¬Q is a contradiction"],
        "solution_steps": [
            {"line": 1, "formula": "P → Q", "justification": "Premise"},
            {"line": 2, "formula": "P → ¬Q", "justification": "Premise"},
            {"line": 3, "formula": "P", "justification": "Assumption"},
            {"line": 4, "formula": "Q", "justification": "→E 1, 3"},
            {"line": 5, "formula": "¬Q", "justification": "→E 2, 3"},
            {"line": 6, "formula": "⊥", "justification": "¬E 4, 5"},
            {"line": 7, "formula": "¬P", "justification": "¬I 3-6"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.10",
        "title": "Biconditional Introduction",
        "description": "Prove P ↔ ¬¬P.",
        "problem_type": "proof",
        "difficulty": "medium",
        "premises": [],
        "conclusion": "P ↔ ¬¬P",
        "logic_type": "TFL",
        "hints": ["Use ↔I with two subproofs", "First show P → ¬¬P", "Then show ¬¬P → P"],
        "solution_steps": [
            {"line": 1, "formula": "P", "justification": "Assumption"},
            {"line": 2, "formula": "¬¬P", "justification": "DNI 1"},
            {"line": 3, "formula": "¬¬P", "justification": "Assumption"},
            {"line": 4, "formula": "P", "justification": "DN 3"},
            {"line": 5, "formula": "P ↔ ¬¬P", "justification": "↔I 1-2, 3-4"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.11",
        "title": "Disjunction Elimination",
        "description": "Prove R from P ∨ Q, P → R, and Q → R.",
        "problem_type": "proof",
        "difficulty": "medium",
        "premises": ["P ∨ Q", "P → R", "Q → R"],
        "conclusion": "R",
        "logic_type": "TFL",
        "hints": ["Use ∨E with two subproofs", "Assume P and derive R", "Assume Q and derive R"],
        "solution_steps": [
            {"line": 1, "formula": "P ∨ Q", "justification": "Premise"},
            {"line": 2, "formula": "P → R", "justification": "Premise"},
            {"line": 3, "formula": "Q → R", "justification": "Premise"},
            {"line": 4, "formula": "P", "justification": "Assumption"},
            {"line": 5, "formula": "R", "justification": "→E 2, 4"},
            {"line": 6, "formula": "Q", "justification": "Assumption"},
            {"line": 7, "formula": "R", "justification": "→E 3, 6"},
            {"line": 8, "formula": "R", "justification": "∨E 1, 4-5, 6-7"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.12",
        "title": "Ex Falso",
        "description": "Prove Q from P and ¬P.",
        "problem_type": "proof",
        "difficulty": "easy",
        "premises": ["P", "¬P"],
        "conclusion": "Q",
        "logic_type": "TFL",
        "hints": ["Derive a contradiction first", "From ⊥, anything follows (⊥E)"],
        "solution_steps": [
            {"line": 1, "formula": "P", "justification": "Premise"},
            {"line": 2, "formula": "¬P", "justification": "Premise"},
            {"line": 3, "formula": "⊥", "justification": "¬E 1, 2"},
            {"line": 4, "formula": "Q", "justification": "⊥E 3"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.13",
        "title": "Complex Conditional",
        "description": "Prove (P → R) from P → Q and Q → R.",
        "problem_type": "proof",
        "difficulty": "medium",
        "premises": ["P → Q", "Q → R"],
        "conclusion": "P → R",
        "logic_type": "TFL",
        "hints": ["Use HS (Hypothetical Syllogism)", "Or use →I with a subproof"],
        "solution_steps": [
            {"line": 1, "formula": "P → Q", "justification": "Premise"},
            {"line": 2, "formula": "Q → R", "justification": "Premise"},
            {"line": 3, "formula": "P → R", "justification": "HS 1, 2"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.14",
        "title": "Constructive Dilemma",
        "description": "Prove Q ∨ S from P → Q, R → S, and P ∨ R.",
        "problem_type": "proof",
        "difficulty": "hard",
        "premises": ["P → Q", "R → S", "P ∨ R"],
        "conclusion": "Q ∨ S",
        "logic_type": "TFL",
        "hints": ["Use CD (Constructive Dilemma)", "Or use ∨E with two subproofs"],
        "solution_steps": [
            {"line": 1, "formula": "P → Q", "justification": "Premise"},
            {"line": 2, "formula": "R → S", "justification": "Premise"},
            {"line": 3, "formula": "P ∨ R", "justification": "Premise"},
            {"line": 4, "formula": "Q ∨ S", "justification": "CD 1, 2, 3"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.15",
        "title": "De Morgan Application",
        "description": "Prove ¬P ∨ ¬Q from ¬(P ∧ Q).",
        "problem_type": "proof",
        "difficulty": "medium",
        "premises": ["¬(P ∧ Q)"],
        "conclusion": "¬P ∨ ¬Q",
        "logic_type": "TFL",
        "hints": ["Use DeM (De Morgan's Law)"],
        "solution_steps": [
            {"line": 1, "formula": "¬(P ∧ Q)", "justification": "Premise"},
            {"line": 2, "formula": "¬P ∨ ¬Q", "justification": "DeM 1"}
        ]
    },
    {
        "chapter": 4,
        "section": "4.16",
        "title": "Law of Excluded Middle",
        "description": "Prove P ∨ ¬P (with no premises).",
        "problem_type": "proof",
        "difficulty": "hard",
        "premises": [],
        "conclusion": "P ∨ ¬P",
        "logic_type": "TFL",
        "hints": ["This requires indirect reasoning", "Assume ¬(P ∨ ¬P) and derive a contradiction", "You'll need nested subproofs"],
        "solution_steps": [
            {"line": 1, "formula": "¬(P ∨ ¬P)", "justification": "Assumption"},
            {"line": 2, "formula": "P", "justification": "Assumption"},
            {"line": 3, "formula": "P ∨ ¬P", "justification": "∨I 2"},
            {"line": 4, "formula": "⊥", "justification": "¬E 3, 1"},
            {"line": 5, "formula": "¬P", "justification": "¬I 2-4"},
            {"line": 6, "formula": "P ∨ ¬P", "justification": "∨I 5"},
            {"line": 7, "formula": "⊥", "justification": "¬E 6, 1"},
            {"line": 8, "formula": "P ∨ ¬P", "justification": "¬I 1-7, DN"}
        ]
    },
    # Validity Checking Problems
    {
        "chapter": 3,
        "section": "3.3",
        "title": "Check Validity: Simple",
        "description": "Determine if the argument is valid: P → Q, Q ∴ P",
        "problem_type": "validity",
        "difficulty": "easy",
        "premises": ["P → Q", "Q"],
        "conclusion": "P",
        "logic_type": "TFL",
        "hints": ["Try to find a counterexample", "When is P → Q true but P false?"],
        "solution_steps": []
    },
    {
        "chapter": 3,
        "section": "3.4",
        "title": "Check Validity: Modus Ponens",
        "description": "Determine if the argument is valid: P → Q, P ∴ Q",
        "problem_type": "validity",
        "difficulty": "easy",
        "premises": ["P → Q", "P"],
        "conclusion": "Q",
        "logic_type": "TFL",
        "hints": ["This is a famous valid argument form", "Try all truth value combinations"],
        "solution_steps": []
    },
    # More Symbolization
    {
        "chapter": 2,
        "section": "2.2",
        "title": "Symbolize: Disjunction",
        "description": "Symbolize: 'Either it's sunny or it's raining.'",
        "problem_type": "symbolization",
        "difficulty": "easy",
        "premises": [],
        "conclusion": "S ∨ R",
        "logic_type": "TFL",
        "hints": ["'Either...or' is ∨", "Let S = 'It's sunny' and R = 'It's raining'"],
        "solution_steps": []
    },
    {
        "chapter": 2,
        "section": "2.3",
        "title": "Symbolize: Conjunction",
        "description": "Symbolize: 'It's cold and windy.'",
        "problem_type": "symbolization",
        "difficulty": "easy",
        "premises": [],
        "conclusion": "C ∧ W",
        "logic_type": "TFL",
        "hints": ["'and' is ∧", "Let C = 'It's cold' and W = 'It's windy'"],
        "solution_steps": []
    },
    {
        "chapter": 2,
        "section": "2.4",
        "title": "Symbolize: Complex",
        "description": "Symbolize: 'If it rains and I don't have an umbrella, then I'll get wet.'",
        "problem_type": "symbolization",
        "difficulty": "medium",
        "premises": [],
        "conclusion": "(R ∧ ¬U) → W",
        "logic_type": "TFL",
        "hints": ["Break down the sentence", "'If...then' is the main connective", "The antecedent is a conjunction with a negation"],
        "solution_steps": []
    },
]


async def seed_database():
    """Seed the database with forallx content."""
    engine = create_async_engine(DATABASE_URL, echo=True)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        # Seed Definitions
        print("Seeding definitions...")
        for d in DEFINITIONS:
            definition = Definition(
                term=d["term"],
                definition=d["definition"],
                category=d.get("category"),
                related_terms=d.get("related_terms", []),
                examples=d.get("examples", []),
                chapter_reference=d.get("chapter_reference")
            )
            session.add(definition)

        # Seed Inference Rules
        print("Seeding inference rules...")
        for r in INFERENCE_RULES:
            rule = InferenceRule(
                name=r["name"],
                abbreviation=r["abbreviation"],
                rule_type=r.get("rule_type"),
                premise_pattern=r.get("premise_pattern"),
                conclusion_pattern=r.get("conclusion_pattern"),
                description=r.get("description"),
                example=r.get("example"),
                chapter_reference=r.get("chapter_reference")
            )
            session.add(rule)

        # Seed Formulas
        print("Seeding formulas...")
        for f in FORMULAS:
            formula = Formula(
                name=f["name"],
                formula_tfl=f.get("formula_tfl"),
                formula_fol=f.get("formula_fol"),
                latex=f.get("latex"),
                description=f.get("description"),
                category=f.get("category")
            )
            session.add(formula)

        # Seed Problems
        print("Seeding problems...")
        for p in PROBLEMS:
            problem = Problem(
                chapter=p["chapter"],
                section=p.get("section"),
                title=p["title"],
                description=p["description"],
                problem_type=p.get("problem_type"),
                difficulty=p.get("difficulty", "medium"),
                premises=p.get("premises", []),
                conclusion=p.get("conclusion"),
                logic_type=p.get("logic_type", "TFL"),
                hints=p.get("hints", [])
            )
            session.add(problem)

        await session.commit()
        print("Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed_database())
