# Existing Microsoft Edge CDP window — v1.9.11

**Mandatory active-run boundary:** [ACTIVE-RUN-MONITORING.md](ACTIVE-RUN-MONITORING.md) takes precedence over operator polling, recovery, diagnostics and cleanup examples while a run is active. For an owner request to start and stop, use the one-step headless launch, return its receipt and end the turn immediately; do not monitor. For explicitly requested active-run monitoring only, read saved log files without commands. See the binding precedence in ACTIVE-RUN-MONITORING.md.

**Native compatibility:** Read [SUPERVISOR-COMPATIBILITY.md](SUPERVISOR-COMPATIBILITY.md) first for TEST/OPERATE. Strict managed schemas, adapter calls and structured result requirements below apply only to strict managed mode. Native compatibility uses installed Supervisor controls and real native receipts; common authority, identity, evidence, recovery and cleanup safeguards still apply. The only workspace exception is the narrow verified installed QA scratch exception described there.

Place new disposable browser diagnostic captures and temporary helper scripts in the fixed temporary workspace from SKILL.md, not in the production installation or permanent browser profiles. Preserve installed profiles, browser windows and enrolled tabs.

Use this reference for TEST or OPERATE with browser-only or hybrid execution, and for browser recovery/cleanup. The preferred method is the existing approved Edge CDP window with the product's installed Playwright integration. It is not a new direct browser automation path. Preserve all established approval, pairing, request reservation, session and Supervisor gates.

## Mandatory preflight and per-message gate
[BROWSER-PREFLIGHT.md](BROWSER-PREFLIGHT.md) is binding in both modes. Require the restored, visible foreground window and exact active tab before work and every message. At startup automatically launch the existing approved closed Edge CDP window or restore it, then recheck once; stop if unsuccessful. During dispatch stop on selection/open failure; full context uses the supported same-assignment rollover only after delivery reconciliation. This does not relax the narrow native recovery prerequisites below.

## Mandatory CDP connection lifecycle — reuse, do not reconnect

Use one long-lived existing product-owned approved CDP transport per actual approved Edge browser instance/Observer and environment. The product's existing connection owner alone attaches or recovers; do not create an operator, Developer, Reviewer, CLI-helper or Codex-owned parallel connection. Keep Developer and Reviewer account, conversation, window/tab/target and assignment identities distinct; never share connections across TEST and PROD. Do not create CDP connections for extension-only routes.

At startup, use the existing owner's verified connection if healthy; only attach through that owner if no usable connection exists. Every preflight, focus/restore, tab switch, readiness check, message, response collection and Reviewer handoff uses the existing owner and healthy transport. Fresh observations do not mean fresh CDP attachment. Do not disconnect, close Edge, restart Observer, or reattach after a successful operation or to obtain a new receipt. Focus, navigation, context rollover and ordinary tab changes alone are not evidence of transport loss. Continue verifying the exact destination and all existing Send gates.

If the owner positively detects transport loss or a changed process/endpoint identity, pause affected dispatch and reconcile pending Sends; use only the existing bounded recovery through the same owner. Serialize recovery so concurrent operations cannot independently attach. A live but unhealthy/unknown connection must be diagnosed through existing supported controls, not replaced speculatively. If Edge requests consent, stop further attach attempts while approval is pending or denied. Preserve the original assignment, browser profile, drafts, pairing and delivery ledger; resume only on explicit approval of the requested connection, verified identity/readiness and reconciled delivery. Do not restart services or create a new ticket to clear consent. A genuine later connection loss may require new approval; never suppress or bypass browser security.

Record redacted connection-owner/instance identity, reuse versus new attach, reason for any reconnect, and consent state in existing local diagnostics. If the installed route cannot provide safe reuse, hold and identify that precise runtime defect; no alternate browser automation or new framework. This is an operator policy, not evidence that the installed product already enforces it. Existing startup launch/restore remains allowed only for a verified closed/obscured window as documented; no new acceptance gate, QA change or service restart is implied.

## 1. Resolve the browser method

Use the current product-native browser route and role-based identifiers in [PRODUCT-SYNC.md](PRODUCT-SYNC.md). Focus/restore is independent of dispatch and Send; use existing verified tab/window IDs, optionally CDP Target ID, before URL matching. Do not require CDP for extension-only operation.

| Method | Plan value | Meaning |
|---|---|---|
| Edge CDP + Playwright (preferred) | `edge-cdp` | Use the installed Playwright CDP route in the existing Edge window; keep the required enrolled extension paired. |
| Extension only | `extension-only` | Use the enrolled supported extension route, no CDP fallback. |
| Extension and CDP together | `extension-and-cdp` | Explicitly use both supported mechanisms through the existing product; never issue two sends for one attempt. |
| Another supported configured route | `other-supported` | Identify the actual driver and route-support evidence before approval. No arbitrary direct browser automation or hidden CDP fallback. |
| Native-only | `none` | No browser developer route. |

Ask only missing decisions, retain supplied answers and discover existing runtime settings rather than asking for a port every time. For hybrid, retain the explicit approved fallback direction and provider scope. CDP is not permission to use Claude, an unapproved account, a paid API or a different provider. If preferred route is unsupported or not ready, hold that route; do not silently change it. For TEST use only the existing isolated Observer (47912), Supervisor (47911), sandbox repo and test Slack. For OPERATE verify the actual approved production instance (main service documented on 47811); do not assume the isolated pilot route works on PROD. If a distinct test browser context is absent, hold TEST instead of using the production context or launching a replacement window automatically.

## 2. Discover the existing window safely (Windows)

Read the installed configuration, saved browser profile, exact pairing, README and NOTIFYCTL before touching the browser. Inspect the Edge remote-debugging listener and owning process locally. The following is a read-only discovery starting point, not a launch command:

```powershell
$edge = @(Get-Process -Name msedge -ErrorAction SilentlyContinue)
$edgeIds = @($edge | Select-Object -ExpandProperty Id)
Get-NetTCPConnection -State Listen -ErrorAction Stop |
  Where-Object { $_.OwningProcess -in $edgeIds } |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

Do not guess 9222 or hardcode a dynamic port. Match actual listener to the approved Edge profile, process tree, start identity and intended window using installed configuration and authorized local observations. Verify **all** listening addresses for the endpoint are loopback only (127.0.0.1 or ::1); reject wildcard, LAN, external, proxy or forwarded debugging listeners. A denied or incomplete process/listener inspection is UNKNOWN, not PASS. Do not print raw command lines or tokens. After confirming the intended loopback address and port, read the local CDP `/json/version` and `/json/list` discovery endpoints with a short timeout, only from the authorized host. Example (replace `$verifiedEndpoint` with the actual checked origin):

```powershell
$version = Invoke-RestMethod -Uri "$verifiedEndpoint/json/version" -TimeoutSec 5
$targets = Invoke-RestMethod -Uri "$verifiedEndpoint/json/list" -TimeoutSec 5
# Inspect locally; do not publish raw WebSocket URLs, titles, URLs or conversation contents.
```

A CDP response does not prove Edge identity, profile, authentication, correct tab, composer readiness or production/test isolation. Independently verify those against the existing enrolled browser connection and recent check-in. Use stable opaque local IDs for browser instance, profile, window, target and exact conversation (map them to actual observations in access-controlled evidence). Check each selected agent's actual signed-in account/session and exact conversation URL locally. Distinct agents must not share a logical session or target. Same Edge window may contain distinct eligible conversations only if the product supports it and account/session ownership and capacity are verified.

Never expose or tunnel the debugging endpoint, relax browser security, modify Edge startup flags, clear cookies, copy credentials, or create an extra window/profile to make a test pass. If existing Edge requests human approval for a supported connection, allow the owner to approve the exact connection; do not bypass it. Use a new disposable tab within the approved window only when the authorized workflow requires it, with verified ownership recorded first.

## 3. Use the installed integration

The pinned [README](https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/f04c2424193b0af9965e192985a3e769f956d0ba/README.md) and [NOTIFYCTL](https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/f04c2424193b0af9965e192985a3e769f956d0ba/NOTIFYCTL.md) document the isolated Playwright route: verify the current remote debugging port in the intended Edge window, set the isolated Observer's `browser_tab_focus.port` via its supported configuration while dispatch is paused, and select the exact paired conversation. Confirm the installed revision supports these operations before using them. The documented example is:

```powershell
node .\notifyctl.js browser select --port 47912 --url "<exact paired URL>" --json
```

Use the actual paired URL locally, never a placeholder or unrelated tab. If the existing owner requests Edge consent, follow the connection lifecycle rule above; only the human operator may approve, and do not retry while pending or denied. Require `selected: true` and `composerReady: true` plus fresh authenticated pairing, account, exact target and correct instance evidence. Check `browser work --port 47912 --json` and the installed Supervisor's actual request evidence to confirm Playwright participated. Do not publish private CLI output. Pause and reconcile in-flight attempts before any authorized port/config change; preserve original settings and restore only if safe. Do not change PROD configuration using test commands. For production, inspect actual installed support; a test-only command is not a production recipe.

Use the Supervisor for dispatch, delivery, ownership, retry and reply capture. No direct Playwright/CDP Send, browser typing, selector improvisation, bypass of reservation, duplicate Send or fabricated completion. Immediately before an actual send verify the current browser, profile, account, exact tab/URL and composer against the reserved destination; check again after the action and correlate the actual receipt. Pause if tab navigation, logout, profile mismatch, stale pairing or ambiguous delivery occurs.

## 4. Binding and fresh receipt (TEST)

Strict managed TEST plans and host bindings use schema 3. Native compatibility uses verified native identity evidence instead of these schema-specific files. In `plan.json` set `browser_method`; in `binding.json` list `browser_connections` for the chosen browser agents. Each connection has exactly: `agent`, `method`, `environment` (TEST), `observer_instance`, `browser_instance`, `profile_id`, `window_id`, `target_id`, `conversation_id`, `extension_id`, `driver`, `cdp`, `evidence`. IDs are stable opaque local identifiers, not tokens or URLs. `driver` is `playwright` for CDP methods, `extension` for extension-only, or actual supported driver for other-supported. `cdp` is null for non-CDP; for CDP supply `endpoint` (numeric loopback origin, no path), `pid` and offset-aware `process_started_at`. Evidence references are required for route support, window, profile, pairing, target, isolation and endpoint (non-CDP: evidence of no CDP use). The host must actually inspect them. The example connection/receipt files are deliberately incomplete, not verified data. `validate_run_plan.py` checks selection against binding, endpoint syntax, route, duplicate targets/conversations and contradictory recorded identities. It does not connect to a browser or inspect the OS.

In strict managed mode before dispatch or resume, and after any disconnection or navigation, capture a fresh `browser-receipt.json` from actual host observations. Include run ID, binding digest, selected agent, offset-aware UTC observation time, current full connection, recovery evidence (null if unchanged), `exact_destination_verified`, `ready_verified`. Check:

```powershell
python browser_policy.py browser-receipt.json --plan plan.json --binding binding.json
```

The receipt validator checks freshness (60 seconds maximum, re-observe immediately before Send), original logical identity, matching route, and explicit recovery evidence for changed physical endpoint, PID, window or target. Keep original and refreshed receipts associated with the real attempt IDs. A fresh receipt is not proof of live activity, nor authority to send. Host must independently verify the complete live roster and target exclusivity; one receipt cannot establish global uniqueness. OPERATE applies the same host identity and freshness rules using its own authorized production scope; this executable reference validator is TEST-only. Do not pass production data through the TEST schema.

### Existing v1.3.1 runs
Schema-2 plans and bindings are not silently upgraded or accepted for new dispatch by this release. Preserve all original plans, checkpoints, evidence and ticket IDs. If a previously authorized run is active, reconcile its actual Supervisor/ledger and continue only the original verified scope under its original compatible controller, or pause and obtain a separately authorized superseding schema-3 plan with explicit slot mapping and no duplicate intake. No automated migration is shipped; never overwrite an old digest or restart a wave to evade this limitation.

## 5. Recover CDP without duplicate sends

The current attached Chromium Agent Run has native clean-conversation recovery for a fresh queued Developer assignment that has never reserved Send. This is the narrow documented same-assignment lineage exception to an unchanged physical conversation: let the product manage its durable preparation, branch/seed and transfer fences. Do not manually open a duplicate tab, branch, seed, clear the composer or submit a prompt. See PRODUCT-SYNC.md. When existing assigned composer is usable, reuse it; do not trigger this fallback.

Use existing recovery mechanisms and the stricter product limits plus RUN-STATE.md operator budgets. Identify last confirmed stage: queued/proven unsent, reservation issued, Send observed, reply captured, or uncertain. Reuse the existing transport to recover the same approved logical browser/profile and exact enrolled conversation; reconnect through its existing owner only after verified transport loss, subject to the consent hold above. Rediscover endpoint and process/target identity; the physical port may change. Keep original intent, request ID, ownership and receipts; record recovery evidence and a fresh receipt. A changed logical profile, browser context, conversation, method or account is a scope change, not automatic recovery. If the browser is gone and no supported authorized reconnect exists, hold affected dispatch; do not spawn a replacement Edge window/profile. Continue independent ready work. No resend unless the product proves the original attempt unsent and allows the exact requeue; if Send may have happened, recover the original marked reply or durably hold the attempt. Do not use generic healing commands to retry uncertain sends.

## 6. CDP-specific cleanup

Before any tab creation record the existing protected inventory; retain paired agent conversations and permanent windows/profiles. Register disposable run-owned targets before creation and capture actual IDs afterwards. After every test/ticket/wave/run, close only exact disposable targets when all related work is reconciled, no other owner uses them and the host proves the target is still in the intended instance. Verify absence in the fresh target inventory. Preserve permanent and reconnected enrolled tabs, browser process, CDP listener and credentials; never close the entire Edge window or use a process kill as routine cleanup. A disconnected endpoint is not proof of deletion. Record failed cleanup or safe isolated diagnostic retention. See CLEANUP.md for the machine-readable browser-tab ledger extension and checkpoint reconciliation. Report actual browser method, per-agent driver use, reconnects, uncertain sends, duplicates and remaining disposable tabs. Keep URLs and session IDs local.
