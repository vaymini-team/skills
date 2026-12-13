"""Optional combined-release planning. Trusted host evidence, not a permission grant.
A candidate is indivisible: never silently remove unready tickets from its contents.
"""
from dataclasses import dataclass
from .branch_policy import valid_sha, Candidate

@dataclass(frozen=True)
class BatchItem:
    ticket: str
    ready: bool = False
    authorized: bool = False
    candidate: Candidate | None = None
    urgent: bool = False

@dataclass(frozen=True)
class BatchDecision:
    action: str
    tickets: tuple[str, ...] = ()


def plan_batch(candidate, items, *, contents_verified=False, current_verified=False,
               stopped=False, compatible=False):
    if stopped: return BatchDecision('STOP')
    if not current_verified or not contents_verified or not candidate or not valid_sha(candidate.revision):
        return BatchDecision('RECONCILE_BATCH')
    keys=[i.ticket for i in items]
    if not candidate.tickets or len(set(candidate.tickets))!=len(candidate.tickets) or len(set(keys))!=len(keys) or set(keys)!=set(candidate.tickets) or any(not t.strip() for t in keys):
        return BatchDecision('RECONCILE_BATCH')
    if any(not i.authorized or not i.ready or i.candidate!=candidate for i in items):
        return BatchDecision('PREPARE_ELIGIBLE_CANDIDATE')
    if len(items)>1 and not compatible:
        return BatchDecision('PREPARE_ELIGIBLE_CANDIDATE')
    return BatchDecision('TEST_EXACT_CANDIDATE',tuple(sorted(keys)))
