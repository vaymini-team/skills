import copy
import json
import unittest
from pathlib import Path
from validate_run_plan import FIXED, validate as strict_validate, reject_duplicates, digest


def connection(i, method='edge-cdp'):
    return dict(agent=f'a{i}',method=method,environment='TEST',observer_instance='test-observer',browser_instance='edge-test',profile_id='test-profile',window_id='window-1',target_id=f'target-{i}',conversation_id=f'conversation-{i}',extension_id='extension-test',driver='playwright' if method in ('edge-cdp','extension-and-cdp') else 'extension',cdp=dict(endpoint='http://127.0.0.1:9222',pid=1234,process_started_at='2026-11-28T00:00:00Z') if method in ('edge-cdp','extension-and-cdp') else None,evidence={k:'fixture' for k in ('route_support','window','profile','pairing','target','isolation','endpoint')})

def binding():
    return dict(FIXED,schema=3,run_id='run-1',slack_channel_id='CEXAMPLE123',slack_workspace_id='TEXAMPLE123',supervisor_instance='test-supervisor',observer_instance='test-observer',source_sha='a'*40,host_capacity=4,agents=[dict(id=f'a{i}',provider='codex' if i==3 else 'chatgpt',route='native' if i==3 else 'browser',session=f's{i}',eligible=True,approved=True,enabled=True,evidence='fixture') for i in range(1,4)],browser_connections=[connection(1),connection(2)],evidence={k:'fixture' for k in ('repository','slack','instances','credentials','isolation','roster','capacity','authority')})

def valid():
    b=binding()
    return dict(FIXED,schema=3,run_id='run-1',binding_digest=digest(b), mode='TEST',speed='FAST', slack_channel_id=b['slack_channel_id'], instance_identity_verified=True,
                channel_binding_verified=True, credential_scope_verified=True, repository_identity_verified=True,
                isolation_verified=True, run_authorized=True, waves=[2,4,6,8,10], route='browser-only',browser_method='edge-cdp',
                fallback='none', pattern='parallel', concurrency=2, distinct_ready_sessions=2, host_capacity=4,
                intake='fresh',issue_numbers=[],agents=['a1','a2'],scenarios=['end-to-end'],fault_injection_authorized=False,cleanup='automatic',finish='pause-test-dispatch',production_writes=False, paid_fallback=False, new_installation=False,
                modify_protected_reference=False)

def validate(p): return strict_validate(p,binding())


class PlanTests(unittest.TestCase):
    def test_valid_all_waves(self): self.assertEqual(validate(valid()), [])
    def test_valid_individual_waves(self):
        for n in (2,4,6,8,10): self.assertEqual(validate(dict(valid(), waves=[n])), [])
    def test_fixed_destinations(self):
        for key in FIXED:
            self.assertTrue(validate(dict(valid(), **{key: 'wrong'})))
    def test_production_repo(self): self.assertTrue(validate(dict(valid(), repository='vaymini-team/VayMini-Agent-Notifier')))
    def test_production_port(self): self.assertTrue(validate(dict(valid(), supervisor_port=47811)))
    def test_missing_channel(self): self.assertTrue(validate(dict(valid(), slack_channel_id=None)))
    def test_missing_live_claims(self):
        for key in ('instance_identity_verified','channel_binding_verified','credential_scope_verified','repository_identity_verified','isolation_verified','run_authorized'):
            p=valid(); del p[key]; self.assertTrue(validate(p))
    def test_browser_fallback(self): self.assertTrue(validate(dict(valid(), fallback='browser-to-native')))
    def test_native_route(self): self.assertFalse(validate(dict(valid(), route='native-only',browser_method='none',agents=['a3'],distinct_ready_sessions=1,concurrency=1)))
    def test_hybrid_route(self): self.assertFalse(validate(dict(valid(), route='hybrid', fallback='browser-to-native',agents=['a1','a3'])))
    def test_hybrid_implicit(self): self.assertTrue(validate(dict(valid(), route='hybrid', fallback=None)))
    def test_wrong_waves(self):
        for w in ([],[1],[3],[10,2],[2,2],[True],['2'],None): self.assertTrue(validate(dict(valid(),waves=w)))
    def test_capacity(self): self.assertTrue(validate(dict(valid(),concurrency=4)))
    def test_serial(self):
        self.assertTrue(validate(dict(valid(),pattern='serial')))
        self.assertFalse(validate(dict(valid(),pattern='serial',concurrency=1)))
    def test_bool_capacity(self): self.assertTrue(validate(dict(valid(),concurrency=True)))
    def test_existing(self): self.assertFalse(validate(dict(valid(),waves=[2],intake='existing',issue_numbers=[21,22])))
    def test_existing_duplicate(self): self.assertTrue(validate(dict(valid(),waves=[2],intake='existing',issue_numbers=[21,21])))
    def test_existing_wrong_count(self): self.assertTrue(validate(dict(valid(),waves=[2],intake='existing',issue_numbers=[21])))
    def test_prohibited_flags(self):
        for k in ('production_writes','paid_fallback','new_installation','modify_protected_reference'):
            self.assertTrue(validate(dict(valid(), **{k:True})))
    def test_wrong_mode(self): self.assertTrue(validate(dict(valid(),mode='OPERATE')))
    def test_duplicate_json(self):
        with self.assertRaises(ValueError): json.loads('{"mode":"TEST","mode":"OPERATE"}',object_pairs_hook=reject_duplicates)
    def test_profile_matches(self):
        p=json.loads(Path(__file__).with_name('test-profile.json').read_text())
        self.assertEqual({k:p[k] for k in FIXED},FIXED)
        self.assertIsNone(p['slack_channel_id'])
    def test_non_object(self): self.assertTrue(validate([]))

if __name__ == '__main__': unittest.main()
