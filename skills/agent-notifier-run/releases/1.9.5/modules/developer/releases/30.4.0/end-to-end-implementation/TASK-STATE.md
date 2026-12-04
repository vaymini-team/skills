# Task state — copy to an authorized recoverable location

Template, not a live record. Keep one record per parent task. No secrets or private transcripts. Update at initialization, significant operations (before and after), meaningful milestones, permission changes, and every 10 active minutes or 10 significant actions where observable, at safe boundaries. Do not publish solely to preserve state.

- Stable task ID / original request / acceptance criteria:
- Current session ID / owner generation / sequence / last update:
- Skill version / available tools / actual checkpoint location:
- Startup speed: UNSELECTED / FAST / UNDEFINED; direct user response evidence, session/task binding, verified same-task rollover if applicable:
- Authority reference and revision; separate edit, commit, push, PR, merge, closure, deploy, messaging, checkpoint, rollover, billing permissions:
- Stop / pause / cancellation state and latest user instruction:
- Repository / workspace / branch / base / current HEAD / remote state:
- Working tree / actual recoverable uncommitted edits location / confirmed accessibility:
- Execution state / reason:
- Last confirmed action / evidence:

## Governance (project tasks)
- Canonical policy source/version/digest, approval and project overlay:
- Project slug / actual branch mapping / migration status:
- Original ticket ID / accountable owner / lifecycle stage (independent of execution state):
- Assignment delivery boundary (DEV / TEST / FULL) and scoped operation authorizations:
- Pinned release candidate SHA / artifact digest / all included ticket IDs:
- Evidence of developer checks, TEST acceptance, approval identity/validity, PROD deployment/verification, MASTER alignment, closure:
- Expected source and target refs for in-flight promotions / synchronization state:

## Requirements ledger

| ID | Acceptance requirement | TODO / DOING / VERIFIED / BLOCKED / N/A | Evidence / tested revision | Next action or blocker / N/A reason |
|---|---|---|---|---|
| R1 | | TODO | | |

## Operation journal

| Operation ID | Intent / target / preconditions | UNKNOWN / CONFIRMED_SUCCESS / CONFIRMED_FAILURE | Evidence |
|---|---|---|---|

Record UNKNOWN before dispatch; reconcile actual effect after execution. Never replay an uncertain write blindly.

## Retry and context state

- Operation retry counters (operation ID, attempts, failure/evidence):
- Premature-stop incident ID and resume attempts:
- Interruption ID and successor attempts:
- Superseded logs / decisions summarized; unresolved operations retained:
- Exact next executable action:
- Remaining blockers and required authorization/prerequisites:

## Blocker and review ledger (v7)

- Blocker ID / affected requirement / exact error / last confirmed step:
- Root cause or hypothesis / distinct permitted remedies tried / evidence and outcome:
- Remaining viable routes / independent work / condition for revisiting / exact external prerequisite:
- Review scope and exact revision / read-only or authorized fixes:
- Coverage area / pending, inspected, recheck or inaccessible / method and evidence:
- Finding ID / severity / location / evidence / disposition / affected areas to recheck:
- Final coverage reconciliation / additional findings / residual uncertainty:
- User-facing reporting preference: silent by default; explicit update requests and host-mandated notices only. Never end a turn to announce a recoverable blocker. Keep internal status/checkpoints current.

## New chat recovery prompt

Resume the same parent assignment using the current end-to-end-implementation v30 skill and this record. Verify current authority, exclusive ownership, stop state and actual workspace/remote evidence. Reconcile UNKNOWN operations before any replay. Preserve other contributors' work. Execute the first unfinished required authorized action immediately, then continue until verified completion or a genuine stopping condition. The checkpoint is not a permission grant.

## Review and closure recovery (v8)
- Effective review policy / source; SELF or required independent review; no optional reviewer wait:
- SELF or INDEPENDENT / exact candidate / coverage and findings evidence:
- Original remote ticket ID / observed open or closed state / time / evidence:
- Pending authorized publication, promotion, deployment, MASTER sync or close operation (intent and outcome):
- Closure authorization and re-fetch confirmation:
Reconcile unknown operations and stale review evidence before proceeding.

## Standing authority (v9)
- Grant ID/source, policy version/digest, owner, exact repository and ticket scope, current validity and delivery boundary:
- Resolved permitted routine operations, actual host capabilities, exclusions and explicit newer restrictions:
- Release mode MANUAL/STANDING, target, eligible bundled tickets/categories, independently verified candidate-bound authorization evidence:
- Next action already covered by grant (execute without new request); genuine unmet external gate if any:

## Ticket pickup evidence (mandatory)
- Pickup timestamp / accountable owner / authoritative board item ID:
- Prior status and observed current status:
- DEV update intent, result, and re-fetch evidence (or already DEV / preserved later stage):
- Uncertain update to reconcile before development:

## Completion debt and queue state
- Original required IDs and authorized amendments (source/evidence):
- Verified and outstanding delivery actions (evidence per action):
- Actual issue state / authoritative board status / observed at:
- Queue ID, authorized ticket IDs, priorities and current claims:
- Deferred items, exact prerequisite, last evidence and eligibility change:
- Method retry counters and distinct recovery routes:
- Required review evidence; exact candidate coverage (no optional reviewer wait in FAST):

## Zero avoidable blockers recovery ledger
- Exact failed prerequisite, affected requirement and last confirmed step:
- Current recovery grant, actual access and latest stop state:
- Method, target, condition fingerprint, unchanged failure count, result and evidence:
- Distinct permitted routes, verification of viability, and next action:
- Independent work and eligible queue items:
- External dependency, evidence that viable remedies and independent work are exhausted, trigger for reconsideration:
- Record uncertainty explicitly; a missing record is not proof of exhaustion.


## v14 provider interruption and continuity
Complete the registry/incident fields in `templates/provider-continuity.md` in an authorized durable store. Include opaque profile/provider, limit kind/scope, actual evidence, reset/Retry-After or UNKNOWN, access observation, eligible and excluded routes, ownership fence and dispatch reservation, FAST provenance, transfer authority, exact next action and manual fallback. Never store credentials. Revalidate actual access and current authority before resuming.

## Standing Slack and GitHub use (v16)
- Standing service approval reference (owner instruction); current restrictions and actual access:
- Authorized Slack workspace/channel/thread and GitHub repository/project board:
- Pending or uncertain Slack/GitHub writes (operation IDs and actual outcome evidence):
- Replacement agent's verified access and data-transfer eligibility:

Do not ask for service-use approval again; recover permitted access and continue. Never store secrets or assume a permission denied by the host.

## v17 final delivery goal (FULL only)
- Assigned ticket/queue scope and actual issue + board closure evidence:
- Latest eligible release candidate revision/artifact, included tickets, current authority and observation source/time:
- Actual DEV / TEST / PROD / MASTER refs and deployed production revision/artifact:
- Required production verification evidence and outstanding eligible delivery debt:
- Excluded or deferred changes and reasons; next authorized action:

## v18 cadence and final queue verification
- Cumulative active seconds; last confirmed Slack update active-time offset, message ID, destination, pending post intent/window:
- Last verified increment/commit, verified but unpublished revisions, publication owner, pending Git operation:
- Immutable original authorized ticket keys (repository + issue), current observed issue/board state for each:
- Per-repository latest eligible candidate and actual DEV/TEST/PROD/MASTER refs, deployed revision/artifact, current production checks, target ancestry/inclusion evidence:
- Historical release receipt bound to exact ticket/candidate; verify continued inclusion and no invalidation if PROD is newer:
- Remaining eligible delivery debt and exact next action:

## Continuous delivery evidence (v20)
- Immutable candidate and exact ready ticket set; receipt for each released ticket; current PROD inclusion and functional evidence:
- Actual issue and board states observed separately; remaining reconciliation action:
- Durable lifecycle notification event ID / confirmed receipt / pending intent:

## Execution reliability (v20)
- Actual issue closed (true/false/unknown), actual board CLOSED (true/false/unknown), observation references.
- Last confirmed Git effect; pending reservation/unknown effect; next action after re-observation.
- Slack notification intent/debt and retry evidence.
- Exact authorized combined candidate and batch membership evidence.
- Recovery-required observation, viable remedies and independent work.

## v30 delivery-first checkpoint
- Loaded skill root, metadata version, manifest digest, startup banner shown; policy adoption and conflicting historical instructions resolved:
- Original queue and stage observations; already-closed baseline; newly verified closure target and count (if authorized):
- Delivery feasibility: required capabilities, actual access, exclusions and deferred dependencies:
- One owner for implementation, TEST acceptance, release and closure; no separate QA handoff:
- Last actual delivery advancement and next action; independent eligible tickets:

## Review-first checkpoint (v30)
- Reviewed scope and current workspace/candidate fingerprint; material finding with evidence or no material defect; required checks missing or reusable; smallest intended fix (if any); post-fix review fingerprint; no speculative ticket-content edits:

## v30 execution observations
- Actual loaded instruction paths and manifest verification; exact current scope/board stages and safe priority switch disposition:
- Verified delivery feasibility, active seconds since delivery advance, last reassessment in that interval, concrete next action:
- Exact candidate binding of review, stage-specific check evidence, direct-work decision and missing evidence:

## Safe ticket switch
Record departing repository/ticket, pending Git effects, verified unpublished increments, publication eligibility, durable switch checkpoint, deferred prerequisite and next eligible ticket. Re-observe after each commit/push/checkpoint before claiming the destination.

## v30 closure and integration checkpoint
Record per-ticket unmet criterion, candidate, evidence link, productive next action, actual dependency/disposition, and independently verified closures. Retain raw evidence outside model context. For merges record source/target expected heads, merge base, result, preserved work, resolved hunks, affected checks and new approval/evidence binding; record pending/unknown publication and actual remote readback. Never use a checkpoint as an authority grant.

## v30 publication and evidence fields
Persist exact DEV publication source/target/result heads, current PROD/MASTER refs, both-parents ancestry and merge verification, safe recovery-publication disposition, original criterion IDs, evidence read/cache receipts and continuation offsets, exhausted dependency fingerprint, and independently verified own closure operation receipts. Do not store raw credentials or inflate the checkpoint with full logs.

## v30 completion-quality and continuation checkpoint
Record authorized TEST selector, full paginated inventory/readback and last refresh; current ticket and next eligible ticket. For each closure record FULL/REDUCED/UNKNOWN, actor and operation receipt, exact candidate, issue and board readbacks. Reduced closure additionally records explicit approval link, original/completed/deferred criterion IDs, verified accountable open debt reference and owner; no FULL completion flags. Track pending actual Slack receipts, cached evidence revision/update stamp and bounded output offsets, initial environment/resource ownership and verified cleanup, and any grouped genuine approval requests. After each verified effect re-observe and continue; persist the exact next action before any supported slice yield. A yield is not completion.

## v30 dispatch and completion checkpoint
Record original requirement source/ref and stable criterion IDs; FULL/REDUCED/UNKNOWN closure classification; verified candidate/approval/debt receipts; current queue and release readback; pending/confirmed/denied/stale approval IDs bound to candidate and gate; resource IDs, initial/current state, task ownership and safe restoration. Keep completion evidence fresh and persist unfinished debt before rollover. Never persist a terminal success until the cooperative completion and operational gates pass.

Bind stop evidence, terminal queue/scoped evidence and approval/resource obligations to the same stable assignment ID. For reduced closures preserve verified disposition of every outstanding criterion, open debt reference, owner and exact blocker or scope reason. Record FULL success separately from INCOMPLETE_DELIVERY; do not repeat unchanged reconciliation or claim successful delivery with outstanding debt.

## Testing and workspace cleanup (v30.2.0)
- Developer-selected test scope, unit test results or justified inapplicability, results and candidate revision; mutation score target 75% where applicable, actual score and evidence, or reason not applicable / shortfall.
- Temporary workspace path/type, owning agent and ticket, work preservation/integration evidence, other-use check, cleanup authorization, removal verification or accountable outstanding cleanup debt.

- After each test run: record owned temporary test resources, verified cleanup, retained evidence and any unresolved cleanup debt.

### v30.2.0 additions
- Workflow: DEVELOPMENT / PRODUCTION_STABILIZATION; authorized path, branch, exact SHA, backup/rollback receipt, installed/running SHA, service and integration checks.
- Inactive tickets: actual board stage, parked/deferred disposition, owner or verified prerequisite for reactivation; never count as closed.
- Workspace ledger: assignment ID, canonical path, owning agent/ticket/repository, remote, HEAD, preservation ref, ownership/scope, dirty/ignored data, active-use check, evidence retention, removal receipt and worktree registration readback. Persist verified inventory even when empty.
