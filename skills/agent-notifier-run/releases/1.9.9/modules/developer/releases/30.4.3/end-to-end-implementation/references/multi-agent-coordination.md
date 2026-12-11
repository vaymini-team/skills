# Ownership and concurrent contributors

A standalone skill cannot create a lock. Use an existing authorized controller's atomic ownership mechanism if available; otherwise coordinate through the established workflow and do not claim exclusivity.

Controller contract: stable task ID; unique session/worker identity; monotonically increasing fencing token (generation); atomic acquisition, renewal and release; lease expiry handled by the controller. The controller chooses lease duration and heartbeat based on actual host behavior. A stale worker must not regain write authority through a delayed heartbeat. Check current generation and pause/cancel state before dispatching each mutation. A successor needs exclusive acquisition plus predecessor termination or effective fencing of its write paths. A lease expiring alone does not prove the old browser cannot still submit a write. If no enforceable fence exists, confirm old worker stopped before automatic replacement; otherwise block concurrent writes and escalate.

Use separate workspaces for explicitly delegated parallel tasks; no extra branches without an explicit owner-approved temporary exception under the global policy; a single integration owner reconciles contributions. Respect existing branch/PR policy and other developers' uncommitted changes. Avoid duplicate tickets and duplicate operations. On integration, inspect current target and reconcile, then verify affected behavior. Delegation is not completion. Do not silently expand ownership from one task to other tickets.

On pause/cancel, revoke controller dispatch authority and prevent new actions; in-flight effects may still land, so reconcile before any later authorized resumption. Never claim cancellation rolled back external changes. Record actual results where permitted.

Apply [developer synchronization](developer-synchronization.md) and the [global policy](../GLOBAL-DEVELOPMENT-POLICY.md).

FAST has no separate QA role or handoff: the ticket owner performs TEST acceptance directly, coordinates integration and retains ownership through verified closure. Existing mandatory independent gates and exclusive write fencing still apply.
