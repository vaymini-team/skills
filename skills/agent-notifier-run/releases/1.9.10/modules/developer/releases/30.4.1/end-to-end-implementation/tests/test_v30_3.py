import unittest
from dataclasses import replace
from controller.queue_policy import select
from controller.execution import queue_gate
from controller.completion_quality import RemainingDisposition
from controller.workspace_policy import plan_workspaces, plan_cleanup_boundary
from controller.stabilization import Rollout, plan_rollout
from test_delivery_v18 import A,B,Q
from test_continuous_v27 import O
import test_workspace_queue_v32 as fixtures

P=replace(B,stage='PARKED',closed_verified=False,issue_closed=False,board_closed=False,closure_kind='UNKNOWN',inactive_authority_verified=True,inactive_authority_ref='owner:park',inactive_reason='owner directed')
R=replace(A,closure_kind='REDUCED',reduced_closure=O)
D=RemainingDisposition(A.repository,A.ticket,O.debt_ref,O.deferred_ids,'OUTSIDE_SCOPE','owner deferred',True)

def queue(*items, dispositions=(), releases=Q.releases):
    return replace(Q,assignment=replace(Q.assignment,tickets=tuple((i.repository,i.ticket) for i in items)),items=items,remaining_dispositions=dispositions,releases=releases)

class QueueRegression(unittest.TestCase):
    def test_parked_verified(self): self.assertEqual(queue_gate(queue(P)).action,'RECONCILE_DELIVERY_GOAL') # foreign release record must not pass
    def test_parked_only(self): self.assertEqual(queue_gate(queue(P,releases=())).action,'QUEUE_DEFERRED')
    def test_uncertain_hold(self):
        for change in ({'inactive_authority_verified':False},{'inactive_authority_ref':''},{'inactive_reason':''},{'issue_closed':None},{'board_closed':None},{'owned_elsewhere':True},{'prerequisite_changed':True}):
            with self.subTest(change=change): self.assertEqual(select((replace(P,**change),),queue_authority_current=True).action,'REASSESS_EXTERNAL_DEPENDENCY')
    def test_temporary_hold(self):
        a=replace(P,stage='TEST',inactive_authority_verified=False)
        for change in ({'eligible':False},{'owned_elsewhere':True},{'paused':True},{'deferred':True}):
            with self.subTest(change=change): self.assertEqual(select((replace(a,**change),),queue_authority_current=True).action,'REASSESS_EXTERNAL_DEPENDENCY')
    def test_independent_first(self):
        a=replace(P,ticket='other',stage='TEST')
        self.assertEqual(select((replace(P,inactive_authority_verified=False),a),queue_authority_current=True).item,a)
    def test_parked_never_suppresses_reduced(self): self.assertEqual(queue_gate(queue(R,P)).action,'RECONCILE_REMAINING_REQUIREMENTS')
    def test_verified_reduced_and_parked(self): self.assertEqual(queue_gate(queue(R,P,dispositions=(D,))).action,'INCOMPLETE_DELIVERY')
    def test_parked_never_suppresses_full(self): self.assertEqual(queue_gate(queue(A,P,releases=())).action,'RECONCILE_DELIVERY_GOAL')
    def test_mixed_reduced_full_requires_other_repo_delivery(self): self.assertEqual(queue_gate(queue(R,B,dispositions=(D,))).action,'RECONCILE_DELIVERY_GOAL')

class PathRegression(unittest.TestCase):
    def setUp(self):
        x=fixtures.WorkspaceTests(); x.setUp(); self.w=x.w
    def plan(self,*records): return plan_workspaces('task',records,inventory_verified=True)[0]
    def test_nested_protected(self):
        for path in ('C:\\TEMP\\AGENT-W\\prod','C:/temp'):
            self.assertEqual(self.plan(self.w,replace(self.w,workspace_id='other',path=path,permanent=True)),'RECONCILE_WORKSPACES')
    def test_nested_disposable(self): self.assertEqual(self.plan(self.w,replace(self.w,workspace_id='other',path=self.w.path+'/clone')),'RECONCILE_WORKSPACES')
    def test_alias_duplicate(self): self.assertEqual(self.plan(self.w,replace(self.w,workspace_id='other',path='c:\\TEMP\\agent-w\\')),'RECONCILE_WORKSPACES')
    def test_unsafe_paths(self):
        for p in ('C:/','C:temp','C:/temp/../prod','C:/temp/agent.','C:/temp/NUL','relative','/','//host/share','/tmp/../prod'):
            with self.subTest(p=p): self.assertEqual(self.plan(replace(self.w,path=p)),'RECONCILE_WORKSPACES')
    def test_sibling_safe(self): self.assertEqual(self.plan(self.w,replace(self.w,workspace_id='other',path=self.w.path+'2',permanent=True)),'REMOVE_TEMP_WORKSPACE')
    def test_boundary_does_not_remove_assignment_workspace(self): self.assertEqual(plan_cleanup_boundary('task',(self.w,),repository=self.w.repository,ticket=self.w.ticket,inventory_verified=True),('CLEAR',()))
    def test_test_boundary_exact_run(self):
        w=replace(self.w,cleanup_boundary='TEST',test_run_id='run1')
        for run,expected in (('run1','REMOVE_TEMP_WORKSPACE'),('run2','CLEAR')):
            self.assertEqual(plan_cleanup_boundary('task',(w,),repository=w.repository,ticket=w.ticket,inventory_verified=True,boundary='TEST',test_run_id=run)[0],expected)
    def test_ticket_boundary(self):
        w=replace(self.w,cleanup_boundary='TICKET')
        self.assertEqual(plan_cleanup_boundary('task',(w,),repository=w.repository,ticket=w.ticket,inventory_verified=True)[0],'REMOVE_TEMP_WORKSPACE')
    def test_boundary_protects_other_ticket(self):
        w=replace(self.w,cleanup_boundary='TICKET'); p=replace(w,workspace_id='other',ticket='2',path=w.path+'/nested')
        self.assertEqual(plan_cleanup_boundary('task',(w,p),repository=w.repository,ticket=w.ticket,inventory_verified=True)[0],'RECONCILE_WORKSPACES')

S='a'*40; OLD='b'*40; PATH='C:/Users/mojo/Desktop/workspace/agent-notifier'
X=Rollout('task','org/repo',PATH,PATH,S,S,verified=True,rollout_authorized=True,exact_release_authorized=True)
class RolloutRegression(unittest.TestCase):
    def test_authority(self): self.assertEqual(plan_rollout(replace(X,exact_release_authorized=False)),'VERIFY_ROLLOUT_AUTHORITY')
    def test_path(self): self.assertEqual(plan_rollout(replace(X,install_path=PATH+'/sandbox')),'RECONCILE_ROLLOUT')
    def test_moving_prod(self): self.assertEqual(plan_rollout(replace(X,current_prod_sha=OLD)),'RECONCILE_PROD_TARGET')
    def test_sequence(self):
        o=X
        for expected,changes in [('INSPECT_EXISTING_INSTALL',{'inspected':True}),('VERIFY_BACKUP_ROLLBACK',{'backup_verified':True,'rollback_verified':True}),('STOP_OWNED_SERVICES',{'stopped_verified':True}),('UPDATE_EXISTING_INSTALL',{'installed_sha':S}),('VERIFY_CONFIGURATION',{'persistent_data_verified':True,'no_unsafe_activation_verified':True}),('VERIFY_SAFE_START',{'start_safe_verified':True}),('START_NATIVE_SERVICES',{'native_start_verified':True}),('VERIFY_RUNNING_INSTALL',{'running_sha':S,'required_checks_verified':True,'single_instance_verified':True}),('USE_AND_STABILIZE',{'operational_acceptance_verified':True,'master_sha':OLD}),('AWAIT_MASTER_SYNC_AUTHORITY',{'master_sync_authorized':True}),('PLAN_MASTER_SYNC',{'master_sha':S})]:
            with self.subTest(expected=expected): self.assertEqual(plan_rollout(o),expected)
            o=replace(o,**changes)
        self.assertEqual(plan_rollout(o),'ROLLOUT_VERIFIED')
    def test_failed_without_backup(self): self.assertEqual(plan_rollout(replace(X,failed=True,rollback_authorized=True)),'PRESERVE_AND_RECOVER')
    def test_authorized_rollback(self): self.assertEqual(plan_rollout(replace(X,failed=True,rollback_authorized=True,backup_verified=True,rollback_verified=True)),'ROLLBACK_EXISTING_INSTALL')
    def test_stop(self): self.assertEqual(plan_rollout(replace(X,stopped=True)),'STOP')
