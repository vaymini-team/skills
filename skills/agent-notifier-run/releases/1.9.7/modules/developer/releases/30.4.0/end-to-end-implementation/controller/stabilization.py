"""Read-only production rollout planner. Host supplies fresh, assignment-bound receipts.
No deployment, process control, approval grant or filesystem mutation is implemented.
"""
from dataclasses import dataclass
from .branch_policy import valid_sha
from .workspace_policy import path_key

@dataclass(frozen=True)
class Rollout:
    assignment_id: str
    repository: str
    install_path: str
    approved_path: str
    target_sha: str
    current_prod_sha: str
    verified: bool = False
    rollout_authorized: bool = False
    exact_release_authorized: bool = False
    inspected: bool = False
    backup_verified: bool = False
    rollback_verified: bool = False
    stopped_verified: bool = False
    installed_sha: str = ''
    persistent_data_verified: bool = False
    native_start_verified: bool = False
    start_safe_verified: bool = False  # existing processes and scheduled starts fenced
    running_sha: str = ''
    required_checks_verified: bool = False
    single_instance_verified: bool = False
    operational_acceptance_verified: bool = False
    master_sync_authorized: bool = False
    master_sha: str = ''
    failed: bool = False
    rollback_authorized: bool = False
    no_unsafe_activation_verified: bool = False
    stopped: bool = False


def plan_rollout(o):
    """One next checkpoint; adapter fences and re-observes before any effect.
    Receipts are for this exact path, assignment, target and baseline; host must
    invalidate dependent receipts on revision/path/ownership or runtime changes.
    """
    if not isinstance(o,Rollout): return 'RECONCILE_ROLLOUT'
    if o.stopped is True: return 'STOP'
    key=path_key(o.install_path)
    if (o.verified is not True or not o.assignment_id or not o.repository
        or key is None or key!=path_key(o.approved_path)
        or not valid_sha(o.target_sha) or not valid_sha(o.current_prod_sha)):
        return 'RECONCILE_ROLLOUT'
    if o.rollout_authorized is not True or o.exact_release_authorized is not True:
        return 'VERIFY_ROLLOUT_AUTHORITY'
    if o.failed is True:
        return 'ROLLBACK_EXISTING_INSTALL' if all(x is True for x in (o.backup_verified,o.rollback_verified,o.rollback_authorized)) else 'PRESERVE_AND_RECOVER'
    if o.target_sha!=o.current_prod_sha: return 'RECONCILE_PROD_TARGET'
    if o.inspected is not True: return 'INSPECT_EXISTING_INSTALL'
    if o.backup_verified is not True or o.rollback_verified is not True: return 'VERIFY_BACKUP_ROLLBACK'
    if o.installed_sha!=o.target_sha:
        if o.stopped_verified is not True: return 'STOP_OWNED_SERVICES'
        return 'UPDATE_EXISTING_INSTALL'
    if o.persistent_data_verified is not True or o.no_unsafe_activation_verified is not True: return 'VERIFY_CONFIGURATION'
    if o.native_start_verified is not True:
        return 'START_NATIVE_SERVICES' if o.start_safe_verified is True else 'VERIFY_SAFE_START'
    if o.running_sha!=o.target_sha or o.required_checks_verified is not True or o.single_instance_verified is not True:
        return 'VERIFY_RUNNING_INSTALL'
    if o.operational_acceptance_verified is not True: return 'USE_AND_STABILIZE'
    if o.master_sha!=o.target_sha:
        if o.master_sync_authorized is not True: return 'AWAIT_MASTER_SYNC_AUTHORITY'
        if not valid_sha(o.master_sha): return 'RECONCILE_MASTER_HEAD'
        return 'PLAN_MASTER_SYNC'  # route through existing expected-head/ancestry release guard
    return 'ROLLOUT_VERIFIED'
