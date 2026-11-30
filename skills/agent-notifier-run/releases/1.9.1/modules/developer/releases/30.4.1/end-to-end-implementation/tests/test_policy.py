import unittest
from dataclasses import replace
from copy import deepcopy
from controller.policy import Observation, decide, validate_pair, VALIDATORS


def records(state='IMPLEMENTING', reason='NONE'):
    active=state in ('INITIALIZING','IMPLEMENTING','VERIFYING','CHECKPOINTING','INTEGRATING','DELIVERING','RECOVERING')
    complete=state=='COMPLETE'; next_action='Implement fix B' if active else None
    common=dict(schema_version=5,task_id='ticket-1',session_id='s1',owner_generation=1,sequence=5,state=state,reason=reason,next_action=next_action,checkpoint_ref='local/state.json')
    status=dict(common, remaining_requirement_ids=[] if complete else ['B'],actionable_work_remaining=active,evidence_refs=['test.log'],prerequisite='missing resource' if state in ('BLOCKED','WAITING_APPROVAL','INTERRUPTED') else None)
    cp=dict(common,updated_at=None,original_request='Fix A and B',original_task_ref='ticket-1',authority_ref='user-1',permissions={k:'YES' for k in ('edit','commit','push','pr','merge','close','deploy','message','checkpoint','replacement_session','billable_work')},scope_constraints=[],repository='test/repo',workspace='/test',branch='dev',base_revision='abc',head_revision='def',working_tree='CLEAN',recoverable_changes_ref=None,remote_delivery_state=None,ledger=[dict(id='B',requirement='Fix B',state='VERIFIED' if complete else 'TODO',evidence_refs=['test.log'] if complete else [],tested_revision='def' if complete else None,next_action=next_action,blocker_or_na_reason=None)],operations=[],blockers=['missing resource'] if state in ('BLOCKED','WAITING_APPROVAL','INTERRUPTED') else [],last_confirmed_action='Fix A committed',retry_counts={},interruption_id='int1' if state=='INTERRUPTED' else None)
    return status,cp

def observation(**kw):
    return replace(Observation('ticket-1','s1',1,5,'ENDED',authority_current=True,actionable_verified=True,quota_permits=True,same_session_resume_supported=True,replacement_supported=True,replacement_authorized=True,old_owner_fenced=True,checkpoint_accessible=True),**kw)

def op(outcome='UNKNOWN'):
    return dict(id='op1',intent='push',target='dev',preconditions=[],outcome=outcome,evidence_refs=[] if outcome=='UNKNOWN' else ['git.log'])

class PolicyTests(unittest.TestCase):
    def test_schemas(self):
        for v in VALIDATORS.values(): v.check_schema(v.schema)
    def test_valid_active(self): self.assertEqual(validate_pair(*records()),[])
    def test_valid_complete(self): self.assertEqual(validate_pair(*records('COMPLETE')),[])
    def test_no_action(self):
        s,c=records();s['next_action']=None;self.assertTrue(validate_pair(s,c))
    def test_whitespace(self):
        s,c=records();s['next_action']=c['next_action']='  \t';self.assertTrue(validate_pair(s,c))
    def test_empty_remaining(self):
        s,c=records();s['remaining_requirement_ids']=[];self.assertTrue(validate_pair(s,c))
    def test_false_active(self):
        s,c=records();s['actionable_work_remaining']=False;self.assertTrue(validate_pair(s,c))
    def test_empty_ledger(self):
        s,c=records('COMPLETE');c['ledger']=[];self.assertTrue(validate_pair(s,c))
    def test_all_na(self):
        s,c=records('COMPLETE');c['ledger'][0].update(state='N/A',blocker_or_na_reason='out of scope');self.assertTrue(validate_pair(s,c))
    def test_unknown_complete_operation(self):
        s,c=records('COMPLETE');c['operations']=[op()];self.assertTrue(validate_pair(s,c))
    def test_complete_dirty(self):
        s,c=records('COMPLETE');c['working_tree']='DIRTY';self.assertTrue(validate_pair(s,c))
    def test_bad_block_reason(self): self.assertTrue(validate_pair(*records('BLOCKED','NONE')))
    def test_bad_pause_reason(self): self.assertTrue(validate_pair(*records('PAUSED','NONE')))
    def test_bad_approval_reason(self): self.assertTrue(validate_pair(*records('WAITING_APPROVAL','CRASH')))
    def test_bad_cancel_reason(self): self.assertTrue(validate_pair(*records('CANCELLED','NONE')))
    def test_wrong_ledger_ids(self):
        s,c=records();s['remaining_requirement_ids']=['C'];self.assertTrue(validate_pair(s,c))
    def test_duplicate_ledger(self):
        s,c=records();c['ledger'].append(deepcopy(c['ledger'][0]));self.assertTrue(validate_pair(s,c))
    def test_duplicate_ops(self):
        s,c=records();c['operations']=[op(),op()];self.assertTrue(validate_pair(s,c))
    def test_confirmed_no_evidence(self):
        s,c=records();x=op('CONFIRMED_SUCCESS');x['evidence_refs']=[];c['operations']=[x];self.assertTrue(validate_pair(s,c))
    def test_pair_mismatch(self):
        s,c=records();c['sequence']=6;self.assertTrue(validate_pair(s,c))
    def test_retry_negative(self):
        s,c=records();c['retry_counts']={'op':-1};self.assertTrue(validate_pair(s,c))
    def test_unknown_permission(self):
        s,c=records();c['permissions']['commit']='MAYBE';self.assertTrue(validate_pair(s,c))
    def test_unknown_op(self):
        s,c=records();c['operations']=[op()];self.assertEqual(decide(s,c,observation()).action,'RECONCILE')
    def test_reconciled_op(self):
        s,c=records();c['operations']=[op('CONFIRMED_SUCCESS')];self.assertEqual(decide(s,c,observation()).action,'REQUEST_RESUME')
    def test_replacement_unknown_op(self):
        s,c=records('INTERRUPTED','HARD_CONVERSATION_LIMIT');c['operations']=[op()];d=decide(s,c,observation(activity='LOCKED'));self.assertEqual(d.action,'REQUEST_SUCCESSOR');self.assertIn('reconcile',d.reason)
    def test_replacement_permission_no(self):
        s,c=records();c['permissions']['replacement_session']='NO';self.assertEqual(decide(s,c,observation(activity='LOCKED')).action,'MANUAL_RECOVERY')

# Individual deterministic simulation cases (not live agent tests).
scenarios=[
 ('resume_commit','IMPLEMENTING','NONE',{},'REQUEST_RESUME'),
 ('resume_verify','VERIFYING','NONE',{},'REQUEST_RESUME'),
 ('resume_checkpoint','CHECKPOINTING','NONE',{},'REQUEST_RESUME'),
 ('resume_integration','INTEGRATING','NONE',{},'REQUEST_RESUME'),
 ('resume_delivery','DELIVERING','NONE',{},'REQUEST_RESUME'),
 ('resume_recovery','RECOVERING','NONE',{},'REQUEST_RESUME'),
 ('busy','IMPLEMENTING','NONE',{'activity':'BUSY'},'OBSERVE'),
 ('busy_due','IMPLEMENTING','NONE',{'activity':'BUSY','checkpoint_due':True},'OBSERVE'),
 ('unknown','IMPLEMENTING','NONE',{'activity':'UNKNOWN'},'OBSERVE'),
 ('stall','IMPLEMENTING','NONE',{'activity':'UNKNOWN','stall_threshold_reached':True},'INSPECT'),
 ('stop','IMPLEMENTING','NONE',{'stop_requested':True},'STOP'),
 ('authority','IMPLEMENTING','NONE',{'authority_current':False},'HOLD'),
 ('pause','PAUSED','USER_PAUSE',{'activity':'LOCKED'},'STOP'),
 ('cancel','CANCELLED','USER_CANCEL',{'activity':'LOCKED'},'STOP'),
 ('verified_complete','COMPLETE','NONE',{'completion_verified':True},'COMPLETE'),
 ('false_complete','COMPLETE','NONE',{},'RECONCILE'),
 ('complete_locked','COMPLETE','NONE',{'activity':'LOCKED','completion_verified':True},'COMPLETE'),
 ('locked','INTERRUPTED','HARD_CONVERSATION_LIMIT',{'activity':'LOCKED'},'REQUEST_SUCCESSOR'),
 ('lost','INTERRUPTED','CRASH',{'activity':'LOST'},'REQUEST_SUCCESSOR'),
 ('locked_no_fence','INTERRUPTED','HARD_CONVERSATION_LIMIT',{'activity':'LOCKED','old_owner_fenced':False},'MANUAL_RECOVERY'),
 ('locked_no_auth','IMPLEMENTING','NONE',{'activity':'LOCKED','replacement_authorized':False},'MANUAL_RECOVERY'),
 ('locked_no_support','IMPLEMENTING','NONE',{'activity':'LOCKED','replacement_supported':False},'MANUAL_RECOVERY'),
 ('locked_no_checkpoint','IMPLEMENTING','NONE',{'activity':'LOCKED','checkpoint_accessible':False},'MANUAL_RECOVERY'),
 ('successor_budget','INTERRUPTED','CRASH',{'activity':'LOST','successor_attempts':2},'INSPECT'),
 ('resume_budget','IMPLEMENTING','NONE',{'resume_attempts':2},'INSPECT'),
 ('quota','INTERRUPTED','QUOTA_LIMIT',{'activity':'LOCKED'},'SUSPEND'),
 ('quota_unknown','IMPLEMENTING','NONE',{'quota_permits':False},'SUSPEND'),
 ('retry_after','IMPLEMENTING','NONE',{'retry_after_pending':True},'SUSPEND'),
 ('blocked','BLOCKED','MISSING_PREREQUISITE',{'actionable_verified':False},'HOLD'),
 ('approval','WAITING_APPROVAL','APPROVAL_REQUIRED',{'actionable_verified':False},'HOLD'),
 ('blocked_with_action','BLOCKED','MISSING_PREREQUISITE',{},'REQUEST_RESUME'),
 ('stale_generation','IMPLEMENTING','NONE',{'generation':2},'RECONCILE'),
 ('stale_sequence','IMPLEMENTING','NONE',{'minimum_sequence':6},'RECONCILE'),
 ('foreign_task','IMPLEMENTING','NONE',{'task_id':'other'},'RECONCILE'),
 ('foreign_session','IMPLEMENTING','NONE',{'session_id':'other'},'RECONCILE'),
 ('pending_dispatch','IMPLEMENTING','NONE',{'dispatch_pending':True},'OBSERVE'),
 ('checkpoint_due','IMPLEMENTING','NONE',{'checkpoint_due':True},'REQUEST_CHECKPOINT'),
 ('no_action_evidence','IMPLEMENTING','NONE',{'actionable_verified':False},'INSPECT'),
 ('no_resume_support','IMPLEMENTING','NONE',{'same_session_resume_supported':False},'MANUAL_RECOVERY'),
 ('unreconciled_interrupt','INTERRUPTED','CONTEXT_LIMIT',{},'HOLD'),
 ('ownership_lost','INTERRUPTED','OWNERSHIP_LOST',{'activity':'LOST'},'HOLD'),
 ('invalid_observation','IMPLEMENTING','NONE',{'activity':'MADE_UP'},'HOLD'),
]
def make_test(state,reason,kw,expected):
    def test(self): self.assertEqual(decide(*records(state,reason),observation(**kw)).action,expected)
    return test
for name,state,reason,kw,expected in scenarios:
    setattr(PolicyTests,'test_sim_'+name,make_test(state,reason,kw,expected))
