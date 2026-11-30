# VayMini skills repository — release and synchronization policy

Repository: `https://github.com/vaymini-team/skills` (public). Use `skills-dev`, `skills-test`, `skills-prod` and protected `master` in accordance with the existing VayMini branch policy. Do not modify live Agent Notifier PROD or restart a paused TEST run when publishing a skill.

## When changing any skill

Every authorized skill update includes publication and local synchronization as part of the same task, not an optional follow-up. Apply this policy to all projects and skills in this repository. Routine approved GitHub operations use existing credentials; never embed credentials or publish private material elsewhere. Do not ask again for routine actions already authorized. If an external write fails, report exactly what remains unpublished; do not claim success.

1. Pull the current official skill branches, verify the approved version and preserve prior releases. Make the requested changes only. Increment the skill version; update its version references, manifests, tests and documentation. Do not edit an existing published release in place.
2. Run focused regression and relevant mutation checks locally using the skill's documented tooling. Do not add mandatory reviewers, new paid CI, or Docker Desktop. Preserve existing project-specific policies and credentials.
3. Publish the new immutable version under `skills/<skill-id>/releases/<version>/`, with its standalone ZIP in `packages/`. Update `RELEASES.json` and `SHA256SUMS` for the newly approved release and retain the old release files. Commit and push using the standard branch workflow: DEV → TEST → PROD, verify exact remote commit and hashes, and advance protected master only under its existing approved release policy.
4. Synchronize the local skill packages and verify their hashes against the published approved release. If the End-to-End Implementation module changes, update the Run Skill's bundled module and `developer-selection.json` manifest and contract pins together, test their compatibility, and publish the updated Run Skill as its own version. Never silently change an active assignment's pinned version.
5. For Agent Notifier skill delivery, prefer a verified existing session, then the approved public GitHub commit-pinned skill link, then the matching local ZIP, then the existing verified inline fallback. Verify access, version, integrity and receipt evidence before assignment. Never disclose credentials or private project material, bypass source-access protections, or reuse an unverified conversation. Agent Notifier combines the pinned public link with the first ticket instruction and verifies the authenticated skill receipt.

Completion means verified remote publication and matching local packages, not just a local ZIP or a clean working tree. Preserve previous releases and report the actual version, commit and local package digest. Explicit source-only or draft-only instructions remain binding; a status/read-only operation does not publish or change anything.

## Initial import

Approved packages remain immutable. Publish new versions, update the reviewed package hashes, and record the verified publication commit in the approved local Developer release reference.
