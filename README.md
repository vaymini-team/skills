
# VayMini skills publication

The private target is vaymini-team/skills. This checkout contains the exact approved packages, expanded sources, historical archives, and a checksum inventory. The standalone End-to-End Implementation v30.4.2 ZIP uses the owner-approved SHA-256. Its separately packed bundled copy is retained in packages/history.

For an authorized skill release, create a new versioned folder and ZIP, update RELEASES.json and SHA256SUMS, and run the skill's focused regression tests. Commit on skills-dev. Run tools/publish-skills.ps1 with -Cache pointing to the installed package cache. It verifies privacy, checksums and preservation of published releases, publishes the same commit to DEV, TEST and PROD in order, verifies each remote head, then synchronizes the local cache. Use -Bootstrap only for the first release. Advance master under GitHub's configured protection.

Use tools/skills-release.ps1 -Action Resolve -Commit FULL_SHA -Skill SKILL_ID -Version VERSION to resolve private links and the expected package hash from an approved commit. Verify the downloaded package against that hash. The currently installed Agent Notifier requires separate integration to call this resolver automatically.

