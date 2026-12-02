**v18:** The [operating cadence](operating-cadence.md) requires regular Slack updates and meaningful verified commits. The final FULL gate checks original ticket scope, current production and MASTER, and recognizes verified newer releases. No routine user-chat interruptions.

# Completion contract

COMPLETE requires every applicable condition below, not merely a clean tree or commit.

- Original observable requirements implemented with real wiring and integration, no placeholder substitution.
- Original required items must be VERIFIED; N/A is permitted only for non-required items or an explicitly authorized scope amendment. No TODO, DOING or BLOCKED requirement concealed as future work.
- Required regression, integration, live and security checks executed and evidenced on delivered revision or demonstrably equivalent state. Reopen stale checks after relevant changes. No required failure or unavailable check counted as passing.
- Final workspace/diff/branch checked; intended changes present, unrelated changes preserved. No missing authorized publication step.
- Required authorized commit, push, PR, merge, closure and deployment confirmed in actual target state, only where separately within scope. No unrequested delivery actions.
- Disclose pre-existing failures, unrun optional checks, assumptions and remaining risks; mandatory requirements cannot be waived unilaterally.

If local implementation passes but live acceptance or required delivery is missing, report local state separately and overall BLOCKED/WAITING_APPROVAL/INTERRUPTED. A chat-only patch requested as an artifact can be complete as an artifact; implementation execution is unverified. For a standalone commit/review/test request, completion is the explicit bounded outcome.

Terminal summary: task ID, outcome state, requirements/evidence, actual tested revision, commit/remote state, tests not run, outstanding requirements, exact prerequisite or resume action if incomplete. Do not finish with a plan if any authorized required action remains possible.

## Governed project completion
Compare ledger against the original approved acceptance set, not a self-selected subset. Record policy identity, ticket stage and assignment boundary. A DEV- or TEST-limited assignment may be COMPLETE at that boundary with evidence; never mark the ticket CLOSED. Full release completion requires exact candidate approval, actual production deployment and verification, actual MASTER alignment, and authorized confirmed closure. Use [global policy](../GLOBAL-DEVELOPMENT-POLICY.md) and [release promotion](release-promotion.md).

## Review completion and blocker exhaustion (v7)
Apply [comprehensive review](comprehensive-review.md) to every requested review. A first finding is not a completed review. For read-only review, completion is verified coverage with consolidated findings, not zero existing defects. For fix-and-review, resolve required in-scope defects and recheck affected paths until the final meaningful pass finds no additional actionable issues. Explicitly disclose residual uncertainty and unavailable checks. Do not treat review-only findings as permission to edit. Before BLOCKED, document the root cause, attempted permitted remedies, independent work completed, remaining external prerequisite and why no further actionable work exists. No unsolicited routine user-chat progress reports; post scheduled Slack updates separately.

Full ticket closure must follow [ticket closure ownership](ticket-closure-ownership.md). Self-review fallback is permitted only under verified optional-independent-review policy; a required review is never waived. Confirm actual same-ticket CLOSED status after authorized close; closure is not equivalent to a request or response.


**v9 standing authority:** An adopted grant covers all scoped routine steps without a new request. For releases, verified standing authorization may satisfy the exact candidate/target approval gate; mandatory manual approval remains mandatory if required by actual policy. Revalidate grant and evidence on recovery, never fabricate or widen permissions. See `standing-authority.md` (in references/).

## Primary end goal — close tickets and keep PROD up to date

**FAST exists to close assigned tickets and deliver the latest eligible changes to verified production.** For FULL assignments, actively drive the same ticket through DEV, TEST, PROD, MASTER synchronization and confirmed issue/board closure. Do not stop at a commit, merge, successful test or release-ready report. After each closure, take the next eligible assigned ticket.

At delivery and before finishing a FULL queue, re-fetch actual ticket/board state and the DEV, TEST, PROD and MASTER refs; verify the deployed production revision/artifact and required smoke checks. Reconcile outstanding authorized changes against the latest eligible release candidate in the assigned scope. If PROD is behind, finish integration, necessary checks and authorized promotion, verify deployment, synchronize MASTER and complete eligible closures. Reuse valid evidence and avoid additional optional review/testing cycles. A branch update alone is not a deployment.

“Latest” means the newest release-ready, authorized, verified candidate for the agreed ticket/queue scope, not blindly the moving DEV tip. Pin each candidate; do not include unrelated, untested or unapproved changes, roll back a newer release, or take other owners' tickets. New in-scope eligible changes discovered before the final check become remaining delivery work; do not expand a finite assignment into endless monitoring. Explicit DEV/TEST-only or read-only assignments retain their narrower boundary and must not release or close tickets outside it. If production cannot be verified or brought current through permitted actions, report the exact remaining gap, not full completion. Honor explicit stops, required release gates and actual permissions; no routine reauthorization.
