import unittest
from dataclasses import replace
from unittest.mock import Mock
from controller.cadence import Cadence, due
from controller.policy import ROOT
from controller.execution import Assignment, QueueSnapshot, queue_gate, decide_execution, dispatch_one, ExecutionDecision
from controller.delivery_goal import check_goal
from controller.branch_policy import HistoricalRelease, assignment_complete
from controller.queue_policy import QueueItem
from controller.recovery_policy import RecoveryContext
from controller.startup_policy import StartupSelection
from test_delivery_goal_v17 import READY
from test_governance import CLOSED, CAND, sidecar
from test_policy import records, observation
from test_lifecycle_v11 import O

A=QueueItem(CLOSED.repository,CLOSED.ticket,True,True,closed_verified=True,issue_closed=True,board_closed=True,stage='CLOSED',closure_kind='FULL')
B=QueueItem('other/repo','2',True,True,closed_verified=True,issue_closed=True,board_closed=True,stage='CLOSED',closure_kind='FULL')
Q=QueueSnapshot(Assignment(((A.repository,A.ticket),),verified=True,assignment_id="task"),(A,),((A.repository,READY),),True)
C=Cadence(active_seconds=900,slack_permitted=True,destination_verified=True,owner_verified=True,active=True,read_only=False)

class CadenceTests(unittest.TestCase):
    def test_due(self): self.assertEqual(due(C),('POST_SLACK_PROGRESS',))
    def test_early(self): self.assertEqual(due(replace(C,active_seconds=899)),())
    def test_recovered_clock(self): self.assertEqual(due(replace(C,active_seconds=1799,last_confirmed_slack_active_seconds=900)),())
    def test_next_interval(self): self.assertEqual(due(replace(C,active_seconds=1800,last_confirmed_slack_active_seconds=900)),('POST_SLACK_PROGRESS',))
    def test_pending(self): self.assertEqual(due(replace(C,pending_slack=True)),('RECONCILE_SLACK_POST',))
    def test_stop(self): self.assertEqual(due(replace(C,stopped=True,changed_verified_increment=True,commit_permitted=True)),())
    def test_readonly(self): self.assertEqual(due(replace(C,read_only=True)),())
    def test_no_access(self): self.assertEqual(due(replace(C,slack_permitted=False)),())
    def test_no_destination(self): self.assertEqual(due(replace(C,destination_verified=False)),())
    def test_no_owner(self): self.assertEqual(due(replace(C,owner_verified=False)),())
    def test_inactive(self): self.assertEqual(due(replace(C,active=False)),())
    def test_commit_and_post(self): self.assertEqual(due(replace(C,changed_verified_increment=True,commit_permitted=True)),('POST_SLACK_PROGRESS','COMMIT_VERIFIED_INCREMENT'))
    def test_commit_without_slack(self): self.assertEqual(due(replace(C,slack_permitted=False,changed_verified_increment=True,commit_permitted=True)),('COMMIT_VERIFIED_INCREMENT',))
    def test_push(self): self.assertIn('PUSH_VERIFIED_INCREMENT',due(replace(C,verified_unpushed=True,push_permitted=True)))
    def test_no_empty_commit(self): self.assertNotIn('COMMIT_VERIFIED_INCREMENT',due(replace(C,commit_permitted=True)))
    def test_pending_git(self): self.assertEqual(due(replace(C,git_operation_pending=True,changed_verified_increment=True,commit_permitted=True)),('POST_SLACK_PROGRESS',))
    def test_unknown_git(self): self.assertIn('RECONCILE_GIT_EFFECT',due(replace(C,unknown_git_effect=True,verified_unpushed=True,push_permitted=True)))

class GoalTests(unittest.TestCase):
    def test_full(self): self.assertEqual(queue_gate(Q).action,'GOAL_COMPLETE')
    def test_empty(self): self.assertEqual(queue_gate(replace(Q,items=())).action,'RECONCILE')
    def test_empty_scope(self): self.assertEqual(queue_gate(replace(Q,assignment=Assignment((),verified=True),items=())).action,'RECONCILE')
    def test_missing_original(self): self.assertEqual(queue_gate(replace(Q,assignment=replace(Q.assignment,tickets=Q.assignment.tickets+((B.repository,B.ticket),)))).action,'RECONCILE')
    def test_unassigned(self): self.assertEqual(queue_gate(replace(Q,items=(A,B))).action,'RECONCILE')
    def test_revoked_item(self): self.assertEqual(queue_gate(replace(Q,items=(replace(A,authorized=False),))).action,'RECONCILE')
    def test_pending(self): self.assertEqual(queue_gate(Q,active_or_pending=True).action,'OBSERVE')
    def test_stop(self): self.assertEqual(queue_gate(Q,stopped=True).action,'STOP')
    def test_claim_next(self): self.assertEqual(queue_gate(replace(Q,items=(replace(A,closed_verified=False,issue_closed=False,board_closed=False,stage='TEST'),))).action,'CLAIM_NEXT')
    def test_missing_release(self): self.assertEqual(queue_gate(replace(Q,releases=())).action,'RECONCILE_DELIVERY_GOAL')
    def test_multiple_repos(self):
        q=replace(Q,assignment=replace(Q.assignment,tickets=Q.assignment.tickets+((B.repository,B.ticket),)),items=(A,B),releases=Q.releases+((B.repository,replace(READY,prod_revision='old',prod_relation='BEHIND')),))
        self.assertEqual(queue_gate(q).action,'CONTINUE_RELEASE_DELIVERY'); self.assertEqual(queue_gate(q).repository,B.repository)
    def test_current_newer(self): self.assertEqual(check_goal('QUEUE_COMPLETE',replace(READY,prod_revision='rev3',deployed_revision='rev3',master_revision='rev3',prod_relation='CONTAINS',target_functionality_verified=True)),'GOAL_COMPLETE')
    def test_newer_missing_functionality(self): self.assertEqual(check_goal('QUEUE_COMPLETE',replace(READY,prod_revision='rev3',prod_relation='CONTAINS')),'VERIFY_PRODUCTION')
    def test_unknown_ancestry(self): self.assertEqual(check_goal('QUEUE_COMPLETE',replace(READY,prod_revision='rev3')),'RECONCILE_DELIVERY_GOAL')
    def test_diverged(self): self.assertEqual(check_goal('QUEUE_COMPLETE',replace(READY,prod_revision='rev3',prod_relation='DIVERGED')),'RECONCILE_DELIVERY_GOAL')
    def test_newer_deployment_old(self): self.assertEqual(check_goal('QUEUE_COMPLETE',replace(READY,prod_revision='rev3',prod_relation='CONTAINS',target_functionality_verified=True)),'RECONCILE_DEPLOYMENT')
    def test_historical(self):
        new='f'*40; g=replace(CLOSED,refs=CLOSED.refs|{CLOSED.branches['PROD']:new,'master':new},historical_release=HistoricalRelease(CLOSED.repository,CLOSED.ticket,CAND,new,True,True,True,True,True)); self.assertTrue(assignment_complete(g).allowed)
        self.assertFalse(assignment_complete(replace(g,historical_release=replace(g.historical_release,inclusion_verified=False))).allowed)
        self.assertFalse(assignment_complete(replace(g,historical_release=replace(g.historical_release,ticket='other'))).allowed)
        self.assertFalse(assignment_complete(replace(g,stage='MASTER_SYNC')).allowed)
    def invoke(self,queue=None):
        s,c=records('COMPLETE'); o=observation(completion_verified=True); g=CLOSED
        return decide_execution(s,c,o,g,sidecar(g,c),selection=StartupSelection(o.task_id,o.session_id,True,'FAST',True),queue=queue,loaded_paths=[ROOT/'SKILL.md',ROOT/'GLOBAL-DEVELOPMENT-POLICY.md'],original_required_ids=['B'],lifecycle=replace(O,remote_closed=True,board_closed=True),recovery=RecoveryContext(o.task_id,o.session_id,o.generation,diagnosis_authorized=True))
    def test_mandatory_entry(self): self.assertEqual(self.invoke().action,'RECONCILE_DELIVERY_GOAL')
    def test_unified_complete(self): self.assertEqual(self.invoke(Q).action,'GOAL_COMPLETE')
    def test_unified_lag(self): self.assertEqual(self.invoke(replace(Q,releases=((A.repository,replace(READY,prod_revision='old',prod_relation='BEHIND')),))).action,'CONTINUE_RELEASE_DELIVERY')

class DispatchTests(unittest.TestCase):
    def test_verified(self):
        a=Mock(); a.reserve_verified.return_value='reservation'; a.verify_effect.return_value=True
        self.assertEqual(dispatch_one(a,ExecutionDecision('RECONCILE')).action,'REOBSERVE'); a.confirm.assert_called_once()
    def test_unknown(self):
        a=Mock(); a.verify_effect.return_value=False
        self.assertEqual(dispatch_one(a,ExecutionDecision('RECONCILE')).action,'RECONCILE'); a.mark_unknown.assert_called_once(); a.confirm.assert_not_called()
    def test_exception(self):
        a=Mock(); a.execute_allowed.side_effect=RuntimeError('failed'); self.assertEqual(dispatch_one(a,ExecutionDecision('RECONCILE')).action,'RECONCILE'); a.mark_unknown.assert_called_once()
    def test_no_reservation(self):
        a=Mock(); a.reserve_verified.return_value=None; self.assertEqual(dispatch_one(a,ExecutionDecision('RECONCILE')).action,'OBSERVE'); a.execute_allowed.assert_not_called()
    def test_stop(self):
        a=Mock(); self.assertEqual(dispatch_one(a,ExecutionDecision('STOP')).action,'RECOVERY_REQUIRED'); a.reserve_verified.assert_not_called()
