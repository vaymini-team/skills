import copy,json,tempfile,unittest
from pathlib import Path
from test_run_plan import binding,valid
from test_cleanup import ledger,record,T,U
from validate_run_plan import validate,digest,wave_limit
from validate_cleanup import validate as clean,PRODUCTION
from run_state import initialize,validate as state_validate,closeout,checkpoint,save_new,STAGES,report

class StrictTests(unittest.TestCase):
    def test_extra_fields(self):
        for key in ('skip_cleanup','agent_roster','protected_branch','extra'):
            self.assertTrue(validate(dict(valid(),**{key:True}),binding()))
    def test_wrong_channel(self):self.assertTrue(validate(dict(valid(),slack_channel_id='COTHER12345'),binding()))
    def test_changed_binding(self):
        b=binding();b['slack_channel_id']='COTHER12345';self.assertTrue(validate(valid(),b))
    def test_missing_binding(self):self.assertTrue(validate(valid()))
    def test_fresh_existing(self):self.assertTrue(validate(dict(valid(),issue_numbers=[1,2]),binding()))
    def test_disabled_agent(self):
        b=binding();b['agents'][0]['enabled']=False;p=dict(valid(),binding_digest=digest(b));self.assertTrue(validate(p,b))
    def test_unapproved_agent(self):
        b=binding();b['agents'][0]['approved']=False;self.assertTrue(validate(dict(valid(),binding_digest=digest(b)),b))
    def test_alias(self):
        b=binding();b['agents'][1]['session']=' S1 ';self.assertTrue(validate(dict(valid(),binding_digest=digest(b)),b))
    def test_no_skip(self):self.assertTrue(validate(dict(valid(),cleanup='skip'),binding()))
    def test_scenario(self):
        p=dict(valid(),scenarios=['service-restart']);self.assertTrue(validate(p,binding()));p['fault_injection_authorized']=True;self.assertFalse(validate(p,binding()))
    def test_wave_limit(self):
        p=dict(valid(),concurrency=10);self.assertEqual([wave_limit(p,n,5,5) for n in p['waves']],[2,4,5,5,5]);self.assertEqual(wave_limit(p,10,0,5),0)
    def test_false_schema(self):self.assertTrue(validate(dict(valid(),schema=True),binding()))
class LedgerTests(unittest.TestCase):
    def test_missing_inventory(self):self.assertTrue(clean(dict(record(),resources=[]),ledger()))
    def test_wrong_ledger_digest(self):self.assertTrue(clean(dict(record(),ledger_digest='c'*64),ledger()))
    def test_protected_path(self):
        for path in (PRODUCTION,PRODUCTION+r'\sub',r'C:\Users\mojo\Desktop\workspace'):
            l=ledger();l['resources'][0]['locator']=path;self.assertTrue(clean(record(l),l))
    def test_duplicate_path(self):
        l=ledger();x=dict(l['resources'][0],id='other',locator=l['resources'][0]['locator'].upper());l['resources'].append(x);self.assertTrue(clean(record(l),l))
    def test_nested_paths(self):
        l=ledger();x=dict(l['resources'][0],id='child',locator=l['resources'][0]['locator']+r'\child');l['resources'].append(x);self.assertTrue(clean(record(l),l))
    def test_missing_protection(self):
        l=ledger();l['protected_paths']=[r'C:\test-install'];self.assertTrue(clean(record(l),l))
    def test_bad_path(self):
        for path in ('C:\\',r'C:\temp\..\other',r'C:\temp\foo. ',r'\\server\share\file',r'C:\temp\file:stream'):
            l=ledger();l['resources'][0]['locator']=path;self.assertTrue(clean(record(l),l))
    def test_time_order(self):r=record();r['resources'][0]['completed_at']='2026-01-01T00:00:00Z';self.assertTrue(clean(r,ledger()))
    def test_boolean_checkpoints(self):self.assertTrue(clean(dict(record(),checkpoints={'run':True}),ledger()))
    def test_empty_inventory_valid_only_with_external_ledger(self):
        l=ledger();l['resources']=[];r=record(l);r['resources']=[];self.assertFalse(clean(r,l));self.assertTrue(clean(r))

class StateTests(unittest.TestCase):
    def setUp(self):self.p=valid();self.b=binding();self.s=initialize(self.p,self.b)
    def check(self):return state_validate(self.s,self.p,self.b)
    def test_init(self):self.assertFalse(self.check());self.assertEqual(sum(len(w['slots']) for w in self.s['waves']),30)
    def test_wrong_plan(self):self.s['plan_digest']='0'*64;self.assertTrue(self.check())
    def test_next_wave_early(self):self.s['waves'][1]['slots'][0]['issue_number']=24;self.assertTrue(self.check())
    def test_duplicate_issue(self):
        for s in self.s['waves'][0]['slots']:s['issue_number']=21
        self.assertTrue(self.check())
    def test_fake_pass(self):self.s['waves'][0]['slots'][0]['outcome']='passed';self.assertTrue(self.check())
    def test_peak(self):self.s['waves'][0].update(capacity_observed=dict(sessions=3,host_capacity=4,evidence='fixture'),peak_parallelism=3);self.assertTrue(self.check())
    def test_unsettled(self):self.s['waves'][0]['settled']=True;self.assertTrue(self.check())
    def test_uncertain_requeue(self):
        self.s['waves'][0]['slots'][0]['recovery']=[dict(action='proven-unsent-requeue',attempt_id='1',evidence='fixture',at=T,proven_unsent=False)];self.assertTrue(self.check())
    def test_budget(self):
        self.s['waves'][0]['slots'][0]['recovery']=[dict(action='reconnect',attempt_id=str(i),evidence='fixture',at=T,proven_unsent=False) for i in range(3)];self.assertTrue(self.check())
    def test_resume_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'run.json';save_new(path,self.s)
            with self.assertRaises(FileExistsError):save_new(path,self.s)
            n=copy.deepcopy(self.s);n['revision']=1;n['waves'][0]['slots'][0]['issue_number']=21;checkpoint(path,n,self.p,self.b)
            with self.assertRaises(ValueError):checkpoint(path,n,self.p,self.b)
            n['revision']=2;n['waves'][0]['slots'][0]['issue_number']=22
            with self.assertRaises(ValueError):checkpoint(path,n,self.p,self.b)
            self.assertEqual(json.loads(path.read_text())['waves'][0]['slots'][0]['issue_number'],21)
    def test_report(self):self.assertFalse(report(self.s)['all_slots_passed']);self.assertEqual(report(self.s)['waves'][0]['outcomes']['pending'],2)
    def test_closeout_reconcile(self):
        p=dict(self.p,waves=[2]);s=initialize(p,self.b);w=s['waves'][0];w.update(capacity_observed=dict(sessions=2,host_capacity=4,evidence='fixture'),peak_parallelism=2,queue_wait_seconds=1,elapsed_seconds=30,duplicate_submissions=0,session_isolation_evidence='fixture',settled=True,cleanup_evidence='fixture',cleanup_checkpoint_ids=['wave'])
        for i,x in enumerate(w['slots'],1):x.update(issue_number=20+i,outcome='passed',stages={k:'fixture receipt' for k in STAGES},agent=f'a{i}',session=f's{i}',active_seconds=10,queue_seconds=1,attempts_settled=True,test_checkpoint_ids=['test' if i==1 else 'test2'])
        from test_assignment_contract import fixture
        for x in w['slots']:
            a=dict(fixture(),ticket=x['issue_number'],assignment_id=f"assign-{x['issue_number']}",agent_id=x['agent'],session_id=x['session'],run_plan_digest=digest(p)); x['assignment_record']={'assignment':a,'digest':digest(a)}
        l=ledger();l['plan_digest']=digest(p);l['required_checkpoints'] += [dict(id=k,boundary=kind,wave=1,ticket=22,evidence='fixture') for k,kind in [('test2','test'),('ticket2','ticket')]];r=record(l)
        self.assertFalse(closeout(s,p,self.b,l,r));self.assertTrue(report(s)['all_slots_passed'])
        l['required_checkpoints'].pop();self.assertTrue(closeout(s,p,self.b,l,record(l)))
    def test_shared_restart(self):
        for x in self.s['waves'][0]['slots']:
            x['recovery']=[dict(action='service-restart',attempt_id='1',evidence='fixture',at=T,proven_unsent=False)]
        self.assertTrue(self.check())
    def test_wave_checkpoint_requires_separate_closeout(self):
        p=dict(self.p,waves=[2]);s=initialize(p,self.b);w=s['waves'][0]
        w.update(capacity_observed=dict(sessions=2,host_capacity=4,evidence='fixture'),peak_parallelism=0,queue_wait_seconds=0,elapsed_seconds=2,duplicate_submissions=0,session_isolation_evidence='fixture',settled=True,cleanup_evidence='fixture',cleanup_checkpoint_ids=['wave'])
        for x in w['slots']:x.update(outcome='not-run',hold_evidence='fixture no dispatch',attempts_settled=True)
        s['revision']=1
        l=ledger();l.update(plan_digest=digest(p),resources=[],required_checkpoints=[dict(id='wave',boundary='wave',wave=1,ticket=None,evidence='fixture')]);r=record(l);r['resources']=[]
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';save_new(path,initialize(p,self.b))
            with self.assertRaises(ValueError):checkpoint(path,s,p,self.b)
            checkpoint(path,s,p,self.b,l,r)
            self.assertTrue(json.loads(path.read_text())['waves'][0]['settled'])
if __name__=='__main__':unittest.main()
