"""Closure-first work and bounded evidence retrieval; host supplies verified facts."""
from dataclasses import dataclass

@dataclass(frozen=True)
class ClosureObservation:
    repository: str
    ticket: str
    candidate: object = None
    verified: bool = False
    # Exact remaining criterion/dependency and evidence location, not a vague plan.
    requirement: str = ''
    evidence_ref: str = ''
    next_action: str = ''
    advances_delivery: bool = False
    blocker: str = ''
    remedy_remaining: bool = False
    independent_work: bool = False
    requirement_id: str = ''
    reusable_evidence_verified: bool = False


def closure_gate(repo, ticket, candidate, action, o, *, ledger=None):
    if (not isinstance(o, ClosureObservation) or not o.verified
        or (o.repository,o.ticket,o.candidate)!=(repo,ticket,candidate)
        or not o.requirement.strip() or not o.evidence_ref.strip()):
        return 'CHECK_CLOSURE_PATH'
    # A useful independent acceptance check may proceed if it removes a named
    # missing requirement and its evidence will remain usable. Do not run a
    # campaign merely because a different gate is blocked.
    if o.next_action==action and o.advances_delivery:
        if ledger is not None:
            matches=[x for x in ledger if x.get('id')==o.requirement_id]
            if len(matches)!=1 or matches[0].get('state') not in ('TODO','DOING','BLOCKED'):
                return 'CHECK_CLOSURE_PATH'
        if o.blocker.strip() and not o.reusable_evidence_verified:
            if o.remedy_remaining: return 'DISCOVER_DELIVERY_RECOVERY'
            if o.independent_work: return 'CONTINUE_OTHER_WORK'
            return 'REASSESS_EXTERNAL_DEPENDENCY'
        return 'ALLOW'
    if o.blocker.strip():
        if o.remedy_remaining: return 'DISCOVER_DELIVERY_RECOVERY'
        if o.independent_work: return 'CONTINUE_OTHER_WORK'
        return 'REASSESS_EXTERNAL_DEPENDENCY'
    return 'REASSESS_DELIVERY_ACTION'

@dataclass(frozen=True)
class EvidenceRead:
    source: str
    purpose: str
    fields_or_range: str
    revision: str = ''
    cached_current: bool = False
    broad: bool = False
    broad_necessary: bool = False
    estimated_output_tokens: int | None = None


def retrieval_gate(r, *, default_budget=2000):
    """Budget applies to model-visible output, not evidence retained on disk.
    Expand bounded reads if necessary; never omit material acceptance evidence.
    """
    if not r.source.strip() or not r.purpose.strip() or not r.fields_or_range.strip():
        return 'NARROW_QUERY'
    if r.cached_current and r.revision.strip(): return 'REUSE_CACHED_EVIDENCE'
    if r.broad and not r.broad_necessary: return 'NARROW_QUERY'
    if r.estimated_output_tokens is None or r.estimated_output_tokens<0 or r.estimated_output_tokens>default_budget:
        return 'FILTER_OR_PAGE_OUTPUT'
    return 'READ_TARGETED'


def guard_direct_work(g, review, operation, closure, *, ledger=None, **kwargs):
    """Current direct-work entry: review guard plus exact closure-purpose gate."""
    from .review_policy import direct_work_gate
    from .policy import Decision
    decision=direct_work_gate(g,review,operation,**kwargs)
    if decision.action!='ALLOW': return decision
    if ledger is None: return Decision('CHECK_CLOSURE_PATH','Verify the current original requirement ledger before direct work')
    action={'EDIT':'FIX_MATERIAL_DEFECT','TEST':'RUN_REQUIRED_CHECKS','REPRODUCE':'REPRODUCE'}[operation]
    result=closure_gate(g.repository,g.ticket,g.candidate,action,closure,ledger=ledger)
    return decision if result=='ALLOW' else Decision(result,'Verify productive closure purpose before direct work')
