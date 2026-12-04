"""Validate declared TEST plan against a separately retained host binding. No live calls or authority."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from browser_policy import validate_connections, validate_selection

FIXED = dict(repository='vaymini-team/VayMini-Agent-Notifier-test-Sandbox', repository_id=1461125112,
             integration_branch='sandbox-dev', protected_reference='sandbox-main',
             slack_channel_name='agent-notifier-test', supervisor_port=47911, observer_port=47912)
SIZES = (2, 4, 6, 8, 10)
CLAIMS = ('instance_identity_verified','channel_binding_verified','credential_scope_verified','repository_identity_verified','isolation_verified','run_authorized')
DENIED = ('production_writes','paid_fallback','new_installation','modify_protected_reference')
SCENARIOS = ('end-to-end','parallel','browser-only','quota-exhaustion','browser-disconnection','service-restart','queue-recovery','concurrent-merge','cleanup','extended-operation','targeted')
PLAN_KEYS = set(FIXED) | set(CLAIMS) | set(DENIED) | set('schema run_id mode speed slack_channel_id binding_digest waves route browser_method fallback pattern concurrency distinct_ready_sessions host_capacity intake issue_numbers agents scenarios fault_injection_authorized cleanup finish'.split())
BIND_KEYS = set(FIXED) | set('schema run_id slack_channel_id slack_workspace_id supervisor_instance observer_instance source_sha agents browser_connections host_capacity evidence'.split())
AGENT_KEYS = set('id provider route session eligible approved enabled evidence'.split())

def nonempty(x): return isinstance(x,str) and bool(x.strip())
def positive(x): return type(x) is int and x > 0
def sha(x): return isinstance(x,str) and bool(re.fullmatch('[0-9a-f]{40}',x))
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def exact(x, keys): return isinstance(x,dict) and set(x)==set(keys)
def reject_duplicates(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError(f'duplicate JSON key: {k}')
        result[k]=v
    return result

def read(path):
    def invalid(value): raise ValueError('nonfinite JSON: '+value)
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=reject_duplicates,parse_constant=invalid)

def validate_binding(b):
    if not exact(b,BIND_KEYS): return ['binding requires exact schema fields']
    e=[]
    for k,v in FIXED.items():
        if type(b[k]) is not type(v) or b[k]!=v:e.append(f'binding {k} mismatch')
    if type(b['schema']) is not int or b['schema']!=3:e.append('binding schema must be 3')
    if not isinstance(b['slack_channel_id'],str) or not re.fullmatch(r'[CG][A-Z0-9]{8,}',b['slack_channel_id']):e.append('channel ID required')
    if not isinstance(b['slack_workspace_id'],str) or not re.fullmatch(r'T[A-Z0-9]{8,}',b['slack_workspace_id']):e.append('workspace ID required')
    for k in ('run_id','supervisor_instance','observer_instance'):
        if not nonempty(b[k]):e.append(k+' required')
    if b['supervisor_instance']==b['observer_instance']:e.append('instances must be distinct')
    if not sha(b['source_sha']):e.append('source SHA required')
    if not positive(b['host_capacity']):e.append('host capacity required')
    if not exact(b['evidence'],('repository','slack','instances','credentials','isolation','roster','capacity','authority')) or not all(nonempty(v) for v in b['evidence'].values()):e.append('independent host evidence references required')
    agents=b['agents']
    if not isinstance(agents,list) or not agents:return e+['verified roster required']
    ids=set()
    for a in agents:
        if not exact(a,AGENT_KEYS):e.append('agent schema invalid');continue
        if not all(nonempty(a[k]) for k in ('id','provider','session','evidence')) or a['route'] not in ('browser','native') or any(type(a[k]) is not bool for k in ('eligible','approved','enabled')):e.append('invalid roster entry');continue
        key=a['id'].casefold()
        if key in ids:e.append('duplicate roster ID')
        ids.add(key)
    e.extend(validate_connections(b['browser_connections'],agents,b['observer_instance']))
    return e

def validate(plan,binding=None):
    if not exact(plan,PLAN_KEYS):return ['plan requires exact schema fields (unknown or missing fields)']
    errors=validate_binding(binding)
    if errors:return errors
    if type(plan['schema']) is not int or plan['schema']!=3 or plan['mode']!='TEST':errors.append('TEST schema 3 required')
    for k,v in FIXED.items():
        if type(plan[k]) is not type(v) or plan[k]!=v:errors.append(f'{k} must match fixed test destination')
    if not nonempty(plan['run_id']) or plan['run_id']!=binding['run_id'] or plan['binding_digest']!=digest(binding) or plan['slack_channel_id']!=binding['slack_channel_id']:errors.append('plan must match separately saved run binding')
    for k in CLAIMS:
        if plan[k] is not True:errors.append(k+' required')
    for k in DENIED:
        if plan[k] is not False:errors.append(k+' must be false')
    waves=plan['waves']; valid_waves=isinstance(waves,list) and all(type(x) is int and x in SIZES for x in waves) and (len(waves)==1 or waves==list(SIZES))
    if not valid_waves:errors.append('select one size or all five waves')
    route=plan['route']; fallback=plan['fallback']
    if route not in ('browser-only','native-only','hybrid'):errors.append('unsupported route')
    if route in ('browser-only','native-only') and fallback!='none' or route=='hybrid' and fallback not in ('browser-to-native','native-to-browser','none'):errors.append('invalid fallback')
    if plan['pattern'] not in ('serial','parallel'):errors.append('separate serial and parallel plans required')
    chosen=plan['agents']; roster={a['id']:a for a in binding['agents']}; sessions=set()
    if not isinstance(chosen,list) or not chosen or not all(nonempty(x) for x in chosen) or len(set(chosen))!=len(chosen):errors.append('select distinct roster IDs')
    else:
        for ident in chosen:
            a=roster.get(ident)
            if not a or not all(a[k] for k in ('eligible','approved','enabled')):errors.append('agent not eligible: '+ident);continue
            if route=='browser-only' and a['route']!='browser' or route=='native-only' and a['route']!='native':errors.append('agent route mismatch')
            # Host must normalize real account/session aliases before making this binding.
            sessions.add(a['session'].strip().casefold())
        if len(sessions)!=len(chosen):errors.append('aliased sessions cannot be counted separately')
    errors.extend(validate_selection(plan,binding))
    cap=plan['concurrency']; n=plan['distinct_ready_sessions']; host=plan['host_capacity']
    if not all(positive(x) for x in (cap,n,host)) or n!=len(sessions) or host!=binding['host_capacity']:errors.append('capacity must match selected distinct sessions and binding')
    elif cap>min(n,host) or valid_waves and cap>max(waves) or plan['pattern']=='serial' and cap!=1:errors.append('concurrency exceeds scope/capacity')
    ids=plan['issue_numbers']
    if plan['intake']=='fresh':
        if ids!=[]:errors.append('fresh intake cannot include existing issue IDs')
    elif plan['intake']=='existing':
        if not valid_waves or not isinstance(ids,list) or not all(positive(x) for x in ids) or len(set(ids))!=len(ids) or len(ids)!=sum(waves):errors.append('existing intake requires exact distinct issue IDs')
    else:errors.append('invalid intake')
    scenarios=plan['scenarios']
    if not isinstance(scenarios,list) or not scenarios or not all(isinstance(x,str) and x in SCENARIOS for x in scenarios) or len(set(scenarios))!=len(scenarios):errors.append('invalid scenarios')
    elif any(x in ('quota-exhaustion','browser-disconnection','service-restart','queue-recovery') for x in scenarios) and plan['fault_injection_authorized'] is not True:errors.append('recovery scenario requires scoped fault authorization')
    if type(plan['fault_injection_authorized']) is not bool:errors.append('fault authority must be boolean')
    if plan['speed'] != 'FAST' or plan['cleanup'] not in ('automatic','retain-diagnostics') or plan['finish']!='pause-test-dispatch':errors.append('invalid speed, cleanup, or finish policy')
    return errors

def wave_limit(plan, wave_size, live_sessions, live_capacity):
    if wave_size not in plan['waves'] or not all(type(x) is int and x>=0 for x in (live_sessions,live_capacity)):raise ValueError('invalid wave/capacity')
    return min(wave_size,plan['concurrency'],live_sessions,live_capacity,1 if plan['pattern']=='serial' else wave_size)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('--binding',required=True);a=p.parse_args()
    try:errors=validate(read(a.plan),read(a.binding))
    except (OSError,ValueError,TypeError) as exc:errors=[str(exc)]
    print(json.dumps({'structural_valid':not errors,'errors':errors,'live_verification_performed':False},indent=2));return int(bool(errors))
if __name__=='__main__':raise SystemExit(main())
