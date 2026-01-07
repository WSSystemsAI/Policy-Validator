"""
Policy-as-Code Validator - Z3 Translator Module

Translates policy models into Z3 SMT formulas for formal verification.
This is the core engine that enables proving properties about access control policies.

Key Concepts:
    - Each subject, role, action, resource becomes a Z3 constant
    - Role assignments are encoded as Boolean variables
    - Permissions are encoded as implications: has_role => can_perform_action_on_resource
    - We prove safety by showing bad states are unsatisfiable (UNSAT)

Z3 Encoding Strategy:
    1. Enumerate all subjects, roles, actions, resources
    2. Create Boolean vars for: has_role[subject][role], can_do[subject][action][resource]
    3. Encode role bindings as assertions: has_role[s][r] = True for each binding
    4. Encode role hierarchy: has_role[s][child] => has_role[s][parent]
    5. Encode permissions as: has_role[s][r] && permission_allows => can_do[s][a][res]
    6. Encode deny rules as: has_role[s][r] && permission_denies => NOT can_do[s][a][res]
    7. For conflict check: Find s,a,r where ALLOW and DENY both apply
"""

import logging
from dataclasses import dataclass, field
from typing import Any

from z3 import (
    And,
    Bool,
    BoolRef,
    Implies,
    Not,
    Or,
    Solver,
    is_true,
    sat,
    unsat,
)

try:
    from .models import Effect, MatchType, Permission, Policy, Role
except ImportError:
    from models import Effect, MatchType, Permission, Policy, Role

logger = logging.getLogger(__name__)


@dataclass
class Z3PolicyModel:
    """
    Z3 encoding of a policy.

    Contains all Z3 variables and constraints representing the policy.
    Used by checkers to perform verification queries.
    """
    policy: Policy

    # Domain elements (concrete strings)
    subjects: list[str] = field(default_factory=list)
    roles: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    resources: list[str] = field(default_factory=list)

    # Z3 Boolean variables
    # has_role[subject_id][role_id] = Bool
    has_role: dict[str, dict[str, BoolRef]] = field(default_factory=dict)

    # permission_applies[permission_id][subject_id] = Bool
    permission_applies: dict[str, dict[str, BoolRef]] = field(default_factory=dict)

    # can_do[subject_id][action][resource] = Bool
    can_do: dict[str, dict[str, dict[str, BoolRef]]] = field(default_factory=dict)

    # allow_rule[subject_id][action][resource] = Bool (exists an allow rule)
    allow_rule: dict[str, dict[str, dict[str, BoolRef]]] = field(default_factory=dict)

    # deny_rule[subject_id][action][resource] = Bool (exists a deny rule)
    deny_rule: dict[str, dict[str, dict[str, BoolRef]]] = field(default_factory=dict)

    # Base constraints (always true for this policy)
    base_constraints: list[BoolRef] = field(default_factory=list)

    # Role hierarchy constraints
    hierarchy_constraints: list[BoolRef] = field(default_factory=list)

    # Permission constraints
    permission_constraints: list[BoolRef] = field(default_factory=list)

    def get_solver(self) -> Solver:
        """Create a Z3 solver with all policy constraints."""
        solver = Solver()
        for c in self.base_constraints:
            solver.add(c)
        for c in self.hierarchy_constraints:
            solver.add(c)
        for c in self.permission_constraints:
            solver.add(c)
        return solver

    def get_all_constraints(self) -> list[BoolRef]:
        """Get all constraints as a list."""
        return (
            self.base_constraints +
            self.hierarchy_constraints +
            self.permission_constraints
        )


class PolicyTranslator:
    """
    Translates Policy objects into Z3 formulas.

    The translation process:
    1. Extract all unique subjects, roles, actions, resources
    2. Create Z3 Boolean variables for each combination
    3. Encode role bindings as ground truth
    4. Encode role hierarchy as implications
    5. Encode permissions as allow/deny rules
    """

    def __init__(self, expand_wildcards: bool = True):
        """
        Initialize translator.

        Args:
            expand_wildcards: If True, expand wildcard patterns to concrete values.
                              If False, treat wildcards symbolically (less precise but faster).
        """
        self.expand_wildcards = expand_wildcards

    def translate(self, policy: Policy) -> Z3PolicyModel:
        """
        Translate a policy into Z3 formulas.

        Args:
            policy: The policy to translate

        Returns:
            Z3PolicyModel with all variables and constraints
        """
        model = Z3PolicyModel(policy=policy)

        # Step 1: Extract domain elements
        self._extract_domain(policy, model)

        # Step 2: Create Z3 variables
        self._create_variables(model)

        # Step 3: Encode role bindings
        self._encode_role_bindings(policy, model)

        # Step 4: Encode role hierarchy
        self._encode_role_hierarchy(policy, model)

        # Step 5: Encode permissions
        self._encode_permissions(policy, model)

        logger.info(
            f"Translated policy with {len(model.subjects)} subjects, "
            f"{len(model.roles)} roles, {len(model.actions)} actions, "
            f"{len(model.resources)} resources"
        )

        return model

    def _extract_domain(self, policy: Policy, model: Z3PolicyModel) -> None:
        """Extract all unique domain elements from the policy."""
        # Subjects
        model.subjects = [s.id for s in policy.subjects]

        # Roles
        model.roles = [r.id for r in policy.roles]

        # Actions - extract from all permissions
        actions_set = set()
        for role in policy.roles:
            for perm in role.permissions:
                for action_pat in perm.actions:
                    if self.expand_wildcards and action_pat.match_type == MatchType.WILDCARD:
                        # For wildcards like "*", we need to enumerate possible actions
                        # In practice, we use actions mentioned elsewhere in the policy
                        if action_pat.pattern == "*":
                            # Add all actions from the policy
                            actions_set.update(policy.get_all_actions())
                        else:
                            actions_set.add(action_pat.pattern)
                    else:
                        actions_set.add(action_pat.pattern)

        # Add common actions if using wildcards
        if self.expand_wildcards:
            # Ensure we have at least some actions
            if not actions_set:
                actions_set = {"read", "write", "delete", "admin"}

        model.actions = sorted(actions_set)

        # Resources - extract from all permissions
        resources_set = set()
        for role in policy.roles:
            for perm in role.permissions:
                for res_pat in perm.resources:
                    if self.expand_wildcards and res_pat.match_type == MatchType.WILDCARD:
                        if res_pat.pattern == "*":
                            resources_set.update(policy.get_all_resources())
                        else:
                            resources_set.add(res_pat.pattern)
                    else:
                        resources_set.add(res_pat.pattern)

        # Add critical resources
        for crit in policy.critical_resources:
            resources_set.add(crit.resource_pattern.pattern)

        if not resources_set:
            resources_set = {"*"}

        model.resources = sorted(resources_set)

    def _create_variables(self, model: Z3PolicyModel) -> None:
        """Create Z3 Boolean variables for all combinations."""
        # has_role[subject][role]
        for subj in model.subjects:
            model.has_role[subj] = {}
            for role in model.roles:
                var_name = f"has_role_{subj}_{role}"
                model.has_role[subj][role] = Bool(var_name)

        # permission_applies[perm_id][subject]
        for role in model.policy.roles:
            for perm in role.permissions:
                model.permission_applies[perm.id] = {}
                for subj in model.subjects:
                    var_name = f"perm_{perm.id}_applies_{subj}"
                    model.permission_applies[perm.id][subj] = Bool(var_name)

        # can_do, allow_rule, deny_rule
        for subj in model.subjects:
            model.can_do[subj] = {}
            model.allow_rule[subj] = {}
            model.deny_rule[subj] = {}

            for action in model.actions:
                model.can_do[subj][action] = {}
                model.allow_rule[subj][action] = {}
                model.deny_rule[subj][action] = {}

                for resource in model.resources:
                    var_name_can = f"can_do_{subj}_{action}_{resource}"
                    var_name_allow = f"allow_{subj}_{action}_{resource}"
                    var_name_deny = f"deny_{subj}_{action}_{resource}"

                    model.can_do[subj][action][resource] = Bool(var_name_can)
                    model.allow_rule[subj][action][resource] = Bool(var_name_allow)
                    model.deny_rule[subj][action][resource] = Bool(var_name_deny)

    def _encode_role_bindings(self, policy: Policy, model: Z3PolicyModel) -> None:
        """Encode role bindings as ground truth assertions."""
        # First, set all role assignments to False by default
        for subj in model.subjects:
            for role in model.roles:
                # By default, subject doesn't have role (unless explicitly bound)
                pass  # We'll handle this through implications

        # Encode explicit bindings
        for binding in policy.role_bindings:
            subj_id = binding.subject_id
            role_id = binding.role_id

            if subj_id in model.has_role and role_id in model.has_role.get(subj_id, {}):
                # Subject has this role
                model.base_constraints.append(
                    model.has_role[subj_id][role_id]
                )
                logger.debug(f"Encoded binding: {subj_id} has role {role_id}")

    def _encode_role_hierarchy(self, policy: Policy, model: Z3PolicyModel) -> None:
        """
        Encode role hierarchy as implications.

        If child_role inherits from parent_role:
            has_role[s][child] => has_role[s][parent]

        This means having the child role implies having all parent roles.
        """
        for hier in policy.role_hierarchy:
            child_role = hier.child_role_id
            for parent_role in hier.parent_role_ids:
                if child_role not in model.roles or parent_role not in model.roles:
                    continue

                for subj in model.subjects:
                    # has_role[subj][child] => has_role[subj][parent]
                    constraint = Implies(
                        model.has_role[subj][child_role],
                        model.has_role[subj][parent_role]
                    )
                    model.hierarchy_constraints.append(constraint)
                    logger.debug(
                        f"Encoded hierarchy: {child_role} inherits from {parent_role}"
                    )

    def _encode_permissions(self, policy: Policy, model: Z3PolicyModel) -> None:
        """
        Encode permissions as allow/deny rules.

        For each permission P in role R:
            has_role[s][R] && action_matches && resource_matches =>
                allow_rule[s][a][r] (if P.effect == ALLOW)
                deny_rule[s][a][r] (if P.effect == DENY)

        Final access:
            can_do[s][a][r] <=> allow_rule[s][a][r] && NOT deny_rule[s][a][r]
        """
        for role in policy.roles:
            for perm in role.permissions:
                self._encode_single_permission(role, perm, model)

        # Encode final access decision
        for subj in model.subjects:
            for action in model.actions:
                for resource in model.resources:
                    # can_do iff (allow AND NOT deny)
                    allow_var = model.allow_rule[subj][action][resource]
                    deny_var = model.deny_rule[subj][action][resource]
                    can_var = model.can_do[subj][action][resource]

                    # Encode: can_do <=> (allow AND NOT deny)
                    # Which is: (can_do => (allow AND NOT deny)) AND ((allow AND NOT deny) => can_do)
                    model.permission_constraints.append(
                        Implies(can_var, And(allow_var, Not(deny_var)))
                    )
                    model.permission_constraints.append(
                        Implies(And(allow_var, Not(deny_var)), can_var)
                    )

    def _encode_single_permission(
        self,
        role: Role,
        perm: Permission,
        model: Z3PolicyModel
    ) -> None:
        """Encode a single permission rule."""
        role_id = role.id

        for subj in model.subjects:
            for action in model.actions:
                # Check if action matches permission's action patterns
                action_matches = self._action_matches_permission(action, perm)

                for resource in model.resources:
                    # Check if resource matches permission's resource patterns
                    resource_matches = self._resource_matches_permission(resource, perm)

                    if action_matches and resource_matches:
                        # This permission applies to this (action, resource)
                        # If subject has role, then allow/deny rule applies

                        has_role_var = model.has_role[subj][role_id]

                        if perm.effect == Effect.ALLOW:
                            target_var = model.allow_rule[subj][action][resource]
                        else:
                            target_var = model.deny_rule[subj][action][resource]

                        # has_role => rule_applies
                        constraint = Implies(has_role_var, target_var)
                        model.permission_constraints.append(constraint)

                        logger.debug(
                            f"Encoded {perm.effect.value}: {role_id} => "
                            f"{action} on {resource}"
                        )

    def _action_matches_permission(self, action: str, perm: Permission) -> bool:
        """Check if a concrete action matches any of the permission's action patterns."""
        for action_pat in perm.actions:
            if action_pat.matches(action):
                return True
            # Also check if the pattern equals the action (for non-expanded wildcards)
            if action_pat.pattern == action:
                return True
            # Check wildcard
            if action_pat.pattern == "*":
                return True
        return False

    def _resource_matches_permission(self, resource: str, perm: Permission) -> bool:
        """Check if a concrete resource matches any of the permission's resource patterns."""
        for res_pat in perm.resources:
            if res_pat.matches(resource):
                return True
            if res_pat.pattern == resource:
                return True
            if res_pat.pattern == "*":
                return True
        return False


def translate_policy(policy: Policy, expand_wildcards: bool = True) -> Z3PolicyModel:
    """
    Convenience function to translate a policy.

    Args:
        policy: Policy to translate
        expand_wildcards: Whether to expand wildcard patterns

    Returns:
        Z3PolicyModel with all constraints
    """
    translator = PolicyTranslator(expand_wildcards=expand_wildcards)
    return translator.translate(policy)


# =============================================================================
# Helper functions for working with Z3 models
# =============================================================================

def extract_counterexample(
    solver: Solver,
    model: Z3PolicyModel,
    relevant_vars: list[str] = None
) -> dict[str, Any]:
    """
    Extract a human-readable counterexample from a satisfiable Z3 model.

    Args:
        solver: Z3 solver in SAT state
        model: The Z3PolicyModel
        relevant_vars: Optional list of variable name prefixes to include

    Returns:
        Dictionary with counterexample data
    """
    if solver.check() != sat:
        return {}

    z3_model = solver.model()
    counterexample = {
        "subjects": {},
        "access": [],
        "conflicts": [],
    }

    # Extract role assignments
    for subj in model.subjects:
        roles_held = []
        for role in model.roles:
            var = model.has_role[subj][role]
            if z3_model[var] is not None and is_true(z3_model[var]):
                roles_held.append(role)

        if roles_held:
            counterexample["subjects"][subj] = {"roles": roles_held}

    # Extract access decisions
    for subj in model.subjects:
        for action in model.actions:
            for resource in model.resources:
                can_var = model.can_do[subj][action][resource]
                allow_var = model.allow_rule[subj][action][resource]
                deny_var = model.deny_rule[subj][action][resource]

                can_val = z3_model[can_var]
                allow_val = z3_model[allow_var]
                deny_val = z3_model[deny_var]

                # Check for conflicts (both allow and deny are true)
                if (allow_val is not None and is_true(allow_val) and
                    deny_val is not None and is_true(deny_val)):
                    counterexample["conflicts"].append({
                        "subject": subj,
                        "action": action,
                        "resource": resource,
                        "has_allow": True,
                        "has_deny": True,
                    })

                # Record positive access
                if can_val is not None and is_true(can_val):
                    counterexample["access"].append({
                        "subject": subj,
                        "action": action,
                        "resource": resource,
                        "granted": True,
                    })

    return counterexample
