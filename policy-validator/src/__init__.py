"""
Policy-as-Code Validator

A formal verification tool for access control policies using Z3 SMT solver.

Features:
- YAML/JSON policy parsing
- Z3 SMT-based verification
- Conflict detection
- Privilege escalation detection
- Redundancy analysis
- Coverage gap analysis
- Separation of Duties (SoD) checking
- Policy equivalence checking

Usage:
    from policy_validator import PolicyParser, PolicyChecker

    # Parse policy
    parser = PolicyParser()
    policy = parser.parse_file("policy.yaml")

    # Verify
    checker = PolicyChecker(policy)
    result = checker.check_all()

    # Report
    for issue in result.issues:
        print(f"{issue.severity}: {issue.message}")
"""

__version__ = "1.0.0"
__author__ = "Policy Validator Team"

# Public API
from .models import (
    Policy,
    Subject,
    Role,
    Permission,
    RoleBinding,
    RoleHierarchy,
    SoDConstraint,
    Condition,
    CriticalResource,
    ResourcePattern,
    ActionPattern,
    Effect,
    MatchType,
    Issue,
    IssueSeverity,
    IssueType,
    VerificationResult,
)

from .parser import (
    PolicyParser,
    PolicyParseError,
)

from .translator import (
    PolicyTranslator,
    Z3PolicyModel,
    translate_policy,
    extract_counterexample,
)

from .checkers import (
    PolicyChecker,
    CheckResult,
    check_policy_equivalence,
    verify_policy,
    quick_check,
)

from .reporter import (
    Reporter,
    OutputFormat,
    print_result,
    to_json,
    to_markdown,
)

from .remediation import (
    RemediationEngine,
    RemediationPlan,
    RemediationStep,
    generate_remediation_report,
)

# CLI entry point
from .cli import main as cli_main

__all__ = [
    # Version
    "__version__",

    # Models
    "Policy",
    "Subject",
    "Role",
    "Permission",
    "RoleBinding",
    "RoleHierarchy",
    "SoDConstraint",
    "Condition",
    "CriticalResource",
    "ResourcePattern",
    "ActionPattern",
    "Effect",
    "MatchType",
    "Issue",
    "IssueSeverity",
    "IssueType",
    "VerificationResult",

    # Parser
    "PolicyParser",
    "PolicyParseError",

    # Translator
    "PolicyTranslator",
    "Z3PolicyModel",
    "translate_policy",
    "extract_counterexample",

    # Checkers
    "PolicyChecker",
    "CheckResult",
    "check_policy_equivalence",
    "verify_policy",
    "quick_check",

    # Reporter
    "Reporter",
    "OutputFormat",
    "print_result",
    "to_json",
    "to_markdown",

    # Remediation
    "RemediationEngine",
    "RemediationPlan",
    "RemediationStep",
    "generate_remediation_report",

    # CLI
    "cli_main",
]
