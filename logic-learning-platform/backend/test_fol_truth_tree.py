"""
Test script for FOL (First-Order Logic) Truth Tree Solver

Tests the FOL decomposition rules:
- T:∀xφ(x) → T:φ(t) (gamma rule - can repeat)
- F:∀xφ(x) → F:φ(c) (delta rule - fresh constant)
- T:∃xφ(x) → T:φ(c) (delta rule - fresh constant)
- F:∃xφ(x) → F:φ(t) (gamma rule - can repeat)
"""

import sys
import io

# Fix Windows console encoding for Unicode symbols
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, 'app')

from app.services.truth_tree import TruthTreeSolver


def test_tree(name: str, premises: list[str], conclusion: str, expected_valid: bool, logic_type: str = "FOL"):
    """Run a truth tree test and display results."""
    print(f"\n{'='*70}")
    print(f"Test: {name}")
    print(f"{'='*70}")
    print(f"Logic Type: {logic_type}")
    print(f"Premises: {premises}")
    print(f"Conclusion: {conclusion}")
    print(f"Expected: {'VALID' if expected_valid else 'INVALID'}")
    print("-" * 70)

    solver = TruthTreeSolver()
    result = solver.solve(premises, conclusion, logic_type)

    is_valid = result.is_valid()
    passed = (is_valid == expected_valid)

    if passed:
        print(f"[PASS] Result: {'VALID' if is_valid else 'INVALID'}")
    else:
        print(f"[FAIL] Result: {'VALID' if is_valid else 'INVALID'} (expected {'VALID' if expected_valid else 'INVALID'})")

    print("\nTree steps:")
    for step in result.steps[:20]:  # Limit output
        print(f"  {step}")
    if len(result.steps) > 20:
        print(f"  ... and {len(result.steps) - 20} more steps")

    print(f"\nBranches: {len(result.branches)}")
    for i, branch in enumerate(result.branches):
        status = "CLOSED" if branch.is_closed else "OPEN"
        print(f"  Branch {i+1}: {status}")
        if branch.is_closed:
            print(f"    Reason: {branch.closure_reason}")
        elif not is_valid:
            print(f"    Counterexample predicates: {branch.get_predicate_assignments()}")

    return passed


def main():
    print("\n" + "=" * 70)
    print("  FOL TRUTH TREE TEST SUITE")
    print("=" * 70)

    passed = 0
    failed = 0

    # ==========================================
    # Basic Validity Tests
    # ==========================================
    print("\n\n" + "=" * 70)
    print("  BASIC VALIDITY TESTS")
    print("=" * 70)

    # Test 1: Simple Universal Instantiation (VALID)
    # ∀xF(x) ⊢ F(a)
    if test_tree("Universal Instantiation", ["∀xF(x)"], "F(a)", True):
        passed += 1
    else:
        failed += 1

    # Test 2: Existential Introduction (VALID)
    # F(a) ⊢ ∃xF(x)
    if test_tree("Existential Introduction", ["F(a)"], "∃xF(x)", True):
        passed += 1
    else:
        failed += 1

    # Test 3: Universal Modus Ponens (VALID)
    # ∀x(F(x) -> G(x)), F(a) ⊢ G(a)
    if test_tree("Universal Modus Ponens", ["∀x(F(x) -> G(x))", "F(a)"], "G(a)", True):
        passed += 1
    else:
        failed += 1

    # Test 4: Socrates Syllogism (VALID)
    # ∀x(H(x) -> M(x)), H(a) ⊢ M(a)
    if test_tree("Socrates Syllogism", ["∀x(H(x) -> M(x))", "H(a)"], "M(a)", True):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # Invalid Arguments (Should Find Counterexample)
    # ==========================================
    print("\n\n" + "=" * 70)
    print("  INVALID ARGUMENTS (COUNTEREXAMPLES)")
    print("=" * 70)

    # Test 5: Invalid - Converse Error (INVALID)
    # ∀x(F(x) -> G(x)), G(a) ⊢ F(a) is INVALID
    if test_tree("Converse Error (Invalid)", ["∀x(F(x) -> G(x))", "G(a)"], "F(a)", False):
        passed += 1
    else:
        failed += 1

    # Test 6: Invalid - Existential to Universal (INVALID)
    # ∃xF(x) ⊢ ∀xF(x) is INVALID
    if test_tree("Existential to Universal (Invalid)", ["∃xF(x)"], "∀xF(x)", False):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # Complex FOL Tests
    # ==========================================
    print("\n\n" + "=" * 70)
    print("  COMPLEX FOL TESTS")
    print("=" * 70)

    # Test 7: Universal Chain (VALID)
    # ∀x(F(x) -> G(x)), ∀x(G(x) -> H(x)), F(a) ⊢ H(a)
    if test_tree(
        "Universal Chain",
        ["∀x(F(x) -> G(x))", "∀x(G(x) -> H(x))", "F(a)"],
        "H(a)",
        True
    ):
        passed += 1
    else:
        failed += 1

    # Test 8: Existential with Conjunction (VALID)
    # ∃x(F(x) & G(x)) ⊢ ∃xF(x)
    if test_tree("Existential with Conjunction", ["∃x(F(x) & G(x))"], "∃xF(x)", True):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # Identity Tests
    # ==========================================
    print("\n\n" + "=" * 70)
    print("  IDENTITY TESTS")
    print("=" * 70)

    # Test 9: Identity Reflexivity (VALID) - should close F:a=a
    if test_tree("Identity Reflexivity", [], "a = a", True):
        passed += 1
    else:
        failed += 1

    # ==========================================
    # TFL Backwards Compatibility
    # ==========================================
    print("\n\n" + "=" * 70)
    print("  TFL BACKWARDS COMPATIBILITY")
    print("=" * 70)

    # Test 10: TFL Modus Ponens (VALID)
    if test_tree("TFL Modus Ponens", ["P -> Q", "P"], "Q", True, "TFL"):
        passed += 1
    else:
        failed += 1

    # Test 11: TFL Disjunctive Syllogism (VALID)
    if test_tree("TFL Disjunctive Syllogism", ["P | Q", "~P"], "Q", True, "TFL"):
        passed += 1
    else:
        failed += 1

    # Test 12: TFL Invalid - Affirming Consequent (INVALID)
    if test_tree("TFL Affirming Consequent (Invalid)", ["P -> Q", "Q"], "P", False, "TFL"):
        passed += 1
    else:
        failed += 1

    # Summary
    print("\n\n" + "=" * 70)
    print("  TEST SUMMARY")
    print("=" * 70)
    print(f"  Passed: {passed}")
    print(f"  Failed: {failed}")
    print(f"  Total:  {passed + failed}")
    print("=" * 70)

    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
