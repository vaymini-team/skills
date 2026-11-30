import unittest
from dataclasses import replace
from unittest.mock import Mock
from controller.branch_policy import HistoricalRelease, closure, Candidate
from controller.lifecycle_driver import plan
from controller.lifecycle_policy import transition
from controller.delivery_batch import BatchItem, plan_batch
from controller.cadence import due
from controller.execution import execute_cycle, ExecutionDecision
from test_governance import ALIGNED, BASE, PROD, CAND, B, C
from test_lifecycle_v11 import O, evidence_pair, governed
from test_delivery_v18 import C as CADENCE

NEW='f'*40
H=HistoricalRelease(ALIGNED.repository,ALIGNED.ticket,CAND,NEW,True,True,True,False,True)
OLD=replace(ALIGNED,refs=ALIGNED.refs|{'sample-prod':NEW,'master':NEW},historical_release=H)

class ClosureTests(unittest.TestCase):
    def test_older_open_ticket(self): self.assertTrue(closure(OLD).allowed); self.assertEqual(plan(OLD,O).action,'CLOSE_TICKET')
    def test_older_advance(self): self.assertTrue(transition(replace(OLD,stage='PROD'),'MASTER_SYNC').allowed)
    def test_older_missing_receipt(self): self.assertFalse(closure(replace(OLD,historical_release=replace(H,receipt_verified=False))).allowed)
    def test_older_missing_functionality(self): self.assertFalse(closure(replace(OLD,historical_release=replace(H,requirements_still_valid=False))).allowed)
    def test_older_wrong_ticket(self): self.assertFalse(closure(replace(OLD,historical_release=replace(H,ticket='other'))).allowed)
    def test_older_no_close_permission(self): self.assertFalse(closure(replace(OLD,permissions=OLD.permissions-{'close'})).allowed)
    def test_sync_new_not_old(self): self.assertEqual(plan(replace(OLD,refs=OLD.refs|{'master':B}),O).action,'RECONCILE_CURRENT_MASTER')
    def test_board_repair(self): self.assertEqual(governed(ALIGNED,replace(O,remote_closed=True,board_closed=False),pair=evidence_pair()),'RECONCILE_CLOSED_BOARD')
    def test_board_repair_old(self): self.assertEqual(plan(OLD,replace(O,remote_closed=True,board_closed=False)).action,'RECONCILE_CLOSED_BOARD')
    def test_board_no_evidence(self): self.assertNotEqual(plan(OLD,replace(O,remote_closed=True,board_closed=False,original_requirements_verified=False)).action,'RECONCILE_CLOSED_BOARD')
    def test_conflict_recovery(self): self.assertEqual(plan(BASE,replace(O,fast_forward=False,integration_recovery_verified=True)).action,'RECONCILE_PROMOTION')

class BatchTests(unittest.TestCase):
    items=tuple(BatchItem(t,True,True,CAND) for t in CAND.tickets)
    def plan(self,items=None,**kw): return plan_batch(CAND,self.items if items is None else items,**({'contents_verified':True,'current_verified':True,'compatible':True}|kw)).action
    def test_ready(self): self.assertEqual(self.plan(),'TEST_EXACT_CANDIDATE')
    def test_missing(self): self.assertEqual(self.plan(self.items[:1]),'RECONCILE_BATCH')
    def test_unready(self): self.assertEqual(self.plan((replace(self.items[0],ready=False),self.items[1])),'PREPARE_ELIGIBLE_CANDIDATE')
    def test_unapproved(self): self.assertEqual(self.plan((replace(self.items[0],authorized=False),self.items[1])),'PREPARE_ELIGIBLE_CANDIDATE')
    def test_mismatch(self): self.assertEqual(self.plan((replace(self.items[0],candidate=Candidate(C,CAND.tickets)),self.items[1])),'PREPARE_ELIGIBLE_CANDIDATE')
    def test_stop(self): self.assertEqual(self.plan(stopped=True),'STOP')
    def test_incompatible(self): self.assertEqual(self.plan(compatible=False),'PREPARE_ELIGIBLE_CANDIDATE')
    def test_unknown(self): self.assertEqual(self.plan(contents_verified=False),'RECONCILE_BATCH')

class SilentRecoveryTests(unittest.TestCase):
    def adapter(self):
        a=Mock(); a.reserve_verified.return_value='r'; a.verify_effect.return_value=True; return a
    def test_event_immediate(self): self.assertEqual(due(replace(CADENCE,active_seconds=1,pending_lifecycle_event='pickup-1')),('POST_SLACK_LIFECYCLE',))
    def test_event_dedup(self): self.assertEqual(due(replace(CADENCE,active_seconds=1,pending_lifecycle_event='pickup-1',lifecycle_event_confirmed=True)),())
    def test_uncertain_event(self): self.assertEqual(due(replace(CADENCE,pending_lifecycle_event='pickup-1',pending_slack=True)),('RECONCILE_SLACK_POST',))
    def test_blocker_runs(self):
        a=self.adapter(); d=ExecutionDecision('DISCOVER_RECOVERY'); self.assertEqual(execute_cycle(a,d,cadence=CADENCE).action,'REOBSERVE'); a.execute_allowed.assert_called_once_with('r',d)
    def test_failed_notification_does_not_stop(self):
        a=self.adapter(); a.enqueue_notification.side_effect=RuntimeError(); d=ExecutionDecision('EXECUTE_RECOVERY_STEP'); self.assertEqual(execute_cycle(a,d,cadence=CADENCE).action,'REOBSERVE'); a.execute_allowed.assert_called_once_with('r',d)
    def test_uncertain_recovery(self):
        a=self.adapter(); a.verify_effect.return_value=False; self.assertEqual(execute_cycle(a,ExecutionDecision('EXECUTE_RECOVERY_STEP')).action,'RECONCILE'); a.mark_unknown.assert_called_once()
    def test_stop_no_notification(self):
        a=self.adapter(); self.assertEqual(execute_cycle(a,ExecutionDecision('STOP'),cadence=CADENCE).action,'RECOVERY_REQUIRED'); a.enqueue_notification.assert_not_called(); a.execute_allowed.assert_not_called()
    def test_no_reporting_without_authority(self):
        a=self.adapter(); execute_cycle(a,ExecutionDecision('DISCOVER_RECOVERY'),cadence=replace(CADENCE,slack_permitted=False)); a.enqueue_notification.assert_not_called(); a.execute_allowed.assert_called_once()
    def test_recovery_followed_by_closure_simulation(self):
        a=self.adapter()
        for action in ('DISCOVER_RECOVERY','EXECUTE_RECOVERY_STEP','RECONCILE_PROMOTION','CLOSE_TICKET','RECONCILE_CLOSED_BOARD','CLAIM_NEXT'):
            step=ExecutionDecision(action)
            if action in ('CLOSE_TICKET','RECONCILE_CLOSED_BOARD'):
                from controller.execution_boundary import FullClosure, OriginalRequirements, BoardClosure
                proof=FullClosure(ALIGNED,('B',),('B',),True); step=ExecutionDecision(action,repository=ALIGNED.repository,ticket=ALIGNED.ticket,candidate=ALIGNED.candidate,closure_evidence=proof); a.read_full_closure_evidence.return_value=proof; a.read_original_requirements.return_value=OriginalRequirements(ALIGNED.repository,ALIGNED.ticket,('B',),'source',True)
            if action=='RECONCILE_CLOSED_BOARD':
                board=BoardClosure(proof,True,False); step=replace(step,closure_evidence=board); a.read_board_closure_evidence.return_value=board
            self.assertEqual(execute_cycle(a,step).action,'REOBSERVE')
        self.assertEqual(a.execute_allowed.call_count,6)
