"""
Policy-as-Code Validator - Verification Checkers

Implements formal verification checks using Z3 SMT solver:
1. Conflict Detection - Find ALLOW/DENY conflicts on same action/resource
2. Privilege Escalation - Find paths where low-privilege users gain elevated access
3. Redundancy Detection - Find rules that have no effect
4. Gap Analysis - Find uncovered action/resource combinations
5. SoD Violation - Find separation of duties constraint violations
6. Policy Equivalence - Compare two policies for semantic equivalence
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

from z3 import (
    And,
    Bool,
    Implies,
    Not,
    Or,
    Solver,
    is_true,
    sat,
    unsat,
)

try:
    from .models import (
        Effect,
        Issue,
        IssueSeverity,
        IssueType,
        Policy,
        SoDConstraint,
        VerificationResult,
    )
    from .translator import PolicyTranslator, Z3PolicyModel, extract_counterexample
except ImportError:
    from models import (
        Effect,
        Issue,
        IssueSeverity,
        IssueType,
        Policy,
        SoDConstraint,
        VerificationResult,
    )
    from translator import PolicyTranslator, Z3PolicyModel, extract_counterexample

logger = logging.getLogger(__name__)


@dataclass
class CheckResult:
    """Result of a single verification check."""
    check_name: str
    passed: bool
    issues: list[Issue] = field(default_factory=list)
    details: dict = field(default_factory=dict)


class PolicyChecker:
    """
    Main verification engine that performs all security checks on policies.

    Usage:
        checker = PolicyChecker(policy)
        result = checker.check_all()

        # Or individual checks:
        conflicts = checker.check_conflicts()
        escalation = checker.check_privilege_escalation()
    """

    def __init__(self, policy: Policy, expand_wildcards: bool = True):
        """
        Initialize checker with a policy.

        Args:
            policy: The policy to verify
            expand_wildcards: Whether to expand wildcard patterns in translation
        """
        self.policy = policy
        self.translator = PolicyTranslator(expand_wildcards=expand_wildcards)
        self.z3_model: Optional[Z3PolicyModel] = None

    def _ensure_translated(self) -> Z3PolicyModel:
        """Ensure policy is translated to Z3 (lazy translation)."""
        if self.z3_model is None:
            self.z3_model = self.translator.translate(self.policy)
        return self.z3_model

    def check_all(self) -> VerificationResult:
        """
        Run all verification checks on the policy.

        Returns:
            VerificationResult containing all found issues
        """
        result = VerificationResult(policy_id=self.policy.id)

        # Run all checks
        checks = [
            self.check_conflicts(),
            self.check_privilege_escalation(),
            self.check_redundancy(),
            self.check_coverage_gaps(),
            self.check_sod_violations(),
        ]

        # Aggregate issues
        for check in checks:
            result.issues.extend(check.issues)

        return result

    # =========================================================================
    # Check 1: Conflict Detection
    # =========================================================================

    def check_conflicts(self) -> CheckResult:
        """
        Check for conflicting permissions (ALLOW and DENY on same action/resource).

        A conflict exists when the same subject has both ALLOW and DENY rules
        for the same action on the same resource. This creates ambiguity about
        whether access should be granted.

        This uses direct policy analysis rather than Z3 to avoid false positives.

        Returns:
            CheckResult with any found conflicts
        """
        result = CheckResult(check_name="conflict_detection", passed=True)
        conflicts_found = []

        # For each subject, find their effective permissions and check for conflicts
        for subject in self.policy.subjects:
            subj_id = subject.id

            # Get all roles this subject has (including inherited)
            effective_roles = set()
            for binding in self.policy.role_bindings:
                if binding.subject_id == subj_id:
                    effective_roles.add(binding.role_id)
                    # Add inherited roles
                    effective_roles.update(
                        self.policy.get_effective_roles(binding.role_id)
                    )

            # Collect all ALLOW and DENY rules for this subject
            # Key: (action_pattern, resource_pattern), Value: list of (effect, role_id, perm_id)
            allow_rules: dict[tuple[str, str], list[tuple[str, str]]] = {}
            deny_rules: dict[tuple[str, str], list[tuple[str, str]]] = {}

            for role_id in effective_roles:
                role = self.policy.get_role(role_id)
                if not role:
                    continue

                for perm in role.permissions:
                    for action_pat in perm.actions:
                        for res_pat in perm.resources:
                            key = (action_pat.pattern, res_pat.pattern)
                            rule_info = (role_id, perm.id)

                            if perm.effect == Effect.ALLOW:
                                if key not in allow_rules:
                                    allow_rules[key] = []
                                allow_rules[key].append(rule_info)
                            else:  # DENY
                                if key not in deny_rules:
                                    deny_rules[key] = []
                                deny_rules[key].append(rule_info)

            # Find conflicts: same (action, resource) has both ALLOW and DENY
            # Check exact matches first
            for key in allow_rules:
                if key in deny_rules:
                    action_pat, res_pat = key
                    allow_sources = allow_rules[key]
                    deny_sources = deny_rules[key]

                    conflicts_found.append({
                        "subject": subj_id,
                        "action": action_pat,
                        "resource": res_pat,
                    })

                    # Get unique roles involved
                    roles_involved = list(set(
                        [r for r, p in allow_sources] + [r for r, p in deny_sources]
                    ))

                    issue = Issue(
                        type=IssueType.CONFLICT,
                        severity=IssueSeverity.HIGH,
                        message=(
                            f"Conflicting rules: Subject '{subj_id}' has both ALLOW "
                            f"and DENY for action '{action_pat}' on resource '{res_pat}'"
                        ),
                        affected_elements=[subj_id, action_pat, res_pat] + roles_involved,
                        recommendation=(
                            "Review roles and permissions to remove conflict. "
                            "Consider using explicit priority or deny-by-default."
                        ),
                        counterexample={
                            "type": "conflict",
                            "subject": subj_id,
                            "action": action_pat,
                            "resource": res_pat,
                            "allow_from": [f"{r}:{p}" for r, p in allow_sources],
                            "deny_from": [f"{r}:{p}" for r, p in deny_sources],
                        }
                    )
                    result.issues.append(issue)

            # Also check for pattern overlaps (e.g., ALLOW on "data:*" vs DENY on "data:users")
            for allow_key in allow_rules:
                allow_action, allow_res = allow_key
                for deny_key in deny_rules:
                    deny_action, deny_res = deny_key
                    if allow_key == deny_key:
                        continue  # Already handled above

                    # Check if patterns overlap
                    action_overlap = self._patterns_overlap(allow_action, deny_action)
                    resource_overlap = self._patterns_overlap(allow_res, deny_res)

                    if action_overlap and resource_overlap:
                        allow_sources = allow_rules[allow_key]
                        deny_sources = deny_rules[deny_key]
                        roles_involved = list(set(
                            [r for r, p in allow_sources] + [r for r, p in deny_sources]
                        ))

                        # Create unique key to avoid duplicate issues
                        conflict_key = (subj_id, frozenset([allow_action, deny_action]),
                                       frozenset([allow_res, deny_res]))
                        if any(c.get("_key") == conflict_key for c in conflicts_found):
                            continue

                        conflicts_found.append({
                            "subject": subj_id,
                            "action": f"{allow_action} vs {deny_action}",
                            "resource": f"{allow_res} vs {deny_res}",
                            "_key": conflict_key,
                        })

                        issue = Issue(
                            type=IssueType.CONFLICT,
                            severity=IssueSeverity.MEDIUM,
                            message=(
                                f"Overlapping rules: Subject '{subj_id}' has ALLOW on "
                                f"'{allow_action}'/'{allow_res}' and DENY on "
                                f"'{deny_action}'/'{deny_res}'"
                            ),
                            affected_elements=[subj_id] + roles_involved,
                            recommendation=(
                                "Review overlapping permission patterns. "
                                "More specific patterns should take precedence."
                            ),
                            counterexample={
                                "type": "overlap_conflict",
                                "subject": subj_id,
                                "allow_pattern": f"{allow_action} on {allow_res}",
                                "deny_pattern": f"{deny_action} on {deny_res}",
                            }
                        )
                        result.issues.append(issue)

        if conflicts_found:
            result.passed = False
            result.details["conflicts"] = conflicts_found
            logger.warning(f"Found {len(conflicts_found)} permission conflicts")
        else:
            logger.info("No permission conflicts found")

        return result

    def _patterns_overlap(self, pattern1: str, pattern2: str) -> bool:
        """Check if two patterns could match the same string."""
        # Exact match
        if pattern1 == pattern2:
            return True

        # Universal wildcard matches everything
        if pattern1 == "*" or pattern2 == "*":
            return True

        # Check if one is a prefix of the other (for wildcard patterns)
        if pattern1.endswith("*"):
            prefix1 = pattern1[:-1]
            if pattern2.startswith(prefix1) or (pattern2.endswith("*") and pattern2[:-1].startswith(prefix1)):
                return True

        if pattern2.endswith("*"):
            prefix2 = pattern2[:-1]
            if pattern1.startswith(prefix2):
                return True

        return False

    # =========================================================================
    # Check 2: Privilege Escalation Detection
    # =========================================================================

    def check_privilege_escalation(self) -> CheckResult:
        """
        Check for privilege escalation paths.

        Escalation occurs when a user can:
        1. Assign roles to themselves (iam:assign-role on iam:role:*)
        2. Modify their own permissions
        3. Create/modify users with higher privileges

        Detects patterns like:
        - User has role-manager that can assign admin role
        - Role hierarchy allows inheriting dangerous permissions

        Returns:
            CheckResult with any found escalation paths
        """
        model = self._ensure_translated()
        result = CheckResult(check_name="privilege_escalation", passed=True)

        # Check for dangerous permission patterns
        dangerous_patterns = [
            ("iam:assign-role", "iam:role:*"),
            ("iam:assign-role", "iam:role:admin"),
            ("iam:create-binding", "iam:*"),
            ("*", "iam:*"),
            ("admin", "*"),
        ]

        escalation_risks = []

        for subj in model.subjects:
            # Skip if this subject is already a known admin
            is_admin = self._subject_is_admin(subj, model)

            for dangerous_action, dangerous_resource in dangerous_patterns:
                # Check if subject can perform dangerous action on dangerous resource
                can_escalate = self._check_can_perform(
                    model, subj, dangerous_action, dangerous_resource
                )

                if can_escalate and not is_admin:
                    escalation_risks.append({
                        "subject": subj,
                        "dangerous_action": dangerous_action,
                        "dangerous_resource": dangerous_resource,
                    })

                    # Find the role that grants this
                    granting_roles = self._find_granting_roles(
                        subj, dangerous_action, dangerous_resource
                    )

                    issue = Issue(
                        type=IssueType.ESCALATION,
                        severity=IssueSeverity.CRITICAL,
                        message=(
                            f"Privilege escalation risk: Subject '{subj}' can perform "
                            f"'{dangerous_action}' on '{dangerous_resource}'"
                        ),
                        affected_elements=[subj] + granting_roles,
                        recommendation=(
                            "Restrict role assignment permissions to specific roles only. "
                            "Remove wildcard patterns from IAM-related permissions."
                        ),
                        counterexample={
                            "type": "escalation",
                            "subject": subj,
                            "action": dangerous_action,
                            "resource": dangerous_resource,
                            "via_roles": granting_roles,
                            "escalation_path": self._trace_escalation_path(subj),
                        }
                    )
                    result.issues.append(issue)

        # Check role hierarchy for escalation paths
        hierarchy_issues = self._check_hierarchy_escalation()
        result.issues.extend(hierarchy_issues)

        if escalation_risks or hierarchy_issues:
            result.passed = False
            result.details["escalation_risks"] = escalation_risks
            logger.warning(f"Found {len(result.issues)} privilege escalation risks")
        else:
            logger.info("No privilege escalation risks found")

        return result

    def _subject_is_admin(self, subj: str, model: Z3PolicyModel) -> bool:
        """Check if subject has explicit admin role."""
        # Check role bindings for admin role
        for binding in self.policy.role_bindings:
            if binding.subject_id == subj and "admin" in binding.role_id.lower():
                return True
        return False

    def _check_can_perform(
        self,
        model: Z3PolicyModel,
        subj: str,
        action: str,
        resource: str
    ) -> bool:
        """Check if subject can perform action on resource."""
        # Check if action/resource exist in model
        if action not in model.actions and action != "*":
            # Action might be a pattern - check for matches
            for model_action in model.actions:
                if action == "*" or model_action == action or action.rstrip("*") in model_action:
                    action = model_action
                    break
            else:
                return False

        if resource not in model.resources and resource != "*":
            for model_resource in model.resources:
                if resource == "*" or model_resource == resource or resource.rstrip("*") in model_resource:
                    resource = model_resource
                    break
            else:
                return False

        if action not in model.actions or resource not in model.resources:
            return False

        solver = model.get_solver()
        can_var = model.can_do[subj][action][resource]
        solver.add(can_var)

        return solver.check() == sat

    def _find_granting_roles(
        self,
        subj: str,
        action: str,
        resource: str
    ) -> list[str]:
        """Find which roles grant a permission."""
        granting = []
        for binding in self.policy.role_bindings:
            if binding.subject_id == subj:
                role = self.policy.get_role(binding.role_id)
                if role:
                    for perm in role.permissions:
                        for action_pat in perm.actions:
                            if action_pat.matches(action) or action_pat.pattern == "*":
                                for res_pat in perm.resources:
                                    if res_pat.matches(resource) or res_pat.pattern == "*":
                                        granting.append(role.id)
        return list(set(granting))

    def _trace_escalation_path(self, subj: str) -> list[str]:
        """Trace the escalation path for a subject."""
        path = []

        # Get direct roles
        for binding in self.policy.role_bindings:
            if binding.subject_id == subj:
                path.append(f"Direct role: {binding.role_id}")

                # Check hierarchy for inherited roles
                for hier in self.policy.role_hierarchy:
                    if hier.child_role_id == binding.role_id:
                        for parent in hier.parent_role_ids:
                            path.append(f"Inherits: {binding.role_id} -> {parent}")

        return path

    def _check_hierarchy_escalation(self) -> list[Issue]:
        """Check role hierarchy for escalation paths."""
        issues = []

        # Find roles that inherit from dangerous roles
        dangerous_roles = set()
        for role in self.policy.roles:
            for perm in role.permissions:
                if perm.effect == Effect.ALLOW:
                    for action_pat in perm.actions:
                        if action_pat.pattern in ["*", "iam:assign-role", "admin"]:
                            dangerous_roles.add(role.id)

        # Check if non-admin roles inherit from dangerous roles
        for hier in self.policy.role_hierarchy:
            for parent in hier.parent_role_ids:
                if parent in dangerous_roles:
                    child = hier.child_role_id
                    child_role = self.policy.get_role(child)

                    # Check who has the child role
                    for binding in self.policy.role_bindings:
                        if binding.role_id == child:
                            issues.append(Issue(
                                type=IssueType.ESCALATION,
                                severity=IssueSeverity.HIGH,
                                message=(
                                    f"Role hierarchy escalation: '{child}' inherits "
                                    f"dangerous permissions from '{parent}'"
                                ),
                                affected_elements=[child, parent, binding.subject_id],
                                recommendation=(
                                    f"Review role hierarchy. Consider removing "
                                    f"'{parent}' from '{child}' inheritance chain."
                                ),
                            ))

        return issues

    # =========================================================================
    # Check 3: Redundancy Detection
    # =========================================================================

    def check_redundancy(self) -> CheckResult:
        """
        Check for redundant rules that have no effect.

        A rule is redundant if:
        1. It's completely shadowed by another rule (same effect, broader scope)
        2. It allows something that no subject can use
        3. It denies something that's already denied by default

        Returns:
            CheckResult with any found redundancies
        """
        model = self._ensure_translated()
        result = CheckResult(check_name="redundancy_detection", passed=True)

        redundancies = []

        # Check each permission for redundancy
        for role in self.policy.roles:
            for perm in role.permissions:
                # Check if this permission is shadowed by another
                shadowing = self._find_shadowing_permission(role, perm)
                if shadowing:
                    redundancies.append({
                        "permission": perm.id,
                        "role": role.id,
                        "shadowed_by": shadowing,
                    })

                    issue = Issue(
                        type=IssueType.REDUNDANCY,
                        severity=IssueSeverity.LOW,
                        message=(
                            f"Redundant permission: '{perm.id}' in role '{role.id}' "
                            f"is shadowed by '{shadowing}'"
                        ),
                        affected_elements=[perm.id, role.id, shadowing],
                        recommendation=(
                            f"Consider removing '{perm.id}' as it has no effect."
                        ),
                    )
                    result.issues.append(issue)

        # Check for permissions that no subject can use
        unused = self._find_unused_permissions()
        for perm_id, role_id in unused:
            issue = Issue(
                type=IssueType.REDUNDANCY,
                severity=IssueSeverity.INFO,
                message=(
                    f"Unused permission: '{perm_id}' in role '{role_id}' "
                    f"is not accessible by any subject"
                ),
                affected_elements=[perm_id, role_id],
                recommendation=(
                    f"Role '{role_id}' is not assigned to any subject. "
                    f"Consider removing it or assigning it."
                ),
            )
            result.issues.append(issue)

        if redundancies or unused:
            result.passed = False
            result.details["redundancies"] = redundancies
            result.details["unused"] = unused
            logger.info(f"Found {len(result.issues)} redundancy issues")
        else:
            logger.info("No redundancies found")

        return result

    def _find_shadowing_permission(self, role, perm) -> Optional[str]:
        """Find if a permission is shadowed by another in the same role."""
        for other_perm in role.permissions:
            if other_perm.id == perm.id:
                continue
            if other_perm.effect != perm.effect:
                continue

            # Check if other_perm is broader (covers all of perm's scope)
            if self._permission_covers(other_perm, perm):
                return other_perm.id

        return None

    def _permission_covers(self, broader, narrower) -> bool:
        """Check if broader permission covers all cases of narrower."""
        # Check if broader covers all actions
        for narrow_action in narrower.actions:
            covered = False
            for broad_action in broader.actions:
                if broad_action.pattern == "*":
                    covered = True
                    break
                if broad_action.pattern == narrow_action.pattern:
                    covered = True
                    break
            if not covered:
                return False

        # Check if broader covers all resources
        for narrow_res in narrower.resources:
            covered = False
            for broad_res in broader.resources:
                if broad_res.pattern == "*":
                    covered = True
                    break
                if broad_res.pattern == narrow_res.pattern:
                    covered = True
                    break
            if not covered:
                return False

        return True

    def _find_unused_permissions(self) -> list[tuple[str, str]]:
        """Find permissions in roles that are not assigned to any subject."""
        unused = []
        assigned_roles = {b.role_id for b in self.policy.role_bindings}

        for role in self.policy.roles:
            if role.id not in assigned_roles:
                for perm in role.permissions:
                    unused.append((perm.id, role.id))

        return unused

    # =========================================================================
    # Check 4: Coverage Gap Analysis
    # =========================================================================

    def check_coverage_gaps(self) -> CheckResult:
        """
        Check for coverage gaps in the policy.

        A gap exists when:
        1. Critical resources have no explicit rules
        2. Common actions have no permissions defined
        3. Some subjects have no role assignments

        Returns:
            CheckResult with any found gaps
        """
        model = self._ensure_translated()
        result = CheckResult(check_name="coverage_gap_analysis", passed=True)

        gaps = []

        # Check for subjects with no roles
        for subj in self.policy.subjects:
            has_role = any(
                b.subject_id == subj.id for b in self.policy.role_bindings
            )
            if not has_role:
                gaps.append({
                    "type": "subject_no_roles",
                    "subject": subj.id,
                })
                issue = Issue(
                    type=IssueType.GAP,
                    severity=IssueSeverity.MEDIUM,
                    message=f"Subject '{subj.id}' has no role assignments",
                    affected_elements=[subj.id],
                    recommendation="Assign appropriate roles to this subject.",
                )
                result.issues.append(issue)

        # Check critical resources
        for crit in self.policy.critical_resources:
            res_pattern = crit.resource_pattern.pattern
            has_coverage = False

            for role in self.policy.roles:
                for perm in role.permissions:
                    for res_pat in perm.resources:
                        if res_pat.matches(res_pattern) or res_pat.pattern == "*":
                            has_coverage = True
                            break

            if not has_coverage:
                gaps.append({
                    "type": "critical_resource_uncovered",
                    "resource": res_pattern,
                })
                issue = Issue(
                    type=IssueType.GAP,
                    severity=IssueSeverity.HIGH,
                    message=(
                        f"Critical resource '{res_pattern}' has no "
                        f"explicit permission rules"
                    ),
                    affected_elements=[res_pattern],
                    recommendation="Add explicit permissions for critical resources.",
                )
                result.issues.append(issue)

        # Check for implicit deny gaps (actions that no one can perform)
        covered_actions = set()
        for role in self.policy.roles:
            for perm in role.permissions:
                if perm.effect == Effect.ALLOW:
                    for action_pat in perm.actions:
                        covered_actions.add(action_pat.pattern)

        # Common actions that should typically be covered
        common_actions = {"read", "write", "delete", "list", "create", "update"}
        missing_actions = common_actions - covered_actions

        if missing_actions and "*" not in covered_actions:
            for action in missing_actions:
                gaps.append({
                    "type": "action_not_allowed",
                    "action": action,
                })
                issue = Issue(
                    type=IssueType.GAP,
                    severity=IssueSeverity.INFO,
                    message=f"Common action '{action}' has no ALLOW rules",
                    affected_elements=[action],
                    recommendation="Consider if this action should be permitted.",
                )
                result.issues.append(issue)

        if gaps:
            result.passed = False
            result.details["gaps"] = gaps
            logger.info(f"Found {len(gaps)} coverage gaps")
        else:
            logger.info("No coverage gaps found")

        return result

    # =========================================================================
    # Check 5: Separation of Duties Violations
    # =========================================================================

    def check_sod_violations(self) -> CheckResult:
        """
        Check for Separation of Duties (SoD) constraint violations.

        SoD constraints define mutually exclusive roles or permissions that
        no single subject should hold simultaneously.

        Examples:
        - payment-creator and payment-approver should be separate
        - audit-read and audit-modify should be separate

        Returns:
            CheckResult with any found SoD violations
        """
        model = self._ensure_translated()
        result = CheckResult(check_name="sod_violation_check", passed=True)

        violations = []

        for constraint in self.policy.sod_constraints:
            # Check each subject against the constraint
            for subj in self.policy.subjects:
                violation = self._check_sod_for_subject(subj.id, constraint, model)
                if violation:
                    violations.append(violation)

                    issue = Issue(
                        type=IssueType.SOD_VIOLATION,
                        severity=IssueSeverity.CRITICAL,
                        message=(
                            f"SoD violation: Subject '{subj.id}' violates constraint "
                            f"'{constraint.id}' ({constraint.name})"
                        ),
                        affected_elements=[subj.id, constraint.id] + violation["held_items"],
                        recommendation=(
                            f"Remove one of the conflicting roles/permissions from "
                            f"subject '{subj.id}': {violation['held_items']}"
                        ),
                        counterexample={
                            "type": "sod_violation",
                            "constraint": constraint.id,
                            "subject": subj.id,
                            "exclusive_items": constraint.exclusive_items,
                            "held_items": violation["held_items"],
                            "description": constraint.description,
                        }
                    )
                    result.issues.append(issue)

        if violations:
            result.passed = False
            result.details["violations"] = violations
            logger.warning(f"Found {len(violations)} SoD violations")
        else:
            logger.info("No SoD violations found")

        return result

    def _check_sod_for_subject(
        self,
        subj_id: str,
        constraint: SoDConstraint,
        model: Z3PolicyModel
    ) -> Optional[dict]:
        """Check if a subject violates an SoD constraint."""
        if constraint.type == "role":
            # Check if subject has multiple exclusive roles
            return self._check_role_sod(subj_id, constraint)
        elif constraint.type == "permission":
            # Check if subject has multiple exclusive permissions
            return self._check_permission_sod(subj_id, constraint)
        return None

    def _check_role_sod(self, subj_id: str, constraint: SoDConstraint) -> Optional[dict]:
        """Check role-based SoD constraint."""
        # Get all roles held by subject (including inherited)
        held_roles = set()

        for binding in self.policy.role_bindings:
            if binding.subject_id == subj_id:
                held_roles.add(binding.role_id)

                # Add inherited roles
                inherited = self._get_inherited_roles(binding.role_id)
                held_roles.update(inherited)

        # Check for violations
        exclusive_set = set(constraint.exclusive_items)
        violating_roles = held_roles & exclusive_set

        if len(violating_roles) >= 2:
            return {
                "subject": subj_id,
                "constraint": constraint.id,
                "held_items": list(violating_roles),
            }
        return None

    def _check_permission_sod(
        self,
        subj_id: str,
        constraint: SoDConstraint
    ) -> Optional[dict]:
        """Check permission-based SoD constraint."""
        # Get all permissions held by subject
        held_permissions = set()

        for binding in self.policy.role_bindings:
            if binding.subject_id == subj_id:
                role = self.policy.get_role(binding.role_id)
                if role:
                    for perm in role.permissions:
                        held_permissions.add(perm.id)

                # Also check inherited roles
                inherited = self._get_inherited_roles(binding.role_id)
                for inherited_role_id in inherited:
                    inherited_role = self.policy.get_role(inherited_role_id)
                    if inherited_role:
                        for perm in inherited_role.permissions:
                            held_permissions.add(perm.id)

        # Check for violations
        exclusive_set = set(constraint.exclusive_items)
        violating_perms = held_permissions & exclusive_set

        if len(violating_perms) >= 2:
            return {
                "subject": subj_id,
                "constraint": constraint.id,
                "held_items": list(violating_perms),
            }
        return None

    def _get_inherited_roles(self, role_id: str) -> set[str]:
        """Get all roles inherited by a role through hierarchy."""
        inherited = set()

        for hier in self.policy.role_hierarchy:
            if hier.child_role_id == role_id:
                for parent in hier.parent_role_ids:
                    inherited.add(parent)
                    # Recursively get parents' inherited roles
                    inherited.update(self._get_inherited_roles(parent))

        return inherited


# =============================================================================
# Policy Equivalence Checking
# =============================================================================

def check_policy_equivalence(
    policy1: Policy,
    policy2: Policy,
    expand_wildcards: bool = True
) -> CheckResult:
    """
    Check if two policies are semantically equivalent.

    Two policies are equivalent if they produce the same access decisions
    for all subject/action/resource combinations.

    Args:
        policy1: First policy
        policy2: Second policy
        expand_wildcards: Whether to expand wildcards

    Returns:
        CheckResult indicating equivalence or differences
    """
    result = CheckResult(check_name="policy_equivalence", passed=True)

    translator = PolicyTranslator(expand_wildcards=expand_wildcards)
    model1 = translator.translate(policy1)
    model2 = translator.translate(policy2)

    differences = []

    # Get common domain elements
    common_subjects = set(model1.subjects) & set(model2.subjects)
    common_actions = set(model1.actions) & set(model2.actions)
    common_resources = set(model1.resources) & set(model2.resources)

    # Check for differences in access decisions
    for subj in common_subjects:
        for action in common_actions:
            for resource in common_resources:
                # Check policy1
                solver1 = model1.get_solver()
                can1 = model1.can_do[subj][action][resource]
                solver1.add(can1)
                result1 = solver1.check() == sat

                # Check policy2
                solver2 = model2.get_solver()
                can2 = model2.can_do[subj][action][resource]
                solver2.add(can2)
                result2 = solver2.check() == sat

                if result1 != result2:
                    differences.append({
                        "subject": subj,
                        "action": action,
                        "resource": resource,
                        "policy1_allows": result1,
                        "policy2_allows": result2,
                    })

    if differences:
        result.passed = False
        result.details["differences"] = differences

        for diff in differences:
            issue = Issue(
                type=IssueType.GAP,
                severity=IssueSeverity.MEDIUM,
                message=(
                    f"Policy difference: '{diff['subject']}' performing "
                    f"'{diff['action']}' on '{diff['resource']}' - "
                    f"Policy1: {'ALLOW' if diff['policy1_allows'] else 'DENY'}, "
                    f"Policy2: {'ALLOW' if diff['policy2_allows'] else 'DENY'}"
                ),
                affected_elements=[diff["subject"], diff["action"], diff["resource"]],
            )
            result.issues.append(issue)

    return result


# =============================================================================
# Convenience Functions
# =============================================================================

def verify_policy(policy: Policy) -> VerificationResult:
    """
    Convenience function to run all checks on a policy.

    Args:
        policy: The policy to verify

    Returns:
        VerificationResult with all findings
    """
    checker = PolicyChecker(policy)
    return checker.check_all()


def quick_check(policy: Policy) -> bool:
    """
    Quick check if a policy has any critical issues.

    Args:
        policy: The policy to check

    Returns:
        True if policy passes (no critical issues), False otherwise
    """
    checker = PolicyChecker(policy)
    result = checker.check_all()

    return not any(
        issue.severity in [IssueSeverity.CRITICAL, IssueSeverity.HIGH]
        for issue in result.issues
    )
