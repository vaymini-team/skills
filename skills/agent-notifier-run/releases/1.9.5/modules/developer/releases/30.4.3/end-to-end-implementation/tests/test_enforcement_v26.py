import unittest
from dataclasses import replace
from unittest.mock import Mock
from controller.execution import ExecutionDecision, execute_cycle, dispatch_one, queue_gate
from controller.closure_focus import ClosureObservation, EvidenceRead, closure_gate
from controller.evidence_retrieval import read_page
from controller.delivery_progress import Progress, assess_progress, ClosureReceipt, closure_counts
from test_execution_v20 import adapter, push_fixture
from test_delivery_v18 import C, Q
from test_governance import BASE
from test_delivery_v23 import invoke, review

class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.c,self.m=push_fixture(C,BASE.repository,BASE.ticket)
        self.d=ExecutionDecision('CONTINUE_LIFECYCLE',repository=BASE.repository,ticket=BASE.ticket)
    def actual(self,d=None,c=None,m=None):
        a=adapter(); execute_cycle(a,d or self.d,cadence=c or self.c,merge=m); return a.execute_allowed.call_args.args[1]
    def test_push_requires_observation(self): self.assertEqual(self.actual().action,'CHECK_MERGE_SAFETY')
    def test_push_binds_exact_heads(self): self.assertEqual(self.actual(m=self.m).action,'PUSH_VERIFIED_INCREMENT')
    def test_push_rejects_stale_target(self): self.assertEqual(self.actual(m=replace(self.m,target_head='e'*40,merge_base='e'*40)).action,'CHECK_MERGE_SAFETY')
    def test_push_rejects_missing_review(self): self.assertEqual(self.actual(m=replace(self.m,contents_reviewed=False)).action,'CHECK_MERGE_SAFETY')
    def test_push_rejects_unresolved_conflict(self): self.assertEqual(self.actual(m=replace(self.m,fast_forward=False,conflicts_present=True)).action,'RECONCILE_MERGE_CONFLICTS')
    def test_recovery_can_publish_when_verified_safe(self):
        d=replace(self.d,action='EXECUTE_RECOVERY_STEP'); c=replace(self.c,recovery_publication_safe=True)
        self.assertEqual(self.actual(d,c,self.m).action,'PUSH_VERIFIED_INCREMENT')
    def test_recovery_without_clearance_cannot_publish(self): self.assertEqual(self.actual(replace(self.d,action='EXECUTE_RECOVERY_STEP'),self.c,self.m).action,'EXECUTE_RECOVERY_STEP')
    def test_recovery_wrong_scope_cannot_publish(self):
        d=replace(self.d,action='EXECUTE_RECOVERY_STEP',ticket='other'); c=replace(self.c,recovery_publication_safe=True)
        self.assertEqual(self.actual(d,c,self.m).action,'EXECUTE_RECOVERY_STEP')
    def test_non_fast_forward_requires_both_histories(self):
        from controller.merge_safety import merge_gate
        m=replace(self.m,fast_forward=False,changed_candidate_approved=True)
        self.assertEqual(merge_gate(BASE.repository,BASE.ticket,'DEV','DEV',m.result_head,m),'CHECK_MERGE_SAFETY')
    def test_raw_dispatch_is_guarded(self):
        a=adapter(); dispatch_one(a,replace(self.d,action='PUSH_VERIFIED_INCREMENT')); self.assertEqual(a.execute_allowed.call_args.args[1].action,'CHECK_MERGE_SAFETY')
    def test_historical_master_requires_newer_verified_prod(self):
        d=replace(self.d,action='RECONCILE_CURRENT_MASTER',expected_source_head=self.m.source_head,expected_target_head=self.m.target_head,publication_revision=self.m.source_head)
        m=replace(self.m,source='PROD',target='MASTER')
        c=replace(self.c,verified_unpushed=False)
        self.assertEqual(self.actual(d,c,m).action,'RECONCILE_CURRENT_MASTER')
        self.assertEqual(self.actual(replace(d,publication_revision='f'*40),c,m).action,'CHECK_MERGE_SAFETY')
    def test_queue_master_plan_uses_current_prod(self):
        repo,o=Q.releases[0]; q=replace(Q,releases=((repo,replace(o,target_revision='a'*40,prod_revision='b'*40,deployed_revision='b'*40,master_revision='c'*40,prod_relation='CONTAINS',target_functionality_verified=True)),))
        d=queue_gate(q); self.assertEqual(d.action,'RECONCILE_MASTER'); self.assertEqual(d.publication_revision,'b'*40)
    def test_no_direct_dev_integration_without_guard(self):
        a=adapter(); dispatch_one(a,replace(self.d,action='PUBLISH_DEV_INTEGRATION')); self.assertEqual(a.execute_allowed.call_args.args[1].action,'CHECK_MERGE_SAFETY')

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.a=Mock();self.a.authorize_evidence_read.return_value=True;self.a.capture_targeted_evidence.return_value='raw:1'
        self.raw='abc\n日本語' * 1000
        self.a.read_evidence_chunk.side_effect=lambda req,ref,offset,n:(self.raw[offset:offset+n],offset+n<len(self.raw))
        self.r=EvidenceRead('issue','acceptance','criterion B',revision='abc',estimated_output_tokens=4000)
    def test_pages_preserve_all_unicode_evidence(self):
        p=read_page(self.a,self.r,byte_budget=100); parts=[p.text]
        self.assertLessEqual(len(p.text.encode()),100)
        while p.next_offset is not None:
            p=read_page(self.a,self.r,offset=p.next_offset,evidence_ref=p.evidence_ref,byte_budget=100);parts.append(p.text);self.assertLessEqual(len(p.text.encode()),100)
        self.assertEqual(''.join(parts),self.raw); self.a.capture_targeted_evidence.assert_called_once()
    def test_access_denied(self):
        self.a.authorize_evidence_read.return_value=False; self.assertEqual(read_page(self.a,self.r).action,'RECONCILE_EVIDENCE_ACCESS');self.a.capture_targeted_evidence.assert_not_called()
    def test_broad_unnecessary_never_reads(self):
        self.assertEqual(read_page(self.a,replace(self.r,broad=True)).action,'NARROW_QUERY');self.a.capture_targeted_evidence.assert_not_called()
    def test_cache_does_not_capture_again(self):
        self.assertEqual(read_page(self.a,replace(self.r,cached_current=True)).action,'REUSE_CACHED_EVIDENCE');self.a.capture_targeted_evidence.assert_not_called()
    def test_reject_unbound_offset(self): self.assertEqual(read_page(self.a,self.r,offset=4).action,'RECONCILE_EVIDENCE_REFERENCE')

class DeliveryTests(unittest.TestCase):
    def test_agent_attribution(self):
        own=('r','1'); other=('r','2'); old=('r','3'); x=ClosureReceipt(*own,'assignment','agent','op',True,True,True,True,closure_kind="FULL")
        self.assertEqual(closure_counts([own,other,old],[old],[own,other,old],[x],assignment_id='assignment',actor='agent'),(1,1))
        self.assertEqual(closure_counts([own,other],[],[own,other],[replace(x,actor='other')],assignment_id='assignment',actor='agent'),(0,2))
    def test_no_duplicate_or_inconsistent_receipt_credit(self):
        x=ClosureReceipt('r','1','assignment','agent','op',True,True,True,True,closure_kind="FULL")
        args=([('r','1'),('r','2')],[],[('r','1'),('r','2')])
        self.assertEqual(closure_counts(*args,[x,x],assignment_id='assignment',actor='agent'),(1,1))
        self.assertEqual(closure_counts(*args,[x,replace(x,ticket='2')],assignment_id='assignment',actor='agent'),(0,2))
    def test_unchanged_exhausted_blocker_defers(self):
        p=Progress(verified=True,feasibility_checked=True,viable_delivery_path=False,remedies_remaining=True,independent_work=True,blocker_fingerprint='A',exhausted_fingerprint='A')
        self.assertEqual(assess_progress(p),'CONTINUE_OTHER_WORK');self.assertEqual(assess_progress(replace(p,alternative_method_verified=True)),'DISCOVER_DELIVERY_RECOVERY')
    def test_closure_requires_actual_ledger_id(self):
        o=ClosureObservation(BASE.repository,BASE.ticket,BASE.candidate,True,'invented criterion','evidence','RUN_REQUIRED_CHECKS',True,requirement_id='not-in-ledger')
        self.assertEqual(invoke(review=review(BASE,required_checks_missing=True),closure=o).action,'CHECK_CLOSURE_PATH')
    def test_verified_criterion_not_retested(self):
        o=ClosureObservation('r','t',None,True,'criterion','evidence','RUN_REQUIRED_CHECKS',True,requirement_id='B')
        self.assertEqual(closure_gate('r','t',None,'RUN_REQUIRED_CHECKS',o,ledger=[{'id':'B','state':'VERIFIED'}]),'CHECK_CLOSURE_PATH')
    def test_blocked_work_requires_reusable_evidence(self):
        o=ClosureObservation('r','t',None,True,'criterion','evidence','RUN_REQUIRED_CHECKS',True,blocker='runtime unavailable',independent_work=True,requirement_id='B')
        self.assertEqual(closure_gate('r','t',None,'RUN_REQUIRED_CHECKS',o), 'CONTINUE_OTHER_WORK')
        self.assertEqual(closure_gate('r','t',None,'RUN_REQUIRED_CHECKS',replace(o,reusable_evidence_verified=True)), 'ALLOW')
