"""Replaceable developer adapter. No live Supervisor calls, no package execution."""
from assignment_contract import *
from validate_run_plan import validate, digest as plan_digest
from run_state import validate as validate_state


def prepare_test_assignment(plan,binding,state,assignment,expected,approved_pin,*,host_verified=False):
    """Host first resolves actual wave slot, owner, base, approved Slack and live authority.
    expected must be independently retained, not a copy of an incoming agent reply.
    """
    errors=validate_state(state,plan,binding)
    if errors:return errors
    errors=authorize_record(assignment,expected,approved_pin,host_verified=host_verified)
    if errors:return errors
    a=assignment; roster={x['id']:x for x in binding['agents']}; agent=roster.get(a['agent_id'])
    if (a['mode']!='TEST' or a['run_id']!=plan['run_id'] or a['run_plan_digest']!=plan_digest(plan)
        or a['speed']!=plan['speed'] or a['repository']!=plan['repository'] or a['repository_id']!=plan['repository_id']
        or a['slack_channel_id']!=binding['slack_channel_id'] or a['slack_workspace_id']!=binding['slack_workspace_id']
        or a['agent_id'] not in plan['agents'] or not agent or a['session_id']!=agent['session'] or a['route']!=agent['route']
        or plan['intake']=='existing' and a['ticket'] not in plan['issue_numbers']):return ['assignment differs from frozen test plan/roster']
    slots=[s for w in state["waves"] if not w["settled"] for s in w["slots"] if s["issue_number"]==a["ticket"] and s["outcome"]=="active" and s["agent"]==a["agent_id"] and s["session"]==a["session_id"] and "intake" in s["stages"] and not s["attempts_settled"]]
    if len(slots)!=1:return ["assignment must match one active run slot"]
    if slots[0]["assignment_record"]!={"assignment":a,"digest":digest(a)}:return ["assignment differs from persisted original pin"]
    return []
