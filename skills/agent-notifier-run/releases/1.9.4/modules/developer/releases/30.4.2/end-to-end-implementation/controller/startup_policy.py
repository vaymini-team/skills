"""Startup gate. Host supplies verified user selections; no live prompting or persistence."""
from dataclasses import dataclass
from .recovery_policy import decide_next, RecoveryDecision

from .installation import VERSION
BANNER = f'End-to-End Implementation v{VERSION}'
QUESTION = 'How fast do you want to go?'
STARTUP_MESSAGE = BANNER + '\n' + QUESTION

@dataclass(frozen=True)
class StartupSelection:
    task_id: str
    session_id: str
    asked: bool = False
    response: str | None = None
    user_response_verified: bool = False
    # Only set by a trusted host after verifying authorized automatic rollover
    # and the previous direct FAST selection for this same active assignment.
    same_task_rollover_verified: bool = False
    skill_version: str = VERSION
    managed_assignment_bound: bool = False


def startup_gate(task_id, session_id, selection=None, *, stopped=False):
    """None means proceed through normal authority and recovery checks."""
    if stopped:
        return RecoveryDecision('STOP', 'Explicit stop')
    if selection is not None and selection.skill_version != VERSION:
        return RecoveryDecision('RECONCILE_SKILL_VERSION', 'Reload matching current skill files before dispatch')
    if selection is not None and selection.managed_assignment_bound and selection.task_id != task_id:
        return RecoveryDecision('RECONCILE_MANAGED_ASSIGNMENT', 'Managed speed selection belongs to another assignment')
    if (not selection or not task_id or not session_id or
            selection.session_id != session_id):
        return RecoveryDecision('ASK_SPEED', STARTUP_MESSAGE)
    if (selection.same_task_rollover_verified and selection.response is None
            and selection.task_id == task_id):
        return None
    # A direct, verified answer supplied with this task is sufficient; asking is not a gate.
    if not selection.asked and not (selection.task_id == task_id
            and selection.user_response_verified and selection.response is not None):
        return RecoveryDecision('ASK_SPEED', STARTUP_MESSAGE)
    if not selection.user_response_verified or selection.response is None:
        return RecoveryDecision('WAIT_SPEED', 'Await direct user speed selection')
    if isinstance(selection.response, str) and selection.response.strip().casefold() == 'fast':
        return None
    return RecoveryDecision('WAIT_MODE_DEFINITION', 'Other speed modes are undefined; await instructions')


def decide_session(status, checkpoint, observed, governance, sidecar, *, selection=None, **kwargs):
    """Recommended project dispatch entry; FAST never bypasses existing gates."""
    gate = startup_gate(observed.task_id, observed.session_id, selection,
                        stopped=observed.stop_requested or governance.stopped)
    if gate is not None:
        return gate
    return decide_next(status, checkpoint, observed, governance, sidecar, **kwargs)
