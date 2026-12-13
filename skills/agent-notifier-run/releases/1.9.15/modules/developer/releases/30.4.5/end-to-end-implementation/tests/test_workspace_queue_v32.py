import unittest
from dataclasses import replace
from pathlib import Path
from controller.queue_policy import QueueItem, select
from controller.workspace_policy import WorkspaceRecord, plan_workspaces
from controller.operational_debt import OperationalDebt, plan_debt
from controller.execution import ExecutionDecision, dispatch_one, queue_gate
from controller.continuous_run import run_slice, Tick
from test_execution_v20 import adapter
from test_delivery_v18 import A,Q

class InactiveQueueTests(unittest.TestCase):
    def setUp(self):
        self.active=QueueItem('org/repo','1',True,True,stage='TEST')
        self.other=replace(self.active,ticket='2')
    def choose(self,*items): return select(items,queue_authority_current=True)
    def test_inactive_stages_do_not_preempt_test(self):
        for stage in ('PARKED','DEFERRED','BLOCKED','PAUSED'):
            with self.subTest(stage=stage):
                other=replace(self.other,stage=stage,priority=999,prerequisite_changed=True)
                self.assertEqual(self.choose(other,self.active).item,self.active)
                self.assertEqual(self.choose(other).action,'REASSESS_EXTERNAL_DEPENDENCY')
    def test_inactive_missing_stage_does_not_block_independent(self):
        self.assertEqual(self.choose(replace(self.other,stage=None,paused=True),self.active).item,self.active)
        self.assertEqual(self.choose(replace(self.other,stage=None,paused=True)).action,'RECONCILE')
    def test_no_reactivation_from_stale_flag(self):
        self.assertEqual(self.choose(replace(self.other,stage='PARKED',prerequisite_changed=True)).action,'REASSESS_EXTERNAL_DEPENDENCY')
    def test_reconciled_stage_can_resume(self):
        self.assertEqual(self.choose(replace(self.other,stage='TEST',deferred=True,prerequisite_changed=True)).action,'CLAIM_NEXT')
    def test_closed_evidence_rejected(self):
        c=replace(self.active,closed_verified=True,stage='CLOSED',issue_closed=True,board_closed=True,closure_kind='FULL')
        self.assertEqual(self.choose(c).action,'QUEUE_COMPLETE')
        for changes in ({'issue_closed':False},{'board_closed':False},{'issue_closed':None},{'closure_kind':'UNKNOWN'},{'closure_kind':'REDUCED'},{'closed_verified':False},{'stage':'DEV'}):
            with self.subTest(changes=changes): self.assertEqual(self.choose(replace(c,**changes)).action,'RECONCILE')
    def test_bound_deferred_exit_not_success(self):
        item=replace(A,closed_verified=False,issue_closed=False,board_closed=False,stage='PARKED',closure_kind='UNKNOWN',inactive_authority_verified=True,inactive_authority_ref='owner decision',inactive_reason='parked by owner')
        q=replace(Q,items=(item,)); d=queue_gate(q); self.assertEqual(d.action,'QUEUE_DEFERRED')
        a=adapter(); a.read_completion_evidence.return_value=q; a.plan_tick.return_value=Tick(d); a.read_operational_debt.return_value=OperationalDebt('task',True,independent_work_remaining=False,workspace_inventory_verified=True)
        r=run_slice(a); self.assertTrue(r.may_finish); self.assertEqual(r.action,'QUEUE_DEFERRED'); a.execute_allowed.assert_not_called()
    def test_bare_deferred_exit_denied(self):
        a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision('QUEUE_DEFERRED')).action,'RECONCILE_COMPLETION')

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.w=WorkspaceRecord('w','task','agent','org/repo','1','C:/temp/agent-w','WORKTREE',remote='org/repo',head='a'*40,preservation_ref='refs/heads/project-prod',verified=True,created_by_assignment=True,exclusive_owner=True,path_scope_verified=True,disposal_authorized=True,work_preserved=True,dirty_or_untracked=False,persistent_data_safe=True,evidence_retained=True,in_use=False,path_exists=True,worktree_registered=True)
        self.o=OperationalDebt('task',True,independent_work_remaining=False,workspaces=(self.w,),workspace_inventory_verified=True)
    def plan(self,*ws): return plan_workspaces('task',ws,inventory_verified=True)
    def test_empty_inventory_required(self):
        self.assertEqual(plan_workspaces('task',()),('RECONCILE_WORKSPACES',()))
        self.assertEqual(self.plan(),('CLEAR',()))
    def test_owned_disposable(self): self.assertEqual(plan_debt(self.o),('REMOVE_TEMP_WORKSPACE',('w',)))
    def test_protected(self):
        for changes in ({'permanent':True},{'created_by_assignment':False}):
            self.assertEqual(self.plan(replace(self.w,**changes)),('CLEAR',()))
    def test_fail_closed(self):
        for changes in ({'verified':False},{'assignment_id':'other'},{'exclusive_owner':False},{'path_scope_verified':False},{'disposal_authorized':False},{'work_preserved':False},{'dirty_or_untracked':True},{'dirty_or_untracked':None},{'persistent_data_safe':False},{'evidence_retained':False},{'in_use':True},{'in_use':None},{'path_exists':None},{'worktree_registered':False},{'head':'abc'},{'remote':''},{'preservation_ref':''}):
            with self.subTest(changes=changes): self.assertEqual(self.plan(replace(self.w,**changes))[0],'RECONCILE_WORKSPACES')
    def test_duplicate_id_and_path(self):
        self.assertEqual(self.plan(self.w,self.w)[0],'RECONCILE_WORKSPACES')
        self.assertEqual(self.plan(self.w,replace(self.w,workspace_id='w2',path=self.w.path.upper()))[0],'RECONCILE_WORKSPACES')
    def test_absence_not_enough(self):
        self.assertEqual(self.plan(replace(self.w,path_exists=False))[0],'RECONCILE_WORKSPACES')
        self.assertEqual(self.plan(replace(self.w,path_exists=False,worktree_registered=False,removal_verified=True)),('CLEAR',()))
    def test_stale_removal_not_dispatched(self):
        a=adapter(); a.read_operational_debt.return_value=replace(self.o,workspaces=(replace(self.w,in_use=True),)); d=ExecutionDecision('REMOVE_TEMP_WORKSPACE',underlying=(self.o,('w',)),assignment_id='task'); self.assertEqual(dispatch_one(a,d).action,'RECONCILE_OPERATIONAL_DEBT'); a.execute_allowed.assert_not_called()
    def test_unverified_inventory_blocks_completion(self):
        a=adapter(); a.read_completion_evidence.return_value=Q; a.plan_tick.return_value=Tick(queue_gate(Q)); a.read_operational_debt.return_value=replace(self.o,workspace_inventory_verified=False)
        r=run_slice(a); self.assertFalse(r.may_finish); self.assertEqual(r.action,'RECONCILE_WORKSPACES')
    def test_cleanup_and_readback_before_completion(self):
        a=adapter(); a.read_completion_evidence.return_value=Q; a.plan_tick.return_value=Tick(queue_gate(Q)); done=replace(self.o,workspaces=(replace(self.w,path_exists=False,worktree_registered=False,removal_verified=True),)); a.read_operational_debt.side_effect=[self.o,self.o,done]; r=run_slice(a); self.assertTrue(r.may_finish); self.assertEqual(r.action,'GOAL_COMPLETE'); self.assertEqual(a.execute_allowed.call_args.args[1].action,'REMOVE_TEMP_WORKSPACE')
    def test_debt_does_not_block_independent(self):
        self.assertEqual(plan_debt(replace(self.o,independent_work_remaining=True,workspaces=(replace(self.w,in_use=True),)))[0],'CONTINUE_OTHER_WORK')

class PolicyTests(unittest.TestCase):
    def test_current_instructions_agree(self):
        root=Path(__file__).resolve().parents[1]
        for name in ('SKILL.md','BROWSER-PROMPT.md','GLOBAL-DEVELOPMENT-POLICY.md'):
            s=(root/name).read_text(); self.assertIn('Do not ask again for each routine action',s); self.assertNotIn('Explicit owner confirmation is required before external changes',s); self.assertIn('PRODUCTION STABILIZATION',s); self.assertIn('one focused improvement pass',s)
