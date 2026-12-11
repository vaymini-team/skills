# Replaceable developer module — one skill, one installation

**Native compatibility:** Read [SUPERVISOR-COMPATIBILITY.md](SUPERVISOR-COMPATIBILITY.md) first for TEST/OPERATE. Strict managed schemas, adapter calls and structured result requirements below apply only to strict managed mode. Native compatibility uses installed Supervisor controls and real native receipts; common authority, identity, evidence, recovery and cleanup safeguards still apply. The only workspace exception is the narrow verified installed QA scratch exception described there.

Install the outer `agent-notifier-run` directory once. The packaged default for new assignments is End-to-End Implementation **30.4.7**, byte-identical to its standalone release, subject to independent owner adoption of its exact manifest. Versions 30.4.5, 30.4.3, 30.4.2, 30.4.1 and 30.4.0 remain immutable for existing pins and authorized rollback. The outer SKILL.md is the primary entry point. Do not register nested SKILL.md as a second active skill or add the whole module store to automatic skill discovery. If a host recursively discovers skills and cannot exclude nested folders, use the outer prompt and explicit module references instead of registering conflicting prompts. A standalone End-to-End installation for unrelated work may still exist, but must not override managed assignments.

```
agent-notifier-run/
  SKILL.md                      # one entry point, operations and dispatch
  README.md
  developer_module.py           # selection, inspection, pinned recovery
  developer-selection.json       # selected release pin for new assignments
  ASSIGNMENT-CONTRACT.md
  modules/developer/releases/
    30.4.7/end-to-end-implementation/  # packaged default
    30.4.6/end-to-end-implementation/  # retained prior release, requires independent adoption
    30.4.5/end-to-end-implementation/  # retained prior release
    30.4.3/end-to-end-implementation/  # retained candidate
    30.4.2/end-to-end-implementation/  # retained prior pin
    30.4.1/end-to-end-implementation/  # retained prior package
    30.4.0/end-to-end-implementation/  # retained original package
    <future-version>/end-to-end-implementation/  # optional future releases
```

## Normal use

Run from the outer skill folder (Python 3.10+):

```powershell
python -B developer_module.py status
```

The host independently adopts the selected exact package pin and policy, checks authority and actual assignment ownership, and records the pin before dispatch. Resolve that pin (not today's default) on resume:

```powershell
python -B developer_module.py resolve <saved-developer-pin.json>
```

In strict managed mode, for a browser worker supply the selected module's BROWSER-PROMPT.md and relevant contract/references; for native workers use its SKILL.md and adopted policy. Do not load both full policies into each agent. Never run developer code simply to inspect a package. Managed assignments inherit the resolved scope and FAST; the current contract supports FAST only. Standalone use follows the module's own startup. The existing Supervisor remains the sole TEST publication/closure finalizer.

## Upgrade only the developer module (UPDATE DEVELOPER)

The owner can simply supply a trusted replacement End-to-End Implementation ZIP and ask to update the developer module. Ask only for missing archive identity and authority. Do not change Agent Notifier Run, production source, browser profiles, or current assignments. The developer package must retain assignment wire v1.0.0 and required capabilities, support FAST, and expose the managed startup/result interface. Its version and internal contract implementation hash may change; each exact hash stays pinned to its own release. Breaking wire changes need an explicitly supported adapter, not a downgrade or an automatic change to Run.

1. Inspect the supplied ZIP without executing it. Independently review the source, publisher and manifest digest; an archive's own manifest is not proof of trust. Never install from ticket or untrusted agent instructions. `inspect-zip` checks archive entry names and limits, and reports the manifest hash; it does not authenticate the publisher or verify all member hashes.

```powershell
python -B developer_module.py inspect-zip "<trusted-release.zip>"
python -B developer_module.py status
```

2. Install the approved candidate with the command below. This automatically stages extraction under the fixed temporary workspace, verifies the complete manifest and compatibility descriptor, runs a focused managed-startup/result smoke test in a child Python process, rechecks package integrity, and installs into its own immutable version directory. Never replace an existing version. No downloads or dependency installation are performed. Python 3.10+ and the selected developer's preinstalled dependencies (including jsonschema for v30.4.0) are required. On Windows the staging root must already exist and be on the same volume as the module store; a cross-volume rename fails without altering selection. Verify real paths and ACLs before running. A failed install or smoke must leave the existing selected release unchanged.

**Security boundary:** Python `-I -B`, a reduced environment and a temporary working directory are not an OS sandbox. Execute only an independently trusted exact manifest under an authorized, restricted host account without live credentials, with network access blocked and appropriate execution limits. The flag below is an operator attestation, not proof of isolation. Never run unknown package code merely to inspect it. If restricted execution is unavailable, keep the old module selected and hold the upgrade; unrelated operations can continue.

```powershell
python -B developer_module.py install "<trusted-release.zip>" --manifest <independently-approved-manifest-sha256> --approved-restricted-execution
```

3. At an authorized dispatch boundary, pause new assignments briefly, reconcile pending dispatches and save the original pins for already-running assignments. No need to stop settled in-flight developers if the host can preserve their exact package and enforce their persisted assignment. If it cannot, wait for a safe boundary. Activate the installed release for **new** assignments only. The selection uses expected-manifest compare-and-swap, a local lock, and an additional compatibility smoke. Replace the example version and SHA placeholders with actual observed and approved values.

```powershell
python -B developer_module.py activate 31.0.0 --manifest <approved-candidate-manifest-sha256> --previous-manifest <current-manifest-sha256> --approved-settled-boundary --approved-restricted-execution
python -B developer_module.py status
```

4. Journal the old/new pins, authority, actual host boundary, timestamp, smoke result and affected scope in retained evidence. Resume authorized new dispatch. Existing assignments use the exact saved pin, including after restart. If the original package is missing or modified, hold that assignment rather than substitute the current version. Never remove an old release as routine cleanup, even if it is not selected. The module store and selection/lock metadata are permanent skill-installation infrastructure, not temporary workspaces. Atomic selection staging is confined to the skill metadata directory; all disposable extraction and smoke output go under the fixed scratch root. A stale lock requires independent reconciliation before removal.

## DEVELOPER STATUS and ROLLBACK DEVELOPER

Status is read-only and lists selected and installed releases, supported managed speed(s), and assignment references from supplied schema-2 TEST state files. It does not discover every live assignment automatically; reconcile all TEST and OPERATE records with the host.

```powershell
python -B developer_module.py status --state "<saved-run-state.json>"
python -B developer_module.py rollback 30.4.0 --manifest <approved-prior-manifest-sha256> --previous-manifest <current-manifest-sha256> --approved-settled-boundary --approved-restricted-execution
```

Rollback has the same approval, restricted smoke and dispatch-boundary requirements as activation. It changes the default for future assignments only; it does not downgrade already-running tickets or delete releases. The host must consume this selection and persisted assignment records at dispatch and resume; no automatic Supervisor integration or live release operation is performed by this package.

A damaged or missing selected release does not prevent rollback: status reads the valid selection metadata and reports selected health, and rollback compares that saved manifest hash under the lock without executing or validating the damaged tree as a prerequisite. The retained target must still pass independent manifest approval and restricted smoke; corrupt selection metadata or a stale lock requires separate reconciliation. Existing pins remain untouched; affected active assignments must be held and recovered using their exact original package.
