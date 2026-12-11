"""Explicit reduced-scope closure is not functional or production completion.
Trusted host facts only; no permission is granted by these decisions.
"""
from dataclasses import dataclass
from .branch_policy import valid_sha

@dataclass(frozen=True)
class ReducedClosure:
    repository: str
    ticket: str
    candidate_revision: str
    original_ids: tuple[str, ...]
    verified_ids: tuple[str, ...]
    deferred_ids: tuple[str, ...]
    approval_ref: str = ''
    debt_ref: str = ''
    debt_owner: str = ''
    verified: bool = False
    exact_owner_approval: bool = False
    source_verified: bool = False
    debt_open_verified: bool = False
    debt_coverage_verified: bool = False
    mandatory_restrictions_satisfied: bool = False


def reduced_closure_valid(o, repository, ticket, revision=None, original_ids=None):
    """Require exact partition and durable accountable debt before reduced close.
    Host verifies the actual owner decision, original IDs, source and open debt.
    """
    if not isinstance(o, ReducedClosure): return False
    if (o.repository,o.ticket)!=(repository,ticket) or not repository or not ticket: return False
    if not valid_sha(o.candidate_revision) or (revision is not None and o.candidate_revision!=revision): return False
    if not all(isinstance(x,str) and x.strip() for x in (o.approval_ref,o.debt_ref,o.debt_owner)): return False
    groups=(o.original_ids,o.verified_ids,o.deferred_ids)
    if any(not isinstance(g,tuple) or any(not isinstance(x,str) or not x.strip() for x in g) or len(set(g))!=len(g) for g in groups): return False
    original,verified,deferred=map(set,groups)
    if not original or not verified or not deferred or verified&deferred or verified|deferred!=original: return False
    if original_ids is not None and original!=set(original_ids): return False
    return all(x is True for x in (o.verified,o.exact_owner_approval,o.source_verified,o.debt_open_verified,o.debt_coverage_verified,o.mandatory_restrictions_satisfied))


def plan_reduced_close(governance, observation, *, original_ids, assignment_verified=False):
    """Separate action only for a specific owner-approved narrowed outcome.
    Never set normal FULL completion flags from this receipt.
    """
    from .branch_policy import ready, candidate_valid
    from .execution import ExecutionDecision
    g=governance
    def decision(action,reason):
        return ExecutionDecision(action,reason,g.repository,g.ticket,observation,g.candidate)
    if g.stopped: return decision('STOP','Explicit stop')
    if (not assignment_verified or not ready(g).allowed or 'close' not in g.permissions
        or not candidate_valid(g) or g.stage not in ('TEST','AWAITING_RELEASE_APPROVAL','PROD','MASTER_SYNC')
        or not reduced_closure_valid(observation,g.repository,g.ticket,g.candidate.revision,original_ids)):
        return decision('RECONCILE_REDUCED_SCOPE','Verify exact approval, source and accountable outstanding debt before reduced closure')
    return decision('CLOSE_REDUCED_SCOPE','Close only approved narrowed scope; retain remaining requirements, not FULL completion')


@dataclass(frozen=True)
class RemainingDisposition:
    repository: str
    ticket: str
    debt_ref: str
    deferred_ids: tuple[str,...]
    disposition: str  # BLOCKED or OUTSIDE_SCOPE; actionable work continues instead
    reason: str
    verified: bool=False


def remaining_dispositions_valid(queue):
    """Only a verified disposition for each reduced closure permits an incomplete
    terminal result. Host independently verifies scope or exhausted recovery,
    current debt owner and that no authorized actionable work is being skipped.
    """
    reduced=[i for i in queue.items if i.closure_kind=='REDUCED']
    rows=queue.remaining_dispositions
    if not reduced or not isinstance(rows,tuple) or len(rows)!=len(reduced): return False
    if any(not isinstance(x,RemainingDisposition) or x.verified is not True or x.disposition not in ('BLOCKED','OUTSIDE_SCOPE') or not isinstance(x.reason,str) or not x.reason.strip() or not isinstance(x.deferred_ids,tuple) or any(not isinstance(k,str) or not k.strip() for k in x.deferred_ids) for x in rows): return False
    keys={(x.repository,x.ticket):x for x in rows}
    if len(keys)!=len(rows): return False
    for i in reduced:
        o=i.reduced_closure; x=keys.get((i.repository,i.ticket))
        if not reduced_closure_valid(o,i.repository,i.ticket) or x is None or x.debt_ref!=o.debt_ref or set(x.deferred_ids)!=set(o.deferred_ids) or len(x.deferred_ids)!=len(o.deferred_ids): return False
    return True
