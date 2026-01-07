# Policy-as-Code Validator - Development Progress

## Project Overview
A formal verification tool for access control policies using Z3 SMT solver.

## Status: COMPLETE

All core components have been implemented and tested.

## Completed Components

### 1. Data Models (`src/models.py`) - DONE
- `Policy` - Top-level container
- `Subject` - Users/service accounts
- `Role` - Named permission collections
- `Permission` - Action/resource allow/deny rules
- `RoleBinding` - Subject-to-role assignments
- `RoleHierarchy` - Role inheritance
- `SoDConstraint` - Separation of duties rules
- `Condition` - ABAC-style conditions
- `Issue`, `VerificationResult` - Output types
- Pattern matching: EXACT, WILDCARD, REGEX, PREFIX

### 2. Example Policy Formats (`examples/`) - DONE
- `safe_basic_rbac.yaml` - Clean RBAC with hierarchy
- `vuln_conflicting_rules.yaml` - ALLOW/DENY conflicts
- `vuln_privilege_escalation.yaml` - Role-manager escalation
- `vuln_sod_violation.yaml` - Super-user SoD violation

### 3. Parser (`src/parser.py`) - DONE
- YAML and JSON file parsing
- Validation of input structure
- Conversion to internal models
- Strict mode for unknown field warnings

### 4. Z3 Translator (`src/translator.py`) - DONE
- Convert policies to Z3 formulas
- Handle wildcards and patterns
- Support role hierarchy
- `Z3PolicyModel` with all constraint types
- `extract_counterexample()` helper

### 5. Checkers (`src/checkers.py`) - DONE
- Conflict detection (ALLOW/DENY conflicts)
- Privilege escalation detection
- Redundancy detection
- Gap analysis
- SoD violation detection
- Policy equivalence checking

### 6. Reporter (`src/reporter.py`) - DONE
- Text output formatter (colored)
- JSON output formatter
- Markdown output formatter
- Summary output format
- Counterexample formatting

### 7. CLI (`src/cli.py`) - DONE
- argparse interface
- Commands: validate, compare, parse, info
- Output format selection
- Selective check execution

### 8. Tests (`tests/`) - DONE
- `test_models.py` - Model unit tests
- `test_parser.py` - Parser tests
- `test_checkers.py` - Verification tests

## Architecture

```
policy-validator/
├── src/
│   ├── __init__.py     # Package exports
│   ├── __main__.py     # Module entry point
│   ├── models.py       # Data structures
│   ├── parser.py       # YAML/JSON parsing
│   ├── translator.py   # Z3 formula generation
│   ├── checkers.py     # Verification checks
│   ├── reporter.py     # Output formatting
│   └── cli.py          # Command-line interface
├── examples/
│   ├── safe_basic_rbac.yaml
│   ├── vuln_conflicting_rules.yaml
│   ├── vuln_privilege_escalation.yaml
│   └── vuln_sod_violation.yaml
├── tests/
│   ├── test_models.py
│   ├── test_parser.py
│   └── test_checkers.py
├── validator.py        # Main entry point
├── requirements.txt    # Dependencies
└── PROGRESS.md         # This file
```

## Usage

### Installation
```bash
pip install -r requirements.txt
```

### CLI Commands

```bash
# Validate a policy
python validator.py validate examples/safe_basic_rbac.yaml

# Validate with JSON output
python validator.py validate policy.yaml --format json

# Run specific checks only
python validator.py validate policy.yaml --checks conflicts,sod

# Compare two policies
python validator.py compare policy1.yaml policy2.yaml

# Show policy information
python validator.py info policy.yaml

# Parse and validate syntax only
python validator.py parse policy.yaml --strict
```

### Python API

```python
from src import PolicyParser, PolicyChecker, verify_policy

# Parse policy
parser = PolicyParser()
policy = parser.parse_file("policy.yaml")

# Full verification
checker = PolicyChecker(policy)
result = checker.check_all()

# Or use convenience function
result = verify_policy(policy)

# Check results
for issue in result.issues:
    print(f"{issue.severity}: {issue.message}")

# Quick pass/fail check
from src import quick_check
if quick_check(policy):
    print("Policy is safe!")
```

## Dependencies
- Python 3.10+
- z3-solver (pip install z3-solver)
- PyYAML (pip install pyyaml)
- pytest (for tests)

## Running Tests
```bash
cd policy-validator
pytest tests/ -v
```

## Verification Checks Implemented

1. **Conflict Detection**: Finds ALLOW and DENY rules that apply to the same subject/action/resource
2. **Privilege Escalation**: Detects paths where users can grant themselves elevated access
3. **Redundancy Detection**: Finds rules that have no effect (shadowed or unused)
4. **Coverage Gaps**: Identifies subjects without roles, uncovered critical resources
5. **SoD Violations**: Checks separation of duties constraints (role and permission level)
6. **Policy Equivalence**: Compares two policies for semantic differences
