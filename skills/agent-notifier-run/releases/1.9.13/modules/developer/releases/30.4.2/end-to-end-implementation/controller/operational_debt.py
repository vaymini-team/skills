"""Durable host observations for approvals and temporary resource cleanup.
The host persists these records, validates ownership and performs actual effects.
"""
from dataclasses import dataclass
from .workspace_policy import WorkspaceRecord, plan_workspaces

@dataclass(frozen=True)
class ApprovalRequest:
    repository: str
    ticket: str
    candidate: str
    gate: str
    request_id: str
    genuinely_required: bool=False
    verified: bool=False
    state: str='PENDING'  # PENDING, REQUESTED, GRANTED, DENIED, STALE

@dataclass(frozen=True)
class ResourceRecord:
    resource_id: str
    kind: str
    initially_running: bool | None=None
    started_by_assignment: bool=False
    running: bool | None=None
    exclusively_owned: bool=False
    safe_to_restore: bool=False
    verified: bool=False

@dataclass(frozen=True)
class OperationalDebt:
    assignment_id: str
    verified: bool=False
    approvals: tuple[ApprovalRequest,...]=()
    resources: tuple[ResourceRecord,...]=()
    independent_work_remaining: bool=True
    workspaces: tuple[WorkspaceRecord,...]=()
    workspace_inventory_verified: bool=False


def plan_debt(o):
    """Never interrupt independent work for approval. Never stop shared resources."""
    if not isinstance(o,OperationalDebt) or not o.verified or not o.assignment_id:
        return 'RECONCILE_OPERATIONAL_DEBT',()
    if any(not isinstance(x,ResourceRecord) or not x.verified or not x.resource_id or x.initially_running is None or x.running is None for x in o.resources):
        return 'RECONCILE_OPERATIONAL_DEBT',()
    if len({x.resource_id for x in o.resources})!=len(o.resources):
        return 'RECONCILE_OPERATIONAL_DEBT',()
    for x in o.resources:
        if x.started_by_assignment and x.initially_running is False and x.running:
            if x.exclusively_owned and x.safe_to_restore:
                return 'RESTORE_TEMP_RESOURCE',(x.resource_id,)
            return 'RECONCILE_OPERATIONAL_DEBT',(x.resource_id,)
    workspace_action, workspace_ids = plan_workspaces(o.assignment_id,o.workspaces,inventory_verified=o.workspace_inventory_verified)
    if workspace_action=='REMOVE_TEMP_WORKSPACE':
        return workspace_action,workspace_ids
    if workspace_action!='CLEAR':
        return ('CONTINUE_OTHER_WORK',()) if o.independent_work_remaining else (workspace_action,workspace_ids)
    from .branch_policy import valid_sha
    if any(not isinstance(a,ApprovalRequest) or not a.verified or not a.genuinely_required or not all((a.repository,a.ticket,a.gate,a.request_id)) or not valid_sha(a.candidate) or a.state not in ('PENDING','REQUESTED','GRANTED','DENIED','STALE') for a in o.approvals):
        return 'RECONCILE_OPERATIONAL_DEBT',()
    keys=[(a.repository,a.ticket,a.candidate,a.gate) for a in o.approvals]
    if len(set(keys))!=len(keys) or len({a.request_id for a in o.approvals})!=len(keys):
        return 'RECONCILE_OPERATIONAL_DEBT',()
    if o.independent_work_remaining:
        return 'CONTINUE_OTHER_WORK',()
    pending=tuple(a.request_id for a in o.approvals if a.state=='PENDING')
    if pending:
        return 'REQUEST_GROUPED_APPROVAL',pending
    if any(a.state in ('REQUESTED','DENIED','STALE') for a in o.approvals):
        return 'RECONCILE_OPERATIONAL_DEBT',()
    return 'CLEAR',()


def verify_operational_action(adapter, decision):
    try:
        expected,ids=decision.underlying
        fresh=adapter.read_operational_debt(decision)
        from .execution_boundary import assignment_matches
        return (isinstance(fresh,OperationalDebt) and fresh==expected and fresh.assignment_id==decision.assignment_id and assignment_matches(adapter,decision.assignment_id) and plan_debt(fresh)==(decision.action,ids))
    except Exception:
        return False
