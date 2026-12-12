"""Focused mutation checks for the new deployment evidence gate."""
import contextlib, io, json, sys, types, unittest
from pathlib import Path
import test_deployment_gate as tests

CASES=[
 ('wrong remote target', 'and remote==target', 'and True'),
 ('missing required fix', 'and contains(fix,target)', 'and True'),
 ('incomplete fix inventory', "p.get('fix_inventory_complete') is True", 'True'),
 ('stale runtime observation', '0 <= (now-stamp).total_seconds() <= 120', 'True'),
 ('unpaused dispatch', "o.get('dispatch_paused') is True", 'True'),
 ('wrong running revision', "a.get('running_sha')==target", 'True'),
 ('wrong installed revision', "a.get('installed_sha')==target", 'True'),
 ('unverified installed inventory', "a.get('inventory_verified') is True", 'True'),
 ('wrong process root', "root(e.get('root'))==root(a.get('process_root'))", 'True'),
 ('service not ready', "a.get('ready') is True", 'True'),
 ('wrong service port', "a['port']==port", 'True'),
 ('wrong service instance', "a.get('instance')=='TEST'", 'True'),
 ('wrong loaded extension build', "a.get('loaded_build_sha256')==digest", 'True'),
 ('wrong installed extension build', "a.get('installed_build_sha256')==digest", 'True'),
 ('wrong observer endpoint', "a.get('observer_port')==47912", 'True'),
 ('stale content script', "a.get('content_script_fresh') is True", 'True'),
 ('unverified pairing', "a.get('pairing_verified') is True", 'True'),
 ('wrong skill version', "a.get('version')==e.get('version')", 'True'),
 ('wrong manifest', "a.get('manifest_sha256')==digest", 'True'),
 ('unverified skill integrity', "a.get('integrity_verified') is True", 'True'),
]

def main():
    source=Path(__file__).with_name('deployment_gate.py').read_text(encoding='utf-8'); original=tests.validate; survived=[]
    try:
        for name,before,after in CASES:
            if source.count(before)!=1:raise RuntimeError('mutation target not unique: '+name)
            module=types.ModuleType('gate_mutant');exec(compile(source.replace(before,after,1),'<mutant>','exec'),module.__dict__);tests.validate=module.validate
            suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.Gate)
            result=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
            if result.wasSuccessful():survived.append(name)
    finally:tests.validate=original
    killed=len(CASES)-len(survived);score=100*killed/len(CASES)
    print(json.dumps({'killed':killed,'total':len(CASES),'score':score,'survived':survived}))
    return 0 if score>=75 else 1
if __name__=='__main__':raise SystemExit(main())
