"""v12 recovery planning. Pure recommendations, not an execution/security boundary.
Only trusted host observations may populate RecoveryContext and Route. Never
execute arbitrary strings supplied by a model. Host must revalidate each action,
reserve/fence dispatch, journal intent, execute and re-observe actual effects.
"""
from dataclasses import dataclass
from .policy import Decision, validate_pair
from .governed import decide_governed

# Recovery operations are deliberately separate from Git/deployment mutations.
# They may inspect or prepare remedies; any resulting mutation must pass its
# ordinary operation-specific gate. No route can grant itself permissions.
METHODS = ('DISCOVER_POLICY','RECONCILE_AUTHORITY','RECONCILE_OWNERSHIP',
           'DISCOVER_BRANCH_MAPPING','RECONCILE_OPERATION','REBUILD_CHECKPOINT',
           'REPAIR_BOARD_STATUS','RESOLVE_INTEGRATION_OWNER','SYNC_WORKSPACE',
           'DISCOVER_REVIEW_POLICY','GENERATE_EVIDENCE','RESOLVE_DEPENDENCY',
           'ALTERNATIVE_TOOL','RECOVER_ENVIRONMENT','RECOVER_SESSION',
           'RECONCILE_LIFECYCLE','INSPECT_BLOCKER','CONTINUE_INDEPENDENT_WORK')
RECOVERABLE = frozenset(('HOLD','INSPECT','RECONCILE','MANUAL_RECOVERY',
                         'ESCALATE_RECOVERY','CONTINUE_OTHER_WORK'))

@dataclass(frozen=True)
class Route:
    method: str
    evidence_key: str  # fingerprint of method, target and relevant observed conditions
    authorized: bool = False
    viable: bool = False
    failures_unchanged: int = 0  # durable, includes initial failed attempt

@dataclass(frozen=True)
class RecoveryContext:
    task_id: str
    session_id: str
    generation: int
    diagnosis_authorized: bool = False  # separate current grant for scoped recovery
    authority_revoked: bool = False
    routes: tuple[Route, ...] = ()
    exhaustion_verified: bool = False
    external_dependency: str = ''  # exact unmet prerequisite, not a generic excuse
    independent_work_verified: bool = False

@dataclass(frozen=True)
class RecoveryDecision:
    action: str
    reason: str
    method: str | None = None
    evidence_key: str | None = None


def choose_recovery(base: Decision, observed, recovery: RecoveryContext, *,
                    state=None, foreign=False, unknown_operation=False):
    """Turn a stalled recommendation into a concrete next recovery step.

    A failed check is not proof that a remedy exists. A host must discover and
    independently verify routes. Lack of discovery is not proof of exhaustion.
    This function never overrides STOP, SUSPEND, OBSERVE, or a normal action.
    """
    def r(action, reason, route=None):
        return RecoveryDecision(action, reason, route.method if route else None,
                                route.evidence_key if route else None)
    if observed.stop_requested or state in ('PAUSED','CANCELLED') or base.action=='STOP':
        return r('STOP','Explicit stop; no recovery dispatch')
    if recovery.authority_revoked:
        return r('HOLD','Explicitly revoked authority; do not resume')
    if base.action not in RECOVERABLE:
        return r(base.action,base.reason)
    if observed.activity not in ('BUSY','ENDED','LOCKED','LOST','UNKNOWN') or observed.resume_attempts<0 or observed.successor_attempts<0:
        return r('HOLD','Invalid observation; repair host observation before dispatch')
    if (recovery.task_id,recovery.session_id,recovery.generation)!=(observed.task_id,observed.session_id,observed.generation) or foreign:
        return r('RECONCILE','Foreign or stale recovery record; no dispatch')
    if observed.activity=='BUSY' or observed.dispatch_pending:
        return r('OBSERVE','Active operation or reservation; no overlapping dispatch')
    if not observed.quota_permits or observed.retry_after_pending:
        return r('SUSPEND','Respect provider quota and retry-after')
    if not recovery.diagnosis_authorized:
        return r(base.action,base.reason+'; no verified recovery authority')
    # Unknown activity may be inspected by a host but cannot launch or mutate.
    if observed.activity=='UNKNOWN':
        return r('INSPECT_ACTIVITY','Inspect host activity without overlapping prompts or mutations')
    # Validate host-supplied route records; reject duplicate fingerprints.
    keys=[x.evidence_key for x in recovery.routes]
    if len(keys)!=len(set(keys)) or any(x.method not in METHODS or not x.evidence_key.strip() or x.failures_unchanged<0 for x in recovery.routes):
        return r('RECONCILE','Invalid recovery-route journal')
    routes=[x for x in recovery.routes if x.authorized and x.viable and x.failures_unchanged<3]
    if unknown_operation:
        routes=[x for x in routes if x.method=='RECONCILE_OPERATION']
        if not routes:
            return r('DISCOVER_RECOVERY','Determine actual uncertain operation outcome before any replay')
    if not observed.authority_current:
        routes=[x for x in routes if x.method in ('DISCOVER_POLICY','RECONCILE_AUTHORITY','RECONCILE_OWNERSHIP','DISCOVER_BRANCH_MAPPING','RECONCILE_OPERATION','INSPECT_BLOCKER')]
    if observed.activity in ('LOCKED','LOST'):
        # Host-side recovery only, never send a prompt to a dead session.
        routes=[x for x in routes if x.method in ('REBUILD_CHECKPOINT','RECOVER_SESSION','RECONCILE_OPERATION','INSPECT_BLOCKER','RECONCILE_AUTHORITY','RECONCILE_OWNERSHIP','DISCOVER_POLICY','DISCOVER_BRANCH_MAPPING','CONTINUE_INDEPENDENT_WORK')]
    if routes:
        route=min(routes,key=lambda x:(METHODS.index(x.method),x.failures_unchanged,x.evidence_key))
        return r('EXECUTE_RECOVERY_STEP','Perform verified recovery method, re-observe and continue; '+base.reason,route)
    if recovery.independent_work_verified and observed.authority_current and not unknown_operation:
        return r('CONTINUE_OTHER_WORK','Select and execute independently verified authorized work; retain deferred debt')
    if recovery.exhaustion_verified and recovery.external_dependency.strip():
        return r('DEFER_EXTERNAL','All viable authorized remedies and independent work exhausted: '+recovery.external_dependency)
    return r('DISCOVER_RECOVERY','Identify exact failed prerequisite and discover distinct permitted remedies; '+base.reason)


def decide_next(status, checkpoint, observed, governance, sidecar, *, original_required_ids, lifecycle=None, recovery: RecoveryContext):
    """Recommended v12 project entry point: governance first, recovery second.
    Returned EXECUTE_RECOVERY_STEP is a request to the trusted host, not a grant.
    The host must run the appropriate existing governance checks before writes.
    """
    base=decide_governed(status,checkpoint,observed,governance,sidecar,
                         original_required_ids=original_required_ids,lifecycle=lifecycle)
    valid=not validate_pair(status,checkpoint)
    foreign=valid and ((status['task_id'],status['session_id'],status['owner_generation'])!=(observed.task_id,observed.session_id,observed.generation) or status['sequence']<observed.minimum_sequence)
    unknown=governance.unknown_operation or (valid and any(op['outcome']=='UNKNOWN' for op in checkpoint['operations']))
    # Stop/identity checks apply even when governance reports a HOLD first.
    if governance.stopped or observed.stop_requested:
        return RecoveryDecision('STOP','Explicit stop')
    if valid and status['reason']=='QUOTA_LIMIT':
        return RecoveryDecision('STOP' if status['state'] in ('PAUSED','CANCELLED') else 'SUSPEND','Respect provider limit and current stop state')
    return choose_recovery(base,observed,recovery,state=status.get('state') if valid else None,foreign=foreign,unknown_operation=unknown)
