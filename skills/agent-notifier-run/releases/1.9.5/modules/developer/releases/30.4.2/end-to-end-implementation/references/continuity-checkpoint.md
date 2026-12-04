**v18:** The [operating cadence](operating-cadence.md) requires regular Slack updates and meaningful verified commits. The final FULL gate checks original ticket scope, current production and MASTER, and recognizes verified newer releases. No routine user-chat interruptions.

# Durable task continuity protocol

Use one stable task record in an existing authorized store, separate from tracked source where practical. Confirm successor access; a chat-only record is a manual fallback, not durable automation. Never create a ticket, push or publish solely to save a checkpoint without permission. Store minimal evidence pointers, not secrets, credentials or full private transcripts.

Use `../schemas/checkpoint.schema.json` when a controller is available. At minimum record task ID and original request, acceptance conditions, current scoped permissions and source/revision of authority, stop status, repo/workspace/branch/base/HEAD, dirty state and recoverable changes location, requirement ledger with evidence/revisions, operations, blockers, exact next action, session/owner identity and monotonically increasing checkpoint sequence. Unknown facts stay unknown.

## Write-ahead protocol

1. Before significant mutation or long operation, persist an operation ID, intent, target, preconditions and outcome UNKNOWN. Verify persistence if available. Keep prior valid record on failure. If a controller requires a durable record and it cannot be saved, do not perform the affected operation; continue independent permitted work. Without such a controller, use the best allowed fallback and disclose recovery risk.
2. Execute the operation only with valid authority and ownership. Do not record success based on dispatch alone.
3. Inspect the actual result. Record CONFIRMED_SUCCESS, CONFIRMED_FAILURE or UNKNOWN with evidence; persist ledger, latest revision and exact next action. Preserve unknown operations until reconciled, not overwritten.
4. Continue. For uncommitted work, save actual edits/patch in authorized storage; verify accessibility without publishing secrets. If unavailable, record the limitation, not a claim of recovery.

After a crash or hard chat limit, inspect the latest valid record and real state. Query remote commit/ref/PR/issue or local artifacts before replay. If result is ambiguous, avoid duplicate write and resolve with read-only evidence or required human input. A record may lag actual state. Use sequence/CAS or atomic writes when supported; stale or concurrent records must not overwrite newer state. Never assume old chat or local workspace is accessible.

## Manual new-chat prompt

> Resume the same existing task using end-to-end-implementation v16. Load the original assignment and latest accessible checkpoint below. This is not a new task or permission grant. Verify current authority, pause state, ownership, workspace, branch, revision, dirty changes, remote delivery and outstanding requirements. Reconcile uncertain in-flight operations before replay. Preserve other contributors' work. Do not repeat valid completed work. Execute the first unfinished authorized action immediately and continue through verified completion. Keep recovery state current. If access is missing, do independent permitted work and report only the exact remaining blocker.
>
> Original assignment / checkpoint / evidence: [attach or paste accessible records]

If the old chat is already locked and no checkpoint exists, reconstruct from the original ticket, last visible update and current observable repo/task state; treat claims as leads, not facts. Do not infer ownership from a ticket status table. Ask only for essential missing authority or task identity.

## Cadence and context

Use `../TASK-STATE.md` for a manual template. Default checkpoint interval is 10 active minutes or 10 significant actions, whichever comes first where observable; save before long operations and at safe boundaries. Record durable operation and incident retry counts. Compact only supported context, preserve original scope, decisions, current authority, open operations and evidence references; summarize obsolete logs. Never assume a locked conversation can compact.

For governed tasks persist the policy identity, ticket stage, delivery boundary, candidate/approval and actual refs/deployment evidence with the same task ID and sequence. Revalidate all on recovery before mutations. Old approvals are not current authority. Never restart the ticket or skip lifecycle stages.

Preserve the blocker-remedy history and review coverage/findings ledger with the task journal; resume remaining remedies and unreviewed areas rather than reporting the first finding. Keep routine checkpoints private or in authorized storage, not unsolicited user updates.


**v9 standing authority:** An adopted grant covers all scoped routine steps without a new request. For releases, verified standing authorization may satisfy the exact candidate/target approval gate; mandatory manual approval remains mandatory if required by actual policy. Revalidate grant and evidence on recovery, never fabricate or widen permissions. See `standing-authority.md` (in references/).

## Immediate DEV status on ticket pickup (mandatory)
For every authorized implementation, investigation or fix assignment on a BACKLOG/OPEN ticket, the first lifecycle mutation is to claim/confirm the accountable owner and immediately set the actual ticket's project-board status to DEV. Do this as soon as the agent takes the ticket, before substantive investigation, code edits, tests or implementation. Minimal read-only checks of identity, current status, assignment, ownership and standing authority may precede this operation. No additional routine approval or progress message. Verify the persisted DEV status by re-fetching the same ticket/board item; then continue the task in the same session. A comment, local ledger change, label or issue OPEN state alone is not proof of the project-board DEV status unless it is the configured authoritative mapping. Record the transition and evidence in the durable checkpoint. If the update fails or is uncertain, reconcile the actual state and resolve via permitted methods before starting development; do not create a duplicate item or silently pretend DEV was set. Continue permitted read-only recovery or independent authorized work while resolving it. If already DEV, verify ownership/status and continue without redundant writes. A casual read, backlog triage or read-only review is not pickup and must not mutate status. On TEST/approval/PROD work or recovery, preserve the current verified lifecycle stage unless a genuine defect or invalidated candidate requires the existing authorized return-to-DEV transition. Never reopen CLOSED tickets automatically or reset later stages just because a new agent/session touches them. The status transition does not confer new permissions or relax branch, release, stop or ownership rules.



## v13 startup speed gate
For each standalone interactive session ask **How fast do you want to go?** before undertaking the task only if the user has not already supplied a verified current answer. Managed assignments use the inherited verified selection. FAST activates the full existing workflow; other responses have no defined execution policy and wait. Do not repeat the question inside the active session. Verified automatic rollover of the same active assignment may inherit FAST; standalone manually opened sessions ask only if no verified current answer exists; managed assignments inherit the verified selection. Persist the selection evidence and task/session binding; no selection may expand authority. For controller dispatch use `controller.startup_policy.decide_session` before the existing recovery/lifecycle planner; older APIs remain underlying compatibility helpers, not startup entry points. Host must implement the actual question, user-response capture and trusted rollover verification.


## v14 provider continuity
Use `controller.continuity_policy.decide_continuity` as the current reference entry; the v13 startup API is an underlying compatibility entry. The host supplies verified limit observations and a current authorized route registry, preserves state, fences and reserves a single successor, and checks actual restored access before resuming. See `provider-failover.md`. Automatic same-task failover preserves verified FAST; a manually opened fresh session asks again. The planner does not execute live actions.
