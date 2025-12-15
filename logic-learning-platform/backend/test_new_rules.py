"""Test DeMorgan, Commutation, and other new rules"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from app.services.proof_checker import ProofChecker

checker = ProofChecker()

def test(name, premises, conclusion):
    print(f'\n{"="*60}')
    print(f'Test: {name}')
    print(f'{"="*60}')
    print(f'Premises: {premises}')
    print(f'Conclusion: {conclusion}')
    print('-' * 60)

    result = checker.solve_proof(premises, conclusion)

    if result['is_valid']:
        print('[PASS] PROOF FOUND!')
        print('\nProof steps:')
        for line in result['lines']:
            indent = '  ' * line['subproof_level']
            marker = ' [A]' if line['assumption'] else ''
            print(f"  {line['line_number']:2}. {indent}{line['formula']:<35} {line['justification']}{marker}")
        return True
    else:
        print(f"[FAIL] {result.get('error_message', 'Unknown error')}")
        return False

print('='*60)
print('  DEMORGAN AND COMMUTATION RULES TEST')
print('='*60)

passed = 0
failed = 0

# DeMorgan Tests
tests = [
    # DeMorgan
    ("DeMorgan: neg(P and Q) => negP or negQ", ["~(P & Q)"], "~P | ~Q"),
    ("DeMorgan: negP or negQ => neg(P and Q)", ["~P | ~Q"], "~(P & Q)"),
    ("DeMorgan: neg(P or Q) => negP and negQ", ["~(P | Q)"], "~P & ~Q"),
    ("DeMorgan: negP and negQ => neg(P or Q)", ["~P & ~Q"], "~(P | Q)"),

    # Commutation
    ("Commutation: P and Q => Q and P", ["P & Q"], "Q & P"),
    ("Commutation: P or Q => Q or P", ["P | Q"], "Q | P"),

    # Double Negation Introduction
    ("DNI: P => negenegP", ["P"], "~~P"),

    # Material Implication
    ("MI: P implies Q => negP or Q", ["P -> Q"], "~P | Q"),

    # Transposition
    ("Trans: P implies Q => negQ implies negP", ["P -> Q"], "~Q -> ~P"),
]

for name, premises, conclusion in tests:
    if test(name, premises, conclusion):
        passed += 1
    else:
        failed += 1

print('\n' + '='*60)
print(f'  RESULTS: {passed} passed, {failed} failed')
print('='*60)
