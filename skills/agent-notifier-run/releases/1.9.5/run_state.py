"""Local reference checkpoint model; no dispatch, GitHub writes, deletion, or live verification.
Use one exclusive host writer. Reconcile all intents against the real Supervisor before resuming.
"""
import argparse,json,os,tempfile,re
from pathlib import Path
from validate_run_plan import validate as validate_plan, digest, read, exact, positive, nonempty, wave_limit
from assignment_contract import validate_assignment, digest as assignment_digest
from validate_cleanup import validate as validate_cleanup, instant, validate_tab_scope, temporary_path_allowed

STAGES=('intake','ack','implementation','tests','commit','pr','merge','issue_closed','board','slack','dashboard')
OUTCOMES=('pending','active','passed','failed','blocked','not-run')
STATE_KEYS=set('schema run_id plan_digest revision waves'.split())
WAVE_KEYS=set('size slots capacity_observed peak_parallelism queue_wait_seconds elapsed_seconds duplicate_submissions session_isolation_evidence cleanup_evidence cleanup_checkpoint_ids settled'.split())
SLOT_KEYS=set('slot issue_number intake_key outcome stages agent session active_seconds queue_seconds recovery attempts_settled hold_evidence test_checkpoint_ids assignment_record'.split())
# Local maxima for this operator, not replacements for product gates. Lower installed limits prevail.
RECOVERY_LIMITS={'reconnect':2,'service-restart':1,'proven-unsent-requeue':1,'original-reply-recovery':2,'approved-failover':1}

def initialize(plan,binding):
    errors=validate_plan(plan,binding)
    if errors:raise ValueError('; '.join(errors))
    ids=iter(plan['issue_numbers']);waves=[]
    for i,n in enumerate(plan['waves'],1):
        slots=[]
        for j in range(1,n+1):
            slots.append(dict(slot=j,issue_number=next(ids) if plan['intake']=='existing' else None,intake_key=f"{plan['run_id']}:w{i}:s{j}",outcome='pending',stages={},agent=None,session=None,active_seconds=None,queue_seconds=None,recovery=[],attempts_settled=False,hold_evidence=None,test_checkpoint_ids=[],assignment_record=None))
        waves.append(dict(size=n,slots=slots,capacity_observed=None,peak_parallelism=None,queue_wait_seconds=None,elapsed_seconds=None,duplicate_submissions=None,session_isolation_evidence=None,cleanup_evidence=None,cleanup_checkpoint_ids=[],settled=False))
    return dict(schema=2,run_id=plan['run_id'],plan_digest=digest(plan),revision=0,waves=waves)

def number(x):return type(x) in (int,float) and 0<=x<float('inf')

def full_sha(x):return isinstance(x,str) and bool(re.fullmatch(r'[0-9a-f]{40}',x))

def receipt_ok(value,sha=None):
    if sha is None:return nonempty(value)
    return exact(value,('sha','evidence')) and value['sha']==sha and nonempty(value['evidence'])


def stages_ok(st,sha=None, suffix_only=False):
    allowed=STAGES[2:] if suffix_only else STAGES
    return isinstance(st,dict) and set(st)<=set(allowed) and all(receipt_ok(v,sha if k in STAGES[2:] else None) for k,v in st.items()) and not any(k in st and any(p not in st for p in allowed[:allowed.index(k)]) for k in allowed if k in STAGES[:8])


def revision_errors(slot):
    history=slot.get('stage_revisions',[]); errors=[]; prior=None; test_refs=set()
    def check_test_reference(stages):
        if not isinstance(stages,dict) or 'tests' not in stages:return
        receipt=stages['tests']
        ref=receipt.get('evidence') if isinstance(receipt,dict) else receipt
        if not nonempty(ref):return  # stage validation reports malformed receipts
        ref=ref.strip()
        if ref in test_refs:errors.append('rework or same-SHA retry requires fresh test evidence; receipt already used')
        test_refs.add(ref)
    if not isinstance(history,list):return ['invalid stage revision history'],None
    for r in history:
        keys={'previous_sha','replacement_sha','reason','at','superseded_stages'}
        retry=exact(r,keys|{'kind'}) and r['kind']=='test-retry'
        if not (exact(r,keys) or retry) or not full_sha(r['previous_sha']) or not full_sha(r['replacement_sha']) or (r['previous_sha']==r['replacement_sha'])!=retry or not nonempty(r['reason']) or not instant(r['at']):
            return ['invalid stage revision record'],None
        if prior is not None and r['previous_sha']!=prior:errors.append('broken candidate revision chain')
        st=r['superseded_stages']
        if not stages_ok(st,prior,suffix_only=True) or 'implementation' not in st or 'merge' in st or 'issue_closed' in st or (retry and 'tests' not in st):errors.append('invalid superseded evidence')
        check_test_reference(st)
        prior=r['replacement_sha']
    # Every recorded attempt in this ticket must have its own immutable receipt reference.
    # Include ordinary rework, retries, and legacy string receipts, even after returning to an old SHA.
    # The host must still independently verify that each reference identifies a real result.
    check_test_reference(slot.get('stages'))
    return errors,prior


def validate(state,plan,binding):
    e=validate_plan(plan,binding)
    if e:return e
    if not exact(state,STATE_KEYS) or type(state['schema']) is not int or state['schema']!=2 or state['run_id']!=plan['run_id'] or state['plan_digest']!=digest(plan) or type(state['revision']) is not int or state['revision']<0:return ['state identity/schema invalid']
    waves=state['waves']
    if not isinstance(waves,list) or len(waves)!=len(plan['waves']):return ['wave count mismatch']
    ids=set();assignment_ids=set();previous_settled=True;roster={a['id']:a for a in binding['agents']};offset=0;check_ids=set()
    for i,(w,n) in enumerate(zip(waves,plan['waves']),1):
        if not exact(w,WAVE_KEYS) or w['size']!=n or not isinstance(w['slots'],list) or len(w['slots'])!=n or type(w['settled']) is not bool:e.append('wave schema/count invalid');continue
        if w['duplicate_submissions'] is not None and (type(w['duplicate_submissions']) is not int or w['duplicate_submissions']<0):e.append('invalid duplicate submission count')
        if w['session_isolation_evidence'] is not None and not nonempty(w['session_isolation_evidence']):e.append('invalid isolation evidence')
        if w['capacity_observed'] is not None:
            c=w['capacity_observed']
            if not exact(c,('sessions','host_capacity','evidence')) or not nonempty(c['evidence']):e.append('capacity observation invalid')
            else:
                try:
                    lim=wave_limit(plan,n,c['sessions'],c['host_capacity'])
                    if w['peak_parallelism'] is not None and (type(w['peak_parallelism']) is not int or not 0<=w['peak_parallelism']<=lim):e.append('peak concurrency exceeds wave capacity')
                except ValueError:e.append('invalid live capacity')
        elif w['peak_parallelism'] is not None:e.append('peak requires capacity observation')
        for k in ('queue_wait_seconds','elapsed_seconds'):
            if w[k] is not None and not number(w[k]):e.append('invalid wave timing')
        active_sessions=set();all_settled=True;shared_restarts=0
        for j,s in enumerate(w['slots'],1):
            if not (exact(s,SLOT_KEYS) or exact(s,SLOT_KEYS|{'stage_revisions'})) or s['slot']!=j or s['intake_key']!=f"{plan['run_id']}:w{i}:s{j}" or s['outcome'] not in OUTCOMES:e.append('slot identity/schema invalid');all_settled=False;continue
            issue=s['issue_number'];out=s['outcome'];st=s['stages']
            if issue is not None:
                if not positive(issue) or issue in ids:e.append('duplicate/invalid issue ID')
                else:ids.add(issue)
            if plan['intake']=='existing' and issue!=plan['issue_numbers'][offset+j-1]:e.append('existing issue identity changed')
            rev_errors,current_sha=revision_errors(s);e.extend(rev_errors)
            if not stages_ok(st,current_sha):e.append('invalid stage evidence');st={}
            if st and issue is None:e.append('stage without issue identity')
            if any(k in st and any(p not in st for p in STAGES[:STAGES.index(k)]) for k in STAGES[:8]):e.append('missing preceding stage evidence')
            if not previous_settled and (out!='pending' or st or plan['intake']=='fresh' and issue is not None or s['recovery'] or w['capacity_observed'] is not None or w['settled']):e.append('later wave started before prior settled')
            if s['agent'] is not None:
                a=roster.get(s['agent']) if isinstance(s['agent'],str) else None
                if not a or s['agent'] not in plan['agents'] or s['session']!=a['session']:e.append('agent/session not bound')
            elif s['session'] is not None:e.append('session without agent')
            if out in ('active','passed') and (s['agent'] is None or issue is None):e.append('active/passed slot needs assigned agent and issue')
            record=s['assignment_record']
            if record is None:
                if out in ('active','passed') or 'ack' in st:e.append('managed slot requires persisted assignment pin')
            elif not exact(record,('assignment','digest')) or validate_assignment(record['assignment']):e.append('invalid persisted assignment')
            else:
                a=record['assignment']
                if record['digest']!=assignment_digest(a) or a['assignment_id'] in assignment_ids:e.append('assignment digest mismatch or duplicate assignment ID')
                assignment_ids.add(a['assignment_id'])
                if (a['run_id']!=state['run_id'] or a['run_plan_digest']!=state['plan_digest'] or a['ticket']!=issue or a['agent_id']!=s['agent'] or a['session_id']!=s['session'] or a['mode']!='TEST' or a['speed']!=plan['speed'] or a['slack_workspace_id']!=binding['slack_workspace_id'] or a['slack_channel_id']!=binding['slack_channel_id'] or a['route']!=roster.get(s['agent'],{}).get('route')):e.append('persisted assignment outside bound slot')
            if out=='active' and nonempty(s['session']):
                key=s['session'].strip().casefold()
                if key in active_sessions:e.append('simultaneous session reuse')
                active_sessions.add(key)
            if any(s[k] is not None and not number(s[k]) for k in ('active_seconds','queue_seconds')):e.append('invalid agent timing')
            if out=='passed' and (set(st)!=set(STAGES) or not number(s['active_seconds']) or not number(s['queue_seconds'])):e.append('pass requires all stage receipts and duration')
            if type(s['attempts_settled']) is not bool:e.append('attempt status must be boolean')
            if out in ('failed','blocked','not-run') and not nonempty(s['hold_evidence']):e.append('nonpass needs hold evidence')
            if out not in ('passed','failed','blocked','not-run') or s['attempts_settled'] is not True:all_settled=False
            rec=s['recovery'];counts={}
            if not isinstance(rec,list):e.append('recovery list required');rec=[]
            for r in rec:
                if not exact(r,('action','attempt_id','evidence','at','proven_unsent')) or r['action'] not in RECOVERY_LIMITS or not nonempty(r['attempt_id']) or not nonempty(r['evidence']) or not instant(r['at']) or type(r['proven_unsent']) is not bool:e.append('invalid recovery record');continue
                key=r['action'];counts[key]=counts.get(key,0)+1
                if key=='service-restart':shared_restarts+=1
                if counts[key]>RECOVERY_LIMITS[r['action']]:e.append('recovery budget exceeded')
                if r['action']=='proven-unsent-requeue' and r['proven_unsent'] is not True:e.append('uncertain send cannot be requeued')
                if r['action']=='approved-failover' and plan['fallback']=='none':e.append('fallback not authorized')
            ts=s['test_checkpoint_ids']
            if not isinstance(ts,list) or not all(nonempty(x) for x in ts) or len(set(ts))!=len(ts) or set(ts)&check_ids:e.append('invalid duplicate test checkpoint IDs')
            else:
                check_ids.update(ts)
                if 'tests' in st and not ts:e.append('test evidence requires individual cleanup checkpoints')
        offset+=n
        if shared_restarts>1:e.append('shared service restart budget exceeded')
        if active_sessions and w['capacity_observed'] is None:e.append('active sessions need observed capacity')
        if len(active_sessions)>plan['concurrency'] or len(active_sessions)>n:e.append('active session cap exceeded')
        if w['capacity_observed'] is not None and isinstance(w['capacity_observed'],dict):
            try:
                if len(active_sessions)>wave_limit(plan,n,w['capacity_observed']['sessions'],w['capacity_observed']['host_capacity']):e.append('active sessions exceed observed capacity')
            except (ValueError,KeyError):pass
        if w['settled'] and w['duplicate_submissions'] not in (0,None) and all(s['outcome']=='passed' for s in w['slots']):e.append('duplicate submissions prevent all-pass wave')
        if w['settled'] and (not all_settled or not nonempty(w['cleanup_evidence']) or not isinstance(w['cleanup_checkpoint_ids'],list) or not w['cleanup_checkpoint_ids'] or not all(nonempty(x) for x in w['cleanup_checkpoint_ids']) or w['peak_parallelism'] is None or w['duplicate_submissions'] is None or not nonempty(w['session_isolation_evidence']) or not number(w['elapsed_seconds']) or not number(w['queue_wait_seconds'])):e.append('wave cannot settle before receipts, cleanup and metrics')
        previous_settled=previous_settled and w['settled']
    return e

def closeout(state,plan,binding,ledger,record):
    e=validate(state,plan,binding)+validate_cleanup(record,ledger)
    if e:return e
    e.extend(validate_tab_scope(ledger,binding))
    if ledger['run_id']!=state['run_id'] or ledger['plan_digest']!=state['plan_digest']:e.append('ledger belongs to another run')
    checks={c['id']:c for c in ledger['required_checkpoints']};scope={(c['boundary'],c['wave'],c['ticket']) for c in checks.values()}
    for i,w in enumerate(state['waves'],1):
        if not w['settled']:e.append('unsettled wave')
        if ('wave',i,None) not in scope:e.append('missing wave checkpoint')
        for k in w['cleanup_checkpoint_ids']:
            if k not in checks or checks[k]['wave']!=i or checks[k]['boundary']!='wave':e.append('wave cleanup reference missing/mismatched')
        for s in w['slots']:
            issue=s['issue_number']
            if issue is not None and ('ticket',i,issue) not in scope:e.append('missing ticket checkpoint')
            for k in s['test_checkpoint_ids']:
                if k not in checks or (checks[k]['boundary'],checks[k]['wave'],checks[k]['ticket'])!=('test',i,issue):e.append('test cleanup reference missing/mismatched')
    for x in ledger['resources']:
        if x['wave']>len(state['waves']) or x['ticket'] is not None and not any(s['issue_number']==x['ticket'] for s in state['waves'][x['wave']-1]['slots']):e.append('resource outside run wave/ticket scope')
    return e

def report(state):
    waves=[]; agents={}
    for i,w in enumerate(state['waves'],1):
        counts={k:sum(s['outcome']==k for s in w['slots']) for k in OUTCOMES}
        stages={k:sum(k in s['stages'] for s in w['slots']) for k in STAGES}
        for s in w['slots']:
            if s['agent']:
                a=agents.setdefault(s['agent'],dict(assigned=0,passed=0,observed_active_seconds=0,timed_slots=0,observed_queue_seconds=0,queue_timed_slots=0))
                a['assigned']+=1;a['passed']+=s['outcome']=='passed'
                if number(s['active_seconds']):a['observed_active_seconds']+=s['active_seconds'];a['timed_slots']+=1
                if number(s['queue_seconds']):a['observed_queue_seconds']+=s['queue_seconds'];a['queue_timed_slots']+=1
        waves.append(dict(wave=i,size=w['size'],outcomes=counts,stage_counts=stages,peak_parallelism=w['peak_parallelism'],elapsed_seconds=w['elapsed_seconds'],queue_wait_seconds=w['queue_wait_seconds'],duplicate_submissions=w['duplicate_submissions'],settled=w['settled']))
    return dict(run_id=state['run_id'],waves=waves,agents=agents,live_verified=False,all_slots_passed=all(w['outcomes']['passed']==w['size'] and w['duplicate_submissions']==0 for w in waves),all_waves_settled=all(w['settled'] for w in waves))

def require_windows_state_path(path):
    # Atomic staging and the lock must stay under the fixed temporary root on Windows.
    # This lexical guard is not reparse-point or ACL verification; the host checks those.
    if os.name=='nt' and not temporary_path_allowed(str(Path(path).absolute())):
        raise ValueError('new or updated state must be within the fixed temporary workspace')

def save_new(path,state):
    require_windows_state_path(path)
    # Exclusive creation prevents silently replacing an existing run. Caller must protect directory/ACL.
    with open(path,'x',encoding='utf-8') as f:json.dump(state,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())

def checkpoint(path,proposed,plan,binding,ledger=None,cleanup=None):
    """Atomically replace a checkpoint under exclusive local writer lock; no live calls."""
    require_windows_state_path(path)
    path=Path(path);lock=path.with_name(path.name+'.lock');temp=None
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    try:
        os.close(fd)
        old=read(path)
        errors=validate(old,plan,binding)+validate(proposed,plan,binding)
        if errors:raise ValueError('; '.join(errors))
        if proposed['revision']!=old['revision']+1:raise ValueError('stale checkpoint revision')
        newly_settled=[i for i,(a,b) in enumerate(zip(old['waves'],proposed['waves']),1) if not a['settled'] and b['settled']]
        if newly_settled:
            if len(newly_settled)!=1:raise ValueError('settle one wave at a time')
            i=newly_settled[0];w=proposed['waves'][i-1]
            errors=validate_cleanup(cleanup,ledger,i)
            if not errors:errors=validate_tab_scope(ledger,binding)
            if errors:raise ValueError('; '.join(errors))
            if ledger['run_id']!=proposed['run_id'] or ledger['plan_digest']!=proposed['plan_digest']:raise ValueError('wave ledger belongs to another plan')
            checks={c['id']:c for c in ledger['required_checkpoints']};scope={(c['boundary'],c['wave'],c['ticket']) for c in checks.values()}
            if any(k not in checks or checks[k]['boundary']!='wave' for k in w['cleanup_checkpoint_ids']):raise ValueError('wave receipt mismatch')
            ids={x['issue_number'] for x in w['slots'] if x['issue_number'] is not None}
            if any(x['ticket'] is not None and x['ticket'] not in ids for x in ledger['resources']):raise ValueError('resource outside wave scope')
            for x in w['slots']:
                issue=x['issue_number']
                if issue is not None and ('ticket',i,issue) not in scope:raise ValueError('missing ticket checkpoint')
                if any(k not in checks or (checks[k]['boundary'],checks[k]['wave'],checks[k]['ticket'])!=('test',i,issue) for k in x['test_checkpoint_ids']):raise ValueError('missing test checkpoint')
            if any(b['capacity_observed'] is not None or any(x['outcome']!='pending' or x['stages'] or (plan['intake']=='fresh' and x['issue_number'] is not None) for x in b['slots']) for b in proposed['waves'][i:]):raise ValueError('save settled wave before starting later waves')
        for before,after in zip(old['waves'],proposed['waves']):
            if before['settled'] and before!=after:raise ValueError('settled wave is immutable')
            for a,b in zip(before['slots'],after['slots']):
                if a['assignment_record'] is not None and a['assignment_record']!=b['assignment_record']:raise ValueError('original assignment/pin is immutable')
                if a['issue_number'] is not None and a['issue_number']!=b['issue_number']:raise ValueError('issue identity cannot change on resume')
                ah=a.get('stage_revisions',[]);bh=b.get('stage_revisions',[])
                if bh[:len(ah)]!=ah:raise ValueError('prior candidate revisions cannot be erased or replaced')
                if len(bh)>len(ah):
                    if len(bh)!=len(ah)+1 or a['outcome'] not in ('active','failed','blocked') or not a['attempts_settled'] or a['assignment_record'] is None or 'implementation' not in a['stages'] or 'merge' in a['stages'] or 'issue_closed' in a['stages']:
                        raise ValueError('rework requires a reconciled unmerged assignment and exactly one revision')
                    suffix={k:v for k,v in a['stages'].items() if k in STAGES[2:]}
                    prefix={k:v for k,v in a['stages'].items() if k not in STAGES[2:]}
                    if bh[-1]['superseded_stages']!=suffix or b['stages']!=prefix or b['outcome'] not in ('active','blocked') or b['attempts_settled']:
                        raise ValueError('rework must archive exact previous receipts and reset downstream stages')
                elif any(b['stages'].get(k)!=v for k,v in a['stages'].items()):raise ValueError('prior evidence cannot be erased or replaced')
                if bh and 'tests' in b['stages'] and 'tests' not in a['stages'] and not (set(b['test_checkpoint_ids'])-set(a['test_checkpoint_ids'])):raise ValueError('revised test receipt requires a new cleanup checkpoint')
                if b['recovery'][:len(a['recovery'])]!=a['recovery']:raise ValueError('prior recovery history cannot be erased')
                if a['outcome']=='passed' and a!=b:raise ValueError('passed slot is immutable')
                if not set(a['test_checkpoint_ids'])<=set(b['test_checkpoint_ids']):raise ValueError('cleanup checkpoints cannot be erased')
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,prefix=path.name+'.',delete=False) as f:
            temp=f.name;json.dump(proposed,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        os.replace(temp,path);temp=None
    finally:
        if temp and os.path.exists(temp):os.unlink(temp)
        os.unlink(lock)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('init','check','checkpoint','report','closeout'));p.add_argument('--plan',required=True);p.add_argument('--binding',required=True);p.add_argument('--state',required=True);p.add_argument('--proposed');p.add_argument('--ledger');p.add_argument('--cleanup');a=p.parse_args()
    try:
        plan,binding=read(a.plan),read(a.binding)
        if a.action=='init':save_new(a.state,initialize(plan,binding));out={'initialized':True,'live_verified':False};e=[]
        elif a.action=='checkpoint':
            if not a.proposed:raise ValueError('--proposed required')
            checkpoint(a.state,read(a.proposed),plan,binding,read(a.ledger) if a.ledger else None,read(a.cleanup) if a.cleanup else None);out={'checkpoint_saved':True};e=[]
        else:
            s=read(a.state);e=validate(s,plan,binding)
            if a.action=='closeout':
                if not a.ledger or not a.cleanup:raise ValueError('ledger and cleanup required')
                e=closeout(s,plan,binding,read(a.ledger),read(a.cleanup))
            out=report(s) if not e and a.action in ('report','closeout') else {}
    except (OSError,ValueError,TypeError,KeyError) as exc:e=[str(exc)];out={}
    print(json.dumps(dict(out,structural_valid=not e,errors=e,live_verification_performed=False),indent=2));return int(bool(e))
if __name__=='__main__':raise SystemExit(main())
