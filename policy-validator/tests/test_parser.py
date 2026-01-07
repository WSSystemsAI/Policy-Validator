"""
Tests for policy parser.
"""

import pytest
import sys
import tempfile
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from parser import PolicyParser, PolicyParseError
from models import Effect, MatchType


class TestPolicyParser:
    """Test PolicyParser class."""

    def test_parse_minimal_yaml(self):
        """Test parsing minimal YAML policy."""
        yaml_content = """
policy:
  id: test-policy
  name: Test Policy
  version: "1.0"
"""
        parser = PolicyParser()
        policy = parser.parse_string(yaml_content)

        assert policy.id == "test-policy"
        assert policy.name == "Test Policy"
        assert policy.version == "1.0"

    def test_parse_with_subjects(self):
        """Test parsing policy with subjects."""
        yaml_content = """
policy:
  id: test
  name: Test
  version: "1.0"

subjects:
  - id: alice
    name: Alice Smith
    type: user
  - id: bob
    name: Bob Jones
    type: service_account
    attributes:
      department: engineering
"""
        parser = PolicyParser()
        policy = parser.parse_string(yaml_content)

        assert len(policy.subjects) == 2
        assert policy.subjects[0].id == "alice"
        assert policy.subjects[0].type == "user"
        assert policy.subjects[1].id == "bob"
        assert policy.subjects[1].attributes["department"] == "engineering"

    def test_parse_with_roles(self):
        """Test parsing policy with roles and permissions."""
        yaml_content = """
policy:
  id: test
  name: Test
  version: "1.0"

roles:
  - id: viewer
    name: Viewer Role
    permissions:
      - id: perm-read
        effect: allow
        actions:
          - pattern: read
          - pattern: list
        resources:
          - pattern: "data:*"
            match_type: wildcard
"""
        parser = PolicyParser()
        policy = parser.parse_string(yaml_content)

        assert len(policy.roles) == 1
        role = policy.roles[0]
        assert role.id == "viewer"
        assert len(role.permissions) == 1

        perm = role.permissions[0]
        assert perm.effect == Effect.ALLOW
        assert len(perm.actions) == 2
        assert perm.resources[0].match_type == MatchType.WILDCARD

    def test_parse_deny_permission(self):
        """Test parsing deny permission."""
        yaml_content = """
policy:
  id: test
  name: Test
  version: "1.0"

roles:
  - id: restricted
    name: Restricted
    permissions:
      - id: perm-deny
        effect: deny
        actions:
          - pattern: delete
        resources:
          - pattern: "*"
"""
        parser = PolicyParser()
        policy = parser.parse_string(yaml_content)

        perm = policy.roles[0].permissions[0]
        assert perm.effect == Effect.DENY

    def test_parse_role_bindings(self):
        """Test parsing role bindings."""
        yaml_content = """
policy:
  id: test
  name: Test
  version: "1.0"

subjects:
  - id: alice
    name: Alice
    type: user

roles:
  - id: admin
    name: Admin
    permissions: []

role_bindings:
  - id: alice-admin
    subject_id: alice
    role_id: admin
"""
        parser = PolicyParser()
        policy = parser.parse_string(yaml_content)

        assert len(policy.role_bindings) == 1
        binding = policy.role_bindings[0]
        assert binding.subject_id == "alice"
        assert binding.role_id == "admin"

    def test_parse_role_hierarchy(self):
        """Test parsing role hierarchy."""
        yaml_content = """
policy:
  id: test
  name: Test
  version: "1.0"

roles:
  - id: viewer
    name: Viewer
    permissions: []
  - id: editor
    name: Editor
    permissions: []

role_hierarchy:
  - child_role_id: editor
    parent_role_ids:
      - viewer
"""
        parser = PolicyParser()
        policy = parser.parse_string(yaml_content)

        assert len(policy.role_hierarchy) == 1
        hier = policy.role_hierarchy[0]
        assert hier.child_role_id == "editor"
        assert "viewer" in hier.parent_role_ids

    def test_parse_sod_constraints(self):
        """Test parsing SoD constraints."""
        yaml_content = """
policy:
  id: test
  name: Test
  version: "1.0"

roles:
  - id: creator
    name: Creator
    permissions: []
  - id: approver
    name: Approver
    permissions: []

sod_constraints:
  - id: sod-create-approve
    name: Creation/Approval Separation
    type: role
    exclusive_items:
      - creator
      - approver
    description: Prevent self-approval
"""
        parser = PolicyParser()
        policy = parser.parse_string(yaml_content)

        assert len(policy.sod_constraints) == 1
        sod = policy.sod_constraints[0]
        assert sod.type == "role"
        assert "creator" in sod.exclusive_items
        assert "approver" in sod.exclusive_items

    def test_parse_json(self):
        """Test parsing JSON format."""
        json_content = """
{
    "policy": {
        "id": "json-policy",
        "name": "JSON Policy",
        "version": "1.0"
    },
    "subjects": [
        {"id": "alice", "name": "Alice", "type": "user"}
    ]
}
"""
        parser = PolicyParser()
        policy = parser.parse_string(json_content, file_format="json")

        assert policy.id == "json-policy"
        assert len(policy.subjects) == 1

    def test_parse_file(self):
        """Test parsing from file."""
        yaml_content = """
policy:
  id: file-test
  name: File Test
  version: "1.0"
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write(yaml_content)
            f.flush()

            parser = PolicyParser()
            policy = parser.parse_file(f.name)

            assert policy.id == "file-test"

    def test_parse_missing_policy_section_uses_defaults(self):
        """Test that missing policy section uses defaults."""
        yaml_content = """
subjects:
  - id: alice
    name: Alice
    type: user
"""
        parser = PolicyParser()
        # Parser allows missing policy section with defaults
        policy = parser.parse_string(yaml_content)
        assert policy.id == "unnamed-policy"
        assert len(policy.subjects) == 1

    def test_parse_missing_version_uses_default(self):
        """Test that missing version uses default."""
        yaml_content = """
policy:
  id: test
  name: Test
"""
        parser = PolicyParser()
        # Parser allows missing version with default
        policy = parser.parse_string(yaml_content)
        assert policy.id == "test"
        assert policy.version == "1.0"  # Default

    def test_parse_invalid_effect(self):
        """Test error on invalid permission effect."""
        yaml_content = """
policy:
  id: test
  name: Test
  version: "1.0"

roles:
  - id: bad
    name: Bad
    permissions:
      - id: perm-bad
        effect: invalid
        actions:
          - pattern: read
        resources:
          - pattern: "*"
"""
        parser = PolicyParser()
        with pytest.raises(PolicyParseError) as exc_info:
            parser.parse_string(yaml_content)

        assert "effect" in str(exc_info.value).lower()


class TestParserStrictMode:
    """Test parser strict mode."""

    def test_strict_mode_warns_on_unknown_fields(self):
        """Test strict mode warns on unknown fields."""
        yaml_content = """
policy:
  id: test
  name: Test
  version: "1.0"
  unknown_field: should_warn

subjects:
  - id: alice
    name: Alice
    type: user
    extra_field: also_warn
"""
        parser = PolicyParser(strict=True)
        # Should not raise, but would log warnings
        policy = parser.parse_string(yaml_content)
        assert policy.id == "test"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
