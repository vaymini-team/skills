"""Governed continuation wrapper; host must use governance mutation checks as well.
Existing v5 continuation wire protocol is retained; governance sidecar is required.
"""
from .policy import decide, Decision, validate_pair, ROOT
from dataclasses import replace
import json
from jsonschema import Draft202012Validator
SIDECAR = Draft202012Validator(json.loads((ROOT/"schemas/governance-checkpoint.schema.json").read_text()))
from .branch_policy import ready, assignment_complete
from .ticket_action import ticket_action
from .lifecycle_driver import plan, LifecycleObservation

def decide_governed(status, checkpoint, observed, governance, sidecar, *, original_required_ids, lifecycle=None):
    if observed.stop_requested or governance.stopped: return Decision('STOP','Explicit stop')
    if validate_pair(status, checkpoint): return Decision('RECONCILE','Invalid continuation records')
    r=ready(replace(governance, unknown_operation=False))  # allow recovery/reconciliation, never a write
    if not r.allowed: return Decision('HOLD',r.reason)
    expected={'task_id':checkpoint['task_id'],'session_id':checkpoint['session_id'],'owner_generation':checkpoint['owner_generation'],'sequence':checkpoint['sequence'],'policy_source':governance.policy_source,'policy_version':governance.policy_version,'policy_digest':governance.policy_digest,'repository':governance.repository,'ticket':governance.ticket,'owner':governance.owner,'stage':governance.stage,'boundary':governance.boundary,'candidate_revision':governance.candidate.revision if governance.candidate else None,'artifact':governance.candidate.artifact if governance.candidate else None,'candidate_tickets':list(governance.candidate.tickets) if governance.candidate else []}
    if not SIDECAR.is_valid(sidecar) or any(sidecar.get(k)!=v for k,v in expected.items()) or checkpoint['repository']!=governance.repository: return Decision('RECONCILE','Stale or inconsistent governance checkpoint')
    if not original_required_ids or not set(original_required_ids).issubset({x['id'] for x in checkpoint['ledger']}): return Decision('RECONCILE','Original acceptance set missing from ledger')
    if governance.unknown_operation and not any(op['outcome']=='UNKNOWN' for op in checkpoint['operations']): return Decision('RECONCILE','Host reports unresolved operation missing from journal')
    required=set(original_required_ids)
    verified={x['id'] for x in checkpoint['ledger'] if x['state']=='VERIFIED'}
    if status['state']=='COMPLETE':
        if not required.issubset(verified): return Decision('RECONCILE','Original required acceptance items not verified; N/A is not evidence')
        r=assignment_complete(governance)
        if not r.allowed: return Decision('RECONCILE',r.reason)
    decision=decide(status,checkpoint,observed)
    # Only a safe idle observation can yield a lifecycle mutation recommendation.
    # Pickup is independent of whether a generic resume prompt is actionable.
    safe_idle=(observed.activity=='ENDED' and observed.authority_current and observed.quota_permits
               and not observed.retry_after_pending and not observed.dispatch_pending
               and not governance.unknown_operation and not any(op['outcome']=='UNKNOWN' for op in checkpoint['operations'])
               and observed.resume_attempts>=0 and observed.successor_attempts>=0
               and status['state'] not in ('PAUSED','CANCELLED','COMPLETE','INTERRUPTED')
               and status['reason'] not in ('QUOTA_LIMIT','OWNERSHIP_LOST')
               and (status['task_id'],status['session_id'],status['owner_generation'])==(observed.task_id,observed.session_id,observed.generation)
               and status['sequence']>=observed.minimum_sequence)
    if safe_idle and decision.action in ('REQUEST_RESUME','MANUAL_RECOVERY','INSPECT','HOLD','ESCALATE_RECOVERY'):
        if governance.stage=='BACKLOG' and status['state']!='WAITING_APPROVAL': return ticket_action(governance)
        if lifecycle is not None and governance.stage!='BACKLOG':
            # Ledger and trusted evidence must agree; authorized scope changes must
            # be reflected in the host's current original_required_ids set.
            lc=replace(lifecycle,original_requirements_verified=lifecycle.original_requirements_verified and required.issubset(verified))
            action=plan(governance,lc)
            if action.action in ('COMPLETE','BOUNDARY_COMPLETE') and (not observed.completion_verified or (observed.review_required and not observed.review_completion_verified)):
                return Decision('RECONCILE','Completion requires corroborated evidence')
            if action.action!='CONTINUE_LIFECYCLE': return action
        elif governance.stage in ('MASTER_SYNC','CLOSED'):
            return Decision('RECONCILE','Supply trusted lifecycle/remote-state observations for closure')
    # A complete report cannot establish actual issue closure without remote evidence.
    if decision.action=='COMPLETE' and governance.boundary=='FULL':
        if lifecycle is None or lifecycle.remote_closed is not True or lifecycle.board_closed is not True or not lifecycle.original_requirements_verified:
            return Decision('RECONCILE','Actual issue closure and original requirements must be corroborated')
    return decision
