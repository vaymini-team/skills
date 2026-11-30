"""Offline decision tests, not live agent behavior or browser execution."""
import unittest
from controller.policy import decide
from controller.governed import decide_governed
from test_policy import records, observation, op
from test_governance import BASE, sidecar


class RecoveryAndReviewTests(unittest.TestCase):
    def blocked(self, **kw):
        return decide(*records('BLOCKED','MISSING_PREREQUISITE'), observation(**kw)).action

    def test_blocked_with_recovery_route(self):
        self.assertEqual(self.blocked(), 'REQUEST_RESUME')
    def test_blocked_without_recovery_route(self):
        self.assertEqual(self.blocked(actionable_verified=False), 'HOLD')
    def test_blocked_with_active_command(self):
        self.assertEqual(self.blocked(activity='BUSY'), 'OBSERVE')
    def test_blocked_unknown_activity(self):
        self.assertEqual(self.blocked(activity='UNKNOWN'), 'OBSERVE')
    def test_blocked_unknown_activity_stall(self):
        self.assertEqual(self.blocked(activity='UNKNOWN', stall_threshold_reached=True), 'INSPECT')
    def test_blocked_explicit_stop(self):
        self.assertEqual(self.blocked(stop_requested=True), 'STOP')
    def test_blocked_revoked_authority(self):
        self.assertEqual(self.blocked(authority_current=False), 'HOLD')
    def test_blocked_quota(self):
        self.assertEqual(self.blocked(quota_permits=False), 'SUSPEND')
    def test_blocked_retry_after(self):
        self.assertEqual(self.blocked(retry_after_pending=True), 'SUSPEND')
    def test_blocked_pending_dispatch(self):
        self.assertEqual(self.blocked(dispatch_pending=True), 'OBSERVE')
    def test_blocked_resume_budget(self):
        self.assertEqual(self.blocked(resume_attempts=2), 'INSPECT')
    def test_blocked_host_no_resume(self):
        self.assertEqual(self.blocked(same_session_resume_supported=False), 'MANUAL_RECOVERY')
    def test_blocked_locked_with_route(self):
        self.assertEqual(self.blocked(activity='LOCKED'), 'REQUEST_SUCCESSOR')
    def test_blocked_locked_without_fence(self):
        self.assertEqual(self.blocked(activity='LOCKED',old_owner_fenced=False), 'MANUAL_RECOVERY')
    def test_blocked_locked_exhausted_successor_budget(self):
        self.assertEqual(self.blocked(activity='LOCKED',successor_attempts=2), 'INSPECT')
    def test_blocked_unknown_write(self):
        s,c=records('BLOCKED','MISSING_PREREQUISITE'); c['operations']=[op()]
        self.assertEqual(decide(s,c,observation()).action,'RECONCILE')
    def test_approval_wait_with_independent_work(self):
        self.assertEqual(decide(*records('WAITING_APPROVAL','APPROVAL_REQUIRED'), observation()).action,'REQUEST_RESUME')
    def test_approval_wait_without_independent_work(self):
        self.assertEqual(decide(*records('WAITING_APPROVAL','APPROVAL_REQUIRED'), observation(actionable_verified=False)).action,'HOLD')
    def test_required_review_without_verified_coverage(self):
        self.assertEqual(decide(*records('COMPLETE'),observation(completion_verified=True,review_required=True)).action,'RECONCILE')
    def test_required_review_verified(self):
        self.assertEqual(decide(*records('COMPLETE'),observation(completion_verified=True,review_required=True,review_completion_verified=True)).action,'COMPLETE')
    def test_review_gate_not_sufficient_for_completion(self):
        self.assertEqual(decide(*records('COMPLETE'),observation(completion_verified=False,review_required=True,review_completion_verified=True)).action,'RECONCILE')
    def test_in_progress_review_after_first_finding(self):
        self.assertEqual(decide(*records('VERIFYING'),observation(review_required=True)).action,'REQUEST_RESUME')
    def test_review_busy_no_overlap(self):
        self.assertEqual(decide(*records('VERIFYING'),observation(activity='BUSY',review_required=True)).action,'OBSERVE')
    def test_review_stop_is_binding(self):
        self.assertEqual(decide(*records('VERIFYING'),observation(review_required=True,stop_requested=True)).action,'STOP')
    def test_governed_blocked_with_verified_recovery(self):
        s,c=records('BLOCKED','MISSING_PREREQUISITE')
        self.assertEqual(decide_governed(s,c,observation(),BASE,sidecar(BASE,c),original_required_ids=['B']).action,'REQUEST_RESUME')
    def test_governed_review_cannot_bypass_governance(self):
        s,c=records('COMPLETE')
        self.assertEqual(decide_governed(s,c,observation(completion_verified=True,review_required=True,review_completion_verified=True),BASE,sidecar(BASE,c),original_required_ids=['B']).action,'RECONCILE')
