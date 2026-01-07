"""
Policy-as-Code Validator - Command Line Interface

Provides a comprehensive CLI for validating access control policies.

Usage:
    # Validate a single policy
    python -m policy_validator validate policy.yaml

    # Compare two policies
    python -m policy_validator compare policy1.yaml policy2.yaml

    # Validate with specific checks only
    python -m policy_validator validate policy.yaml --checks conflicts,sod

    # Output as JSON
    python -m policy_validator validate policy.yaml --format json
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

try:
    from .checkers import PolicyChecker, check_policy_equivalence
    from .models import VerificationResult
    from .parser import PolicyParser, PolicyParseError
    from .reporter import OutputFormat, Reporter, print_result
except ImportError:
    from checkers import PolicyChecker, check_policy_equivalence
    from models import VerificationResult
    from parser import PolicyParser, PolicyParseError
    from reporter import OutputFormat, Reporter, print_result


def create_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser."""
    parser = argparse.ArgumentParser(
        prog="policy-validator",
        description="Formal verification tool for access control policies using Z3 SMT solver",
        epilog="Examples:\n"
               "  %(prog)s validate policy.yaml\n"
               "  %(prog)s validate policy.yaml --format json\n"
               "  %(prog)s compare policy1.yaml policy2.yaml\n"
               "  %(prog)s validate policy.yaml --checks conflicts,sod",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress non-essential output"
    )

    # Subcommands
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Validate command
    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate a policy file",
        description="Run verification checks on a policy file"
    )
    validate_parser.add_argument(
        "policy_file",
        type=Path,
        help="Path to policy file (YAML or JSON)"
    )
    validate_parser.add_argument(
        "-f", "--format",
        choices=["text", "json", "markdown", "summary"],
        default="text",
        help="Output format (default: text)"
    )
    validate_parser.add_argument(
        "-o", "--output",
        type=Path,
        help="Write output to file instead of stdout"
    )
    validate_parser.add_argument(
        "--checks",
        type=str,
        help="Comma-separated list of checks to run: "
             "conflicts,escalation,redundancy,gaps,sod (default: all)"
    )
    validate_parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output"
    )
    validate_parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors"
    )
    validate_parser.add_argument(
        "--no-expand-wildcards",
        action="store_true",
        help="Don't expand wildcard patterns (faster but less precise)"
    )

    # Compare command
    compare_parser = subparsers.add_parser(
        "compare",
        help="Compare two policies for equivalence",
        description="Check if two policies produce the same access decisions"
    )
    compare_parser.add_argument(
        "policy1",
        type=Path,
        help="First policy file"
    )
    compare_parser.add_argument(
        "policy2",
        type=Path,
        help="Second policy file"
    )
    compare_parser.add_argument(
        "-f", "--format",
        choices=["text", "json", "markdown"],
        default="text",
        help="Output format"
    )
    compare_parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output"
    )

    # Parse command (just parse and validate syntax)
    parse_parser = subparsers.add_parser(
        "parse",
        help="Parse and validate policy syntax",
        description="Parse a policy file without running verification checks"
    )
    parse_parser.add_argument(
        "policy_file",
        type=Path,
        help="Path to policy file"
    )
    parse_parser.add_argument(
        "--strict",
        action="store_true",
        help="Enable strict mode (warn on unknown fields)"
    )

    # Info command
    info_parser = subparsers.add_parser(
        "info",
        help="Show policy information",
        description="Display summary information about a policy"
    )
    info_parser.add_argument(
        "policy_file",
        type=Path,
        help="Path to policy file"
    )

    return parser


def cmd_validate(args: argparse.Namespace) -> int:
    """Execute validate command."""
    # Parse policy
    try:
        parser = PolicyParser(strict=args.strict)
        policy = parser.parse_file(args.policy_file)
    except PolicyParseError as e:
        print(f"Error parsing policy: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"Error: File not found: {args.policy_file}", file=sys.stderr)
        return 1

    # Create checker
    expand_wildcards = not args.no_expand_wildcards
    checker = PolicyChecker(policy, expand_wildcards=expand_wildcards)

    # Run selected checks
    if args.checks:
        check_names = [c.strip().lower() for c in args.checks.split(",")]
        result = VerificationResult(policy_id=policy.id)

        check_map = {
            "conflicts": checker.check_conflicts,
            "escalation": checker.check_privilege_escalation,
            "redundancy": checker.check_redundancy,
            "gaps": checker.check_coverage_gaps,
            "sod": checker.check_sod_violations,
        }

        for name in check_names:
            if name in check_map:
                check_result = check_map[name]()
                result.issues.extend(check_result.issues)
            else:
                print(f"Warning: Unknown check '{name}'", file=sys.stderr)
    else:
        # Run all checks
        result = checker.check_all()

    # Format and output
    output_format = OutputFormat(args.format)
    use_colors = not args.no_color and not args.output
    reporter = Reporter(output_format=output_format, use_colors=use_colors)
    report = reporter.report(result)

    if args.output:
        with open(args.output, "w") as f:
            f.write(report)
        if not args.quiet:
            print(f"Report written to: {args.output}")
    else:
        print(report)

    # Return code based on findings
    if args.strict and result.issues:
        return 2
    if result.has_critical_issues():
        return 2
    if result.has_high_issues():
        return 1
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    """Execute compare command."""
    parser = PolicyParser()

    try:
        policy1 = parser.parse_file(args.policy1)
        policy2 = parser.parse_file(args.policy2)
    except PolicyParseError as e:
        print(f"Error parsing policy: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f"Error: File not found: {e}", file=sys.stderr)
        return 1

    # Compare policies
    check_result = check_policy_equivalence(policy1, policy2)

    # Convert to VerificationResult for reporting
    result = VerificationResult(
        policy_id=f"{policy1.id} vs {policy2.id}"
    )
    result.issues = check_result.issues

    # Output
    output_format = OutputFormat(args.format)
    use_colors = not args.no_color
    reporter = Reporter(output_format=output_format, use_colors=use_colors)

    # Add header for comparison
    if args.format == "text":
        print("=" * 70)
        print("POLICY COMPARISON REPORT")
        print("=" * 70)
        print(f"Policy 1: {args.policy1} ({policy1.id})")
        print(f"Policy 2: {args.policy2} ({policy2.id})")
        print()

    report = reporter.report(result)
    print(report)

    if check_result.passed:
        print("\nRESULT: Policies are semantically equivalent")
        return 0
    else:
        print(f"\nRESULT: Policies differ in {len(check_result.issues)} access decisions")
        return 1


def cmd_parse(args: argparse.Namespace) -> int:
    """Execute parse command (syntax validation only)."""
    try:
        parser = PolicyParser(strict=args.strict)
        policy = parser.parse_file(args.policy_file)

        print(f"Successfully parsed: {args.policy_file}")
        print(f"  Policy ID: {policy.id}")
        print(f"  Name: {policy.name}")
        print(f"  Subjects: {len(policy.subjects)}")
        print(f"  Roles: {len(policy.roles)}")
        print(f"  Bindings: {len(policy.role_bindings)}")

        # Run basic validation
        validation_errors = policy.validate()
        if validation_errors:
            print("\nValidation warnings:")
            for error in validation_errors:
                print(f"  - {error}")
            return 1

        print("\nPolicy is valid.")
        return 0

    except PolicyParseError as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"Error: File not found: {args.policy_file}", file=sys.stderr)
        return 1


def cmd_info(args: argparse.Namespace) -> int:
    """Execute info command."""
    try:
        parser = PolicyParser()
        policy = parser.parse_file(args.policy_file)

        print("=" * 50)
        print("POLICY INFORMATION")
        print("=" * 50)
        print(f"ID:          {policy.id}")
        print(f"Name:        {policy.name}")
        print(f"Version:     {policy.version}")
        print()

        print("SUBJECTS:")
        for subj in policy.subjects:
            print(f"  - {subj.id} ({subj.type}): {subj.name}")
        print()

        print("ROLES:")
        for role in policy.roles:
            print(f"  - {role.id}: {role.name}")
            print(f"    Permissions: {len(role.permissions)}")
            for perm in role.permissions:
                effect = "+" if perm.effect.value == "allow" else "-"
                actions = ", ".join(a.pattern for a in perm.actions)
                resources = ", ".join(r.pattern for r in perm.resources)
                print(f"      [{effect}] {actions} on {resources}")
        print()

        print("ROLE BINDINGS:")
        for binding in policy.role_bindings:
            print(f"  - {binding.subject_id} -> {binding.role_id}")
        print()

        if policy.role_hierarchy:
            print("ROLE HIERARCHY:")
            for hier in policy.role_hierarchy:
                parents = ", ".join(hier.parent_role_ids)
                print(f"  - {hier.child_role_id} inherits from: {parents}")
            print()

        if policy.sod_constraints:
            print("SEPARATION OF DUTIES CONSTRAINTS:")
            for sod in policy.sod_constraints:
                items = ", ".join(sod.exclusive_items)
                print(f"  - {sod.id} ({sod.type}): {items}")
            print()

        if policy.critical_resources:
            print("CRITICAL RESOURCES:")
            for crit in policy.critical_resources:
                print(f"  - {crit.resource_pattern.pattern}: {crit.description}")
            print()

        return 0

    except PolicyParseError as e:
        print(f"Parse error: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"Error: File not found: {args.policy_file}", file=sys.stderr)
        return 1


def main(args: Optional[list[str]] = None) -> int:
    """
    Main entry point for CLI.

    Args:
        args: Command line arguments (defaults to sys.argv)

    Returns:
        Exit code (0 = success, 1 = warning/error, 2 = critical)
    """
    parser = create_parser()
    parsed_args = parser.parse_args(args)

    if parsed_args.command is None:
        parser.print_help()
        return 0

    # Dispatch to command handler
    command_handlers = {
        "validate": cmd_validate,
        "compare": cmd_compare,
        "parse": cmd_parse,
        "info": cmd_info,
    }

    handler = command_handlers.get(parsed_args.command)
    if handler:
        return handler(parsed_args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
