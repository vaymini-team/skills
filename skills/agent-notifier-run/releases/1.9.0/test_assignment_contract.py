import copy
import json
import unittest
import tempfile
from pathlib import Path
from assignment_contract import *


def fixture():
    pin=dict(skill_id=SKILL_ID,version='30.4.0',manifest_sha256='1'*64,contract_version=CONTRACT,contract_sha256=file_sha(Path(__file__).with_name('assignment_contract.py')))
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
            (root/'assignment_contract.py').write_bytes(Path(__file__).with_name('assignment_contract.py').read_bytes())
            def publish(ver):
                (root/'assignment-capabilities.json').write_text(json.dumps(dict(skill_id=SKILL_ID,version=ver,contracts=[CONTRACT],capabilities=list(CAPABILITIES))))
                hashes={p.relative_to(root).as_posix():file_sha(p) for p in root.rglob('*') if p.is_file() and p.name!='MANIFEST.json'}
                (root/'MANIFEST.json').write_text(json.dumps(dict(version=ver,files=hashes)))
            publish('30.4.0'); old=inspect_package(root);publish('31.1.0');new=inspect_package(root);self.assertEqual(old['contract_sha256'],new['contract_sha256']);self.assertNotEqual(old['manifest_sha256'],new['manifest_sha256']);self.assertEqual(new['version'],'31.1.0');(root/'SKILL.md').write_text('tampered');self.assertRaises(ValueError,inspect_package,root)

class AdapterTests(unittest.TestCase):
    def inputs(self):
        from test_run_plan import valid,binding
        from run_state import initialize
        p,b=valid(),binding();s=initialize(p,b);a=fixture();a['run_plan_digest']=digest(p)
        w=s['waves'][0];w['capacity_observed']={'sessions':2,'host_capacity':4,'evidence':'fixture'}
        w['slots'][0].update(issue_number=42,outcome='active',agent='a1',session='s1',stages={'intake':'fixture'},assignment_record={'assignment':copy.deepcopy(a),'digest':digest(a)})
        return p,b,s,a
    def test_active_slot(self):
        from developer_adapter import prepare_test_assignment
        p,b,s,a=self.inputs(); self.assertEqual(prepare_test_assignment(p,b,s,a,copy.deepcopy(a),a['developer_pin'],host_verified=True),[])
    def test_unknown_ticket(self):
        from developer_adapter import prepare_test_assignment
        p,b,s,a=self.inputs();a['ticket']=43;self.assertTrue(prepare_test_assignment(p,b,s,a,a,a['developer_pin'],host_verified=True))
    def test_channel_mismatch(self):
        from developer_adapter import prepare_test_assignment
        p,b,s,a=self.inputs();a['slack_channel_id']='CWRONG123456';self.assertTrue(prepare_test_assignment(p,b,s,a,a,a['developer_pin'],host_verified=True))
    def test_unverified(self):
        from developer_adapter import prepare_test_assignment
        p,b,s,a=self.inputs();self.assertTrue(prepare_test_assignment(p,b,s,a,a,a['developer_pin']))

    def test_active_pin_replacement_rejected_even_with_replacement_expected(self):
        from developer_adapter import prepare_test_assignment
        p,b,s,a=self.inputs();a['developer_pin']=dict(a['developer_pin'],version='31.0.0');self.assertTrue(prepare_test_assignment(p,b,s,a,copy.deepcopy(a),a['developer_pin'],host_verified=True))
    def test_checkpoint_preserves_pin(self):
        from run_state import save_new,checkpoint
        p,b,s,a=self.inputs()
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';save_new(path,s);n=copy.deepcopy(s);n['revision']=1
            record=n['waves'][0]['slots'][0]['assignment_record'];record['assignment']['developer_pin']['version']='31.0.0';record['digest']=digest(record['assignment'])
            with self.assertRaisesRegex(ValueError,'immutable'):checkpoint(path,n,p,b)
            self.assertEqual(read(path),s)
    def test_missing_pin_or_bad_digest(self):
        from run_state import validate
        p,b,s,a=self.inputs();s['waves'][0]['slots'][0]['assignment_record']['digest']='0'*64;self.assertTrue(validate(s,p,b))
        s['waves'][0]['slots'][0]['assignment_record']=None;self.assertTrue(validate(s,p,b))
    def test_legacy_schema_is_not_silently_migrated(self):
        from run_state import validate
        p,b,s,a=self.inputs();s['schema']=1;self.assertTrue(validate(s,p,b))
    def test_duplicate_assignment_id(self):
        from run_state import validate
        p,b,s,a=self.inputs();bslot=s['waves'][0]['slots'][1];other=dict(a,ticket=43,agent_id='a2',session_id='s2',workspace=TEMP_ROOT+r'\run-1\ticket-43');bslot.update(issue_number=43,outcome='active',agent='a2',session='s2',stages={'intake':'fixture'},assignment_record={'assignment':other,'digest':digest(other)});self.assertTrue(any('duplicate assignment ID' in e for e in validate(s,p,b)))
    def test_unsupported_speed_rejected_at_preflight(self):
        from validate_run_plan import validate
        p,b,s,a=self.inputs();self.assertTrue(validate(dict(p,speed='NORMAL'),b));self.assertTrue(validate(dict(p,speed='CAREFUL'),b))
