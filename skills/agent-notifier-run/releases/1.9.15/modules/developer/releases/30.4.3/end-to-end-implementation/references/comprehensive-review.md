# Comprehensive review and fix-to-convergence protocol (v7)

## Scope and evidence
Identify the original request, target revision/diff, acceptance conditions and authorized review boundary. Create a coverage ledger of relevant components and risk areas; include callers/dependencies, configuration/data, edge/error paths, tests and integration where applicable. Track each area as pending, inspected, recheck or inaccessible, with method and evidence. Do not claim coverage of unseen material. Review-only is read-only; fix-and-review requires explicit edit authority.

## Review loop
1. Inspect the next unreviewed area or investigate a credible lead. Reproduce where feasible; distinguish confirmed defect from hypothesis. Capture unique finding ID, location, severity, impact, evidence and revision. Do not report it as the final answer yet.
2. Continue the remaining scope even if a critical defect or failing test is found. If an urgent safety issue requires immediate authorized containment or notification, do so, then continue safe work. Do not suppress mandatory escalation.
3. For read-only reviews, accumulate all confirmed findings and investigate remaining leads. Do not edit. A known defect does not block completion of the review itself.
4. For authorized fixes, resolve confirmed material in-scope defects or unmet required behavior, add only necessary regression checks, verify the fix and integrated behavior, mark affected review areas for recheck and continue. Do not fix unrelated findings without authority.
5. Conduct a meaningful final coverage reconciliation (and affected-path re-review after fixes). If new material in-scope defects or unexamined areas remain, loop. Stop when every applicable area has been examined, credible leads have been resolved or explicitly bounded, and the final pass yields no additional material actionable findings. Do not repeat unchanged checks indefinitely or promise bug-free software.

## Completion evidence
Record scope/revision, methods, coverage ledger, unique findings and their disposition, unresolved uncertainties, inaccessible areas, tests actually executed and limitations. A read-only review may finish with confirmed open findings after full coverage; a fix-and-review assignment cannot claim success with required unresolved defects or missing mandatory checks. If coverage is blocked, use the blocker-resolution protocol, finish independent areas, then disclose the specific unreviewed area and external prerequisite. Consolidate findings by severity in the final report or when explicitly asked; answering a progress request does not end the parent task.

## Controller integration
Host tracks whether the assignment includes a required review and independently verifies the coverage evidence against the approved scope and revision. Set `review_required=True` and `review_completion_verified=True` only after this contract is met. An agent's “no further issues” statement is not independent evidence. Keep the coverage ledger and findings in the same durable task journal; no new ticket or public progress messages are required. Reconcile stale review evidence on recovery.

For full-lifecycle delivery, when effective policy permits self-review, the accountable agent performs this protocol as SELF without requesting or waiting for optional reviewers and proceeds through all authorized stages. See [ticket closure ownership](ticket-closure-ownership.md).

FAST: use one comprehensive self-review with targeted rechecks after meaningful changes, not four reviewers or repeat reviews of unchanged evidence. Retain mandatory candidate-bound checks and required independent review. See [lean delivery](fast-delivery.md).

FAST v22: [review before edits or testing](review-first.md). Record minor nonblocking observations without polishing code; existing valid acceptance evidence is sufficient, subject to required gates.
