# Native Windows operations runbook — v1.9.12

**Mandatory active-run boundary:** [ACTIVE-RUN-MONITORING.md](ACTIVE-RUN-MONITORING.md) takes precedence over operator polling, recovery, diagnostics and cleanup examples while a run is active. For an owner request to start and stop, use the one-step headless launch, return its receipt and end the turn immediately; do not monitor. For explicitly requested active-run monitoring only, read saved log files without commands. See the binding precedence in ACTIVE-RUN-MONITORING.md.

**Native compatibility:** Read [SUPERVISOR-COMPATIBILITY.md](SUPERVISOR-COMPATIBILITY.md) first for TEST/OPERATE. Strict managed schemas, adapter calls and structured result requirements below apply only to strict managed mode. Native compatibility uses installed Supervisor controls and real native receipts; common authority, identity, evidence, recovery and cleanup safeguards still apply. The only workspace exception is the narrow verified installed QA scratch exception described there.

## Temporary workspace preflight (all write modes)
Use `C:\Users\mojo\Desktop\workspace\agent-notifier-temp-workspace` exclusively for newly created operator/developer-controlled scratch artifacts; see the narrow native QA exception in SUPERVISOR-COMPATIBILITY.md. Verify canonical identity, ACL and no reparse points along the path before creating a unique run child. Set TEMP/TMP only for supported child processes and direct tool outputs there. Do not change global settings or move existing durable runtime data. Verify the actual worker/worktree destination before starting work; see SKILL.md for cleanup and historical-run exceptions.

Read only the section needed. Current headless references are grounded in PROD `a5b169565e29899584054737272073d71c0d538d` (2026-11-30 synchronized source); newer installed source may differ. Legacy launcher guidance is for fallback only when supported and necessary. These are command starting points, not a blanket executable upgrade script. Verify the current installation and documentation before any write. Run under the existing authorized Windows user. Redact identifiers, credentials, sensitive paths and message contents before exporting reports.

## Preferred headless route

See [PRODUCT-SYNC.md](PRODUCT-SYNC.md) for the current role-ID and exact-tab commands, endpoint and extension build reconciliation, and status versus installed/running evidence. Do not infer installation from Git synchronization.
See [HEADLESS.md](HEADLESS.md) for exact instance-scoped commands. Use `service status` / `service readiness` for routine checks and `service restart` for authorized restarts, including stopped services. Preserve the prior dispatch mode. Do not use legacy task manipulation when the supported restart can perform the operation. Authorized Agent Notifier pulls and source synchronization include automatic installation and runtime verification under [AUTO-INSTALL.md](AUTO-INSTALL.md), subject to the selected instance and explicit no-restart/source-only limits.

## 1. Read-only preflight

```powershell
$root = 'C:\Users\mojo\Desktop\workspace\agent-notifier'
Set-Location -LiteralPath $root -ErrorAction Stop
Get-Location
Get-Command node, git -ErrorAction SilentlyContinue | Select-Object Name, Source
node --version
# Only if this is a Git checkout belonging to the intended repository:
git rev-parse --show-toplevel
git rev-parse HEAD
git branch --show-current
git status --short
# Inspect remote locally, redact credentials if embedded before sharing.
git remote -v
# Read the remote SHA; does not fetch or modify the local tree.
git ls-remote origin refs/heads/agent-notifier-prod
Get-NetTCPConnection -LocalPort 47811 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
Get-ScheduledTask -TaskName 'ClaudeNotify*' -ErrorAction SilentlyContinue |
  Select-Object TaskName, TaskPath, State
```

Check actual task actions locally and match their script paths to the approved installation; old names may still point at `.claude\hooks`. Do not output entire arguments, environment or command lines into chat. Use the listener PID to inspect the actual process and parent/launch evidence. Check that the listener is on intended loopback and not an unrelated or duplicate instance. A missing Git checkout does not mean the folder is empty or disposable. A remote mismatch or worktree belonging to another root blocks source update until reconciled.

## 2. Read-only health checks

The repository documents main port 47811 and watchdog `/api/ping`. Confirm the listener identity first:

```powershell
Invoke-WebRequest -Uri 'http://127.0.0.1:47811/api/ping' -UseBasicParsing -TimeoutSec 10 |
  Select-Object StatusCode
```

Inspect the installed `NOTIFYCTL.md` and CLI source for route/port selection. Documented read operations include `team status --json`, `agent list --json`, `request list --json`, `agent backup-check --json`, `logs --since 1h --limit 30 --json`, and `supervisor status` / `supervisor run-status` for the intended instance. Example: `node .\notifyctl.js team status --json` only after confirming it reads the production installation. Commands can return private message content; keep raw output local. `browser list`, `browser work`, and Supervisor commands default to pilot ports in the referenced revision; use explicit production port only when the installed code confirms that it is supported for the requested operation. A missing production route is NOT permission to substitute a test route.

Inspect dashboard and existing integrations: service heartbeat, worker activity, watchdog, Slack/GitHub auth and event freshness, browser extension pairing/check-ins, Account Hub eligibility, quota/expiry if exposed, exact active request IDs and Supervisor mode/queue. Report UNKNOWN for facts not exposed. A read-only status check must not post a test message, rotate keys, initiate browser Send, create tickets, start agents or run doctor.

## 3. Native service lifecycle

Determine current installation's service launcher and dependencies from local task actions and scripts. The pinned repo documents `ClaudeNotifySettings`, `ClaudeNotifyWorker`, `ClaudeNotifyWatchdog`, and `ClaudeNotifyActivator`; names alone are not authority to start/stop them. The watchdog checks 47811 and can restart the settings service. During an authorized update, pause dispatch and drain/reconcile requests, prevent watchdog restart, stop only verified intended tasks/processes using supported controls, and preserve original enabled/disabled state. Restore them in the documented order after verifying source and configuration. Do not kill every node.exe process or alter unrelated scheduled tasks.

`notifyctl start` is **not** a service launch command: it can heal/retry extension send intents. Do not use it as generic startup or recovery. `notifyctl doctor` runs many selfchecks (and `--mutations` adds mutation suites); do not run it as a routine ping. `install-notify.ps1` can register tasks and modify Windows integration; do not rerun it blindly. `RUN-LOCAL-OFFLINE.ps1`, `StartConnected`, ports 47911/47912, `connected-sandbox`, and the pilot wrapper are documented isolated test routes, not instructions for this production rollout. Never create a pilot as part of a production rollout or copy its credentials/config to production. For explicitly selected TEST mode, consult TEST-MODE.md and use the existing isolated instances only.

## 4. Evidence and operational reporting

Record only necessary, nonsecret evidence: UTC timestamp, installation identity, source branch and SHA, running revision or UNKNOWN, PID/start evidence, health result, task states, integration readiness, exact affected ticket/request identifiers, observed errors, recovery steps and before/after state. Preserve existing durable evidence locations and use the protected per-run evidence child for new operator records as specified in SKILL.md; no broad exports. Use only the authorized Slack channel. Preserve original attempts. For prolonged failures, include last confirmed checkpoint, what has been tried, whether delivery is uncertain, and minimal next action. No automatic retry when proof of non-delivery is missing.

For actual run closeout, follow [LOG-EXPORT.md](LOG-EXPORT.md). Collect available logs from the authorized run, verify the Downloads archive, and include its full path and missing/unreadable sources in the final report. Preserve evidence even on failed or interrupted runs.

## 5. References (repository documentation at reference SHA)
- https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/a5b169565e29899584054737272073d71c0d538d/README.md
- https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/a5b169565e29899584054737272073d71c0d538d/NOTIFYCTL.md
- https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/f04c2424193b0af9965e192985a3e769f956d0ba/install-notify.ps1
- https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/f04c2424193b0af9965e192985a3e769f956d0ba/notify-watchdog.ps1

## Edge CDP and Playwright
For browser-only or hybrid work, consult EDGE-CDP.md before dispatch. The installed README and NOTIFYCTL describe the isolated Edge Playwright pilot. Do not assume its commands or ports support production. Use the existing approved CDP window only; verify actual loopback listeners and exact paired destination, and keep browser runtime identity and sensitive URLs local.
