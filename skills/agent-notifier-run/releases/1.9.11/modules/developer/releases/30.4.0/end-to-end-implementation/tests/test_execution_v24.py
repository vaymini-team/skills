import unittest
from dataclasses import replace
from unittest.mock import patch
from controller.execution import ExecutionDecision, execute_cycle
from controller.policy import Decision
from controller.queue_policy import QueueItem
from controller.review_policy import direct_work_gate
from test_delivery_v23 import invoke, snapshot, review, PROGRESS
from test_execution_v20 import adapter, push_fixture
from test_delivery_v18 import C
from test_governance import BASE, TEST
from test_policy import observation

SRC=(BASE.repository,BASE.ticket)
DEST=('other/repository','other-ticket')
TARGET=QueueItem(*DEST,True,True,stage='TEST')
SWITCH=ExecutionDecision('SWITCH_TO_PRIORITY_TICKET',repository=DEST[0],ticket=DEST[1],source_repository=SRC[0],source_ticket=SRC[1])
CADENCE=replace(C,repository=SRC[0],ticket=SRC[1],switch_checkpoint_verified=True)

class ExecutionEnforcement(unittest.TestCase):
    def dispatch(self,decision,cadence):
        a=adapter(); result=execute_cycle(a,decision,cadence=cadence)
        actual=a.execute_allowed.call_args.args[1] if a.execute_allowed.called else None
        return result,actual
    def test_due_commit_precedes_each_new_work_action(self):
        for action in ('INSPECT_TICKET_CODE','FIX_MATERIAL_DEFECT','RUN_REQUIRED_CHECKS','RECORD_REVIEW_EVIDENCE','RECONCILE_CHECK_EVIDENCE','RECONCILE_DELIVERY_ACTION','CHECK_DELIVERY_FEASIBILITY','REASSESS_DELIVERY_ACTION','RETURN_DEV','SET_DEV_STATUS','SET_CLOSED_STATUS','RECONCILE_CLOSED_BOARD'):
            with self.subTest(action=action):
                result,actual=self.dispatch(ExecutionDecision(action,repository=SRC[0],ticket=SRC[1]),replace(CADENCE,changed_verified_increment=True,commit_permitted=True))
                self.assertEqual((result.action,actual.action),('REOBSERVE','COMMIT_VERIFIED_INCREMENT'))
    def test_pending_switch(self):
        for action in ('SWITCH_TO_PRIORITY_TICKET','CLAIM_NEXT','CONTINUE_OTHER_WORK'):
            with self.subTest(action=action):
                result,actual=self.dispatch(replace(SWITCH,action=action),replace(CADENCE,git_operation_pending=True))
                self.assertEqual(result.action,'OBSERVE'); self.assertIsNone(actual)
    def test_switch_missing_cadence(self):
        result,actual=self.dispatch(SWITCH,None)
        self.assertEqual(result.action,'RECONCILE_GIT_SCOPE'); self.assertIsNone(actual)
    def test_switch_wrong_cadence(self):
        result,actual=self.dispatch(SWITCH,replace(CADENCE,repository=DEST[0],ticket=DEST[1],verified_unpushed=True,push_permitted=True))
        self.assertEqual(result.action,'RECONCILE_GIT_SCOPE'); self.assertIsNone(actual)
    def test_unknown_effect_reconcile_source(self):
        result,actual=self.dispatch(SWITCH,replace(CADENCE,unknown_git_effect=True))
        self.assertEqual((actual.action,actual.repository,actual.ticket),('RECONCILE_GIT_EFFECT',*SRC))
    def test_unknown_effect_without_cadence_authority_blocks_switch(self):
        result,actual=self.dispatch(SWITCH,replace(CADENCE,unknown_git_effect=True,owner_verified=False))
        self.assertEqual(result.action,'RECONCILE_GIT_SCOPE'); self.assertIsNone(actual)
    def test_full_switch_sequence(self):
        # Actual planner selects the TEST ticket from the finite queue. Simulate
        # fresh source observations after every confirmed adapter effect.
        d=invoke(queue=snapshot(BASE,TARGET))
        self.assertEqual((d.action,d.source_repository,d.source_ticket),('SWITCH_TO_PRIORITY_TICKET',*SRC))
        a=adapter()
        steps=[(replace(CADENCE,changed_verified_increment=True,commit_permitted=True,switch_checkpoint_verified=False),'COMMIT_VERIFIED_INCREMENT',SRC),
               (replace(CADENCE,verified_unpushed=True,push_permitted=True,switch_checkpoint_verified=False),'PUSH_VERIFIED_INCREMENT',SRC),
               (replace(CADENCE,switch_checkpoint_verified=False),'CHECKPOINT_BEFORE_SWITCH',SRC),
               (CADENCE,'SWITCH_TO_PRIORITY_TICKET',DEST)]
        for c,action,scope in steps:
            with self.subTest(action=action):
                d=invoke(queue=snapshot(BASE,TARGET))
                m=None
                if action=='PUSH_VERIFIED_INCREMENT': c,m=push_fixture(c,*SRC)
                self.assertEqual(execute_cycle(a,d,cadence=c,merge=m).action,'REOBSERVE')
                actual=a.execute_allowed.call_args.args[1]
                self.assertEqual((actual.action,actual.repository,actual.ticket),(action,*scope))
        self.assertEqual(a.execute_allowed.call_count,4)
    def test_failed_commit_not_switch(self):
        a=adapter(); a.verify_effect.return_value=False
        r=execute_cycle(a,SWITCH,cadence=replace(CADENCE,changed_verified_increment=True,commit_permitted=True))
        self.assertEqual(r.action,'RECONCILE'); self.assertEqual(a.execute_allowed.call_args.args[1].action,'COMMIT_VERIFIED_INCREMENT'); a.confirm.assert_not_called()
    def test_no_commit_permission_preserve_before_switch(self):
        result,actual=self.dispatch(SWITCH,replace(CADENCE,changed_verified_increment=True,commit_permitted=False,switch_checkpoint_verified=False))
        self.assertEqual(actual.action,'CHECKPOINT_BEFORE_SWITCH')
    def test_due_git_scope_mismatch_normal(self):
        r,a=self.dispatch(ExecutionDecision('RUN_REQUIRED_CHECKS',repository=DEST[0],ticket=DEST[1]),replace(CADENCE,verified_unpushed=True,push_permitted=True))
        self.assertEqual(r.action,'RECONCILE_GIT_SCOPE'); self.assertIsNone(a)
    def test_completion_with_pending_operation(self):
        r,a=self.dispatch(ExecutionDecision('GOAL_COMPLETE'),replace(CADENCE,git_operation_pending=True))
        self.assertEqual(r.action,'OBSERVE'); self.assertIsNone(a)
    def test_completion_with_unpublished_work(self):
        r,a=self.dispatch(ExecutionDecision('GOAL_COMPLETE'),replace(CADENCE,verified_unpushed=True,push_permitted=True))
        self.assertEqual(r.action,'RECONCILE_GIT_SCOPE'); self.assertIsNone(a)

class RecoveryPriority(unittest.TestCase):
    def test_recovery_selects_test_before_dev(self):
        # Same-rank candidate plus DEV. Base recovery directs independent work.
        g=TEST; t=QueueItem(*DEST,True,True,stage='TEST'); v=QueueItem('other/repository','dev',True,True,stage='DEV',priority=999)
        q=snapshot(g,t,v); q=replace(q,items=(replace(q.items[0],deferred=True),t,v))
        with patch('controller.execution.decide_continuity',return_value=Decision('CONTINUE_OTHER_WORK','Blocked test')):
            r=invoke(g,queue=q)
        self.assertEqual((r.action,r.ticket),('SWITCH_TO_PRIORITY_TICKET',DEST[1]))
    def test_deferral_persisted_before_switch(self):
        g=TEST; t=QueueItem(*DEST,True,True,stage='DEV'); q=snapshot(g,t)
        with patch('controller.execution.decide_continuity',return_value=Decision('DEFER_EXTERNAL','Verified external dependency')):
            self.assertEqual(invoke(g,queue=q).action,'RECORD_TICKET_DEFERRAL')
            q=replace(q,items=(replace(q.items[0],deferred=True),t))
            self.assertEqual(invoke(g,queue=q).action,'SWITCH_TO_PRIORITY_TICKET')
    def test_missing_queue_reconciles(self):
        with patch('controller.execution.decide_continuity',return_value=Decision('CONTINUE_OTHER_WORK','Blocked test')):
            self.assertEqual(invoke(TEST,queue=None).action,'RECONCILE_QUEUE')
    def test_no_switch_to_other_owner(self):
        t=replace(TARGET,owned_elsewhere=True);q=snapshot(TEST,t);q=replace(q,items=(replace(q.items[0],deferred=True),t))
        with patch('controller.execution.decide_continuity',return_value=Decision('DEFER_EXTERNAL','Dependency')):
            self.assertEqual(invoke(TEST,queue=q).action,'DEFER_EXTERNAL')
    def test_progress_infeasible_marks_deferral(self):
        t=QueueItem(*DEST,True,True,stage='DEV')
        g=replace(TEST,test_verified=False)
        r=invoke(g,queue=snapshot(g,t),progress=replace(PROGRESS,viable_delivery_path=False,independent_work=True))
        self.assertEqual(r.action,'RECORD_TICKET_DEFERRAL')
    def test_no_switch_during_pending(self):
        with patch('controller.execution.decide_continuity',return_value=Decision('CONTINUE_OTHER_WORK','Blocked')):
            self.assertEqual(invoke(TEST,queue=snapshot(TEST,TARGET),observed=observation(dispatch_pending=True)).action,'OBSERVE')

class ReproductionGuard(unittest.TestCase):
    def test_inconsistent_narrow_flag_not_enough(self):
        for finding in ('NONE','MINOR'):
            with self.subTest(finding=finding):
                o=review(BASE,finding=finding)
                self.assertEqual(direct_work_gate(BASE,o,'REPRODUCE',test_authorized=True,narrow_reproduction_required=True).action,'NO_TEST')
    def test_missing_required_baseline_allowed(self):
        o=review(BASE,required_checks_missing=True)
        self.assertEqual(direct_work_gate(BASE,o,'REPRODUCE',test_authorized=True,narrow_reproduction_required=True).action,'ALLOW')
    def test_material_without_evidence_not_allowed(self):
        o=review(BASE,finding='MATERIAL')
        self.assertEqual(direct_work_gate(BASE,o,'REPRODUCE',test_authorized=True,narrow_reproduction_required=True).action,'INSPECT_TICKET_CODE')
