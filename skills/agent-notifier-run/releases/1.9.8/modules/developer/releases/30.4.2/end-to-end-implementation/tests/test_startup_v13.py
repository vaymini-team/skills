import unittest
from dataclasses import replace
from unittest.mock import patch
from controller.startup_policy import StartupSelection, startup_gate, decide_session, QUESTION, STARTUP_MESSAGE
from test_policy import records, observation
from test_governance import BASE, sidecar

class StartupTests(unittest.TestCase):
    def setUp(self):
        self.obs=observation()
        self.choice=StartupSelection(self.obs.task_id,self.obs.session_id,True,'FAST',True)
    def gate(self,choice=None,**kw):
        return startup_gate(self.obs.task_id,self.obs.session_id,choice,**kw)
    def test_fresh(self):
        d=self.gate(); self.assertEqual((d.action,d.reason),('ASK_SPEED',STARTUP_MESSAGE))
    def test_wait(self): self.assertEqual(self.gate(replace(self.choice,response=None)).action,'WAIT_SPEED')
    def test_fast(self): self.assertIsNone(self.gate(self.choice))
    def test_case(self): self.assertIsNone(self.gate(replace(self.choice,response=' fast ')))
    def test_other(self):
        for value in ('MEDIUM','SLOW','yes','not fast','FAST or SLOW',''):
            with self.subTest(value=value): self.assertEqual(self.gate(replace(self.choice,response=value)).action,'WAIT_MODE_DEFINITION')
    def test_unverified(self): self.assertEqual(self.gate(replace(self.choice,user_response_verified=False)).action,'WAIT_SPEED')
    def test_not_asked_verified_fast(self): self.assertIsNone(self.gate(replace(self.choice,asked=False)))
    def test_not_asked_verified_fast_case(self): self.assertIsNone(self.gate(replace(self.choice,asked=False,response=' fast ')))
    def test_not_asked_unverified(self): self.assertEqual(self.gate(replace(self.choice,asked=False,user_response_verified=False)).action,'ASK_SPEED')
    def test_not_asked_no_response(self): self.assertEqual(self.gate(replace(self.choice,asked=False,response=None)).action,'ASK_SPEED')
    def test_not_asked_wrong_task(self): self.assertEqual(self.gate(replace(self.choice,asked=False,task_id='other')).action,'ASK_SPEED')
    def test_not_asked_wrong_session(self): self.assertEqual(self.gate(replace(self.choice,asked=False,session_id='other')).action,'ASK_SPEED')
    def test_not_asked_other_mode(self): self.assertEqual(self.gate(replace(self.choice,asked=False,response='SLOW')).action,'WAIT_MODE_DEFINITION')
    def test_not_asked_stopped(self): self.assertEqual(self.gate(replace(self.choice,asked=False),stopped=True).action,'STOP')
    def test_not_asked_wrong_version(self): self.assertEqual(self.gate(replace(self.choice,asked=False,skill_version='30.4.1')).action,'RECONCILE_SKILL_VERSION')
    def test_new_session(self): self.assertEqual(self.gate(replace(self.choice,session_id='other')).action,'ASK_SPEED')
    def test_next_task_same_session(self): self.assertIsNone(self.gate(replace(self.choice,task_id='other')))
    def test_unrelated_rollover(self): self.assertEqual(self.gate(replace(self.choice,task_id='other',asked=False,response=None,same_task_rollover_verified=True)).action,'ASK_SPEED')
    def test_rollover(self): self.assertIsNone(self.gate(replace(self.choice,asked=False,response=None,user_response_verified=False,same_task_rollover_verified=True)))
    def test_stop(self): self.assertEqual(self.gate(self.choice,stopped=True).action,'STOP')
    def test_no_dispatch_until_fast(self):
        s,c=records()
        with patch('controller.startup_policy.decide_next') as planner:
            d=decide_session(s,c,self.obs,BASE,sidecar(BASE,c))
            self.assertEqual(d.action,'ASK_SPEED'); planner.assert_not_called()
    def test_dispatch_after_fast(self):
        s,c=records()
        with patch('controller.startup_policy.decide_next') as planner:
            self.assertIs(decide_session(s,c,self.obs,BASE,sidecar(BASE,c),selection=self.choice),planner.return_value)
            planner.assert_called_once()
