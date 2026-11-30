import unittest
from dataclasses import replace
from controller.closure_focus import ClosureObservation
from controller.review_policy import ReviewObservation, plan_review
from controller.execution import decide_execution, Assignment, QueueSnapshot
from controller.queue_policy import QueueItem
from controller.delivery_progress import Progress
from controller.policy import ROOT
from controller.startup_policy import StartupSelection
from controller.recovery_policy import RecoveryContext
from test_governance import BASE, TEST, sidecar
from test_policy import records, observation
from test_lifecycle_v11 import O

class ReviewFirstV22(unittest.TestCase):
    def observed(self,g=BASE,**kw):
        return replace(ReviewObservation(g.repository,g.ticket,g.stage,'snapshot-1','snapshot-1',True,True,'NONE','',False,True),**kw)
    def test_missing_review(self): self.assertEqual(plan_review(BASE,None).action,'INSPECT_TICKET_CODE')
    def test_stale_review(self): self.assertEqual(plan_review(BASE,self.observed(workspace_fingerprint='changed')).action,'INSPECT_TICKET_CODE')
    def test_foreign_ticket(self): self.assertEqual(plan_review(BASE,self.observed(ticket='other')).action,'INSPECT_TICKET_CODE')
    def test_incomplete_review(self): self.assertEqual(plan_review(BASE,self.observed(scope_reviewed=False)).action,'INSPECT_TICKET_CODE')
    def test_no_material_defect(self): self.assertEqual(plan_review(BASE,self.observed()).action,'ADVANCE_UNCHANGED')
    def test_minor_issue_no_edit(self): self.assertEqual(plan_review(BASE,self.observed(finding='MINOR')).action,'ADVANCE_UNCHANGED')
    def test_required_checks_only(self): self.assertEqual(plan_review(TEST,self.observed(TEST,required_checks_missing=True)).action,'RUN_REQUIRED_CHECKS')
    def test_unverified_checks(self): self.assertEqual(plan_review(BASE,self.observed(checks_verified=False)).action,'RUN_REQUIRED_CHECKS')
    def test_material_defect(self): self.assertEqual(plan_review(BASE,self.observed(finding='MATERIAL',finding_evidence='confirmed functional failure')).action,'FIX_MATERIAL_DEFECT')
    def test_new_required_functionality(self): self.assertEqual(plan_review(BASE,self.observed(finding='REQUIRED_MISSING',finding_evidence='acceptance criterion A not implemented')).action,'FIX_MATERIAL_DEFECT')
    def test_unconfirmed_defect(self): self.assertEqual(plan_review(BASE,self.observed(finding='MATERIAL')).action,'INSPECT_TICKET_CODE')
    def test_test_defect_returns_dev(self): self.assertEqual(plan_review(TEST,self.observed(TEST,finding='MATERIAL',finding_evidence='broken login')).action,'RETURN_DEV')
    def test_no_edit_authority(self): self.assertEqual(plan_review(replace(BASE,permissions=frozenset()),self.observed(finding='MATERIAL',finding_evidence='confirmed')).action,'RECONCILE')
    def test_explicit_stop(self): self.assertEqual(plan_review(replace(BASE,stopped=True),None).action,'STOP')
    def invoke(self,g,review=None,queue=None,progress=None,loaded_paths=None,**kw):
        s,c=records(); o=observation(**kw)
        if queue is None: queue=QueueSnapshot(Assignment(((g.repository,g.ticket),),verified=True),(QueueItem(g.repository,g.ticket,True,True,stage=g.stage),),current_verified=True)
        if progress is None: progress=Progress(True,feasibility_checked=True,viable_delivery_path=True)
        if loaded_paths is None: loaded_paths=[ROOT/'SKILL.md',ROOT/'GLOBAL-DEVELOPMENT-POLICY.md']
        step=plan_review(g,review)
        closure=ClosureObservation(g.repository,g.ticket,g.candidate,True,"original acceptance criterion","evidence",step.action if step else "",True,requirement_id="B")
        return decide_execution(s,c,o,g,sidecar(g,c),selection=StartupSelection(o.task_id,o.session_id,True,'FAST',True),original_required_ids=['B'],lifecycle=O,recovery=RecoveryContext(o.task_id,o.session_id,o.generation,diagnosis_authorized=True),review=review,queue=queue,progress=progress,closure=closure,loaded_paths=loaded_paths).action
    def test_main_requires_review_before_test_promotion(self): self.assertEqual(self.invoke(BASE),'INSPECT_TICKET_CODE')
    def test_main_preserves_pickup(self): self.assertEqual(self.invoke(replace(BASE,stage='BACKLOG')),'SET_DEV_STATUS')
    def test_main_advances_unchanged(self): self.assertEqual(self.invoke(BASE,self.observed()),'PROMOTE_TEST')
    def test_main_does_not_promote_defect(self): self.assertEqual(self.invoke(BASE,self.observed(finding='MATERIAL',finding_evidence='broken behavior')),'FIX_MATERIAL_DEFECT')
    def test_main_requires_missing_checks(self): self.assertEqual(self.invoke(BASE,self.observed(required_checks_missing=True)),'RUN_REQUIRED_CHECKS')
    def test_main_stop_before_review(self): self.assertEqual(self.invoke(BASE,stop_requested=True),'STOP')
