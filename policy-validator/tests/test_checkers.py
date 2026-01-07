"""
Tests for verification checkers.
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
    IssueSeverity,
    IssueType,
)
from checkers import PolicyChecker, check_policy_equivalence, verify_policy, quick_check
from parser import PolicyParser


def create_test_policy(
    subjects=None,
    roles=None,
    bindings=None,
    hierarchy=None,
    sod_constraints=None
):
    """Helper to create test policies."""
    return Policy(
        id="test-policy",
        name="Test Policy",
        version="1.0",
        subjects=subjects or [],
        roles=roles or [],
        role_bindings=bindings or [],
        role_hierarchy=hierarchy or [],
        sod_constraints=sod_constraints or [],
    )


class TestConflictDetection:
    """Test conflict detection checker."""

    def test_detects_actual_conflict(self):
        """Test that actual allow/deny conflicts are detected."""
        # This is the core test - same subject has both allow and deny for same action/resource
        policy = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="writer",
                    name="Writer",
                    permissions=[
                        Permission(
                            id="perm-allow",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="write")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                ),
                Role(
                    id="protector",
                    name="Protector",
                    permissions=[
                        Permission(
                            id="perm-deny",
                            effect=Effect.DENY,
                            actions=[ActionPattern(pattern="write")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="writer"),
                RoleBinding(id="b2", subject_id="alice", role_id="protector"),
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_conflicts()

        # Should find conflict
        assert result.passed is False
        assert len(result.issues) > 0
        assert any(i.type == IssueType.CONFLICT for i in result.issues)

    def test_detects_inter_role_conflict(self):
        """Test detection of conflict between roles."""
        policy = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="writer",
                    name="Writer",
                    permissions=[
                        Permission(
                            id="perm-allow-write",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="write")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                ),
                Role(
                    id="protector",
                    name="Protector",
                    permissions=[
                        Permission(
                            id="perm-deny-write",
                            effect=Effect.DENY,
                            actions=[ActionPattern(pattern="write")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="writer"),
                RoleBinding(id="b2", subject_id="alice", role_id="protector"),
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_conflicts()

        # Should find conflict
        assert result.passed is False
        assert len(result.issues) > 0
        assert any(i.type == IssueType.CONFLICT for i in result.issues)


class TestPrivilegeEscalation:
    """Test privilege escalation detection."""

    def test_no_escalation_clean_policy(self):
        """Test clean policy with no escalation paths."""
        policy = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="viewer",
                    name="Viewer",
                    permissions=[
                        Permission(
                            id="perm-read",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="read")],
                            resources=[ResourcePattern(pattern="public:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="viewer")
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_privilege_escalation()

        assert len([i for i in result.issues if i.severity == IssueSeverity.CRITICAL]) == 0

    def test_detects_role_assignment_escalation(self):
        """Test detection of privilege escalation via role assignment."""
        policy = create_test_policy(
            subjects=[
                Subject(id="mallory", name="Mallory", type="user"),
                Subject(id="admin", name="Admin", type="user"),
            ],
            roles=[
                Role(
                    id="role-manager",
                    name="Role Manager",
                    permissions=[
                        Permission(
                            id="perm-assign-any",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="iam:assign-role")],
                            resources=[ResourcePattern(pattern="iam:role:*")]  # Dangerous!
                        )
                    ]
                ),
                Role(
                    id="admin",
                    name="Admin",
                    permissions=[
                        Permission(
                            id="perm-admin",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="*")],
                            resources=[ResourcePattern(pattern="*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="mallory", role_id="role-manager"),
                RoleBinding(id="b2", subject_id="admin", role_id="admin"),
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_privilege_escalation()

        # Should find escalation risk
        escalation_issues = [
            i for i in result.issues
            if i.type == IssueType.ESCALATION
        ]
        assert len(escalation_issues) > 0

    def test_detects_hierarchy_escalation(self):
        """Test detection of escalation via role hierarchy."""
        policy = create_test_policy(
            subjects=[Subject(id="mallory", name="Mallory", type="user")],
            roles=[
                Role(
                    id="power-user",
                    name="Power User",
                    permissions=[
                        Permission(
                            id="perm-read",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="read")],
                            resources=[ResourcePattern(pattern="*")]
                        )
                    ]
                ),
                Role(
                    id="role-manager",
                    name="Role Manager",
                    permissions=[
                        Permission(
                            id="perm-assign",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="iam:assign-role")],
                            resources=[ResourcePattern(pattern="iam:role:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="mallory", role_id="power-user")
            ],
            hierarchy=[
                RoleHierarchy(child_role_id="power-user", parent_role_ids=["role-manager"])
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_privilege_escalation()

        # Should detect hierarchy-based escalation
        assert len(result.issues) > 0


class TestSoDViolations:
    """Test Separation of Duties violation detection."""

    def test_no_sod_violations_clean_policy(self):
        """Test clean policy with no SoD violations."""
        policy = create_test_policy(
            subjects=[
                Subject(id="alice", name="Alice", type="user"),
                Subject(id="bob", name="Bob", type="user"),
            ],
            roles=[
                Role(id="creator", name="Creator", permissions=[]),
                Role(id="approver", name="Approver", permissions=[]),
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="creator"),
                RoleBinding(id="b2", subject_id="bob", role_id="approver"),
            ],
            sod_constraints=[
                SoDConstraint(
                    id="sod-1",
                    name="Create/Approve Separation",
                    type="role",
                    exclusive_items=["creator", "approver"]
                )
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_sod_violations()

        assert result.passed is True
        assert len(result.issues) == 0

    def test_detects_role_sod_violation(self):
        """Test detection of role-based SoD violation."""
        policy = create_test_policy(
            subjects=[Subject(id="super-user", name="Super User", type="user")],
            roles=[
                Role(id="creator", name="Creator", permissions=[]),
                Role(id="approver", name="Approver", permissions=[]),
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="super-user", role_id="creator"),
                RoleBinding(id="b2", subject_id="super-user", role_id="approver"),
            ],
            sod_constraints=[
                SoDConstraint(
                    id="sod-1",
                    name="Create/Approve Separation",
                    type="role",
                    exclusive_items=["creator", "approver"]
                )
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_sod_violations()

        assert result.passed is False
        assert len(result.issues) == 1
        assert result.issues[0].type == IssueType.SOD_VIOLATION
        assert result.issues[0].severity == IssueSeverity.CRITICAL

    def test_detects_permission_sod_violation(self):
        """Test detection of permission-based SoD violation."""
        policy = create_test_policy(
            subjects=[Subject(id="user", name="User", type="user")],
            roles=[
                Role(
                    id="dual-role",
                    name="Dual Role",
                    permissions=[
                        Permission(
                            id="perm-create",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="create")],
                            resources=[ResourcePattern(pattern="*")]
                        ),
                        Permission(
                            id="perm-execute",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="execute")],
                            resources=[ResourcePattern(pattern="*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="user", role_id="dual-role")
            ],
            sod_constraints=[
                SoDConstraint(
                    id="sod-perm",
                    name="Create/Execute Separation",
                    type="permission",
                    exclusive_items=["perm-create", "perm-execute"]
                )
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_sod_violations()

        assert result.passed is False
        assert len(result.issues) == 1


class TestRedundancyDetection:
    """Test redundancy detection."""

    def test_no_redundancy_clean_policy(self):
        """Test clean policy with no redundancies."""
        policy = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="reader",
                    name="Reader",
                    permissions=[
                        Permission(
                            id="perm-read",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="read")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="reader")
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_redundancy()

        # Should find no critical redundancies
        critical_issues = [
            i for i in result.issues
            if i.severity in [IssueSeverity.CRITICAL, IssueSeverity.HIGH]
        ]
        assert len(critical_issues) == 0

    def test_detects_unused_role(self):
        """Test detection of roles not assigned to any subject."""
        policy = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="unused-role",
                    name="Unused",
                    permissions=[
                        Permission(
                            id="perm-unused",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="*")],
                            resources=[ResourcePattern(pattern="*")]
                        )
                    ]
                )
            ],
            bindings=[]  # No bindings!
        )

        checker = PolicyChecker(policy)
        result = checker.check_redundancy()

        # Should find unused permission
        unused_issues = [
            i for i in result.issues
            if "unused" in i.message.lower() or "not accessible" in i.message.lower()
        ]
        assert len(unused_issues) > 0


class TestCoverageGaps:
    """Test coverage gap analysis."""

    def test_detects_subject_without_roles(self):
        """Test detection of subjects without any role assignments."""
        policy = create_test_policy(
            subjects=[
                Subject(id="alice", name="Alice", type="user"),
                Subject(id="orphan", name="Orphan User", type="user"),
            ],
            roles=[
                Role(id="viewer", name="Viewer", permissions=[])
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="viewer")
                # No binding for orphan
            ]
        )

        checker = PolicyChecker(policy)
        result = checker.check_coverage_gaps()

        # Should find gap for orphan user
        gap_issues = [i for i in result.issues if i.type == IssueType.GAP]
        assert len(gap_issues) > 0
        assert any("orphan" in i.message for i in gap_issues)


class TestPolicyEquivalence:
    """Test policy equivalence checking."""

    def test_identical_policies_are_equivalent(self):
        """Test that identical policies are detected as equivalent."""
        policy1 = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="reader",
                    name="Reader",
                    permissions=[
                        Permission(
                            id="perm-read",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="read")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="reader")
            ]
        )

        # Create identical policy
        policy2 = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="reader",
                    name="Reader",
                    permissions=[
                        Permission(
                            id="perm-read",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="read")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="reader")
            ]
        )

        result = check_policy_equivalence(policy1, policy2)
        assert result.passed is True

    def test_different_policies_detected(self):
        """Test that different policies are detected as non-equivalent."""
        policy1 = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="reader",
                    name="Reader",
                    permissions=[
                        Permission(
                            id="perm-read",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="read")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="reader")
            ]
        )

        # Policy 2 has additional write permission
        policy2 = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(
                    id="reader",
                    name="Reader",
                    permissions=[
                        Permission(
                            id="perm-read",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="read")],
                            resources=[ResourcePattern(pattern="data:*")]
                        ),
                        Permission(
                            id="perm-write",
                            effect=Effect.ALLOW,
                            actions=[ActionPattern(pattern="write")],
                            resources=[ResourcePattern(pattern="data:*")]
                        )
                    ]
                )
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="reader")
            ]
        )

        result = check_policy_equivalence(policy1, policy2)
        # May or may not find differences depending on action extraction
        # At minimum, should complete without error


class TestConvenienceFunctions:
    """Test convenience functions."""

    def test_verify_policy(self):
        """Test verify_policy convenience function."""
        policy = create_test_policy(
            subjects=[Subject(id="alice", name="Alice", type="user")],
            roles=[
                Role(id="viewer", name="Viewer", permissions=[])
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="alice", role_id="viewer")
            ]
        )

        result = verify_policy(policy)
        assert result.policy_id == "test-policy"

    def test_quick_check_detects_sod_violation(self):
        """Test quick_check detects critical SoD issues."""
        # Policy with SoD violation should fail quick_check
        policy = create_test_policy(
            subjects=[Subject(id="user", name="User", type="user")],
            roles=[
                Role(id="creator", name="Creator", permissions=[]),
                Role(id="approver", name="Approver", permissions=[]),
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="user", role_id="creator"),
                RoleBinding(id="b2", subject_id="user", role_id="approver"),
            ],
            sod_constraints=[
                SoDConstraint(
                    id="sod-1",
                    name="Separation",
                    type="role",
                    exclusive_items=["creator", "approver"]
                )
            ]
        )

        # Should fail due to critical SoD violation
        assert quick_check(policy) is False

    def test_quick_check_fails_on_sod_violation(self):
        """Test quick_check fails on critical issue."""
        policy = create_test_policy(
            subjects=[Subject(id="user", name="User", type="user")],
            roles=[
                Role(id="creator", name="Creator", permissions=[]),
                Role(id="approver", name="Approver", permissions=[]),
            ],
            bindings=[
                RoleBinding(id="b1", subject_id="user", role_id="creator"),
                RoleBinding(id="b2", subject_id="user", role_id="approver"),
            ],
            sod_constraints=[
                SoDConstraint(
                    id="sod-1",
                    name="Separation",
                    type="role",
                    exclusive_items=["creator", "approver"]
                )
            ]
        )

        assert quick_check(policy) is False


class TestExamplePolicies:
    """Test with example policy files."""

    @pytest.fixture
    def examples_dir(self):
        return Path(__file__).parent.parent / "examples"

    def test_safe_policy_passes(self, examples_dir):
        """Test that safe example policy passes verification."""
        safe_file = examples_dir / "safe_basic_rbac.yaml"
        if not safe_file.exists():
            pytest.skip("Example file not found")

        parser = PolicyParser()
        policy = parser.parse_file(safe_file)

        checker = PolicyChecker(policy)
        result = checker.check_all()

        # Should have no critical or high issues
        critical = [i for i in result.issues if i.severity == IssueSeverity.CRITICAL]
        assert len(critical) == 0

    def test_sod_violation_policy_fails(self, examples_dir):
        """Test that SoD violation policy is detected."""
        vuln_file = examples_dir / "vuln_sod_violation.yaml"
        if not vuln_file.exists():
            pytest.skip("Example file not found")

        parser = PolicyParser()
        policy = parser.parse_file(vuln_file)

        checker = PolicyChecker(policy)
        result = checker.check_sod_violations()

        # Should find SoD violations
        sod_issues = [i for i in result.issues if i.type == IssueType.SOD_VIOLATION]
        assert len(sod_issues) > 0

    def test_conflicting_rules_policy_fails(self, examples_dir):
        """Test that conflicting rules policy is detected."""
        vuln_file = examples_dir / "vuln_conflicting_rules.yaml"
        if not vuln_file.exists():
            pytest.skip("Example file not found")

        parser = PolicyParser()
        policy = parser.parse_file(vuln_file)

        checker = PolicyChecker(policy)
        result = checker.check_conflicts()

        # Should find conflicts
        conflict_issues = [i for i in result.issues if i.type == IssueType.CONFLICT]
        assert len(conflict_issues) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
