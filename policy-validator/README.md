# Policy-as-Code Validator

A formal verification tool for access control policies using the Z3 SMT solver. Detect security issues like rule conflicts, Separation of Duties violations, and privilege escalation paths before they become vulnerabilities.

## Features

- **Rule Conflict Detection** - Find ALLOW/DENY conflicts that could lead to unexpected access decisions
- **Separation of Duties (SoD) Checking** - Detect violations where users hold mutually exclusive roles
- **Privilege Escalation Detection** - Identify paths where users could gain elevated privileges
- **Redundancy Analysis** - Find redundant or shadowed rules that can be removed
- **Coverage Gap Analysis** - Detect unprotected critical resources
- **Auto-Remediation** - Get actionable fix suggestions with YAML patches

## Installation

```bash
# Clone the repository
git clone https://github.com/WSSystemsAI/policy-validator.git
cd policy-validator

# Install dependencies
pip install -r requirements.txt
```

### Requirements

- Python 3.10+
- z3-solver
- PyYAML
- Flask (for web UI)

## Quick Start

### Command Line

```bash
# Validate a policy file
python -m policy_validator validate examples/vuln_sod_violation.yaml

# Check with specific checks only
python -m policy_validator validate policy.yaml --checks conflicts,sod

# Output as JSON
python -m policy_validator validate policy.yaml --format json

# Compare two policies for equivalence
python -m policy_validator compare policy1.yaml policy2.yaml
```

### Web Interface

```bash
cd web
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

### Python API

```python
from policy_validator import PolicyParser, PolicyChecker, RemediationEngine

# Parse policy
parser = PolicyParser()
policy = parser.parse_file("policy.yaml")

# Run verification
checker = PolicyChecker(policy)
result = checker.check_all()

# Generate remediation suggestions
engine = RemediationEngine(policy)
remediations = engine.generate_all_remediations(result.issues)

# Print results
for issue, remediation in zip(result.issues, remediations):
    print(f"{issue.severity}: {issue.message}")
    print(f"  Fix: {remediation.summary}")
    for step in remediation.steps:
        print(f"    - {step.action}: {step.description}")
```

## Policy Format

Policies are defined in YAML or JSON format:

```yaml
policy:
  id: my-policy
  name: "My Access Control Policy"
  version: "1.0"

subjects:
  - id: alice
    name: "Alice"
    type: user
    attributes:
      department: engineering

roles:
  - id: developer
    name: "Developer"
    permissions:
      - id: perm-read-code
        effect: allow
        actions:
          - pattern: "read"
        resources:
          - pattern: "repo:*"

      - id: perm-deny-prod
        effect: deny
        actions:
          - pattern: "*"
        resources:
          - pattern: "repo:production/*"

role_bindings:
  - id: alice-dev
    subject_id: alice
    role_id: developer

role_hierarchy:
  - child_role_id: senior-developer
    parent_role_ids:
      - developer

sod_constraints:
  - id: sod-dev-approver
    name: "Developer/Approver Separation"
    type: role
    exclusive_items:
      - developer
      - approver
    description: "Developers cannot approve their own code"

critical_resources:
  - resource_pattern:
      pattern: "repo:production/*"
    required_actions:
      - "deploy"
    description: "Production deployments require explicit access"
```

## Example Policies

The `examples/` directory contains sample policies:

| File | Description |
|------|-------------|
| `safe_basic_rbac.yaml` | Clean RBAC policy with no issues |
| `vuln_sod_violation.yaml` | Policy with SoD violations |
| `vuln_conflicting_rules.yaml` | Policy with ALLOW/DENY conflicts |
| `vuln_privilege_escalation.yaml` | Policy with escalation paths |
| `aws_iam_s3_access.yaml` | AWS IAM policy for S3 |
| `kubernetes_rbac.yaml` | Kubernetes RBAC for multi-tenant cluster |
| `gcp_iam_bigquery.yaml` | GCP IAM for BigQuery |

## Verification Checks

| Check | Severity | Description |
|-------|----------|-------------|
| Conflicts | HIGH/MEDIUM | Detects ALLOW/DENY rule conflicts |
| SoD Violations | CRITICAL | Finds Separation of Duties violations |
| Privilege Escalation | HIGH | Identifies privilege escalation paths |
| Redundancy | LOW | Finds redundant/shadowed rules |
| Coverage Gaps | INFO/MEDIUM | Detects unprotected resources |

## API Reference

### REST API

**POST /api/validate**

Validate a policy and get results with remediation suggestions.

```bash
# With file upload
curl -X POST -F "policy_file=@policy.yaml" http://localhost:5000/api/validate

# With JSON payload
curl -X POST -H "Content-Type: application/json" \
  -d '{"policy": "...", "format": "yaml"}' \
  http://localhost:5000/api/validate
```

Response:
```json
{
  "policy_id": "my-policy",
  "policy_name": "My Policy",
  "summary": {
    "total_issues": 2,
    "critical": 1,
    "high": 0,
    "medium": 1,
    "low": 0,
    "is_safe": false
  },
  "issues": [
    {
      "type": "Separation of Duties Violation",
      "severity": "CRITICAL",
      "message": "Subject 'alice' violates constraint...",
      "remediation": {
        "summary": "Remove conflicting role binding",
        "steps": [...],
        "yaml_patch": "..."
      }
    }
  ]
}
```

## Architecture

```
policy-validator/
├── src/
│   ├── models.py        # Data models (Policy, Role, Permission, etc.)
│   ├── parser.py        # YAML/JSON policy parser
│   ├── translator.py    # Z3 SMT translation
│   ├── checkers.py      # Verification checks
│   ├── reporter.py      # Output formatting
│   ├── remediation.py   # Auto-fix suggestions
│   └── cli.py           # Command-line interface
├── web/
│   ├── app.py           # Flask web application
│   ├── templates/       # HTML templates
│   └── static/          # CSS/JS assets
├── examples/            # Example policies
└── tests/               # Unit tests
```

## How It Works

1. **Parsing** - Policy files are parsed into a structured Policy object
2. **Translation** - The policy is translated into Z3 SMT constraints
3. **Verification** - Z3 checks for satisfiability of security properties
4. **Reporting** - Issues are formatted with severity and recommendations
5. **Remediation** - YAML patches are generated to fix each issue

## License

MIT License

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.
