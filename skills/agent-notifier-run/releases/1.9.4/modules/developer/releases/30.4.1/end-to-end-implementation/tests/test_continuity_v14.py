import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from controller.continuity_policy import LimitObservation, Route, ContinuityContext, plan_continuity, decide_continuity
from controller.startup_policy import StartupSelection
from controller.recovery_policy import RecoveryContext
from test_policy import observation, records, op
from test_governance import BASE, sidecar

NOW=datetime(2026,11,27,tzinfo=timezone.utc)
class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.o=observation(activity='LOCKED')
        self.s=LimitObservation('ticket-1','s1',1,'ChatGPT','profile-a','CONVERSATION_LIMIT',True,'host-event-1')
        self.a=Route('a','ChatGPT','profile-a',2,True,True,True,True,True,True,True,True)
        self.b=replace(self.a,route_id='b',provider='Codex',account_id='profile-b',priority=1)
        self.c=ContinuityContext('ticket-1','s1',1,NOW,True,True,True,registry_checked=True,routes=(self.a,self.b))
    def p(self,o=None,s=None,c=None,**kw): return plan_continuity(o or self.o,s or self.s,c or self.c,**kw)
    def test_conversation_same_profile(self): self.assertEqual(self.p().route_id,'a')
    def test_other_provider_if_unavailable(self): self.assertEqual(self.p(c=replace(self.c,routes=(replace(self.a,available=False),self.b))).route_id,'b')
    def test_quota_alternative(self): self.assertEqual(self.p(s=replace(self.s,kind='USAGE_LIMIT'),o=replace(self.o,quota_permits=False)).route_id,'b')
    def test_rate_alternative_allowed(self): self.assertEqual(self.p(s=replace(self.s,kind='RATE_LIMIT',retry_after=NOW+timedelta(hours=1)),o=replace(self.o,retry_after_pending=True)).route_id,'b')
    def test_rate_no_same_profile(self): self.assertEqual(self.p(s=replace(self.s,kind='RATE_LIMIT',retry_after=NOW+timedelta(hours=1)),c=replace(self.c,routes=(self.a,),monitoring_supported=True)).action,'WAIT_FOR_ACCESS')
    def test_elapsed_timer_not_access(self): self.assertEqual(self.p(s=replace(self.s,kind='USAGE_LIMIT',reset_at=NOW-timedelta(hours=1)),c=replace(self.c,routes=(self.a,),monitoring_supported=True)).action,'WAIT_FOR_ACCESS')
    def test_reset_verified(self): self.assertEqual(self.p(s=replace(self.s,kind='USAGE_LIMIT',access_restored_verified=True),o=replace(self.o,activity='ENDED')).action,'RECONCILE_RESUME')
    def test_retry_not_elapsed(self): self.assertNotEqual(self.p(s=replace(self.s,kind='RATE_LIMIT',access_restored_verified=True,retry_after=NOW+timedelta(minutes=5)),o=replace(self.o,activity='ENDED')).action,'RECONCILE_RESUME')
    def test_wait_timestamp(self):
        t=NOW+timedelta(hours=2); d=self.p(s=replace(self.s,kind='USAGE_LIMIT',reset_at=t),c=replace(self.c,routes=(),monitoring_supported=True)); self.assertEqual((d.action,d.not_before),('WAIT_FOR_ACCESS',t))
    def test_unknown_reset(self): self.assertIsNone(self.p(s=replace(self.s,kind='USAGE_LIMIT'),c=replace(self.c,routes=(),monitoring_supported=True)).not_before)
    def test_manual_fallback(self): self.assertEqual(self.p(s=replace(self.s,kind='USAGE_LIMIT'),c=replace(self.c,routes=())).action,'MANUAL_RESUME')
    def test_independent(self): self.assertEqual(self.p(c=replace(self.c,routes=(),independent_work_verified=True)).action,'CONTINUE_OTHER_WORK')
    def test_stop(self): self.assertEqual(self.p(stopped=True).action,'STOP')
    def test_pause(self): self.assertEqual(self.p(paused=True).action,'STOP')
    def test_revocation(self): self.assertEqual(self.p(authority_revoked=True).action,'STOP')
    def test_stale(self): self.assertEqual(self.p(s=replace(self.s,generation=0)).action,'RECONCILE')
    def test_unverified(self): self.assertEqual(self.p(s=replace(self.s,verified=False)).action,'INSPECT_LIMIT')
    def test_empty_evidence(self): self.assertEqual(self.p(s=replace(self.s,evidence_ref=' ')).action,'INSPECT_LIMIT')
    def test_busy(self): self.assertEqual(self.p(o=replace(self.o,activity='BUSY')).action,'OBSERVE')
    def test_reservation(self): self.assertEqual(self.p(o=replace(self.o,dispatch_pending=True)).action,'OBSERVE')
    def test_unknown_activity(self): self.assertEqual(self.p(o=replace(self.o,activity='UNKNOWN')).action,'INSPECT_ACTIVITY')
    def test_authority(self): self.assertEqual(self.p(o=replace(self.o,authority_current=False)).action,'RECONCILE_AUTHORITY')
    def test_unknown_op(self): self.assertEqual(self.p(unknown_operation=True).action,'RECONCILE_OPERATION')
    def test_checkpoint(self): self.assertEqual(self.p(c=replace(self.c,checkpoint_verified=False)).action,'PRESERVE_OR_REBUILD')
    def test_dirty(self): self.assertEqual(self.p(c=replace(self.c,dirty_work_recoverable=False)).action,'PRESERVE_OR_REBUILD')
    def test_fence(self): self.assertEqual(self.p(o=replace(self.o,old_owner_fenced=False)).action,'FENCE_OLD_OWNER')
    def test_no_transfer_grant(self): self.assertEqual(self.p(c=replace(self.c,same_task_handover_authorized=False)).action,'MANUAL_RESUME')
    def test_registry_discovery(self): self.assertEqual(self.p(c=replace(self.c,registry_checked=False)).action,'DISCOVER_ROUTES')
    def test_no_unverified_routes(self):
        for field in ('available','availability_verified','authorized','provider_rules_permit','transfer_permitted','capability_verified','cost_permitted','adapter_supported'):
            with self.subTest(field=field): self.assertEqual(self.p(c=replace(self.c,routes=(replace(self.a,**{field:False}),))).action,'MANUAL_RESUME')
    def test_failed_route(self): self.assertEqual(self.p(c=replace(self.c,routes=(replace(self.a,failed_under_same_conditions=True),self.b))).route_id,'b')
    def test_duplicate_registry(self): self.assertEqual(self.p(c=replace(self.c,routes=(self.a,self.a))).action,'RECONCILE')
    def test_naive_time(self): self.assertEqual(self.p(s=replace(self.s,reset_at=NOW.replace(tzinfo=None))).action,'RECONCILE')
    def test_compact(self): self.assertEqual(self.p(o=replace(self.o,activity='ENDED'),s=replace(self.s,kind='CONTEXT_LIMIT'),c=replace(self.c,compact_supported=True,compact_authorized=True)).action,'COMPACT_CONTEXT')
    def test_compact_attempted(self): self.assertEqual(self.p(o=replace(self.o,activity='ENDED'),s=replace(self.s,kind='CONTEXT_LIMIT'),c=replace(self.c,compact_supported=True,compact_authorized=True,compact_attempted=True)).action,'SELECT_SUCCESSOR')
    def test_no_compact_hard_limit(self): self.assertEqual(self.p(c=replace(self.c,compact_supported=True,compact_authorized=True)).action,'SELECT_SUCCESSOR')
    def test_wrapper_gate(self):
        s,c=records(); d=decide_continuity(s,c,self.o,BASE,sidecar(BASE,c),signal=self.s,continuity=self.c); self.assertEqual(d.action,'ASK_SPEED')
    def wrapper(self, *, g=BASE, change=None, recovery=None):
        s,c=records();
        if change: change(s,c)
        return decide_continuity(s,c,self.o,g,sidecar(g,c),selection=StartupSelection('ticket-1','s1',True,'FAST',True),signal=self.s,continuity=self.c,recovery=recovery)
    def test_wrapper_successor(self): self.assertEqual(self.wrapper().action,'SELECT_SUCCESSOR')
    def test_wrapper_no_replacement_permission(self): self.assertEqual(self.wrapper(change=lambda s,c:c['permissions'].update(replacement_session='NO')).action,'MANUAL_RESUME')
    def test_wrapper_policy(self): self.assertEqual(self.wrapper(g=replace(BASE,policy_current=False)).action,'RECONCILE_AUTHORITY')
    def test_wrapper_unknown(self): self.assertEqual(self.wrapper(change=lambda s,c:c['operations'].append(op())).action,'RECONCILE_OPERATION')
    def test_wrapper_revoked(self): self.assertEqual(self.wrapper(recovery=RecoveryContext('ticket-1','s1',1,authority_revoked=True)).action,'STOP')

    def test_wrapper_partial_observation(self):
        s,c=records(); d=decide_continuity(s,c,self.o,BASE,sidecar(BASE,c),selection=StartupSelection('ticket-1','s1',True,'FAST',True),signal=self.s); self.assertEqual(d.action,'RECONCILE')
    def test_wrapper_normal_path(self):
        from unittest.mock import patch
        s,c=records()
        with patch('controller.continuity_policy.decide_session') as normal:
            d=decide_continuity(s,c,self.o,BASE,sidecar(BASE,c),selection=StartupSelection('ticket-1','s1',True,'FAST',True),recovery=RecoveryContext('ticket-1','s1',1),original_required_ids={'B'})
            self.assertIs(d,normal.return_value)
    def test_wrapper_rollover(self):
        s,c=records(); d=decide_continuity(s,c,self.o,BASE,sidecar(BASE,c),selection=StartupSelection('ticket-1','s1',same_task_rollover_verified=True),signal=self.s,continuity=self.c); self.assertEqual(d.action,'SELECT_SUCCESSOR')
    def test_wrapper_stale_sidecar(self):
        s,c=records(); sc=sidecar(BASE,c); sc['sequence']=0
        d=decide_continuity(s,c,self.o,BASE,sc,selection=StartupSelection('ticket-1','s1',True,'FAST',True),signal=self.s,continuity=self.c); self.assertEqual(d.action,'RECONCILE')
