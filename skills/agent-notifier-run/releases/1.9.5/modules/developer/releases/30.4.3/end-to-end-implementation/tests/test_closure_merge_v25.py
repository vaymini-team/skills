import unittest
from dataclasses import replace
from controller.closure_focus import ClosureObservation, EvidenceRead, closure_gate, retrieval_gate, guard_direct_work
from controller.merge_safety import merge_gate
from controller.execution import execute_cycle
from controller.queue_policy import QueueItem
from test_delivery_v23 import invoke, review, snapshot
from test_execution_v20 import adapter, merge_for
from test_governance import BASE, TEST, A, B, C

class ClosureFirst(unittest.TestCase):
    g=BASE
    def obs(self,**kw):
        return replace(ClosureObservation(self.g.repository,self.g.ticket,self.g.candidate,True,'B: acceptance behavior','evidence/log#check','RUN_REQUIRED_CHECKS',True,requirement_id='B'),**kw)
    def test_missing_closure_path(self):
        self.assertEqual(invoke(review=review(BASE,required_checks_missing=True),closure=None).action,'CHECK_CLOSURE_PATH')
    def test_valid_necessary_test(self):
        self.assertEqual(invoke(review=review(BASE,required_checks_missing=True),closure=self.obs()).action,'RUN_REQUIRED_CHECKS')
    def test_wrong_candidate(self):
        self.assertEqual(invoke(review=review(BASE,required_checks_missing=True),closure=self.obs(candidate=None)).action,'CHECK_CLOSURE_PATH')
    def test_no_work_without_named_criterion(self):
        self.assertEqual(closure_gate(BASE.repository,BASE.ticket,BASE.candidate,'RUN_REQUIRED_CHECKS',self.obs(requirement='')),'CHECK_CLOSURE_PATH')
    def test_blocker_first(self):
        o=self.obs(advances_delivery=False,blocker='board access',remedy_remaining=True)
        self.assertEqual(invoke(review=review(BASE,required_checks_missing=True),closure=o).action,'DISCOVER_DELIVERY_RECOVERY')
    def test_blocked_work_deferral(self):
        t=QueueItem('other/repo','next',True,True,stage='TEST')
        q=snapshot(TEST,t); o=replace(self.obs(advances_delivery=False,blocker='required external runtime',independent_work=True),repository=TEST.repository,ticket=TEST.ticket,candidate=TEST.candidate)
        self.assertEqual(invoke(TEST,queue=q,review=review(TEST,required_checks_missing=True),closure=o).action,'RECORD_TICKET_DEFERRAL')
        q=replace(q,items=(replace(q.items[0],deferred=True),t))
        self.assertEqual(invoke(TEST,queue=q,review=review(TEST,required_checks_missing=True),closure=o).action,'SWITCH_TO_PRIORITY_TICKET')
    def test_direct_guard_preserves_review(self):
        self.assertEqual(guard_direct_work(BASE,None,'TEST',self.obs(),test_authorized=True).action,'INSPECT_TICKET_CODE')
    def test_direct_guard_rejects_unnecessary_test(self):
        self.assertEqual(guard_direct_work(BASE,review(BASE),'TEST',self.obs(),test_authorized=True).action,'NO_TEST')
    def test_direct_guard_requires_closure_purpose(self):
        self.assertEqual(guard_direct_work(BASE,review(BASE,required_checks_missing=True),'TEST',None,test_authorized=True).action,'CHECK_CLOSURE_PATH')
    def test_direct_guard_accepts_necessary_test(self):
        self.assertEqual(guard_direct_work(BASE,review(BASE,required_checks_missing=True),'TEST',self.obs(),ledger=[{'id':'B','state':'TODO'}],test_authorized=True).action,'ALLOW')
    def test_material_fix_needs_purpose(self):
        self.assertEqual(invoke(review=review(BASE,finding='MATERIAL',finding_evidence='confirmed failure'),closure=self.obs()).action,'REASSESS_DELIVERY_ACTION')

class TokenBudget(unittest.TestCase):
    r=EvidenceRead('issue','acceptance criterion','current body section',revision='sha',estimated_output_tokens=400)
    def test_scoped_read(self): self.assertEqual(retrieval_gate(self.r),'READ_TARGETED')
    def test_cache(self): self.assertEqual(retrieval_gate(replace(self.r,cached_current=True)),'REUSE_CACHED_EVIDENCE')
    def test_broad_read(self): self.assertEqual(retrieval_gate(replace(self.r,broad=True)),'NARROW_QUERY')
    def test_large_necessary_read_paged(self): self.assertEqual(retrieval_gate(replace(self.r,broad=True,broad_necessary=True,estimated_output_tokens=10000)),'FILTER_OR_PAGE_OUTPUT')
    def test_unknown_size(self): self.assertEqual(retrieval_gate(replace(self.r,estimated_output_tokens=None)),'FILTER_OR_PAGE_OUTPUT')
    def test_no_purpose(self): self.assertEqual(retrieval_gate(replace(self.r,purpose='')),'NARROW_QUERY')

class SafeMerges(unittest.TestCase):
    def setUp(self):
        self.d=invoke(); self.o=merge_for(self.d)
    def gate(self,o): return merge_gate(BASE.repository,BASE.ticket,'DEV','TEST',B,o)
    def dispatch(self,o):
        a=adapter();execute_cycle(a,self.d,merge=o);return a.execute_allowed.call_args.args[1]
    def test_missing_merge_observation_blocks_promotion(self): self.assertEqual(self.dispatch(None).action,'CHECK_MERGE_SAFETY')
    def test_pinned_candidate_in_newer_dev(self):
        self.assertEqual(self.o.source_head,C)
        self.assertEqual(self.dispatch(self.o).action,'PROMOTE_TEST')
        self.assertEqual(self.dispatch(self.o).merge_evidence,self.o)
    def test_changed_ref(self): self.assertEqual(self.dispatch(replace(self.o,target_head='e'*40,merge_base='e'*40)).action,'CHECK_MERGE_SAFETY')
    def test_concurrent_work_not_preserved(self): self.assertEqual(self.gate(replace(self.o,concurrent_work_preserved=False)),'CHECK_MERGE_SAFETY')
    def test_dirty_work_not_preserved(self): self.assertEqual(self.gate(replace(self.o,workspace_preserved=False)),'CHECK_MERGE_SAFETY')
    def test_conflict_unresolved(self): self.assertEqual(self.gate(replace(self.o,conflicts_present=True)),'RECONCILE_MERGE_CONFLICTS')
    def test_resolved_conflict_still_not_direct_test_merge(self): self.assertEqual(self.gate(replace(self.o,conflicts_present=True,conflicts_resolved=True,resolution_reviewed=True,fast_forward=False)),'RECONCILE_PROMOTION')
    def test_missing_checks(self): self.assertEqual(self.gate(replace(self.o,checks_verified=False)),'VERIFY_MERGED_CANDIDATE')
    def test_dev_conflict_requires_review_and_new_approval(self):
        o=replace(self.o,source='DEV',target='DEV',fast_forward=False,conflicts_present=True,conflicts_resolved=True,resolution_reviewed=False)
        def gate(x): return merge_gate(BASE.repository,BASE.ticket,'DEV','DEV',B,x)
        self.assertEqual(gate(o),'RECONCILE_MERGE_CONFLICTS')
        o=replace(o,resolution_reviewed=True,result_contains_both_heads=True)
        self.assertEqual(gate(o),'RECONCILE_MERGED_CANDIDATE')
        self.assertEqual(gate(replace(o,changed_candidate_approved=True)),'ALLOW')
    def test_no_direct_dev_to_prod(self):
        self.assertEqual(merge_gate(BASE.repository,BASE.ticket,'DEV','PROD',B,replace(self.o,target='PROD')),'RECONCILE_PROMOTION')
