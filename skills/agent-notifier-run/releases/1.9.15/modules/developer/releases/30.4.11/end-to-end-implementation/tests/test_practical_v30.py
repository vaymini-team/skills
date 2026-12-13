import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock
from controller.existing_pr import ExistingPR, eligible_pr
from controller.execution import dispatch_one, execute_cycle, ExecutionDecision
from controller.merge_safety import MergeObservation
from controller.installation import verify_installation
from test_delivery_v23 import invoke, snapshot, review
from test_governance import BASE, B, C
from controller.queue_policy import QueueItem
from test_execution_v20 import adapter
from test_lifecycle_v11 import O

ROOT=Path(__file__).resolve().parents[1]

class PracticalStartup(unittest.TestCase):
    def test_absolute_script_without_site_packages_from_other_directory(self):
        with tempfile.TemporaryDirectory() as d:
            p=subprocess.run([sys.executable,'-I','-S',str(ROOT/'controller/installation.py')],cwd=d,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertEqual(p.stdout.strip(),'End-to-End Implementation v30.4.11 - package verified')
    def test_foreign_loaded_path(self):
        p=subprocess.run([sys.executable,'-I','-S',str(ROOT/'controller/installation.py'),'--loaded-path','/old/SKILL.md'],capture_output=True,text=True)
        self.assertEqual(p.returncode,1); self.assertIn('outside active manifest',p.stdout)
    def test_actual_root_loaded_paths(self):
        self.assertEqual(verify_installation(loaded_paths=[ROOT/'SKILL.md',ROOT/'GLOBAL-DEVELOPMENT-POLICY.md']),[])

class ExistingPRTests(unittest.TestCase):
    def setUp(self):
        self.g=BASE
        m=MergeObservation(BASE.repository,BASE.ticket,'DEV','DEV',B,C,C,B,verified=True,owner_current=True,authority_current=True,workspace_preserved=True,expected_refs_current=True,contents_reviewed=True,concurrent_work_preserved=True,source_contains_candidate=True,fast_forward=True,checks_verified=True)
        self.pr=ExistingPR(BASE,117,'legacy/approved-existing-pr','sample-dev',m,True,True,True,True,True,True,True,True)
        self.q=snapshot(BASE,QueueItem(BASE.repository,'ticket-2',True,True,stage='DEV'))
    def plan(self,**kw): return invoke(existing_pr=self.pr,queue=self.q,**({"lifecycle":replace(O,source_contains_candidate=False)}|kw))
    def test_ready_pr_before_promotion(self): self.assertEqual(self.plan().action,'INTEGRATE_EXISTING_PR')
    def test_scope_not_expanded(self): self.assertNotEqual(invoke(existing_pr=self.pr,lifecycle=replace(O,source_contains_candidate=False)).action,'INTEGRATE_EXISTING_PR')
    def test_recovery_path_selects_ready_pr(self): self.assertEqual(self.plan(lifecycle=replace(O,source_contains_candidate=False,integration_recovery_verified=True)).action,'INTEGRATE_EXISTING_PR')
    def test_no_remerge_if_already_contained(self): self.assertNotEqual(self.plan(lifecycle=O).action,'INTEGRATE_EXISTING_PR')
    def test_pending_effect_prevents_pr(self):
        from test_policy import observation
        self.assertEqual(self.plan(observed=observation(dispatch_pending=True)).action,'OBSERVE')
    def test_material_defect_precedes_pr(self): self.assertEqual(self.plan(review=review(BASE,finding='MATERIAL',finding_evidence='crash')).action,'FIX_MATERIAL_DEFECT')
    def test_missing_review_checks_precede_pr(self): self.assertEqual(self.plan(review=review(BASE,required_checks_missing=True)).action,'RUN_REQUIRED_CHECKS')
    def test_unready_pr_never_eligible(self): self.assertFalse(eligible_pr(BASE,replace(self.pr,open_ready=False)))
    def test_missing_source_authority(self): self.assertFalse(eligible_pr(BASE,replace(self.pr,source_authorized=False)))
    def test_no_merge_to_test(self): self.assertFalse(eligible_pr(BASE,replace(self.pr,target_branch='sample-test')))
    def test_stale_target_head(self): self.assertFalse(eligible_pr(BASE,replace(self.pr,merge=replace(self.pr.merge,target_head='e'*40,merge_base='e'*40))))
    def test_missing_pr_gates(self): self.assertFalse(eligible_pr(BASE,replace(self.pr,required_gates_verified=False)))
    def test_conflict_not_verified(self): self.assertFalse(eligible_pr(BASE,replace(self.pr,merge=replace(self.pr.merge,conflicts_present=True))))
    def test_fresh_dispatch(self):
        d=self.plan(); a=adapter(); a.read_assignment_id.return_value=d.assignment_id; a.read_existing_pr_evidence.return_value=self.pr
        self.assertEqual(execute_cycle(a,d).action,'REOBSERVE'); self.assertEqual(a.execute_allowed.call_args.args[1].action,'INTEGRATE_EXISTING_PR')
    def test_stale_dispatch(self):
        d=self.plan(); a=adapter(); a.read_assignment_id.return_value=d.assignment_id; a.read_existing_pr_evidence.return_value=replace(self.pr,open_ready=False)
        self.assertEqual(dispatch_one(a,d).action,'CHECK_MERGE_SAFETY'); a.reserve_verified.assert_not_called()
    def test_bare_pr_dispatch(self):
        a=Mock(); self.assertEqual(dispatch_one(a,ExecutionDecision('INTEGRATE_EXISTING_PR')).action,'CHECK_MERGE_SAFETY'); a.reserve_verified.assert_not_called()
    def test_foreign_assignment(self):
        d=self.plan(); a=adapter(); a.read_assignment_id.return_value='other'; a.read_existing_pr_evidence.return_value=self.pr
        self.assertEqual(dispatch_one(a,d).action,'CHECK_MERGE_SAFETY'); a.reserve_verified.assert_not_called()
