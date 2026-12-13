# Agent Notifier Run Skill v1.9.15
**Release provenance:** v1.8.5 combines the v1.8.4 Native and Strict distributions into one package. Native compatibility is the normal path for the existing Supervisor; strict managed remains available when supported or required. Existing checkpoints and developer pins are not downgraded or rewritten.

**Native compatibility:** Read [SUPERVISOR-COMPATIBILITY.md](SUPERVISOR-COMPATIBILITY.md) first for TEST/OPERATE. Strict managed schemas, adapter calls and structured result requirements below apply only to strict managed mode. Native compatibility uses installed Supervisor controls and real native receipts; common authority, identity, evidence, recovery and cleanup safeguards still apply. The only workspace exception is the narrow verified installed QA scratch exception described there.

## v1.9.14 — one-step headless launch and removal

Default to `run launch --instance TEST --tickets N --concurrency M` for an already prepared TEST installation (or exact `--issue-ids`). The native controller continues independently; the operator exits immediately after the first durable assignment receipt. Do not monitor or interact with the browser after launch. `run remove --instance TEST --issue-ids N[,N]` uses the guarded individual queue action without forced cancellation or GitHub closure. See [HEADLESS.md](HEADLESS.md) and [ACTIVE-RUN-MONITORING.md](ACTIVE-RUN-MONITORING.md). Existing Developer module pin and historical releases are unchanged.

## Fixed Windows directories
Production: `C:\Users\mojo\Desktop\workspace\agent-notifier`. All newly created operator/developer-controlled temporary artifacts and workspaces: `C:\Users\mojo\Desktop\workspace\agent-notifier-temp-workspace`. See the fixed workspace policy in SKILL.md. Never delete the root or retained evidence. Old checkpoints are not silently migrated.

A unified operating and developer skill for the existing native Windows Agent Notifier production installation, with a separate TEST operating mode using existing isolated services. End-to-End Implementation is bundled as a replaceable module; Ticket Creation remains separate. Install only the outer `agent-notifier-run` skill for this workflow; do not separately register its nested module. It contains instructions and a source-grounded runbook, not a service installer, executable Supervisor or monitoring daemon.

## v1.9.2 — browser preflight and exact dispatch

Mandatory startup foreground readiness with one automatic launch/restore and readiness retry for the existing approved Edge CDP window, explicit window/tab IDs before every browser message, hard stop on failed selection, and safe same-assignment new-tab context rollover. See [BROWSER-PREFLIGHT.md](BROWSER-PREFLIGHT.md). This is a skill policy update, not a runtime implementation or proof of live Windows acceptance. The bundled Developer pin is unchanged.

## v1.9.1 ? scoped TEST lifecycle

The TEST controller pins the approved TEST revision, retains explicit issues, reconciles transient local TEST service failures, and archives exact ticket and cleanup evidence. The Developer module and existing PROD workflow are unchanged.

## v1.9.0 ? dashboard and one-command controller

The Run controller and its local command share a single isolated TEST lifecycle. See [HEADLESS.md](HEADLESS.md) for configuration, Stop, Resume, timing, and diagnostic ZIPs. The existing production attestation gate currently holds PROD dispatch.

## v1.8.9 ? TEST startup, recovery and closure

Agent Notifier source at `d395274c8fdf9a85d143b3967fd1ace1ad44ab73` restores saved Developer availability at an authorized TEST start or resume when the Observer has no unresolved work or unrelated automation to restore. A service-only restart preserves an owner pause. The selected Developer?s paired Edge window is verified in the Windows foreground before source preflight. A pause after a verified acknowledgement and before the first work prompt can resume the same assignment. An exact GitHub issue-closure receipt immediately schedules TEST board closure verification. The bundled Developer pin is unchanged.

## v1.8.8 ? public skills isolation

The TEST isolation check makes one public read-only exception for vaymini-team/skills. It accepts that exact public repository only after GitHub denies the sandbox credential access to Git?s push endpoint. Other repositories, private production access, and ambiguous permission results still fail verification. Do not add the skills repository to the sandbox allowlist. If the proof fails, keep dispatch paused.

## v1.8.7 — synchronized with current Agent Notifier
All three official source branches were verified at `a5b169565e29899584054737272073d71c0d538d` on 2026-11-30. [PRODUCT-SYNC.md](PRODUCT-SYNC.md) documents the current role-ID management commands, legacy-record compatibility, automatic obsolete-pair reconciliation, instance-bound extension updates, exact tab/window focus and rebind, protected clean-conversation recovery, and icon-only notification floater. The automatic pull/install/verify rule remains mandatory for authorized operational pulls. Use this single outer package; no new approval gates, source changes, or replacement installations. Existing bundled developer modules, schemas and validators are unchanged.

## v1.8.6 — automatic installation after pull
Pulling Agent Notifier source under the Run skill now includes automatic installation, scoped restart, extension reload/content-script refresh and independent runtime verification. See [AUTO-INSTALL.md](AUTO-INSTALL.md). TEST stays isolated; explicit source-only/no-restart, STATUS and developer scratch work are excluded. No new run or reset is implied. Existing bundled developer modules and strict checkpoint formats are unchanged.

## v1.8.5 — unified distribution and TEST eligibility
Install this single package in place of either previous edition; disable both old copies. The strict board-verification helper is retained. The TEST readiness procedure now explicitly requires `agent:codex` and `notifier:ready` for authorized automatic-pickup tickets on the current Codex route. Missing labels are applied and verified before preparation is declared ready. Preparation-only requests leave dispatch paused. See TEST-MODE.md.

## v1.8.4 — headless operations update
Updated from v1.8.2 (native edition) for Agent Notifier #128 at `06ce058467ae100c4d01a0f4b341e24e635493c6`. Read [HEADLESS.md](HEADLESS.md) for TEST/PROD restart, readiness, TEST reset/create, QA/parallel/Reviewer controls, recovery, diagnostics and remaining owner commands. The original native compatibility and strict managed options remain intact. Bundled developer releases and all executable validators are unchanged. The former editions are superseded by the single v1.8.5 package. This update changes guidance only, not live service code or deployment.

## Install
Remove or disable the old `agent-notifier-operations` skill to avoid duplicate activation. Preserve existing run checkpoints, bindings and evidence. Strict managed TEST plans and bindings use schema 3; strict checkpoints use schema 2 with immutable assignment records; native compatibility uses existing native records; cleanup retains its existing schema. Do not overwrite or silently upgrade a schema-2 plan. See EDGE-CDP.md for existing-run migration limits. Copy the `agent-notifier-run` folder into your agent's supported skills directory. For browser agents, supply `SKILL.md` and load the relevant references on demand, including PRODUCT-SYNC.md for current product operations and AUTO-INSTALL.md for updates. TEST requires STARTUP.md, TEST-MODE.md, SUPERVISOR-COMPATIBILITY.md and CLEANUP.md; use RUN-STATE.md for common recovery rules and strict managed checkpoints; browser routes additionally require EDGE-CDP.md; do not dump every reference into every turn. Do not place this package over the production application. The agent must have its own authorized Windows execution capability to perform local actions; a GitHub/Slack connection alone is insufficient.

## Startup and TEST mode
Read STARTUP.md for the conditional questionnaire and TEST-MODE.md for the fixed test environment and ticket lifecycle. `test-profile.json` pins the repository and channel name. Verify the actual channel ID and test instance before writes; do not invent missing IDs. `python -m unittest -v test_run_plan.py` checks the local plan validator. It performs no external actions.

Read CLEANUP.md for mandatory cleanup checkpoints and the separate historical workspace audit mode. `python -m unittest -v` runs all validator and run-state regression suites. `python validate_cleanup.py <record.json> --ledger <resource-ledger.json>` checks a declared cleanup record against the separate resource ledger; it does not delete anything or independently verify the host.

## Edge CDP
The preferred browser route is the existing approved Microsoft Edge CDP window with the installed Playwright integration. Read EDGE-CDP.md for discovery, exact target verification, recovery, isolation and tab cleanup. Browser-only and hybrid TEST require an explicit browser method and per-agent binding. `python browser_policy.py <live-receipt.json> --plan <plan.json> --binding <binding.json>` checks fresh declared observations; it makes no network calls. OPERATE uses the same host identity gates, with production-specific scope, not the TEST validator.

## Example requests
- `Use Agent Notifier Run. TEST, FAST, browser-only, existing Edge CDP, 2/4/6/8/10-ticket waves, create fresh disposable tickets, end-to-end.`
- `Use Agent Notifier Run. CLEANUP: audit historical agent workspaces; report safe candidates and unpublished work. Do not delete anything.`
- `Use Agent Notifier Run. STATUS: inspect our existing production installation and report what is actually running. Do not change anything.`
- `Use Agent Notifier Run. UPDATE: install the exact owner-approved PROD revision into the existing production folder, preserve data, verify startup and report. Keep unverified dispatch disabled.`
- `Use Agent Notifier Run. OPERATE: run the existing product for the already-authorized project queue. Monitor actual requests, recover proven failures, and leave #120 and #8 inactive.`
- `Use Agent Notifier Run. RECOVER: the existing service is not responding. Diagnose it, safely recover if authorized, and verify the result.`

The default is efficient FAST operation. Explicit operation scope governs actions; status remains read-only. Do not start unauthorized work or new automation. No competing production installation, Docker Desktop or new paid usage. TEST reuses the existing isolated test installation; do not provision another copy automatically.

## Package checks and limits
This package includes dependency-free strict TEST plan and cleanup validators, a resumable local checkpoint model, and focused regression tests. See RUN-STATE.md for commands and schemas. Schema 1 records from older versions must be reconstructed from original verified evidence; do not mechanically promote old Boolean flags into evidence. Validation checks declared inputs only; the host must independently verify live identity, isolation and authorization. Source references were inspected in GitHub at the pinned release. No live Windows processes, installed configuration, credentials, task actions, service endpoints, deployment, or agent compliance were verified. No repository changes were made. The native commands are conditional on local verification, and no executable control loop is included; continuous monitoring requires an actual authorized running host/service.

## Replaceable bundled developer
See DEVELOPER-MODULE.md and ASSIGNMENT-CONTRACT.md. The packaged default for new assignments is End-to-End Implementation v30.4.8, subject to independent approval of the exact digest. Prior releases v30.4.6, v30.4.5, v30.4.3, v30.4.2, v30.4.1 and v30.4.0 remain unchanged for pinned assignments and authorized rollback. Strict managed mode requires owner adoption of its exact digest. Native compatibility does not claim the selected module was executed unless independently verified. Install future compatible releases into the versioned module store and activate explicitly; no separate skill registration or Run rebuild. Existing assignments keep their immutable pins. The adapter validates declarations and does not itself dispatch.

## Prior v1.5.0 validation
136 Python tests passed (116 prior plus 20 new). Independent developer package selection, simulated compatible future upgrade, pinned TEST assignment, exact active wave slot, route and channel binding, and result validation covered by local fixtures. No live Windows/Edge/GitHub/Slack/Supervisor changes.

## Prior v1.7.0 unified package verification
159 Run/module Python tests and 833 bundled developer Python tests passed (992 total). 13 new tests cover actual candidate startup with a changed implementation hash, approved ZIP installation, unsafe archives, no overwrite, incompatible controller behavior, pin replacement, duplicate IDs, missing pins, legacy schema and unsupported speeds. The bundled developer package remains byte-identical to v30.4.0. See DEVELOPER-MODULE.md for UPDATE DEVELOPER, DEVELOPER STATUS and ROLLBACK DEVELOPER. No Windows/CDP, live Supervisor dispatch, external writes or actual production operations were exercised. The future release fixture is a modified local version of the existing developer controller, not a separately published future release. Compatibility smoke is limited to the tested wire/startup/result interface, not proof of all future module behavior. Host approval and restricted execution remain mandatory.

## v1.8.0 validation
172 Run tests (13 new), 833 selected developer tests, 17 Ticket Creation tests passed locally. Rollback from a missing or tampered current module, rejected invalid selection/target, and replacement SHA-bound stage receipts with preserved evidence are covered. Original developer v30.4.0 remains unchanged. The selected developer v30.4.1 and its standalone ZIP are identical. No live Windows/Supervisor, project board, Slack or repository policy changes were made.

## v1.8.1 validation
183 Run tests passed (172 previous + 11 new). Same-SHA test retries preserve superseded receipts, accept fresh verified references and cleanup checkpoints, reject stale evidence and wrong SHA, and retain the existing immutable assignment and settled-wave rules. The unchanged developer modules v30.4.1 and v30.4.0 are retained byte-for-byte. Ticket Creation v1.3.2 is unaffected. Tests exercise local reference fixtures, not live Windows, Edge, Supervisor, GitHub, Slack or production. Older Run versions cannot write the new same-SHA retry history extension; see RUN-STATE.md.

## Original v1.8.2 validation
183 Run tests and 841 selected developer tests passed locally. Selected developer v30.4.2 accepts verified FAST supplied directly for the current task/session; v30.4.1 and v30.4.0 remain immutable for existing pins and rollback. No Run controller or contract changes. Windows and live Supervisor integration remain unverified.

## v1.8.3 validation
187 Run tests passed (183 previous + 4 regression tests). Test receipt uniqueness now covers all archived rework and retry attempts, including A → B → A and whitespace-only reference changes. Developer releases and selection remain unchanged. Live Windows, Edge, Supervisor, GitHub and Slack execution remain unverified.

## Reissued v1.8.2 compatibility validation
Native Supervisor compatibility is an explicit operating path; strict managed contracts and executable validators remain unchanged. The narrow installed QA scratch exception requires verified isolation and authority. All 187 existing Run tests passed locally. The three bundled developer releases and selection are unchanged; developer suites were not rerun. No live Windows/Supervisor, browser, GitHub or Slack test was performed. This is a documentation/policy update, not an executable live adapter.

## v1.8.7 validation
All 187 outer Run tests passed after the guidance update. All bundled developer modules, selected release and Python validators are byte-identical to v1.8.6. The current remote branch heads and referenced source documentation were checked; no live Windows installation, Edge extension, actual Agent Run or production deployment was tested. This is an operator skill, not a background Git hook.

## v1.9.5 — mandatory end-of-run log delivery

Every actual run must preserve all available run logs, collect the native diagnostics and publish a verified timestamped ZIP in the owner's Downloads folder, even when the run fails or stops. See [LOG-EXPORT.md](LOG-EXPORT.md). This is operator guidance only; no changes to Agent Notifier runtime, developer module, executable validators or live installations. All 187 existing outer Run tests passed after the update; live Windows log collection and Downloads delivery were not exercised.

## v1.9.4 — reuse the approved CDP connection

Mandatory connection reuse across startup, readiness, tab changes and Developer/Reviewer work. Genuine connection loss uses the existing bounded recovery; pending or denied Edge consent holds the operation without repeated attachment. No product code change or live verification is included. Developer v30.4.2 remains selected; v30.4.3 is retained without activation. Existing pins remain unchanged. Previous test counts are historical.

## v1.9.7 — Developer GitHub authentication

Requires current native Supervisor authentication evidence for the exact Developer and checkout before GitHub work is assigned or sent. Existing managed release selections and assignment pins stay intact.

## Candidate recovery correction

Retain existing assignment pins. Do not activate until independently approved and native Windows checks pass. Native Windows Connected Sandbox intentionally denies `.git` and network access to the isolated Developer. Verify GitHub authentication through the existing trusted publisher; do not interpret an unauthorized sandbox probe as a failed publisher receipt. Verify permitted source access separately and preserve isolation.

## v1.9.8 — Mandatory TEST deployment gate
Reconcile required fixes, approved TEST SHA, actual services, loaded extensions and skill pins before every fresh TEST dispatch. The evidence validator is not a native Supervisor integration or live attestation.

Local verification: 201 Run Python tests passed, including 13 focused gate tests (with additional subcases); 20/20 targeted deployment-gate mutations killed (100%). The bundled Developer 30.4.6 passed 842 tests. No Windows, browser, live service or native dispatch verification was performed. The gate checks protected host observations and live Git when invoked; the existing product preflight must independently enforce it.

## v1.9.14 — Active-run log-only monitoring
Operator commands cease immediately after native launch/resume acceptance. See [ACTIVE-RUN-MONITORING.md](ACTIVE-RUN-MONITORING.md). Native workers and automatic export continue normally. Developer 30.4.8 is bundled; older assignments retain their exact pins. Prior test results are historical.

### Automatic prepared TEST campaigns
Use the installed `run auto --instance TEST --issue-ids <ids> --concurrency <count> --request-id <uuid>` or **Prepare, Recover & Run TEST** only for the exact owner-selected existing tickets. Verify deployed builds, approved skill pins and native readiness first. This operation uses the existing controller, preserves the saved ID during recovery and settles an eligible stopped predecessor from exact Remove or reset archive evidence. Never reset or restore archived journals to advance admission. If the launcher returns a hold, preserve its request and evidence. End the operator turn when the launcher returns; the controller owns all remaining work and the terminal Downloads ZIP.

Before automatic TEST admission, require verified rotation of exposed credentials. Record only field names and sanitized receipts. A failed preparation may be recovered under a new request ID only when the native controller proves the original run is terminal and no native ticket work, Observer request, claim or QA lease remains. Keep the original run and ZIP. Allow a fenced Windows service to finish graceful shutdown before retrying maintenance.

Prepared TEST admission requires a durable journal from the exact restarted Supervisor while dispatch is paused. The controller checks this before browser readiness, then fills up to the saved concurrency as eligible workers become ready. Use the native proof and keep an original failed request terminal. Launch only after secure rotation of exposed credentials is verified.


## v1.9.15 — verified Linux handoff and Developer module

Use the exact published Developer and Run packages for new assignments; retrieve them through the existing approved commit-pinned skill mechanism, verify the archive and manifest SHA-256 and the assignment contract, and preserve all existing assignment pins. No manual download workflow or new installation is required on the native host. Apply the approved module only at a supported settled boundary.

For an authorized Linux source-development handoff, use the existing application README and NOTIFYCTL offline headless procedures to verify real Supervisor and scripted worker processes, local Git integration, Reviewer utilization, recovery, and QA configurations. Distinguish these from live Windows browser/provider actions, real GitHub closure, and matrix configuration validation. The existing offline multi-review policy requires its full independent review identities and provider-family floor; smaller pools use only a separately supported adopted policy. Never weaken gates or replay an uncertain dispatch. Preserve original receipts, claims and worktrees until authorized settlement.

Before a native TEST launch, reconcile the exact verified revision and required fixes, both existing isolated services, loaded extension, browser route and adopted skill pins. Reuse completed exact-revision Linux checks; run only outstanding native verification required by the current project and deployment gate. Keep existing credentials, pairings, original campaign and evidence, and keep Agent Notifier PROD untouched. Use the supported headless launch/resume mechanism; if asked to launch and exit, return immediately after the durable receipt. If explicitly asked to monitor, use physical logs only. No extra commands, focus operations, tests or cleanup after launch unless a scoped owner-authorized recovery or Stop is required.
