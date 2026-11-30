"""Stable assignment wire v1.0.0. Pure validation, never a grant or live dispatch.
Host supplies independently observed expected records, digests and fresh authority.
"""
import hashlib
import json
import ntpath
import re
from pathlib import Path, PurePosixPath

CONTRACT = '1.0.0'
SKILL_ID = 'end-to-end-implementation'
TEMP_ROOT = r'C:\Users\mojo\Desktop\workspace\agent-notifier-temp-workspace'
TEST_REPO = 'vaymini-team/VayMini-Agent-Notifier-test-Sandbox'
TEST_REPO_ID = 1461125112
CAPABILITIES = ('inherited-startup','scoped-assignment','workspace-cleanup','result-receipt','supervisor-finalization')
OPS = frozenset(('read','edit','test','commit','push','create_pr','merge','close','update_ticket','slack','checkpoint','cleanup'))
WORKER_OPS = OPS - {'merge','close','update_ticket','push','create_pr'}
KEYS = set('contract_version assignment_id run_id run_plan_digest ticket agent_id session_id mode speed route repository repository_id integration_branch protected_refs base_sha workspace slack_workspace_id slack_channel_id finalizer operations authority_ref developer_pin'.split())
PIN_KEYS = set('skill_id version manifest_sha256 contract_version contract_sha256'.split())

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def file_sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def exact(x,k): return isinstance(x,dict) and set(x)==set(k)
def string(x): return isinstance(x,str) and bool(x.strip()) and x==x.strip()
def matches(x,regex): return isinstance(x,str) and re.fullmatch(regex,x) is not None
def sha(x): return matches(x,r'[0-9a-f]{40}')
def hash64(x): return matches(x,r'[0-9a-f]{64}')
def version(x): return matches(x,r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)')
def read(path):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError('duplicate JSON key: '+k)
            out[k]=v
        return out
    def bad(v): raise ValueError('nonfinite JSON: '+v)
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=pairs,parse_constant=bad)

def workspace_ok(p):
    if not string(p) or '/' in p or ':' in p[2:] or any(c in p for c in '*?"<>|'):
        return False
    # Reject aliases, dot segments, device names, ADS and ambiguous Windows paths.
    parts=p.split('\\')
    if any(not x or x in ('.','..') or x.endswith((' ','.')) or re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?',x) for x in parts[1:]):return False
    try:
        root=ntpath.normcase(TEMP_ROOT); candidate=ntpath.normcase(ntpath.normpath(p))
        return candidate!=root and ntpath.commonpath([candidate,root])==root and len(parts)>len(TEMP_ROOT.split('\\'))
    except ValueError:return False

def validate_pin(p):
    if not exact(p,PIN_KEYS): return ['developer pin fields invalid']
    return [] if p['skill_id']==SKILL_ID and version(p['version']) and p['contract_version']==CONTRACT and hash64(p['manifest_sha256']) and p['contract_sha256']==file_sha(__file__) else ['incompatible developer package pin']

def inspect_package(root):
    """Inspect, not execute, a selected installed package. Host must approve the resulting pin."""
    root=Path(root).resolve(); manifest=read(root/'MANIFEST.json'); descriptor=read(root/'assignment-capabilities.json')
    if not exact(descriptor,('skill_id','version','contracts','capabilities')) or descriptor['skill_id']!=SKILL_ID or not version(descriptor['version']) or descriptor['contracts']!=[CONTRACT] or not isinstance(descriptor['capabilities'],list) or not set(CAPABILITIES)<=set(descriptor['capabilities']):raise ValueError('unsupported developer contract/capabilities')
    files=manifest['files']
    if manifest['version']!=descriptor['version'] or not isinstance(files,dict) or not {'SKILL.md','BROWSER-PROMPT.md','assignment_contract.py','assignment-capabilities.json','controller/managed_assignment.py'}<=set(files):raise ValueError('developer manifest mismatch')
    for name,h in files.items():
        rel=PurePosixPath(name); p=(root/name).resolve()
        if not name or rel.is_absolute() or '..' in rel.parts or '\\' in name or ':' in name or rel.as_posix()!=name or not p.is_relative_to(root) or not hash64(h) or not p.is_file() or file_sha(p)!=h:raise ValueError('invalid/mismatched manifest entry: '+name)
    if files['assignment_contract.py']!=file_sha(__file__):raise ValueError('contract implementation mismatch')
    return dict(skill_id=SKILL_ID,version=descriptor['version'],manifest_sha256=file_sha(root/'MANIFEST.json'),contract_version=CONTRACT,contract_sha256=files['assignment_contract.py'])

def validate_assignment(a):
    if not exact(a,KEYS):return ['assignment requires exact v1 fields']
    e=validate_pin(a['developer_pin'])
    if a['contract_version']!=CONTRACT:e.append('unsupported contract')
    for k in ('assignment_id','run_id','agent_id','session_id','authority_ref'):
        if not string(a[k]):e.append(k+' required')
    if not hash64(a['run_plan_digest']) or not sha(a['base_sha']):e.append('immutable run/base binding required')
    if type(a['ticket']) is not int or a['ticket']<=0 or type(a['repository_id']) is not int or a['repository_id']<=0:e.append('invalid ticket/repository identity')
    if a['mode'] not in ('TEST','OPERATE') or a['speed']!='FAST' or a['route'] not in ('browser','native'):e.append('unsupported mode/speed/route; current developer supports FAST only')
    if not matches(a['repository'],r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+') or not matches(a['integration_branch'],r'[A-Za-z0-9][A-Za-z0-9_.-]*'):e.append('invalid repo/branch')
    refs=a['protected_refs']; ops=a['operations']
    if not isinstance(refs,list) or not all(string(x) for x in refs) or len(set(refs))!=len(refs) or a['integration_branch'] in refs:e.append('invalid protected refs')
    if not isinstance(ops,list) or not all(string(x) for x in ops) or len(set(ops))!=len(ops) or not set(ops)<=OPS or 'read' not in ops:e.append('invalid operation scope')
    elif a['finalizer']=='supervisor' and not set(ops)<=WORKER_OPS:e.append('supervisor owns publication and closure')
    if a['finalizer'] not in ('supervisor','developer'):e.append('invalid finalizer')
    if a['mode']=='TEST' and (a['repository']!=TEST_REPO or a['repository_id']!=TEST_REPO_ID or a['integration_branch']!='sandbox-dev' or refs!=['sandbox-main'] or a['finalizer']!='supervisor'):e.append('TEST scope mismatch')
    if a['mode']=='OPERATE' and (a['repository'].casefold()==TEST_REPO.casefold() or a['repository_id']==TEST_REPO_ID or not a['integration_branch'].endswith('-dev') or a['integration_branch'].startswith('sandbox-') or not isinstance(refs,list) or 'master' not in refs):e.append('OPERATE scope mismatch')
    if not workspace_ok(a['workspace']):e.append('workspace outside fixed scratch root or unsafe')
    if not matches(a['slack_workspace_id'],r'T[A-Z0-9]{8,}') or not matches(a['slack_channel_id'],r'[CG][A-Z0-9]{8,}'):e.append('Slack immutable IDs required')
    return e

def authorize_record(a, expected, approved_pin, *, host_verified=False):
    """Expected is retained by trusted host, never obtained from the incoming agent message."""
    e=validate_assignment(a)
    if e:return e
    if host_verified is not True or not exact(expected,KEYS) or a!=expected:e.append('independent current assignment/authority required')
    if a['developer_pin']!=approved_pin or validate_pin(approved_pin):e.append('package not independently approved/pinned')
    return e

RESULT_KEYS=set('contract_version assignment_digest assignment_id outcome candidate_sha evidence cleanup_status'.split())
def validate_result(r,a):
    if validate_assignment(a) or not exact(r,RESULT_KEYS):return ['invalid result/assignment']
    if r['contract_version']!=CONTRACT or r['assignment_id']!=a['assignment_id'] or r['assignment_digest']!=digest(a):return ['result binding mismatch']
    if r['outcome'] not in ('CANDIDATE_READY','DELIVERY_REPORTED','BLOCKED','RETAINED') or r['cleanup_status'] not in ('pending','retained','reported-clean') or not isinstance(r['evidence'],list) or not r['evidence'] or not all(string(x) for x in r['evidence']):return ['invalid result evidence']
    if r['outcome'] in ('CANDIDATE_READY','DELIVERY_REPORTED') and not sha(r['candidate_sha']):return ['candidate SHA required']
    if r['candidate_sha'] is not None and not sha(r['candidate_sha']):return ['invalid candidate SHA']
    if a['finalizer']=='supervisor' and r['outcome']=='DELIVERY_REPORTED':return ['worker cannot claim Supervisor delivery']
    return []
