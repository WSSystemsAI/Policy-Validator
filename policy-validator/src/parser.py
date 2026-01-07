"""
Policy-as-Code Validator - Parser Module

Parses YAML and JSON policy files into internal data models.
Handles validation of input structure and provides helpful error messages.
"""

import json
import logging
from pathlib import Path
from typing import Any

import yaml

try:
    from .models import (
        ActionPattern,
        Condition,
        CriticalResource,
        Effect,
        MatchType,
        Permission,
        Policy,
        ResourcePattern,
        Role,
        RoleBinding,
        RoleHierarchy,
        SoDConstraint,
        Subject,
    )
except ImportError:
    from models import (
        ActionPattern,
        Condition,
        CriticalResource,
        Effect,
        MatchType,
        Permission,
        Policy,
        ResourcePattern,
        Role,
        RoleBinding,
        RoleHierarchy,
        SoDConstraint,
        Subject,
    )

logger = logging.getLogger(__name__)


class PolicyParseError(Exception):
    """Raised when policy parsing fails."""

    def __init__(self, message: str, path: str = "", line: int = 0):
        self.message = message
        self.path = path
        self.line = line
        super().__init__(self._format_message())

    def _format_message(self) -> str:
        if self.path and self.line:
            return f"{self.path}:{self.line}: {self.message}"
        elif self.path:
            return f"{self.path}: {self.message}"
        return self.message


class PolicyParser:
    """
    Parses policy files (YAML/JSON) into Policy objects.

    Usage:
        parser = PolicyParser()
        policy = parser.parse_file("policy.yaml")
        # or
        policy = parser.parse_string(yaml_content, format="yaml")
    """

    def __init__(self, strict: bool = True):
        """
        Initialize parser.

        Args:
            strict: If True, fail on unknown fields. If False, ignore them.
        """
        self.strict = strict
        self._known_fields = {
            "policy": {"id", "name", "version", "metadata"},
            "subject": {"id", "name", "type", "attributes"},
            "role": {"id", "name", "description", "permissions", "metadata"},
            "permission": {
                "id", "effect", "actions", "resources",
                "conditions", "description", "priority"
            },
            "action_pattern": {"pattern", "match_type"},
            "resource_pattern": {"pattern", "match_type"},
            "condition": {"attribute", "operator", "value"},
            "role_binding": {"id", "subject_id", "role_id", "scope", "conditions"},
            "role_hierarchy": {"child_role_id", "parent_role_ids"},
            "sod_constraint": {"id", "name", "type", "exclusive_items", "description"},
            "critical_resource": {"resource_pattern", "required_actions", "description"},
        }

    def parse_file(self, file_path: str | Path) -> Policy:
        """
        Parse a policy file.

        Args:
            file_path: Path to YAML or JSON file

        Returns:
            Parsed Policy object

        Raises:
            PolicyParseError: If parsing fails
            FileNotFoundError: If file doesn't exist
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Policy file not found: {path}")

        content = path.read_text(encoding="utf-8")
        file_format = self._detect_format(path)

        return self.parse_string(content, file_format, str(path))

    def parse_string(
        self,
        content: str,
        file_format: str = "yaml",
        source: str = "<string>"
    ) -> Policy:
        """
        Parse policy from string content.

        Args:
            content: YAML or JSON string
            file_format: "yaml" or "json"
            source: Source identifier for error messages

        Returns:
            Parsed Policy object

        Raises:
            PolicyParseError: If parsing fails
        """
        try:
            if file_format == "yaml":
                data = yaml.safe_load(content)
            elif file_format == "json":
                data = json.loads(content)
            else:
                raise PolicyParseError(f"Unknown format: {file_format}", source)
        except yaml.YAMLError as e:
            raise PolicyParseError(f"YAML parse error: {e}", source)
        except json.JSONDecodeError as e:
            raise PolicyParseError(f"JSON parse error: {e}", source)

        if not isinstance(data, dict):
            raise PolicyParseError("Policy must be a mapping/object", source)

        return self._parse_policy(data, source)

    def _detect_format(self, path: Path) -> str:
        """Detect file format from extension."""
        suffix = path.suffix.lower()
        if suffix in (".yaml", ".yml"):
            return "yaml"
        elif suffix == ".json":
            return "json"
        else:
            # Default to YAML
            return "yaml"

    def _parse_policy(self, data: dict, source: str) -> Policy:
        """Parse top-level policy structure."""
        # Get policy metadata
        policy_info = data.get("policy", {})

        policy_id = policy_info.get("id", "unnamed-policy")
        policy_name = policy_info.get("name", policy_id)
        policy_version = policy_info.get("version", "1.0")
        policy_metadata = policy_info.get("metadata", {})

        # Parse each section
        subjects = self._parse_subjects(data.get("subjects", []), source)
        roles = self._parse_roles(data.get("roles", []), source)
        role_bindings = self._parse_role_bindings(data.get("role_bindings", []), source)
        role_hierarchy = self._parse_role_hierarchy(data.get("role_hierarchy", []), source)
        sod_constraints = self._parse_sod_constraints(data.get("sod_constraints", []), source)
        critical_resources = self._parse_critical_resources(
            data.get("critical_resources", []), source
        )

        policy = Policy(
            id=policy_id,
            name=policy_name,
            version=policy_version,
            subjects=subjects,
            roles=roles,
            role_bindings=role_bindings,
            role_hierarchy=role_hierarchy,
            sod_constraints=sod_constraints,
            critical_resources=critical_resources,
            metadata=policy_metadata,
        )

        # Validate the parsed policy
        errors = policy.validate()
        if errors:
            error_msg = "Policy validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
            raise PolicyParseError(error_msg, source)

        return policy

    def _parse_subjects(self, subjects_data: list, source: str) -> list[Subject]:
        """Parse subjects list."""
        subjects = []
        for i, subj_data in enumerate(subjects_data):
            if not isinstance(subj_data, dict):
                raise PolicyParseError(
                    f"Subject {i} must be a mapping", source
                )

            self._check_unknown_fields(subj_data, "subject", source, f"subjects[{i}]")

            if "id" not in subj_data:
                raise PolicyParseError(f"Subject {i} missing required 'id'", source)

            subjects.append(Subject(
                id=subj_data["id"],
                name=subj_data.get("name", subj_data["id"]),
                type=subj_data.get("type", "user"),
                attributes=subj_data.get("attributes", {}),
            ))

        return subjects

    def _parse_roles(self, roles_data: list, source: str) -> list[Role]:
        """Parse roles list."""
        roles = []
        for i, role_data in enumerate(roles_data):
            if not isinstance(role_data, dict):
                raise PolicyParseError(f"Role {i} must be a mapping", source)

            self._check_unknown_fields(role_data, "role", source, f"roles[{i}]")

            if "id" not in role_data:
                raise PolicyParseError(f"Role {i} missing required 'id'", source)

            permissions = self._parse_permissions(
                role_data.get("permissions", []),
                source,
                f"roles[{i}]"
            )

            roles.append(Role(
                id=role_data["id"],
                name=role_data.get("name", role_data["id"]),
                permissions=permissions,
                description=role_data.get("description", ""),
                metadata=role_data.get("metadata", {}),
            ))

        return roles

    def _parse_permissions(
        self,
        perms_data: list,
        source: str,
        context: str
    ) -> list[Permission]:
        """Parse permissions list."""
        permissions = []
        for i, perm_data in enumerate(perms_data):
            if not isinstance(perm_data, dict):
                raise PolicyParseError(
                    f"{context}.permissions[{i}] must be a mapping", source
                )

            self._check_unknown_fields(
                perm_data, "permission", source, f"{context}.permissions[{i}]"
            )

            if "id" not in perm_data:
                raise PolicyParseError(
                    f"{context}.permissions[{i}] missing required 'id'", source
                )

            # Parse effect
            effect_str = perm_data.get("effect", "allow").lower()
            try:
                effect = Effect(effect_str)
            except ValueError:
                raise PolicyParseError(
                    f"{context}.permissions[{i}]: Invalid effect '{effect_str}'. "
                    f"Must be 'allow' or 'deny'",
                    source
                )

            # Parse actions
            actions = self._parse_patterns(
                perm_data.get("actions", []),
                ActionPattern,
                source,
                f"{context}.permissions[{i}].actions"
            )
            if not actions:
                raise PolicyParseError(
                    f"{context}.permissions[{i}] requires at least one action", source
                )

            # Parse resources
            resources = self._parse_patterns(
                perm_data.get("resources", []),
                ResourcePattern,
                source,
                f"{context}.permissions[{i}].resources"
            )
            if not resources:
                raise PolicyParseError(
                    f"{context}.permissions[{i}] requires at least one resource", source
                )

            # Parse conditions
            conditions = self._parse_conditions(
                perm_data.get("conditions", []),
                source,
                f"{context}.permissions[{i}].conditions"
            )

            permissions.append(Permission(
                id=perm_data["id"],
                effect=effect,
                actions=actions,
                resources=resources,
                conditions=conditions,
                description=perm_data.get("description", ""),
                priority=perm_data.get("priority", 0),
            ))

        return permissions

    def _parse_patterns(
        self,
        patterns_data: list,
        pattern_class: type,
        source: str,
        context: str
    ) -> list:
        """Parse action or resource patterns."""
        patterns = []
        for i, pat_data in enumerate(patterns_data):
            if isinstance(pat_data, str):
                # Simple string pattern
                patterns.append(pattern_class(
                    pattern=pat_data,
                    match_type=MatchType.WILDCARD
                ))
            elif isinstance(pat_data, dict):
                # Full pattern specification
                if "pattern" not in pat_data:
                    raise PolicyParseError(
                        f"{context}[{i}] missing required 'pattern'", source
                    )

                match_type_str = pat_data.get("match_type", "wildcard").lower()
                try:
                    match_type = MatchType(match_type_str)
                except ValueError:
                    raise PolicyParseError(
                        f"{context}[{i}]: Invalid match_type '{match_type_str}'", source
                    )

                patterns.append(pattern_class(
                    pattern=pat_data["pattern"],
                    match_type=match_type
                ))
            else:
                raise PolicyParseError(
                    f"{context}[{i}] must be a string or mapping", source
                )

        return patterns

    def _parse_conditions(
        self,
        conditions_data: list,
        source: str,
        context: str
    ) -> list[Condition]:
        """Parse conditions list."""
        conditions = []
        for i, cond_data in enumerate(conditions_data):
            if not isinstance(cond_data, dict):
                raise PolicyParseError(
                    f"{context}[{i}] must be a mapping", source
                )

            self._check_unknown_fields(cond_data, "condition", source, f"{context}[{i}]")

            required = {"attribute", "operator", "value"}
            missing = required - set(cond_data.keys())
            if missing:
                raise PolicyParseError(
                    f"{context}[{i}] missing required fields: {missing}", source
                )

            conditions.append(Condition(
                attribute=cond_data["attribute"],
                operator=cond_data["operator"],
                value=cond_data["value"],
            ))

        return conditions

    def _parse_role_bindings(
        self,
        bindings_data: list,
        source: str
    ) -> list[RoleBinding]:
        """Parse role bindings list."""
        bindings = []
        for i, bind_data in enumerate(bindings_data):
            if not isinstance(bind_data, dict):
                raise PolicyParseError(
                    f"role_bindings[{i}] must be a mapping", source
                )

            self._check_unknown_fields(
                bind_data, "role_binding", source, f"role_bindings[{i}]"
            )

            required = {"subject_id", "role_id"}
            missing = required - set(bind_data.keys())
            if missing:
                raise PolicyParseError(
                    f"role_bindings[{i}] missing required fields: {missing}", source
                )

            # Generate ID if not provided
            binding_id = bind_data.get(
                "id",
                f"binding-{bind_data['subject_id']}-{bind_data['role_id']}"
            )

            conditions = self._parse_conditions(
                bind_data.get("conditions", []),
                source,
                f"role_bindings[{i}].conditions"
            )

            bindings.append(RoleBinding(
                id=binding_id,
                subject_id=bind_data["subject_id"],
                role_id=bind_data["role_id"],
                scope=bind_data.get("scope", "*"),
                conditions=conditions,
            ))

        return bindings

    def _parse_role_hierarchy(
        self,
        hierarchy_data: list,
        source: str
    ) -> list[RoleHierarchy]:
        """Parse role hierarchy list."""
        hierarchies = []
        for i, hier_data in enumerate(hierarchy_data):
            if not isinstance(hier_data, dict):
                raise PolicyParseError(
                    f"role_hierarchy[{i}] must be a mapping", source
                )

            self._check_unknown_fields(
                hier_data, "role_hierarchy", source, f"role_hierarchy[{i}]"
            )

            required = {"child_role_id", "parent_role_ids"}
            missing = required - set(hier_data.keys())
            if missing:
                raise PolicyParseError(
                    f"role_hierarchy[{i}] missing required fields: {missing}", source
                )

            parent_ids = hier_data["parent_role_ids"]
            if not isinstance(parent_ids, list):
                parent_ids = [parent_ids]

            hierarchies.append(RoleHierarchy(
                child_role_id=hier_data["child_role_id"],
                parent_role_ids=parent_ids,
            ))

        return hierarchies

    def _parse_sod_constraints(
        self,
        sod_data: list,
        source: str
    ) -> list[SoDConstraint]:
        """Parse separation of duties constraints."""
        constraints = []
        for i, sod in enumerate(sod_data):
            if not isinstance(sod, dict):
                raise PolicyParseError(
                    f"sod_constraints[{i}] must be a mapping", source
                )

            self._check_unknown_fields(
                sod, "sod_constraint", source, f"sod_constraints[{i}]"
            )

            required = {"id", "type", "exclusive_items"}
            missing = required - set(sod.keys())
            if missing:
                raise PolicyParseError(
                    f"sod_constraints[{i}] missing required fields: {missing}", source
                )

            if sod["type"] not in ("role", "permission"):
                raise PolicyParseError(
                    f"sod_constraints[{i}]: type must be 'role' or 'permission'", source
                )

            if len(sod["exclusive_items"]) < 2:
                raise PolicyParseError(
                    f"sod_constraints[{i}]: exclusive_items must have at least 2 items",
                    source
                )

            constraints.append(SoDConstraint(
                id=sod["id"],
                name=sod.get("name", sod["id"]),
                type=sod["type"],
                exclusive_items=sod["exclusive_items"],
                description=sod.get("description", ""),
            ))

        return constraints

    def _parse_critical_resources(
        self,
        resources_data: list,
        source: str
    ) -> list[CriticalResource]:
        """Parse critical resources list."""
        resources = []
        for i, res_data in enumerate(resources_data):
            if not isinstance(res_data, dict):
                raise PolicyParseError(
                    f"critical_resources[{i}] must be a mapping", source
                )

            if "resource_pattern" not in res_data:
                raise PolicyParseError(
                    f"critical_resources[{i}] missing required 'resource_pattern'",
                    source
                )

            # Parse resource pattern
            pat_data = res_data["resource_pattern"]
            if isinstance(pat_data, str):
                resource_pattern = ResourcePattern(
                    pattern=pat_data,
                    match_type=MatchType.WILDCARD
                )
            elif isinstance(pat_data, dict):
                match_type_str = pat_data.get("match_type", "wildcard").lower()
                try:
                    match_type = MatchType(match_type_str)
                except ValueError:
                    raise PolicyParseError(
                        f"critical_resources[{i}]: Invalid match_type", source
                    )
                resource_pattern = ResourcePattern(
                    pattern=pat_data.get("pattern", "*"),
                    match_type=match_type
                )
            else:
                raise PolicyParseError(
                    f"critical_resources[{i}].resource_pattern must be string or mapping",
                    source
                )

            resources.append(CriticalResource(
                resource_pattern=resource_pattern,
                required_actions=res_data.get("required_actions", []),
                description=res_data.get("description", ""),
            ))

        return resources

    def _check_unknown_fields(
        self,
        data: dict,
        schema_type: str,
        source: str,
        context: str
    ) -> None:
        """Check for unknown fields if in strict mode."""
        if not self.strict:
            return

        known = self._known_fields.get(schema_type, set())
        unknown = set(data.keys()) - known

        if unknown:
            logger.warning(
                f"{source}: {context} has unknown fields: {unknown}"
            )


def parse_policy_file(file_path: str | Path, strict: bool = True) -> Policy:
    """
    Convenience function to parse a policy file.

    Args:
        file_path: Path to policy file
        strict: Whether to warn about unknown fields

    Returns:
        Parsed Policy object
    """
    parser = PolicyParser(strict=strict)
    return parser.parse_file(file_path)


def parse_policy_string(
    content: str,
    file_format: str = "yaml",
    strict: bool = True
) -> Policy:
    """
    Convenience function to parse policy from string.

    Args:
        content: Policy content as string
        file_format: "yaml" or "json"
        strict: Whether to warn about unknown fields

    Returns:
        Parsed Policy object
    """
    parser = PolicyParser(strict=strict)
    return parser.parse_string(content, file_format)
