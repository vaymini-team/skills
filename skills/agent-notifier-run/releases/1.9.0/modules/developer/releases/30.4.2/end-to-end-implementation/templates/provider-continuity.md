# Provider continuity registry and incident template

Use an existing authorized durable store, not public ticket comments or secrets. Owner approves the scope and eligible routes before use. Example placeholders are not grants.

## Registry (one row per route)

| Route ID | Provider/product | Opaque profile ID | Priority | Allowed task scope | Transfer/data policy evidence | Provider rule evidence | Cost ceiling | Tool/workspace capability | Adapter | Availability evidence/time | Reset or Retry-After |
|---|---|---|---|---|---|---|---|---|---|---|---|
| [id] | [product] | [opaque ID] | [number] | [grant ref] | [ref] | [ref] | [ref] | [ref] | [ref] | UNKNOWN | UNKNOWN |

## Incident record

- Stable task, ticket/queue, original assignment and current lifecycle stage:
- Incident ID, old provider/profile/session and owner generation:
- Observed limit kind, scope, evidence reference and observation time:
- Reset time / Retry-After (timezone-aware or UNKNOWN); verified access status:
- Current policy/authority and permitted transfer scope; stop state:
- Verified FAST selection provenance (not a new grant):
- Last durable checkpoint and recoverable dirty-work location:
- Unknown operations and reconciliation evidence:
- Eligible/excluded route IDs with reasons; persistent failed route fingerprints:
- Old owner fence evidence; successor reservation/dispatch ID, new generation:
- Chosen route, actual launch verification or deferred dependency:
- Next compliant availability check and monitoring capability (or manual fallback):
- Exact next unfinished action and independent work available:

Never put API keys, passwords, cookies, device codes, tokens or raw confidential transcripts in this record. Unknown facts stay UNKNOWN. Do not record recovery as complete until the successor or restored session actually resumes under verified ownership.
