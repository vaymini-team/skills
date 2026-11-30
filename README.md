# VayMini skills

This repository stages versioned skill releases for the private GitHub repository [vaymini-team/skills](https://github.com/vaymini-team/skills). Use [RELEASES.json](RELEASES.json) to find the approved version, installable ZIP, and package SHA-256 for each skill.

| Skill | Approved release |
| --- | --- |
| Agent Notifier Run | [1.8.7](skills/agent-notifier-run/releases/1.8.7/SKILL.md) |
| End-to-End Implementation | [30.4.2](skills/end-to-end-implementation/releases/30.4.2/SKILL.md) |
| Ticket Creation | [1.3.3](skills/ticket-creation/releases/1.3.3/SKILL.md) |

Expanded releases live under `skills/<skill-id>/releases/<version>/`. Installable archives live under `packages/`. Superseded archives and alternate package builds are retained under `packages/history/`. [SHA256SUMS](SHA256SUMS) records the file digests. The approved standalone End-to-End Implementation ZIP and its separately packed Run Skill copy have distinct archive hashes.

- [Release and synchronization guide](docs/release-workflow.md)
- [Pinning and retrieving skills](docs/pinned-retrieval.md)
- [Repository policy](AGENTS.md)

**Publication status:** The four branch refs are staged locally. GitHub repository creation, remote publication, and `master` protection are pending. The commit-pinned resolver and package cache tools are available in this checkout. Agent Notifier's runtime integration remains pending.
