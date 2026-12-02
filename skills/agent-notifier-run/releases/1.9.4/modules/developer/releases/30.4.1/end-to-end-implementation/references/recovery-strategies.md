# Recovery strategies and retry boundaries

| Event | Response |
|---|---|
| Command/test failure | Inspect error, diagnose root cause, correct and retest affected behavior. |
| Repeated identical failure | Do not loop; default maximum two retries after first failure under unchanged conditions. New evidence or required policy can justify a different approach. Record attempts. |
| Git conflict | Inspect current state, preserve others' changes; reconcile within policy; retest integrated behavior. No destructive reset. |
| Browser/tool unavailable | Try materially different permitted tool or method; complete independent work. Do not claim unavailable actions ran. |
| Required local/live test inaccessible | Perform meaningful substitutes, label them simulated; report exact remaining live acceptance gap. |
| Context warning | Save checkpoint; compact if supported; planned rollover only if useful and authorized. |
| Hard conversation limit | Do not send to locked chat. Authorized controller may fence predecessor and start one successor; otherwise manual new chat. |
| Crash/lost response | Treat in-flight outcome UNKNOWN; inspect actual effects before retry. |
| Quota/rate limit | Honor restriction and retry-after; checkpoint and suspend if necessary. Only use another provider/account if explicitly authorized and allowed, never to evade a restriction. No claim of background resumption. |
| Missing checkpoint | Reconstruct read-only from task and repository evidence; never guess permission or overwrite changes. |
| Approval required | Do independent work; wait for actual grant before affected action. |
| Explicit stop / lost ownership | Stop affected writes immediately; no automatic resumption on pause or cancellation. |

A retry is a new attempted execution, not a read-only inspection. Never retry an uncertain write before reconciliation, even within the budget. A controller needs its own bounded retry budget across sessions, so rollover cannot reset an endless loop. Default two successor retries per unchanged launch method; after that inspect materially distinct viable recovery routes and independent work. Defer only when none remain.

## Resolve, verify, resume
Treat each recoverable failure as a subtask of the parent assignment. Inspect the exact failure and last confirmed step; investigate the underlying prerequisite; execute an authorized correction or materially different method; verify it and retry the original action. If one route is exhausted, explore other viable authorized routes and finish independent work. Revisit the deferred obstacle when new evidence changes its prerequisites. Do not send a blocker announcement and end while any of these actions remain possible. Record attempted remedies, outcomes, retry counters and the next action internally. The retry budget applies to unchanged attempts, not to distinct evidence-led diagnostic or recovery work. Never bypass safety, approval, spending, access, quota or explicit-stop boundaries. Only report a terminal blocker after the viable permitted remedies and independent work are exhausted.


**v9 standing authority:** An adopted grant covers all scoped routine steps without a new request. For releases, verified standing authorization may satisfy the exact candidate/target approval gate; mandatory manual approval remains mandatory if required by actual policy. Revalidate grant and evidence on recovery, never fabricate or widen permissions. See `standing-authority.md` (in references/).

The v12 [zero avoidable blockers protocol](zero-avoidable-blockers.md) also applies to governance and administrative prerequisites.
