# Headless operations — v1.9.15

**Mandatory active-run boundary:** [ACTIVE-RUN-MONITORING.md](ACTIVE-RUN-MONITORING.md) takes precedence over operator polling, recovery, diagnostics and cleanup examples while a run is active. For an owner request to start and stop, use the one-step headless launch, return its receipt and end the turn immediately; do not monitor. For explicitly requested active-run monitoring only, read saved log files without commands. See the binding precedence in ACTIVE-RUN-MONITORING.md.


**Fresh TEST start:** Apply [DEPLOYMENT-GATE.md](DEPLOYMENT-GATE.md) before every fresh native controller start, including prepared runs. Hold if required fixes, runtime identity, loaded browser/skill pins or native enforcement are unverified. Resume original pinned attempts without replay.

Use the installed Agent Notifier commands first. The isolated TEST command reference is `154023b6ddc092d5178601d500ba6644d986edc2`; check the intended installation's actual version and current documentation before using commands. This skill is an operator procedure, not a resident installer. Under the skill, authorized pulls/source synchronization of Agent Notifier automatically include installing and restarting/reloading the affected selected runtime as needed, per [AUTO-INSTALL.md](AUTO-INSTALL.md), unless explicitly source-only or no-restart. No new dispatch authority is implied.


## One-command runs

Before launching or resuming a browser-driven run, enforce [BROWSER-PREFLIGHT.md](BROWSER-PREFLIGHT.md). Headless does not mean the browser may be minimized, behind another window or unverified. If the approved Edge CDP window is closed at startup, use its existing supported launcher once and retry readiness; if minimized or obscured, restore it instead. Stop if readiness cannot be verified. If the controller cannot enforce the per-message exact-window/tab gate, hold dispatch rather than bypassing it.

For a prepared isolated TEST installation, default to the following single command per requested launch:

```powershell
node notifyctl.js run launch --instance TEST --tickets 1
node notifyctl.js run launch --instance TEST --tickets 2 --concurrency 2
node notifyctl.js run launch --instance TEST --tickets 4 --concurrency 4
node notifyctl.js run launch --instance TEST --tickets 4 --concurrency 1
node notifyctl.js run launch --instance TEST --tickets 4 --concurrency 2
node notifyctl.js run launch --instance TEST --issue-ids 258,259 --concurrency 2
```

Fresh ticket count and existing issue IDs are mutually exclusive. Use the exact owner-selected count and concurrency; one Developer is the default. The command uses the existing TEST ticket factory and prepared native controller. FAST, QA Gate ON, QA Build & Test OFF, PIT OFF, independent Reviewer at end, parallel when concurrency exceeds one, and no overall cutoff are fixed for this launch route. Prepare/install the approved source and skills, reconcile any pending reset and verify both services, browser readiness and capacity first. No implicit reset, deployment or PROD operation. Edge remains visible for browser execution.

After admission, the launcher reads local durable evidence only and returns when the first exact Developer assignment is confirmed (or an explicit unconfirmed/held result). **End the operator turn immediately on return.** No log monitoring, status checks, further commands, keyboard input, focus changes, cleanup or manual export unless the owner later explicitly asks. Report only the original run/request ID, tickets and launch confirmation; never create a second campaign on an uncertain result. The controller continues autonomously and exports the normal ZIP to Downloads. Retain the same request ID for later authorized reconciliation.

For individual or batch removal, use the existing guarded ticket control through:

```powershell
node notifyctl.js run remove --instance TEST --issue-ids 256
node notifyctl.js run remove --instance TEST --issue-ids 258,259
```

The command verifies local receipts/status; report removed, pending, refused or unconfirmed accurately and inspect claim release. It does not globally pause other tickets, force-settle confirmed Sends or close GitHub issues. Do not bypass the existing recovery/reset safeguards.

Legacy `run start` (including full preparation), `run status`, `run stop`, and `run resume` remain available for explicitly requested distinct operations. Do not use legacy monitoring or status commands as follow-ups to start-and-stop. If the installed approved build does not support `run launch`, hold and report the missing approved deployment rather than substitute an interactive run.

QA OFF still requires passing tests for the exact Developer candidate. Reviewer Mode is an optional scheduling preference. TEST Automatic and At end do not make independent reviews mandatory when the pilot has no independent-review requirement. TEST OFF disables the pilot review gate for the selected run.

The controller pins the official `agent-notifier-test` revision once for the saved run. The native resume guard checks the same active run again immediately before dispatch. The diagnostic ZIP includes the selected tickets? test results, merge SHAs, issue closure, board readback and cleanup evidence.

## FAST operating rules
- Execute the requested operation directly after a brief instance/scope check. Do not repeat resolved questions, perform a full repository review, run `doctor`, launch unrelated tests, or build another controller for routine operations.
- Use the existing installation and credential wrapper. For TEST run from the dedicated Supervisor installation; update its configured Observer to matching source before restart. For PROD use only the installed production directory. Never infer instance identity from a port alone. Use `--instance TEST` or `--instance PROD` for the new owner commands; never substitute another instance on failure.
- Headless means no Agent Notifier dashboard interaction is needed. The selected browser Developer route still needs its existing browser, authenticated session and pairing. Do not switch to native/API developers without authority.
- STATUS is read-only. Only change settings, restart, reset or create tickets when covered by the resolved request. Use the new CLI rather than editing JSON, manually killing processes or constructing API calls. Preserve the original run, credentials, authorization rules and evidence. Older installations: use only verified supported legacy commands; report unsupported features, do not invent them.

The TEST isolation check makes one public read-only exception for vaymini-team/skills. It accepts that exact public repository only after GitHub denies the sandbox credential access to Git?s push endpoint. Other repositories, private production access, and ambiguous permission results still fail verification. Do not add the skills repository to the sandbox allowlist. If the proof fails, keep dispatch paused.

## Restart and readiness (works with services stopped)

For role-based agent commands, exact-tab focus, pairing and extension checks, see [PRODUCT-SYNC.md](PRODUCT-SYNC.md). Use `agent list`, `agent show <id>` and `agent backup-check`, not legacy `brain` examples. `browser focus --developer <role-id>` restores the bound window/tab independently of ticket stage and Send; Playwright `browser select` checks composer readiness separately. Use verified actual role IDs and explicit instance/port.
From the intended installation, run the applicable sequence when restart is authorized (including the scoped automatic post-pull installation). First install the matching source and extension package as described in AUTO-INSTALL.md; restart alone does not copy code:

```powershell
node notifyctl.js service status --instance TEST --json
node notifyctl.js service restart --instance TEST --yes --json
node notifyctl.js service readiness --instance TEST --json
```

For authorized production restart, from PROD instead:

```powershell
node notifyctl.js service status --instance PROD --json
node notifyctl.js service restart --instance PROD --yes --json
node notifyctl.js service readiness --instance PROD --json
```

`service health` is also supported. The restart loads installed source, reconciles its own services and restores saved mode/dispatch pause; it preserves existing work. Verify readiness (exit 1 if unready), rather than assuming a successful process launch. If interrupted, read status for the request ID/phase, resolve the reported blocker, and repeat `service restart` with the same `--request-id UUID`. Do not create a second restart or manually remove its fence. A pending TEST reset must complete before restart. The corresponding dashboard buttons use the same implementation. Do not restart PROD during TEST. A restart is not a reset and does not authorize new dispatch.

## Reset TEST and create tickets
These maintenance commands work without the dashboard, Supervisor or Observer running. Use the existing sandbox credential wrapper, only in the dedicated TEST installation:

```powershell
node notify-test-environment.js status
node notify-test-environment.js reset
node notify-test-environment.js create 2
```

- Reset only for an explicitly authorized fresh TEST run or reset request. It cancels outstanding sandbox issues, archives active cards and preserves recoverable evidence and candidate commits before clearing execution state. It affects the whole isolated TEST environment, not just the current wave. Verify scope and reconcile any conflicting run or work that is not authorized for cancellation. Never reset PROD. Preserve run checkpoints independently; do not overwrite an existing managed assignment or turn reset into proof of its completion.
- Wait for the reset receipt `ready`. It leaves Supervisor mode OFF; restart, if needed, and recheck pairing and readiness before deliberately preparing the next run. Evidence is retained under `test-environment-history/reset-<request-id>/` and `refs/notifier-test-reset/<request-id>/<commit-sha>`; never delete these as ordinary cleanup.
- Create accepts 1–20 (default 1), produces distinct smoke-test issues and verifies their board cards. It does not start a run or add automatic-discovery labels. For authorized automatic-pickup tickets on the current Codex TEST route, apply `agent:codex` and `notifier:ready` immediately after creation or selection, then verify both via direct GitHub issue readback. Follow TEST-MODE.md for existing tickets and final readiness. Do not report ready until verified. Use only the count selected by the owner and permitted by the applicable run plan. For a strict managed wave, the existing validator's allowed sizes and slot/assignment contract still apply; maintenance-only ticket creation is not a strict managed wave. Verify returned exact IDs, task requirements and slot mapping; use the native batch tool only if it satisfies the selected assignment/intake contract. Otherwise retain the existing supported scoped intake path. Never create via both paths for the same slot.
- Save the request ID and intended count before calling. On lost output, read status, reconcile the original batch, then retry `node notify-test-environment.js reset <request-id>` or `node notify-test-environment.js create <original-count> <request-id>` with the same ID. Use a fresh UUID only for a deliberately new reset or batch. Do not recreate an uncertain ticket. Select only verified run-owned IDs and configure the existing discovery/queue path before start; verify the exact open issue, both required labels for the Codex TEST route, board card and queue membership. Preparation-only requests keep dispatch paused, with no assignment or Send; verify the exact card is DEV at developer pickup.

## Run settings and diagnostics
Owner operations below require the matching settings service running. These examples target TEST; use PROD only for explicitly authorized production operations and from its installed directory. Inspect settings first, then change only requested values. The following are examples, not automatic startup steps:

```powershell
node notifyctl.js supervisor qa-gate status --instance TEST --json
node notifyctl.js supervisor qa-gate off --instance TEST --yes --json
node notifyctl.js supervisor parallel-runs status --instance TEST --json
node notifyctl.js supervisor parallel-runs off --instance TEST --yes --json
node notifyctl.js reviewer mode status --instance TEST --json
node notifyctl.js reviewer mode off --instance TEST --yes --json
node notifyctl.js workers status --instance TEST --json
node notifyctl.js workers pause --instance TEST --yes --json
node notifyctl.js workers resume --instance TEST --yes --json
```

QA/parallel also accept `on`; reviewer modes include `automatic` and `at_end`. QA OFF permits verified passing Developer evidence on the exact candidate; missing evidence may still require verification, and failing tests or security controls must not be bypassed. Parallel OFF drains prior claimed work. Worker pause/resume is distinct from Supervisor dispatch pause/resume. Do not impose mandatory independent reviewers or Windows acceptance beyond the actual authorized requirements. Keep the existing verified DEV → TEST → PROD → CLOSED board lifecycle. Work tickets already in TEST before new DEV work when operating an authorized project queue.

On an authorized browser-enabled TEST start or resume, the Supervisor asks the isolated Observer to restore its saved Developer availability after Stop All. It holds restoration if there is unresolved browser work, a changed role, an incomplete stop snapshot, an independent team pause, or saved unrelated automation. A service-only restart preserves the pause. Verify actual Developer availability before relying on dispatch.

Download the same redacted dashboard ZIP to a new file in the protected run-evidence child of the fixed temporary workspace, using its actual path:

```powershell
node notifyctl.js supervisor diagnostics --instance TEST --out run.zip --json
```

Run the example from the verified installation and replace `run.zip` with an absolute path to that evidence child (do not store new scratch in the installation). The ZIP includes run summary, timeline, Supervisor and browser events. Use it and the existing activity logs to identify the last confirmed stage, elapsed time and real blocker. Do not request repeated exports when one sufficient snapshot exists. The native diagnostic ZIP alone is not sufficient for end-of-run log delivery unless its contents are verified to cover every required available log source. Preserve it as one member of the final archive. Follow [LOG-EXPORT.md](LOG-EXPORT.md) for collection, pre-cleanup preservation and verified delivery to Downloads on every terminal outcome. Prefer existing supported exports; if unavailable, collect the verified on-disk log files without restarting services. With detached runs, the native controller owns automatic export. The operator verifies terminal evidence and archive delivery only after the run ends; do not poll or manually export during the run.

If the process paused after an authenticated Developer acknowledgement and before the first work prompt, let the Supervisor resume the exact saved assignment on an authorized resume. Verify its existing dispatch, Developer, conversation and checkpoint. Keep uncertain Sends held and recover the original reply when there is a confirmed Send.

For a single held TEST assignment with a proven-unsent attempt, pause dispatch through the existing supported Supervisor control, verify the exact ticket/dispatch and use:

```powershell
node notifyctl.js supervisor reset-retry GH-12 GH-12:implement:2:1 --instance TEST --yes --json
```

Replace sample identifiers with the real ones. This is not a full reset; it queues native reconciliation. Confirm the outcome before resuming. Confirmed Send requires original reply recovery, not blind resend. Keep uncertain effects held. In strict mode also update the retained strict records from real evidence, with existing distinct-receipt and pin rules.

## Other dashboard operations
Use the installed NOTIFYCTL.md dashboard-to-CLI map for team/worker, GitHub repo/branch/board and authorized grants, Reviewer, Slack/Telegram, provider/adapter, workspace, conversation, settings/approval, Observer, screenshots, evidence, Mission Control and Test Center operations. Do not load the whole map unless needed. Owner commands use `--instance TEST|PROD --json`, `--data-file` for JSON inputs, `--yes` for mutations and, except documented repeatable toggles/exact recovery, a unique `--request-id UUID`. Preserve same UUID on retry; a held uncertain result requires reconciliation. Use private input/output files under the verified protected workspace, never print tokens or keys. Existing consent, pairing and authorization still apply. Do not make unrelated config changes while carrying out an operational request.

References at a5b169565e29899584054737272073d71c0d538d:
- https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/a5b169565e29899584054737272073d71c0d538d/README.md#headless-setup-and-run-control
- https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/a5b169565e29899584054737272073d71c0d538d/NOTIFYCTL.md#dashboard-and-headless-operations
- https://github.com/vaymini-team/VayMini-Agent-Notifier/blob/a5b169565e29899584054737272073d71c0d538d/docs/test-environment.md

These commands were checked against repository source/documentation. The skill is guidance, not a new service adapter. No live Windows or service verification is claimed.
 
### Preparation-only checkout verification

Apply the isolated sandbox-dev synchronization check in TEST-MODE.md before the timed run. Verify the exact selected issue, board card, effective policies and ready browser roster. Keep dispatch paused. On explicit authorization to start, use the installed controller's prepared strategy for that exact selection when supported. Retained in-flight work uses its original checkpoint and recovery controls.


## Established native TEST recovery

use the existing connected TEST Supervisor and Observer, not a fresh offline installation. Before any service recovery, while dispatch is durably paused or before launch, discover the existing installations from the authorized application checkout with `node .\notifyctl.js service discover --instance TEST` (or the standalone read-only discovery module if the normal CLI is unavailable). The discovery result is unverified inventory only; it does not authorize execution or replace the native identity and isolation gates.

The established local credential wrapper is `122-test-role.cjs`; the previously used relative location is `20261128-native-two-more\122-test-role.cjs` under the authorized TEST workspace. Verify the existing wrapper's canonical location, owner, contents, supported commands and sandbox-only binding using local evidence. Previously recorded wrapper source supports `start` and `serve` for `supervisor` and `observer`, plus `verify-workspace supervisor`. Reverify this locally before use. The established sibling directories are `supervisor` and `observer` under the wrapper directory. With durable dispatch pause and no active controller, verify the exact installed revision on both roles and invoke the existing wrapper with `NOTIFY_TEST_EXISTING_RECOVERY=1` scoped to the invocation. For a native restart journal, recover through `node <verified-launcher> start supervisor` first; otherwise use `start supervisor` and `start observer` only for roles verified offline. An already healthy matching service is not restarted. The new native recovery guard checks topology, run/reset fences, source, identity, process ownership and fresh Supervisor credential isolation. Never bypass a rejected guard. Use `verify-workspace supervisor` and the current approved board verification, not a stale embedded skill. Use the existing local credential mechanism without reading secrets into the model, printing them, copying them between roles or storing them in distributed skills. Verify isolation with the original credential, perform the native scoped restart/recovery, and verify both service identities (47911 and 47912), installed source, extension activation, pairing and existing run fence. A missing or ambiguous launcher, missing isolation proof, incompatible source or unverified browser connection is a hold, not permission to install another service or bypass the checks. Preserve original pins, credentials, pairings, queued work, cancellation and confirmed-Send evidence. After the headless launch receipt, end the turn unless the owner explicitly requests log-only monitoring.


## Finalize a removed TEST batch

For an authorized Agent Notifier DEV maintenance and TEST retest, obtain the latest intended DEV revision, reconcile the required-fix inventory and exact-revision verification evidence, and promote/install that verified revision through the isolated TEST deployment gate. Retrieve and activate matching approved skill packages automatically. Preserve existing active assignment pins. Do not default to production source for this DEV retest, touch live PROD, or change master.

Before dispatch, verify the running Supervisor, Observer, browser extension and isolated scope. Admit exactly two selected tickets with concurrent execution only when explicitly authorized; one Developer and one independent Reviewer per ticket, QA Gate ON, QA Build & Test OFF, PIT OFF for this selected retest profile. Preserve all applicable safety and acceptance checks. Do not add an overall run deadline when the owner selects no overall cutoff. Preserve explicit owner stops, finite operation-specific recovery windows, exact ownership, scope and durable delivery evidence. A delayed operation is not proof of failure or an unsent request. Do not extend safety-critical Send permissions just to tolerate a slow host.

Before starting a new pair, if the saved unlimited TEST monitor run is durably paused and all its selected tickets have been individually Removed with settled delivery evidence, use the new exact-ID `node .\
otifyctl.js run finalize --instance TEST --run-id <saved-run-uuid>` operation on the verified updated TEST Supervisor. It does not resume, dispatch, release claims, close issues, delete candidate/QA evidence, or remove either Stop fence. It checks fresh native status, journal and Observer delivery evidence in the worker and settles the old run with `allClosed:false`, or leaves it paused on refusal. Wait for that terminal result and automatic diagnostics before admitting the next pair; do not edit controller or journal files, force-clear the fence or resume removed tickets. For a paused record that is not proven settled, keep it paused and reconcile through the supported controls.

Immediately after accepted start/resume, observe existing physical log files only. No operator status or health polling, shell-based tails, tests, browser commands, restarts or edits while active. The native controller and assigned workers continue normally. Use existing automatic terminal log export to the owner's Downloads directory; verify the unique ZIP, completeness and omissions before closeout. Resume maintenance only after verified terminal or durable pause evidence, except explicit owner Stop or urgent safety intervention.

### Automatic prepared TEST campaigns
Use the installed `run auto --instance TEST --issue-ids <ids> --concurrency <count> --request-id <uuid>` or **Prepare, Recover & Run TEST** only for the exact owner-selected existing tickets. Verify deployed builds, approved skill pins and native readiness first. This operation uses the existing controller, preserves the saved ID during recovery and settles an eligible stopped predecessor from exact Remove or reset archive evidence. Never reset or restore archived journals to advance admission. If the launcher returns a hold, preserve its request and evidence. End the operator turn when the launcher returns; the controller owns all remaining work and the terminal Downloads ZIP.

Before automatic TEST admission, require verified rotation of exposed credentials. Record only field names and sanitized receipts. A failed preparation may be recovered under a new request ID only when the native controller proves the original run is terminal and no native ticket work, Observer request, claim or QA lease remains. Keep the original run and ZIP. Allow a fenced Windows service to finish graceful shutdown before retrying maintenance.

Prepared TEST admission requires a durable journal from the exact restarted Supervisor while dispatch is paused. The controller checks this before browser readiness, then fills up to the saved concurrency as eligible workers become ready. Use the native proof and keep an original failed request terminal. Launch only after secure rotation of exposed credentials is verified.

## Linux verification handoff

Use the exact published Developer and Run packages for new assignments; retrieve them through the existing approved commit-pinned skill mechanism, verify the archive and manifest SHA-256 and the assignment contract, and preserve all existing assignment pins. No manual download workflow or new installation is required on the native host. Apply the approved module only at a supported settled boundary.

For an authorized Linux source-development handoff, use the existing application README and NOTIFYCTL offline headless procedures to verify real Supervisor and scripted worker processes, local Git integration, Reviewer utilization, recovery, and QA configurations. Distinguish these from live Windows browser/provider actions, real GitHub closure, and matrix configuration validation. The existing offline multi-review policy requires its full independent review identities and provider-family floor; smaller pools use only a separately supported adopted policy. Never weaken gates or replay an uncertain dispatch. Preserve original receipts, claims and worktrees until authorized settlement.

Before a native TEST launch, reconcile the exact verified revision and required fixes, both existing isolated services, loaded extension, browser route and adopted skill pins. Reuse completed exact-revision Linux checks; run only outstanding native verification required by the current project and deployment gate. Keep existing credentials, pairings, original campaign and evidence, and keep Agent Notifier PROD untouched. Use the supported headless launch/resume mechanism; if asked to launch and exit, return immediately after the durable receipt. If explicitly asked to monitor, use physical logs only. No extra commands, focus operations, tests or cleanup after launch unless a scoped owner-authorized recovery or Stop is required.
