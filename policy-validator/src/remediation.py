"""
Policy-as-Code Validator - Auto-Remediation Module

Provides specific, actionable fix suggestions for policy issues.
Generates YAML patches that can be applied to fix problems.
"""

from dataclasses import dataclass, field
from typing import Optional
import yaml

try:
    from .models import Issue, IssueType, IssueSeverity, Policy
except ImportError:
    from models import Issue, IssueType, IssueSeverity, Policy


@dataclass
class RemediationStep:
    """A single remediation step."""
    action: str  # "remove", "add", "modify", "split"
    target_type: str  # "role_binding", "role", "permission", "sod_constraint"
    target_id: str
    description: str
    yaml_patch: Optional[str] = None
    priority: int = 1  # 1 = highest priority


@dataclass
class RemediationPlan:
    """Complete remediation plan for an issue."""
    issue: Issue
    summary: str
    steps: list[RemediationStep] = field(default_factory=list)
    estimated_impact: str = "low"  # low, medium, high
    requires_review: bool = True
    warnings: list[str] = field(default_factory=list)


class RemediationEngine:
    """
    Generates remediation plans for policy issues.

    Analyzes issues and produces specific, actionable fix suggestions
    with YAML patches that can be applied.
    """

    def __init__(self, policy: Policy):
        self.policy = policy

    def generate_remediation(self, issue: Issue) -> RemediationPlan:
        """
        Generate a remediation plan for a specific issue.

        Args:
            issue: The issue to remediate

        Returns:
            RemediationPlan with steps to fix the issue
        """
        if issue.type == IssueType.CONFLICT:
            return self._remediate_conflict(issue)
        elif issue.type == IssueType.SOD_VIOLATION:
            return self._remediate_sod_violation(issue)
        elif issue.type == IssueType.ESCALATION:
            return self._remediate_escalation(issue)
        elif issue.type == IssueType.REDUNDANCY:
            return self._remediate_redundancy(issue)
        elif issue.type == IssueType.GAP:
            return self._remediate_gap(issue)
        else:
            return RemediationPlan(
                issue=issue,
                summary="Manual review required",
                steps=[],
                warnings=["No automatic remediation available for this issue type"]
            )

    def generate_all_remediations(self, issues: list[Issue]) -> list[RemediationPlan]:
        """Generate remediation plans for all issues."""
        return [self.generate_remediation(issue) for issue in issues]

    # =========================================================================
    # Conflict Remediation
    # =========================================================================

    def _remediate_conflict(self, issue: Issue) -> RemediationPlan:
        """Generate remediation for permission conflicts."""
        ce = issue.counterexample or {}
        subject = ce.get("subject", "unknown")
        action = ce.get("action", "unknown")
        resource = ce.get("resource", "unknown")

        plan = RemediationPlan(
            issue=issue,
            summary=f"Resolve ALLOW/DENY conflict for {subject}",
            estimated_impact="medium",
            requires_review=True
        )

        # Option 1: Remove one of the conflicting role bindings
        if "allow_from" in ce and "deny_from" in ce:
            allow_sources = ce.get("allow_from", [])
            deny_sources = ce.get("deny_from", [])

            # Suggest removing the less restrictive binding
            for source in allow_sources:
                role_id = source.split(":")[0] if ":" in source else source

                plan.steps.append(RemediationStep(
                    action="remove",
                    target_type="role_binding",
                    target_id=f"{subject}-{role_id}",
                    description=f"Remove ALLOW role '{role_id}' from subject '{subject}'",
                    yaml_patch=self._generate_remove_binding_patch(subject, role_id),
                    priority=2
                ))

            for source in deny_sources:
                role_id = source.split(":")[0] if ":" in source else source

                plan.steps.append(RemediationStep(
                    action="remove",
                    target_type="role_binding",
                    target_id=f"{subject}-{role_id}",
                    description=f"Remove DENY role '{role_id}' from subject '{subject}'",
                    yaml_patch=self._generate_remove_binding_patch(subject, role_id),
                    priority=2
                ))

        # Option 2: Add priority to resolve conflict
        plan.steps.append(RemediationStep(
            action="modify",
            target_type="permission",
            target_id="conflicting-permissions",
            description="Add explicit priority to conflicting permissions (higher priority wins)",
            yaml_patch=self._generate_priority_patch(action, resource),
            priority=3
        ))

        # Option 3: Create a new role with explicit permissions
        plan.steps.append(RemediationStep(
            action="add",
            target_type="role",
            target_id=f"{subject}-explicit-access",
            description=f"Create explicit role for {subject} with clear permissions",
            yaml_patch=self._generate_explicit_role_patch(subject, action, resource),
            priority=3
        ))

        plan.warnings.append(
            "Review business requirements before removing permissions. "
            "Consider whether ALLOW or DENY should take precedence."
        )

        return plan

    # =========================================================================
    # SoD Violation Remediation
    # =========================================================================

    def _remediate_sod_violation(self, issue: Issue) -> RemediationPlan:
        """Generate remediation for Separation of Duties violations."""
        ce = issue.counterexample or {}
        subject = ce.get("subject", "unknown")
        constraint_id = ce.get("constraint", "unknown")
        held_items = ce.get("held_items", [])
        exclusive_items = ce.get("exclusive_items", [])

        plan = RemediationPlan(
            issue=issue,
            summary=f"Resolve SoD violation for {subject} on constraint '{constraint_id}'",
            estimated_impact="high",
            requires_review=True
        )

        # Primary fix: Remove one of the conflicting roles/permissions
        for item in held_items:
            # Find which bindings give this item
            bindings = self._find_bindings_for_role(subject, item)

            for binding_id in bindings:
                plan.steps.append(RemediationStep(
                    action="remove",
                    target_type="role_binding",
                    target_id=binding_id,
                    description=f"Remove role '{item}' from subject '{subject}' to satisfy SoD constraint",
                    yaml_patch=self._generate_remove_binding_patch(subject, item),
                    priority=1
                ))

        # Alternative: Split the subject into multiple accounts
        plan.steps.append(RemediationStep(
            action="split",
            target_type="subject",
            target_id=subject,
            description=f"Split '{subject}' into separate accounts for each exclusive function",
            yaml_patch=self._generate_split_subject_patch(subject, held_items),
            priority=2
        ))

        # Alternative: Request an exception (with proper approval process)
        plan.steps.append(RemediationStep(
            action="add",
            target_type="exception",
            target_id=f"exception-{subject}-{constraint_id}",
            description=f"Document exception for '{subject}' with compensating controls",
            yaml_patch=self._generate_exception_patch(subject, constraint_id),
            priority=3
        ))

        plan.warnings.append(
            f"SoD violations are critical security issues. "
            f"Subject '{subject}' currently holds: {', '.join(held_items)}. "
            f"At least one must be removed."
        )
        plan.warnings.append(
            "If an exception is required, document compensating controls "
            "(e.g., dual approval, audit logging, time-limited access)."
        )

        return plan

    # =========================================================================
    # Escalation Remediation
    # =========================================================================

    def _remediate_escalation(self, issue: Issue) -> RemediationPlan:
        """Generate remediation for privilege escalation risks."""
        ce = issue.counterexample or {}
        subject = ce.get("subject", "unknown")
        dangerous_action = ce.get("action", "unknown")
        dangerous_resource = ce.get("resource", "unknown")
        via_roles = ce.get("via_roles", [])

        plan = RemediationPlan(
            issue=issue,
            summary=f"Eliminate privilege escalation path for {subject}",
            estimated_impact="high",
            requires_review=True
        )

        # Primary fix: Restrict the dangerous permission
        plan.steps.append(RemediationStep(
            action="modify",
            target_type="permission",
            target_id="dangerous-permission",
            description=f"Restrict '{dangerous_action}' to specific resources instead of wildcard",
            yaml_patch=self._generate_restrict_permission_patch(dangerous_action, dangerous_resource),
            priority=1
        ))

        # Remove the role that grants dangerous access
        for role_id in via_roles:
            plan.steps.append(RemediationStep(
                action="remove",
                target_type="role_binding",
                target_id=f"{subject}-{role_id}",
                description=f"Remove role '{role_id}' which grants escalation capability",
                yaml_patch=self._generate_remove_binding_patch(subject, role_id),
                priority=1
            ))

        # Add explicit deny for dangerous actions
        plan.steps.append(RemediationStep(
            action="add",
            target_type="permission",
            target_id="deny-escalation",
            description=f"Add explicit DENY for '{dangerous_action}' on admin resources",
            yaml_patch=self._generate_deny_permission_patch(dangerous_action),
            priority=2
        ))

        # Break the role hierarchy if applicable
        if "escalation_path" in ce:
            plan.steps.append(RemediationStep(
                action="modify",
                target_type="role_hierarchy",
                target_id="hierarchy",
                description="Remove inheritance from dangerous parent role",
                yaml_patch=self._generate_break_hierarchy_patch(via_roles),
                priority=2
            ))

        plan.warnings.append(
            f"CRITICAL: Subject '{subject}' can potentially escalate to admin privileges. "
            f"Dangerous action: '{dangerous_action}' on '{dangerous_resource}'."
        )
        plan.warnings.append(
            "Review all role assignments and remove wildcard patterns from IAM-related permissions."
        )

        return plan

    # =========================================================================
    # Redundancy Remediation
    # =========================================================================

    def _remediate_redundancy(self, issue: Issue) -> RemediationPlan:
        """Generate remediation for redundant rules."""
        affected = issue.affected_elements or []

        plan = RemediationPlan(
            issue=issue,
            summary="Remove redundant policy elements",
            estimated_impact="low",
            requires_review=False
        )

        if len(affected) >= 2:
            perm_id = affected[0]
            role_id = affected[1] if len(affected) > 1 else "unknown"

            plan.steps.append(RemediationStep(
                action="remove",
                target_type="permission",
                target_id=perm_id,
                description=f"Remove redundant permission '{perm_id}' from role '{role_id}'",
                yaml_patch=self._generate_remove_permission_patch(role_id, perm_id),
                priority=1
            ))

        return plan

    # =========================================================================
    # Gap Remediation
    # =========================================================================

    def _remediate_gap(self, issue: Issue) -> RemediationPlan:
        """Generate remediation for coverage gaps."""
        affected = issue.affected_elements or []

        plan = RemediationPlan(
            issue=issue,
            summary="Address coverage gap",
            estimated_impact="medium",
            requires_review=True
        )

        if "no role" in issue.message.lower():
            # Subject without roles
            subject_id = affected[0] if affected else "unknown"
            plan.steps.append(RemediationStep(
                action="add",
                target_type="role_binding",
                target_id=f"{subject_id}-default",
                description=f"Assign appropriate role to subject '{subject_id}'",
                yaml_patch=self._generate_add_binding_patch(subject_id),
                priority=1
            ))
            plan.warnings.append(
                f"Subject '{subject_id}' has no roles assigned. "
                f"Determine if this is intentional or if a role should be assigned."
            )

        elif "no ALLOW" in issue.message:
            # Action not covered
            action = affected[0] if affected else "unknown"
            plan.steps.append(RemediationStep(
                action="add",
                target_type="permission",
                target_id=f"perm-{action}",
                description=f"Add permission for action '{action}' if needed",
                yaml_patch=self._generate_add_permission_patch(action),
                priority=2
            ))
            plan.warnings.append(
                f"Action '{action}' has no ALLOW rules. "
                f"This may be intentional (deny-by-default) or a gap."
            )

        return plan

    # =========================================================================
    # YAML Patch Generators
    # =========================================================================

    def _generate_remove_binding_patch(self, subject_id: str, role_id: str) -> str:
        """Generate YAML to remove a role binding."""
        return f"""# Remove this role binding:
# role_bindings:
#   - id: {subject_id}-{role_id}  # DELETE THIS
#     subject_id: {subject_id}
#     role_id: {role_id}

# Or use this command:
# yq 'del(.role_bindings[] | select(.subject_id == "{subject_id}" and .role_id == "{role_id}"))' policy.yaml
"""

    def _generate_priority_patch(self, action: str, resource: str) -> str:
        """Generate YAML to add priority to permissions."""
        return f"""# Add priority field to resolve conflicts (higher = evaluated first):
permissions:
  - id: perm-allow-example
    effect: allow
    priority: 100  # Higher priority
    actions:
      - pattern: "{action}"
    resources:
      - pattern: "{resource}"

  - id: perm-deny-example
    effect: deny
    priority: 200  # Even higher - DENY wins
    actions:
      - pattern: "{action}"
    resources:
      - pattern: "{resource}"
"""

    def _generate_explicit_role_patch(self, subject: str, action: str, resource: str) -> str:
        """Generate YAML for explicit role."""
        return f"""# Create a new explicit role for {subject}:
roles:
  - id: {subject}-explicit
    name: "Explicit Access for {subject}"
    description: "Clear, non-conflicting permissions"
    permissions:
      - id: perm-{subject}-access
        effect: allow  # or deny - choose one
        actions:
          - pattern: "{action}"
        resources:
          - pattern: "{resource}"

role_bindings:
  - id: {subject}-explicit-binding
    subject_id: {subject}
    role_id: {subject}-explicit
"""

    def _generate_split_subject_patch(self, subject: str, roles: list) -> str:
        """Generate YAML to split subject into multiple accounts."""
        patches = [f"# Split '{subject}' into separate accounts:\nsubjects:"]
        for i, role in enumerate(roles, 1):
            patches.append(f"""  - id: {subject}-{role.replace('-', '_')}
    name: "{subject} ({role} function)"
    type: user
    attributes:
      original_user: {subject}
      function: {role}""")

        patches.append("\nrole_bindings:")
        for role in roles:
            patches.append(f"""  - id: {subject}-{role.replace('-', '_')}-binding
    subject_id: {subject}-{role.replace('-', '_')}
    role_id: {role}""")

        return "\n".join(patches)

    def _generate_exception_patch(self, subject: str, constraint_id: str) -> str:
        """Generate YAML for SoD exception."""
        return f"""# Document SoD exception (add to policy metadata):
policy:
  metadata:
    sod_exceptions:
      - subject: {subject}
        constraint: {constraint_id}
        approved_by: "<APPROVER_NAME>"
        approved_date: "<DATE>"
        expiration: "<EXPIRATION_DATE>"
        compensating_controls:
          - "Dual approval required for sensitive operations"
          - "Enhanced audit logging enabled"
          - "Quarterly access review required"
        justification: "<BUSINESS_JUSTIFICATION>"
"""

    def _generate_restrict_permission_patch(self, action: str, resource: str) -> str:
        """Generate YAML to restrict wildcard permissions."""
        return f"""# Replace wildcard with specific resources:
# BEFORE (dangerous):
#   - pattern: "{action}"
#   resources:
#     - pattern: "*"  # Too broad!

# AFTER (restricted):
permissions:
  - id: perm-restricted
    effect: allow
    actions:
      - pattern: "{action}"
    resources:
      - pattern: "safe:resource:1"  # Specific resource
      - pattern: "safe:resource:2"  # Specific resource
      # Do NOT include: iam:*, admin:*, etc.
"""

    def _generate_deny_permission_patch(self, action: str) -> str:
        """Generate YAML for explicit deny permission."""
        return f"""# Add explicit deny for dangerous actions:
roles:
  - id: deny-escalation
    name: "Deny Escalation Actions"
    permissions:
      - id: perm-deny-iam
        effect: deny
        priority: 1000  # High priority - always evaluated
        actions:
          - pattern: "{action}"
          - pattern: "iam:*"
          - pattern: "*:setIamPolicy"
        resources:
          - pattern: "iam:role:admin*"
          - pattern: "iam:role:*-admin"
          - pattern: "*:admin:*"
"""

    def _generate_break_hierarchy_patch(self, roles: list) -> str:
        """Generate YAML to break role hierarchy."""
        return f"""# Remove dangerous role inheritance:
# BEFORE:
# role_hierarchy:
#   - child_role_id: power-user
#     parent_role_ids:
#       - role-manager  # REMOVE - grants escalation path

# AFTER:
role_hierarchy:
  - child_role_id: power-user
    parent_role_ids:
      - viewer  # Keep safe inheritance only
      # Removed: role-manager, admin, etc.
"""

    def _generate_remove_permission_patch(self, role_id: str, perm_id: str) -> str:
        """Generate YAML to remove redundant permission."""
        return f"""# Remove redundant permission from role:
# In role '{role_id}', delete permission '{perm_id}'

# Use this command:
# yq 'del(.roles[] | select(.id == "{role_id}") | .permissions[] | select(.id == "{perm_id}"))' policy.yaml
"""

    def _generate_add_binding_patch(self, subject_id: str) -> str:
        """Generate YAML to add role binding."""
        return f"""# Add role binding for orphaned subject:
role_bindings:
  - id: {subject_id}-default-binding
    subject_id: {subject_id}
    role_id: viewer  # Or appropriate role
    # scope: namespace:default  # Optional: limit scope
"""

    def _generate_add_permission_patch(self, action: str) -> str:
        """Generate YAML to add permission for uncovered action."""
        return f"""# Add permission for action '{action}' if needed:
roles:
  - id: role-with-{action.replace(':', '-')}
    name: "Role with {action} access"
    permissions:
      - id: perm-{action.replace(':', '-')}
        effect: allow
        actions:
          - pattern: "{action}"
        resources:
          - pattern: "specific:resource:*"  # Be specific!
"""

    def _find_bindings_for_role(self, subject_id: str, role_id: str) -> list[str]:
        """Find binding IDs that give a subject a specific role."""
        bindings = []
        for binding in self.policy.role_bindings:
            if binding.subject_id == subject_id and binding.role_id == role_id:
                bindings.append(binding.id)
        return bindings if bindings else [f"{subject_id}-{role_id}"]


# =============================================================================
# Convenience Functions
# =============================================================================

def generate_remediation_report(policy: Policy, issues: list[Issue]) -> str:
    """
    Generate a complete remediation report for all issues.

    Args:
        policy: The policy being analyzed
        issues: List of issues found

    Returns:
        Formatted remediation report string
    """
    engine = RemediationEngine(policy)
    plans = engine.generate_all_remediations(issues)

    lines = [
        "=" * 70,
        "REMEDIATION REPORT",
        "=" * 70,
        f"Policy: {policy.id}",
        f"Issues: {len(issues)}",
        "",
    ]

    # Group by severity
    critical = [p for p in plans if p.issue.severity == IssueSeverity.CRITICAL]
    high = [p for p in plans if p.issue.severity == IssueSeverity.HIGH]
    other = [p for p in plans if p.issue.severity not in [IssueSeverity.CRITICAL, IssueSeverity.HIGH]]

    if critical:
        lines.append("-" * 70)
        lines.append("CRITICAL ISSUES (Fix Immediately)")
        lines.append("-" * 70)
        for plan in critical:
            lines.extend(_format_plan(plan))

    if high:
        lines.append("-" * 70)
        lines.append("HIGH SEVERITY ISSUES")
        lines.append("-" * 70)
        for plan in high:
            lines.extend(_format_plan(plan))

    if other:
        lines.append("-" * 70)
        lines.append("OTHER ISSUES")
        lines.append("-" * 70)
        for plan in other:
            lines.extend(_format_plan(plan))

    return "\n".join(lines)


def _format_plan(plan: RemediationPlan) -> list[str]:
    """Format a single remediation plan."""
    lines = [
        "",
        f"Issue: {plan.issue.message}",
        f"Summary: {plan.summary}",
        f"Impact: {plan.estimated_impact}",
        "",
    ]

    if plan.warnings:
        lines.append("Warnings:")
        for warning in plan.warnings:
            lines.append(f"  ! {warning}")
        lines.append("")

    lines.append("Remediation Steps:")
    for i, step in enumerate(plan.steps, 1):
        lines.append(f"  {i}. [{step.action.upper()}] {step.description}")
        if step.yaml_patch:
            # Show first few lines of patch
            patch_lines = step.yaml_patch.strip().split("\n")[:5]
            for pl in patch_lines:
                lines.append(f"       {pl}")
            if len(step.yaml_patch.strip().split("\n")) > 5:
                lines.append("       ...")

    lines.append("")
    return lines
