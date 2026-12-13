# Autonomous Development & Ticket Completion v30.4.12 — FAST: TEST-first Delivery

**Agent Notifier active-run operator boundary (mandatory):** Complete source development, required focused verification, publication and deployment handoff before the native Agent Notifier run starts. Once that run accepts launch, the operator (including Codex) immediately stops issuing commands and only reads existing physical log files directly; no command-based log tails, status/health/API polling, tests, browser actions, cleanup, code edits or restarts during the run. The native controller and its assigned Developer/Reviewer workers continue their authorized work normally. Only an explicit owner Stop or urgent safety action permits the scoped supported control. Resume operator maintenance only after verified terminal or durable pause evidence. Reuse exact-revision test evidence; do not rerun historical tests merely to start a verified deployment. This operator boundary does not prohibit an assigned worker from implementing and testing its own ticket under its original pin.


Install the entire folder/ZIP as one skill. It supersedes v30.4.0 and v30.3.0. Works as instructions for ChatGPT/Work, Claude, Codex, Gemini, Antigravity, DeepSeek Harness and other agents. Native skill support and connectors depend on the host.

- Native hosts: install the extracted `end-to-end-implementation/` folder or import the ZIP where supported. Load only for relevant assignments.
- Browser/Work: use `BROWSER-PROMPT.md` as standalone instructions, or upload the skill and canonical global policy to a project.
- Codex: install under the host's supported skills directory and invoke `$end-to-end-implementation`; or read the extracted SKILL.md directly without registering a skill.
- Print `End-to-End Implementation v30.4.12` first (actual loaded version). For standalone use only, ask **How fast do you want to go?** if speed is unanswered; FAST is supported. Managed Agent Notifier assignments inherit verified FAST and scope from their pinned assignment, with no second questionnaire.

Goal: close assigned tickets, deliver latest eligible verified changes to PROD, sync MASTER, continue the assigned queue. Every meaningful verified increment is committed and promptly published when authorized. Post a concise Slack progress message every 15 active minutes. Do not interrupt execution or send routine user-chat reports, including on first encountering a blocker. Diagnose and recover in the same turn. Batch ready compatible tickets without waiting for others; reconcile actual issue/board closure even after PROD advances. One complete self-review where permitted; no optional reviewer panels or redundant tests. Routine Slack/GitHub actions proceed without repeat confirmation only within a verified current scoped grant and actual tool permissions. No blanket grant.

Before any workflow transition, read applicable project rules; see the project-rules preflight at the top of SKILL.md. Do not apply the generic board sequence where a project requires a different one.

Adopt the canonical `GLOBAL-DEVELOPMENT-POLICY.md` through the owner-approved policy process; retain stricter project rules. Governance wire version remains 12.0.0; revalidate the adopted digest, not just version labels. Installing the skill does not grant access, authorize a release or migrate branches.

## Controller and validation
Use `controller.execution.decide_execution` as the authoritative project-task entry, with `queue_gate` for verified queue-level observations and `cadence.due` for nonblocking scheduled work. Legacy planners remain compatibility/internal helpers, not final completion gates. `dispatch_one` connects decisions to a trusted host adapter contract. The authoritative `execute_cycle` bridge dispatches due Git actions, recovery and validated batch promotion through the host adapter, one verified effect per tick; Slack notification debt is handled separately. `RECOVERY_REQUIRED` is a request for host observation and scoped recovery, not a generic mutation or completion. No live adapter, scheduler or browser supervisor is included. Host must verify state, fence ownership, journal and reserve operations, enforce actual authorization and execute allowlisted handlers. See `controller/README.md` and `references/operating-cadence.md`.

Python 3.10+ with `jsonschema`: `python -m unittest discover -s tests -q`. See TEST-RESULTS.md. No external calls or credentials needed for offline tests; the concurrent-merge fixture uses local Git and temporary directories. Use `TASK-STATE.md` to recover; actual automatic rollover and usage monitoring require host support. No false claims of posts, commits, deployment or closure without observed evidence.

## v30.0.1 — mandatory board status
Every ticket needs a verified board status from creation. The controller rejects missing/invalid status in the authorized queue, for eligible or closed items; inactive items require verified owner disposition before ending the assignment, and still requires DEV before development. Actual GitHub board configuration and tool interception need a live adapter; this package does not change GitHub settings.

## Upgrading and using v30
Keep only one active skill installation; move obsolete copies outside all skill discovery paths without deleting project work. Invoke `$end-to-end-implementation` and confirm the startup version. Resolve older task-file references using the active matching package. On Windows, invoke `verify-installation.ps1` by absolute path with the current PowerShell session; otherwise run `controller/installation.py` by absolute path with an available Python 3.10+ interpreter. Neither requires third-party packages or a particular working directory. Do not install dependencies for startup. On a browser host use the matching standalone prompt. TEST tickets first, release/closure debt next, DEV next, BACKLOG last; one owner does the testing and closes the ticket. See `references/delivery-first-v21.md` and `templates/resume-fast.md` for updating old assignments.

## Review first (v30)
Inspect current code and acceptance criteria before editing or testing. Fix confirmed material defects or missing required functionality only; otherwise leave code and ticket content alone and proceed with valid evidence or missing required checks. Lifecycle status writes still happen promptly. See `references/review-first.md`. The host supplies current review observations to the execution entry and enforces the review gate before direct edit/test actions.

## v30 execution enforcement
The same execution cycle now handles due commits and pushes across review, testing and delivery decisions. Before a ticket switch it checks the departing ticket's Git state and verified recovery checkpoint, dispatches permitted publication, and re-observes. Deferred recovery follows TEST-first priority. A narrow reproduction requires a material lead or missing required checks, not just a necessity flag. See the single current `controller/README.md` for the host contract. Existing adapters must adopt the source-bound cadence fields and new deferral/checkpoint actions. No live host adapter is included.

## v30 closure-first, token-efficient and safe merging
Check the next actual closure gate before expensive work. Filter reads and reuse revision-bound evidence; retain full logs outside context. Resolve conflicts deliberately in DEV, preserve both sides, verify the new result and use current expected heads. Use the new closure and merge guards through the single execution entry point; the adapter must enforce direct-work and evidence-read boundaries. See `references/efficient-delivery.md`, `references/merge-safety.md` and `controller/README.md`.

## v30 genuine completion and pre-context filtering
Use the compact read examples in `references/continuous-completion.md` and standalone `python -m controller.compact_output <approved-redacted-local-log> --bytes 2000`. The cooperative `controller.continuous_run.run_slice` uses fresh trusted host observations and persists every tick; it is not a live supervisor. The queue distinguishes explicitly approved reduced-scope closures from FULL completion and verifies selector refresh. Keep unresolved material defects and deferred criteria in accountable open work, not hidden under a Done card. No terminal chat response after individual ticket closure. Actual connector filtering, scheduled continuation and resource cleanup need host support or direct agent actions.

## v30 enforcement
The controller rejects unknown actions, unbound closures and completion without fresh independent evidence. Default closure classification is UNKNOWN. The cooperative loop tracks pending approval decisions and temporary-resource restoration before finishing. For compact ticket discovery use `python -m controller.compact_inventory <redacted-json-file>`; continue pages with `--offset`. The reference controller requires the host adapter contract in `controller/README.md`; installing the skill alone does not intercept live tool calls or create a scheduler.

**v30 final safeguards:** guarded board closure, independently verified stopping decisions, assignment-bound completion/operational debt, and an explicit incomplete-delivery outcome for approved reduced closures with no remaining actionable authorized work. Host adapters must implement the current contract; live enforcement remains unverified.

## v30 practical execution
See `references/practical-execution.md` for concise Windows/CLI startup, targeted reads, and integration-first execution. The new `ExistingPR` observation and `INTEGRATE_EXISTING_PR` action reuse the DEV merge guard and require a fresh independent PR readback at dispatch. The adapter still performs actual writes and enforces current authority. An installation PASS alone is not controller activation.

## Developer-selected tests and workspace cleanup (retained from v30.1.0)
No universal test matrix. Developer selects relevant tests, including unit tests for testable changes; 75% mutation-score target where applicable. Clean up owned temporary test resources after every run, retaining evidence. Agents verify and remove only their own safe temporary workspaces before completion. See SKILL.md and the global policy. These are instruction-level requirements; live tool interception still requires a compatible host.

## v30.2.0 browser pilot
See references/browser-supervisor-enforcement.md. Host integration is not bundled or live-tested. Scoped standing authority is restored; the pilot route restriction applies only to an explicitly assigned browser pilot. Host integration remains required.

## v30.2.0 changes
Restores scoped routine autonomy, excludes parked/deferred work from dispatch, validates closure evidence, adds host-verified workspace cleanup and production stabilization guidance. See `references/workspace-cleanup.md`, `references/production-stabilization.md` and `TEST-RESULTS.md`. No new installation or live Supervisor changes are performed by the package.

## v30.3.0 changes
Verified owner-directed inactive disposition is required before ending a queue; temporary holds require recovery. Parked work cannot bypass reduced-closure debt or applicable FULL release checks. Workspace path containment and boundary-scoped cleanup plans protect permanent and nested work; the host must enforce cleanup after test and ticket boundaries. A separate read-only production stabilization planner now covers the existing installation through verified running revision and authorized MASTER synchronization. See current controller contract. Load one primary instruction surface and references on demand, not both full prompts.

## v30.4.2 — optional managed assignment interface
Use `ASSIGNMENT-CONTRACT.md` and the independently adopted package descriptor when assigned by Agent Notifier Run. Standalone use remains unchanged. The Run skill can independently select any compatible approved developer release implementing contract 1.0.0; no full skill copy or hardcoded release dependency.

## v30.4.3 — Agent Notifier connection ownership

Use the existing approved browser connection owner; no independent CDP attachment, unnecessary reconnect or consent retry loop. This is a scoped instruction change, not a browser runtime patch. Existing assignment contract and FAST workflow are unchanged.

## v30.4.5 — GitHub authentication preflight

Requires checkout- and account-specific authentication evidence before GitHub work. Managed Developers inherit the verified host handoff and do not receive credentials.

## Candidate recovery correction

Retain existing assignment pins. Do not activate until independently approved and native Windows checks pass. Native Windows Connected Sandbox intentionally denies `.git` and network access to the isolated Developer. Validate GitHub access through the existing trusted publisher, not from inside that sandbox; distinguish a failed trusted receipt from the expected denial of an unauthorized probe. Verify permitted source access separately. Never bypass isolation.

## v30.4.11 — Verified TEST fix handoff
Require exact fix/integration inventory, publication evidence and explicit handoff to the Run deployment gate. Managed workers retain their existing authority ceiling.

For Agent Notifier automatic TEST campaigns, keep the original assignment and candidate pins through recovery. The native Supervisor owns ticket closure, claim release, reservation cleanup and the next assignment. Return the normal exact receipts and preserve any delivery uncertainty. The Developer must not start a second campaign, edit a journal or resubmit a previously permitted browser request.

For Agent Notifier assignments, preserve the original request and candidate when preparation or dispatch stops. Treat an exposed credential as a blocker and identify only its field name. Never paste secrets into issue comments or diagnostic output. Use sanitized evidence and leave credential rotation to the verified owner flow.

In Agent Notifier managed TEST mode, the Supervisor establishes its journal under the dispatch pause before selecting a worker. Temporary unavailability stays under the existing capacity and recovery controls. Do not create a journal, claim a ticket, or resend a browser instruction to force preparation to advance.


## v30.4.12 — Linux headless verification and recovery

For Agent Notifier development, when authorized, exercise the existing native headless application, Supervisor journal, Git operations and scripted worker processes in an isolated Linux checkout before handing off native Windows verification. Use the existing README and NOTIFYCTL commands; do not add a new installation, framework, paid runner, or Docker Desktop requirement. Preserve the adopted project gates, immutable assignment pins, exact candidate SHA, independent Reviewer identities, original dispatch receipts and confirmed-Send evidence. Do not force replay, fabricate acceptance, or relax provider-family or approval requirements to use smaller Reviewer pools.

Distinguish real process and local Git execution, fixture browser/issue/board observations, policy-matrix checks, and actual live Windows/provider/GitHub results. Report each separately. A local merge or simulated issue closure is not live authorized publication or closure. A configuration matrix pass is not execution of every ticket campaign. Test observed defects with focused regression, integration and applicable mutation checks under the existing policy; retain verified evidence and reuse it at the exact revision. Record Reviewer utilization, duplicate dispatches, elapsed time, and recovery outcomes. Preserve an unknown outcome as a hold unless durable evidence settles it; reconcile original receipts before advancing. Never change the active assignment's skill pin.

Complete source fixes, verification and authorized DEV publication before native TEST handoff. Perform only outstanding native checks; preserve installed TEST topology, credentials, pairings, claims, worktrees and original campaigns. Keep application PROD untouched for TEST tasks. For a requested launch-and-exit, stop operator commands immediately after the launch receipt; assigned workers and the controller continue their authorized tasks. For explicitly requested monitoring, read existing physical logs only.
