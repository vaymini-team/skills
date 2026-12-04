"""Review-first decisions over independently verified host observations, not model claims."""
from dataclasses import dataclass
from .branch_policy import ready, dev_write
from .lifecycle_policy import transition
from .policy import Decision

@dataclass(frozen=True)
class ReviewObservation:
    repository: str
    ticket: str
    stage: str
    workspace_fingerprint: str
    reviewed_fingerprint: str = ''
    current_verified: bool = False
    scope_reviewed: bool = False
    # NONE/MINOR/MATERIAL/REQUIRED_MISSING/UNKNOWN. MATERIAL is a confirmed defect.
    finding: str = 'UNKNOWN'
    finding_evidence: str = ''
    required_checks_missing: bool = True
    checks_verified: bool = False
    candidate: object = None
    candidate_binding_verified: bool = False


def plan_review(g, o):
    """None means outside DEV/TEST; ADVANCE_UNCHANGED never authorizes a write.
    The host independently verifies observations and checks exact candidate and
    original acceptance before delivery. No permissions are conferred here.
    """
    def d(action, reason): return Decision(action, reason)
    if g.stopped: return d('STOP', 'Explicit stop')
    if g.stage not in ('DEV','TEST'): return None
    if not ready(g).allowed: return d('RECONCILE','Verify current authority and ownership')
    if (o is None or not o.current_verified or (o.repository,o.ticket)!=(g.repository,g.ticket)
        or (o.stage!=g.stage and not (o.candidate_binding_verified and o.candidate is not None and o.candidate==g.candidate and o.stage in ('DEV','TEST')))
        or (o.candidate_binding_verified and (o.candidate is None or o.candidate!=g.candidate))
        or not o.workspace_fingerprint.strip() or not o.scope_reviewed
        or o.reviewed_fingerprint!=o.workspace_fingerprint or o.finding not in ('NONE','MINOR','MATERIAL','REQUIRED_MISSING')):
        return d('INSPECT_TICKET_CODE','Review current code and original criteria before edits or tests')
    if o.finding in ('MATERIAL','REQUIRED_MISSING'):
        if not o.finding_evidence.strip(): return d('INSPECT_TICKET_CODE','Establish material defect or required missing behavior with evidence')
        if g.stage=='TEST':
            r=transition(g,'DEV',candidate_invalidated=True)
            return d('RETURN_DEV' if r.allowed else 'RECONCILE', r.reason)
        r=dev_write(g,g.branches['DEV'],'edit')
        return d('FIX_MATERIAL_DEFECT' if r.allowed else 'RECONCILE',r.reason if not r.allowed else 'Minimal necessary fix, then re-review affected code and verify')
    if o.required_checks_missing or not o.checks_verified:
        return d('RUN_REQUIRED_CHECKS','Review complete; run only missing required checks without changing code')
    return d('ADVANCE_UNCHANGED','Material issues absent; use verified evidence and continue delivery without unnecessary edits/tests')


def direct_work_gate(g, o, operation, *, test_authorized=False, narrow_reproduction_required=False):
    """Host calls immediately before direct ticket edits/tests, including recovery.
    ALLOW is a scoped recommendation only; actual access/fence/branch are enforced
    by the adapter. Narrow reproduction must have a verified material lead or
    explicit baseline requirement; the host verifies necessity, not model claims.
    """
    def d(action, reason): return Decision(action, reason)
    if g.stopped: return d('STOP','Explicit stop')
    if operation not in ('EDIT','TEST','REPRODUCE') or g.stage not in ('DEV','TEST'):
        return d('RECONCILE','Direct development/acceptance operation outside supported stage')
    step=plan_review(g,o)
    if step.action in ('STOP','INSPECT_TICKET_CODE','RECONCILE'):
        return step
    if operation=='EDIT':
        return d('ALLOW','Confirmed material defect in authorized DEV') if step.action=='FIX_MATERIAL_DEFECT' else d('NO_EDIT','Working code stays unchanged; follow current review decision')
    if not test_authorized: return d('RECONCILE_AUTHORITY','Verify existing test authority')
    if operation=='REPRODUCE' and narrow_reproduction_required and (
        (o.finding in ('MATERIAL','REQUIRED_MISSING') and bool(o.finding_evidence.strip()))
        or step.action=='RUN_REQUIRED_CHECKS'):
        return d('ALLOW','Verified necessary narrow reproduction/baseline only')
    if operation=='TEST' and step.action=='RUN_REQUIRED_CHECKS':
        return d('ALLOW','Run only missing required checks')
    return d('NO_TEST','Fix material issue first or reuse valid evidence; no duplicate tests')
