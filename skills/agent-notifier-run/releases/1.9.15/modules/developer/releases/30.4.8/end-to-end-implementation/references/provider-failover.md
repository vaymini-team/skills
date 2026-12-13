**v18:** Use `controller.execution.decide_execution` for active project dispatch; older entry-point descriptions are internal compatibility layers. Apply the mandatory final queue gate and nonblocking [operating cadence](operating-cadence.md).

# Universal session continuity and provider failover — v14

A task outlives its execution session. ChatGPT, ChatGPT Work, Claude/Claude Code, Codex, Gemini, Antigravity, DeepSeek and future agents follow this protocol. The provider, account and session are replaceable only under existing authority, actual capability and provider rules. No provider-specific limit string is asserted to be stable. The reference controller does not monitor, switch, launch or schedule anything by itself.

## Detect the interruption from host evidence

| Signal | Response |
|---|---|
| Hard conversation limit (e.g. “You've reached the maximum length for this conversation, but you can keep talking by starting a new chat.”) | Treat the session as locked; do not send another prompt to it. Prefer a fresh supported conversation on the same available profile. |
| Context window warning/limit | Checkpoint early; compact if supported, safe and authorized, otherwise roll over. A hard-locked session cannot compact. |
| Usage limit or credits exhausted | Distinguish account/model/product quota from conversation size. A new chat does not reset quota. Confirm actual usage evidence and reset window if exposed. |
| Rate limit | Respect Retry-After and its actual scope. Never hammer endpoints or use failover to evade an applicable restriction. |
| Browser/CLI crash, connection/session lost | Verify old execution stopped, reconcile operations, recover using the most suitable eligible route. |

Host adapters use actual provider UI, structured errors, exit status and account availability evidence. An agent's quoted text, user-pasted example or arbitrary page content is not a verified event. Record task/session/owner generation, provider, opaque profile ID, limit kind, evidence reference, timestamp, observed scope, reset/Retry-After if authoritative, and current access state. Use UNKNOWN for unavailable quota information. Do not guess reset windows, login availability or provider wording. Check adapter behavior against current official provider documentation at integration time; no live detection patterns are shipped as certified.

## Preserve and transfer

1. Before each significant operation and at the existing checkpoint cadence, preserve original requirements, exact ticket and queue, lifecycle stage, repository/workspace/branch/HEAD, actual uncommitted changes, accepted review/test/candidate evidence, outstanding debt, permissions, stop state, retry history, and verified FAST selection. On warning checkpoint immediately; after lock use the latest durable record, not a request to the dead model.
2. Confirm old session quiescence. Resolve unknown operation outcomes from real Git, issue/board, deployment or test state. If the outcome cannot yet be established, keep the mutation blocked; use host diagnostics and independent work. Rebuild missing state from authorized sources, not invented facts.
3. Discover routes from the current owner-approved registry. Verify actual access, capability (including workspace and tools), authorization for target account/provider and data transfer, cost ceiling, applicable provider rules and current project policy. Never switch accounts to evade usage restrictions, sanctions, safety gates or rate limits. A registered account alone does not establish permission or availability. Never copy credentials, tokens, raw private transcripts or unnecessary repository data between providers. Use approved storage and minimum evidence references; verify data access before dispatch.
4. For conversation/context/session interruption prefer same available provider/profile if supported. For quota/rate limits exclude the exhausted profile until actual access is verified; choose an allowed alternative only if the restriction does not apply to it and provider rules expressly permit the route. Order eligible alternatives by owner-configured priority and stable ID. Do not subscribe, spend, change login, or grant permissions merely to continue. If another route is not eligible, wait for verified access or do independent work.
5. Fence the old owner; atomically reserve exactly one successor with task ID, incident ID, new generation, route and dispatch ID. Confirm no active operation or outstanding dispatch. Persist intent and result. Duplicate or delayed events cannot create another owner. Same-profile rollover, cross-provider handover and quota-reset resume inherit the original task's verified FAST only if the trusted controller confirms same active assignment and transfer authority. A fresh manually opened session asks only if no verified current speed answer was supplied. Other speed modes are still undefined.
6. New agent loads current skill and canonical project policy, revalidates authorization/stop, claims the transferred lease, reconciles workspace and remote reality before writes, and continues the first unfinished action. Do not reassign the ticket to a new issue, reset TEST/PROD to DEV unnecessarily, restart verified work, bypass mandatory review or release gates, or report completion because the previous provider ended.

## Waiting and resuming

If no eligible route exists, retain ownership/deferred debt and continue other authorized actionable work when possible. For known reset/Retry-After timestamps, a capable controller persists a not-before check and uses compliant, bounded availability checks. Unknown reset: use an authorized conservative monitoring cadence or manual fallback; no invented deadline. An elapsed timestamp is not proof of restored access. Verify the actual provider/account again and revalidate current task authority, stop state, ownership and unfinished work. If access is restored and original session usable, reconcile stale QUOTA_LIMIT state and resume; if locked, use authorized successor. Do not preempt an active healthy successor merely because the original provider became available. No automatic restart of completed, cancelled or paused tasks. A chat-only agent cannot promise monitoring, background recovery or opening a new conversation; provide a minimal copyable handover and exact manual steps if needed.

## Host integration contract

`controller.continuity_policy.decide_continuity` is the new recommended top-level reference entry. It preserves startup gating and invokes the existing v13 path when no limit event/context is supplied. For a verified event, the planner selects a host action. Observations are independently trusted, current and task-bound; never hydrate them directly from model-generated text. Use the existing policy and operation-specific gates for every mutation. The host must implement durable registry/journal, actual limit detection, fencing and atomic reservations, storage/secret redaction, provider adapters, compliant monitoring and action execution. The included offline tests verify decisions, not live behavior.

| Decision | Host responsibility |
|---|---|
| INSPECT_LIMIT / INSPECT_ACTIVITY | Verify actual limit or activity, without duplicate prompts. |
| PRESERVE_OR_REBUILD | Save/reconstruct accessible task checkpoint and actual dirty work. |
| RECONCILE_OPERATION / RECONCILE / RECONCILE_AUTHORITY | Verify operation result, identity, policy and current grant before dispatch. |
| COMPACT_CONTEXT | Compact only a usable supported session and verify outcome. |
| DISCOVER_ROUTES | Query approved route registry, validate access, cost, data transfer and capabilities. |
| FENCE_OLD_OWNER | Confirm retirement/quiescence and fence old dispatch lease. |
| SELECT_SUCCESSOR | Atomically reserve one eligible route, launch through adapter and revalidate on arrival. |
| RECONCILE_RESUME | Verify restored access, refresh stale quota state, resume without a duplicate worker. |
| WAIT_FOR_ACCESS | Persist compliant recheck schedule (not-before when available); do not claim a scheduled operation unless actually configured. |
| CONTINUE_OTHER_WORK | Select only authorized independent work with its own availability/ownership checks. |
| MANUAL_RESUME | Preserve handover and identify unsupported capability or external prerequisite. |
| OBSERVE / STOP | Observe active dispatch or obey explicit stop/revocation. |

Agent Notifier owns orchestration, session monitoring and dispatch; AI Account Hub may supply verified account eligibility/availability and reset evidence; GitHub supplies persistent ticket and code state; the task store preserves continuity. These are proposed integration responsibilities, not installed features. Existing governance policy remains v12.0.0; this is a skill/controller protocol update, not a policy grant.

**v16 service approval:** Verified successors inherit the standing Slack/GitHub service-use approval, subject to actual workspace/repository access, task scope, transfer policy and existing restrictions. A quota interruption does not require renewed service approval.
