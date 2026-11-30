import unittest
from dataclasses import replace
from controller.delivery_goal import DeliverySnapshot, check_goal

READY = DeliverySnapshot(current_verified=True, all_assigned_closed_verified=True,
                         target_eligible_verified=True, target_revision='rev2',
                         prod_revision='rev2', deployed_revision='rev2', master_revision='rev2',
                         production_checks_verified=True, artifact_identity_verified=True)

class DeliveryGoalTests(unittest.TestCase):
    def test_complete(self): self.assertEqual(check_goal('QUEUE_COMPLETE', READY), 'GOAL_COMPLETE')
    def test_prod_lag(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, prod_revision='rev1', prod_relation='BEHIND')), 'CONTINUE_RELEASE_DELIVERY')
    def test_deployment_lag(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, deployed_revision='rev1')), 'RECONCILE_DEPLOYMENT')
    def test_stale_evidence(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, current_verified=False)), 'RECONCILE_DELIVERY_GOAL')
    def test_unverified_target(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, target_eligible_verified=False)), 'RECONCILE_DELIVERY_GOAL')
    def test_missing_target(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, target_revision=' ')), 'RECONCILE_DELIVERY_GOAL')
    def test_ticket_not_closed(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, all_assigned_closed_verified=False)), 'RECONCILE_TICKET_CLOSURE')
    def test_master_lag(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, master_revision='rev1')), 'RECONCILE_MASTER')
    def test_checks_missing(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, production_checks_verified=False)), 'VERIFY_PRODUCTION')
    def test_artifact_missing(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, artifact_identity_verified=False)), 'VERIFY_PRODUCTION')
    def test_unknown_write(self): self.assertEqual(check_goal('QUEUE_COMPLETE', replace(READY, unknown_operation=True)), 'RECONCILE_DELIVERY_GOAL')
    def test_pending_queue(self): self.assertEqual(check_goal('CLAIM_NEXT', READY), 'CLAIM_NEXT')
    def test_deferred_queue(self): self.assertEqual(check_goal('QUEUE_DEFERRED', READY), 'QUEUE_DEFERRED')
    def test_stop(self): self.assertEqual(check_goal('QUEUE_COMPLETE', READY, stopped=True), 'STOP')
