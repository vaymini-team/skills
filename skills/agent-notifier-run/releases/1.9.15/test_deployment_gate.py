import unittest, datetime as dt, copy
from deployment_gate import validate

NOW=dt.datetime(2026,12,11,12,0,tzinfo=dt.timezone.utc)
SHA='a'*40; FIX='b'*40; HASH='c'*64

def fixture():
    p={'instance':'TEST','target_sha':SHA,'fix_inventory_complete':True,'approval_evidence':'approved release #141','required_fix_shas':[FIX], 'execution_route':'browser','services':{},'browser_routes':{'chromium':{'build_sha256':HASH,'package_root':r'C:\test\edge'}},'skills':{'run':{'version':'1.9.15','manifest_sha256':HASH},'developer':{'version':'30.4.12','manifest_sha256':HASH}}}
    o={'instance':'TEST','target_sha':SHA,'dispatch_paused':True,'observed_at':NOW.isoformat(),'services':{},'browser_routes':{'chromium':{'installed_build_sha256':HASH,'loaded_build_sha256':HASH,'observer_port':47912,'package_root':r'C:\test\edge','pairing_verified':True,'content_script_fresh':True,'checkin_evidence':'fresh host probe'}},'skills':{}}
    for role,port in [('supervisor',47911),('observer',47912)]:
        root='C:\\test\\'+role;p['services'][role]={'root':root};o['services'][role]={'root':root,'process_root':root,'port':port,'instance':'TEST','installed_sha':SHA,'running_sha':SHA,'inventory_verified':True,'ready':True,'identity_evidence':'live receipt'}
    for role in p['skills']:o['skills'][role]={**p['skills'][role],'integrity_verified':True,'loaded_evidence':'worker readback'}
    return p,o

class Gate(unittest.TestCase):
    def check(self,p,o,remote=SHA,contains=lambda a,b:True):return validate(p,o,now=NOW,remote=remote,contains=contains)
    def test_pass(self): self.assertEqual(self.check(*fixture()),[])
    def test_remote(self):self.assertTrue(self.check(*fixture(),remote='d'*40))
    def test_missing_fix(self):self.assertTrue(self.check(*fixture(),contains=lambda a,b:False))
    def test_required_inventory(self):
        p,o=fixture();p['fix_inventory_complete']=False;self.assertTrue(self.check(p,o))
    def test_stale_future(self):
        for sec in [-121,1]:
            p,o=fixture();o['observed_at']=(NOW+dt.timedelta(seconds=sec)).isoformat();self.assertTrue(self.check(p,o))
    def test_services(self):
        for role in ('supervisor','observer'):
            for field,bad in [('running_sha','f'*40),('installed_sha','f'*40),('inventory_verified',False),('process_root',r'C:\old'),('ready',False),('port',47811),('instance','PROD'),('identity_evidence','UNKNOWN')]:
                with self.subTest(role=role,field=field):
                    p,o=fixture();o['services'][role][field]=bad;self.assertTrue(self.check(p,o))
    def test_no_observer(self):
        p,o=fixture();del o['services']['observer'];self.assertTrue(self.check(p,o))
    def test_browser(self):
        for field,bad in [('loaded_build_sha256','d'*64),('installed_build_sha256','d'*64),('observer_port',47811),('content_script_fresh',False),('pairing_verified',False),('package_root',r'C:\old'),('checkin_evidence','UNKNOWN')]:
            with self.subTest(field=field):
                p,o=fixture();o['browser_routes']['chromium'][field]=bad;self.assertTrue(self.check(p,o))
    def test_skills(self):
        for role in ('run','developer'):
            for field,bad in [('version','old'),('manifest_sha256','d'*64),('integrity_verified',False),('loaded_evidence','UNKNOWN')]:
                p,o=fixture();o['skills'][role][field]=bad;self.assertTrue(self.check(p,o))
    def test_native(self):
        p,o=fixture();p['execution_route']='native';p['browser_routes']={};o['browser_routes']={};self.assertEqual(self.check(p,o),[])
    def test_pause_and_missing_routes(self):
        p,o=fixture();o['dispatch_paused']=False;self.assertTrue(self.check(p,o));p,o=fixture();o['browser_routes']={};self.assertTrue(self.check(p,o))
    def test_bad_inputs(self):self.assertTrue(self.check({},{}));self.assertTrue(self.check(None,None))
    def test_pinned_old_assignment(self):
        p,o=fixture();p['skills']['developer']['version']='30.4.2';o['skills']['developer']['version']='30.4.2';self.assertEqual(self.check(p,o),[])
if __name__=='__main__':unittest.main()
