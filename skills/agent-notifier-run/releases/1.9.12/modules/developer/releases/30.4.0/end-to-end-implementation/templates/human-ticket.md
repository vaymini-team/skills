# Human-readable ticket template

Before creation: confirm authority, search existing tickets, and reuse a matching ticket. Set normal project priority and ownership fields only where authorized.

## Copyable template

**Title:** [Plain-English problem or outcome]

**Problem:** [What happens now and why it matters. For a bug, include short reproduction steps if known.]

**Expected outcome:** [What should happen instead.]

**Acceptance criteria:**
- [Observable behavior a human can verify.]
- [Relevant regression or integration outcome.]

**Technical notes / evidence (optional):** [Short relevant detail and links. Label unverified causes as hypotheses. Do not paste raw logs or machine state.]

## Example (illustrative, not a real ticket)

**Title:** Agent requests stay queued when a browser session expires

**Problem:** A development request can remain in the queue after its chat reaches the conversation limit. Work stops and the ticket stays open until someone intervenes.

**Expected outcome:** The agent resumes the same request using its saved progress when a supported session is available.

**Acceptance criteria:**
- An expired conversation is detected without marking the task complete.
- A replacement session resumes the original ticket and does not duplicate unfinished operations.
- If no permitted session is available, the task remains recoverable and its status is accurate.

Keep ticket text short, understandable and specific; add only the detail needed to reproduce or verify the result.
