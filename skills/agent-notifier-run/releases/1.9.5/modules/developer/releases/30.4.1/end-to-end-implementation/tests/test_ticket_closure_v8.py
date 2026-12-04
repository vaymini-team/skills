import unittest
from dataclasses import replace
from controller.branch_policy import review_gate, closure, assignment_complete, deploy
from controller.lifecycle_policy import transition
from controller.ticket_action import ticket_action
from test_governance import BASE, TEST, APPROVED, PROD, ALIGNED, CLOSED, CAND, B, C, prom
from controller.branch_policy import Candidate
SELF = replace(TEST,review_kind='SELF',reviewer_status='UNAVAILABLE')
class TicketClosureTests(unittest.TestCase):
    def test_self_review(self): self.assertTrue(review_gate(SELF).allowed)
    def test_optional_timeout(self): self.assertTrue(review_gate(replace(SELF,reviewer_status='OPTIONAL_WINDOW_EXHAUSTED')).allowed)
    def test_mandatory_independence(self): self.assertFalse(review_gate(replace(SELF,review_mode='INDEPENDENT_REQUIRED')).allowed)
    def test_unknown_policy(self): self.assertFalse(review_gate(replace(SELF,review_mode='UNKNOWN')).allowed)
    def test_unknown_optional_availability_allows_self(self): self.assertTrue(review_gate(replace(SELF,reviewer_status='UNKNOWN')).allowed)
    def test_available_optional_reviewer_allows_self(self): self.assertTrue(review_gate(replace(SELF,reviewer_status='AVAILABLE')).allowed)
    def test_stale_review(self): self.assertFalse(review_gate(replace(SELF,review_candidate=Candidate(C,CAND.tickets))).allowed)
    def test_partial_review(self): self.assertFalse(review_gate(replace(SELF,review_coverage_verified=False)).allowed)
    def test_independent(self): self.assertTrue(review_gate(replace(TEST,review_mode='INDEPENDENT_REQUIRED')).allowed)
    def test_test_to_approval(self): self.assertTrue(transition(SELF,'AWAITING_RELEASE_APPROVAL').allowed)
    def test_test_no_review(self): self.assertFalse(transition(replace(TEST,review_coverage_verified=False),'AWAITING_RELEASE_APPROVAL').allowed)
    def test_no_review_prod_promotion(self): self.assertFalse(prom(replace(APPROVED,review_kind='NONE'),'sample-test','sample-prod'))
    def test_no_review_deploy(self): self.assertFalse(deploy(replace(PROD,review_kind='NONE')).allowed)
    def test_no_review_close(self): self.assertFalse(closure(replace(ALIGNED,review_kind='NONE')).allowed)
    def test_self_review_close(self): self.assertTrue(closure(replace(ALIGNED,review_kind='SELF',reviewer_status='UNAVAILABLE')).allowed)
    def test_no_approval_close(self): self.assertFalse(closure(replace(ALIGNED,approval_current=False)).allowed)
    def test_request_self_review(self): self.assertEqual(ticket_action(replace(SELF,review_coverage_verified=False),review_work_authorized=True).action,'SELF_REVIEW')
    def test_no_self_authority(self): self.assertEqual(ticket_action(replace(SELF,review_coverage_verified=False)).action,'CONTINUE_OTHER_WORK')
    def test_mandatory_review_hold(self): self.assertEqual(ticket_action(replace(SELF,review_mode='INDEPENDENT_REQUIRED'),review_work_authorized=True).action,'CONTINUE_OTHER_WORK')
    def test_actually_close(self): self.assertEqual(ticket_action(ALIGNED,remote_closed=False).action,'CLOSE_TICKET')
    def test_confirm_not_repeat(self): self.assertEqual(ticket_action(ALIGNED,remote_closed=True).action,'CONFIRM_CLOSED')
    def test_remote_closed_required(self): self.assertEqual(ticket_action(CLOSED).action,'RECONCILE')
    def test_verified_closed(self): self.assertEqual(ticket_action(CLOSED,remote_closed=True).action,'COMPLETE')
    def test_unexpected_closed(self): self.assertEqual(ticket_action(BASE,remote_closed=True).action,'RECONCILE')
    def test_stop(self): self.assertEqual(ticket_action(replace(ALIGNED,stopped=True)).action,'HOLD')
    def test_unknown_close(self): self.assertEqual(ticket_action(replace(ALIGNED,unknown_operation=True)).action,'HOLD')
    def test_close_permission(self): self.assertEqual(ticket_action(replace(ALIGNED,permissions=frozenset()),remote_closed=False).action,'CONTINUE_OTHER_WORK')
    def test_boundary(self): self.assertEqual(ticket_action(replace(TEST,boundary='TEST')).action,'BOUNDARY_COMPLETE')
    def test_deploy_reconcile(self): self.assertEqual(ticket_action(PROD).action,'RECONCILE_DEPLOYMENT')
    def test_unknown_remote_ticket(self): self.assertEqual(ticket_action(ALIGNED).action,'RECONCILE')
