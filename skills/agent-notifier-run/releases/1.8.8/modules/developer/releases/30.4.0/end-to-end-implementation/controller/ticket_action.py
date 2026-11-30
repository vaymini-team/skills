"""Pure recommendations; not a dispatcher or a source of authority."""
from .branch_policy import ready, review_gate, closure, assignment_complete, deploy, historical_evidence
from .policy import Decision
from .lifecycle_policy import transition


def ticket_action(g, *, remote_closed=None, review_work_authorized=False):
    """All inputs are trusted host observations. Revalidate at actual dispatch.
    Review work is read-only unless edit authority is independently verified.
    Recommendations for promotion/integration require separate existing guards.
    """
    r=ready(g)
    if not r.allowed: return Decision('HOLD',r.reason)
    if remote_closed and not ((g.stage=='MASTER_SYNC' and closure(g).allowed) or (g.stage=='CLOSED' and assignment_complete(g).allowed)):
        return Decision('RECONCILE','Unexpected remote closure; reconcile ticket evidence')
    if g.stage=='BACKLOG':
        r=transition(g,'DEV',assigned=True)
        return Decision('SET_DEV_STATUS' if r.allowed else 'CONTINUE_OTHER_WORK', 'Set authoritative ticket status DEV and re-fetch before development' if r.allowed else r.reason)
    if g.stage=='CLOSED':
        return Decision('COMPLETE','Verified closed ticket') if remote_closed and assignment_complete(g).allowed else Decision('RECONCILE','Actual closure not corroborated')
    if g.boundary!='FULL' and assignment_complete(g).allowed:
        return Decision('BOUNDARY_COMPLETE','Assignment complete; ticket remains open')
    if g.stage in ('DEV','TEST','AWAITING_RELEASE_APPROVAL','PROD','MASTER_SYNC') and not historical_evidence(g, require_master=False) and not review_gate(g).allowed:
        if review_work_authorized and g.review_mode=='SELF_ALLOWED':
            return Decision('SELF_REVIEW','Complete candidate review and fix in DEV if authorized')
        return Decision('CONTINUE_OTHER_WORK','Resolve review gate without bypassing independent review')
    if g.stage=='MASTER_SYNC':
        if remote_closed is None: return Decision('RECONCILE','Observe actual remote ticket state before closure')
        r=closure(g)
        if r.allowed:
            return Decision('CONFIRM_CLOSED' if remote_closed else 'CLOSE_TICKET','Use same ticket; verify actual remote closure')
        return Decision('CONTINUE_OTHER_WORK',r.reason)
    if g.stage=='PROD' and not g.production_verified:
        r=deploy(g)
        return Decision('RECONCILE_DEPLOYMENT' if r.allowed else 'CONTINUE_OTHER_WORK', 'Observe deployment first; deploy only if still needed and authorized' if r.allowed else r.reason)
    return Decision('CONTINUE_LIFECYCLE','Reconcile next authorized stage; use promotion and transition guards')
