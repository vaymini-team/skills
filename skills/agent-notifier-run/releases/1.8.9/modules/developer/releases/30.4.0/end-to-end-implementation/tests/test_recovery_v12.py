import unittest
from dataclasses import replace
from controller.policy import Decision
from controller.recovery_policy import Route, RecoveryContext, choose_recovery, decide_next, METHODS
from test_policy import records, observation, op
from test_governance import BASE, APPROVED, sidecar
from test_lifecycle_v11 import O, BACKLOG

OBS=observation()
R=RecoveryContext(OBS.task_id, OBS.session_id, OBS.generation, diagnosis_authorized=True)

def route(method, n=0, key=None, **kwargs):
    return Route(method,key or method,failures_unchanged=n,**({'authorized':True,'viable':True}|kwargs))

class RecoveryV12(unittest.TestCase):
    def choose(self, context=R, obs=OBS, action='HOLD', **kw):
        return choose_recovery(Decision(action,'test prerequisite'),obs,context,**kw)
    def project(self, g=BASE, context=R, obs=OBS, pair=None):
        s,c=pair or records()
        return decide_next(s,c,obs,g,sidecar(g,c),original_required_ids=['B'],lifecycle=O,recovery=context)
    def test_all_methods_selectable(self):
        for method in METHODS:
            with self.subTest(method=method):
                d=self.choose(replace(R,routes=(route(method),)))
                self.assertEqual((d.action,d.method),('EXECUTE_RECOVERY_STEP',method))
    def test_undiscovered_is_not_exhausted(self): self.assertEqual(self.choose().action,'DISCOVER_RECOVERY')
    def test_true_external_deferral(self): self.assertEqual(self.choose(replace(R,exhaustion_verified=True,external_dependency='Physical device offline')).action,'DEFER_EXTERNAL')
    def test_missing_exact_dependency(self): self.assertEqual(self.choose(replace(R,exhaustion_verified=True,external_dependency='  ')).action,'DISCOVER_RECOVERY')
    def test_unproven_exhaustion(self): self.assertEqual(self.choose(replace(R,external_dependency='Device offline')).action,'DISCOVER_RECOVERY')
    def test_route_beats_deferral(self): self.assertEqual(self.choose(replace(R,exhaustion_verified=True,external_dependency='X',routes=(route('INSPECT_BLOCKER'),))).action,'EXECUTE_RECOVERY_STEP')
    def test_independent_beats_deferral(self): self.assertEqual(self.choose(replace(R,independent_work_verified=True,exhaustion_verified=True,external_dependency='X')).action,'CONTINUE_OTHER_WORK')
    def test_method_budget(self): self.assertEqual(self.choose(replace(R,routes=(route('ALTERNATIVE_TOOL',3),route('RECOVER_ENVIRONMENT')))).method,'RECOVER_ENVIRONMENT')
    def test_changed_conditions(self): self.assertEqual(self.choose(replace(R,routes=(route('ALTERNATIVE_TOOL',3,'old'),route('ALTERNATIVE_TOOL',0,'new')))).evidence_key,'new')
    def test_two_prior_failures(self): self.assertEqual(self.choose(replace(R,routes=(route('ALTERNATIVE_TOOL',2),))).action,'EXECUTE_RECOVERY_STEP')
    def test_unverified_route(self): self.assertEqual(self.choose(replace(R,routes=(route('ALTERNATIVE_TOOL',viable=False),))).action,'DISCOVER_RECOVERY')
    def test_unauthorized_route(self): self.assertEqual(self.choose(replace(R,routes=(route('ALTERNATIVE_TOOL',authorized=False),))).action,'DISCOVER_RECOVERY')
    def test_no_diagnostic_grant(self): self.assertEqual(self.choose(replace(R,diagnosis_authorized=False,routes=(route('ALTERNATIVE_TOOL'),))).action,'HOLD')
    def test_revocation(self): self.assertEqual(self.choose(replace(R,authority_revoked=True),action='PROMOTE_PROD').action,'HOLD')
    def test_stop(self): self.assertEqual(self.choose(obs=replace(OBS,stop_requested=True)).action,'STOP')
    def test_pause(self): self.assertEqual(self.choose(state='PAUSED').action,'STOP')
    def test_cancel(self): self.assertEqual(self.choose(state='CANCELLED').action,'STOP')
    def test_busy(self): self.assertEqual(self.choose(obs=replace(OBS,activity='BUSY')).action,'OBSERVE')
    def test_pending(self): self.assertEqual(self.choose(obs=replace(OBS,dispatch_pending=True)).action,'OBSERVE')
    def test_unknown_activity(self): self.assertEqual(self.choose(obs=replace(OBS,activity='UNKNOWN')).action,'INSPECT_ACTIVITY')
    def test_quota(self): self.assertEqual(self.choose(obs=replace(OBS,quota_permits=False)).action,'SUSPEND')
    def test_retry_after(self): self.assertEqual(self.choose(obs=replace(OBS,retry_after_pending=True)).action,'SUSPEND')
    def test_stale_context(self): self.assertEqual(self.choose(replace(R,generation=R.generation+1)).action,'RECONCILE')
    def test_foreign(self): self.assertEqual(self.choose(foreign=True).action,'RECONCILE')
    def test_duplicate_route(self): self.assertEqual(self.choose(replace(R,routes=(route('INSPECT_BLOCKER'),route('INSPECT_BLOCKER')))).action,'RECONCILE')
    def test_invalid_route(self): self.assertEqual(self.choose(replace(R,routes=(route('UNKNOWN'),))).action,'RECONCILE')
    def test_unknown_write_first(self): self.assertEqual(self.choose(replace(R,routes=(route('DISCOVER_POLICY'),route('RECONCILE_OPERATION'))),unknown_operation=True).method,'RECONCILE_OPERATION')
    def test_no_replay(self): self.assertEqual(self.choose(replace(R,routes=(route('REPAIR_BOARD_STATUS'),),independent_work_verified=True),unknown_operation=True).action,'DISCOVER_RECOVERY')
    def test_missing_authority_discovery(self): self.assertEqual(self.choose(replace(R,routes=(route('RECONCILE_AUTHORITY'),route('REPAIR_BOARD_STATUS'))),obs=replace(OBS,authority_current=False)).method,'RECONCILE_AUTHORITY')
    def test_locked_no_prompt(self): self.assertEqual(self.choose(replace(R,routes=(route('REPAIR_BOARD_STATUS'),route('RECOVER_SESSION'))),obs=replace(OBS,activity='LOCKED')).method,'RECOVER_SESSION')
    def test_regular_action_unchanged(self): self.assertEqual(self.choose(action='PROMOTE_TEST').action,'PROMOTE_TEST')
    def test_project_policy_recovery(self): self.assertEqual(self.project(replace(BASE,policy_current=False),replace(R,routes=(route('DISCOVER_POLICY'),))).method,'DISCOVER_POLICY')
    def test_project_owner_recovery(self): self.assertEqual(self.project(replace(BASE,owner_current=False),replace(R,routes=(route('RECONCILE_OWNERSHIP'),))).method,'RECONCILE_OWNERSHIP')
    def test_project_mapping_recovery(self): self.assertEqual(self.project(replace(BASE,mapping_verified=False),replace(R,routes=(route('DISCOVER_BRANCH_MAPPING'),))).method,'DISCOVER_BRANCH_MAPPING')
    def test_project_pickup(self): self.assertEqual(self.project(BACKLOG).action,'SET_DEV_STATUS')
    def test_project_no_release_approval(self): self.assertNotEqual(self.project(replace(APPROVED,approval_current=False),replace(R,routes=(route('GENERATE_EVIDENCE'),))).action,'PROMOTE_PROD')
    def test_project_unknown_write(self):
        s,c=records(); c['operations']=[op()]
        self.assertEqual(self.project(context=replace(R,routes=(route('RECONCILE_OPERATION'),)),pair=(s,c)).method,'RECONCILE_OPERATION')
    def test_project_stale_record(self): self.assertEqual(self.project(obs=replace(OBS,generation=OBS.generation+1)).action,'RECONCILE')
    def test_project_recovery_loop(self):
        # Simulated effects, not live Git. No extra authorization prompts.
        g=replace(BACKLOG,policy_current=False,mapping_verified=False)
        self.assertEqual(self.project(g,replace(R,routes=(route('DISCOVER_POLICY'),))).method,'DISCOVER_POLICY')
        g=replace(g,policy_current=True)
        self.assertEqual(self.project(g,replace(R,routes=(route('DISCOVER_BRANCH_MAPPING'),))).method,'DISCOVER_BRANCH_MAPPING')
        g=replace(g,mapping_verified=True)
        self.assertEqual(self.project(g).action,'SET_DEV_STATUS')
