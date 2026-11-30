"""Host-observed workspace cleanup decisions; no filesystem deletion or authority grant."""
from dataclasses import dataclass
from pathlib import PureWindowsPath, PurePosixPath
import re
from .branch_policy import valid_sha

@dataclass(frozen=True)
class WorkspaceRecord:
    workspace_id: str
    assignment_id: str
    owner: str
    repository: str
    ticket: str
    path: str  # independently resolved canonical path; never model-derived
    kind: str  # WORKTREE, CLONE, GENERATED
    remote: str = ''  # safe remote identity, no credentials
    head: str = ''
    preservation_ref: str = ''
    verified: bool = False
    permanent: bool = False
    created_by_assignment: bool = False
    exclusive_owner: bool = False
    path_scope_verified: bool = False
    disposal_authorized: bool = False
    work_preserved: bool = False  # exact HEAD and all local-only changes accounted for
    dirty_or_untracked: bool | None = None
    persistent_data_safe: bool = False  # includes ignored files, local secrets and nested repos
    evidence_retained: bool = False
    in_use: bool | None = None
    path_exists: bool | None = None
    worktree_registered: bool | None = None
    removal_verified: bool = False
    cleanup_boundary: str = "ASSIGNMENT"  # TEST, TICKET, ASSIGNMENT
    test_run_id: str = ""


def path_key(path):
    """Conservative lexical comparison of host-resolved absolute paths.
    Actual filesystem identity, junctions, symlinks, aliases and mounts still
    require host revalidation under a fence. Reject ambiguous Windows forms.
    """
    if not isinstance(path,str) or not path or path.strip()!=path or any(ord(c)<32 for c in path): return None
    if re.match(r'^[A-Za-z]:[/\\]',path):
        p=PureWindowsPath(path)
        if not p.is_absolute() or len(p.parts)<2 or any(x in ('.','..') or x.rstrip(' .')!=x or ':' in x or any(c in x for c in '<>"|?*') for x in p.parts[1:]): return None
        if any(re.fullmatch(r'(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?',x,re.I) for x in p.parts[1:]): return None
        if any(x in ('.','..') for x in re.split(r'[/\\]',path)): return None
        return ('windows',)+tuple(x.casefold() for x in p.parts)
    if not path.startswith('/') or path.startswith('//') or '\\' in path: return None
    p=PurePosixPath(path)
    if len(p.parts)<2 or any(x in ('.','..') for x in path.split('/')): return None
    return ('posix',)+tuple(x.casefold() for x in p.parts)


def overlaps(a,b):
    return a[:min(len(a),len(b))]==b[:min(len(a),len(b))]


def plan_workspaces(assignment_id, records, *, inventory_verified=False):
    """Require trusted complete inventory. Retain ambiguity; removal only of owned disposable work.
    Adapter rechecks path identity, reparse/symlink boundaries and all facts under an exclusive fence.
    """
    if inventory_verified is not True or not isinstance(records,tuple):
        return 'RECONCILE_WORKSPACES', ()
    if any(not isinstance(w,WorkspaceRecord) or w.verified is not True or w.assignment_id!=assignment_id
           or not all(isinstance(v,str) and v.strip() for v in (w.workspace_id,w.owner,w.repository,w.ticket,w.path))
           or w.kind not in ('WORKTREE','CLONE','GENERATED')
           or w.cleanup_boundary not in ('TEST','TICKET','ASSIGNMENT')
           or (w.cleanup_boundary=='TEST' and not w.test_run_id.strip()) for w in records):
        return 'RECONCILE_WORKSPACES', ()
    keys=[path_key(w.path) for w in records]
    if any(k is None for k in keys) or len({w.workspace_id for w in records})!=len(records) or len(set(keys))!=len(records):
        return 'RECONCILE_WORKSPACES', ()
    held=[]
    for index,w in enumerate(records):
        if w.permanent or not w.created_by_assignment:
            # Historical/shared/production records may be inventoried but never removed here.
            continue
        if w.path_exists is False and w.worktree_registered is False and w.removal_verified is True and w.work_preserved is True and w.evidence_retained is True:
            continue
        identity=(w.kind=='GENERATED' or (bool(w.remote.strip()) and valid_sha(w.head) and bool(w.preservation_ref.strip())))
        registration=(w.worktree_registered is True if w.kind=='WORKTREE' else w.worktree_registered is False)
        safe=(identity and registration and w.path_exists is True and w.removal_verified is False
              and w.dirty_or_untracked is False and w.in_use is False and all(v is True for v in
              (w.exclusive_owner,w.path_scope_verified,w.disposal_authorized,w.work_preserved,w.persistent_data_safe,w.evidence_retained)))
        # Reject both directions of containment, including protected parents,
        # nested clones and separate ownership records. No bulk parent removal.
        if any(overlaps(keys[index],k) for j,k in enumerate(keys) if j!=index): safe=False
        if safe: return 'REMOVE_TEMP_WORKSPACE', (w.workspace_id,)
        held.append(w.workspace_id)
    return ('RECONCILE_WORKSPACES',tuple(held)) if held else ('CLEAR',())


def plan_cleanup_boundary(assignment_id, records, *, repository, ticket,
                          inventory_verified=False, stopped=False, boundary="TICKET", test_run_id=""):
    """Host calls after each test run and before ticket handoff/closure.
    Never select a different ticket's workspace. Keep all records in the
    overlap check, even those outside this boundary. Active work is retained.
    """
    if stopped is True: return 'STOP', ()
    if not repository or not ticket or not isinstance(records,tuple) or boundary not in ('TEST','TICKET') or (boundary=='TEST' and not test_run_id): return 'RECONCILE_WORKSPACES', ()
    if any(not isinstance(w,WorkspaceRecord) for w in records): return 'RECONCILE_WORKSPACES', ()
    # Mark out-of-boundary records protected for planning, without removing
    # them from inventory or implying their actual permanent status.
    from dataclasses import replace
    def due(w):
        return ((w.repository,w.ticket)==(repository,ticket)
                and (w.cleanup_boundary in ('TEST','TICKET') if boundary=='TICKET'
                     else w.cleanup_boundary=='TEST' and w.test_run_id==test_run_id))
    scoped=tuple(w if due(w) else replace(w,permanent=True) for w in records)
    return plan_workspaces(assignment_id,scoped,inventory_verified=inventory_verified)
