**v18:** The [operating cadence](operating-cadence.md) requires regular Slack updates and meaningful verified commits. The final FULL gate checks original ticket scope, current production and MASTER, and recognizes verified newer releases. No routine user-chat interruptions.

# FAST: lean delivery, human-first communication

## Default work loop
Select TEST first (preserve stage), then release debt, DEV and BACKLOG. For new work: Claim → DEV (preserve existing TEST) → inspect code/criteria/evidence → fix confirmed material issues in DEV only if needed → targeted verification → integrate → required TEST/release checks → close → next assigned ticket. Do not introduce reviewer panels, extra approvals or test cycles without a specific requirement. Review-only assignments still cover their entire agreed scope; do not edit.

## Verification decision
| Situation | Action |
|---|---|
| Known bug | Review and confirm material impact; narrowly reproduce only if needed or required, fix, then run focused regression and affected functional checks |
| Test passed on unchanged relevant inputs and matching environment/candidate | Reuse verifiable result; do not rerun for reassurance |
| New change or credible finding | Recheck affected scope; rerun any required candidate-bound gates |
| High-risk or required release checks | Run required integration/security/regression/acceptance checks |
| Optional reviewer available or unavailable | Self-review directly if policy allows |
| Mandatory independent reviewer | Obtain minimum required evidence; continue independent work |
| Full scope reviewed, no new actionable issues and required evidence present | Move to next delivery action |
| Failure under unchanged conditions | Follow bounded retry and alternative recovery protocol |

Never claim a check ran when it did not. No blanket test waiver, arbitrary time cap on necessary verification, or infinite search for hypothetical bugs. Keep evidence linked to revision, environment and actual output. Do not invent coverage or mutation targets unless required.

## Human communication
Routine progress, findings and logs stay in the internal journal. A requested update can be three short lines: Done / Remaining / Need from you (if any). A final report can be 2–5 short bullets: result, checks, actual ticket state and unresolved limitations. Use readable links to tickets and evidence. Include essential risks or mandatory notifications; brevity is not concealment. Do not stop after communicating if actionable authorized work remains.

## Tickets
Use the same ticket throughout. Search first. If creation is authorized, write for a human: plain-English problem, impact, expected outcome and testable acceptance criteria. See [ticket template](../templates/human-ticket.md). Machine IDs, detailed technical evidence, diagnostics and controller status stay in the appropriate structured fields or linked record.

## v16 approved coordination tools
All agents may use Slack and GitHub for assigned work without asking for routine service-use permission. Use relevant channels and threads for necessary coordination and concise agreed outcomes, not repetitive unsolicited updates. GitHub lifecycle mutations follow the existing authorized scope and governance. See `standing-authority.md`.

## v17 delivery goal
For FULL work, close assigned tickets and bring PROD up to date with the latest eligible authorized verified candidate. Before ending the queue, re-fetch issue/board status, branch refs, actual deployment identity and required checks. If eligible delivery debt remains, execute it. Keep MASTER aligned with verified PROD. Do not promote unrelated or unverified DEV changes; preserve pinned candidate and release gates. See `completion-contract.md`.

Before lengthy testing, check the shortest delivery path: real GitHub/Slack access, current board and refs, required environment/tool capabilities, existing review/release constraints and any explicit exclusions. If a ticket cannot reach closure on permitted resources, preserve its state, defer only the unavailable dependency and process eligible work. Use existing valid evidence. Every 15 active minutes (or next safe tool boundary) assess concrete delivery progress: verified fixes, publication, stage advancement, actual closure, PROD freshness. If no advance, change to a productive delivery action or investigate the limiting dependency; no arbitrary timeout on productive work, no repeated unchanged checks, no progress-only final response. A closure target counts newly verified issue AND board closures from the assigned baseline, not tests, comments or pre-closed tickets.

Apply [review-first rules](review-first.md): no cosmetic edits or optional tests; no material defect means no code/content changes, reuse valid evidence and progress.
