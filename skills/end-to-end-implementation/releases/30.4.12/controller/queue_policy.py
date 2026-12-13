"""Deterministic selection from an explicitly authorized finite queue.
A selection is not a claim. Host must atomically claim/fence and re-fetch DEV.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class QueueItem:
    repository: str
    ticket: str
    authorized: bool
    eligible: bool
    priority: int = 0
    closed_verified: bool = False
    deferred: bool = False
    prerequisite_changed: bool = False
    owned_elsewhere: bool = False
    paused: bool = False
    issue_closed: bool | None = None
    board_closed: bool | None = None
    stage: str | None = None  # actual independently observed board stage
    closure_kind: str = "UNKNOWN"  # FULL, REDUCED, UNKNOWN; host verifies actual disposition
    reduced_closure: object = None
    # Host verifies current owner instruction, exact item, open issue and actual board stage.
    inactive_authority_verified: bool = False
    inactive_authority_ref: str = ''
    inactive_reason: str = ''


def verified_inactive(i):
    return (i.stage in ('PARKED','DEFERRED','PAUSED','BLOCKED')
            and i.issue_closed is False and i.board_closed is False
            and i.inactive_authority_verified is True
            and isinstance(i.inactive_authority_ref,str) and bool(i.inactive_authority_ref.strip())
            and isinstance(i.inactive_reason,str) and bool(i.inactive_reason.strip())
            and not i.prerequisite_changed and not i.owned_elsewhere)

@dataclass(frozen=True)
class QueueDecision:
    action: str
    item: QueueItem | None = None


def select(items, *, queue_authority_current=False, stop_requested=False, active_or_pending=False):
    if stop_requested: return QueueDecision('STOP')
    if not queue_authority_current: return QueueDecision('HOLD')
    if active_or_pending: return QueueDecision('OBSERVE')
    keys=[(i.repository,i.ticket) for i in items]
    if len(set(keys))!=len(keys) or any(not r.strip() or not t.strip() for r,t in keys): return QueueDecision('RECONCILE')
    from .completion_quality import reduced_closure_valid
    remaining=[]
    candidates=[]
    reconcile=[]
    recover=[]
    ranks={'TEST':0,'MASTER_SYNC':1,'PROD':1,'AWAITING_RELEASE_APPROVAL':1,'DEV':2,'BACKLOG':3,'OPEN':3}
    inactive={'PARKED','DEFERRED','BLOCKED','PAUSED'}
    for i in items:
        if not i.authorized: continue
        if i.closed_verified:
            if (i.stage!='CLOSED' or i.issue_closed is not True or i.board_closed is not True
                or i.closure_kind not in ('FULL','REDUCED')
                or (i.closure_kind=='REDUCED' and not reduced_closure_valid(i.reduced_closure,i.repository,i.ticket))):
                return QueueDecision('RECONCILE',i)
            continue
        if i.stage=='CLOSED' or i.issue_closed is True or i.board_closed is True:
            return QueueDecision('RECONCILE',i)
        remaining.append(i)
        # Explicit inactive stages never dispatch even if an old eligibility flag
        # remains true. Reactivation requires a verified active stage first.
        if i.stage in inactive:
            if not verified_inactive(i): recover.append(i)
            continue
        held=i.paused or i.owned_elsewhere or not i.eligible or (i.deferred and not i.prerequisite_changed)
        if i.stage not in ranks:
            if not held: return QueueDecision('RECONCILE',i)
            reconcile.append(i)
            continue
        if not held: candidates.append(i)
        else: recover.append(i)
    if candidates:
        return QueueDecision('CLAIM_NEXT',sorted(candidates,key=lambda i:(ranks[i.stage],-i.priority,i.repository,i.ticket))[0])
    if reconcile: return QueueDecision('RECONCILE',reconcile[0])
    if recover: return QueueDecision('REASSESS_EXTERNAL_DEPENDENCY',recover[0])
    return QueueDecision('QUEUE_DEFERRED' if remaining else 'QUEUE_COMPLETE')
