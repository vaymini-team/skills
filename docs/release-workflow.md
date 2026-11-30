# Release and synchronization

Use the existing GitHub account with write access to the public repository. The repository policy in [AGENTS.md](../AGENTS.md) applies to all three skills.

| Branch | Purpose |
| --- | --- |
| `skills-dev` | Commit and validate a new release |
| `skills-test` | Verify the exact candidate before promotion |
| `skills-prod` | Published, approved skill releases |
| `master` | Protected release reference advanced under repository policy |

## Prepare and publish a release

1. Start from the current official branches. Create a new versioned release directory and ZIP. Keep previous release sources, packages, and digests.
2. Update the version references and manifests, `RELEASES.json`, and `SHA256SUMS`. For an End-to-End Implementation change, update the Run Skill's bundled version and developer-selection pins in a separate versioned Run release. Retain the pins of active assignments.
3. Run the skill's focused regression tests and record the commands and results. Run the package integrity check from the repository root.

   ```powershell
   .\tools\skills-release.ps1 -Action Verify
   ```

4. Commit on `skills-dev` and confirm the worktree is clean. Run the publisher with the package cache directory.

   ```powershell
   .\tools\publish-skills.ps1 -Cache 'C:\path\to\skill-cache' -RunSkillRoot 'C:\path\to\agent-notifier-run'
   ```

The publisher verifies the approved public destination, checks the manifest, and rejects modifications or deletions of published release files. It promotes the same commit through DEV, TEST, and PROD and checks each remote SHA. It then verifies or populates the local package cache and updates the approved Developer release reference beside the Run Skill directory. Existing selections and active assignment pins are preserved. If a same-name cache file has different bytes, synchronization fails and the existing file is preserved. Use `-Bootstrap` only for the initial publication. Create and protect `master` through GitHub's branch settings, then advance it under the repository's release policy.

Review all new public content and archive members for credentials, private project data, runtime configuration, logs, and conversation records. Report the published commit, skill version and package hash. Record any failed promotion or cache synchronization with the last verified remote state.
