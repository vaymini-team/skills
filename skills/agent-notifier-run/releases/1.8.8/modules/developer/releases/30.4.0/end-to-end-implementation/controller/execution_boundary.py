"""Strict host boundary. Observations must originate from a trusted adapter, not model text.
No live authority, connector or scheduler is supplied by this module.
"""
from dataclasses import dataclass

# Explicit action protocol; not derived from model output or dynamic handler names.
_ACTIONS = frozenset('''ASK_SPEED STOP INCOMPLETE_DELIVERY GOAL_COMPLETE COMPLETE BOUNDARY_COMPLETE OBSERVE WAIT_SPEED WAIT_MODE_DEFINITION DEFER_EXTERNAL WAIT_FOR_ACCESS QUEUE_DEFERRED SUSPEND RECOVERY_REQUIRED HOLD MANUAL_RECOVERY RECONCILE RECONCILE_SKILL_VERSION RECONCILE_REDUCED_SCOPE RECONCILE_TICKET_CLOSURE RECONCILE_QUEUE RECONCILE_REMAINING_REQUIREMENTS RECONCILE_DELIVERY_GOAL RECONCILE_MASTER CONTINUE_RELEASE_DELIVERY PREPARE_ELIGIBLE_CANDIDATE VERIFY_PRODUCTION RECONCILE_DEPLOYMENT CLAIM_NEXT SWITCH_TO_PRIORITY_TICKET RECORD_TICKET_DEFERRAL CONTINUE_OTHER_WORK REASSESS_EXTERNAL_DEPENDENCY SET_DEV_STATUS REQUEST_RESUME CONTINUE_LIFECYCLE SELF_REVIEW PROMOTE_TEST SET_TEST_STATUS SET_RELEASE_GATE_STATUS PROMOTE_PROD SET_PROD_STATUS SET_MASTER_SYNC_STATUS SYNC_MASTER CLOSE_TICKET CLOSE_REDUCED_SCOPE SET_CLOSED_STATUS RECONCILE_CLOSED_BOARD RETURN_DEV RECONCILE_CURRENT_MASTER CHECK_DELIVERY_FEASIBILITY RECONCILE_PROGRESS DISCOVER_DELIVERY_RECOVERY REASSESS_DELIVERY_ACTION INSPECT_TICKET_CODE FIX_MATERIAL_DEFECT RUN_REQUIRED_CHECKS RECORD_REVIEW_EVIDENCE RECONCILE_REVIEW_EVIDENCE RECONCILE_CHECK_EVIDENCE RECONCILE_DELIVERY_ACTION CHECK_CLOSURE_PATH CHECK_MERGE_SAFETY RECONCILE_MERGE_CONFLICTS VERIFY_MERGED_CANDIDATE RECONCILE_MERGED_CANDIDATE RECONCILE_PROMOTION COMMIT_VERIFIED_INCREMENT PUSH_VERIFIED_INCREMENT PUBLISH_DEV_INTEGRATION INTEGRATE_EXISTING_PR RECONCILE_GIT_EFFECT RECONCILE_GIT_SCOPE CHECKPOINT_BEFORE_SWITCH RECONCILE_BATCH TEST_EXACT_CANDIDATE EXECUTE_RECOVERY_STEP DISCOVER_BRANCH_MAPPING DISCOVER_POLICY DISCOVER_RECOVERY DISCOVER_REVIEW_POLICY DISCOVER_ROUTES INSPECT INSPECT_ACTIVITY INSPECT_BLOCKER INSPECT_LIMIT ESCALATE_RECOVERY FENCE_OLD_OWNER COMPACT_CONTEXT PRESERVE_OR_REBUILD REBUILD_CHECKPOINT RECONCILE_AUTHORITY RECONCILE_LIFECYCLE RECONCILE_OPERATION RECONCILE_OWNERSHIP RECONCILE_RESUME RECOVER_ENVIRONMENT RECOVER_SESSION REPAIR_BOARD_STATUS REQUEST_CHECKPOINT REQUEST_SUCCESSOR RESOLVE_DEPENDENCY RESOLVE_INTEGRATION_OWNER SELECT_SUCCESSOR SYNC_WORKSPACE CONTINUE_INDEPENDENT_WORK GENERATE_EVIDENCE MANUAL_RESUME CONFIRM_CLOSED REPRODUCE RECONCILE_COMPLETION RECONCILE_OPERATIONAL_DEBT RECONCILE_WORKSPACES REMOVE_TEMP_WORKSPACE RESTORE_TEMP_RESOURCE REQUEST_GROUPED_APPROVAL'''.split())

def allowed_action(action):
    return isinstance(action,str) and action in _ACTIONS

@dataclass(frozen=True)
class OriginalRequirements:
    repository: str
    ticket: str
    ids: tuple[str,...]
    source_ref: str
    verified: bool=False

@dataclass(frozen=True)
class ScopedCompletion:
    governance: object
    original_ids: tuple[str,...]
    verified_ids: tuple[str,...]
    observed_complete: bool=False
    assignment_id: str=""


@dataclass(frozen=True)
class FullClosure:
    governance: object
    original_ids: tuple[str,...]
    verified_ids: tuple[str,...]
    original_requirements_verified: bool=False


def verify_full_dispatch(adapter, decision, *, board=False):
    from .branch_policy import Governance, closure, assignment_complete
    try:
        proof=decision.closure_evidence
        if not isinstance(proof,FullClosure): return False
        g=proof.governance
        if (not isinstance(g,Governance) or (g.repository,g.ticket)!=(decision.repository,decision.ticket) or g.candidate!=decision.candidate
            or proof.original_requirements_verified is not True or not proof.original_ids or not set(proof.original_ids).issubset(proof.verified_ids) or not (closure(g).allowed or (board and g.stage=="CLOSED" and g.boundary=="FULL" and assignment_complete(g).allowed)) or (board and "update_ticket" not in g.permissions)): return False
        ledger=adapter.read_original_requirements(g.repository,g.ticket)
        fresh=adapter.read_full_closure_evidence(decision)
        return bool(isinstance(fresh,FullClosure) and fresh==proof and isinstance(ledger,OriginalRequirements) and ledger.verified is True and ledger.source_ref and (ledger.repository,ledger.ticket)==(g.repository,g.ticket) and set(ledger.ids)==set(proof.original_ids))
    except Exception:
        return False


def verify_reduced_dispatch(adapter, decision):
    from .completion_quality import reduced_closure_valid
    try:
        ledger=adapter.read_original_requirements(decision.repository,decision.ticket)
        revision=getattr(decision.candidate,'revision',None)
        return bool(isinstance(ledger,OriginalRequirements) and ledger.verified is True
            and (ledger.repository,ledger.ticket)==(decision.repository,decision.ticket)
            and isinstance(ledger.source_ref,str) and ledger.source_ref.strip()
            and isinstance(ledger.ids,tuple) and ledger.ids and len(set(ledger.ids))==len(ledger.ids)
            and revision and reduced_closure_valid(decision.underlying,decision.repository,decision.ticket,revision,ledger.ids)
            and adapter.read_reduced_closure_evidence(decision)==decision.underlying)
    except Exception:
        return False


@dataclass(frozen=True)
class BoardClosure:
    proof: object  # FullClosure or ReducedClosure
    issue_closed: bool | None
    board_closed: bool | None


def verify_board_dispatch(adapter, decision):
    from dataclasses import replace
    from .completion_quality import ReducedClosure
    try:
        o=decision.closure_evidence
        if not isinstance(o,BoardClosure) or o.issue_closed is not True: return False
        if decision.action=='RECONCILE_CLOSED_BOARD' and o.board_closed is not False: return False
        if decision.action in ('SET_CLOSED_STATUS','CONFIRM_CLOSED') and o.board_closed is not True: return False
        if adapter.read_board_closure_evidence(decision)!=o: return False
        if isinstance(o.proof,FullClosure):
            return verify_full_dispatch(adapter,replace(decision,closure_evidence=o.proof),board=True)
        if isinstance(o.proof,ReducedClosure):
            return verify_reduced_dispatch(adapter,replace(decision,underlying=o.proof))
    except Exception:
        return False
    return False


@dataclass(frozen=True)
class StopEvidence:
    assignment_id: str
    reason: str  # USER_STOP, USER_PAUSE, USER_CANCEL, AUTHORITY_REVOKED
    source_ref: str
    verified: bool=False


def assignment_matches(adapter, assignment_id):
    try:
        return isinstance(assignment_id,str) and bool(assignment_id.strip()) and adapter.read_assignment_id()==assignment_id
    except Exception:
        return False


def verify_stop(adapter, decision):
    from .execution import ExecutionDecision
    try:
        o=adapter.read_stop_evidence(decision)
        if (isinstance(o,StopEvidence) and o.verified is True and o.reason in ('USER_STOP','USER_PAUSE','USER_CANCEL','AUTHORITY_REVOKED') and isinstance(o.source_ref,str) and o.source_ref.strip() and assignment_matches(adapter,o.assignment_id) and (not decision.assignment_id or decision.assignment_id==o.assignment_id)):
            return decision
    except Exception:
        pass
    return ExecutionDecision('RECOVERY_REQUIRED','Stop unverified; re-observe actual user instruction or revocation before any work or terminal response')


def verify_completion(adapter, decision):
    """Revalidate bound completion AND fresh host readback; never trust a bare action."""
    from .execution import ExecutionDecision, QueueSnapshot, queue_gate
    from .branch_policy import Governance, assignment_complete
    proof=decision.completion_evidence
    valid=False
    try:
        if decision.action in ('GOAL_COMPLETE','INCOMPLETE_DELIVERY','QUEUE_DEFERRED') and isinstance(proof,QueueSnapshot):
            fresh=adapter.read_completion_evidence(decision)
            valid=(isinstance(fresh,QueueSnapshot) and fresh==proof and queue_gate(fresh).action==decision.action and decision.assignment_id==proof.assignment.assignment_id and assignment_matches(adapter,decision.assignment_id))
            if valid and decision.action=='INCOMPLETE_DELIVERY':
                for item in fresh.items:
                    if item.closure_kind!='REDUCED': continue
                    ledger=adapter.read_original_requirements(item.repository,item.ticket)
                    if not isinstance(ledger,OriginalRequirements) or ledger.verified is not True or not ledger.source_ref or (ledger.repository,ledger.ticket)!=(item.repository,item.ticket) or set(ledger.ids)!=set(item.reduced_closure.original_ids):
                        valid=False; break
        elif decision.action=='BOUNDARY_COMPLETE' and isinstance(proof,ScopedCompletion):
            g=proof.governance
            if (isinstance(g,Governance) and g.boundary in ('DEV','TEST') and (g.repository,g.ticket)==(decision.repository,decision.ticket)
                and decision.assignment_id==proof.assignment_id and assignment_matches(adapter,decision.assignment_id) and proof.observed_complete is True and proof.original_ids and set(proof.original_ids).issubset(proof.verified_ids) and assignment_complete(g).allowed):
                fresh=adapter.read_completion_evidence(decision)
                ledger=adapter.read_original_requirements(g.repository,g.ticket)
                valid=(isinstance(fresh,ScopedCompletion) and fresh==proof and isinstance(ledger,OriginalRequirements) and ledger.verified is True and bool(ledger.source_ref) and (ledger.repository,ledger.ticket)==(g.repository,g.ticket) and set(ledger.ids)==set(proof.original_ids))
    except Exception:
        valid=False
    return decision if valid else ExecutionDecision('RECONCILE_COMPLETION','Obtain bound current assignment, closure and delivery evidence before finishing',decision.repository,decision.ticket)
