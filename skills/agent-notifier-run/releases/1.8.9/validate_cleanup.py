"""Reconcile declared cleanup records against a separate run resource ledger. Never deletes."""
import argparse,json,ntpath,re
from datetime import datetime
from validate_run_plan import read, exact, nonempty, positive, sha, digest
from browser_policy import valid_locator, locator
PRODUCTION=r'C:\Users\mojo\Desktop\workspace\agent-notifier'
TEMP_ROOT=r'C:\Users\mojo\Desktop\workspace\agent-notifier-temp-workspace'
KINDS=('worktree','clone','directory','file','process','lease','browser-tab')
PATH_KINDS=KINDS[:4]
BOUNDARIES=('test','ticket','wave','run')

def instant(s):
    try:
        if not isinstance(s,str):return None
        d=datetime.fromisoformat(s.replace('Z','+00:00'));return d if d.tzinfo else None
    except ValueError:return None

def canonical(p):
    if not nonempty(p):return None
    p=p.replace('/','\\');drive,tail=ntpath.splitdrive(p)
    if not re.fullmatch(r'[A-Za-z]:',drive) or not tail.startswith('\\') or any(x in ('','.','..') or x.endswith(('.', ' ')) or ':' in x or x.casefold()=='.git' for x in tail[1:].split('\\')):return None
    if any(c in p[2:] for c in '<>"|?*') or any(ord(c)<32 for c in p):return None
    # Reject DOS device aliases, including names with extensions.
    if any(re.fullmatch(r'(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³]|conin\$|conout\$)',x.split('.')[0].rstrip(' '),re.I) for x in tail[1:].split('\\')):return None
    return ntpath.normcase(ntpath.normpath(p))

def overlap(a,b):return a==b or a.startswith(b+'\\') or b.startswith(a+'\\')

def temporary_path_allowed(path):
    """Lexical Windows containment only; host must verify real filesystem identity."""
    p=canonical(path)
    return p is not None and p.startswith(canonical(TEMP_ROOT)+'\\')

LEDGER_KEYS=set('schema run_id plan_digest inventory_evidence protected_paths resources required_checkpoints'.split())
RESOURCE_KEYS=set('id kind locator run_id wave ticket owner created_at repository head evidence'.split())
CHECK_KEYS=set('id boundary wave ticket evidence'.split())
CLOSE_KEYS=set('schema run_id ledger_digest resources checkpoints final_evidence'.split())
BASE_OUT=set('id disposition completed_at evidence'.split())
REMOVE=set('ownership_verified scope_verified protected_overlap_excluded inactive_verified valuable_work_preserved result_verified'.split())
RETAIN=set('retention_authorized isolated_verified reason owner review_condition'.split())
FINAL=('inventory_reconciled','production_untouched','dispatch_paused','pending_attempts_reconciled','leases_reconciled')

def validate_ledger(l, wave=None):
    if not (exact(l,LEDGER_KEYS) or exact(l,LEDGER_KEYS|{'protected_browser_targets'})):return ['invalid resource ledger schema']
    e=[]
    if type(l['schema']) is not int or l['schema']!=2 or not nonempty(l['run_id']) or not isinstance(l['plan_digest'],str) or not re.fullmatch('[0-9a-f]{64}',l['plan_digest']) or not nonempty(l['inventory_evidence']):e.append('invalid ledger identity/evidence')
    paths=l['protected_paths']; protected=[]
    if not isinstance(paths,list) or not paths or any(canonical(p) is None for p in paths):e.append('canonical protected paths required')
    else:
        protected=[canonical(p) for p in paths]
        if canonical(PRODUCTION) not in protected:e.append('production path must be protected')
    items=l['resources']; seen=set(); locations=[]
    if not isinstance(items,list):return e+['resources list required']
    targets=l.get('protected_browser_targets',[])
    if not isinstance(targets,list) or not all(valid_locator(t) for t in targets) or len({t.casefold() for t in targets})!=len(targets):return e+['invalid protected browser target inventory']
    if any(isinstance(x,dict) and x.get('kind')=='browser-tab' for x in items) and not targets:return e+['protected browser target inventory required']
    for x in items:
        if not exact(x,RESOURCE_KEYS):e.append('invalid resource schema');continue
        if not nonempty(x['id']) or x['id'].casefold() in seen:e.append('duplicate or missing resource ID');continue
        seen.add(x['id'].casefold())
        if x['run_id']!=l['run_id'] or not positive(x['wave']) or x['ticket'] is not None and not positive(x['ticket']) or not nonempty(x['owner']) or not instant(x['created_at']) or not nonempty(x['evidence']):e.append('invalid resource ownership/creation evidence')
        if x['kind'] not in KINDS or not nonempty(x['locator']):e.append('invalid resource kind/locator');continue
        if x['kind'] in PATH_KINDS:
            p=canonical(x['locator'])
            if p is None:e.append('invalid canonical path');continue
            if not temporary_path_allowed(p):e.append('disposable path must be strictly inside the fixed temporary workspace')
            if any(overlap(p,q) for q in protected):e.append('protected path overlap')
            if any(overlap(p,q) for k,q in locations if k=='path'):e.append('ambiguous overlapping resource paths')
            locations.append(('path',p))
        else:
            if x['kind']=='browser-tab':
                if not valid_locator(x['locator']):e.append('invalid browser tab locator')
                elif x['locator'].casefold() in {t.casefold() for t in targets}:e.append('protected browser target cannot be removed or retained as disposable')
            k=(x['kind'],x['locator'].strip().casefold())
            if k in locations:e.append('duplicate resource locator')
            locations.append(k)
        if x['kind'] in ('worktree','clone') and (x['repository']!='vaymini-team/VayMini-Agent-Notifier-test-Sandbox' or not sha(x['head'])):e.append('git workspace repository and head required')
    checks=l['required_checkpoints'];seen=set()
    if not isinstance(checks,list) or not checks:return e+['checkpoint ledger required']
    for c in checks:
        if not exact(c,CHECK_KEYS) or not nonempty(c['id']) or c['id'] in seen or c['boundary'] not in BOUNDARIES or not nonempty(c['evidence']):e.append('invalid/duplicate checkpoint');continue
        seen.add(c['id'])
        if c['boundary']=='run':
            if c['wave'] is not None or c['ticket'] is not None:e.append('run checkpoint scope invalid')
        elif not positive(c['wave']) or c['boundary'] in ('ticket','test') and not positive(c['ticket']) or c['boundary']=='wave' and c['ticket'] is not None:e.append('checkpoint scope invalid')
    if wave is None:
        if sum(c.get('boundary')=='run' for c in checks if isinstance(c,dict))!=1:e.append('one run closeout checkpoint required')
    else:
        if not positive(wave) or any(x.get('wave')!=wave for x in items if isinstance(x,dict)) or any(c.get('wave')!=wave or c.get('boundary')=='run' for c in checks if isinstance(c,dict)) or sum(c.get('boundary')=='wave' for c in checks if isinstance(c,dict))!=1:e.append('wave ledger must contain only the selected wave and one wave checkpoint')
    return e

def validate(record,ledger=None,wave=None):
    e=validate_ledger(ledger,wave)
    if e:return e
    if not exact(record,CLOSE_KEYS):return ['invalid closeout schema']
    if type(record['schema']) is not int or record['schema']!=2 or record['run_id']!=ledger['run_id'] or record['ledger_digest']!=digest(ledger):e.append('closeout not bound to inventory')
    if not exact(record['final_evidence'],FINAL) or not all(nonempty(v) for v in record['final_evidence'].values()):e.append('final evidence references required')
    original={x['id']:x for x in ledger['resources']};seen=set()
    if not isinstance(record['resources'],list):return e+['resource closeout list required']
    for r in record['resources']:
        if not isinstance(r,dict) or not nonempty(r.get('id')) or r['id'] not in original or r['id'] in seen:e.append('unknown/duplicate closeout resource');continue
        seen.add(r['id']);x=original[r['id']];d=r.get('disposition')
        if d in ('removed','released'):
            if not exact(r,BASE_OUT|REMOVE) or any(r.get(k) is not True for k in REMOVE):e.append('removal/release proof required')
            if (x['kind'] in PATH_KINDS or x['kind']=='browser-tab')!=(d=='removed'):e.append('disposition incompatible with resource kind')
        elif d=='retained-diagnostic':
            if not exact(r,BASE_OUT|RETAIN) or any(r.get(k) is not True for k in ('retention_authorized','isolated_verified')) or not all(nonempty(r.get(k)) for k in ('reason','owner','review_condition')) or x['kind'] in ('lease','process'):e.append('invalid diagnostic retention')
        else:e.append('unresolved resource')
        t=instant(r.get('completed_at'))
        if not t or t<instant(x['created_at']) or not nonempty(r.get('evidence')):e.append('invalid resource closeout time/evidence')
    if seen!=set(original):e.append('resource inventory not reconciled')
    checks=record['checkpoints'];expected={c['id'] for c in ledger['required_checkpoints']};seen=set()
    if not isinstance(checks,list):return e+['checkpoint closeout list required']
    for c in checks:
        if not exact(c,('id','completed_at','evidence')) or not nonempty(c['id']) or c['id'] not in expected or c['id'] in seen or not instant(c['completed_at']) or not nonempty(c['evidence']):e.append('invalid checkpoint closeout');continue
        seen.add(c['id'])
    if seen!=expected:e.append('missing required checkpoint closeouts')
    return e

def validate_tab_scope(ledger,binding):
    """Cross-check known permanent paired targets when browser tabs are inventoried."""
    tabs=[r for r in ledger['resources'] if r['kind']=='browser-tab']
    if not tabs:return []
    protected={x.casefold() for x in ledger.get('protected_browser_targets',[])}
    expected={locator(c['browser_instance'],c['target_id']).casefold() for c in binding['browser_connections']}
    allowed_instances={c['browser_instance'].casefold() for c in binding['browser_connections']}
    e=[]
    if not expected or not expected<=protected:e.append('protected inventory omits original paired targets')
    if any(r['locator'].split('/')[0].casefold() not in allowed_instances for r in tabs):e.append('tab belongs to an unbound browser instance')
    return e

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('record');p.add_argument('--ledger',required=True);p.add_argument('--wave',type=int);a=p.parse_args()
    try:e=validate(read(a.record),read(a.ledger),a.wave)
    except (OSError,ValueError,TypeError) as exc:e=[str(exc)]
    print(json.dumps({'declared_closeout_valid':not e,'errors':e,'host_verification_performed':False},indent=2));return int(bool(e))
if __name__=='__main__':raise SystemExit(main())
