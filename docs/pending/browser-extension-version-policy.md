# Mandatory browser extension versioning — owner-directed update

Applies to Agent Notifier browser extensions (Edge, Chrome and Firefox) and to the Development, Run and independent Review Skills. This is the release handoff for the new packages, not an approved release-registry entry.

Every deliverable that changes browser extension code, bundled assets, manifest or packaged runtime behavior must increment each affected extension's visible numeric manifest version before publication. Normally increment the patch version (10.8.0 → 10.8.1); choose the next unused version based on the official source and affected manifests. Do not reuse a version for different extension code, and do not bump for unrelated backend-only or documentation-only changes. Keep compatible shared browser variants synchronized and preserve the version in the TEST covered-window/unpacked package, despite TEST-specific configuration or name.

Verify the actual browser-reported loaded version against the approved expected version after safe reload. Report the expected and loaded versions to the owner, not hashes. A disk manifest is not runtime proof. Hashes remain internal package-integrity and reconciliation checks. If the loaded version is old or unknown, report that accurately. Use the existing headless controls and preserve registered tabs, extension IDs, credentials, profiles and instance-specific endpoints. Do not uninstall/re-pair as a routine update. Do not touch live PROD during TEST.

The Developer must apply the version increment; the Reviewer must identify missing/reused/regressed versions as concrete defects; the Run Skill must verify and report the actual loaded version. No additional test frameworks or unrelated acceptance criteria.

## Prepared release candidates

| Skill | Version | ZIP SHA-256 |
| --- | --- | --- |
| End-to-End Implementation | 30.4.3 | `1e446f2ce3e48dcd3985948795296a2053d7c337df21dd72fe56b0e45f32ab37` |
| Agent Notifier Run | 1.9.3 | `6d6f2fd4c0c05bdbe9808f789257066824bcc9280473b813dbb855f05b884a34` |
| Independent Code Review | 1.0.2 | `96d428f5e46027c09ce369df60d07a4ebecdaba8180fce36bef75b5a664958df` |

Run 1.9.3 is based on the supplied local 1.9.2 package and retains all older bundled developer releases byte-for-byte. It selects Developer 30.4.3 with manifest SHA-256 `2acd1cb484b8ef2de30a2062827470e6706df31ede5c8fe68d2c495229e20291` and unchanged wire contract 1.0.0. The selected bundled module is byte-identical to the standalone candidate. The Review package retains full-scope defect discovery and Slack reporting.

Local candidate checks: package manifests, ZIP integrity, old module preservation, bundled/standalone equality and selection pins verified; 18 Developer assignment-contract tests and 22 Run module tests passed. No live Windows/Edge test performed.

Publish these exact ZIPs and expanded immutable releases using the existing repository release workflow. Reconcile existing DEV drafts without overwriting published releases, update README/RELEASES.json/SHA256SUMS, verify checksums and promote through DEV → TEST → PROD. Keep existing active assignment pins and protected master unchanged unless separately authorized under the release policy. Synchronize the local package cache. This handoff does not authorize deployment, new assignments or live PROD restart.

## Extension identity and pairing continuity — additional owner requirement

Routine extension updates must preserve the existing installed extension identity and agent pairings. Keep the installation path, profile, stable Chromium manifest key or managed signing identity, Firefox add-on ID where applicable, role registrations, conversation bindings, credentials and instance endpoints. Increment the visible version without changing identity. Verify the loaded version, unchanged identity and existing authenticated agent connections after reload using existing controls. Do not uninstall or re-pair as routine maintenance. If an identity mismatch occurs, report the defect and recover through existing authorised pairing controls; never trust a replacement identity without verification. Preserve TEST/PROD isolation. The Developer implements this rule, the Run Skill verifies it and the Reviewer flags regressions.

### Superseding prepared release candidates

Use these candidates instead of the preceding pending packages:

| Skill | Version | ZIP SHA-256 |
| --- | --- | --- |
| End-to-End Implementation | 30.4.4 | `685dd605afeb03715f225ff75e2b5fe1fa7af1d33bbe0a64975e6b43d7f082eb` |
| Agent Notifier Run | 1.9.4 | `6e3c8c15bd5725271ffe27419ab8ba726f6d97bfc25e259b9f6e01224984ace4` |
| Independent Code Review | 1.0.3 | `6c3883e55d624eb8ead2b76ee57b8583ee7e620f906263062c13a6bf997445ee` |

Run 1.9.4 selects Developer 30.4.4 (manifest SHA-256 `25f8a8559547729c1ec6c938b0c2d40dea7faf8da590da3be1d8899a2ee6b62c`); previous bundled modules remain unchanged. ZIP/manifests, compatibility pins, 18 assignment-contract tests and 22 Run module tests verified locally. Live Edge verification and publication remain outstanding.
