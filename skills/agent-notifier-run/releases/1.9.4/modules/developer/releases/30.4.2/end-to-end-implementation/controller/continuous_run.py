"""Cooperative host loop: re-observe after every effect, not after every chat reply.
A time slice or recovery request is not a final user response. No live adapter.
"""
from dataclasses import dataclass
from .execution import ExecutionDecision, execute_cycle

@dataclass(frozen=True)
class Tick:
    decision: ExecutionDecision
    cadence: object = None
    batch: object = None
    merge: object = None

@dataclass(frozen=True)
class RunSlice:
    action: str
    ticks: int
    decision: ExecutionDecision
    # True only for planner-verified completion, verified inactive queue or explicit stop. Genuine
    # external suspension needs separate host verification and an actionable report.
    may_finish: bool = False


def run_slice(adapter, *, max_ticks=32):
    """Host plan_tick must observe actual state, authority and stop before each tick.
    Host persist_tick saves receipts/uncertainty and the next action durably.
    Only repeat on verified effects; never spin on unchanged failed operations.
    A scheduler may resume a yielded slice, without prompting the user to continue.
    """
    if type(max_ticks) is not int or not 1<=max_ticks<=128:
        raise ValueError('Invalid cooperative slice budget')
    for n in range(1,max_ticks+1):
        tick=adapter.plan_tick()
        if not isinstance(tick,Tick): raise TypeError('Fresh trusted Tick required')
        result=execute_cycle(adapter,tick.decision,cadence=tick.cadence,batch=tick.batch,merge=tick.merge)
        if result.action=='STOP':
            adapter.persist_tick(result)
            return RunSlice(result.action,n,result,True)
        if result.action in ('GOAL_COMPLETE','BOUNDARY_COMPLETE','INCOMPLETE_DELIVERY','DEFER_EXTERNAL','QUEUE_DEFERRED'):
            from .operational_debt import plan_debt, OperationalDebt
            from .execution_boundary import assignment_matches
            debt=None
            try:
                debt=adapter.read_operational_debt(result)
                action,ids=plan_debt(debt) if isinstance(debt,OperationalDebt) and debt.assignment_id==result.assignment_id and assignment_matches(adapter,result.assignment_id) else ('RECONCILE_OPERATIONAL_DEBT',())
            except Exception:
                action,ids='RECONCILE_OPERATIONAL_DEBT',()
            if action!='CLEAR':
                next_action=ExecutionDecision(action,'Reconcile durable approval/resource obligations; do not declare completion',result.repository,result.ticket,(debt,ids),assignment_id=result.assignment_id)
                if action in ('RESTORE_TEMP_RESOURCE','REMOVE_TEMP_WORKSPACE','REQUEST_GROUPED_APPROVAL'):
                    result=execute_cycle(adapter,next_action)
                    adapter.persist_tick(result)
                    if result.action=='REOBSERVE':
                        continue
                    return RunSlice(result.action,n,result,False)
                adapter.persist_tick(next_action)
                return RunSlice(action,n,next_action,False)
            if result.action in ('GOAL_COMPLETE','BOUNDARY_COMPLETE','INCOMPLETE_DELIVERY','QUEUE_DEFERRED'):
                adapter.persist_tick(result)
                return RunSlice(result.action,n,result,True)
        adapter.persist_tick(result)
        if result.action!='REOBSERVE':
            # Includes pending effects, approval gates and local COMPLETE. The
            # host must reconcile/observe, not report the whole assignment done.
            return RunSlice(result.action,n,result,False)
    return RunSlice('YIELD_CONTINUE',max_ticks,result,False)


def after_verified_close(queue, repository, ticket, *, stopped=False, active_or_pending=False):
    """Plan the next queue action after a confirmed FULL or reduced closure.
    Uses trusted fresh queue data; dispatch still enforces source checkpoint,
    pending Git effects, ownership and actual permissions. No authority grant.
    """
    from dataclasses import replace
    from .execution import queue_gate
    if stopped: return ExecutionDecision('STOP','Explicit stop')
    if active_or_pending: return ExecutionDecision('OBSERVE','Operation pending; re-observe')
    items=[i for i in queue.items if (i.repository,i.ticket)==(repository,ticket)]
    if len(items)!=1 or not items[0].closed_verified or items[0].issue_closed is not True or items[0].board_closed is not True:
        return ExecutionDecision('RECONCILE_TICKET_CLOSURE','Verify actual closure and current queue',repository,ticket)
    result=queue_gate(queue)
    if result.action=='CLAIM_NEXT':
        return replace(result,source_repository=repository,source_ticket=ticket)
    return result
