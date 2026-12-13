"""Pure governance decisions over independently verified host observations.
Not a Git driver. No permissions, locks, approvals or evidence are created here.
The adapter must atomically revalidate authority and expected refs at dispatch.
"""
from dataclasses import dataclass, field
import re

VERSION = '12.0.0'
SHA = re.compile(r'(?:[0-9a-f]{40}|[0-9a-f]{64})\Z')

def valid_sha(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None

@dataclass(frozen=True)
class Candidate:
    revision: str
    tickets: tuple[str, ...]
    artifact: str | None = None

@dataclass(frozen=True)
class HistoricalRelease:
    # Host verifies immutable historical receipt and current inclusion independently.
    repository: str
    ticket: str
    candidate: Candidate
    current_prod: str
    receipt_verified: bool = False
    inclusion_verified: bool = False
    requirements_still_valid: bool = False
    closure_verified: bool = False
    current_production_verified: bool = False

@dataclass(frozen=True)
class Governance:
    project: str
    repository: str
    ticket: str
    owner: str
    stage: str
    boundary: str  # DEV, TEST, FULL
    policy_source: str = ''
    policy_digest: str = ''
    policy_version: str = VERSION
    policy_current: bool = False
    authority_current: bool = False
    owner_current: bool = False
    mapping_verified: bool = False
    stopped: bool = False
    permissions: frozenset[str] = frozenset()
    refs: dict[str, str] = field(default_factory=dict)  # actual observed heads
    candidate: Candidate | None = None
    dev_verified: bool = False
    candidate_contents_approved: bool = False
    test_verified: bool = False
    approval_candidate: Candidate | None = None
    approval_current: bool = False
    approval_target: str | None = None
    deployed_candidate: Candidate | None = None
    production_verified: bool = False
    requirements_verified: bool = False
    closure_confirmed: bool = False
    sync_verified: bool = False
    integration_owner_current: bool = False
    unknown_operation: bool = False
    historical_release: HistoricalRelease | None = None
    # Review policy and evidence are trusted host observations. Fail closed on unknown policy.
    review_mode: str = 'UNKNOWN'  # SELF_ALLOWED or INDEPENDENT_REQUIRED
    review_kind: str = 'NONE'  # SELF or INDEPENDENT
    review_candidate: Candidate | None = None
    review_coverage_verified: bool = False
    reviewer_status: str = 'UNKNOWN'  # diagnostic only when effective policy permits SELF
    # These are trusted, candidate-bound observations, not agent self-reports.

    @property
    def branches(self):
        return {x: f'{self.project}-{x.lower()}' for x in ('DEV','TEST','PROD')} | {'MASTER':'master'}

@dataclass(frozen=True)
class Verdict:
    allowed: bool
    reason: str

def allow(reason): return Verdict(True, reason)
def deny(reason): return Verdict(False, reason)

def ready(g):
    if g.stopped: return deny('Explicit stop')
    if not (g.policy_current and g.authority_current and g.owner_current and g.mapping_verified): return deny('Policy, authority, owner or mapping unverified')
    if g.policy_version != VERSION or not g.policy_source.strip() or not re.fullmatch(r'[0-9a-f]{64}',g.policy_digest): return deny('Invalid canonical policy identity')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', g.project) or not all(x.strip() for x in (g.repository,g.ticket,g.owner)): return deny('Invalid identity')
    if g.stage not in ('BACKLOG','DEV','TEST','AWAITING_RELEASE_APPROVAL','PROD','MASTER_SYNC','CLOSED') or g.boundary not in ('DEV','TEST','FULL'): return deny('Invalid lifecycle or boundary')
    if g.unknown_operation: return deny('Reconcile unknown operation before writes')
    return allow('Governance prerequisites observed')

def candidate_valid(g):
    c=g.candidate
    return (c is not None and valid_sha(c.revision) and bool(c.tickets) and len(set(c.tickets))==len(c.tickets) and all(t.strip() for t in c.tickets) and g.ticket in c.tickets and (c.artifact is None or re.fullmatch(r'sha256:[0-9a-f]{64}', c.artifact) is not None))

def review_gate(g):
    if g.review_mode not in ('SELF_ALLOWED', 'INDEPENDENT_REQUIRED'):
        return deny('Effective review policy unverified')
    if not (candidate_valid(g) and g.review_candidate == g.candidate and g.review_coverage_verified):
        return deny('Exact candidate review coverage unverified')
    if g.review_kind == 'INDEPENDENT':
        return allow('Verified independent review')
    if g.review_kind == 'SELF' and g.review_mode == 'SELF_ALLOWED':
        return allow('Verified permitted self-review')
    return deny('Required independent review or permitted self-review evidence missing')

def dev_write(g, branch, operation):
    r=ready(g)
    if not r.allowed: return r
    if operation not in ('edit','commit','push','merge'): return deny('Unsupported write; separate owner-approved workflow required')
    if operation not in g.permissions: return deny('Operation not authorized')
    if g.stage!='DEV' or branch!=g.branches['DEV']: return deny('Ordinary development only in DEV')
    if not g.sync_verified: return deny('Synchronize safely before writing')
    if operation in ('push','merge') and not g.integration_owner_current: return deny('Shared publication requires integration owner')
    return allow('Authorized DEV operation; verify actual effect')

def promotion(g, source, target, revision, expected_target, *, source_contains_candidate=False, fast_forward=False):
    r=ready(g)
    if not r.allowed: return r
    b=g.branches
    path={(b['DEV'],b['TEST']):('DEV','TEST','promote_test'),(b['TEST'],b['PROD']):('AWAITING_RELEASE_APPROVAL','PROD','promote_prod'),(b['PROD'],b['MASTER']):('MASTER_SYNC','MASTER','sync_master')}
    if (source,target) not in path: return deny('Invalid promotion path')
    stage,dest,permission=path[source,target]
    if g.stage!=stage or permission not in g.permissions or not g.integration_owner_current: return deny('Wrong lifecycle or missing publication authority')
    if g.boundary=='DEV' or (g.boundary=='TEST' and dest!='TEST'): return deny('Outside assignment delivery boundary')
    if not candidate_valid(g) or revision!=g.candidate.revision or not g.candidate_contents_approved: return deny('Candidate identity or bundled scope not verified')
    if not valid_sha(expected_target) or not valid_sha(g.refs.get(source)) or g.refs.get(target)!=expected_target: return deny('Unknown/stale source or target ref')
    if not fast_forward or not source_contains_candidate: return deny('Exact fast-forward and source ancestry required')
    if not g.dev_verified: return deny('Developer checks missing')
    if dest!='TEST' and (g.refs.get(source)!=revision or not g.test_verified or not g.approval_current or g.approval_candidate!=g.candidate or g.approval_target!=b['PROD']): return deny('Exact TEST evidence and candidate-bound current approval required')
    if dest!='TEST' and not review_gate(g).allowed: return review_gate(g)
    if dest=='MASTER' and (g.deployed_candidate!=g.candidate or not g.production_verified or g.refs.get(b['PROD'])!=revision): return deny('Actual verified production required')
    return allow('Eligible for atomic authorized promotion; verify target afterward')

def deploy(g):
    r=ready(g)
    if not r.allowed: return r
    b=g.branches
    if g.stage!='PROD' or g.boundary!='FULL' or 'deploy' not in g.permissions: return deny('Deployment outside scope')
    if not candidate_valid(g) or g.refs.get(b['PROD'])!=g.candidate.revision or not (g.dev_verified and g.test_verified and g.candidate_contents_approved and g.approval_current and g.approval_candidate==g.candidate and g.approval_target==b['PROD']): return deny('Missing exact approved release')
    if not review_gate(g).allowed: return review_gate(g)
    return allow('Eligible for authorized deployment; verify actual artifact and behavior')

def closure(g):
    r=ready(g)
    if not r.allowed: return r
    if g.stage!='MASTER_SYNC' or g.boundary!='FULL' or 'close' not in g.permissions: return deny('Closure outside scope or lifecycle')
    if not (full_evidence(g) or historical_evidence(g)): return deny('Release, requirements or MASTER alignment unverified')
    return allow('Eligible for authorized closure; verify actual ticket state')

def full_evidence(g):
    b=g.branches
    return bool(review_gate(g).allowed and candidate_valid(g) and g.requirements_verified and g.dev_verified and g.test_verified and g.candidate_contents_approved and g.approval_current and g.approval_candidate==g.candidate and g.approval_target==b['PROD'] and g.production_verified and g.deployed_candidate==g.candidate and g.refs.get(b['PROD'])==g.refs.get(b['MASTER'])==g.candidate.revision)

def assignment_complete(g):
    r=ready(g)
    if not r.allowed: return r
    if not g.requirements_verified: return deny('Original acceptance set not verified')
    if g.boundary=='DEV':
        return allow('DEV assignment complete; ticket stays open') if g.stage=='DEV' and g.dev_verified and g.sync_verified else deny('DEV evidence missing')
    if g.boundary=='TEST':
        return allow('TEST assignment complete; ticket stays open') if g.stage in ('TEST','AWAITING_RELEASE_APPROVAL') and candidate_valid(g) and g.dev_verified and g.candidate_contents_approved and g.test_verified and review_gate(g).allowed and g.refs.get(g.branches['TEST'])==g.candidate.revision else deny('TEST evidence missing')
    historical=historical_evidence(g, require_closed=True)
    return allow('Full lifecycle verified') if g.stage=='CLOSED' and g.closure_confirmed and (full_evidence(g) or historical) else deny('Full lifecycle remains open')


def historical_evidence(g, *, require_closed=False, require_master=True):
    """Verified historical receipt AND actual current production inclusion.
    Receipt covers original candidate review, testing, authorization and deployment.
    Current inclusion must establish retained functionality, not ancestry alone.
    Closure is deliberately not a prerequisite to closing an older open ticket.
    """
    h=g.historical_release; b=g.branches
    return bool(h and candidate_valid(g) and g.requirements_verified
                and h.repository==g.repository and h.ticket==g.ticket
                and h.candidate==g.candidate and valid_sha(h.current_prod)
                and h.current_prod==g.refs.get(b['PROD'])
                and (not require_master or h.current_prod==g.refs.get(b['MASTER']))
                and h.receipt_verified and h.inclusion_verified
                and h.requirements_still_valid and h.current_production_verified
                and (not require_closed or h.closure_verified))
