# Commit-pinned skill retrieval

An approved skill pin consists of a full Git commit SHA, skill ID, exact version, and expected package SHA-256. Get the pin from the approved release record for the assignment.

From the repository root, use GitHub CLI credentials to read the release index and checksums at that commit.

```powershell
.\tools\skills-release.ps1 -Action Resolve -Commit '<full commit SHA>' -Skill 'agent-notifier-run' -Version '1.8.7'
```

The resolver returns the commit-pinned entrypoint and package links and the indexed SHA-256. Verify the downloaded ZIP against that digest before use. If GitHub is unavailable, use the matching ZIP from the synchronized local cache and verify the same digest. A different version requires its own approval, and an active assignment keeps its original pin.

Agent Notifier's intended delivery order is a verified existing session, approved public GitHub link, matching local package, then the existing verified inline path. The browser receives the public link with the first ticket instruction and returns the digest in its authenticated reply. If the browser cannot read the link, Agent Notifier uses a verified local attachment where supported, then the inline fallback.
