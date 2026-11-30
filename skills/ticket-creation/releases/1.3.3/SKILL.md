---
name: ticket-creation
description: Draft or publish short, plain-English development tickets with clear outcomes and observable completion criteria, leaving implementation and testing to the developer.
version: 1.3.3
---

# Ticket Creation

Turn the user's request into one concise ticket or the smallest practical set of tickets. Use this skill for ticket intake and creation, not development.

## Required format

**Title:** Short, specific description of the change.

**Problem:** What is wrong or missing, in one or two sentences.

**Change needed:** Required outcome, not the implementation. Include essential constraints and genuine dependencies here.

**Done when:** Brief, observable completion criteria covering the requested outcome.

## Scope and consolidation

- Preserve the user's requirements and constraints; do not invent work. Use plain English, no filler, and leave implementation and testing methods to the developer unless explicitly required by the user or binding project policy.
- Keep one coherent outcome in one ticket. Split substantial independent outcomes only when useful; never split merely by file, technical layer, routine implementation step or test. Preserve real dependencies and delivery order. Check that the set covers the original request without gaps or overlaps.
- Before publication, search the correct repository and relevant project for related open, closed, deferred and parked issues. Compare actual scope and criteria, not just titles; inspect likely matches. Reuse or propose extending an appropriate active issue instead of duplicating it. Respect ownership and existing criteria; do not broaden or modify an existing issue without authority covering that change.
- Prefer consolidating related work in the smallest practical set, respecting the project's adopted backlog policy (including any owner-defined consolidation threshold). Never merge or close existing issues merely to reduce a count. A closed issue may already cover the work; confirm whether a genuinely new gap exists. Do not reopen or reactivate closed, parked or deferred work automatically. Record the relationship and request a specific scope decision only if necessary.

## Authorization and validation

- A draft-only request returns only the four-field ticket(s), without external changes. An explicit request to create/publish tickets, or a verified standing grant covering creation, authorizes the routine actions required for that requested batch: issue creation, correct project attachment, configured initial status, applicable labels and an approved-channel notification where requested or required by project policy. Do not ask for approval again for every routine action. Actual permissions, binding safeguards and narrower instructions still apply. Installation or a drafting request is not permission to publish. No ungranted edits to existing issues, new projects, channel changes, spending, deployment or implementation.
- Before returning or publishing, reread the original request and compare each requirement against the proposed tickets. Check necessity, scope, dependencies, observable criteria and duplicate work. Run `python validate.py tickets.json` where Python is available; otherwise manually perform the same structural checks. Correct failures. The validator checks structure and exact normalized duplicates only; it cannot establish semantic correctness or repository state. If repository access is unavailable or duplicate checks cannot be verified, keep the affected tickets as drafts and report the gap; continue independent verified work.
- Before creation, verify repository, correct project, configured initial BACKLOG/OPEN status (or its explicitly configured equivalent), labels and any required board fields. Do not invent branch/status mappings. After creation, reread the actual issue and same project item to confirm title, body, attachment and initial status; do not infer board status from labels. Reconcile uncertain writes before retrying to avoid duplicate issues. Correct authorized routine setup gaps; report actual partial success and continue other eligible tickets. A notification failure does not undo successful creation. Never claim an unverified action succeeded.

## Agent Notifier TEST ticket eligibility

- For owner-authorized tickets intended for automatic pickup by the current Codex route in `vaymini-team/VayMini-Agent-Notifier-test-Sandbox`, both GitHub issue labels are mandatory: `agent:codex` and `notifier:ready`. Use the existing repository labels. This is an existing eligibility requirement, not an additional review or approval gate.
- Include both labels when publishing the ticket. When preparing or handing off an existing authorized TEST ticket for automatic pickup, read its labels directly from GitHub and add any missing required labels automatically, preserving unrelated labels. The user's authorization to create or prepare that ticket for automatic pickup covers this routine setup; do not ask for additional approval. Do not label drafts, unrelated tickets, or tickets not authorized for automatic pickup.
- After creation or correction, reread the exact GitHub issue and confirm it is open and both labels are present. Also verify its attachment to the configured isolated TEST board and initial board status under the existing project policy. Labels do not replace board status. If verification or correction fails, report the actual gap, keep the affected ticket ineligible for handoff, and continue independent eligible work. Do not create new labels or projects without scope covering that action.
- Include verified `agent:codex` and `notifier:ready` presence in the creation receipt and final TEST preparation/readiness check. A ticket with missing or unverified required labels is not ready. Keep dispatch paused for preparation-only requests; adding labels does not itself authorize starting a run. Do not change live PROD or apply this TEST-specific rule to unrelated repositories or routes.

## Quality check and handoff

One brief quality check of the published ticket(s), recorded in the issue or authorized evidence record. Post to Slack only if requested or required and within the verified repository-specific channel grant; never assume a default channel. Prefer a separate available authorized agent, otherwise perform and record a self-check against the original request and verified issue/board data if project policy permits. Do not wait for an optional reviewer or start a review cycle. If a binding independent check is required and unavailable, record it as pending and keep affected work ineligible until satisfied; continue independent work. No separate Supervisor is required by Ticket Creation.

Return concise creation receipts (issue links, verified board status, reused/skipped items and any actual gaps). Keep these outside the four-field issue body. Hand off eligible issues to the End-to-End Implementation skill (v30.4.1 or compatible adopted successor) for pickup, TEST-first execution, DEV/TEST/PROD lifecycle, implementation, testing, commits, integration, closure and workspace cleanup. Ticket Creation does not assign itself development work, create branches, run development tests, or close tickets. New unclaimed tickets start in BACKLOG/OPEN, not DEV. Do not automatically dispatch development unless separately authorized. Existing project permissions and mandatory gates take precedence.
