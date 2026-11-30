"""Preflight for Git integrations; actual effects/refs must be checked by host."""
from dataclasses import dataclass
from .branch_policy import valid_sha

@dataclass(frozen=True)
class MergeObservation:
    repository: str
    ticket: str
    source: str
    target: str
    source_head: str
    target_head: str
    merge_base: str
    result_head: str
    verified: bool = False
    owner_current: bool = False
    authority_current: bool = False
    workspace_preserved: bool = False
    expected_refs_current: bool = False
    contents_reviewed: bool = False
    concurrent_work_preserved: bool = False
    source_contains_candidate: bool = False
    fast_forward: bool = False
    conflicts_present: bool = False
    conflicts_resolved: bool = False
    resolution_reviewed: bool = False
    checks_verified: bool = False
    changed_candidate_approved: bool = False
    result_contains_both_heads: bool = False # verify actual ancestry of resolved DEV result


def merge_gate(repo, ticket, source, target, candidate_revision, o):
    """ALLOW is only preflight. Promotions are exact fast-forward only. A
    genuine DEV integration can have a new candidate, but must verify both
    sides and review/test the resolved result before publishing it.
    """
    if not repo or (not ticket and target!='MASTER'):
        return 'CHECK_MERGE_SAFETY'
    if target=='DEV' and source!='DEV':
        return 'RECONCILE_PROMOTION'
    if target!='DEV' and (source,target) not in (('DEV','TEST'),('TEST','PROD'),('PROD','MASTER')):
        return 'RECONCILE_PROMOTION'
    if (not isinstance(o, MergeObservation) or not o.verified
        or (o.repository,o.ticket,o.source,o.target)!=(repo,ticket,source,target)
        or not all(valid_sha(x) for x in (o.source_head,o.target_head,o.merge_base,o.result_head,candidate_revision))
        or not all((o.owner_current,o.authority_current,o.workspace_preserved,o.expected_refs_current,o.contents_reviewed,o.concurrent_work_preserved))):
        return 'CHECK_MERGE_SAFETY'
    if o.conflicts_present and not (o.conflicts_resolved and o.resolution_reviewed):
        return 'RECONCILE_MERGE_CONFLICTS'
    if target!='DEV':
        if (not o.fast_forward or o.conflicts_present or o.merge_base!=o.target_head
            or not o.source_contains_candidate or (source!='DEV' and o.source_head!=candidate_revision) or o.result_head!=candidate_revision):
            return 'RECONCILE_PROMOTION'
    else:
        if o.result_head!=candidate_revision:
            return 'CHECK_MERGE_SAFETY'
        if o.fast_forward and (o.merge_base!=o.target_head or o.source_head!=o.result_head or o.conflicts_present):
            return 'CHECK_MERGE_SAFETY'
        if not o.fast_forward and not o.result_contains_both_heads:
            return 'CHECK_MERGE_SAFETY'
        if not o.fast_forward and not o.changed_candidate_approved:
            return 'RECONCILE_MERGED_CANDIDATE'
    if not o.checks_verified: return 'VERIFY_MERGED_CANDIDATE'
    return 'ALLOW'
