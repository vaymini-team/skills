"""Pure progress/feasibility decision helpers. Trusted observations, no write authority."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Progress:
    verified: bool = False
    stopped: bool = False
    operation_active: bool = False
    feasibility_checked: bool = False
    viable_delivery_path: bool | None = None
    remedies_remaining: bool = False
    independent_work: bool = False
    active_seconds_since_advance: int = 0
    last_reassessment_at_seconds: int = 0
    blocker_fingerprint: str = ''
    exhausted_fingerprint: str = ''
    alternative_method_verified: bool = False


def assess_progress(p):
    if p.stopped: return 'STOP'
    if p.operation_active: return 'OBSERVE'
    if (not p.verified or p.active_seconds_since_advance < 0 or p.last_reassessment_at_seconds < 0
        or p.last_reassessment_at_seconds > p.active_seconds_since_advance): return 'RECONCILE_PROGRESS'
    if not p.feasibility_checked or p.viable_delivery_path is None: return 'CHECK_DELIVERY_FEASIBILITY'
    if not p.viable_delivery_path:
        exhausted=bool(p.blocker_fingerprint and p.blocker_fingerprint==p.exhausted_fingerprint and not p.alternative_method_verified)
        if p.remedies_remaining and not exhausted: return 'DISCOVER_DELIVERY_RECOVERY'
        if p.independent_work: return 'CONTINUE_OTHER_WORK'
        return 'REASSESS_EXTERNAL_DEPENDENCY'
    if p.active_seconds_since_advance - p.last_reassessment_at_seconds >= 900: return 'REASSESS_DELIVERY_ACTION'
    return 'CONTINUE_DELIVERY'


def newly_closed(original_scope, baseline_closed, verified_closed):
    """Sets of (repository, ticket); both closure states must be observed by host."""
    return len((set(original_scope) & set(verified_closed)) - set(baseline_closed))

@dataclass(frozen=True)
class ClosureReceipt:
    repository: str
    ticket: str
    assignment_id: str
    actor: str
    operation_id: str
    issue_closed: bool = False
    board_closed: bool = False
    verified: bool = False
    # Host confirms receipt is for an actual closure transition in this assignment.
    transition_verified: bool = False
    closure_kind: str = "UNKNOWN"  # reduced-scope closures reported separately


def closure_breakdown(original_scope, baseline_closed, verified_closed, receipts, *, assignment_id, actor):
    """Return (own FULL, own REDUCED, concurrent/unattributed/ambiguous).
    Count only current independently verified issue+board closures. Contradictory
    receipts never establish full completion; the host verifies actual disposition.
    """
    current=(set(original_scope)&set(verified_closed))-set(baseline_closed)
    seen={}; ticket_receipts={}
    for r in receipts:
        if not isinstance(r,ClosureReceipt) or not r.operation_id or not r.verified: continue
        seen.setdefault(r.operation_id,set()).add((r.repository,r.ticket,r.assignment_id,r.actor,r.closure_kind))
    for r in receipts:
        if (isinstance(r,ClosureReceipt) and r.verified and r.transition_verified and r.issue_closed and r.board_closed
            and r.operation_id and len(seen.get(r.operation_id,()))==1):
            ticket_receipts.setdefault((r.repository,r.ticket),set()).add((r.assignment_id,r.actor,r.closure_kind))
    full=set(); reduced=set()
    for key in current:
        values=ticket_receipts.get(key,set())
        if not assignment_id or not actor or len(values)!=1: continue
        if values=={(assignment_id,actor,'FULL')}: full.add(key)
        elif values=={(assignment_id,actor,'REDUCED')}: reduced.add(key)
    return len(full),len(reduced),len(current-full-reduced)


def closure_counts(original_scope, baseline_closed, verified_closed, receipts, *, assignment_id, actor, closure_kind="FULL"):
    """Compatibility pair: own selected kind, all other current new closures.
    Use closure_breakdown for unambiguous FULL/REDUCED/concurrent reporting.
    """
    full,reduced,other=closure_breakdown(original_scope,baseline_closed,verified_closed,receipts,assignment_id=assignment_id,actor=actor)
    if closure_kind=='FULL': return full,reduced+other
    if closure_kind=='REDUCED': return reduced,full+other
    return 0,full+reduced+other
