"""
Test script for the Proof Checker
"""

import sys
import io

# Fix Windows console encoding for Unicode symbols
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, 'app')

from app.services.proof_checker import ProofChecker

def test_proof(name: str, premises: list[str], conclusion: str):
    """Run a proof test and display results."""
    print(f"\n{'='*60}")
    print(f"Test: {name}")
    print(f"{'='*60}")
    print(f"Premises: {premises}")
    print(f"Conclusion: {conclusion}")
    print("-" * 60)

    checker = ProofChecker()
    result = checker.solve_proof(premises, conclusion)

    if result["is_valid"]:
        print("[PASS] PROOF FOUND!")
        print("\nProof steps:")
        for line in result["lines"]:
            indent = "  " * line["subproof_level"]
            assumption_marker = " [A]" if line["assumption"] else ""
            print(f"  {line['line_number']:2}. {indent}{line['formula']:<30} {line['justification']}{assumption_marker}")
    else:
        print(f"[FAIL] Could not find proof: {result.get('error_message', 'Unknown error')}")

    return result["is_valid"]


def test_truth_table(name: str, formula: str):
    """Test truth table generation."""
    print(f"\n{'='*60}")
    print(f"Truth Table: {name}")
    print(f"{'='*60}")
    print(f"Formula: {formula}")
    print("-" * 60)

    checker = ProofChecker()
    result = checker.generate_truth_table(formula)

    # Print header
    vars_str = "  ".join(result["variables"])
    print(f"  {vars_str}  |  Result")
    print("  " + "-" * (len(vars_str) + 12))

    # Print rows
    for row in result["rows"]:
        values_str = "  ".join("T" if row["values"][v] else "F" for v in result["variables"])
        result_str = "T" if row["result"] else "F"
        print(f"  {values_str}  |    {result_str}")

    print("-" * 60)
    if result["is_tautology"]:
        print("=> This is a TAUTOLOGY (always true)")
    elif result["is_contradiction"]:
        print("=> This is a CONTRADICTION (always false)")
    else:
        print("=> This is CONTINGENT (sometimes true, sometimes false)")

    return result


def test_validity(name: str, premises: list[str], conclusion: str):
    """Test argument validity checking."""
    print(f"\n{'='*60}")
    print(f"Validity Check: {name}")
    print(f"{'='*60}")
    print(f"Premises: {premises}")
    print(f"Conclusion: {conclusion}")
    print("-" * 60)

    checker = ProofChecker()
    result = checker.check_validity(premises, conclusion)

    if result["is_valid"]:
        print("[VALID] No counterexample exists")
    else:
        print("[INVALID]")
        if result.get("counterexample"):
            ce = result["counterexample"]
            print(f"  Counterexample: {', '.join(f'{k}={v}' for k, v in ce.items())}")

    return result["is_valid"]


def main():
    print("\n" + "=" * 60)
    print("  PROOF CHECKER TEST SUITE")
    print("=" * 60)

    passed = 0
    failed = 0

    # Test 1: Simple Modus Ponens
    if test_proof("Modus Ponens", ["P -> Q", "P"], "Q"):
        passed += 1
    else:
        failed += 1

    # Test 2: Conjunction Introduction
    if test_proof("Conjunction Introduction", ["P", "Q"], "P & Q"):
        passed += 1
    else:
        failed += 1

    # Test 3: Hypothetical Syllogism
    if test_proof("Hypothetical Syllogism", ["P -> Q", "Q -> R"], "P -> R"):
        passed += 1
    else:
        failed += 1

    # Test 4: Modus Tollens
    if test_proof("Modus Tollens", ["P -> Q", "~Q"], "~P"):
        passed += 1
    else:
        failed += 1

    # Test 5: Disjunctive Syllogism
    if test_proof("Disjunctive Syllogism", ["P | Q", "~P"], "Q"):
        passed += 1
    else:
        failed += 1

    # Test 6: Double Negation
    if test_proof("Double Negation Elimination", ["~~P"], "P"):
        passed += 1
    else:
        failed += 1

    # Test 7: Conditional Introduction (P -> P)
    if test_proof("Identity (P -> P)", [], "P -> P"):
        passed += 1
    else:
        failed += 1

    # Test 8: Conjunction Elimination
    if test_proof("Conjunction Elimination", ["P & Q"], "P"):
        passed += 1
    else:
        failed += 1

    # Test 9: Disjunction Introduction
    if test_proof("Disjunction Introduction", ["P"], "P | Q"):
        passed += 1
    else:
        failed += 1

    # Test 10: Biconditional Elimination
    if test_proof("Biconditional Elimination", ["P <-> Q", "P"], "Q"):
        passed += 1
    else:
        failed += 1

    # Truth Table Tests
    print("\n\n" + "=" * 60)
    print("  TRUTH TABLE TESTS")
    print("=" * 60)

    test_truth_table("Material Conditional", "P -> Q")
    test_truth_table("Law of Excluded Middle", "P | ~P")
    test_truth_table("Contradiction", "P & ~P")
    test_truth_table("De Morgan", "~(P & Q) <-> (~P | ~Q)")

    # Validity Tests
    print("\n\n" + "=" * 60)
    print("  VALIDITY TESTS")
    print("=" * 60)

    # Valid argument
    if test_validity("Valid: Modus Ponens", ["P -> Q", "P"], "Q"):
        passed += 1
    else:
        failed += 1

    # Invalid argument (affirming the consequent)
    if not test_validity("Invalid: Affirming Consequent", ["P -> Q", "Q"], "P"):
        passed += 1  # We expect this to be invalid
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


if __name__ == "__main__":
    main()
