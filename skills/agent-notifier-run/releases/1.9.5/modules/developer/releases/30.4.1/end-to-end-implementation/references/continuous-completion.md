# Continuous execution and genuine completion — v30

## One owner, one active queue
Read current board and labels with projected fields and pagination. For branch-only selection, independently verify linked commit/PR and candidate inclusion, not a label guess. Deduplicate by repo/issue ID, preserve original finite authorized scope, and reconcile newly matching items only within the owner's actual selector. Track closed, deferred and active tickets separately. Do not reset later stages. After closure readback, persist receipt, post lifecycle update nonblocking, checkpoint and immediately select the next eligible TEST ticket. When the owner requested all TEST work, re-fetch the full selector at completion, including unmapped items; a zero label count alone does not prove a zero board/branch queue. Do not broaden a TEST-only request into unrelated DEV/backlog.

## Closure quality
A source-only exception is not the default escape from testing, material defects, or unavailable approval. Exhaust authorized remedies, and continue other tickets first. An explicit narrowed-scope decision must name the ticket, candidate, criteria accepted and criteria remaining. Reuse an existing open accountable work record; preserve every outstanding original ID, reason, owner, next action and evidence. Do not close if debt would disappear. Do not invent permission to create new tickets, change acceptance criteria or waive protections. If necessary, group genuinely required user decisions with exact choices in one brief request after independent work, not one approval per routine operation. Do not interpret a batch request as consent to unspecified releases. Report full production closures, reduced-scope closures, and concurrent closures separately. A FULL assignment remains incomplete if any original criteria are unresolved, even when the board is empty. A genuine non-release verification-only ticket follows its explicitly approved acceptance boundary; do not invent a deployment.

## Standalone tool efficiency
Prefer a short projected inventory over search endpoints that return all issue bodies. Example read-only CLI commands (use authenticated approved route, substituting actual scope):

```powershell
gh issue list -R OWNER/REPO --state open --limit 100 --json number,title,labels --jq '.[] | {number,title,labels:[.labels[].name]}'
gh issue view 109 -R OWNER/REPO --json number,state,updatedAt --jq '.'
gh issue view 109 -R OWNER/REPO --json body --jq '.body' > approved-local-evidence.txt
# Use UTF-8 output or convert encoding locally when PowerShell writes UTF-16.
# From the verified skill root, display only a bounded page of an approved redacted file:
python -m controller.compact_output approved-local-evidence.txt --bytes 2000
```
Use metadata to invalidate caches, inspect specific changed criteria and offsets, not the entire body. Large projected inventories should also be written to an approved local file or paged before output. Never redirect credential commands or secret-bearing logs into evidence. Tool output has already consumed context if filtering is done after the model sees it. Browser connectors without local projection should request one small targeted page or use an authorized alternative. Avoid broad searches for all comments; use exact IDs and newest relevant evidence. Token counts depend on tokenizer; byte pages are approximate conservative text limits. JSON metadata/escaping adds overhead. Raw file reading does not grant access, automatically redact secrets or enforce live connector output limits.

## Environment and interruption
Record initial resource state and owner. Never launch prohibited Docker, WSL, services, or paid infrastructure to satisfy tests. If allowed and needed, track only owned ephemeral resources; clean them safely after use, verify actual cleanup, leave shared resources alone. Keep outstanding cleanup debt visible. A pending tool confirmation is distinct from user approval of routine work; honor host controls and continue independently when possible. Re-observe after successful effects; do not issue a terminal chat response on a ticket closure, successful test, Slack receipt, time slice, or recoverable blocker. Host may schedule another safe execution slice; no automatic restart without verified authority and host support.

## Final outcome
Reduced closures do not complete FULL assignments. Continue actionable authorized debt. If only verified blocked or out-of-scope debt remains, persist criterion IDs, debt reference, owner and disposition, then report INCOMPLETE_DELIVERY only after fresh queue and assignment-bound operational checks. Verify actual issue closure and original acceptance/approved reduction before updating the board. Independently corroborate a stop instruction before terminal reporting; obey real host stop controls immediately.
