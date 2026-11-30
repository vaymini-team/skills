import unittest
from dataclasses import replace
from controller.execution import ExecutionDecision, dispatch_one, execute_cycle, queue_gate
from controller.execution_boundary import BoardClosure, FullClosure, OriginalRequirements, StopEvidence, ScopedCompletion
from controller.continuous_run import Tick, run_slice
from controller.completion_quality import RemainingDisposition
from controller.operational_debt import OperationalDebt, ResourceRecord, ApprovalRequest
from test_delivery_v18 import A,B,Q,C
from test_continuous_v27 import G,O
from test_execution_v20 import adapter
from test_governance import ALIGNED, CLOSED, BASE

class BoardBoundaryTests(unittest.TestCase):
    def fixture(self, action='RECONCILE_CLOSED_BOARD', governance=ALIGNED, **changes):
        a=adapter(); full=FullClosure(governance,('source','live'),('source','live'),True)
        proof=BoardClosure(full,True,action!='RECONCILE_CLOSED_BOARD')
        proof=replace(proof,**changes)
        a.read_full_closure_evidence.return_value=full
        a.read_board_closure_evidence.return_value=proof
        a.read_original_requirements.return_value=OriginalRequirements(governance.repository,governance.ticket,full.original_ids,'original',True)
        d=ExecutionDecision(action,repository=governance.repository,ticket=governance.ticket,candidate=governance.candidate,closure_evidence=proof)
        return a,d
    def test_raw_board_closures_rejected(self):
        for action in ('SET_CLOSED_STATUS','RECONCILE_CLOSED_BOARD','CONFIRM_CLOSED'):
            with self.subTest(action=action):
                a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision(action)).action,'RECONCILE_TICKET_CLOSURE'); a.reserve_verified.assert_not_called()
    def test_generic_repair_cannot_write(self):
        a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision('REPAIR_BOARD_STATUS')).action,'RECONCILE_LIFECYCLE'); a.reserve_verified.assert_not_called()
    def test_verified_board_repair(self):
        a,d=self.fixture(); self.assertEqual(dispatch_one(a,d).action,'REOBSERVE'); a.execute_allowed.assert_called_once()
    def test_already_closed_stage_repair(self):
        a,d=self.fixture(governance=CLOSED); self.assertEqual(dispatch_one(a,d).action,'REOBSERVE')
    def test_board_must_follow_issue(self):
        a,d=self.fixture(issue_closed=False); self.assertEqual(dispatch_one(a,d).action,'RECONCILE_TICKET_CLOSURE'); a.execute_allowed.assert_not_called()
    def test_finalize_requires_board_readback(self):
        a,d=self.fixture('SET_CLOSED_STATUS',board_closed=None); self.assertEqual(dispatch_one(a,d).action,'RECONCILE_TICKET_CLOSURE')
    def test_stale_board_evidence(self):
        a,d=self.fixture(); a.read_board_closure_evidence.return_value=replace(d.closure_evidence,board_closed=True); self.assertEqual(dispatch_one(a,d).action,'RECONCILE_TICKET_CLOSURE')
    def test_board_ledger_mismatch(self):
        a,d=self.fixture(); a.read_original_requirements.return_value=replace(a.read_original_requirements.return_value,ids=('source','live','extra')); self.assertEqual(dispatch_one(a,d).action,'RECONCILE_TICKET_CLOSURE')
    def test_reduced_board(self):
        a=adapter(); b=BoardClosure(O,True,False); d=ExecutionDecision('RECONCILE_CLOSED_BOARD',repository=A.repository,ticket=A.ticket,candidate=G.candidate,closure_evidence=b)
        a.read_original_requirements.return_value=OriginalRequirements(A.repository,A.ticket,O.original_ids,'original',True); a.read_reduced_closure_evidence.return_value=O; a.read_board_closure_evidence.return_value=b
        self.assertEqual(dispatch_one(a,d).action,'REOBSERVE')
        a.read_reduced_closure_evidence.return_value=replace(O,debt_open_verified=False); self.assertEqual(dispatch_one(a,d).action,'RECONCILE_TICKET_CLOSURE')

class StopAndAssignmentTests(unittest.TestCase):
    def test_bare_stop_not_terminal(self):
        a=adapter(); a.plan_tick.return_value=Tick(ExecutionDecision('STOP')); r=run_slice(a); self.assertFalse(r.may_finish); self.assertEqual(r.action,'RECOVERY_REQUIRED'); a.execute_allowed.assert_not_called()
    def test_verified_stop(self):
        a=adapter(); a.read_stop_evidence.return_value=StopEvidence('task','USER_STOP','message:stop',True); a.plan_tick.return_value=Tick(ExecutionDecision('STOP',assignment_id='task')); self.assertTrue(run_slice(a).may_finish); a.execute_allowed.assert_not_called()
    def test_foreign_stop(self):
        a=adapter(); a.read_stop_evidence.return_value=StopEvidence('other','USER_STOP','message:stop',True); self.assertEqual(dispatch_one(a,ExecutionDecision('STOP')).action,'RECOVERY_REQUIRED')
    def test_foreign_completion(self):
        a=adapter(); a.read_completion_evidence.return_value=Q; a.read_assignment_id.return_value='other'; self.assertEqual(dispatch_one(a,queue_gate(Q)).action,'RECONCILE_COMPLETION')
    def test_foreign_operational_debt(self):
        a=adapter(); a.read_completion_evidence.return_value=Q; a.read_operational_debt.return_value=OperationalDebt('other',True,workspace_inventory_verified=True,independent_work_remaining=False); a.plan_tick.return_value=Tick(queue_gate(Q)); r=run_slice(a); self.assertFalse(r.may_finish); self.assertEqual(r.action,'RECONCILE_OPERATIONAL_DEBT')
    def test_foreign_cleanup_not_dispatched(self):
        a=adapter(); x=ResourceRecord('service','process',False,True,True,True,True,True); o=OperationalDebt('other',True,workspace_inventory_verified=True,resources=(x,),independent_work_remaining=False); a.read_operational_debt.return_value=o
        for aid in ('task','other',''):
            self.assertEqual(dispatch_one(a,ExecutionDecision('RESTORE_TEMP_RESOURCE',underlying=(o,('service',)),assignment_id=aid)).action,'RECONCILE_OPERATIONAL_DEBT')
        a.execute_allowed.assert_not_called()
    def test_foreign_approval_not_dispatched(self):
        a=adapter(); x=ApprovalRequest('r','1','a'*40,'release','req',True,True); o=OperationalDebt('other',True,workspace_inventory_verified=True,approvals=(x,),independent_work_remaining=False); a.read_operational_debt.return_value=o; self.assertEqual(dispatch_one(a,ExecutionDecision('REQUEST_GROUPED_APPROVAL',underlying=(o,('req',)),assignment_id='task')).action,'RECONCILE_OPERATIONAL_DEBT'); a.execute_allowed.assert_not_called()

class IncompleteOutcomeTests(unittest.TestCase):
    def fixture(self):
        row=RemainingDisposition(A.repository,A.ticket,O.debt_ref,O.deferred_ids,'BLOCKED','Required native environment unavailable after verified alternatives',True)
        q=replace(Q,items=(replace(A,closure_kind='REDUCED',reduced_closure=O),),remaining_dispositions=(row,)); a=adapter(); a.read_completion_evidence.return_value=q; a.read_original_requirements.return_value=OriginalRequirements(A.repository,A.ticket,O.original_ids,'original',True); a.read_operational_debt.return_value=OperationalDebt('task',True,workspace_inventory_verified=True,independent_work_remaining=False); a.plan_tick.return_value=Tick(queue_gate(q)); return a,q,row
    def test_verified_incomplete_not_full(self):
        a,q,_=self.fixture(); r=run_slice(a); self.assertEqual((r.action,r.may_finish),('INCOMPLETE_DELIVERY',True)); a.execute_allowed.assert_not_called()
    def test_unverified_disposition(self):
        a,q,row=self.fixture(); self.assertEqual(queue_gate(replace(q,remaining_dispositions=(replace(row,verified=False),))).action,'RECONCILE_REMAINING_REQUIREMENTS')
    def test_mismatched_debt(self):
        a,q,row=self.fixture(); self.assertEqual(queue_gate(replace(q,remaining_dispositions=(replace(row,debt_ref='other'),))).action,'RECONCILE_REMAINING_REQUIREMENTS')
    def test_actionable_remaining_ticket_wins(self):
        a,q,row=self.fixture(); b=replace(B,closed_verified=False,issue_closed=False,board_closed=False,stage='TEST'); q=replace(q,assignment=replace(q.assignment,tickets=q.assignment.tickets+((b.repository,b.ticket),)),items=q.items+(b,)); self.assertEqual((queue_gate(q).action,queue_gate(q).ticket),('CLAIM_NEXT',b.ticket))
    def test_incomplete_independent_work_remaining(self):
        a,q,row=self.fixture(); a.read_operational_debt.return_value=OperationalDebt('task',True,workspace_inventory_verified=True,independent_work_remaining=True); r=run_slice(a); self.assertEqual((r.action,r.may_finish),('CONTINUE_OTHER_WORK',False))
    def test_incomplete_original_ledger_missing(self):
        a,q,row=self.fixture(); a.read_original_requirements.return_value=OriginalRequirements(A.repository,A.ticket,('source','live','extra'),'original',True); self.assertEqual(dispatch_one(a,queue_gate(q)).action,'RECONCILE_COMPLETION')
    def test_incomplete_cannot_bypass_git_debt(self):
        a,q,row=self.fixture(); r=execute_cycle(a,queue_gate(q),cadence=replace(C,verified_unpushed=True)); self.assertEqual(r.action,'RECONCILE_GIT_SCOPE')
