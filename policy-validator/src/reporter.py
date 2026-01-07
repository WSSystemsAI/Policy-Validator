"""
Policy-as-Code Validator - Output Reporter

Formats verification results into human-readable and machine-readable formats.
Supports text, JSON, and markdown output.
"""

import json
from dataclasses import asdict
from datetime import datetime
from enum import Enum
from typing import Optional, TextIO
import sys

try:
    from .models import Issue, IssueSeverity, IssueType, VerificationResult
except ImportError:
    from models import Issue, IssueSeverity, IssueType, VerificationResult


class OutputFormat(Enum):
    """Supported output formats."""
    TEXT = "text"
    JSON = "json"
    MARKDOWN = "markdown"
    SUMMARY = "summary"


class Reporter:
    """
    Formats and outputs verification results.

    Supports multiple output formats:
    - TEXT: Colored terminal output (default)
    - JSON: Machine-readable JSON
    - MARKDOWN: Formatted markdown for reports
    - SUMMARY: Brief summary only
    """

    # ANSI color codes for terminal output
    COLORS = {
        "CRITICAL": "\033[91m",  # Red
        "HIGH": "\033[93m",      # Yellow
        "MEDIUM": "\033[94m",    # Blue
        "LOW": "\033[90m",       # Gray
        "INFO": "\033[90m",      # Gray
        "RESET": "\033[0m",
        "BOLD": "\033[1m",
        "GREEN": "\033[92m",
    }

    SEVERITY_ICONS = {
        IssueSeverity.CRITICAL: "[!!]",
        IssueSeverity.HIGH: "[!] ",
        IssueSeverity.MEDIUM: "[*] ",
        IssueSeverity.LOW: "[-] ",
        IssueSeverity.INFO: "[i] ",
    }

    def __init__(
        self,
        output_format: OutputFormat = OutputFormat.TEXT,
        use_colors: bool = True,
        output_stream: TextIO = None
    ):
        """
        Initialize reporter.

        Args:
            output_format: Format for output
            use_colors: Whether to use ANSI colors (for TEXT format)
            output_stream: Where to write output (defaults to stdout)
        """
        self.format = output_format
        self.use_colors = use_colors and output_format == OutputFormat.TEXT
        self.output = output_stream or sys.stdout

    def report(self, result: VerificationResult) -> str:
        """
        Generate report from verification result.

        Args:
            result: The verification result to report

        Returns:
            Formatted report string
        """
        if self.format == OutputFormat.JSON:
            return self._report_json(result)
        elif self.format == OutputFormat.MARKDOWN:
            return self._report_markdown(result)
        elif self.format == OutputFormat.SUMMARY:
            return self._report_summary(result)
        else:
            return self._report_text(result)

    def print_report(self, result: VerificationResult) -> None:
        """Generate and print report to output stream."""
        report = self.report(result)
        print(report, file=self.output)

    # =========================================================================
    # Text Format
    # =========================================================================

    def _report_text(self, result: VerificationResult) -> str:
        """Generate text format report."""
        lines = []

        # Header
        lines.append(self._colorize("=" * 70, "BOLD"))
        lines.append(self._colorize("POLICY VERIFICATION REPORT", "BOLD"))
        lines.append(self._colorize("=" * 70, "BOLD"))
        lines.append("")
        lines.append(f"Policy ID: {result.policy_id}")
        lines.append(f"Verified at: {datetime.now().isoformat()}")
        lines.append("")

        # Summary
        total = len(result.issues)
        by_severity = result.count_by_severity()

        if total == 0:
            lines.append(self._colorize("RESULT: PASSED - No issues found", "GREEN"))
        else:
            lines.append(f"RESULT: {total} issues found")
            for sev, count in sorted(by_severity.items(), key=lambda x: x[0].value):
                if count > 0:
                    color = sev.name
                    lines.append(f"  {self._colorize(f'{sev.name}: {count}', color)}")

        lines.append("")
        lines.append("-" * 70)

        # Issues by severity (critical first)
        if result.issues:
            lines.append("")
            lines.append(self._colorize("ISSUES:", "BOLD"))
            lines.append("")

            sorted_issues = sorted(
                result.issues,
                key=lambda i: (i.severity.value, i.type.value)
            )

            for issue in sorted_issues:
                lines.extend(self._format_issue_text(issue))
                lines.append("")

        # Footer
        lines.append("-" * 70)
        if result.has_critical_issues():
            lines.append(self._colorize(
                "ACTION REQUIRED: Critical security issues detected!",
                "CRITICAL"
            ))
        elif result.has_high_issues():
            lines.append(self._colorize(
                "WARNING: High-severity issues should be addressed.",
                "HIGH"
            ))
        else:
            lines.append(self._colorize("Policy verification complete.", "GREEN"))

        return "\n".join(lines)

    def _format_issue_text(self, issue: Issue) -> list[str]:
        """Format a single issue for text output."""
        lines = []
        icon = self.SEVERITY_ICONS.get(issue.severity, "[?] ")
        color = issue.severity.name

        # Header line
        header = f"{icon}{issue.severity.name} - {issue.type.value}"
        lines.append(self._colorize(header, color))

        # Message
        lines.append(f"    Message: {issue.message}")

        # Affected elements
        if issue.affected_elements:
            elements = ", ".join(issue.affected_elements[:5])
            if len(issue.affected_elements) > 5:
                elements += f" (+{len(issue.affected_elements) - 5} more)"
            lines.append(f"    Affected: {elements}")

        # Recommendation
        if issue.recommendation:
            lines.append(f"    Fix: {issue.recommendation}")

        # Counterexample (if present)
        if issue.counterexample:
            lines.append("    Counterexample:")
            for key, value in issue.counterexample.items():
                if key != "type":
                    lines.append(f"      - {key}: {value}")

        return lines

    def _colorize(self, text: str, color: str) -> str:
        """Apply ANSI color code to text."""
        if not self.use_colors:
            return text
        color_code = self.COLORS.get(color, "")
        reset = self.COLORS["RESET"]
        return f"{color_code}{text}{reset}"

    # =========================================================================
    # JSON Format
    # =========================================================================

    def _report_json(self, result: VerificationResult) -> str:
        """Generate JSON format report."""
        data = {
            "policy_id": result.policy_id,
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_issues": len(result.issues),
                "by_severity": {
                    k.name: v for k, v in result.count_by_severity().items()
                },
                "by_type": {
                    k.name: v for k, v in result.count_by_type().items()
                },
                "has_critical": result.has_critical_issues(),
                "has_high": result.has_high_issues(),
            },
            "issues": [
                {
                    "type": issue.type.value,
                    "severity": issue.severity.name,
                    "message": issue.message,
                    "affected_elements": issue.affected_elements,
                    "recommendation": issue.recommendation,
                    "counterexample": issue.counterexample,
                }
                for issue in result.issues
            ],
        }

        return json.dumps(data, indent=2)

    # =========================================================================
    # Markdown Format
    # =========================================================================

    def _report_markdown(self, result: VerificationResult) -> str:
        """Generate markdown format report."""
        lines = []

        # Header
        lines.append("# Policy Verification Report")
        lines.append("")
        lines.append(f"**Policy ID:** `{result.policy_id}`")
        lines.append(f"**Verified:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # Summary
        lines.append("## Summary")
        lines.append("")

        total = len(result.issues)
        if total == 0:
            lines.append("> **PASSED** - No issues found")
        else:
            lines.append(f"**Total Issues:** {total}")
            lines.append("")
            lines.append("| Severity | Count |")
            lines.append("|----------|-------|")
            for sev, count in sorted(
                result.count_by_severity().items(),
                key=lambda x: x[0].value
            ):
                if count > 0:
                    lines.append(f"| {sev.name} | {count} |")

        lines.append("")

        # Issues
        if result.issues:
            lines.append("## Issues")
            lines.append("")

            # Group by severity
            for severity in IssueSeverity:
                sev_issues = [i for i in result.issues if i.severity == severity]
                if sev_issues:
                    lines.append(f"### {severity.name} ({len(sev_issues)})")
                    lines.append("")

                    for issue in sev_issues:
                        lines.extend(self._format_issue_markdown(issue))
                        lines.append("")

        # Recommendations
        lines.append("## Recommendations")
        lines.append("")

        if result.has_critical_issues():
            lines.append(
                "**IMMEDIATE ACTION REQUIRED:** "
                "Critical security issues must be resolved before deployment."
            )
        elif result.has_high_issues():
            lines.append(
                "**WARNING:** High-severity issues should be addressed promptly."
            )
        else:
            lines.append("Policy verification complete. No critical issues found.")

        return "\n".join(lines)

    def _format_issue_markdown(self, issue: Issue) -> list[str]:
        """Format a single issue for markdown output."""
        lines = []

        # Severity badge
        badge_color = {
            IssueSeverity.CRITICAL: "red",
            IssueSeverity.HIGH: "orange",
            IssueSeverity.MEDIUM: "yellow",
            IssueSeverity.LOW: "blue",
            IssueSeverity.INFO: "gray",
        }

        lines.append(f"#### {issue.type.value}")
        lines.append("")
        lines.append(f"**{issue.message}**")
        lines.append("")

        if issue.affected_elements:
            lines.append("**Affected Elements:**")
            for elem in issue.affected_elements[:10]:
                lines.append(f"- `{elem}`")
            lines.append("")

        if issue.recommendation:
            lines.append(f"**Recommendation:** {issue.recommendation}")
            lines.append("")

        if issue.counterexample:
            lines.append("**Counterexample:**")
            lines.append("```json")
            lines.append(json.dumps(issue.counterexample, indent=2))
            lines.append("```")

        return lines

    # =========================================================================
    # Summary Format
    # =========================================================================

    def _report_summary(self, result: VerificationResult) -> str:
        """Generate brief summary."""
        total = len(result.issues)
        by_sev = result.count_by_severity()

        if total == 0:
            return f"PASSED: Policy '{result.policy_id}' has no issues."

        parts = []
        for sev in [IssueSeverity.CRITICAL, IssueSeverity.HIGH,
                    IssueSeverity.MEDIUM, IssueSeverity.LOW]:
            if by_sev.get(sev, 0) > 0:
                parts.append(f"{by_sev[sev]} {sev.name}")

        summary = ", ".join(parts)
        return f"ISSUES: Policy '{result.policy_id}' - {summary}"


# =============================================================================
# Convenience Functions
# =============================================================================

def print_result(
    result: VerificationResult,
    format: str = "text",
    use_colors: bool = True
) -> None:
    """
    Print verification result to stdout.

    Args:
        result: Verification result to print
        format: Output format (text, json, markdown, summary)
        use_colors: Whether to use terminal colors
    """
    output_format = OutputFormat(format.lower())
    reporter = Reporter(output_format=output_format, use_colors=use_colors)
    reporter.print_report(result)


def to_json(result: VerificationResult) -> str:
    """Convert result to JSON string."""
    reporter = Reporter(output_format=OutputFormat.JSON)
    return reporter.report(result)


def to_markdown(result: VerificationResult) -> str:
    """Convert result to Markdown string."""
    reporter = Reporter(output_format=OutputFormat.MARKDOWN)
    return reporter.report(result)


def format_counterexample(counterexample: Optional[dict]) -> str:
    """
    Format a counterexample for display.

    Args:
        counterexample: Counterexample dict from an issue

    Returns:
        Formatted string representation
    """
    if not counterexample:
        return "No counterexample available"

    lines = ["Counterexample:"]

    ce_type = counterexample.get("type", "unknown")
    lines.append(f"  Type: {ce_type}")

    if ce_type == "conflict":
        lines.append(f"  Subject: {counterexample.get('subject')}")
        lines.append(f"  Action: {counterexample.get('action')}")
        lines.append(f"  Resource: {counterexample.get('resource')}")
        lines.append(f"  Conflicting roles: {counterexample.get('roles', [])}")

    elif ce_type == "escalation":
        lines.append(f"  Subject: {counterexample.get('subject')}")
        lines.append(f"  Dangerous action: {counterexample.get('action')}")
        lines.append(f"  Target resource: {counterexample.get('resource')}")
        path = counterexample.get('escalation_path', [])
        if path:
            lines.append("  Escalation path:")
            for step in path:
                lines.append(f"    - {step}")

    elif ce_type == "sod_violation":
        lines.append(f"  Constraint: {counterexample.get('constraint')}")
        lines.append(f"  Subject: {counterexample.get('subject')}")
        lines.append(f"  Exclusive items: {counterexample.get('exclusive_items', [])}")
        lines.append(f"  Held items: {counterexample.get('held_items', [])}")

    else:
        for key, value in counterexample.items():
            if key != "type":
                lines.append(f"  {key}: {value}")

    return "\n".join(lines)
