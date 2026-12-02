import copy
import json
import unittest
import tempfile
from pathlib import Path
from assignment_contract import *


def fixture():
    pin=dict(skill_id=SKILL_ID,version='30.4.2',manifest_sha256='1'*64,contract_version=CONTRACT,contract_sha256=file_sha(Path(__file__).resolve().parents[1]/ 'assignment_contract.py'))
    return dict(contract_version=CONTRACT,assignment_id='assignment-1',run_id='run-1',run_plan_digest='2'*64,ticket=42,agent_id='a1',session_id='s1',mode='TEST',speed='FAST',route='browser',repository=TEST_REPO,repository_id=TEST_REPO_ID,integration_branch='sandbox-dev',protected_refs=['sandbox-main'],base_sha='3'*40,workspace=TEMP_ROOT+r'\run-1\ticket-42',slack_workspace_id='TEXAMPLE123',slack_channel_id='CEXAMPLE123',finalizer='supervisor',operations=['read','edit','test','commit','checkpoint','cleanup'],authority_ref='verified-host-assignment-42',developer_pin=pin)

class WireTests(unittest.TestCase):
    def test_valid(self): self.assertEqual(validate_assignment(fixture()),[])
    def test_host_independent(self):
        a=fixture(); self.assertTrue(authorize_record(a,a,a['developer_pin']));self.assertFalse(authorize_record(a,copy.deepcopy(a),a['developer_pin'],host_verified=True))
    def test_scope_drift(self):
        a=fixture(); b=dict(a,ticket=43);self.assertTrue(authorize_record(b,a,a['developer_pin'],host_verified=True))
    def test_pin_drift(self):
        a=fixture(); p=dict(a['developer_pin'],version='31.0.0');self.assertTrue(authorize_record(a,a,p,host_verified=True))
    def test_future_version(self):
        a=fixture();a['developer_pin']['version']='99.2.1';self.assertEqual(validate_assignment(a),[])
    def test_incompatible_wire(self):
        a=fixture();a['developer_pin']['contract_version']='2.0.0';self.assertTrue(validate_assignment(a))
    def test_unknown_fields(self):self.assertTrue(validate_assignment(dict(fixture(),override=True)))
    def test_test_repo(self):self.assertTrue(validate_assignment(dict(fixture(),repository='owner/production')))
    def test_test_branch(self):self.assertTrue(validate_assignment(dict(fixture(),integration_branch='sandbox-main')))
    def test_finalizer(self):self.assertTrue(validate_assignment(dict(fixture(),finalizer='developer')))
    def test_no_worker_publication(self):
        for op in ('push','merge','close','update_ticket','create_pr','deploy'):
            self.assertTrue(validate_assignment(dict(fixture(),operations=['read',op])))
    def test_speed(self):self.assertTrue(validate_assignment(dict(fixture(),speed='NORMAL')))
    def test_paths(self):
        for p in [TEMP_ROOT,TEMP_ROOT+'-other\\run',TEMP_ROOT+r'\..\agent-notifier',TEMP_ROOT+r'\run\file:stream',TEMP_ROOT+r'\run\NUL',r'C:\Users\mojo\Desktop\workspace\agent-notifier\work']:
            self.assertFalse(workspace_ok(p),p)
    def test_result_binding(self):
        a=fixture();r=dict(contract_version=CONTRACT,assignment_digest=digest(a),assignment_id=a['assignment_id'],outcome='CANDIDATE_READY',candidate_sha='4'*40,evidence=['check receipt'],cleanup_status='pending');self.assertFalse(validate_result(r,a));self.assertTrue(validate_result(dict(r,assignment_digest='a'*64),a));self.assertTrue(validate_result(dict(r,outcome='DELIVERY_REPORTED'),a))
    def test_operate(self):
        a=dict(fixture(),mode='OPERATE',repository='owner/project',repository_id=999,integration_branch='project-dev',protected_refs=['master','project-prod'],finalizer='developer');self.assertFalse(validate_assignment(a));self.assertTrue(validate_assignment(dict(a,integration_branch='project-prod')))
    def test_package_upgrade(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'controller').mkdir();files={'SKILL.md':'skill','BROWSER-PROMPT.md':'browser','controller/managed_assignment.py':'# fixture'}
            for k,v in files.items():(root/k).write_text(v)
            (root/'assignment_contract.py').write_bytes((Path(__file__).resolve().parents[1]/ 'assignment_contract.py').read_bytes())
            def publish(ver):
                (root/'assignment-capabilities.json').write_text(json.dumps(dict(skill_id=SKILL_ID,version=ver,contracts=[CONTRACT],capabilities=list(CAPABILITIES))))
                hashes={p.relative_to(root).as_posix():file_sha(p) for p in root.rglob('*') if p.is_file() and p.name!='MANIFEST.json'}
                (root/'MANIFEST.json').write_text(json.dumps(dict(version=ver,files=hashes)))
            publish('30.4.2'); old=inspect_package(root);publish('31.1.0');new=inspect_package(root);self.assertEqual(old['contract_sha256'],new['contract_sha256']);self.assertNotEqual(old['manifest_sha256'],new['manifest_sha256']);self.assertEqual(new['version'],'31.1.0');(root/'SKILL.md').write_text('tampered');self.assertRaises(ValueError,inspect_package,root)

class ManagedStartupTests(unittest.TestCase):
    def test_managed_startup_inherits_fast(self):
        from controller.managed_assignment import managed_startup
        from controller.startup_policy import startup_gate
        root=Path(__file__).resolve().parents[1];a=fixture();a['developer_pin']=inspect_package(root)
        selection=managed_startup(a,copy.deepcopy(a),a['developer_pin'],root,host_verified=True)
        self.assertIsNone(startup_gate(a['assignment_id'],a['session_id'],selection))
        self.assertEqual(startup_gate(a['assignment_id'],'wrong',selection).action,'ASK_SPEED')
        self.assertEqual(startup_gate('different-assignment',a['session_id'],selection).action,'RECONCILE_MANAGED_ASSIGNMENT')
    def test_managed_unverified(self):
        from controller.managed_assignment import managed_startup
        a=fixture();self.assertRaises(ValueError,managed_startup,a,a,a['developer_pin'],Path(__file__).resolve().parents[1])
