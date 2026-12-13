# VayMini skills

This repository contains versioned skill releases for the public GitHub repository [vaymini-team/skills](https://github.com/vaymini-team/skills). Use [RELEASES.json](RELEASES.json) to find the approved version, installable ZIP, and package SHA-256 for each skill.

| Skill | Approved release |
| --- | --- |
| Agent Notifier Run | [1.9.15](skills/agent-notifier-run/releases/1.9.15/SKILL.md) |
| End-to-End Implementation | [30.4.12](skills/end-to-end-implementation/releases/30.4.12/SKILL.md) |
| Ticket Creation | [1.3.3](skills/ticket-creation/releases/1.3.3/SKILL.md) |
| Independent Code Review | [1.1.1](skills/independent-code-review/releases/1.1.1/SKILL.md) |

Expanded releases live under `skills/<skill-id>/releases/<version>/`. Installable archives live under `packages/`. Superseded archives and alternate package builds are retained under `packages/history/`. [SHA256SUMS](SHA256SUMS) records the file digests. The approved standalone End-to-End Implementation ZIP and its separately packed Run Skill copy have distinct archive hashes.

- [Release and synchronization guide](docs/release-workflow.md)
- [Pinning and retrieving skills](docs/pinned-retrieval.md)
- [Repository policy](AGENTS.md)

The approved releases are published on the four standard branches. The release workflow synchronizes fallback packages and the approved Developer reference after promotion. Publish only reviewed public skill content.
