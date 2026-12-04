import unittest
from dataclasses import replace
from controller.queue_policy import QueueItem, select
from controller.branch_policy import dev_write
from controller.ticket_action import ticket_action
from test_governance import BASE

class BoardStatusTests(unittest.TestCase):
    def setUp(self): self.item=QueueItem('sample/repo','1',True,True,stage='BACKLOG')
    def check(self,*items): return select(items,queue_authority_current=True)
    def test_blank_and_unknown(self):
        for value in (None,'','UNKNOWN','invalid'):
            with self.subTest(value=value): self.assertEqual(self.check(replace(self.item,stage=value)).action,'RECONCILE')
    def test_deferred_without_status(self): self.assertEqual(self.check(replace(self.item,deferred=True,stage=None)).action,'RECONCILE')
    def test_ineligible_without_status(self): self.assertEqual(self.check(replace(self.item,eligible=False,stage=None)).action,'RECONCILE')
    def test_closed_requires_closed_stage(self): self.assertEqual(self.check(replace(self.item,closed_verified=True,stage='DEV')).action,'RECONCILE')
    def test_closed_missing_status(self): self.assertEqual(self.check(replace(self.item,closed_verified=True,stage=None)).action,'RECONCILE')
    def test_valid_closed(self): self.assertEqual(self.check(replace(self.item,closed_verified=True,stage='CLOSED',issue_closed=True,board_closed=True,closure_kind='FULL')).action,'QUEUE_COMPLETE')
    def test_valid_backlog(self): self.assertEqual(self.check(self.item).action,'CLAIM_NEXT')
    def test_pickup_requests_dev(self): self.assertEqual(ticket_action(replace(BASE,stage='BACKLOG')).action,'SET_DEV_STATUS')
    def test_no_writes_before_dev(self):
        for stage in ('BACKLOG','TEST','PROD','',None):
            with self.subTest(stage=stage): self.assertFalse(dev_write(replace(BASE,stage=stage),'sample-dev','edit').allowed)
    def test_dev_write_allowed(self): self.assertTrue(dev_write(BASE,'sample-dev','edit').allowed)
