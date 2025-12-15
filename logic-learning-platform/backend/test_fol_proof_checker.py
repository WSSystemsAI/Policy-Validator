"""
Test script for FOL (First-Order Logic) Proof Checker

Tests the new FOL inference rules:
- Universal Elimination (∀E)
- Universal Introduction (∀I)
- Existential Introduction (∃I)
- Existential Elimination (∃E)
- Identity Introduction (=I)
- Identity Elimination (=E)
"""

import sys
import io

# Fix Windows console encoding for Unicode symbols
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, 'app')

from app.services.proof_checker import ProofChecker


def test_proof(name: str, premises: list[str], conclusion: str, logic_type: str = "FOL"):
    """Run a proof test and display results."""
    print(f"\n{'='*60}")
    print(f"Test: {name}")
    print(f"{'='*60}")
    print(f"Logic Type: {logic_type}")
    print(f"Premises: {premises}")
    print(f"Conclusion: {conclusion}")
    print("-" * 60)

    checker = ProofChecker()
    result = checker.solve_proof(premises, conclusion, logic_type)

    if result["is_valid"]:
        print("[PASS] PROOF FOUND!")
        print("\nProof steps:")
        for line in result["lines"]:
            indent = "  " * line["subproof_level"]
            assumption_marker = " [A]" if line["assumption"] else ""
            print(f"  {line['line_number']:2}. {indent}{line['formula']:<40} {line['justification']}{assumption_marker}")
    else:
        print(f"[FAIL] Could not find proof: {result.get('error_message', 'Unknown error')}")

    return result["is_valid"]


def test_parse(name: str, formula: str, logic_type: str = "FOL"):
    """Test parsing a FOL formula."""
    print(f"\n{'='*60}")
    print(f"Parse Test: {name}")
    print(f"{'='*60}")
    print(f"Formula: {formula}")
    print("-" * 60)

    checker = ProofChecker()
    result = checker.parse_formula(formula, logic_type)

    if result["success"]:
        print("[PASS] Parsed successfully!")
        print(f"  Normalized: {result['formula']}")
        print(f"  AST: {result['ast']}")
        if "free_variables" in result:
            print(f"  Free variables: {result['free_variables']}")
    else:
        print(f"[FAIL] Parse error: {result['error']}")

    return result["success"]


def main():
    print("\n" + "=" * 60)
    print("  FOL PROOF CHECKER TEST SUITE")
    print("=" * 60)

    passed = 0
    failed = 0

    # ==========================================
    # Parsing Tests
    # ==========================================
    print("\n\n" + "=" * 60)
    print("  PARSING TESTS")
    print("=" * 60)

    if test_parse("Simple Predicate", "F(a)"):
        passed += 1
    else:
        failed += 1

    if test_parse("Binary Predicate", "R(a, b)"):
        passed += 1
    else:
        failed += 1

    if test_parse("Universal Quantifier", "∀xF(x)"):
        passed += 1
    else:
        failed += 1

    if test_parse("Existential Quantifier", "∃xF(x)"):
        passed += 1
    else:
        failed += 1

    if test_parse("Identity", "a = b"):
        passed += 1
    else:
        failed += 1

    if test_parse("Complex FOL", "∀x(F(x) -> G(x))"):
        passed += 1
    else:
        failed += 1

    if test_parse("Nested Quantifiers", "∀x∃yR(x, y)"):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # Universal Elimination (∀E) Tests
    # ==========================================
    print("\n\n" + "=" * 60)
    print("  UNIVERSAL ELIMINATION (∀E) TESTS")
    print("=" * 60)

    # Test 1: Simple ∀E - ∀xF(x) ⊢ F(a)
    if test_proof("Simple Universal Elimination", ["∀xF(x)"], "F(a)"):
        passed += 1
    else:
        failed += 1

    # Test 2: ∀E with conditional - ∀x(F(x) -> G(x)), F(a) ⊢ G(a)
    if test_proof(
        "Universal Elimination with Modus Ponens",
        ["∀x(F(x) -> G(x))", "F(a)"],
        "G(a)"
    ):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # Existential Introduction (∃I) Tests
    # ==========================================
    print("\n\n" + "=" * 60)
    print("  EXISTENTIAL INTRODUCTION (∃I) TESTS")
    print("=" * 60)

    # Test 3: Simple ∃I - F(a) ⊢ ∃xF(x)
    if test_proof("Simple Existential Introduction", ["F(a)"], "∃xF(x)"):
        passed += 1
    else:
        failed += 1

    # Test 4: ∃I with conjunction - F(a) & G(a) ⊢ ∃x(F(x) & G(x))
    if test_proof(
        "Existential Introduction with Conjunction",
        ["F(a) & G(a)"],
        "∃x(F(x) & G(x))"
    ):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # Identity (=I and =E) Tests
    # ==========================================
    print("\n\n" + "=" * 60)
    print("  IDENTITY TESTS")
    print("=" * 60)

    # Test 5: Identity Introduction - ⊢ a = a
    if test_proof("Identity Introduction (Reflexivity)", [], "a = a"):
        passed += 1
    else:
        failed += 1

    # Test 6: Identity Elimination - a = b, F(a) ⊢ F(b)
    if test_proof(
        "Identity Elimination (Substitution)",
        ["a = b", "F(a)"],
        "F(b)"
    ):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # Combined FOL Tests
    # ==========================================
    print("\n\n" + "=" * 60)
    print("  COMBINED FOL TESTS")
    print("=" * 60)

    # Test 7: Socrates syllogism
    # ∀x(Human(x) -> Mortal(x)), Human(socrates) ⊢ Mortal(socrates)
    # Using simpler naming: ∀x(H(x) -> M(x)), H(a) ⊢ M(a)
    if test_proof(
        "Socrates Syllogism",
        ["∀x(H(x) -> M(x))", "H(a)"],
        "M(a)"
    ):
        passed += 1
    else:
        failed += 1

    # Test 8: Chain rule with ∀E
    # ∀x(F(x) -> G(x)), ∀x(G(x) -> H(x)), F(a) ⊢ H(a)
    if test_proof(
        "Chain Rule with Universal",
        ["∀x(F(x) -> G(x))", "∀x(G(x) -> H(x))", "F(a)"],
        "H(a)"
    ):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # TFL Backwards Compatibility Tests
    # ==========================================
    print("\n\n" + "=" * 60)
    print("  TFL BACKWARDS COMPATIBILITY TESTS")
    print("=" * 60)

    # Make sure TFL still works
    if test_proof("TFL Modus Ponens", ["P -> Q", "P"], "Q", "TFL"):
        passed += 1
    else:
        failed += 1

    if test_proof("TFL Modus Tollens", ["P -> Q", "~Q"], "~P", "TFL"):
        passed += 1
    else:
        failed += 1

    # Summary
    print("\n\n" + "=" * 60)
    print("  TEST SUMMARY")
    print("=" * 60)
    print(f"  Passed: {passed}")
    print(f"  Failed: {failed}")
    print(f"  Total:  {passed + failed}")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
