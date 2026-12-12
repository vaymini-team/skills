"""Validate a proposed ticket transition against trusted observations, not text reports."""
from .branch_policy import ready, allow, deny, candidate_valid, full_evidence, review_gate, historical_evidence

def transition(g, destination, *, same_ticket=True, assigned=False, test_failed=False, candidate_invalidated=False, production_failed=False):
    r=ready(g)
    if not r.allowed: return r
    if not same_ticket or 'update_ticket' not in g.permissions: return deny('Ticket identity or update authority missing')
    b=g.branches; c=g.candidate
    if g.stage=='BACKLOG' and destination=='DEV' and assigned: return allow('Assignment observed; set authoritative DEV status and verify before development')
    if g.stage=='DEV' and destination=='TEST' and g.boundary in ('TEST','FULL') and candidate_valid(g) and g.dev_verified and g.candidate_contents_approved and g.refs.get(b['TEST'])==c.revision: return allow('Confirmed TEST promotion')
    if g.stage in ('TEST','AWAITING_RELEASE_APPROVAL') and destination=='DEV' and (test_failed or candidate_invalidated): return allow('Same ticket returns to DEV; invalidate old test/approval evidence')
    if g.stage=='TEST' and destination=='AWAITING_RELEASE_APPROVAL' and not (test_failed or candidate_invalidated) and candidate_valid(g) and g.dev_verified and g.candidate_contents_approved and g.test_verified and review_gate(g).allowed and g.refs.get(b['TEST'])==c.revision: return allow('Integrated TEST evidence confirmed')
    if g.stage=='AWAITING_RELEASE_APPROVAL' and destination=='PROD' and g.boundary=='FULL' and not (test_failed or candidate_invalidated) and candidate_valid(g) and g.dev_verified and g.candidate_contents_approved and g.test_verified and review_gate(g).allowed and g.approval_current and g.approval_candidate==c and g.approval_target==b['PROD'] and g.refs.get(b['PROD'])==c.revision: return allow('Confirmed approved PROD promotion')
    if g.stage=='PROD' and destination=='DEV' and production_failed: return allow('Route production defect back to DEV; rollback separately authorized')
    if g.stage=='PROD' and destination=='MASTER_SYNC' and g.boundary=='FULL' and not production_failed and candidate_valid(g) and g.dev_verified and g.test_verified and review_gate(g).allowed and g.candidate_contents_approved and g.approval_current and g.approval_candidate==c and g.approval_target==b['PROD'] and g.production_verified and g.deployed_candidate==c and g.refs.get(b['PROD'])==c.revision: return allow('Verified production')
    if g.stage=='PROD' and destination=='MASTER_SYNC' and g.boundary=='FULL' and not production_failed and historical_evidence(g, require_master=False): return allow('Verified newer production contains original release')
    if g.stage=='MASTER_SYNC' and destination=='CLOSED' and g.boundary=='FULL' and 'close' in g.permissions and g.closure_confirmed and (full_evidence(g) or historical_evidence(g)): return allow('Closure independently observed')
    return deny('Invalid lifecycle transition or missing evidence')
