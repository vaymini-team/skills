# Execution states

The state describes the task/session, not the success of the last command. A controller must distinguish a terminal session response from terminal task completion.

| State | Meaning / allowed next action |
|---|---|
| INITIALIZING | Establish scope, capability, ownership, ledger and recovery location. Then IMPLEMENTING or RECOVERING. |
| IMPLEMENTING | Execute required changes. VERIFYING, CHECKPOINTING, INTEGRATING or recovery as needed. |
| VERIFYING | Run proportionate checks and full requested review coverage; log findings and continue review, or return to IMPLEMENTING on authorized in-scope fixes. |
| CHECKPOINTING | Save verified state or operation intent. Return to the prior active state or next required step. Never terminal by itself. |
| INTEGRATING | Reconcile changes and test final integrated state; return to IMPLEMENTING/VERIFYING as necessary. |
| DELIVERING | Perform authorized publication/closure/deployment and verify outcomes. |
| RECOVERING | Revalidate ownership, permissions and actual state; reconcile unknown outcomes, resume actionable work. |
| WAITING_APPROVAL | Required approval outstanding, no independent work executable. Independent authorized work may resume when available; the affected action requires valid grant and reconciliation. |
| BLOCKED | Specific external prerequisite absent after viable permitted recovery routes and independent work exhausted. If a remedy or independent action becomes verified actionable, resume; approval gates remain binding. |
| INTERRUPTED | Session/tool/context/quota/connection limit. Task remains incomplete. Authorized recovery only. |
| PAUSED | Explicit stop/pause. No automatic restart. |
| CANCELLED | Explicit cancellation. No automatic restart. |
| COMPLETE | All applicable evidence and authorized delivery verified. No automatic restart; new request or explicit reopening needed. |

The active states may loop in any order justified by work. At each boundary check stop, authority, actual host limits and remaining requirements. An active status with no next action or remaining requirement is invalid; represent initialization as an explicit unfinished requirement. A blocked requirement may coexist with active work elsewhere. A status cannot authorize a tool call. A controller should reject COMPLETE when ledger, delivery or evidence contradicts it.

Use `reason` to distinguish HARD_CONVERSATION_LIMIT, CONTEXT_LIMIT, QUOTA_LIMIT, TOOL_LIMIT, CRASH, CONNECTION_LOST, OWNERSHIP_LOST, MISSING_PREREQUISITE, APPROVAL_REQUIRED, USER_PAUSE, USER_CANCEL or NONE. Do not claim a limit without observable evidence. A successful operation with lost acknowledgment remains UNKNOWN until reconciled.
