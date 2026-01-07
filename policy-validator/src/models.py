"""
Policy-as-Code Validator - Data Models

This module defines the core data structures for representing access control policies.
Supports RBAC (Role-Based Access Control) and extensible to ABAC (Attribute-Based).

Architecture:
    - Policy: Top-level container for all policy elements
    - Subject: Users or service accounts that can be granted access
    - Role: Named collection of permissions that can be assigned to subjects
    - Permission: Specific allow/deny rule for action(s) on resource(s)
    - RoleBinding: Associates subjects with roles
    - RoleHierarchy: Defines inheritance relationships between roles
    - Condition: Optional ABAC-style conditions on permissions
    - SoDConstraint: Separation of Duties constraints
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import re
import fnmatch


class Effect(Enum):
    """Permission effect - either allow or deny access."""
    ALLOW = "allow"
    DENY = "deny"


class IssueSeverity(Enum):
    """Severity levels for verification issues."""
    CRITICAL = 1  # Must fix immediately - security vulnerability
    HIGH = 2      # Should fix - significant risk
    MEDIUM = 3    # Consider fixing - moderate risk
    LOW = 4       # Optional - minor issue
    INFO = 5      # Informational only


class IssueType(Enum):
    """Types of issues that can be detected."""
    CONFLICT = "Conflicting Rules"
    ESCALATION = "Privilege Escalation"
    REDUNDANCY = "Redundant Rule"
    GAP = "Coverage Gap"
    SOD_VIOLATION = "Separation of Duties Violation"
    VALIDATION = "Validation Error"


class MatchType(Enum):
    """How to match resources/actions."""
    EXACT = "exact"
    WILDCARD = "wildcard"  # Shell-style: *, ?
    REGEX = "regex"
    PREFIX = "prefix"


@dataclass
class ResourcePattern:
    """
    Pattern for matching resources.

    Examples:
        - "s3:bucket/data/*" - wildcard match
        - "arn:aws:s3:::*" - AWS ARN pattern
        - "database:users" - exact match
    """
    pattern: str
    match_type: MatchType = MatchType.WILDCARD

    def matches(self, resource: str) -> bool:
        """Check if a resource matches this pattern."""
        if self.match_type == MatchType.EXACT:
            return self.pattern == resource
        elif self.match_type == MatchType.WILDCARD:
            return fnmatch.fnmatch(resource, self.pattern)
        elif self.match_type == MatchType.REGEX:
            return bool(re.match(self.pattern, resource))
        elif self.match_type == MatchType.PREFIX:
            return resource.startswith(self.pattern)
        return False

    def __hash__(self):
        return hash((self.pattern, self.match_type))


@dataclass
class ActionPattern:
    """
    Pattern for matching actions.

    Examples:
        - "read" - exact action
        - "s3:*" - all S3 actions
        - "db:select|insert|update" - regex for multiple actions
    """
    pattern: str
    match_type: MatchType = MatchType.WILDCARD

    def matches(self, action: str) -> bool:
        """Check if an action matches this pattern."""
        if self.match_type == MatchType.EXACT:
            return self.pattern == action
        elif self.match_type == MatchType.WILDCARD:
            return fnmatch.fnmatch(action, self.pattern)
        elif self.match_type == MatchType.REGEX:
            return bool(re.match(self.pattern, action))
        elif self.match_type == MatchType.PREFIX:
            return action.startswith(self.pattern)
        return False

    def __hash__(self):
        return hash((self.pattern, self.match_type))


@dataclass
class Condition:
    """
    ABAC-style condition for contextual access control.

    Examples:
        - {"attribute": "time", "operator": "between", "value": ["09:00", "17:00"]}
        - {"attribute": "ip_range", "operator": "in", "value": "10.0.0.0/8"}
        - {"attribute": "department", "operator": "equals", "value": "engineering"}
    """
    attribute: str
    operator: str  # equals, not_equals, in, not_in, between, matches, exists
    value: str | list | dict

    def __hash__(self):
        # Convert value to hashable form
        if isinstance(self.value, list):
            val = tuple(self.value)
        elif isinstance(self.value, dict):
            val = tuple(sorted(self.value.items()))
        else:
            val = self.value
        return hash((self.attribute, self.operator, val))


@dataclass
class Permission:
    """
    A single permission rule.

    Attributes:
        id: Unique identifier for this permission
        effect: ALLOW or DENY
        actions: List of action patterns this permission applies to
        resources: List of resource patterns this permission applies to
        conditions: Optional conditions that must be met
        description: Human-readable description
        priority: For conflict resolution (higher = evaluated first)
    """
    id: str
    effect: Effect
    actions: list[ActionPattern]
    resources: list[ResourcePattern]
    conditions: list[Condition] = field(default_factory=list)
    description: str = ""
    priority: int = 0

    def __hash__(self):
        return hash(self.id)


@dataclass
class Role:
    """
    A named role containing permissions.

    Attributes:
        id: Unique identifier (e.g., "admin", "reader", "db-writer")
        name: Human-readable name
        permissions: Direct permissions granted by this role
        description: Human-readable description
        metadata: Additional key-value metadata
    """
    id: str
    name: str
    permissions: list[Permission] = field(default_factory=list)
    description: str = ""
    metadata: dict = field(default_factory=dict)

    def __hash__(self):
        return hash(self.id)


@dataclass
class Subject:
    """
    An entity that can be granted access (user, service account, group).

    Attributes:
        id: Unique identifier
        name: Human-readable name
        type: Type of subject (user, service_account, group)
        attributes: ABAC attributes for this subject
    """
    id: str
    name: str
    type: str = "user"  # user, service_account, group
    attributes: dict = field(default_factory=dict)

    def __hash__(self):
        return hash(self.id)


@dataclass
class RoleBinding:
    """
    Associates subjects with roles.

    Attributes:
        id: Unique identifier for this binding
        subject_id: ID of the subject being granted the role
        role_id: ID of the role being granted
        scope: Optional scope/namespace for the binding
        conditions: Optional conditions for when binding applies
    """
    id: str
    subject_id: str
    role_id: str
    scope: str = "*"  # Global by default
    conditions: list[Condition] = field(default_factory=list)

    def __hash__(self):
        return hash(self.id)


@dataclass
class RoleHierarchy:
    """
    Defines role inheritance relationships.

    A child role inherits all permissions from parent roles.

    Attributes:
        child_role_id: The role that inherits permissions
        parent_role_ids: Roles whose permissions are inherited
    """
    child_role_id: str
    parent_role_ids: list[str]

    def __hash__(self):
        return hash((self.child_role_id, tuple(self.parent_role_ids)))


@dataclass
class SoDConstraint:
    """
    Separation of Duties constraint.

    Defines roles or permissions that must not be held by the same subject.

    Examples:
        - No user can have both "approver" and "executor" roles
        - No user can have both "create_payment" and "approve_payment" permissions

    Attributes:
        id: Unique identifier
        name: Human-readable name
        type: "role" or "permission"
        exclusive_items: List of role/permission IDs that are mutually exclusive
        description: Human-readable description
    """
    id: str
    name: str
    type: str  # "role" or "permission"
    exclusive_items: list[str]  # Role IDs or Permission IDs
    description: str = ""

    def __hash__(self):
        return hash(self.id)


@dataclass
class CriticalResource:
    """
    Defines a critical resource that must have explicit policy coverage.

    Used for gap detection - ensures important resources aren't left unprotected.

    Attributes:
        resource_pattern: Pattern identifying the critical resource(s)
        required_actions: Actions that must have explicit allow/deny rules
        description: Why this resource is critical
    """
    resource_pattern: ResourcePattern
    required_actions: list[str]
    description: str = ""


@dataclass
class Policy:
    """
    Top-level policy container.

    Holds all policy elements and provides convenience methods for analysis.

    Attributes:
        id: Unique identifier for this policy set
        name: Human-readable name
        version: Policy version string
        subjects: All subjects (users, service accounts)
        roles: All defined roles
        role_bindings: All role-to-subject assignments
        role_hierarchy: Role inheritance relationships
        sod_constraints: Separation of duties rules
        critical_resources: Resources requiring explicit coverage
        metadata: Additional policy metadata
    """
    id: str
    name: str
    version: str = "1.0"
    subjects: list[Subject] = field(default_factory=list)
    roles: list[Role] = field(default_factory=list)
    role_bindings: list[RoleBinding] = field(default_factory=list)
    role_hierarchy: list[RoleHierarchy] = field(default_factory=list)
    sod_constraints: list[SoDConstraint] = field(default_factory=list)
    critical_resources: list[CriticalResource] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    # =========================================================================
    # Convenience Methods
    # =========================================================================

    def get_subject(self, subject_id: str) -> Optional[Subject]:
        """Get a subject by ID."""
        return next((s for s in self.subjects if s.id == subject_id), None)

    def get_role(self, role_id: str) -> Optional[Role]:
        """Get a role by ID."""
        return next((r for r in self.roles if r.id == role_id), None)

    def get_roles_for_subject(self, subject_id: str) -> list[Role]:
        """Get all roles assigned to a subject (direct bindings only)."""
        role_ids = [b.role_id for b in self.role_bindings if b.subject_id == subject_id]
        return [r for r in self.roles if r.id in role_ids]

    def get_effective_roles(self, role_id: str, visited: set[str] = None) -> set[str]:
        """
        Get all roles including inherited ones.

        Uses DFS to traverse role hierarchy and collect all parent roles.
        Handles cycles safely.
        """
        if visited is None:
            visited = set()

        if role_id in visited:
            return set()  # Cycle detected

        visited.add(role_id)
        effective = {role_id}

        # Find hierarchy entry for this role
        for hier in self.role_hierarchy:
            if hier.child_role_id == role_id:
                for parent_id in hier.parent_role_ids:
                    effective.update(self.get_effective_roles(parent_id, visited.copy()))

        return effective

    def get_effective_permissions(self, subject_id: str) -> list[Permission]:
        """
        Get all permissions for a subject including inherited ones.

        Traverses role bindings and role hierarchy to collect all permissions.
        """
        permissions = []
        seen_permission_ids = set()

        # Get directly bound roles
        for binding in self.role_bindings:
            if binding.subject_id == subject_id:
                # Get all effective roles (including inherited)
                effective_role_ids = self.get_effective_roles(binding.role_id)

                for role_id in effective_role_ids:
                    role = self.get_role(role_id)
                    if role:
                        for perm in role.permissions:
                            if perm.id not in seen_permission_ids:
                                permissions.append(perm)
                                seen_permission_ids.add(perm.id)

        return permissions

    def get_all_actions(self) -> set[str]:
        """Extract all unique action patterns from the policy."""
        actions = set()
        for role in self.roles:
            for perm in role.permissions:
                for action in perm.actions:
                    actions.add(action.pattern)
        return actions

    def get_all_resources(self) -> set[str]:
        """Extract all unique resource patterns from the policy."""
        resources = set()
        for role in self.roles:
            for perm in role.permissions:
                for resource in perm.resources:
                    resources.add(resource.pattern)
        return resources

    def validate(self) -> list[str]:
        """
        Perform basic validation of the policy structure.

        Returns list of validation errors (empty if valid).
        """
        errors = []

        # Check for duplicate IDs
        subject_ids = [s.id for s in self.subjects]
        if len(subject_ids) != len(set(subject_ids)):
            errors.append("Duplicate subject IDs found")

        role_ids = [r.id for r in self.roles]
        if len(role_ids) != len(set(role_ids)):
            errors.append("Duplicate role IDs found")

        # Check role bindings reference valid subjects and roles
        for binding in self.role_bindings:
            if binding.subject_id not in subject_ids:
                errors.append(f"Role binding references unknown subject: {binding.subject_id}")
            if binding.role_id not in role_ids:
                errors.append(f"Role binding references unknown role: {binding.role_id}")

        # Check role hierarchy references valid roles
        for hier in self.role_hierarchy:
            if hier.child_role_id not in role_ids:
                errors.append(f"Role hierarchy references unknown child role: {hier.child_role_id}")
            for parent_id in hier.parent_role_ids:
                if parent_id not in role_ids:
                    errors.append(f"Role hierarchy references unknown parent role: {parent_id}")

        # Check SoD constraints reference valid roles/permissions
        for sod in self.sod_constraints:
            if sod.type == "role":
                for item in sod.exclusive_items:
                    if item not in role_ids:
                        errors.append(f"SoD constraint references unknown role: {item}")
            elif sod.type == "permission":
                all_perm_ids = set()
                for role in self.roles:
                    for perm in role.permissions:
                        all_perm_ids.add(perm.id)
                for item in sod.exclusive_items:
                    if item not in all_perm_ids:
                        errors.append(f"SoD constraint references unknown permission: {item}")

        return errors


# =============================================================================
# Verification Result Types
# =============================================================================

@dataclass
class Issue:
    """
    Represents a single issue found during verification.

    Attributes:
        type: Category of issue
        severity: Severity level
        message: Description of the issue
        affected_elements: IDs of affected policy elements
        counterexample: Z3 model showing the violation (if applicable)
        recommendation: Suggested fix
    """
    type: IssueType
    severity: IssueSeverity
    message: str
    affected_elements: list[str] = field(default_factory=list)
    counterexample: Optional[dict] = None
    recommendation: str = ""


@dataclass
class VerificationResult:
    """
    Result of policy verification.

    Attributes:
        policy_id: ID of the verified policy
        issues: List of issues found
        checks_performed: List of check names that were run
        duration_ms: Time taken for verification
        metadata: Additional result metadata
    """
    policy_id: str
    issues: list[Issue] = field(default_factory=list)
    checks_performed: list[str] = field(default_factory=list)
    duration_ms: float = 0.0
    metadata: dict = field(default_factory=dict)

    def has_critical_issues(self) -> bool:
        """Check if there are any critical issues."""
        return any(i.severity == IssueSeverity.CRITICAL for i in self.issues)

    def has_high_issues(self) -> bool:
        """Check if there are any high-severity issues."""
        return any(i.severity == IssueSeverity.HIGH for i in self.issues)

    def count_by_severity(self) -> dict[IssueSeverity, int]:
        """Count issues by severity level."""
        counts = {sev: 0 for sev in IssueSeverity}
        for issue in self.issues:
            counts[issue.severity] += 1
        return counts

    def count_by_type(self) -> dict[IssueType, int]:
        """Count issues by type."""
        counts = {t: 0 for t in IssueType}
        for issue in self.issues:
            counts[issue.type] += 1
        return counts

    @property
    def is_safe(self) -> bool:
        """True if no critical or high issues found."""
        return not self.has_critical_issues() and not self.has_high_issues()
