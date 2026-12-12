"""v30 unified host-facing planner and dispatch bridge; no live adapters bundled.
Inputs are independent host observations, never assertions trusted from an LLM.
Legacy modules remain for compatibility/unit tests; use this entry for FAST dispatch.
"""
from dataclasses import dataclass, replace
from .continuity_policy import decide_continuity
from .delivery_goal import DeliverySnapshot, check_goal
from .queue_policy import select, QueueItem
from .policy import Decision
from .startup_policy import startup_gate
from .installation import verify_installation
from .delivery_progress import assess_progress

@dataclass(frozen=True)
class Assignment:
    # Immutable owner-approved finite scope, independently verified by host.
    tickets: tuple[tuple[str, str], ...]
    boundary: str = 'FULL'
    verified: bool = False
    assignment_id: str = ""

@dataclass(frozen=True)
class QueueSnapshot:
    assignment: Assignment
    items: tuple[QueueItem, ...]
    releases: tuple[tuple[str, DeliverySnapshot], ...] = ()
    current_verified: bool = False
    # Dynamic selector assignments (e.g. all TEST issues) require a fresh
    # complete selector readback. New matches are reconciled within authority.
    selector_scoped: bool = False
    selector_matches: tuple[tuple[str, str], ...] | None = None
    remaining_dispositions: tuple = ()

@dataclass(frozen=True)
class ExecutionDecision:
    action: str
    reason: str = ''
    repository: str | None = None
    ticket: str | None = None
    underlying: object = None
    candidate: object = None
    batch_evidence: object = None
    # For a switch, cadence belongs to the departing ticket, never the destination.
    source_repository: str | None = None
    source_ticket: str | None = None
    expected_source_head: str | None = None
    expected_target_head: str | None = None
    merge_evidence: object = None
    publication_revision: str | None = None
    completion_evidence: object = None
    closure_evidence: object = None
    assignment_id: str = ""


def queue_gate(q: QueueSnapshot, *, stopped=False, active_or_pending=False):
    def d(a, reason='', repository=None, ticket=None):
        return ExecutionDecision(a, reason, repository, ticket, assignment_id=q.assignment.assignment_id)
    if stopped: return d('STOP')
    if active_or_pending: return d('OBSERVE')
    a=q.assignment
    if not a.verified or not q.current_verified or a.boundary!='FULL' or not a.tickets:
        return d('RECONCILE','Verify original nonempty FULL assignment and current observations')
    keys=[(i.repository,i.ticket) for i in q.items]
    if (len(set(a.tickets))!=len(a.tickets) or len(set(keys))!=len(keys)
        or set(keys)!=set(a.tickets) or any(not i.authorized for i in q.items)):
        return d('RECONCILE','Reconcile exact authorized ticket set; do not silently drop tickets')
    if q.selector_scoped and (q.selector_matches is None or not set(q.selector_matches).issubset(a.tickets)):
        return d("RECONCILE_QUEUE","Refresh complete selector and reconcile newly eligible authorized tickets")
    from .completion_quality import reduced_closure_valid
    for i in q.items:
        if i.closed_verified and (i.closure_kind not in ("FULL","REDUCED") or (i.closure_kind=="REDUCED" and not reduced_closure_valid(i.reduced_closure,i.repository,i.ticket))):
            return d("RECONCILE_REDUCED_SCOPE","Verify actual closure classification and preserve original outstanding requirements",i.repository,i.ticket)
        if i.closed_verified and (i.issue_closed is not True or i.board_closed is not True):
            return d('RECONCILE_TICKET_CLOSURE','Verify both actual issue and board closure',i.repository,i.ticket)
    next_item=select(q.items,queue_authority_current=True)
    if next_item.action not in ('QUEUE_COMPLETE','QUEUE_DEFERRED'):
        i=next_item.item
        return d(next_item.action,repository=i.repository if i else None,ticket=i.ticket if i else None)
    reduced=any(i.closed_verified and i.closure_kind=="REDUCED" for i in q.items)
    if reduced:
        from .completion_quality import remaining_dispositions_valid
        if not remaining_dispositions_valid(q):
            return d("RECONCILE_REMAINING_REQUIREMENTS","Locate and continue authorized actionable debt; verify disposition of genuinely blocked or out-of-scope requirements")
    # Reconcile FULL delivery for other repos even alongside owner-approved debt.
    deferred=next_item.action=='QUEUE_DEFERRED'
    reduced_repos={i.repository for i in q.items if i.closed_verified and i.closure_kind=='REDUCED'}
    repos={i.repository for i in q.items if i.closed_verified and i.closure_kind=='FULL'}-reduced_repos
    assigned_repos={r for r,t in a.tickets}
    release_repos=[r for r,_ in q.releases]
    if len(set(release_repos))!=len(release_repos) or not repos.issubset(release_repos) or not set(release_repos).issubset(assigned_repos):
        return d('RECONCILE_DELIVERY_GOAL','Obtain current delivery evidence for every applicable assigned repository')
    for repo,snapshot in sorted(q.releases,key=lambda x:x[0]):
        if repo not in repos: continue
        action=check_goal('QUEUE_COMPLETE',snapshot)
        if action=='RECONCILE_MASTER':
            return replace(d(action,'Synchronize current verified PROD, not an older ticket',repo),
                expected_source_head=snapshot.prod_revision,expected_target_head=snapshot.master_revision,publication_revision=snapshot.prod_revision)
        if action!='GOAL_COMPLETE': return d(action,'Resolve remaining delivery debt',repo)
    if reduced:
        return replace(d('INCOMPLETE_DELIVERY','Approved reduced closures; remaining delivery is incomplete, not FULL success'),completion_evidence=q)
    if deferred:
        return replace(d('QUEUE_DEFERRED','Only verified owner-directed inactive tickets remain; not FULL success'),completion_evidence=q)
    return replace(d('GOAL_COMPLETE','All assigned tickets closed and every assigned PROD current and verified'),completion_evidence=q)


def decide_execution(status, checkpoint, observed, governance, sidecar, *, selection=None,
                     queue=None, review=None, progress=None, closure=None, existing_pr=None, loaded_paths=None, installation_root=None, **kwargs):
    """Authoritative active-task entry. Host supplies actual loaded paths, current
    finite queue and verified progress/review observations at safe tool boundaries.
    No observation is a grant; dispatch revalidates authority and effects.
    """
    def d(action, reason='', underlying=None, repository=None, ticket=None):
        routes={'PROMOTE_TEST':('DEV','TEST'),'PROMOTE_PROD':('TEST','PROD'),'SYNC_MASTER':('PROD','MASTER'),'RECONCILE_CURRENT_MASTER':('PROD','MASTER')}
        route=routes.get(action)
        refs=tuple(governance.refs.get(governance.branches[k]) for k in route) if route else (None,None)
        result=ExecutionDecision(action, reason, repository or governance.repository,
                                 ticket or governance.ticket, underlying, governance.candidate,
                                 expected_source_head=refs[0],expected_target_head=refs[1],
                                 publication_revision=refs[0] if action=='RECONCILE_CURRENT_MASTER' else None,
                                 assignment_id=status.get('task_id','') if isinstance(status,dict) else '')
        if action in ('CLOSE_TICKET','SET_CLOSED_STATUS','RECONCILE_CLOSED_BOARD','CONFIRM_CLOSED'):
            from .execution_boundary import FullClosure, BoardClosure
            lc=kwargs.get('lifecycle')
            proof=FullClosure(governance,tuple(kwargs.get('original_required_ids',())),tuple(x['id'] for x in checkpoint['ledger'] if x['state']=='VERIFIED'),getattr(lc,'original_requirements_verified',False) is True)
            result=replace(result,closure_evidence=proof if action=='CLOSE_TICKET' else BoardClosure(proof,getattr(lc,'remote_closed',None),getattr(lc,'board_closed',None)))
        return result
    base=decide_continuity(status,checkpoint,observed,governance,sidecar,selection=selection,**kwargs)
    # Do not interrupt busy/pending work, stop or real provider recovery.
    if base.action in ('STOP','OBSERVE') or observed.dispatch_pending or observed.activity=='BUSY':
        return d('STOP' if base.action=='STOP' else 'OBSERVE',base.reason,base)
    # Check the actual loaded package, not just a model's version label. Before
    # asking speed or dispatching work, reconcile unknown/mixed paths read-only.
    from pathlib import Path
    root=Path(installation_root or Path(__file__).resolve().parents[1]).resolve()
    if loaded_paths is None:
        return d('RECONCILE_SKILL_VERSION','Discover actual loaded instruction paths')
    paths={Path(p).resolve() for p in loaded_paths}
    required={root/'SKILL.md',root/'GLOBAL-DEVELOPMENT-POLICY.md'}
    if not (required.issubset(paths) or root/'BROWSER-PROMPT.md' in paths) or verify_installation(root,paths):
        return d('RECONCILE_SKILL_VERSION','Load one verified current package; do not mix historical instructions')
    def switch_to(item):
        return ExecutionDecision('SWITCH_TO_PRIORITY_TICKET',
            'Preserve and publish verified current work where permitted; reconcile pending effects before claiming next ticket',
            item.repository,item.ticket,item,source_repository=governance.repository,source_ticket=governance.ticket)

    def recover_to_queue(action, reason='', underlying=None):
        # Only replace a recovery/deferral decision with a verified independent
        # ticket when this session is actually usable and its state is current.
        if action not in ('CONTINUE_OTHER_WORK','DEFER_EXTERNAL','REASSESS_EXTERNAL_DEPENDENCY') or governance.boundary!='FULL':
            return d(action,reason,underlying)
        from .policy import validate_pair
        from .branch_policy import ready
        from .governed import SIDECAR
        if (not ready(governance).allowed or validate_pair(status,checkpoint)
            or observed.activity!='ENDED' or not observed.authority_current or not observed.quota_permits
            or observed.retry_after_pending or observed.dispatch_pending
            or (status['task_id'],status['session_id'],status['owner_generation'])!=(observed.task_id,observed.session_id,observed.generation)
            or status['sequence']<observed.minimum_sequence or status['state'] in ('PAUSED','CANCELLED','INTERRUPTED','COMPLETE')
            or status['reason'] in ('QUOTA_LIMIT','OWNERSHIP_LOST') or any(op['outcome']=='UNKNOWN' for op in checkpoint['operations'])
            or not SIDECAR.is_valid(sidecar) or sidecar['repository']!=governance.repository or sidecar['ticket']!=governance.ticket
            or sidecar['owner']!=governance.owner or sidecar['policy_digest']!=governance.policy_digest
            or sidecar['policy_source']!=governance.policy_source or sidecar['policy_version']!=governance.policy_version
            or sidecar['stage']!=governance.stage or sidecar['boundary']!=governance.boundary
            or sidecar['candidate_revision']!=(governance.candidate.revision if governance.candidate else None)
            or sidecar['artifact']!=(governance.candidate.artifact if governance.candidate else None)
            or sidecar['candidate_tickets']!=list(governance.candidate.tickets if governance.candidate else ())
            or not kwargs.get('original_required_ids') or not set(kwargs['original_required_ids']).issubset({x['id'] for x in checkpoint['ledger']})
            or (sidecar['task_id'],sidecar['session_id'],sidecar['owner_generation'],sidecar['sequence'])!=(observed.task_id,observed.session_id,observed.generation,status['sequence'])):
            return d(action,reason,underlying)
        if queue is None or not queue_valid(queue):
            return d('RECONCILE_QUEUE','Refresh original assigned queue before deferring or selecting independent work')
        current=[i for i in queue.items if (i.repository,i.ticket)==(governance.repository,governance.ticket)]
        if len(current)!=1 or current[0].stage!=governance.stage or current[0].owned_elsewhere or current[0].paused or current[0].closed_verified:
            return d('RECONCILE_QUEUE','Verify active ticket before switching')
        other=tuple(i for i in queue.items if i!=current[0])
        choice=select(other,queue_authority_current=True)
        if choice.action=='RECONCILE': return d('RECONCILE_QUEUE','Verify stages before recovery switch')
        if choice.action=='CLAIM_NEXT' and choice.item is not None:
            if current[0].eligible and (not current[0].deferred or current[0].prerequisite_changed):
                return d('RECORD_TICKET_DEFERRAL','Persist the verified blocker and eligibility change before switching; re-observe',underlying)
            return switch_to(choice.item)
        return d(action,reason,underlying)

    def queue_valid(q):
        return (q.assignment.verified and q.current_verified and q.assignment.boundary=='FULL'
            and bool(q.assignment.tickets) and len(set(q.assignment.tickets))==len(q.assignment.tickets)
            and len(q.items)==len(q.assignment.tickets)
            and {(i.repository,i.ticket) for i in q.items}==set(q.assignment.tickets)
            and all(i.authorized for i in q.items)
            and (not q.selector_scoped or (q.selector_matches is not None and set(q.selector_matches).issubset(q.assignment.tickets))))

    # The normal lifecycle correctly refuses DEV -> TEST when the candidate
    # has not reached DEV. Recover through the exact existing PR instead of
    # deferring it. Do not override unrelated authority/recovery decisions.
    lc=kwargs.get('lifecycle')
    if (existing_pr is not None and governance.stage=='DEV' and lc is not None
        and lc.source_contains_candidate is False and lc.remote_closed is not True
        and ((base.action=='CONTINUE_OTHER_WORK' and base.reason=='Exact fast-forward and source ancestry required')
             or (base.action=='DISCOVER_RECOVERY' and base.reason=='Identify exact failed prerequisite and discover distinct permitted remedies; Exact fast-forward and source ancestry required')
             or base.action=='RECONCILE_PROMOTION')):
        from .existing_pr import eligible_pr
        if eligible_pr(governance,existing_pr):
            base=Decision('CONTINUE_LIFECYCLE','Verified existing PR can resolve missing DEV integration')
    if base.action in ('CONTINUE_OTHER_WORK','DEFER_EXTERNAL','REASSESS_EXTERNAL_DEPENDENCY'):
        return recover_to_queue(base.action,base.reason,base)
    normal={'SET_DEV_STATUS','REQUEST_RESUME','CONTINUE_LIFECYCLE','SELF_REVIEW','PROMOTE_TEST','SET_TEST_STATUS','SET_RELEASE_GATE_STATUS','BOUNDARY_COMPLETE','PROMOTE_PROD','SET_PROD_STATUS','RECONCILE_DEPLOYMENT','SET_MASTER_SYNC_STATUS','SYNC_MASTER','CLOSE_TICKET','SET_CLOSED_STATUS','RECONCILE_CLOSED_BOARD','RETURN_DEV','RECONCILE_CURRENT_MASTER'}
    if base.action in normal and governance.boundary=='FULL':
        if queue is None:
            return d('RECONCILE_QUEUE','Refresh original assigned queue and actual stages before work')
        if not queue_valid(queue):
            return d('RECONCILE_QUEUE','Reconcile exact original authorized queue')
        active=[i for i in queue.items if (i.repository,i.ticket)==(governance.repository,governance.ticket)]
        if len(active)!=1 or active[0].stage!=governance.stage or active[0].owned_elsewhere or active[0].paused or active[0].closed_verified:
            return d('RECONCILE_QUEUE','Reconcile active ownership and actual stage')
        choice=select(queue.items,queue_authority_current=True)
        if choice.action=='RECONCILE': return d('RECONCILE_QUEUE','Verify all eligible stages')
        rank={'TEST':0,'MASTER_SYNC':1,'PROD':1,'AWAITING_RELEASE_APPROVAL':1,'DEV':2,'BACKLOG':3,'OPEN':3}
        if choice.action=='CLAIM_NEXT' and choice.item and choice.item!=active[0] and (not active[0].eligible or (active[0].deferred and not active[0].prerequisite_changed) or rank.get(choice.item.stage,99)<rank.get(governance.stage,99)):
            return switch_to(choice.item)
        if choice.action in ('QUEUE_DEFERRED','REASSESS_EXTERNAL_DEPENDENCY'):
            return d('REASSESS_EXTERNAL_DEPENDENCY','Re-evaluate deferred prerequisites and permitted remedies; do not claim completion')
    work={'REQUEST_RESUME','CONTINUE_LIFECYCLE','SELF_REVIEW','PROMOTE_TEST','SET_TEST_STATUS','SET_RELEASE_GATE_STATUS','BOUNDARY_COMPLETE'}
    if base.action in work and governance.stage in ('DEV','TEST'):
        # Watchdog/feasibility are now on the main route. Reassess once per observed
        # milestone/window; host persists the disposition and next action.
        if progress is None: return d('CHECK_DELIVERY_FEASIBILITY','Observe current access, environment and delivery path before work')
        next_progress=assess_progress(progress)
        if next_progress!='CONTINUE_DELIVERY': return recover_to_queue(next_progress,'Resolve feasibility or delivery stagnation; continue independent work',progress)
        from .review_policy import plan_review
        step=plan_review(governance,review)
        if step.action!='ADVANCE_UNCHANGED':
            if step.action in ('FIX_MATERIAL_DEFECT','RUN_REQUIRED_CHECKS'):
                from .closure_focus import closure_gate
                next_work=closure_gate(governance.repository,governance.ticket,governance.candidate,step.action,closure,ledger=checkpoint['ledger'])
                if next_work!='ALLOW':
                    return recover_to_queue(next_work,'Identify the exact remaining closure requirement and productive action; avoid unrelated work',closure)
            return d(step.action,step.reason,step)
        # A verified existing PR must be integrated before further promotion.
        # This route is only available in DEV after review and required checks.
        if existing_pr is not None and governance.stage=='DEV' and lc is not None and lc.source_contains_candidate is False and lc.remote_closed is not True:
            from .existing_pr import eligible_pr
            if eligible_pr(governance,existing_pr) and (governance.boundary!='FULL' or (queue is not None and all((governance.repository,t) in queue.assignment.tickets for t in governance.candidate.tickets))):
                m=existing_pr.merge
                return replace(d('INTEGRATE_EXISTING_PR','Integrate the verified existing PR; re-observe exact merged DEV result',existing_pr),
                    expected_source_head=m.source_head,expected_target_head=m.target_head,publication_revision=m.result_head,merge_evidence=m)
        # Workspace review can satisfy candidate review only with independent
        # exact-candidate binding; never launch a redundant review merely to record it.
        if base.action=='SELF_REVIEW':
            if review.candidate==governance.candidate and governance.candidate is not None and review.candidate_binding_verified:
                return d('RECORD_REVIEW_EVIDENCE','Record existing verified review for this exact candidate; re-observe',review)
            return d('RECONCILE_REVIEW_EVIDENCE','Bind completed inspection to exact candidate or inspect only changed scope',review)
        missing=(governance.stage=='DEV' and not governance.dev_verified) or (governance.stage=='TEST' and not governance.test_verified)
        if missing:
            return d('RECONCILE_CHECK_EVIDENCE','Reconcile existing stage-specific results; run only checks still missing',review)
        if base.action in ('REQUEST_RESUME','CONTINUE_LIFECYCLE'):
            return d('RECONCILE_DELIVERY_ACTION','Review and checks complete; establish exact candidate or missing lifecycle prerequisite, not another review/test',review)
    if base.action in ('COMPLETE','BOUNDARY_COMPLETE') and governance.boundary!='FULL':
        from .execution_boundary import ScopedCompletion
        proof=ScopedCompletion(governance,tuple(kwargs.get('original_required_ids',())),tuple(x['id'] for x in checkpoint['ledger'] if x['state']=='VERIFIED'),observed.completion_verified is True,status.get('task_id',''))
        return replace(d('BOUNDARY_COMPLETE',base.reason,base),completion_evidence=proof)
    if base.action!='COMPLETE' or governance.boundary!='FULL':
        return d(base.action,base.reason,base)
    if queue is None:
        return d('RECONCILE_DELIVERY_GOAL','FULL completion needs original queue and verified production snapshot')
    if (governance.repository,governance.ticket) not in queue.assignment.tickets:
        return d('RECONCILE','Active ticket missing from original scope')
    active=[i for i in queue.items if (i.repository,i.ticket)==(governance.repository,governance.ticket)]
    if len(active)!=1 or not active[0].closed_verified:
        return d('RECONCILE_TICKET_CLOSURE','Active ticket closure must be independently observed')
    result=queue_gate(queue,stopped=observed.stop_requested or governance.stopped,
                      active_or_pending=observed.dispatch_pending or observed.activity=='BUSY')
    if result.action=='CLAIM_NEXT':
        result=replace(result,source_repository=governance.repository,source_ticket=governance.ticket)
    return result


_PUBLICATION_ROUTES = {'PROMOTE_TEST':('DEV','TEST'),'PROMOTE_PROD':('TEST','PROD'),
    'SYNC_MASTER':('PROD','MASTER'),'RECONCILE_CURRENT_MASTER':('PROD','MASTER'),
    'RECONCILE_MASTER':('PROD','MASTER'),'PUSH_VERIFIED_INCREMENT':('DEV','DEV'),
    'PUBLISH_DEV_INTEGRATION':('DEV','DEV'),'INTEGRATE_EXISTING_PR':('DEV','DEV')}


def publication_guard(decision, merge):
    """Require exact independently observed expected refs for every known publication.
    Historical MASTER repair is bound to current verified PROD, never old candidate.
    Recovery/inspection handlers are not publication handlers and cannot write refs.
    """
    from .merge_safety import merge_gate
    route=_PUBLICATION_ROUTES.get(decision.action)
    if not route: return decision
    revision=decision.publication_revision or getattr(decision.candidate,'revision',None)
    # A normal candidate promotion cannot override the candidate revision.
    if decision.action in ('PROMOTE_TEST','PROMOTE_PROD','SYNC_MASTER'):
        revision=getattr(decision.candidate,'revision',None)
    if decision.action in ('RECONCILE_CURRENT_MASTER','RECONCILE_MASTER') and revision!=decision.expected_source_head:
        revision=None
    action=merge_gate(decision.repository,decision.ticket,*route,revision,merge)
    if action=='ALLOW' and (merge.source_head,merge.target_head)!=(decision.expected_source_head,decision.expected_target_head):
        action='CHECK_MERGE_SAFETY'
    if action!='ALLOW':
        return ExecutionDecision(action,'Verify exact refs, ownership, preserved concurrent changes and candidate evidence before publication',decision.repository,decision.ticket,decision,decision.candidate)
    return replace(decision,merge_evidence=merge)


def dispatch_one(adapter, decision):
    """Host bridge: adapter atomically validates scope/fence/state, reserves, journals
    and runs an allowlisted handler; uncertain effects stay pending. No shell strings.
    Adapter is responsible for real authorization, durability and atomicity.
    """
    terminal={'ASK_SPEED','STOP','GOAL_COMPLETE','COMPLETE','BOUNDARY_COMPLETE','OBSERVE','WAIT_SPEED','WAIT_MODE_DEFINITION','DEFER_EXTERNAL','WAIT_FOR_ACCESS','QUEUE_DEFERRED','SUSPEND','RECOVERY_REQUIRED'}
    from .execution_boundary import allowed_action, verify_completion, verify_reduced_dispatch, verify_full_dispatch, verify_board_dispatch, verify_stop
    if not isinstance(decision,ExecutionDecision) or not allowed_action(decision.action):
        return ExecutionDecision('RECOVERY_REQUIRED','Unknown action rejected; use the authoritative planner')
    if decision.action=='STOP':
        return verify_stop(adapter,decision)
    if decision.action in ('GOAL_COMPLETE','BOUNDARY_COMPLETE','INCOMPLETE_DELIVERY','QUEUE_DEFERRED'):
        return verify_completion(adapter,decision)
    if decision.action in terminal: return decision
    if decision.action in ('HOLD','MANUAL_RECOVERY'):
        # Never interpret a hold or manual recovery label as authority to mutate.
        # The host must inspect current restrictions and discover permitted routes.
        return ExecutionDecision('RECOVERY_REQUIRED', decision.reason,
                                 getattr(decision,'repository',None), getattr(decision,'ticket',None), decision)
    if decision.action=='REPAIR_BOARD_STATUS':
        # Generic recovery may discover a repair but must use the specific
        # lifecycle action and its evidence gate for the actual board write.
        return ExecutionDecision('RECONCILE_LIFECYCLE','Discover the correct board transition; no generic board write',decision.repository,decision.ticket,decision)
    if decision.action in ('SET_CLOSED_STATUS','RECONCILE_CLOSED_BOARD','CONFIRM_CLOSED') and not verify_board_dispatch(adapter,decision):
        return ExecutionDecision('RECONCILE_TICKET_CLOSURE','Verify issue closure, exact original acceptance or approved reduced scope, and board state before closing the board',decision.repository,decision.ticket)
    if decision.action=='CLOSE_TICKET' and not verify_full_dispatch(adapter,decision):
        return ExecutionDecision('RECONCILE_TICKET_CLOSURE','Require current original requirements and exact verified release before closure',decision.repository,decision.ticket)
    if decision.action=='CLOSE_REDUCED_SCOPE' and not verify_reduced_dispatch(adapter,decision):
        return ExecutionDecision('RECONCILE_REDUCED_SCOPE','Verify independent original requirements ledger, exact approval and preserved debt',decision.repository,decision.ticket)
    if decision.action in ('RESTORE_TEMP_RESOURCE','REMOVE_TEMP_WORKSPACE','REQUEST_GROUPED_APPROVAL'):
        from .operational_debt import verify_operational_action
        if not verify_operational_action(adapter,decision):
            return ExecutionDecision('RECONCILE_OPERATIONAL_DEBT','Verify current owned resources or exact pending approval requests before acting',decision.repository,decision.ticket)
    if decision.action=='INTEGRATE_EXISTING_PR':
        from .existing_pr import verify_pr_dispatch
        if not verify_pr_dispatch(adapter,decision):
            return ExecutionDecision('CHECK_MERGE_SAFETY','Refresh existing PR head, DEV head, scope and all required merge gates',decision.repository,decision.ticket)
    # Also protect callers that use dispatch_one directly. No raw publication bypass.
    decision=publication_guard(decision,getattr(decision,'merge_evidence',None))
    if not allowed_action(decision.action):
        return ExecutionDecision('RECOVERY_REQUIRED','Unrecognized derived action rejected')
    try:
        reservation=adapter.reserve_verified(decision)
    except Exception:
        return ExecutionDecision('RECOVERY_REQUIRED','Reservation outcome uncertain; inspect journal and ownership before retry',underlying=decision)
    if reservation is None: return ExecutionDecision('OBSERVE','No safe reservation; re-observe')
    try:
        adapter.journal_intent(reservation,decision)
    except Exception:
        adapter.mark_unknown(reservation)
        return ExecutionDecision('RECONCILE','Journal reservation uncertain; no effect dispatched')
    try:
        adapter.execute_allowed(reservation,decision)
        if adapter.verify_effect(reservation,decision) is not True:
            adapter.mark_unknown(reservation)
            return ExecutionDecision('RECONCILE','Effect not verified')
        adapter.confirm(reservation)
    except Exception:
        adapter.mark_unknown(reservation)
        return ExecutionDecision('RECONCILE','Operation outcome uncertain; do not replay')
    return ExecutionDecision('REOBSERVE','Verified effect; immediately plan next action')


@dataclass(frozen=True)
class BatchSnapshot:
    repository: str
    candidate: object
    items: tuple
    contents_verified: bool = False
    current_verified: bool = False
    compatible: bool = False
    assignment_verified: bool = False
    assigned_tickets: tuple[str, ...] = ()


# Sidecar Git writes can precede normal delivery, not an authority/recovery gate.
_GIT_ACTIONS = frozenset(('COMMIT_VERIFIED_INCREMENT','PUSH_VERIFIED_INCREMENT','RECONCILE_GIT_EFFECT'))
_PRIMARY_FOR_CADENCE = frozenset(('REQUEST_RESUME','CONTINUE_LIFECYCLE','SELF_REVIEW',
    'PROMOTE_TEST','SET_TEST_STATUS','PROMOTE_PROD','SET_PROD_STATUS','SYNC_MASTER',
    'CONTINUE_RELEASE_DELIVERY','PREPARE_ELIGIBLE_CANDIDATE','CLOSE_TICKET','CLOSE_REDUCED_SCOPE','ADVANCE_UNCHANGED',
    'INSPECT_TICKET_CODE','FIX_MATERIAL_DEFECT','RUN_REQUIRED_CHECKS','RECORD_REVIEW_EVIDENCE',
    'RECONCILE_REVIEW_EVIDENCE','RECONCILE_CHECK_EVIDENCE','RECONCILE_DELIVERY_ACTION',
    'CHECK_DELIVERY_FEASIBILITY','CHECK_CLOSURE_PATH','REASSESS_DELIVERY_ACTION','CHECK_MERGE_SAFETY','RECONCILE_MERGE_CONFLICTS','VERIFY_MERGED_CANDIDATE','RETURN_DEV','SET_DEV_STATUS',
    'SET_RELEASE_GATE_STATUS','SET_MASTER_SYNC_STATUS','SET_CLOSED_STATUS','RECONCILE_CLOSED_BOARD','RECONCILE_CURRENT_MASTER','RECONCILE_MASTER','RECONCILE_DEPLOYMENT','VERIFY_PRODUCTION',
    'DISCOVER_DELIVERY_RECOVERY','REASSESS_EXTERNAL_DEPENDENCY','RECONCILE_PROMOTION','RECONCILE_MERGED_CANDIDATE',
    'SWITCH_TO_PRIORITY_TICKET','CLAIM_NEXT','CONTINUE_OTHER_WORK','RECORD_TICKET_DEFERRAL','INTEGRATE_EXISTING_PR'))
_SWITCH_ACTIONS = frozenset(('SWITCH_TO_PRIORITY_TICKET','CLAIM_NEXT','CONTINUE_OTHER_WORK'))
_NO_NOTICES = frozenset(('ASK_SPEED','RECONCILE_SKILL_VERSION','STOP','WAIT_SPEED','WAIT_MODE_DEFINITION','COMPLETE','GOAL_COMPLETE','BOUNDARY_COMPLETE','INCOMPLETE_DELIVERY','HOLD','MANUAL_RECOVERY','RECOVERY_REQUIRED'))


def execute_cycle(adapter, decision, *, cadence=None, batch=None, merge=None):
    """Single execution tick; host supplies fresh, independently verified observations.

    Dispatch at most one primary/Git/batch operation per tick, then re-observe.
    Never replay an outdated main decision after a commit or push. Notifications
    are an independent durable sidecar, not a stopping condition. No live host
    adapters or scheduler are included. HOLD/MANUAL_RECOVERY require host
    observation, not generic dispatch or a user-facing blocker report.
    """
    from .cadence import due
    from .delivery_batch import plan_batch
    from .execution_boundary import allowed_action
    if not isinstance(decision,ExecutionDecision) or not allowed_action(decision.action):
        return ExecutionDecision('RECOVERY_REQUIRED','Unknown action rejected before side effects')
    actions=due(cadence) if cadence is not None else ()
    final_lifecycle_due=(decision.action in ('COMPLETE','GOAL_COMPLETE','BOUNDARY_COMPLETE','INCOMPLETE_DELIVERY') and cadence is not None and bool(cadence.pending_lifecycle_event.strip()))
    if decision.action not in _NO_NOTICES or final_lifecycle_due:
        for action in actions:
            if action in ('POST_SLACK_PROGRESS','POST_SLACK_LIFECYCLE','RECONCILE_SLACK_POST') and (not final_lifecycle_due or action!='POST_SLACK_PROGRESS'):
                try:
                    # Host must durably record intent before attempting the post.
                    adapter.enqueue_notification(action, cadence)
                except Exception:
                    # Retain independently retryable debt, even on enqueue failure.
                    # If the debt store is unavailable, the unconfirmed cadence
                    # remains due on the next independently observed tick.
                    try:
                        adapter.record_notification_debt(action, cadence)
                    except Exception:
                        pass
    if decision.action in ('COMPLETE','GOAL_COMPLETE','BOUNDARY_COMPLETE','INCOMPLETE_DELIVERY') and cadence is not None:
        if cadence.git_operation_pending:
            return ExecutionDecision('OBSERVE','Git operation pending; re-observe before completion')
        if cadence.unknown_git_effect or cadence.changed_verified_increment or cadence.verified_unpushed:
            return ExecutionDecision('RECONCILE_GIT_SCOPE','Reconcile remaining publication debt against assignment boundary before reporting completion',decision.repository,decision.ticket,decision)
    if decision.action in _PRIMARY_FOR_CADENCE or (decision.action=='EXECUTE_RECOVERY_STEP' and cadence is not None and cadence.recovery_publication_safe and bool(decision.repository and decision.ticket) and (cadence.repository,cadence.ticket)==(decision.repository,decision.ticket)):
        if cadence is not None and cadence.git_operation_pending:
            return ExecutionDecision('OBSERVE','Git operation pending; observe before any next mutation')
        switching=decision.action in _SWITCH_ACTIONS
        source=(getattr(decision,'source_repository',None),getattr(decision,'source_ticket',None))
        if switching and decision.action=='CONTINUE_OTHER_WORK' and not any(source):
            source=(decision.repository,decision.ticket)
        git_due=next((a for a in actions if a in _GIT_ACTIONS),None)
        # A standalone queue pickup with no departing ticket may have no cadence.
        # Active switches must have current source Git observations, not destination observations.
        if switching and (any(source) or decision.action=='SWITCH_TO_PRIORITY_TICKET' or git_due):
            if cadence is None or not all(source) or (cadence.repository,cadence.ticket)!=source or cadence.stopped or cadence.read_only or not cadence.owner_verified:
                return ExecutionDecision('RECONCILE_GIT_SCOPE','Observe departing ticket Git state before switching',source[0],source[1],decision)
        if git_due:
            repo,ticket=source if switching else (decision.repository,decision.ticket)
            if not switching and (cadence.repository or cadence.ticket) and (cadence.repository,cadence.ticket)!=(repo,ticket):
                return ExecutionDecision('RECONCILE_GIT_SCOPE','Cadence belongs to a different ticket; refresh observations',repo,ticket,decision)
            git_decision=ExecutionDecision(git_due,'Verified cadence action',repo,ticket,cadence)
            if git_due=='PUSH_VERIFIED_INCREMENT':
                git_decision=replace(git_decision,expected_source_head=cadence.publication_source_head,
                    expected_target_head=cadence.publication_target_head,publication_revision=cadence.publication_revision)
                git_decision=publication_guard(git_decision,merge)
            return dispatch_one(adapter,git_decision)
        if switching and cadence is not None and any(source):
            if cadence.unknown_git_effect:
                return ExecutionDecision('RECONCILE_GIT_SCOPE','Resolve uncertain Git effect before switching',source[0],source[1],decision)
            if not cadence.switch_checkpoint_verified:
                return dispatch_one(adapter,ExecutionDecision('CHECKPOINT_BEFORE_SWITCH','Preserve work and verify safe switch; re-observe before claiming',source[0],source[1],decision))
    if batch is not None and decision.action=='PROMOTE_TEST':
        # This is not a promotion grant. Only the existing TEST-boundary action
        # may be substituted, and the host must revalidate the exact candidate.
        active_repo=getattr(decision,'repository',None)
        active_ticket=getattr(decision,'ticket',None)
        if (not batch.assignment_verified or not active_repo or active_repo!=batch.repository
            or active_ticket not in batch.assigned_tickets
            or batch.candidate is None or batch.candidate!=getattr(decision,'candidate',None)
            or not set(batch.candidate.tickets).issubset(batch.assigned_tickets)):
            return dispatch_one(adapter,ExecutionDecision('RECONCILE_BATCH','Verify original assignment and candidate scope',active_repo,active_ticket))
        planned=plan_batch(batch.candidate,batch.items,contents_verified=batch.contents_verified,
                           current_verified=batch.current_verified,compatible=batch.compatible)
        if planned.action=='TEST_EXACT_CANDIDATE':
            # Preserve the already gated DEV -> TEST promotion; actual integrated
            # testing follows on TEST, never on an unpromoted candidate.
            decision=replace(decision,batch_evidence=batch)
        else:
            return dispatch_one(adapter,ExecutionDecision(planned.action,'Reconcile exact release batch',active_repo,active_ticket,batch))
    return dispatch_one(adapter, publication_guard(decision,merge if merge is not None else decision.merge_evidence))
