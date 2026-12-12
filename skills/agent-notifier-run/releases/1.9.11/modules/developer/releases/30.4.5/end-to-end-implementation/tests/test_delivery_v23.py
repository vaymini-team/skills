import unittest
from dataclasses import replace
from controller.closure_focus import ClosureObservation
from controller.execution import Assignment, QueueSnapshot, decide_execution
from controller.queue_policy import QueueItem
from controller.review_policy import ReviewObservation, plan_review
from controller.delivery_progress import Progress, assess_progress
from controller.startup_policy import StartupSelection
from controller.recovery_policy import RecoveryContext
from controller.policy import ROOT
from test_governance import BASE, TEST, sidecar
from test_lifecycle_v11 import O
from test_policy import records, observation

PATHS=[ROOT/'SKILL.md',ROOT/'GLOBAL-DEVELOPMENT-POLICY.md']
PROGRESS=Progress(True,feasibility_checked=True,viable_delivery_path=True)

def snapshot(g,*other):
    items=(QueueItem(g.repository,g.ticket,True,True,stage=g.stage),)+other
    return QueueSnapshot(Assignment(tuple((i.repository,i.ticket) for i in items),verified=True),items,current_verified=True)

def review(g,**kw):
    return replace(ReviewObservation(g.repository,g.ticket,g.stage,'fp','fp',True,True,'NONE','',False,True,g.candidate,True),**kw)

def invoke(g=BASE,**kw):
    s,c=records(); o=kw.pop('observed',observation()); options=dict(selection=StartupSelection(o.task_id,o.session_id,True,'FAST',True),original_required_ids=['B'],lifecycle=O,recovery=RecoveryContext(o.task_id,o.session_id,o.generation,diagnosis_authorized=True),review=review(g),queue=snapshot(g),progress=PROGRESS,loaded_paths=PATHS)
    r=kw.get('review',options['review'])
    step=plan_review(g,r)
    options['closure']=ClosureObservation(g.repository,g.ticket,g.candidate,True,'required behavior','test evidence',step.action if step else '',True,requirement_id='B')
    return decide_execution(s,c,o,g,sidecar(g,c),**(options|kw))

class MinimumChangeDelivery(unittest.TestCase):
    def test_dev_verified_advances(self): self.assertEqual(invoke().action,'PROMOTE_TEST')
    def test_missing_stage_dev_evidence(self): self.assertEqual(invoke(replace(BASE,dev_verified=False)).action,'RECONCILE_CHECK_EVIDENCE')
    def test_missing_stage_test_evidence(self): self.assertEqual(invoke(replace(TEST,test_verified=False)).action,'RECONCILE_CHECK_EVIDENCE')
    def test_missing_check_run(self): self.assertEqual(invoke(review=review(BASE,required_checks_missing=True)).action,'RUN_REQUIRED_CHECKS')
    def test_material_defect_before_tests(self): self.assertEqual(invoke(review=review(BASE,finding='MATERIAL',finding_evidence='confirmed crash',required_checks_missing=True)).action,'FIX_MATERIAL_DEFECT')
    def test_minor_no_change(self): self.assertEqual(invoke(review=review(BASE,finding='MINOR')).action,'PROMOTE_TEST')
    def test_stale_candidate(self): self.assertEqual(invoke(review=review(BASE,candidate=None)).action,'INSPECT_TICKET_CODE')
    def test_reuse_dev_inspection_in_test(self): self.assertEqual(plan_review(TEST,review(BASE)).action,'ADVANCE_UNCHANGED')
    def test_no_cross_stage_without_binding(self): self.assertEqual(plan_review(TEST,review(BASE,candidate_binding_verified=False)).action,'INSPECT_TICKET_CODE')
    def test_record_review_not_repeat(self):
        g=replace(BASE,review_kind='NONE',review_coverage_verified=False)
        self.assertEqual(invoke(g,lifecycle=replace(O,review_work_authorized=True)).action,'RECORD_REVIEW_EVIDENCE')
    def test_unbound_review_reconcile(self):
        g=replace(BASE,review_kind='NONE',review_coverage_verified=False)
        self.assertEqual(invoke(g,lifecycle=replace(O,review_work_authorized=True),review=review(g,candidate_binding_verified=False)).action,'RECONCILE_REVIEW_EVIDENCE')
    def test_test_first_while_dev_active(self):
        t=QueueItem(BASE.repository,'ticket-2',True,True,stage='TEST')
        r=invoke(queue=snapshot(BASE,t)); self.assertEqual((r.action,r.ticket,r.candidate),('SWITCH_TO_PRIORITY_TICKET','ticket-2',None))
    def test_backlog_waits_for_test(self):
        g=replace(BASE,stage='BACKLOG'); t=QueueItem(BASE.repository,'ticket-2',True,True,stage='TEST')
        self.assertEqual(invoke(g,queue=snapshot(g,t)).action,'SWITCH_TO_PRIORITY_TICKET')
    def test_deferred_test_allows_dev(self):
        t=QueueItem(BASE.repository,'ticket-2',True,True,stage='TEST',deferred=True)
        self.assertEqual(invoke(queue=snapshot(BASE,t)).action,'PROMOTE_TEST')
    def test_no_preempt_pending(self):
        t=QueueItem(BASE.repository,'ticket-2',True,True,stage='TEST')
        self.assertEqual(invoke(queue=snapshot(BASE,t),observed=observation(dispatch_pending=True)).action,'OBSERVE')
    def test_missing_queue(self): self.assertEqual(invoke(queue=None).action,'RECONCILE_QUEUE')
    def test_wrong_stage(self): self.assertEqual(invoke(queue=snapshot(TEST)).action,'RECONCILE_QUEUE')
    def test_missing_installation_observation(self): self.assertEqual(invoke(loaded_paths=None).action,'RECONCILE_SKILL_VERSION')
    def test_mixed_installation(self): self.assertEqual(invoke(loaded_paths=PATHS+['/old/v14/SKILL.md']).action,'RECONCILE_SKILL_VERSION')
    def test_stop_precedes_installation(self): self.assertEqual(invoke(loaded_paths=None,observed=observation(stop_requested=True)).action,'STOP')
    def test_watchdog_integrated(self): self.assertEqual(invoke(progress=replace(PROGRESS,active_seconds_since_advance=900)).action,'REASSESS_DELIVERY_ACTION')
    def test_watchdog_not_repeated_immediately(self): self.assertEqual(invoke(progress=replace(PROGRESS,active_seconds_since_advance=901,last_reassessment_at_seconds=900)).action,'PROMOTE_TEST')
    def test_feasibility_before_review(self): self.assertEqual(invoke(progress=None,review=None).action,'CHECK_DELIVERY_FEASIBILITY')
    def test_infeasible_independent_work(self): self.assertEqual(invoke(progress=replace(PROGRESS,viable_delivery_path=False,independent_work=True)).action,'CONTINUE_OTHER_WORK')
    def test_infeasible_recovery(self): self.assertEqual(invoke(progress=replace(PROGRESS,viable_delivery_path=False,remedies_remaining=True)).action,'DISCOVER_DELIVERY_RECOVERY')
    def test_closed_active_inconsistent(self):
        q=snapshot(BASE); q=replace(q,items=(replace(q.items[0],closed_verified=True),))
        self.assertEqual(invoke(queue=q).action,'RECONCILE_QUEUE')
    def test_invalid_progress_clock(self):
        self.assertEqual(invoke(progress=replace(PROGRESS,last_reassessment_at_seconds=1)).action,'RECONCILE_PROGRESS')

class DirectWork(unittest.TestCase):
    def gate(self,g,o,op,**kw):
        from controller.review_policy import direct_work_gate
        return direct_work_gate(g,o,op,**kw).action
    def test_no_edit_before_review(self): self.assertEqual(self.gate(BASE,None,'EDIT'),'INSPECT_TICKET_CODE')
    def test_no_edit_for_minor_issue(self): self.assertEqual(self.gate(BASE,review(BASE,finding='MINOR'),'EDIT'),'NO_EDIT')
    def test_material_edit(self): self.assertEqual(self.gate(BASE,review(BASE,finding='MATERIAL',finding_evidence='crash'),'EDIT'),'ALLOW')
    def test_test_stage_no_edit(self): self.assertEqual(self.gate(TEST,review(TEST,finding='MATERIAL',finding_evidence='crash'),'EDIT'),'NO_EDIT')
    def test_no_broad_test_before_fix(self): self.assertEqual(self.gate(BASE,review(BASE,finding='MATERIAL',finding_evidence='crash',required_checks_missing=True),'TEST',test_authorized=True),'NO_TEST')
    def test_required_test_allowed(self): self.assertEqual(self.gate(BASE,review(BASE,required_checks_missing=True),'TEST',test_authorized=True),'ALLOW')
    def test_no_test_without_authority(self): self.assertEqual(self.gate(BASE,review(BASE,required_checks_missing=True),'TEST'),'RECONCILE_AUTHORITY')
    def test_no_duplicate_test(self): self.assertEqual(self.gate(BASE,review(BASE),'TEST',test_authorized=True),'NO_TEST')
    def test_narrow_repro(self): self.assertEqual(self.gate(BASE,review(BASE,finding='MATERIAL',finding_evidence='crash'),'REPRODUCE',test_authorized=True,narrow_reproduction_required=True),'ALLOW')
