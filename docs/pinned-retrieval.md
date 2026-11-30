# Commit-pinned skill retrieval

An approved skill pin consists of a full Git commit SHA, skill ID, exact version, and expected package SHA-256. Get the pin from the approved release record for the assignment.

From the repository root, use GitHub CLI credentials to read the release index and checksums at that commit.

```powershell
.\tools\skills-release.ps1 -Action Resolve -Commit '<full commit SHA>' -Skill 'agent-notifier-run' -Version '1.8.7'
```

The resolver returns the commit-pinned entrypoint and package links and the indexed SHA-256. Verify the downloaded ZIP against that digest before use. If GitHub is unavailable, use the matching ZIP from the synchronized local cache and verify the same digest. A different version requires its own approval, and an active assignment keeps its original pin.

Agent Notifier's intended delivery order is a verified existing session, approved private GitHub link, matching local package, then the existing verified inline path. The repository tools support link resolution and cache synchronization. The installed Agent Notifier runtime still needs to call them automatically.
