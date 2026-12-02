"""Prioritize an already reviewed, verified, eligible PR result; no live Git writes.
A trusted adapter must read the PR, permission/protection checks and candidate again.
"""
from dataclasses import dataclass
from .branch_policy import Governance, candidate_valid, dev_write, review_gate
from .merge_safety import MergeObservation, merge_gate

@dataclass(frozen=True)
class ExistingPR:
    governance: Governance
    number: int
    source_branch: str
    target_branch: str
    merge: MergeObservation
    current_verified: bool = False
    open_ready: bool = False
    source_authorized: bool = False
    required_gates_verified: bool = False
    included_scope_verified: bool = False
    not_already_integrated: bool = False
    review_verified: bool = False
    checks_verified: bool = False


def eligible_pr(g, p):
    if not isinstance(p,ExistingPR) or p.governance!=g or not isinstance(g,Governance): return False
    if not (type(p.number) is int and p.number>0 and p.source_branch and p.source_branch!=p.target_branch
        and p.target_branch==g.branches['DEV'] and p.source_branch not in g.branches.values()
        and all(x is True for x in (p.current_verified,p.open_ready,p.source_authorized,p.required_gates_verified,
                                    p.included_scope_verified,p.not_already_integrated,p.review_verified,p.checks_verified))
        and dev_write(g,p.target_branch,'merge').allowed and candidate_valid(g)
        and g.candidate_contents_approved and g.dev_verified and review_gate(g).allowed): return False
    m=p.merge
    return (isinstance(m,MergeObservation) and m.target_head==g.refs.get(p.target_branch) and m.target_head!=m.result_head
        and merge_gate(g.repository,g.ticket,'DEV','DEV',g.candidate.revision,m)=='ALLOW')


def verify_pr_dispatch(adapter, decision):
    """Independent fresh PR observation; no permission inference from a draft."""
    from .execution_boundary import assignment_matches
    try:
        if not assignment_matches(adapter,decision.assignment_id): return False
        p=decision.underlying
        if not isinstance(p,ExistingPR): return False
        g=p.governance
        return bool(eligible_pr(g,p) and (decision.repository,decision.ticket,decision.candidate)==(g.repository,g.ticket,g.candidate)
            and (decision.expected_source_head,decision.expected_target_head,decision.publication_revision)==(p.merge.source_head,p.merge.target_head,p.merge.result_head)
            and decision.merge_evidence==p.merge and adapter.read_existing_pr_evidence(decision)==p)
    except Exception:
        return False
