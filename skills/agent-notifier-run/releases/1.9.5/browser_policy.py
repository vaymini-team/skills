"""Structural Edge/browser identity policy. No network, browser control, or live attestation."""
import re
from datetime import datetime, timezone

METHODS=('edge-cdp','extension-only','extension-and-cdp','other-supported')
CDP_METHODS=('edge-cdp','extension-and-cdp')
CONNECTION_KEYS=set('agent method environment observer_instance browser_instance profile_id window_id target_id conversation_id extension_id driver cdp evidence'.split())
CDP_KEYS=set('endpoint pid process_started_at'.split())
EVIDENCE_KEYS=set('route_support window profile pairing target isolation endpoint'.split())
TOKEN=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,159}')

def token(x):return isinstance(x,str) and bool(TOKEN.fullmatch(x))
def text(x):return isinstance(x,str) and bool(x.strip())
def timestamp(x):
    try:
        d=datetime.fromisoformat(x.replace('Z','+00:00'));return d if d.tzinfo else None
    except (AttributeError,TypeError,ValueError):return None

def endpoint(x):
    if not isinstance(x,str):return False
    m=re.fullmatch(r'http://(?:127\.0\.0\.1|\[::1\]):([1-9][0-9]{0,4})',x)
    return bool(m and int(m[1])<=65535 and int(m[1]) not in (47811,47911,47912,47913,47921,47922))

def locator(instance,target):return f'{instance}/{target}'
def valid_locator(x):return isinstance(x,str) and len(x.split('/'))==2 and all(token(y) for y in x.split('/'))

def validate_connections(items,agents,observer,environment='TEST'):
    if not isinstance(items,list):return ['browser connections list required']
    e=[];ids=set();targets=set();conversations=set();endpoints={};instances={}
    roster={a['id'] for a in agents if isinstance(a,dict) and text(a.get('id')) and a.get('route')=='browser'}
    for c in items:
        if not isinstance(c,dict) or set(c)!=CONNECTION_KEYS:e.append('exact browser connection schema required');continue
        if not all(token(c[k]) for k in ('agent','browser_instance','profile_id','window_id','target_id','conversation_id','extension_id','driver')) or c['agent'] not in roster:e.append('invalid browser agent or identity');continue
        if c['agent'] in ids:e.append('duplicate browser agent binding')
        ids.add(c['agent'])
        if c['environment']!=environment or c['observer_instance']!=observer:e.append('cross-environment browser connection')
        if c['method'] not in METHODS:e.append('unknown browser method')
        if not isinstance(c['evidence'],dict) or set(c['evidence'])!=EVIDENCE_KEYS or not all(text(v) for v in c['evidence'].values()):e.append('browser identity evidence references required')
        target=locator(c['browser_instance'],c['target_id']).casefold();conv=c['conversation_id'].casefold()
        if target in targets or conv in conversations:e.append('duplicate browser target or conversation')
        targets.add(target);conversations.add(conv)
        d=c['cdp']
        if c['method'] in CDP_METHODS:
            if c['driver']!='playwright':e.append('Edge CDP requires supported Playwright route')
            if not isinstance(d,dict) or set(d)!=CDP_KEYS or not endpoint(d['endpoint']) or type(d['pid']) is not int or d['pid']<=0 or not timestamp(d['process_started_at']):e.append('valid loopback Edge CDP process binding required');continue
            identity=(d['pid'],d['process_started_at'],c['browser_instance'])
            # One endpoint cannot claim two process identities; one browser instance cannot claim two endpoints.
            if d['endpoint'] in endpoints and endpoints[d['endpoint']]!=identity:e.append('contradictory CDP endpoint identity')
            endpoints[d['endpoint']]=identity
            if c['browser_instance'] in instances and instances[c['browser_instance']]!=d:e.append('contradictory browser instance identity')
            instances[c['browser_instance']]=d
        elif d is not None:e.append('CDP binding prohibited for non-CDP method')
        if c['method']=='extension-only' and c['driver']!='extension':e.append('extension-only driver mismatch')
    return e

def validate_selection(plan,binding):
    method=plan['browser_method'];by_agent={c['agent']:c for c in binding['browser_connections']};roster={a['id']:a for a in binding['agents']}
    chosen=[a for a in plan['agents'] if isinstance(a,str) and roster.get(a,{}).get('route')=='browser'] if isinstance(plan['agents'],list) else []
    if plan['route']=='native-only':return [] if method=='none' else ['native-only requires browser_method none']
    if method not in METHODS:return ['explicit browser method required']
    if not chosen:return ['browser/hybrid route requires selected browser agent']
    return ['selected browser agent missing matching method: '+a for a in chosen if a not in by_agent or by_agent[a]['method']!=method]

# These are recorded pre-dispatch observations, not authorization or live proof.
LIVE_KEYS=set('schema run_id binding_digest agent observed_at connection recovery_evidence exact_destination_verified ready_verified'.split())
def validate_live(receipt,plan,binding,now=None):
    from validate_run_plan import validate,digest
    e=validate(plan,binding)
    if e:return e
    if not isinstance(receipt,dict) or set(receipt)!=LIVE_KEYS:return ['exact live browser receipt schema required']
    if type(receipt['schema']) is not int or receipt['schema']!=1 or receipt['run_id']!=plan['run_id'] or receipt['binding_digest']!=digest(binding):return ['receipt does not match frozen run binding']
    if receipt['agent'] not in plan['agents']:return ['receipt agent not selected']
    base=next((c for c in binding['browser_connections'] if c['agent']==receipt['agent']),None)
    if base is None:return ['no original browser binding']
    current=receipt['connection'];e=validate_connections([current],binding['agents'],binding['observer_instance'])
    if e:return e
    for k in ('agent','method','environment','observer_instance','browser_instance','profile_id','conversation_id','extension_id','driver'):
        if current[k]!=base[k]:e.append('browser logical identity changed: '+k)
    if any(c['agent']!=base['agent'] and locator(c['browser_instance'],c['target_id']).casefold()==locator(current['browser_instance'],current['target_id']).casefold() for c in binding['browser_connections']):e.append('target belongs to another bound agent')
    if any(current[k]!=base[k] for k in ('window_id','target_id','cdp')) and not text(receipt['recovery_evidence']):e.append('changed physical target requires supported recovery evidence')
    if receipt['recovery_evidence'] is not None and not text(receipt['recovery_evidence']):e.append('invalid recovery evidence')
    t=timestamp(receipt['observed_at']);now=now or datetime.now(timezone.utc)
    if not t or not 0 <= (now-t).total_seconds() <= 60:e.append('browser observation must be fresh (at most 60 seconds)')
    if receipt['exact_destination_verified'] is not True or receipt['ready_verified'] is not True:e.append('exact destination and readiness evidence required')
    return e

if __name__=='__main__':
    import argparse,json
    from validate_run_plan import read
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('receipt');p.add_argument('--plan',required=True);p.add_argument('--binding',required=True);a=p.parse_args()
    try:e=validate_live(read(a.receipt),read(a.plan),read(a.binding))
    except (OSError,ValueError,TypeError,KeyError) as exc:e=[str(exc)]
    print(json.dumps({'structural_valid':not e,'errors':e,'live_verification_performed':False},indent=2));raise SystemExit(int(bool(e)))
