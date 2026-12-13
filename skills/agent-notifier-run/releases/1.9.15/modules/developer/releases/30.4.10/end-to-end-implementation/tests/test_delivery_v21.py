import json
import tempfile
import unittest
from pathlib import Path
from dataclasses import replace
from controller.queue_policy import QueueItem, select
from controller.startup_policy import BANNER, STARTUP_MESSAGE, StartupSelection, startup_gate
from controller.installation import verify_installation
from controller.delivery_progress import Progress, assess_progress, newly_closed
from controller.execution import ExecutionDecision, dispatch_one
from unittest.mock import Mock

class DeliveryV21(unittest.TestCase):
    def item(self, stage, ticket='1', **kw):
        return QueueItem('org/repo',ticket,True,True,stage=stage,**kw)
    def choose(self,*items,**kw):
        return select(items,queue_authority_current=True,**kw)
    def test_test_first(self):
        t=self.item('TEST'); d=self.item('DEV','2',priority=100)
        self.assertEqual(self.choose(d,t).item,t)
    def test_release_before_dev(self):
        r=self.item('MASTER_SYNC'); d=self.item('DEV','2',priority=100)
        self.assertEqual(self.choose(d,r).item,r)
    def test_dev_before_backlog(self):
        d=self.item('DEV'); b=self.item('BACKLOG','2',priority=100)
        self.assertEqual(self.choose(b,d).item,d)
    def test_test_stage_preserved(self):
        t=self.item('TEST'); self.assertEqual(self.choose(t).item.stage,'TEST')
    def test_blocked_test_defers(self):
        t=self.item('TEST',deferred=True); d=self.item('DEV','2')
        self.assertEqual(self.choose(t,d).item,d)
    def test_test_reconsidered(self):
        t=self.item('TEST',deferred=True,prerequisite_changed=True); d=self.item('DEV','2')
        self.assertEqual(self.choose(t,d).item,t)
    def test_unknown_stage(self):
        self.assertEqual(self.choose(self.item(None)).action,'RECONCILE')
    def test_no_ownership_steal(self):
        t=self.item('TEST',owned_elsewhere=True); d=self.item('DEV','2')
        self.assertEqual(self.choose(t,d).item,d)
    def test_test_priority(self):
        a=self.item('TEST'); b=self.item('TEST','2',priority=5)
        self.assertEqual(self.choose(a,b).item,b)
    def test_active_mutation_preserved(self):
        self.assertEqual(self.choose(self.item('TEST'),active_or_pending=True).action,'OBSERVE')
    def test_banner(self):
        self.assertEqual(startup_gate('task','session').reason,STARTUP_MESSAGE)
        self.assertEqual(BANNER,'End-to-End Implementation v30.4.10')
    def test_stale_version(self):
        choice=StartupSelection('task','session',True,'FAST',True,skill_version='14.0.0')
        self.assertEqual(startup_gate('task','session',choice).action,'RECONCILE_SKILL_VERSION')
    def test_banner_no_mutation(self):
        adapter=Mock(); result=dispatch_one(adapter,ExecutionDecision('ASK_SPEED'))
        self.assertEqual(result.action,'ASK_SPEED'); adapter.reserve_verified.assert_not_called()
    def test_manifest(self): self.assertEqual(verify_installation(),[])
    def test_mixed_path(self): self.assertTrue(verify_installation(loaded_paths=['/old/v14/GLOBAL-DEVELOPMENT-POLICY.md']))
    def test_manifest_missing(self):
        with tempfile.TemporaryDirectory() as tmp: self.assertTrue(verify_installation(tmp))
    def test_feasibility(self):
        self.assertEqual(assess_progress(Progress(verified=True)),'CHECK_DELIVERY_FEASIBILITY')
    def test_recover(self):
        self.assertEqual(assess_progress(Progress(True,feasibility_checked=True,viable_delivery_path=False,remedies_remaining=True)),'DISCOVER_DELIVERY_RECOVERY')
    def test_defer(self):
        self.assertEqual(assess_progress(Progress(True,feasibility_checked=True,viable_delivery_path=False,independent_work=True)),'CONTINUE_OTHER_WORK')
    def test_watchdog(self):
        self.assertEqual(assess_progress(Progress(True,feasibility_checked=True,viable_delivery_path=True,active_seconds_since_advance=900)),'REASSESS_DELIVERY_ACTION')
    def test_busy(self): self.assertEqual(assess_progress(Progress(True,operation_active=True)),'OBSERVE')
    def test_closure_baseline(self):
        a=('r','1'); b=('r','2'); c=('other','3')
        self.assertEqual(newly_closed([a,b],[a],[a,b,c]),1)
