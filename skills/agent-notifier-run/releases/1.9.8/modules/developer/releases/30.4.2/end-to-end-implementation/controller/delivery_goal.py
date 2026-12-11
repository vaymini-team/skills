"""Final FULL queue gate; inputs must be verified by the host.
No tool execution, release selection, authority grant or rollback is implied.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class DeliverySnapshot:
    current_verified: bool = False
    all_assigned_closed_verified: bool = False
    target_eligible_verified: bool = False
    target_revision: str = ''
    prod_revision: str = ''
    deployed_revision: str = ''
    master_revision: str = ''
    production_checks_verified: bool = False
    artifact_identity_verified: bool = False  # host verifies exact artifact or justified N/A
    unknown_operation: bool = False
    # Host verifies ancestry of target relative to current PROD.
    prod_relation: str = "UNKNOWN"  # BEHIND, CONTAINS, DIVERGED, UNKNOWN
    target_functionality_verified: bool = False


def check_goal(queue_action: str, observation: DeliverySnapshot, *, stopped=False) -> str:
    """Only a completed FULL queue can reach GOAL_COMPLETE. Non-complete actions pass through."""
    if stopped:
        return 'STOP'
    if queue_action != 'QUEUE_COMPLETE':
        return queue_action
    o = observation
    if (not o.current_verified or o.unknown_operation or not o.target_eligible_verified
            or any(not isinstance(r, str) or not r.strip() for r in
                   (o.target_revision, o.prod_revision, o.deployed_revision, o.master_revision))):
        return 'RECONCILE_DELIVERY_GOAL'
    if not o.all_assigned_closed_verified:
        return 'RECONCILE_TICKET_CLOSURE'
    if o.prod_revision != o.target_revision:
        if o.prod_relation == 'BEHIND':
            return 'CONTINUE_RELEASE_DELIVERY'
        if o.prod_relation != 'CONTAINS':
            return 'RECONCILE_DELIVERY_GOAL'  # never promote an unknown or divergent target
        if not o.target_functionality_verified:
            return 'VERIFY_PRODUCTION'
    if o.deployed_revision != o.prod_revision:
        return 'RECONCILE_DEPLOYMENT'  # deploy current approved PROD, never the older target
    if not (o.production_checks_verified and o.artifact_identity_verified):
        return 'VERIFY_PRODUCTION'
    if o.master_revision != o.prod_revision:
        return 'RECONCILE_MASTER'
    return 'GOAL_COMPLETE'
