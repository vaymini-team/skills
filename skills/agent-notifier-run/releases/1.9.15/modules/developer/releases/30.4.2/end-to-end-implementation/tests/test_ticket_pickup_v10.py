import unittest
from dataclasses import replace
from controller.ticket_action import ticket_action
from controller.branch_policy import dev_write
from controller.lifecycle_policy import transition
from controller.governed import decide_governed
from test_governance import BASE, TEST, PROD, CLOSED, sidecar
from test_policy import records, observation

BACKLOG=replace(BASE,stage='BACKLOG')
class PickupTests(unittest.TestCase):
    def test_pickup(self): self.assertEqual(ticket_action(BACKLOG).action,'SET_DEV_STATUS')
    def test_no_dev_write_before_confirmation(self): self.assertFalse(dev_write(BACKLOG,'sample-dev','edit').allowed)
    def test_confirmed_dev(self): self.assertTrue(dev_write(BASE,'sample-dev','edit').allowed)
    def test_already_dev(self): self.assertEqual(ticket_action(BASE).action,'CONTINUE_LIFECYCLE')
    def test_no_authority(self): self.assertEqual(ticket_action(replace(BACKLOG,permissions=frozenset())).action,'CONTINUE_OTHER_WORK')
    def test_no_assignment(self): self.assertFalse(transition(BACKLOG,'DEV').allowed)
    def test_read_only(self): self.assertEqual(ticket_action(replace(BACKLOG,authority_current=False)).action,'HOLD')
    def test_unknown_write(self): self.assertEqual(ticket_action(replace(BACKLOG,unknown_operation=True)).action,'HOLD')
    def test_owner(self): self.assertEqual(ticket_action(replace(BACKLOG,owner_current=False)).action,'HOLD')
    def test_stop(self): self.assertEqual(ticket_action(replace(BACKLOG,stopped=True)).action,'HOLD')
    def test_test_resume(self): self.assertNotEqual(ticket_action(TEST).action,'SET_DEV_STATUS')
    def test_prod_resume(self): self.assertNotEqual(ticket_action(PROD).action,'SET_DEV_STATUS')
    def test_closed(self): self.assertNotEqual(ticket_action(CLOSED,remote_closed=True).action,'SET_DEV_STATUS')
    def test_failed_test(self): self.assertTrue(transition(TEST,'DEV',test_failed=True).allowed)
    def test_no_blind_test_reset(self): self.assertFalse(transition(TEST,'DEV').allowed)
    def test_governed_pickup(self):
        s,c=records(); self.assertEqual(decide_governed(s,c,observation(),BACKLOG,sidecar(BACKLOG,c),original_required_ids=['B']).action,'SET_DEV_STATUS')
    def test_governed_busy(self):
        s,c=records(); self.assertEqual(decide_governed(s,c,observation(activity='BUSY'),BACKLOG,sidecar(BACKLOG,c),original_required_ids=['B']).action,'OBSERVE')
    def test_governed_pending(self):
        s,c=records(); self.assertEqual(decide_governed(s,c,observation(dispatch_pending=True),BACKLOG,sidecar(BACKLOG,c),original_required_ids=['B']).action,'OBSERVE')
