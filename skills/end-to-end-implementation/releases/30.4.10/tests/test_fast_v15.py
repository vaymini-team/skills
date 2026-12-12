import unittest
from dataclasses import replace
from controller.branch_policy import review_gate
from controller.lifecycle_driver import plan, LifecycleObservation
from controller.ticket_action import ticket_action
from test_governance import BASE, TEST, APPROVED, ALIGNED, CAND

class FastReview(unittest.TestCase):
    def test_available_optional_self_review(self):
        g=replace(BASE, review_mode='SELF_ALLOWED', review_coverage_verified=False, reviewer_status='AVAILABLE')
        self.assertEqual(plan(g,LifecycleObservation(review_work_authorized=True)).action,'SELF_REVIEW')
    def test_unknown_optional_self_review(self):
        g=replace(TEST, review_mode='SELF_ALLOWED', review_coverage_verified=False, reviewer_status='UNKNOWN')
        self.assertEqual(ticket_action(g,review_work_authorized=True).action,'SELF_REVIEW')
    def test_no_review_authority(self):
        g=replace(TEST, review_mode='SELF_ALLOWED', review_coverage_verified=False, reviewer_status='AVAILABLE')
        self.assertNotEqual(plan(g,LifecycleObservation()).action,'SELF_REVIEW')
    def test_unknown_policy(self):
        g=replace(TEST, review_mode='UNKNOWN', review_kind='SELF', reviewer_status='AVAILABLE')
        self.assertFalse(review_gate(g).allowed)
    def test_mandatory_independence(self):
        g=replace(TEST, review_mode='INDEPENDENT_REQUIRED', review_kind='SELF', reviewer_status='UNKNOWN')
        self.assertFalse(review_gate(g).allowed)
        self.assertNotEqual(plan(g,LifecycleObservation(review_work_authorized=True)).action,'SELF_REVIEW')
    def test_valid_existing_review(self):
        g=replace(TEST, review_mode='SELF_ALLOWED', reviewer_status='UNKNOWN')
        self.assertTrue(review_gate(g).allowed)
        self.assertNotEqual(plan(g,LifecycleObservation(review_work_authorized=True)).action,'SELF_REVIEW')
    def test_stale_self_review(self):
        g=replace(TEST, review_mode='SELF_ALLOWED', review_kind='SELF', review_candidate=None, reviewer_status='AVAILABLE')
        self.assertFalse(review_gate(g).allowed)
    def test_verified_self_can_close(self):
        g=replace(ALIGNED, review_mode='SELF_ALLOWED', review_kind='SELF', reviewer_status='AVAILABLE')
        self.assertEqual(ticket_action(g,remote_closed=False).action,'CLOSE_TICKET')
    def test_explicit_stop(self):
        g=replace(BASE, review_mode='SELF_ALLOWED', review_coverage_verified=False, stopped=True, reviewer_status='AVAILABLE')
        self.assertEqual(plan(g,LifecycleObservation(review_work_authorized=True)).action,'HOLD')
