"""v14 continuity planner. Pure decisions; never switches accounts or calls providers.
All inputs are trusted, fresh host observations, not model assertions. The host
must atomically revalidate policy, ownership, dispatch and evidence before effects.
"""
from dataclasses import dataclass, replace
from datetime import datetime
from .policy import validate_pair
from .startup_policy import startup_gate, decide_session
from .branch_policy import ready
from .governed import SIDECAR

KINDS = frozenset(('CONVERSATION_LIMIT', 'CONTEXT_LIMIT', 'USAGE_LIMIT', 'RATE_LIMIT', 'SESSION_LOST'))

@dataclass(frozen=True)
class LimitObservation:
    task_id: str
    session_id: str
    generation: int
    provider: str
    account_id: str  # opaque profile identifier, never a credential
    kind: str
    verified: bool = False
    # Actual host evidence identifier, not conversation text alone.
    evidence_ref: str = ''
    reset_at: datetime | None = None  # authoritative timestamp, if exposed
    retry_after: datetime | None = None
    access_restored_verified: bool = False

@dataclass(frozen=True)
class Route:
    route_id: str
    provider: str
    account_id: str
    priority: int = 0  # smaller first, owner-configured
    available: bool = False
    availability_verified: bool = False
    authorized: bool = False
    provider_rules_permit: bool = False
    transfer_permitted: bool = False
    capability_verified: bool = False
    cost_permitted: bool = False
    adapter_supported: bool = False
    failed_under_same_conditions: bool = False

@dataclass(frozen=True)
class ContinuityContext:
    task_id: str
    session_id: str
    generation: int
    now: datetime  # supplied by trusted host; no local clock inference
    checkpoint_verified: bool = False
    dirty_work_recoverable: bool = False
    same_task_handover_authorized: bool = False
    compact_supported: bool = False
    compact_authorized: bool = False
    compact_attempted: bool = False
    independent_work_verified: bool = False
    monitoring_supported: bool = False
    registry_checked: bool = False
    routes: tuple[Route, ...] = ()

@dataclass(frozen=True)
class ContinuityDecision:
    action: str
    reason: str
    route_id: str | None = None
    not_before: datetime | None = None


def aware(dt):
    return isinstance(dt, datetime) and dt.tzinfo is not None and dt.utcoffset() is not None


def plan_continuity(observed, signal: LimitObservation, ctx: ContinuityContext, *,
                    unknown_operation=False, stopped=False, paused=False,
                    authority_revoked=False):
    """Handle an observed limit without treating the assignment as complete.
    DISCOVER/RECONCILE/PRESERVE are host work, not requests to the locked model.
    SELECT_SUCCESSOR is a reservation recommendation, not a grant or dispatch.
    """
    def r(action, reason, route=None, at=None):
        return ContinuityDecision(action, reason, route.route_id if route else None, at)
    if stopped or paused or observed.stop_requested or authority_revoked:
        return r('STOP', 'Stop/pause or revoked authority; no automatic recovery')
    identity=(observed.task_id,observed.session_id,observed.generation)
    if ((signal.task_id,signal.session_id,signal.generation)!=identity or
            (ctx.task_id,ctx.session_id,ctx.generation)!=identity):
        return r('RECONCILE', 'Stale/foreign interruption or continuity state')
    if not signal.verified or signal.kind not in KINDS or not all(x.strip() for x in (signal.provider,signal.account_id,signal.evidence_ref)):
        return r('INSPECT_LIMIT','Verify actual provider/host limit; do not infer it from model text')
    if not aware(ctx.now) or any(t is not None and not aware(t) for t in (signal.reset_at,signal.retry_after)):
        return r('RECONCILE','Require timezone-aware trusted observation and reset times')
    if observed.activity=='BUSY' or observed.dispatch_pending:
        return r('OBSERVE','Active operation or reserved dispatch; no overlapping session')
    if observed.activity not in ('ENDED','LOCKED','LOST'):
        return r('INSPECT_ACTIVITY','Determine whether old session is still active')
    if not observed.authority_current:
        return r('RECONCILE_AUTHORITY','Find current existing authority before recovery')
    if unknown_operation:
        return r('RECONCILE_OPERATION','Check actual outcome before replay or successor mutation')
    if not (ctx.checkpoint_verified and observed.checkpoint_accessible and ctx.dirty_work_recoverable):
        return r('PRESERVE_OR_REBUILD','Persist or reconstruct original assignment, evidence and actual edits')
    if signal.kind=='CONTEXT_LIMIT' and observed.activity=='ENDED' and ctx.compact_supported and ctx.compact_authorized and not ctx.compact_attempted and observed.quota_permits and not observed.retry_after_pending:
        return r('COMPACT_CONTEXT','Compact supported context, re-observe and resume same assignment')
    quota = signal.kind in ('USAGE_LIMIT','RATE_LIMIT')
    wait_until=max((t for t in (signal.reset_at,signal.retry_after) if t is not None),default=None)
    pending = observed.retry_after_pending or (wait_until is not None and ctx.now < wait_until)
    if quota and signal.access_restored_verified and observed.quota_permits and not pending and observed.activity=='ENDED' and observed.same_session_resume_supported:
        return r('RECONCILE_RESUME','Access restored; refresh stale quota status and resume same task')
    if not ctx.registry_checked:
        return r('DISCOVER_ROUTES','Check authorized provider/profile registry and adapter availability')
    keys=[x.route_id for x in ctx.routes]
    if len(keys)!=len(set(keys)) or any(not all(y.strip() for y in (x.route_id,x.provider,x.account_id)) or x.priority<0 for x in ctx.routes):
        return r('RECONCILE','Invalid route registry')
    eligible=[]
    for x in ctx.routes:
        if not (x.available and x.availability_verified and x.authorized and x.provider_rules_permit and x.transfer_permitted and x.capability_verified and x.cost_permitted and x.adapter_supported) or x.failed_under_same_conditions:
            continue
        same=x.provider==signal.provider and x.account_id==signal.account_id
        # A new conversation never resets account usage. Do not reuse exhausted
        # profile until actual access is verified, even if its timer elapsed.
        if same and (not observed.quota_permits or observed.retry_after_pending or (quota and (pending or not signal.access_restored_verified))):
            continue
        eligible.append(x)
    if eligible and ctx.same_task_handover_authorized and observed.replacement_authorized:
        if not observed.old_owner_fenced:
            return r('FENCE_OLD_OWNER','Revoke old dispatch lease and confirm no operation in flight')
        # Prefer same profile for conversation/context rollover; otherwise use policy ranking.
        route=min(eligible,key=lambda x:((x.provider!=signal.provider or x.account_id!=signal.account_id) if not quota else False,x.priority,x.route_id))
        return r('SELECT_SUCCESSOR','Reserve exactly one authorized replacement; reconcile state before work',route)
    if ctx.independent_work_verified:
        return r('CONTINUE_OTHER_WORK','Execute independently authorized work; retain deferred task')
    if quota:
        if ctx.monitoring_supported:
            return r('WAIT_FOR_ACCESS','Monitor authorized availability; verify actual access before resumption',at=wait_until if wait_until and wait_until>ctx.now else None)
        return r('MANUAL_RESUME','No supported automatic monitoring or eligible successor; retain checkpoint',at=wait_until if wait_until and wait_until>ctx.now else None)
    return r('MANUAL_RESUME','No eligible authorized replacement; retain task and provide manual recovery')


def decide_continuity(status, checkpoint, observed, governance, sidecar, *, selection=None,
                      signal=None, continuity=None, recovery=None, **kwargs):
    """Recommended v14 entry. Normal v13 path preserved; verified interruption
    can invoke host recovery instead of ending at generic SUSPEND.
    """
    stopped=observed.stop_requested or governance.stopped or bool(recovery and recovery.authority_revoked)
    if stopped:
        return ContinuityDecision('STOP','Explicit stop or revoked authority')
    valid=not validate_pair(status,checkpoint)
    if valid and status['state'] in ('PAUSED','CANCELLED'):
        return ContinuityDecision('STOP','Task is paused/cancelled')
    gate=startup_gate(observed.task_id,observed.session_id,selection)
    if gate is not None:
        return gate
    if (signal is None) != (continuity is None):
        return ContinuityDecision('RECONCILE','Incomplete host continuity observation')
    if signal is None:
        return decide_session(status,checkpoint,observed,governance,sidecar,selection=selection,recovery=recovery,**kwargs)
    if not valid or (status['task_id'],status['session_id'],status['owner_generation'])!=(observed.task_id,observed.session_id,observed.generation) or status['sequence']<observed.minimum_sequence:
        return ContinuityDecision('RECONCILE','Recover valid current records before dispatch')
    if status['state']=='COMPLETE' or governance.stage=='CLOSED':
        return decide_session(status,checkpoint,observed,governance,sidecar,selection=selection,recovery=recovery,**kwargs)
    unknown=governance.unknown_operation or any(op['outcome']=='UNKNOWN' for op in checkpoint['operations'])
    gate=ready(replace(governance,unknown_operation=False))
    if not gate.allowed:
        return ContinuityDecision('RECONCILE_AUTHORITY',gate.reason)
    expected={'task_id':checkpoint['task_id'],'session_id':checkpoint['session_id'],'owner_generation':checkpoint['owner_generation'],'sequence':checkpoint['sequence'],'policy_source':governance.policy_source,'policy_version':governance.policy_version,'policy_digest':governance.policy_digest,'repository':governance.repository,'ticket':governance.ticket,'owner':governance.owner,'stage':governance.stage,'boundary':governance.boundary,'candidate_revision':governance.candidate.revision if governance.candidate else None,'artifact':governance.candidate.artifact if governance.candidate else None,'candidate_tickets':list(governance.candidate.tickets) if governance.candidate else []}
    if not SIDECAR.is_valid(sidecar) or any(sidecar.get(k)!=v for k,v in expected.items()) or checkpoint['repository']!=governance.repository:
        return ContinuityDecision('RECONCILE','Governance checkpoint not current')
    if checkpoint['permissions']['replacement_session']!='YES':
        continuity=replace(continuity,same_task_handover_authorized=False)
    return plan_continuity(observed,signal,continuity,unknown_operation=unknown)
