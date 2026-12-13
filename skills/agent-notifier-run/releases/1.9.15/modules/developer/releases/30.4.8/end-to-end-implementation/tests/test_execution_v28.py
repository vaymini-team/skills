import unittest
from dataclasses import replace
from controller.execution import ExecutionDecision, dispatch_one, execute_cycle, queue_gate
from controller.execution_boundary import OriginalRequirements, ScopedCompletion, FullClosure
from controller.continuous_run import Tick, run_slice
from controller.operational_debt import OperationalDebt, ApprovalRequest, ResourceRecord, plan_debt
from controller.compact_inventory import project_page
from controller.queue_policy import QueueItem
from controller.delivery_progress import ClosureReceipt, closure_counts
from controller.completion_quality import plan_reduced_close
from test_delivery_v18 import A,Q,C
from test_continuous_v27 import G,O
from test_governance import ALIGNED,BASE
from test_execution_v20 import adapter
import json

class EnforcementTests(unittest.TestCase):
    def test_unrecognized_no_side_effect(self):
        a=adapter(); self.assertEqual(execute_cycle(a,ExecutionDecision('RAW_PUSH'),cadence=C).action,'RECOVERY_REQUIRED'); a.reserve_verified.assert_not_called(); a.enqueue_notification.assert_not_called()
    def test_unknown_direct(self):
        a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision('CLOSE_ALL')).action,'RECOVERY_REQUIRED'); a.execute_allowed.assert_not_called()
    def test_unknown_kind(self):
        self.assertEqual(QueueItem('r','1',True,True).closure_kind,'UNKNOWN'); self.assertEqual(queue_gate(replace(Q,items=(replace(A,closure_kind='UNKNOWN'),))).action,'RECONCILE_REDUCED_SCOPE')
    def test_receipt_unknown(self):
        x=ClosureReceipt('r','1','a','agent','op',True,True,True,True); self.assertEqual(closure_counts([('r','1')],[],[('r','1')],[x],assignment_id='a',actor='agent'),(0,1))
    def test_reduced_original_ledger_mismatch(self):
        a=adapter(); a.read_original_requirements.return_value=OriginalRequirements(A.repository,A.ticket,('source','live','extra'),'original',True)
        d=plan_reduced_close(G,O,original_ids=O.original_ids,assignment_verified=True)
        self.assertEqual(dispatch_one(a,d).action,'RECONCILE_REDUCED_SCOPE'); a.reserve_verified.assert_not_called()
    def test_reduced_missing_ledger(self):
        a=adapter(); d=plan_reduced_close(G,O,original_ids=O.original_ids,assignment_verified=True); self.assertEqual(dispatch_one(a,d).action,'RECONCILE_REDUCED_SCOPE')
    def test_reduced_verified_ledger(self):
        a=adapter(); a.read_original_requirements.return_value=OriginalRequirements(A.repository,A.ticket,O.original_ids,'original',True)
        d=plan_reduced_close(G,O,original_ids=O.original_ids,assignment_verified=True); a.read_reduced_closure_evidence.return_value=O; self.assertEqual(dispatch_one(a,d).action,'REOBSERVE'); a.execute_allowed.assert_called_once()
    def test_unbound_full_close(self):
        a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision('CLOSE_TICKET')).action,'RECONCILE_TICKET_CLOSURE'); a.execute_allowed.assert_not_called()
    def test_full_close_fresh(self):
        a=adapter(); proof=FullClosure(ALIGNED,('source','live'),('source','live'),True); d=ExecutionDecision('CLOSE_TICKET',repository=ALIGNED.repository,ticket=ALIGNED.ticket,candidate=ALIGNED.candidate,closure_evidence=proof)
        a.read_full_closure_evidence.return_value=proof; a.read_original_requirements.return_value=OriginalRequirements(ALIGNED.repository,ALIGNED.ticket,proof.original_ids,'original',True)
        self.assertEqual(dispatch_one(a,d).action,'REOBSERVE'); a.read_full_closure_evidence.return_value=replace(proof,original_requirements_verified=False)
        self.assertEqual(dispatch_one(a,d).action,'RECONCILE_TICKET_CLOSURE')
    def test_reduced_stale_receipt(self):
        a=adapter(); a.read_original_requirements.return_value=OriginalRequirements(A.repository,A.ticket,O.original_ids,'original',True); a.read_reduced_closure_evidence.return_value=replace(O,debt_open_verified=False)
        self.assertEqual(dispatch_one(a,plan_reduced_close(G,O,original_ids=O.original_ids,assignment_verified=True)).action,'RECONCILE_REDUCED_SCOPE')
    def test_scoped_completion(self):
        a=adapter(); g=replace(BASE,boundary='DEV'); proof=ScopedCompletion(g,('source',),('source',),True,'task'); d=ExecutionDecision('BOUNDARY_COMPLETE',repository=g.repository,ticket=g.ticket,completion_evidence=proof,assignment_id="task")
        a.read_original_requirements.return_value=OriginalRequirements(g.repository,g.ticket,proof.original_ids,'original',True); a.read_completion_evidence.return_value=proof
        self.assertEqual(dispatch_one(a,d).action,'BOUNDARY_COMPLETE')
    def test_unbound_full(self):
        a=adapter(); a.plan_tick.return_value=Tick(ExecutionDecision('GOAL_COMPLETE')); r=run_slice(a); self.assertFalse(r.may_finish); self.assertEqual(r.action,'RECONCILE_COMPLETION')
    def test_unbound_scoped(self):
        a=adapter(); a.plan_tick.return_value=Tick(ExecutionDecision('BOUNDARY_COMPLETE')); self.assertFalse(run_slice(a).may_finish)
    def test_stale_queue(self):
        a=adapter(); a.read_completion_evidence.return_value=replace(Q,current_verified=False); self.assertEqual(dispatch_one(a,queue_gate(Q)).action,'RECONCILE_COMPLETION')
    def test_missing_master(self):
        a=adapter(); bad=replace(Q,releases=((A.repository,replace(Q.releases[0][1],master_revision='older')),)); a.read_completion_evidence.return_value=bad
        self.assertEqual(dispatch_one(a,replace(queue_gate(Q),completion_evidence=bad)).action,'RECONCILE_COMPLETION')
    def test_verified_full(self):
        a=adapter(); a.read_completion_evidence.return_value=Q; a.read_operational_debt.return_value=OperationalDebt('task',True,workspace_inventory_verified=True,independent_work_remaining=False); a.plan_tick.return_value=Tick(queue_gate(Q)); self.assertTrue(run_slice(a).may_finish)
    def test_missing_resource_inventory(self):
        a=adapter(); a.read_completion_evidence.return_value=Q; a.plan_tick.return_value=Tick(queue_gate(Q)); self.assertEqual(run_slice(a).action,'RECONCILE_OPERATIONAL_DEBT')
    def test_effect_not_boolean(self):
        a=adapter(); a.verify_effect.return_value='yes'; self.assertEqual(dispatch_one(a,ExecutionDecision('RECONCILE')).action,'RECONCILE'); a.confirm.assert_not_called()

class DebtTests(unittest.TestCase):
    def setUp(self):
        self.x=ResourceRecord('docker','service',False,True,True,True,True,True)
        self.o=OperationalDebt('task',True,workspace_inventory_verified=True,resources=(self.x,),independent_work_remaining=False)
    def test_owned_cleanup(self): self.assertEqual(plan_debt(self.o),('RESTORE_TEMP_RESOURCE',('docker',)))
    def test_shared_no_cleanup(self): self.assertEqual(plan_debt(replace(self.o,resources=(replace(self.x,exclusively_owned=False),)))[0],'RECONCILE_OPERATIONAL_DEBT')
    def test_preexisting_no_cleanup(self): self.assertEqual(plan_debt(replace(self.o,resources=(replace(self.x,initially_running=True),)))[0],'CLEAR')
    def test_unverified_cleanup_action(self):
        a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision('RESTORE_TEMP_RESOURCE')).action,'RECONCILE_OPERATIONAL_DEBT'); a.execute_allowed.assert_not_called()
    def test_cleanup_before_completion(self):
        a=adapter(); a.read_completion_evidence.return_value=Q; a.plan_tick.return_value=Tick(queue_gate(Q)); a.read_operational_debt.side_effect=[self.o,self.o,replace(self.o,resources=(replace(self.x,running=False),))]
        r=run_slice(a); self.assertTrue(r.may_finish); self.assertEqual(r.ticks,2); self.assertEqual(a.execute_allowed.call_args.args[1].action,'RESTORE_TEMP_RESOURCE'); self.assertEqual([c.args[0].action for c in a.persist_tick.call_args_list],['REOBSERVE','GOAL_COMPLETE'])
    def test_stale_cleanup(self):
        a=adapter(); a.read_operational_debt.return_value=replace(self.o,resources=(replace(self.x,exclusively_owned=False),)); self.assertEqual(dispatch_one(a,ExecutionDecision('RESTORE_TEMP_RESOURCE',underlying=(self.o,('docker',)),assignment_id='task')).action,'RECONCILE_OPERATIONAL_DEBT')
    def test_cleanup_dispatch(self):
        a=adapter(); a.read_operational_debt.return_value=self.o; self.assertEqual(dispatch_one(a,ExecutionDecision('RESTORE_TEMP_RESOURCE',underlying=(self.o,('docker',)),assignment_id='task')).action,'REOBSERVE')
    def test_grouped_approval(self):
        x=ApprovalRequest('r','1','a'*40,'release','x',True,True); y=replace(x,ticket='2',request_id='y'); o=replace(self.o,resources=(),approvals=(x,y)); self.assertEqual(plan_debt(o),('REQUEST_GROUPED_APPROVAL',('x','y')))
        self.assertEqual(plan_debt(replace(o,independent_work_remaining=True))[0],'CONTINUE_OTHER_WORK'); self.assertEqual(plan_debt(replace(o,approvals=(replace(x,state='REQUESTED'),)))[0],'RECONCILE_OPERATIONAL_DEBT')
    def test_duplicate_approval(self):
        x=ApprovalRequest('r','1','a'*40,'release','x',True,True); self.assertEqual(plan_debt(replace(self.o,resources=(),approvals=(x,x)))[0],'RECONCILE_OPERATIONAL_DEBT')

class InventoryTests(unittest.TestCase):
    def test_projection_paged(self):
        rows=[{'number':i,'title':'日本語'*100,'body':'huge'*10000} for i in range(15)]; result=[]; offset=0
        while offset is not None:
            p=project_page(rows,offset); self.assertLessEqual(len(json.dumps(p,ensure_ascii=False,separators=(',',':')).encode()),2000); result+=p['items']; offset=p['next_offset']
        self.assertEqual([x['number'] for x in result],list(range(15))); self.assertTrue(all('body' not in x for x in result))
    def test_invalid(self): self.assertRaises(ValueError,project_page,{'items':[]})
