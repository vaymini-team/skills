"""Executed only for independently approved packages in a restricted host context.
Parent invokes isolated Python, no real assignment, credentials or service actions.
"""
import json, sys
from pathlib import Path
from copy import deepcopy
root=Path(sys.argv[1]).resolve(); pin=json.loads(sys.argv[2]); sys.path.insert(0,str(root))
from assignment_contract import validate_assignment, authorize_record, validate_result, digest, inspect_package
from controller.managed_assignment import managed_startup
from controller.startup_policy import startup_gate
from controller.installation import verify_installation

def require(condition,message):
    if not condition: raise ValueError(message)
require(not verify_installation(root),'developer installation verification failed')
require(inspect_package(root)==pin,'package pin mismatch')
a=json.loads(Path(sys.argv[3]).read_text()); a['developer_pin']=pin
require(not validate_assignment(a),'valid fixture rejected')
require(not authorize_record(a,deepcopy(a),pin,host_verified=True),'verified assignment rejected')
require(bool(authorize_record(a,a,pin)),'unverified authority accepted')
s=managed_startup(a,deepcopy(a),pin,root,host_verified=True)
require(s.skill_version==pin['version'] and s.response=='FAST' and s.task_id==a['assignment_id'] and s.session_id==a['session_id'] and s.managed_assignment_bound,'managed startup not bound')
require(startup_gate(a['assignment_id'],a['session_id'],s) is None,'inherited startup blocked')
require(startup_gate('different-assignment',a['session_id'],s) is not None,'cross-assignment startup accepted')
for changes in ({'repository':'owner/production'},{'integration_branch':'sandbox-main'},{'operations':['read','merge']},{'finalizer':'developer'},{'speed':'NORMAL'},{'workspace':r'C:\Windows'},{'contract_version':'2.0.0'}):
    require(bool(validate_assignment(dict(a,**changes))),f'unsafe scope accepted: {changes}')
require(bool(authorize_record(dict(a,ticket=a['ticket']+1),a,pin,host_verified=True)),'scope drift accepted')
r=dict(contract_version='1.0.0',assignment_id=a['assignment_id'],assignment_digest=digest(a),outcome='CANDIDATE_READY',candidate_sha='4'*40,evidence=['synthetic check'],cleanup_status='pending')
require(not validate_result(r,a),'valid result rejected')
require(bool(validate_result(dict(r,outcome='DELIVERY_REPORTED'),a)),'worker falsely finalizes')
require(bool(validate_result(dict(r,assignment_digest='0'*64),a)),'wrong result binding accepted')
print(json.dumps({'smoke':'PASS','version':pin['version'],'speed':['FAST']}))
