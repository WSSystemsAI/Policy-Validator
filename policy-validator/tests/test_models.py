"""
Tests for policy data models.
"""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from models import (
    Policy,
    Subject,
    Role,
    Permission,
    RoleBinding,
    RoleHierarchy,
    SoDConstraint,
    ResourcePattern,
    ActionPattern,
    Effect,
    MatchType,
    Issue,
    IssueSeverity,
    IssueType,
    VerificationResult,
)


class TestPatternMatching:
    """Test pattern matching functionality."""

    def test_exact_match(self):
        """Test exact pattern matching."""
        pattern = ResourcePattern(pattern="database:users", match_type=MatchType.EXACT)
        assert pattern.matches("database:users") is True
        assert pattern.matches("database:orders") is False
        assert pattern.matches("database:users:123") is False

    def test_wildcard_match(self):
        """Test wildcard pattern matching."""
        pattern = ResourcePattern(pattern="database:*", match_type=MatchType.WILDCARD)
        assert pattern.matches("database:users") is True
        assert pattern.matches("database:orders") is True
        assert pattern.matches("storage:files") is False

    def test_wildcard_star_only(self):
        """Test universal wildcard matching."""
        pattern = ResourcePattern(pattern="*", match_type=MatchType.WILDCARD)
        assert pattern.matches("anything") is True
        assert pattern.matches("database:users:123") is True

    def test_prefix_match(self):
        """Test prefix pattern matching."""
        pattern = ResourcePattern(pattern="api:", match_type=MatchType.PREFIX)
        assert pattern.matches("api:v1:users") is True
        assert pattern.matches("api:") is True
        assert pattern.matches("internal:api") is False

    def test_regex_match(self):
        """Test regex pattern matching."""
        pattern = ResourcePattern(
            pattern=r"user:\d+:profile",
            match_type=MatchType.REGEX
        )
        assert pattern.matches("user:123:profile") is True
        assert pattern.matches("user:456:profile") is True
        assert pattern.matches("user:abc:profile") is False


class TestPermission:
    """Test Permission model."""

    def test_permission_creation(self):
        """Test creating a permission."""
        perm = Permission(
            id="perm-read-users",
            effect=Effect.ALLOW,
            actions=[ActionPattern(pattern="read")],
            resources=[ResourcePattern(pattern="users:*")]
        )
        assert perm.id == "perm-read-users"
        assert perm.effect == Effect.ALLOW
        assert len(perm.actions) == 1
        assert len(perm.resources) == 1

    def test_permission_with_deny(self):
        """Test deny permission."""
        perm = Permission(
            id="perm-deny-admin",
            effect=Effect.DENY,
            actions=[ActionPattern(pattern="*")],
            resources=[ResourcePattern(pattern="admin:*")]
        )
        assert perm.effect == Effect.DENY


class TestRole:
    """Test Role model."""

    def test_role_creation(self):
        """Test creating a role with permissions."""
        role = Role(
            id="viewer",
            name="Viewer Role",
            permissions=[
                Permission(
                    id="perm-view",
                    effect=Effect.ALLOW,
                    actions=[ActionPattern(pattern="read")],
                    resources=[ResourcePattern(pattern="*")]
                )
            ]
        )
        assert role.id == "viewer"
        assert len(role.permissions) == 1


class TestPolicy:
    """Test Policy model."""

    def test_minimal_policy(self):
        """Test creating a minimal valid policy."""
        policy = Policy(
            id="test-policy",
            name="Test Policy",
            version="1.0"
        )
        assert policy.id == "test-policy"
        assert policy.subjects == []
        assert policy.roles == []

    def test_policy_with_subjects_and_roles(self):
        """Test policy with subjects and roles."""
        policy = Policy(
            id="test-policy",
            name="Test Policy",
            version="1.0",
            subjects=[
                Subject(id="alice", name="Alice", type="user"),
                Subject(id="bob", name="Bob", type="user"),
            ],
            roles=[
                Role(
                    id="admin",
                    name="Admin",
                    permissions=[
                        Permission(
                            id="perm-all",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="*")],
                            resources=[ResourcePattern(pattern="*")]
                        )
                    ]
                )
            ],
            role_bindings=[
                RoleBinding(id="binding-1", subject_id="alice", role_id="admin")
            ]
        )

        assert len(policy.subjects) == 2
        assert len(policy.roles) == 1
        assert len(policy.role_bindings) == 1

    def test_get_role(self):
        """Test getting a role by ID."""
        role = Role(id="test-role", name="Test")
        policy = Policy(id="p", name="P", version="1", roles=[role])

        assert policy.get_role("test-role") == role
        assert policy.get_role("nonexistent") is None

    def test_get_subject(self):
        """Test getting a subject by ID."""
        subject = Subject(id="alice", name="Alice", type="user")
        policy = Policy(id="p", name="P", version="1", subjects=[subject])

        assert policy.get_subject("alice") == subject
        assert policy.get_subject("nonexistent") is None

    def test_get_effective_roles(self):
        """Test getting effective roles with hierarchy."""
        policy = Policy(
            id="test",
            name="Test",
            version="1.0",
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(id="admin", name="Admin", permissions=[]),
                Role(id="super-admin", name="Super Admin", permissions=[]),
            ],
            role_bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="super-admin")
            ],
            role_hierarchy=[
                RoleHierarchy(child_role_id="super-admin", parent_role_ids=["admin"])
            ]
        )

        # get_effective_roles takes a role_id, not subject_id
        roles = policy.get_effective_roles("super-admin")
        assert "super-admin" in roles
        assert "admin" in roles  # Inherited

    def test_validate_missing_binding_target(self):
        """Test validation catches missing binding targets."""
        policy = Policy(
            id="test",
            name="Test",
            version="1.0",
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[],
            role_bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="nonexistent")
            ]
        )

        errors = policy.validate()
        assert len(errors) > 0
        assert any("nonexistent" in e for e in errors)


class TestVerificationResult:
    """Test VerificationResult model."""

    def test_empty_result(self):
        """Test empty result."""
        result = VerificationResult(policy_id="test")
        assert len(result.issues) == 0
        assert result.has_critical_issues() is False
        assert result.has_high_issues() is False

    def test_result_with_issues(self):
        """Test result with various issues."""
        result = VerificationResult(policy_id="test")
        result.issues = [
            Issue(
                type=IssueType.CONFLICT,
                severity=IssueSeverity.HIGH,
                message="Test conflict"
            ),
            Issue(
                type=IssueType.SOD_VIOLATION,
                severity=IssueSeverity.CRITICAL,
                message="Test SoD"
            ),
            Issue(
                type=IssueType.REDUNDANCY,
                severity=IssueSeverity.LOW,
                message="Test redundancy"
            ),
        ]

        assert result.has_critical_issues() is True
        assert result.has_high_issues() is True

        by_severity = result.count_by_severity()
        assert by_severity[IssueSeverity.CRITICAL] == 1
        assert by_severity[IssueSeverity.HIGH] == 1
        assert by_severity[IssueSeverity.LOW] == 1

        by_type = result.count_by_type()
        assert by_type[IssueType.CONFLICT] == 1
        assert by_type[IssueType.SOD_VIOLATION] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
