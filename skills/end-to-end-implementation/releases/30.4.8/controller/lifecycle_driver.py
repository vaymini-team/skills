"""Pure one-step lifecycle planner. Host verifies observations and executes effects.
No live GitHub adapter, no autonomous dispatch, no permission creation.
"""
from dataclasses import dataclass
from .policy import Decision
from .branch_policy import ready, promotion, review_gate, assignment_complete, closure, deploy, historical_evidence, full_evidence
from .lifecycle_policy import transition
from .ticket_action import ticket_action

@dataclass(frozen=True)
class LifecycleObservation:
    remote_closed: bool | None = None
    review_work_authorized: bool = False
    source_contains_candidate: bool = False
    fast_forward: bool = False
    test_failed: bool = False
    candidate_invalidated: bool = False
    production_failed: bool = False
    original_requirements_verified: bool = False
    # Independently observed actual board status, not inferred from issue closure.
    board_closed: bool | None = None
    integration_recovery_verified: bool = False


def plan(g, o: LifecycleObservation):
    def d(action, reason): return Decision(action, reason)
    r=ready(g)
    if not r.allowed: return d('HOLD',r.reason)
    if o.remote_closed is True and g.stage not in ('MASTER_SYNC','CLOSED'):
        return d('RECONCILE','Unexpected remote closure')
    if g.stage=='BACKLOG': return ticket_action(g)
    if g.stage=='CLOSED':
        if o.remote_closed is True and o.board_closed is False and o.original_requirements_verified and 'update_ticket' in g.permissions and assignment_complete(g).allowed:
            return d('RECONCILE_CLOSED_BOARD','Update actual board to CLOSED; re-fetch both states')
        if not o.original_requirements_verified or o.remote_closed is not True or o.board_closed is not True: return d('RECONCILE','Original acceptance and actual issue/board closure must be verified')
        return ticket_action(g,remote_closed=o.remote_closed)
    if (g.stage in ('TEST','AWAITING_RELEASE_APPROVAL') and (o.test_failed or o.candidate_invalidated)) or (g.stage=='PROD' and o.production_failed):
        r=transition(g,'DEV',test_failed=o.test_failed,candidate_invalidated=o.candidate_invalidated,production_failed=o.production_failed)
        return d('RETURN_DEV' if r.allowed else 'CONTINUE_OTHER_WORK',r.reason)
    if o.original_requirements_verified and g.boundary!='FULL' and assignment_complete(g).allowed:
        return d('BOUNDARY_COMPLETE','Verified scoped assignment; ticket stays open')
    if not historical_evidence(g, require_master=False) and not review_gate(g).allowed and g.review_mode=='SELF_ALLOWED' and o.review_work_authorized:
        return d('SELF_REVIEW','Review current work; bind evidence to exact candidate; fixes in DEV')
    b=g.branches; c=g.candidate
    def advance(dest, action):
        r=transition(g,dest)
        return d(action if r.allowed else 'CONTINUE_OTHER_WORK',r.reason)
    def promote(source,target,action):
        if c is None: return d('CONTINUE_LIFECYCLE','Establish exact candidate')
        r=promotion(g,b[source],b[target],c.revision,g.refs.get(b[target]),source_contains_candidate=o.source_contains_candidate,fast_forward=o.fast_forward)
        if not r.allowed and o.integration_recovery_verified and (not o.fast_forward or not o.source_contains_candidate):
            return d('RECONCILE_PROMOTION','Inspect ancestry and reconcile in DEV using authorized workflow; regenerate candidate evidence')
        return d(action if r.allowed else 'CONTINUE_OTHER_WORK',r.reason)
    if g.stage=='DEV' and g.dev_verified and g.boundary in ('TEST','FULL') and c is not None:
        if g.refs.get(b['TEST'])==c.revision: return advance('TEST','SET_TEST_STATUS')
        return promote('DEV','TEST','PROMOTE_TEST')
    if g.stage=='TEST' and g.test_verified:
        return advance('AWAITING_RELEASE_APPROVAL','SET_RELEASE_GATE_STATUS')
    if g.stage=='AWAITING_RELEASE_APPROVAL' and g.boundary=='FULL' and c is not None:
        if g.refs.get(b['PROD'])==c.revision: return advance('PROD','SET_PROD_STATUS')
        return promote('TEST','PROD','PROMOTE_PROD')
    if g.stage=='PROD':
        if g.production_verified or historical_evidence(g, require_master=False): return advance('MASTER_SYNC','SET_MASTER_SYNC_STATUS')
        r=deploy(g)
        return d('RECONCILE_DEPLOYMENT' if r.allowed else 'CONTINUE_OTHER_WORK',r.reason)
    if g.stage=='MASTER_SYNC':
        historical=historical_evidence(g, require_master=False)
        if historical and g.refs.get(b['MASTER'])!=g.refs.get(b['PROD']):
            if 'sync_master' in g.permissions and g.integration_owner_current:
                return d('RECONCILE_CURRENT_MASTER','Validate current PROD promotion evidence and synchronize MASTER to current verified PROD, never old candidate')
            return d('CONTINUE_OTHER_WORK','Current MASTER sync authority missing')
        if not historical and c is not None and g.refs.get(b['MASTER'])!=c.revision:
            return promote('PROD','MASTER','SYNC_MASTER')
        if not o.original_requirements_verified: return d('RECONCILE','Original acceptance evidence incomplete')
        if o.remote_closed is True:
            if o.board_closed is False and 'update_ticket' in g.permissions and closure(g).allowed:
                return d('RECONCILE_CLOSED_BOARD','Issue closed; update actual board and re-fetch before completion')
            if o.board_closed is not True: return d('RECONCILE','Observe actual board status before completion')
            r=transition(g,'CLOSED')
            return d('SET_CLOSED_STATUS' if r.allowed else 'RECONCILE',r.reason)
        return ticket_action(g,remote_closed=o.remote_closed)
    return d('CONTINUE_LIFECYCLE','Execute remaining scoped implementation, review or test work')
