"""Non-blocking FAST communication and commit sidecar. Active time is host-measured
and persisted across same-task recovery; do not use wall time as active time.
Decisions are advisory and never override normal authority, fencing or Git gates.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Cadence:
    active_seconds: int = 0
    last_confirmed_slack_active_seconds: int = 0
    pending_slack: bool = False
    slack_permitted: bool = False
    destination_verified: bool = False
    owner_verified: bool = False
    active: bool = False
    changed_verified_increment: bool = False
    commit_permitted: bool = False
    verified_unpushed: bool = False
    push_permitted: bool = False
    git_operation_pending: bool = False
    stopped: bool = False
    read_only: bool = True
    unknown_git_effect: bool = False
    pending_lifecycle_event: str = ""  # durable unique event ID, verified by host
    lifecycle_event_confirmed: bool = False
    # Bound to the departing ticket for switches; host verifies durable checkpoint.
    repository: str | None = None
    ticket: str | None = None
    switch_checkpoint_verified: bool = False
    # Independent host observation of local candidate and expected remote DEV.
    publication_source_head: str | None = None
    publication_target_head: str | None = None
    publication_revision: str | None = None
    # Recovery may allow publication only after authority/fence and workspace
    # safety are independently revalidated. Default is no publication override.
    recovery_publication_safe: bool = False


def due(c: Cadence):
    if c.stopped or c.read_only or not c.owner_verified: return ()
    actions=[]
    if c.pending_slack:
        actions.append('RECONCILE_SLACK_POST')
    elif c.pending_lifecycle_event.strip() and not c.lifecycle_event_confirmed and c.slack_permitted and c.destination_verified:
        actions.append('POST_SLACK_LIFECYCLE')
    elif c.active and c.slack_permitted and c.destination_verified and 0<=c.last_confirmed_slack_active_seconds<=c.active_seconds and c.active_seconds-c.last_confirmed_slack_active_seconds>=900:
        actions.append('POST_SLACK_PROGRESS')
    if c.unknown_git_effect:
        actions.append('RECONCILE_GIT_EFFECT')
    elif not c.git_operation_pending:
        if c.changed_verified_increment and c.commit_permitted:
            actions.append('COMMIT_VERIFIED_INCREMENT')
        elif c.verified_unpushed and c.push_permitted:
            actions.append('PUSH_VERIFIED_INCREMENT')
    return tuple(actions)
