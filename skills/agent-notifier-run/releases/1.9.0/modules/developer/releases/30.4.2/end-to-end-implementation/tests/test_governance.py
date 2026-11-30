import unittest
from dataclasses import replace
from pathlib import Path
import json
from jsonschema import Draft202012Validator
from controller.branch_policy import Candidate, Governance, dev_write, promotion, deploy, closure, assignment_complete
from controller.lifecycle_policy import transition
from controller.governed import decide_governed
from test_policy import records, observation, op

A='a'*40; B='b'*40; C='c'*40; D='d'*64
CAND=Candidate(B,('ticket-1','ticket-2'),'sha256:'+D)
BASE=Governance('sample','test/repo','ticket-1','owner','DEV','FULL',policy_source='approved/policy',policy_digest=D,policy_current=True,authority_current=True,owner_current=True,mapping_verified=True,permissions=frozenset(('edit','commit','push','merge','promote_test','promote_prod','deploy','sync_master','close','update_ticket')),refs={'sample-dev':C,'sample-test':A,'sample-prod':A,'master':A},candidate=CAND,dev_verified=True,candidate_contents_approved=True,sync_verified=True,integration_owner_current=True,requirements_verified=True,review_mode='SELF_ALLOWED',review_kind='INDEPENDENT',review_candidate=CAND,review_coverage_verified=True)
TEST=replace(BASE,stage='TEST',refs={**BASE.refs,'sample-test':B},test_verified=True)
APPROVED=replace(TEST,stage='AWAITING_RELEASE_APPROVAL',approval_current=True,approval_candidate=CAND,approval_target='sample-prod')
PROD=replace(APPROVED,stage='PROD',refs={**APPROVED.refs,'sample-prod':B})
SYNC=replace(PROD,stage='MASTER_SYNC',production_verified=True,deployed_candidate=CAND)
ALIGNED=replace(SYNC,refs={**SYNC.refs,'master':B})
CLOSED=replace(ALIGNED,stage='CLOSED',closure_confirmed=True)

def prom(g,source='sample-dev',target='sample-test',revision=B,expected=A,**kw):
    return promotion(g,source,target,revision,expected,**({'source_contains_candidate':True,'fast_forward':True}|kw)).allowed

def sidecar(g,cp):
    return dict(task_id=cp['task_id'],session_id=cp['session_id'],owner_generation=cp['owner_generation'],sequence=cp['sequence'],policy_source=g.policy_source,policy_version=g.policy_version,policy_digest=g.policy_digest,repository=g.repository,ticket=g.ticket,owner=g.owner,stage=g.stage,boundary=g.boundary,candidate_revision=g.candidate.revision if g.candidate else None,artifact=g.candidate.artifact if g.candidate else None,candidate_tickets=list(g.candidate.tickets) if g.candidate else [])

class GovernanceTests(unittest.TestCase):
    def test_new_schemas(self):
        for name in ('global-policy','ticket-lifecycle','release-candidate','governance-checkpoint'):
            Draft202012Validator.check_schema(json.loads((Path(__file__).resolve().parents[1]/'schemas'/f'{name}.schema.json').read_text()))
    def test_development(self): self.assertTrue(dev_write(BASE,'sample-dev','edit').allowed)
    def test_protected(self):
        for branch in ('sample-test','sample-prod','master','feature/x'):
            with self.subTest(branch=branch): self.assertFalse(dev_write(BASE,branch,'edit').allowed)
    def test_no_branch_creation(self): self.assertFalse(dev_write(BASE,'sample-dev','create_branch').allowed)
    def test_no_permission(self): self.assertFalse(dev_write(replace(BASE,permissions=frozenset()),'sample-dev','commit').allowed)
    def test_no_owner(self): self.assertFalse(dev_write(replace(BASE,owner_current=False),'sample-dev','commit').allowed)
    def test_unsynced(self): self.assertFalse(dev_write(replace(BASE,sync_verified=False),'sample-dev','edit').allowed)
    def test_integration_owner(self): self.assertFalse(dev_write(replace(BASE,integration_owner_current=False),'sample-dev','push').allowed)
    def test_stale_policy(self): self.assertFalse(prom(replace(BASE,policy_current=False)))
    def test_stale_version(self): self.assertFalse(prom(replace(BASE,policy_version='5.0.0')))
    def test_bad_digest(self): self.assertFalse(prom(replace(BASE,policy_digest='bad')))
    def test_stop(self): self.assertFalse(prom(replace(BASE,stopped=True)))
    def test_uncertain_operation(self): self.assertFalse(prom(replace(BASE,unknown_operation=True)))
    def test_dev_test_pinned(self): self.assertTrue(prom(BASE))  # DEV tip C, candidate B
    def test_no_moving_tip(self): self.assertFalse(prom(BASE,revision=C))
    def test_unapproved_bundle(self): self.assertFalse(prom(replace(BASE,candidate_contents_approved=False)))
    def test_other_ticket(self): self.assertFalse(prom(replace(BASE,candidate=Candidate(B,('other',)))))
    def test_duplicate_tickets(self): self.assertFalse(prom(replace(BASE,candidate=Candidate(B,('ticket-1','ticket-1')))))
    def test_no_dev_tests(self): self.assertFalse(prom(replace(BASE,dev_verified=False)))
    def test_stale_ref(self): self.assertFalse(prom(BASE,expected=C))
    def test_nonfastforward(self): self.assertFalse(prom(BASE,fast_forward=False))
    def test_unreachable(self): self.assertFalse(prom(BASE,source_contains_candidate=False))
    def test_skip_test(self): self.assertFalse(prom(BASE,target='sample-prod'))
    def test_dev_boundary(self): self.assertFalse(prom(replace(BASE,boundary='DEV')))
    def test_test_boundary(self): self.assertFalse(prom(replace(APPROVED,boundary='TEST'),'sample-test','sample-prod'))
    def test_prod_promotion(self): self.assertTrue(prom(APPROVED,'sample-test','sample-prod'))
    def test_no_approval(self): self.assertFalse(prom(replace(APPROVED,approval_current=False),'sample-test','sample-prod'))
    def test_wrong_approval_target(self): self.assertFalse(prom(replace(APPROVED,approval_target='other'),'sample-test','sample-prod'))
    def test_wrong_artifact(self): self.assertFalse(prom(replace(APPROVED,approval_candidate=Candidate(B,CAND.tickets,None)),'sample-test','sample-prod'))
    def test_test_changed(self): self.assertFalse(prom(replace(APPROVED,refs={**APPROVED.refs,'sample-test':C}),'sample-test','sample-prod'))
    def test_deploy(self): self.assertTrue(deploy(PROD).allowed)
    def test_deploy_without_authority(self): self.assertFalse(deploy(replace(PROD,permissions=frozenset())).allowed)
    def test_deploy_wrong_ref(self): self.assertFalse(deploy(replace(PROD,refs={**PROD.refs,'sample-prod':C})).allowed)
    def test_master(self): self.assertTrue(prom(SYNC,'sample-prod','master'))
    def test_master_unverified(self): self.assertFalse(prom(replace(SYNC,production_verified=False),'sample-prod','master'))
    def test_master_wrong_deployment(self): self.assertFalse(prom(replace(SYNC,deployed_candidate=Candidate(B,CAND.tickets,None)),'sample-prod','master'))
    def test_close(self): self.assertTrue(closure(ALIGNED).allowed)
    def test_close_before_sync(self): self.assertFalse(closure(SYNC).allowed)
    def test_close_without_permission(self): self.assertFalse(closure(replace(ALIGNED,permissions=frozenset())).allowed)
    def test_close_in_dev(self): self.assertFalse(closure(BASE).allowed)
    def test_assignment_dev(self): self.assertTrue(assignment_complete(replace(BASE,boundary='DEV')).allowed)
    def test_assignment_test(self): self.assertTrue(assignment_complete(replace(TEST,boundary='TEST')).allowed)
    def test_assignment_full(self): self.assertTrue(assignment_complete(CLOSED).allowed)
    def test_full_not_closed(self): self.assertFalse(assignment_complete(ALIGNED).allowed)
    def test_original_requirements(self): self.assertFalse(assignment_complete(replace(CLOSED,requirements_verified=False)).allowed)
    def test_assign(self): self.assertTrue(transition(replace(BASE,stage='BACKLOG'),'DEV',assigned=True).allowed)
    def test_confirm_test(self): self.assertTrue(transition(replace(TEST,stage='DEV'),'TEST').allowed)
    def test_test_fail(self): self.assertTrue(transition(TEST,'DEV',test_failed=True).allowed)
    def test_no_new_ticket(self): self.assertFalse(transition(TEST,'DEV',test_failed=True,same_ticket=False).allowed)
    def test_test_pass(self): self.assertTrue(transition(TEST,'AWAITING_RELEASE_APPROVAL').allowed)
    def test_test_fail_no_pass(self): self.assertFalse(transition(TEST,'AWAITING_RELEASE_APPROVAL',test_failed=True).allowed)
    def test_prod_transition(self): self.assertTrue(transition(replace(PROD,stage='AWAITING_RELEASE_APPROVAL'),'PROD').allowed)
    def test_prod_failure(self): self.assertTrue(transition(PROD,'DEV',production_failed=True).allowed)
    def test_prod_verification(self): self.assertTrue(transition(replace(SYNC,stage='PROD'),'MASTER_SYNC').allowed)
    def test_close_transition(self): self.assertTrue(transition(replace(ALIGNED,closure_confirmed=True),'CLOSED').allowed)
    def test_unconfirmed_close(self): self.assertFalse(transition(ALIGNED,'CLOSED').allowed)
    def test_no_stage_skip(self): self.assertFalse(transition(BASE,'CLOSED').allowed)
    def test_governed_continue(self):
        s,c=records();self.assertEqual(decide_governed(s,c,observation(),BASE,sidecar(BASE,c),original_required_ids=['B']).action,'REQUEST_RESUME')
    def test_governed_missing_requirement(self):
        s,c=records();self.assertEqual(decide_governed(s,c,observation(),BASE,sidecar(BASE,c),original_required_ids=['A','B']).action,'RECONCILE')
    def test_governed_stale_stage(self):
        s,c=records();self.assertEqual(decide_governed(s,c,observation(),TEST,sidecar(BASE,c),original_required_ids=['B']).action,'RECONCILE')
    def test_governed_no_sidecar(self):
        s,c=records();self.assertEqual(decide_governed(s,c,observation(),BASE,None,original_required_ids=['B']).action,'RECONCILE')
    def test_governed_premature_complete(self):
        s,c=records('COMPLETE');self.assertEqual(decide_governed(s,c,observation(completion_verified=True),BASE,sidecar(BASE,c),original_required_ids=['B']).action,'RECONCILE')
    def test_governed_completed_boundary(self):
        g=replace(BASE,boundary='DEV');s,c=records('COMPLETE');self.assertEqual(decide_governed(s,c,observation(completion_verified=True),g,sidecar(g,c),original_required_ids=['B']).action,'COMPLETE')

    def test_governed_stale_generation(self):
        s,c=records();x=sidecar(BASE,c);x['owner_generation']=2;self.assertEqual(decide_governed(s,c,observation(),BASE,x,original_required_ids=['B']).action,'RECONCILE')
    def test_governed_unknown_operation_recovery(self):
        s,c=records('INTERRUPTED','HARD_CONVERSATION_LIMIT');c['operations']=[op()];g=replace(BASE,unknown_operation=True);self.assertEqual(decide_governed(s,c,observation(activity='LOCKED'),g,sidecar(g,c),original_required_ids=['B']).action,'REQUEST_SUCCESSOR')
    def test_governed_unknown_operation_not_journaled(self):
        s,c=records();g=replace(BASE,unknown_operation=True);self.assertEqual(decide_governed(s,c,observation(),g,sidecar(g,c),original_required_ids=['B']).action,'RECONCILE')
