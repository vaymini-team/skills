"""Offline reference policy: validates reports and recommends, never executes, actions.
All Observation fields must come from a trusted host adapter, not agent output.
The caller must persist counters, fence owners and revalidate authority atomically
before dispatch. This module does not implement those effects.
"""
from dataclasses import dataclass
from pathlib import Path
import json
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
ACTIVE = frozenset('INITIALIZING IMPLEMENTING VERIFYING CHECKPOINTING INTEGRATING DELIVERING RECOVERING'.split())
UNFINISHED = frozenset(('TODO', 'DOING', 'BLOCKED'))
VALIDATORS = {name: Draft202012Validator(json.loads((ROOT/'schemas'/f'{name}.schema.json').read_text())) for name in ('execution-status','checkpoint')}

@dataclass(frozen=True)
class Observation:
    task_id: str
    session_id: str
    generation: int
    minimum_sequence: int  # last accepted sequence; equal may be observed repeatedly, never redispatched
    activity: str  # BUSY, ENDED, LOCKED, LOST, UNKNOWN
    authority_current: bool = False
    stop_requested: bool = False
    completion_verified: bool = False
    actionable_verified: bool = False
    old_owner_fenced: bool = False
    replacement_authorized: bool = False
    checkpoint_accessible: bool = False
    same_session_resume_supported: bool = False
    replacement_supported: bool = False
    quota_permits: bool = False
    resume_attempts: int = 0  # durable counter per premature-stop incident
    successor_attempts: int = 0  # durable counter per interruption
    dispatch_pending: bool = False  # reservation/outstanding dispatch in host store
    retry_after_pending: bool = False
    stall_threshold_reached: bool = False
    checkpoint_due: bool = False
    alternative_route_verified: bool = False  # distinct viable method, not unchanged retry
    recovery_diagnostic_verified: bool = False  # permitted inspection after locked/lost session
    review_required: bool = False  # independently derived from original assignment
    review_completion_verified: bool = False  # trusted coverage/revision evidence, not agent claim

@dataclass(frozen=True)
class Decision:
    action: str
    reason: str

def validate_pair(status, checkpoint):
    """Return errors; structural validation is not evidence verification."""
    errors=[]
    for name, obj in [('execution-status', status), ('checkpoint', checkpoint)]:
        errors.extend(f'{name}:{e.json_path}: {e.message}' for e in VALIDATORS[name].iter_errors(obj))
    if errors: return errors
    for key in ('task_id','session_id','owner_generation','sequence','state','reason','next_action','checkpoint_ref'):
        if status[key] != checkpoint[key]: errors.append(f'mismatch: {key}')
    ledger=checkpoint['ledger']; ids=[item['id'] for item in ledger]
    if len(set(ids)) != len(ids): errors.append('duplicate requirement ID')
    ops=[item['id'] for item in checkpoint['operations']]
    if len(set(ops)) != len(ops): errors.append('duplicate operation ID')
    remaining={item['id'] for item in ledger if item['state'] in UNFINISHED}
    if set(status['remaining_requirement_ids']) != remaining: errors.append('remaining requirements mismatch')
    if status['actionable_work_remaining'] and not any(item['state'] in ('TODO','DOING') for item in ledger): errors.append('actionable flag without actionable ledger item')
    if status['state']=='COMPLETE' and (remaining or not any(item['state']=='VERIFIED' for item in ledger)):
        errors.append('no verified completion ledger')
    if status['state']=='COMPLETE' and checkpoint['working_tree']=='DIRTY' and checkpoint['permissions']['commit']=='YES':
        # Conservative reference policy: a host may require evidence that remaining dirty files are unrelated.
        errors.append('dirty completion requires independent reconciliation')
    return errors

def decide(status, checkpoint, observed: Observation):
    """Pure policy; does not persist or dispatch. Unknown observations fail closed."""
    def result(action, reason): return Decision(action, reason)
    if observed.stop_requested: return result('STOP', 'Current explicit stop overrides reports')
    if not observed.authority_current: return result('HOLD', 'Current authority unverified or revoked')
    if observed.activity not in ('BUSY','ENDED','LOCKED','LOST','UNKNOWN') or observed.resume_attempts<0 or observed.successor_attempts<0:
        return result('HOLD','Invalid trusted observation')
    errors=validate_pair(status,checkpoint)
    if errors: return result('RECONCILE','; '.join(errors))
    if (status['task_id'],status['session_id'],status['owner_generation']) != (observed.task_id,observed.session_id,observed.generation) or status['sequence']<observed.minimum_sequence:
        return result('RECONCILE','Stale or foreign report')
    state=status['state']; reason=status['reason']
    if state in ('PAUSED','CANCELLED'): return result('STOP','Explicit terminal stop state')
    if observed.activity=='BUSY': return result('OBSERVE','No overlapping prompts; checkpoint at next safe boundary')
    if observed.dispatch_pending: return result('OBSERVE','Existing dispatch reservation; do not duplicate')
    if state=='COMPLETE':
        if observed.review_required and not observed.review_completion_verified:
            return result('RECONCILE','Required review coverage and final pass not corroborated')
        return result('COMPLETE','Corroborated completion') if observed.completion_verified else result('RECONCILE','Completion evidence not corroborated')
    if observed.activity=='UNKNOWN':
        return result('INSPECT','Stall threshold reached; inspect host') if observed.stall_threshold_reached else result('OBSERVE','Activity unknown; no restart')
    if not observed.quota_permits or observed.retry_after_pending or reason=='QUOTA_LIMIT':
        return result('SUSPEND','Respect provider quota and retry-after')
    # A blocked report is not authoritative if a trusted host verifies an available
    # scoped remedy or independent action. Approval itself cannot be bypassed.
    blocked_report=state in ('BLOCKED','WAITING_APPROVAL')
    if reason=='OWNERSHIP_LOST': return result('HOLD','Ownership must be explicitly reconciled')
    unknown_ops=any(op['outcome']=='UNKNOWN' for op in checkpoint['operations'])
    if observed.activity in ('LOCKED','LOST'):
        if observed.successor_attempts>=2:
            return result('ESCALATE_RECOVERY' if observed.alternative_route_verified else 'INSPECT','Launch method exhausted; inspect alternatives without repeating failed launch')
        if blocked_report and not (observed.actionable_verified or observed.recovery_diagnostic_verified):
            return result('INSPECT','Establish permitted recovery or independent work before successor dispatch')
        if not (observed.replacement_supported and observed.replacement_authorized and observed.old_owner_fenced and observed.checkpoint_accessible and checkpoint['permissions']['replacement_session']=='YES'):
            return result('MANUAL_RECOVERY','Replacement prerequisites missing')
        # Successor must reconcile unknown operations before writes; host must reserve dispatch atomically.
        return result('REQUEST_SUCCESSOR','Same task; load checkpoint, reconcile before writes')
    if blocked_report and not observed.actionable_verified:
        return result('ESCALATE_RECOVERY' if observed.alternative_route_verified else 'HOLD','Resolve remaining viable routes; hold only if none verified')
    if state=='INTERRUPTED': return result('HOLD','Interruption not reconciled; verify host recovery')
    if unknown_ops: return result('RECONCILE','Unknown operation outcome; do not replay')
    if observed.checkpoint_due and observed.same_session_resume_supported: return result('REQUEST_CHECKPOINT','Persist at safe boundary before next mutation')
    if (state in ACTIVE or blocked_report) and observed.activity=='ENDED' and observed.actionable_verified:
        if observed.resume_attempts>=2:
            return result('ESCALATE_RECOVERY' if observed.alternative_route_verified else 'INSPECT','Same-session method exhausted; investigate distinct recovery route')
        if observed.same_session_resume_supported: return result('REQUEST_RESUME','Resolve verified permitted obstacle or continue independent work; preserve approval gates' if blocked_report else 'Continue same parent assignment')
        return result('MANUAL_RECOVERY','Host cannot resume same session')
    return result('INSPECT','No verified actionable next step; inspect evidence')
