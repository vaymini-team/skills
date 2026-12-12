import unittest
from dataclasses import replace
from unittest.mock import Mock
from controller.execution import (ExecutionDecision, execute_cycle, dispatch_one,
                                  BatchSnapshot, queue_gate)
from controller.lifecycle_driver import plan
from controller.delivery_batch import BatchItem
from test_delivery_v18 import C, Q, A
from test_lifecycle_v11 import O, governed, evidence_pair
from test_governance import ALIGNED, CLOSED, CAND, A as OLD_SHA
from controller.merge_safety import MergeObservation
from test_policy import observation, records


def adapter():
    a=Mock(); a.reserve_verified.return_value='reservation'; a.verify_effect.return_value=True; a.read_assignment_id.return_value='task'
    return a

def push_fixture(c,repo,ticket):
    new='c'*40; old='a'*40
    c=replace(c,repository=repo,ticket=ticket,verified_unpushed=True,push_permitted=True,publication_source_head=new,publication_target_head=old,publication_revision=new)
    m=MergeObservation(repo,ticket,'DEV','DEV',new,old,old,new,verified=True,owner_current=True,authority_current=True,workspace_preserved=True,expected_refs_current=True,contents_reviewed=True,concurrent_work_preserved=True,source_contains_candidate=True,fast_forward=True,checks_verified=True)
    return c,m

class ExecutionReliability(unittest.TestCase):
    def test_commit_dispatched_before_promotion(self):
        a=adapter(); d=ExecutionDecision('PROMOTE_TEST'); c=replace(C,changed_verified_increment=True,commit_permitted=True)
        self.assertEqual(execute_cycle(a,d,cadence=c).action,'REOBSERVE')
        self.assertEqual(a.execute_allowed.call_args.args[1].action,'COMMIT_VERIFIED_INCREMENT')
        self.assertEqual(a.execute_allowed.call_count,1)
    def test_push_dispatched(self):
        a=adapter(); c,m=push_fixture(C,ALIGNED.repository,ALIGNED.ticket); execute_cycle(a,ExecutionDecision('CONTINUE_LIFECYCLE',repository=c.repository,ticket=c.ticket),cadence=c,merge=m)
        self.assertEqual(a.execute_allowed.call_args.args[1].action,'PUSH_VERIFIED_INCREMENT')
    def test_unknown_git_reconciled_first(self):
        a=adapter(); execute_cycle(a,ExecutionDecision('CLOSE_TICKET'),cadence=replace(C,unknown_git_effect=True))
        self.assertEqual(a.execute_allowed.call_args.args[1].action,'RECONCILE_GIT_EFFECT')
    def test_pending_git_observe(self):
        a=adapter(); self.assertEqual(execute_cycle(a,ExecutionDecision('PROMOTE_TEST'),cadence=replace(C,git_operation_pending=True)).action,'OBSERVE'); a.execute_allowed.assert_not_called()
    def test_no_git_during_stop_or_observation(self):
        for state in ('STOP','OBSERVE','WAIT_SPEED','SUSPEND','DEFER_EXTERNAL','HOLD','MANUAL_RECOVERY'):
            with self.subTest(state=state):
                a=adapter(); execute_cycle(a,ExecutionDecision(state),cadence=replace(C,changed_verified_increment=True,commit_permitted=True)); a.execute_allowed.assert_not_called()
    def test_no_git_without_permission(self):
        a=adapter(); d=ExecutionDecision('CONTINUE_LIFECYCLE'); execute_cycle(a,d,cadence=replace(C,changed_verified_increment=True)); a.execute_allowed.assert_called_once_with('reservation',d)
    def test_recovery_before_cadence(self):
        a=adapter(); d=ExecutionDecision('EXECUTE_RECOVERY_STEP'); execute_cycle(a,d,cadence=replace(C,changed_verified_increment=True,commit_permitted=True)); a.execute_allowed.assert_called_once_with('reservation',d)
    def test_hold_not_dispatched(self):
        a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision('HOLD','Authority revoked')).action,'RECOVERY_REQUIRED'); a.reserve_verified.assert_not_called()
    def test_manual_not_dispatched(self):
        a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision('MANUAL_RECOVERY')).action,'RECOVERY_REQUIRED'); a.reserve_verified.assert_not_called()
    def test_failed_notification_debt(self):
        a=adapter(); a.enqueue_notification.side_effect=RuntimeError(); d=ExecutionDecision('EXECUTE_RECOVERY_STEP'); self.assertEqual(execute_cycle(a,d,cadence=C).action,'REOBSERVE'); a.record_notification_debt.assert_called_once_with('POST_SLACK_PROGRESS',C); a.execute_allowed.assert_called_once()
    def test_debt_store_failure_nonblocking(self):
        a=adapter(); a.enqueue_notification.side_effect=RuntimeError(); a.record_notification_debt.side_effect=RuntimeError(); self.assertEqual(execute_cycle(a,ExecutionDecision('EXECUTE_RECOVERY_STEP'),cadence=C).action,'REOBSERVE')
    def test_failed_journal_never_executes(self):
        a=adapter(); a.journal_intent.side_effect=RuntimeError(); self.assertEqual(dispatch_one(a,ExecutionDecision('RECONCILE')).action,'RECONCILE'); a.execute_allowed.assert_not_called(); a.mark_unknown.assert_called_once()
    def test_reservation_failure_no_effect(self):
        a=adapter(); a.reserve_verified.side_effect=RuntimeError(); self.assertEqual(dispatch_one(a,ExecutionDecision('RECONCILE')).action,'RECOVERY_REQUIRED'); a.execute_allowed.assert_not_called()
    def test_no_reservation_no_commit(self):
        a=adapter(); a.reserve_verified.return_value=None; self.assertEqual(execute_cycle(a,ExecutionDecision('PROMOTE_TEST'),cadence=replace(C,changed_verified_increment=True,commit_permitted=True)).action,'OBSERVE'); a.execute_allowed.assert_not_called()
    def test_unknown_board_not_closed(self):
        self.assertEqual(plan(replace(ALIGNED,closure_confirmed=True),replace(O,remote_closed=True,board_closed=None)).action,'RECONCILE')
    def test_unknown_board_at_closed(self):
        self.assertEqual(plan(CLOSED,replace(O,remote_closed=True,board_closed=None)).action,'RECONCILE')
    def test_complete_report_unknown_board(self):
        self.assertEqual(governed(CLOSED,replace(O,remote_closed=True),obs=observation(completion_verified=True),pair=records('COMPLETE')),'RECONCILE')
    def test_queue_requires_board_and_issue(self):
        for changes in ({'board_closed':None},{'board_closed':False},{'issue_closed':None},{'issue_closed':False}):
            with self.subTest(changes=changes):
                self.assertEqual(queue_gate(replace(Q,items=(replace(A,**changes),))).action,'RECONCILE_TICKET_CLOSURE')
    def test_full_queue_still_requires_prod(self):
        self.assertEqual(queue_gate(replace(Q,releases=())).action,'RECONCILE_DELIVERY_GOAL')

def merge_for(d):
    source,target={'PROMOTE_TEST':('DEV','TEST'),'PROMOTE_PROD':('TEST','PROD'),'SYNC_MASTER':('PROD','MASTER')}[d.action]
    return MergeObservation(d.repository,d.ticket,source,target,d.expected_source_head,d.expected_target_head,d.expected_target_head,d.candidate.revision,verified=True,owner_current=True,authority_current=True,workspace_preserved=True,expected_refs_current=True,contents_reviewed=True,concurrent_work_preserved=True,source_contains_candidate=True,fast_forward=True,checks_verified=True)

class BatchExecution(unittest.TestCase):
    b=BatchSnapshot(ALIGNED.repository,CAND,tuple(BatchItem(t,True,True,CAND) for t in CAND.tickets),True,True,True,True,CAND.tickets)
    d=ExecutionDecision('PROMOTE_TEST',repository=ALIGNED.repository,ticket=CAND.tickets[0],candidate=CAND,expected_source_head=CAND.revision,expected_target_head=OLD_SHA)
    def test_ready_batch_preserves_test_gate(self):
        a=adapter(); execute_cycle(a,self.d,batch=self.b,merge=merge_for(self.d)); actual=a.execute_allowed.call_args.args[1]; self.assertEqual(actual.action,'PROMOTE_TEST'); self.assertEqual(actual.batch_evidence,self.b)
    def test_batch_rejects_out_of_scope(self):
        a=adapter(); execute_cycle(a,self.d,batch=replace(self.b,assigned_tickets=CAND.tickets[:1])); self.assertEqual(a.execute_allowed.call_args.args[1].action,'RECONCILE_BATCH')
    def test_batch_rejects_mismatched_candidate(self):
        a=adapter(); execute_cycle(a,replace(self.d,candidate=None),batch=self.b); self.assertEqual(a.execute_allowed.call_args.args[1].action,'RECONCILE_BATCH')
    def test_unready_batch(self):
        a=adapter(); execute_cycle(a,self.d,batch=replace(self.b,items=(replace(self.b.items[0],ready=False),)+self.b.items[1:])); self.assertEqual(a.execute_allowed.call_args.args[1].action,'PREPARE_ELIGIBLE_CANDIDATE')
    def test_batch_not_used_for_release_gate(self):
        a=adapter(); d=replace(self.d,action='PROMOTE_PROD'); execute_cycle(a,d,batch=self.b,merge=merge_for(d)); self.assertEqual(a.execute_allowed.call_args.args[1],replace(d,merge_evidence=merge_for(d)))
    def test_batch_not_used_for_stop(self):
        a=adapter(); execute_cycle(a,replace(self.d,action='STOP'),batch=self.b); a.execute_allowed.assert_not_called()
    def test_multistep_dispatch_simulation(self):
        # A deterministic simulated host re-observes each successful effect.
        a=adapter(); d=self.d
        for c,b,expected in [(replace(C,changed_verified_increment=True,commit_permitted=True),None,'COMMIT_VERIFIED_INCREMENT'),(replace(C,verified_unpushed=True,push_permitted=True),None,'PUSH_VERIFIED_INCREMENT'),(C,self.b,'PROMOTE_TEST')]:
            m=merge_for(d)
            if expected=='PUSH_VERIFIED_INCREMENT': c,m=push_fixture(c,d.repository,d.ticket)
            self.assertEqual(execute_cycle(a,d,cadence=c,batch=b,merge=m).action,'REOBSERVE'); self.assertEqual(a.execute_allowed.call_args.args[1].action,expected)
        for name in ('SET_TEST_STATUS','EXECUTE_RECOVERY_STEP','PROMOTE_PROD','SYNC_MASTER','CLOSE_TICKET','RECONCILE_CLOSED_BOARD','CLAIM_NEXT'):
            step=replace(d,action=name) if name in ('PROMOTE_PROD','SYNC_MASTER') else ExecutionDecision(name)
            if name in ('CLOSE_TICKET','RECONCILE_CLOSED_BOARD'):
                from controller.execution_boundary import FullClosure, OriginalRequirements, BoardClosure
                proof=FullClosure(ALIGNED,('B',),('B',),True); step=ExecutionDecision(name,repository=ALIGNED.repository,ticket=ALIGNED.ticket,candidate=ALIGNED.candidate,closure_evidence=proof); a.read_full_closure_evidence.return_value=proof; a.read_original_requirements.return_value=OriginalRequirements(ALIGNED.repository,ALIGNED.ticket,('B',),'source',True)
            if name=='RECONCILE_CLOSED_BOARD':
                board=BoardClosure(proof,True,False); step=replace(step,closure_evidence=board); a.read_board_closure_evidence.return_value=board
            self.assertEqual(execute_cycle(a,step,merge=merge_for(step) if name in ('PROMOTE_PROD','SYNC_MASTER') else None).action,'REOBSERVE'); self.assertEqual(a.execute_allowed.call_args.args[1].action,name)
        self.assertEqual(a.confirm.call_count,10)
