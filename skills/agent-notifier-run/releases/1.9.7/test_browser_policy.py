import copy,unittest
from datetime import datetime,timezone,timedelta
from test_run_plan import binding,valid,connection
from test_cleanup import ledger,record,item
from validate_run_plan import validate,digest
from browser_policy import endpoint,validate_live
from validate_cleanup import validate as clean,validate_tab_scope

class BrowserTests(unittest.TestCase):
    def check(self,b,p=None):return validate(dict(p or valid(),binding_digest=digest(b)),b)
    def test_endpoint(self):
        for x in ('http://127.0.0.1:9222','http://[::1]:54321'):self.assertTrue(endpoint(x))
        for x in ('http://0.0.0.0:9222','http://192.168.1.1:9222','http://localhost:9222','http://127.0.0.1:47811','http://127.0.0.1:47912','http://127.0.0.1:99999','http://127.0.0.1:9222/json','http://127.0.0.1:9222@evil.net','http://127.0.0.1:0',None):self.assertFalse(endpoint(x))
    def test_schema_upgrade(self):self.assertTrue(validate(dict(valid(),schema=2),binding()))
    def test_missing_binding(self):b=binding();b['browser_connections']=[];self.assertTrue(self.check(b))
    def test_wrong_method(self):self.assertTrue(self.check(binding(),dict(valid(),browser_method='extension-only')))
    def test_extension_only(self):b=binding();b['browser_connections']=[connection(1,'extension-only'),connection(2,'extension-only')];self.assertFalse(self.check(b,dict(valid(),browser_method='extension-only')))
    def test_combined(self):b=binding();b['browser_connections']=[connection(1,'extension-and-cdp'),connection(2,'extension-and-cdp')];self.assertFalse(self.check(b,dict(valid(),browser_method='extension-and-cdp')))
    def test_other_supported(self):b=binding();b['browser_connections']=[connection(1,'other-supported'),connection(2,'other-supported')];self.assertFalse(self.check(b,dict(valid(),browser_method='other-supported')))
    def test_cross_env(self):b=binding();b['browser_connections'][0]['environment']='PROD';self.assertTrue(self.check(b))
    def test_wrong_observer(self):b=binding();b['browser_connections'][0]['observer_instance']='prod';self.assertTrue(self.check(b))
    def test_duplicate_target(self):b=binding();b['browser_connections'][1]['target_id']='TARGET-1';self.assertTrue(self.check(b))
    def test_duplicate_conversation(self):b=binding();b['browser_connections'][1]['conversation_id']='conversation-1';self.assertTrue(self.check(b))
    def test_bad_pid(self):b=binding();b['browser_connections'][0]['cdp']['pid']=True;self.assertTrue(self.check(b))
    def test_wrong_driver(self):b=binding();b['browser_connections'][0]['driver']='extension';self.assertTrue(self.check(b))
    def test_endpoint_conflict(self):b=binding();b['browser_connections'][0]['cdp']['pid']=987;self.assertTrue(self.check(b))
    def test_instance_conflict(self):b=binding();b['browser_connections'][0]['cdp']['endpoint']='http://127.0.0.1:9223';self.assertTrue(self.check(b))
    def test_missing_pairing_evidence(self):b=binding();b['browser_connections'][0]['evidence']['pairing']='';self.assertTrue(self.check(b))
    def test_native_method(self):self.assertTrue(self.check(binding(),dict(valid(),route='native-only',agents=['a3'],distinct_ready_sessions=1,concurrency=1)))
    def test_malformed_connection(self):b=binding();b['browser_connections']=[None];self.assertTrue(self.check(b))

class LiveTests(unittest.TestCase):
    def setUp(self):
        self.b=binding();self.p=valid();self.now=datetime(2026,11,28,1,tzinfo=timezone.utc)
        self.r=dict(schema=1,run_id=self.p['run_id'],binding_digest=digest(self.b),agent='a1',observed_at=self.now.isoformat(),connection=copy.deepcopy(self.b['browser_connections'][0]),recovery_evidence=None,exact_destination_verified=True,ready_verified=True)
    def check(self):return validate_live(self.r,self.p,self.b,self.now)
    def test_valid(self):self.assertFalse(self.check())
    def test_stale(self):self.r['observed_at']=(self.now-timedelta(seconds=61)).isoformat();self.assertTrue(self.check())
    def test_future(self):self.r['observed_at']=(self.now+timedelta(seconds=1)).isoformat();self.assertTrue(self.check())
    def test_wrong_profile(self):self.r['connection']['profile_id']='prod';self.assertTrue(self.check())
    def test_wrong_conversation(self):self.r['connection']['conversation_id']='other';self.r['recovery_evidence']='fixture';self.assertTrue(self.check())
    def test_changed_port(self):self.r['connection']['cdp']['endpoint']='http://127.0.0.1:9333';self.assertTrue(self.check());self.r['recovery_evidence']='fixture supported reconnect';self.assertFalse(self.check())
    def test_other_agent_target(self):self.r['connection']['target_id']='target-2';self.r['recovery_evidence']='fixture';self.assertTrue(self.check())
    def test_unready(self):self.r['ready_verified']=False;self.assertTrue(self.check())
    def test_wrong_run(self):self.r['run_id']='other';self.assertTrue(self.check())
    def test_wrong_agent(self):self.r['agent']='a2';self.assertTrue(self.check())

class TabCleanupTests(unittest.TestCase):
    def setUp(self):
        self.l=ledger();self.l['protected_browser_targets']=['edge-test/target-1','edge-test/target-2'];self.l['resources'][0].update(kind='browser-tab',locator='edge-test/disposable-1',repository=None,head=None)
    def test_disposable(self):self.assertFalse(clean(record(self.l),self.l));self.assertFalse(validate_tab_scope(self.l,binding()))
    def test_protected(self):self.l['resources'][0]['locator']='edge-test/TARGET-1';self.assertTrue(clean(record(self.l),self.l))
    def test_missing_inventory(self):del self.l['protected_browser_targets'];self.assertTrue(clean(record(self.l),self.l))
    def test_omitted_paired_tab(self):self.l['protected_browser_targets'].pop();self.assertTrue(validate_tab_scope(self.l,binding()))
    def test_other_instance(self):self.l['resources'][0]['locator']='prod/disposable';self.assertTrue(validate_tab_scope(self.l,binding()))
    def test_invalid_disposition(self):r=record(self.l);r['resources'][0]['disposition']='released';self.assertTrue(clean(r,self.l))
