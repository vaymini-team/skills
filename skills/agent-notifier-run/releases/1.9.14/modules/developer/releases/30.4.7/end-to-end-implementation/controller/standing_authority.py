"""Resolve owner-adopted standing authority from trusted host evidence.
No dispatch, permission creation or approval impersonation. Revalidate at dispatch.
"""
from dataclasses import dataclass, replace
from .branch_policy import ready, candidate_valid, review_gate, deny, allow

DEV = frozenset({'edit','commit','push','merge','create_pr','update_ticket','test','review','checkpoint','replacement_session'})
TEST = DEV | {'promote_test'}
FULL = TEST | {'promote_prod','deploy','sync_master','close'}
BOUNDARIES = {'DEV':DEV, 'TEST':TEST, 'FULL':FULL}
RELEASE = frozenset({'promote_prod','deploy','sync_master','close'})

@dataclass(frozen=True)
class StandingGrant:
    grant_id: str
    repository: str
    ticket: str
    owner: str
    policy_digest: str
    boundary: str
    operations: frozenset[str]
    current_verified: bool = False  # host verifies owner adoption, expiry, revocation, latest scope
    release_mode: str = 'MANUAL'
    release_target: str = ''
    eligible_tickets: frozenset[str] = frozenset()


def resolve(g, grant, *, host_permitted, policy_permitted, release_conditions_verified=False):
    """Return (verdict, governance). Denied result must never be dispatched.
    Host and policy sets must already incorporate explicit exclusions and current restrictions.
    release_conditions_verified is trusted candidate-specific evidence of all standing grant criteria,
    including required external checks, risk/category, artifact and bundled scope, not agent text.
    Manual mode preserves only independently established explicit candidate approval in g.
    """
    r=ready(g)
    if not r.allowed: return r, replace(g,permissions=frozenset(),approval_current=False)
    if (not grant.current_verified or not grant.grant_id.strip() or
        (grant.repository,grant.ticket,grant.owner,grant.policy_digest)!=(g.repository,g.ticket,g.owner,g.policy_digest) or
        grant.boundary not in BOUNDARIES or grant.release_mode not in ('MANUAL','STANDING') or
        not grant.operations <= BOUNDARIES[grant.boundary]):
        return deny('Standing grant invalid, stale, or outside scope'), replace(g,permissions=frozenset(),approval_current=False)
    permissions=grant.operations & BOUNDARIES[g.boundary] & host_permitted & policy_permitted
    scoped=replace(g,permissions=frozenset(permissions))
    if grant.release_mode=='MANUAL':
        return allow('Routine authority resolved; actual manual release gate preserved'), scoped
    # Never fall back to old explicit approval on a failed standing grant validation.
    scoped=replace(scoped,approval_current=False,approval_candidate=None,approval_target=None)
    if (grant.boundary=='FULL' and g.boundary=='FULL' and grant.release_target==g.branches['PROD']
        and RELEASE <= permissions and candidate_valid(g) and set(g.candidate.tickets)<=grant.eligible_tickets
        and g.dev_verified and g.test_verified and g.candidate_contents_approved
        and review_gate(g).allowed and release_conditions_verified):
        scoped=replace(scoped,approval_current=True,approval_candidate=g.candidate,approval_target=grant.release_target)
        return allow('Standing release conditions verified for exact candidate; no new authorization request'),scoped
    return allow('Routine authority resolved; standing release conditions not yet satisfied'),scoped
