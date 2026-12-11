"""Fresh TEST evidence gate. Git readback is live; other observations require trusted host probes."""
import argparse, datetime as dt, json, ntpath, re, subprocess, os
from pathlib import Path

ORIGIN='https://github.com/vaymini-team/VayMini-Agent-Notifier.git'
REF='refs/heads/agent-notifier-test'
ROLES={'supervisor':47911,'observer':47912}

def hexn(x,n): return isinstance(x,str) and re.fullmatch('[0-9a-f]{%d}'%n,x) is not None

def obj(x): return x if isinstance(x,dict) else {}
def evidence(x): return isinstance(x,str) and bool(x.strip()) and x.strip().lower() not in ('unknown','none','n/a','placeholder')
def root(x):
    return ntpath.normcase(ntpath.normpath(x)) if isinstance(x,str) and ntpath.isabs(x) and ntpath.splitdrive(x)[0] else None

def validate(plan, observed, *, now, remote, contains):
    p,o=obj(plan),obj(observed); errors=[]
    def require(ok,reason):
        if not ok: errors.append(reason)
    target=p.get('target_sha'); require(hexn(target,40),'approved TEST SHA missing')
    require(p.get('instance')=='TEST' and o.get('instance')=='TEST','wrong instance')
    require(p.get('fix_inventory_complete') is True and evidence(p.get('approval_evidence')),'fix reconciliation/approval missing')
    require(o.get('dispatch_paused') is True,'dispatch not paused')
    try:
        stamp=dt.datetime.fromisoformat(o['observed_at'].replace('Z','+00:00'))
        require(0 <= (now-stamp).total_seconds() <= 120,'runtime proof stale or future')
    except (TypeError,ValueError,KeyError,AttributeError): errors.append('runtime observation time invalid')
    require(o.get('target_sha')==target and remote==target,'remote TEST or observation differs from approved target')
    fixes=p.get('required_fix_shas'); require(isinstance(fixes,list),'required fix list missing')
    if isinstance(fixes,list):
        for fix in fixes:
            require(hexn(fix,40) and hexn(target,40) and contains(fix,target),'required fix missing from approved TEST ancestry')
    expected=obj(p.get('services')); actual=obj(o.get('services'))
    require(set(expected)==set(actual)==set(ROLES),'both TEST services required')
    for role,port in ROLES.items():
        e,a=obj(expected.get(role)),obj(actual.get(role))
        require(root(e.get('root')) is not None and root(e.get('root'))==root(a.get('root')) and root(e.get('root'))==root(a.get('process_root')),role+' installation/process root mismatch')
        require(type(a.get('port')) is int and a['port']==port and a.get('instance')=='TEST',role+' identity mismatch')
        require(a.get('installed_sha')==target and a.get('running_sha')==target and a.get('inventory_verified') is True,role+' source/runtime mismatch')
        require(a.get('ready') is True and evidence(a.get('identity_evidence')),role+' live readiness missing')
    require(root(obj(expected.get('supervisor')).get('root'))!=root(obj(expected.get('observer')).get('root')),'TEST roots not distinct')
    routes=p.get('browser_routes'); b=obj(o.get('browser_routes'))
    require(isinstance(routes,dict) and set(obj(routes))==set(b),'browser route inventory mismatch')
    require(p.get('execution_route') in ('browser','hybrid','native') and (bool(routes) if p.get('execution_route')!='native' else routes=={}),'execution route proof missing')
    for role,e in obj(routes).items():
        e,a=obj(e),obj(b.get(role)); digest=e.get('build_sha256')
        require(hexn(digest,64) and a.get('installed_build_sha256')==digest and a.get('loaded_build_sha256')==digest,role+' extension build mismatch')
        require(a.get('observer_port')==47912 and root(e.get('package_root')) is not None and root(e.get('package_root'))==root(a.get('package_root')),role+' extension endpoint/path mismatch')
        require(a.get('pairing_verified') is True and a.get('content_script_fresh') is True and evidence(a.get('checkin_evidence')),role+' live pairing/content proof missing')
    skills=obj(p.get('skills')); loaded=obj(o.get('skills'))
    require(set(skills)==set(loaded)=={'run','developer'},'both skill pins required')
    for role in ('run','developer'):
        e,a=obj(skills.get(role)),obj(loaded.get(role)); digest=e.get('manifest_sha256')
        require(evidence(e.get('version')) and hexn(digest,64) and a.get('version')==e.get('version') and a.get('manifest_sha256')==digest and a.get('integrity_verified') is True and evidence(a.get('loaded_evidence')),role+' skill not verified at approved pin')
    return errors

def git(checkout,*args):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('GIT_','GH_','GITHUB_'))};env['GIT_TERMINAL_PROMPT']='0'
    return subprocess.run(['git','-C',str(checkout),*args],capture_output=True,text=True,timeout=45,env=env,check=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('plan');parser.add_argument('observed');parser.add_argument('--checkout',required=True);args=parser.parse_args()
    try:
        p=json.loads(Path(args.plan).read_text(encoding='utf-8-sig'));o=json.loads(Path(args.observed).read_text(encoding='utf-8-sig'))
        origin=git(args.checkout,'remote','get-url','origin')
        # The existing verified VayMini SSH alias is also accepted, not arbitrary aliases.
        if origin.returncode or origin.stdout.strip().lower() not in {ORIGIN.lower(),'git@github.com:vaymini-team/vaymini-agent-notifier.git','git@github-vaymini:vaymini-team/vaymini-agent-notifier.git'}: raise ValueError('official origin not verified')
        r=git(args.checkout,'ls-remote','--exit-code','origin',REF); parts=r.stdout.split()
        remote=parts[0] if r.returncode==0 and len(parts)==2 and parts[1]==REF else None
        def contains(fix,target): return git(args.checkout,'merge-base','--is-ancestor',fix,target).returncode==0
        errors=validate(p,o,now=dt.datetime.now(dt.timezone.utc),remote=remote,contains=contains)
    except (OSError,ValueError,subprocess.SubprocessError): errors=['deployment evidence or Git verification unavailable']
    print(json.dumps({'gate':'fresh-test-deployment','passed':not errors,'errors':errors,'host_runtime_attestation_required':True}))
    return 1 if errors else 0

if __name__=='__main__': raise SystemExit(main())
