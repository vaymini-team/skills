# Pending Agent Notifier FAST maintenance updates

Status: draft for the next immutable Developer and Run releases; NOT an approved package, installation instruction, or deployment authorization. Existing release pins remain unchanged.

## Run skill

For an authorized Agent Notifier DEV maintenance and TEST retest, obtain the latest intended DEV revision, reconcile the required-fix inventory and exact-revision verification evidence, and promote/install that verified revision through the isolated TEST deployment gate. Retrieve and activate matching approved skill packages automatically. Preserve existing active assignment pins. Do not default to production source for this DEV retest, touch live PROD, or change master.

Before dispatch, verify the running Supervisor, Observer, browser extension and isolated scope. Admit exactly two selected tickets with concurrent execution only when explicitly authorized; one Developer and one independent Reviewer per ticket, QA Gate ON, QA Build & Test OFF, PIT OFF for this selected retest profile. Preserve all applicable safety and acceptance checks. Do not add an overall run deadline when the owner selects no overall cutoff. Preserve explicit owner stops, finite operation-specific recovery windows, exact ownership, scope and durable delivery evidence. A delayed operation is not proof of failure or an unsent request. Do not extend safety-critical Send permissions just to tolerate a slow host.

Immediately after accepted start/resume, observe existing physical log files only. No operator status or health polling, shell-based tails, tests, browser commands, restarts or edits while active. The native controller and assigned workers continue normally. Use existing automatic terminal log export to the owner's Downloads directory; verify the unique ZIP, completeness and omissions before closeout. Resume maintenance only after verified terminal or durable pause evidence, except explicit owner Stop or urgent safety intervention.

## Developer skill

Keep source development and applicable focused regression, integration and mutation checks (minimum 75% where applicable) before the native run. Merge authorized verified changes into DEV and provide exact SHA, required-fix inventory and evidence to the Run deployment gate. Do not instruct the operator to develop, rerun historical suites or execute monitoring commands during the run. Preserve original assignment pins, credentials, checkpoints, cancellation evidence and uncertain deliveries. Assigned workers remain responsible for their own authorized ticket work; the operator-only log boundary does not interrupt them.

## Established native TEST installation and offline recovery (both skills)

Mandatory for the next immutable Run and Developer releases: use the existing connected TEST Supervisor and Observer, not a fresh offline installation. Before any service recovery, while dispatch is durably paused or before launch, discover the existing installations from the authorized application checkout with `node .\notifyctl.js service discover --instance TEST` (or the standalone read-only discovery module if the normal CLI is unavailable). The discovery result is unverified inventory only; it does not authorize execution or replace the native identity and isolation gates.

The established local credential wrapper is `122-test-role.cjs`; the previously used relative location is `20261128-native-two-more\122-test-role.cjs` under the authorized TEST workspace. Verify the existing wrapper's canonical location, owner, contents, supported commands and sandbox-only binding using local evidence. The recorded Supervisor invocation is `node <verified-launcher> serve supervisor`. Discover the real Observer and restart invocation from the verified wrapper, not a guessed argument. Use the existing local credential mechanism without reading secrets into the model, printing them, copying them between roles or storing them in distributed skills. Verify isolation with the original credential, perform the native scoped restart/recovery, and verify both service identities (47911 and 47912), installed source, extension activation, pairing and existing run fence. A missing or ambiguous launcher, missing isolation proof, incompatible source or unverified browser connection is a hold, not permission to install another service or bypass the checks. Preserve original pins, credentials, pairings, queued work, cancellation and confirmed-Send evidence. After run start, physical logs only.

Carry this procedure into the new Run startup, headless, auto-install, deployment and recovery references and the Developer startup/recovery policy where applicable. Retain local configuration as the source of topology, not a stale example path. Include the native discovery safety selfcheck and real Windows offline-start/restart evidence in the release review. No existing immutable release changes.

## Release work still required

Apply the scoped amendments to new versioned source and matching references/tests. Rebuild the standalone packages and Run's bundled Developer selection together, verify manifests and checksums, run release checks and publish using the existing skills branch policy. No changes to existing approved versions. Do not activate draft instructions as a release.
