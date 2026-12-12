# Production rollout and stabilization

Use only for a separately authorized deployment/operational assignment. FAST remains the speed selection. A source-only promotion is not live release approval. For Agent Notifier, use `C:\Users\mojo\Desktop\workspace\agent-notifier`, the existing production installation. No additional sandbox or competing installation. The previously observed PROD SHA was `f04c2424193b0af9965e192985a3e769f956d0ba`; verify the current exact approved revision rather than blindly installing a historical pin or moving head. Other projects use their own approved permanent location.

| Phase | Required action/evidence |
|---|---|
| Inspect | Identify install ownership, actual source and running version, tasks/services, integrations, dependency versions and persistent data; record baseline. |
| Backup | Preserve existing source, configuration, databases, accounts, profiles, logs and local-only changes; verify recoverability and secure access; no secrets in logs. |
| Stop | Stop only authorized owned processes/tasks and check no competing instances; retain unrelated resources. |
| Update | Install pinned approved PROD source in place; verify exact SHA and preservation/migration plan, no blanket overwrite or destructive reset. |
| Configure/start | Use existing accounts/settings, native services; do not enable unverified autonomous routes, use Docker Desktop or change security controls without authorization. |
| Verify | Read actual running SHA, health and expected dashboard, Slack, GitHub, browser extension, Supervisor and Account Hub connectivity as applicable; non-destructive checks before authorized live use. |
| Use/stabilize | Real day-to-day usage within scope; fix material operational defects only through DEV → TEST → PROD and install approved revision. No broad regression/review campaign unless binding. |
| Finalize | Record installed/running/current PROD SHA and verification, rollback readiness, remaining acceptance debt. Sync MASTER only when required operational acceptance and authorization are established. No silent waiver. |

Keep #120 deferred and #8 parked for the Agent Notifier rollout; do not automatically reactivate them. If existing acceptance is insufficient for MASTER, keep MASTER unchanged and report the gap. On unsafe migration, failed startup or data risk, stop affected action, use the authorized rollback plan or preserve state and continue independent work; no destructive reset. Verify running application behavior, not merely branch alignment. Production mode does not override project policy or grant any live tool access.

v30.4.2: `controller.stabilization.plan_rollout` produces the next checkpoint from host-observed `Rollout` receipts. It requires exact release authorization, current PROD match, canonical approved installation path, verified backup and rollback, safe native startup, persistent data and activation safeguards, exact running SHA and operational acceptance. MASTER synchronization must use the existing release/ancestry/expected-head guard. A failure plans authorized rollback only with verified recoverability; otherwise preserve and recover. Host integration and actual deployment remain separate.
