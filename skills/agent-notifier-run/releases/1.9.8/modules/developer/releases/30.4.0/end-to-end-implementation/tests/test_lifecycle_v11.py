import unittest
from dataclasses import replace
from controller.policy import decide
from controller.governed import decide_governed
from controller.lifecycle_driver import LifecycleObservation, plan
from controller.queue_policy import QueueItem, select
from test_governance import BASE, TEST, APPROVED, PROD, SYNC, ALIGNED, CLOSED, CAND, B, sidecar
from test_policy import records, observation, op

O=LifecycleObservation(remote_closed=False,review_work_authorized=True,source_contains_candidate=True,fast_forward=True,original_requirements_verified=True)
BACKLOG=replace(BASE,stage='BACKLOG')

def governed(g, o=O, obs=None, pair=None):
    s,c=pair or records()
    return decide_governed(s,c,obs or observation(),g,sidecar(g,c),original_required_ids=['B'],lifecycle=o).action

def evidence_pair():
    s,c=records(); c['ledger'][0].update(state='VERIFIED',evidence_refs=['test.log'],tested_revision=B,next_action=None)
    c['ledger'].append(dict(id='delivery',requirement='Complete lifecycle',state='TODO',evidence_refs=[],tested_revision=None,next_action='Deliver',blocker_or_na_reason=None))
    s['remaining_requirement_ids']=['delivery']; return s,c

class LifecycleV11(unittest.TestCase):
    def test_pickup_without_generic_resume(self): self.assertEqual(governed(BACKLOG,obs=observation(actionable_verified=False)), 'SET_DEV_STATUS')
    def test_pickup_without_resume_support(self): self.assertEqual(governed(BACKLOG,obs=observation(same_session_resume_supported=False)), 'SET_DEV_STATUS')
    def test_pickup_bad_counter(self): self.assertEqual(governed(BACKLOG,obs=observation(resume_attempts=-1)), 'HOLD')
    def test_pickup_unknown_write(self):
        s,c=records(); c['operations']=[op()]; self.assertEqual(governed(BACKLOG,pair=(s,c)),'RECONCILE')
    def test_pickup_stale(self): self.assertEqual(governed(BACKLOG,obs=observation(generation=3)),'RECONCILE')
    def test_pickup_stop(self): self.assertEqual(governed(BACKLOG,obs=observation(stop_requested=True)),'STOP')
    def test_pickup_quota(self): self.assertEqual(governed(BACKLOG,obs=observation(quota_permits=False)),'SUSPEND')
    def test_self_review_dev(self): self.assertEqual(governed(replace(BASE,review_coverage_verified=False,reviewer_status='UNAVAILABLE')),'SELF_REVIEW')
    def test_self_review_release(self): self.assertEqual(governed(replace(APPROVED,review_coverage_verified=False,reviewer_status='OPTIONAL_WINDOW_EXHAUSTED')),'SELF_REVIEW')
    def test_mandatory_review(self): self.assertNotEqual(governed(replace(APPROVED,review_mode='INDEPENDENT_REQUIRED',review_kind='NONE',reviewer_status='UNAVAILABLE')),'PROMOTE_PROD')
    def test_approval_standing_wait(self): self.assertEqual(governed(APPROVED,obs=observation(actionable_verified=False),pair=records('WAITING_APPROVAL','APPROVAL_REQUIRED')),'PROMOTE_PROD')
    def test_no_approval(self): self.assertNotEqual(governed(replace(APPROVED,approval_current=False)),'PROMOTE_PROD')
    def test_failed_test(self): self.assertEqual(governed(TEST,replace(O,test_failed=True)),'RETURN_DEV')
    def test_invalidated_candidate(self): self.assertEqual(governed(APPROVED,replace(O,candidate_invalidated=True)),'RETURN_DEV')
    def test_failed_production(self): self.assertEqual(governed(PROD,replace(O,production_failed=True)),'RETURN_DEV')
    def test_no_ancestry(self): self.assertEqual(governed(BASE,replace(O,source_contains_candidate=False)),'CONTINUE_OTHER_WORK')
    def test_no_ff(self): self.assertEqual(governed(BASE,replace(O,fast_forward=False)),'CONTINUE_OTHER_WORK')
    def test_sync_master(self): self.assertEqual(governed(SYNC),'SYNC_MASTER')
    def test_actual_close(self): self.assertEqual(governed(ALIGNED,pair=evidence_pair()),'CLOSE_TICKET')
    def test_no_close_incomplete_ledger(self): self.assertEqual(governed(ALIGNED),'RECONCILE')
    def test_no_close_unknown_remote(self): self.assertEqual(governed(ALIGNED,replace(O,remote_closed=None),pair=evidence_pair()),'RECONCILE')
    def test_remote_closed_board_not_confirmed(self): self.assertEqual(governed(ALIGNED,replace(O,remote_closed=True),pair=evidence_pair()),'RECONCILE')
    def test_board_closed_transition(self): self.assertEqual(governed(replace(ALIGNED,closure_confirmed=True),replace(O,remote_closed=True,board_closed=True),pair=evidence_pair()),'SET_CLOSED_STATUS')
    def test_completed_remote_missing(self): self.assertEqual(governed(CLOSED,replace(O,remote_closed=None),obs=observation(completion_verified=True),pair=records('COMPLETE')),'RECONCILE')
    def test_complete_required_na(self):
        s,c=records('COMPLETE'); c['ledger'][0].update(state='N/A',blocker_or_na_reason='not applicable'); c['ledger'].append(dict(id='C',requirement='Other',state='VERIFIED',evidence_refs=['test.log'],tested_revision=B,next_action=None,blocker_or_na_reason=None)); self.assertEqual(governed(CLOSED,replace(O,remote_closed=True),obs=observation(completion_verified=True),pair=(s,c)),'RECONCILE')
    def test_complete_verified(self): self.assertEqual(governed(CLOSED,replace(O,remote_closed=True,board_closed=True),obs=observation(completion_verified=True),pair=records('COMPLETE')),'COMPLETE')
    def test_progressive_alternative(self): self.assertEqual(decide(*records(),observation(resume_attempts=2,alternative_route_verified=True)).action,'ESCALATE_RECOVERY')
    def test_progressive_successor(self): self.assertEqual(decide(*records(),observation(activity='LOCKED',successor_attempts=2,alternative_route_verified=True)).action,'ESCALATE_RECOVERY')
    def test_locked_blocker_diagnostic(self): self.assertEqual(decide(*records('BLOCKED','MISSING_PREREQUISITE'),observation(activity='LOCKED',actionable_verified=False,recovery_diagnostic_verified=True)).action,'REQUEST_SUCCESSOR')
    def test_locked_blocker_no_diagnostic(self): self.assertEqual(decide(*records('BLOCKED','MISSING_PREREQUISITE'),observation(activity='LOCKED',actionable_verified=False)).action,'INSPECT')
    def test_full_lifecycle_simulated_effects(self):
        # Re-observe each modeled effect before asking the planner for another action.
        g=BACKLOG; actions=[]
        for next_g,expected in [(BASE,'SET_DEV_STATUS'),(replace(BASE,refs=TEST.refs),'PROMOTE_TEST'),(replace(TEST,test_verified=False),'SET_TEST_STATUS')]:
            actions.append(governed(g)); self.assertEqual(actions[-1],expected); g=next_g
        self.assertEqual(governed(g,replace(O,test_failed=True)),'RETURN_DEV')
        g=BASE; self.assertEqual(governed(g),'PROMOTE_TEST'); g=replace(BASE,refs=TEST.refs); self.assertEqual(governed(g),'SET_TEST_STATUS')
        g=TEST; self.assertEqual(governed(g),'SET_RELEASE_GATE_STATUS'); g=APPROVED; self.assertEqual(governed(g),'PROMOTE_PROD')
        g=replace(APPROVED,refs=PROD.refs); self.assertEqual(governed(g),'SET_PROD_STATUS'); g=PROD; self.assertEqual(governed(g),'RECONCILE_DEPLOYMENT')
        g=replace(PROD,production_verified=True,deployed_candidate=CAND); self.assertEqual(governed(g),'SET_MASTER_SYNC_STATUS'); g=SYNC; self.assertEqual(governed(g),'SYNC_MASTER')
        g=ALIGNED; self.assertEqual(governed(g,pair=evidence_pair()),'CLOSE_TICKET'); g=replace(g,closure_confirmed=True); self.assertEqual(governed(g,replace(O,remote_closed=True,board_closed=True),pair=evidence_pair()),'SET_CLOSED_STATUS')
        self.assertEqual(governed(CLOSED,replace(O,remote_closed=True,board_closed=True),obs=observation(completion_verified=True),pair=records('COMPLETE')),'COMPLETE')

class QueueV11(unittest.TestCase):
    a=QueueItem('org/repo','1',True,True,1,stage='DEV'); b=QueueItem('org/repo','2',True,True,2,stage='DEV')
    def choose(self, items, **kw): return select(items,**({'queue_authority_current':True}|kw))
    def test_priority(self): self.assertEqual(self.choose([self.a,self.b]).item,self.b)
    def test_next_after_close(self): self.assertEqual(self.choose([self.a,replace(self.b,closed_verified=True,stage='CLOSED',issue_closed=True,board_closed=True,closure_kind='FULL')]).item,self.a)
    def test_complete(self): self.assertEqual(self.choose([replace(self.a,closed_verified=True,stage='CLOSED',issue_closed=True,board_closed=True,closure_kind='FULL')]).action,'QUEUE_COMPLETE')
    def test_deferred(self): self.assertEqual(self.choose([replace(self.a,deferred=True)]).action,'REASSESS_EXTERNAL_DEPENDENCY')
    def test_other_work(self): self.assertEqual(self.choose([replace(self.b,deferred=True),self.a]).item,self.a)
    def test_revisit(self): self.assertEqual(self.choose([replace(self.b,deferred=True,prerequisite_changed=True),self.a]).item.ticket,'2')
    def test_no_duplicate(self): self.assertEqual(self.choose([self.a,self.a]).action,'RECONCILE')
    def test_no_ownership_steal(self): self.assertEqual(self.choose([replace(self.b,owned_elsewhere=True),self.a]).item,self.a)
    def test_pause(self): self.assertEqual(self.choose([replace(self.a,paused=True)]).action,'REASSESS_EXTERNAL_DEPENDENCY')
    def test_no_unassigned(self): self.assertEqual(self.choose([replace(self.b,authorized=False),self.a]).item,self.a)
    def test_stop(self): self.assertEqual(self.choose([self.a],stop_requested=True).action,'STOP')
    def test_pending(self): self.assertEqual(self.choose([self.a],active_or_pending=True).action,'OBSERVE')
    def test_authority(self): self.assertEqual(self.choose([self.a],queue_authority_current=False).action,'HOLD')
