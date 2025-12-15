"""
Simple test for direct rule applications (no recursive derivation)
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from app.services.proof_checker import ProofChecker

checker = ProofChecker()

def test(name, premises, conclusion):
    print(f'\n{"-"*50}')
    print(f'Test: {name}')
    print(f'Premises: {premises} => {conclusion}')

    result = checker.solve_proof(premises, conclusion)

    if result['is_valid']:
        print('[PASS]')
        for line in result['lines']:
            indent = '  ' * line['subproof_level']
            print(f"  {line['line_number']:2}. {indent}{line['formula']:<30} {line['justification']}")
        return True
    else:
        print(f"[FAIL] {result.get('error_message', 'Unknown')}")
        return False

print('='*50)
print('  BASIC RULES TEST')
print('='*50)

passed = 0
total = 0

# These should all work directly without recursive derivation
tests = [
    # Basic rules that work
    ("Modus Ponens", ["P -> Q", "P"], "Q"),
    ("Modus Tollens", ["P -> Q", "~Q"], "~P"),
    ("Conjunction Intro", ["P", "Q"], "P & Q"),
    ("Conjunction Elim", ["P & Q"], "P"),
    ("Disjunction Intro", ["P"], "P | Q"),
    ("Disjunctive Syllogism", ["P | Q", "~P"], "Q"),
    ("Double Negation Elim", ["~~P"], "P"),
    ("Biconditional Elim", ["P <-> Q", "P"], "Q"),
    ("Conditional Intro", [], "P -> P"),
    ("Hypothetical Syllogism", ["P -> Q", "Q -> R"], "P -> R"),

    # Commutation - direct application
    ("Commutation And", ["P & Q"], "Q & P"),
    ("Commutation Or", ["P | Q"], "Q | P"),
]

for name, premises, conclusion in tests:
    total += 1
    if test(name, premises, conclusion):
        passed += 1

print('\n' + '='*50)
print(f'  RESULTS: {passed}/{total} passed')
print('='*50)
