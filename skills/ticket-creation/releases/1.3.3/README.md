# Ticket Creation Skill — v1.3.3

A standalone lightweight ticket-writing skill. Install the `ticket-creation` folder in your agent's supported skill directory, replacing the previous version, or provide `SKILL.md` directly as instructions for a browser agent. Agent-specific installation paths vary.

Usage: ask the agent to use Ticket Creation with your requested change. Ask for a draft to keep the work read-only, or explicitly request ticket creation in the relevant repository/project to authorize routine creation and board setup within scope. The four fields are Title, Problem, Change needed and Done when. Large requests may be split only into meaningful deliverables.

Ticket Creation handles intake, duplicate checks, publication verification and a brief quality check. End-to-End Implementation v30.4.1 (or compatible adopted successor) handles development and delivery. This package installs no GitHub/Slack integration, grants no permissions, and does not itself publish issues or modify other skills.

## Agent Notifier TEST readiness

For authorized automatic-pickup tickets on the current Codex route in `vaymini-team/VayMini-Agent-Notifier-test-Sandbox`, apply `agent:codex` and `notifier:ready` at creation or automatically correct missing labels during authorized preparation. Reread the exact issue on GitHub to verify both labels and open state, verify the configured isolated TEST board attachment and initial status, and report eligibility in the handoff receipt. Do not mark the ticket ready if verification fails. Draft-only and preparation-only boundaries remain unchanged: no unauthorized publication or dispatch. The local structural validator does not verify GitHub labels; the agent must perform that external readback.

## Optional local validation (Python 3, standard library only)

Run `python validate.py tickets.json` with a JSON array of objects using lowercase keys `title`, `problem`, `change needed`, `done when`. The CLI rejects duplicate JSON keys, invalid/empty/placeholder fields, duplicate normalized titles and identical normalized problem/change/done criteria under different titles. It does not check semantic equivalence or external issue state. Run `python -m unittest -v test_validate` from the skill folder to execute the regression tests.

## Changes in v1.3.1

Renamed from Quick Ticket (`quick-ticket`) to Ticket Creation (`ticket-creation`). Remove or replace the old skill registration to avoid duplicate activation. No workflow or validator changes.

## Changes in v1.3.0

Scoped batch authorization; explicit draft boundary; duplicate checks across inactive and completed work; consolidation without automatic reopening; nonblocking self-check fallback where permitted; verified board setup and retry reconciliation; clear development handoff; stronger structural validator and small regression suite.

## Changes in v1.3.2
Use the verified project-specific Slack grant; quality checks may be recorded on the issue or authorized evidence record. No fixed Slack channel, no new permission or validator change.

## Changes in v1.3.3
Explicit existing Agent Notifier TEST eligibility labels for the Codex route, automatic correction within authorized scope, GitHub readback and final readiness reporting. Prevents the missing-label preparation failure seen in TEST #114. No new approval gate or structural validator change.
