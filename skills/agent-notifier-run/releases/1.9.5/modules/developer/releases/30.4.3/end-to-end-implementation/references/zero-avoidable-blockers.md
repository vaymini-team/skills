# Zero avoidable blockers — v12

This is the normal execution policy for assigned work, not permission to bypass protections. A task may be deferred only after actual restrictions or evidenced exhaustion; never treat a controller label, missing fact, or failed method as proof of impossibility.

| Failed prerequisite | First recovery action | Preserve |
|---|---|---|
| Policy identity or version | Locate owner-adopted canonical policy and effective overlay; verify version/digest | No invented adoption or silent downgrade |
| Standing authority | Find current grant and reconcile scope against actual permissions | No permission expansion; explicit revocation binding |
| Ownership | Inspect board, assignment, claim and fencing record | No stolen or duplicate claims |
| Branch mapping | Inspect actual refs and approved mapping | No unauthorized branch creation/deletion |
| Board DEV write | Re-fetch item and mapping; repair permitted update | No development before confirmed pickup; independent work allowed |
| Integration owner | Find designated owner or follow authorized assignment procedure | No self-appointed authority |
| Workspace or dependencies | Inspect dirty state, reconcile safely, repair permitted setup | No lost changes, spending or unauthorized installs |
| Missing reviewer / review evidence | Resolve effective policy; self-review when allowed, default zero optional wait | Required independent approvals remain |
| Missing test/candidate evidence | Generate required evidence; fix failures in DEV and retest | Exact approved candidate, no fabricated results |
| Missing deployment or closure confirmation | Read actual deployed revision, issue and board; reconcile outstanding steps | No duplicate uncertain mutation |
| Context/checkpoint loss | Reconstruct from existing authorized task/Git evidence; recover session | Same parent, fenced predecessor, revalidated authority |
| Tool or environment failure | Use materially different permitted method; verify effects | No access or quota evasion |

## Execute, do not announce
1. Identify exact failure, affected debt and last confirmed state. Journal uncertain mutations first.
2. Discover and verify a permitted remedy. Run it now if available. Re-observe actual effects before retrying the original action.
3. Persist failures keyed by method, target and relevant evidence/conditions. Default at most three unchanged attempts total; do not manufacture new keys to evade the limit. New evidence or distinct viable methods can justify another route.
4. Complete independent authorized actions and eligible tickets; retain deferred debt. Revisit after an observed change. Never idle while viable work remains.
5. If no viable routes are known, investigate. If none remain after investigation, record exact external prerequisite, exhausted routes and independent-work check. Report/suspend only when truly necessary. A hard platform limit may preclude recording; use existing durable checkpoint.

## Host decision contract
`controller.recovery_policy.decide_next` wraps existing governance. `DISCOVER_RECOVERY` means discover actual permitted routes, `EXECUTE_RECOVERY_STEP` means perform the selected host-verified method, `INSPECT_ACTIVITY` means read-only activity reconciliation, `CONTINUE_OTHER_WORK` means dispatch eligible independent work, and `DEFER_EXTERNAL` requires independently verified exhaustion and precise prerequisite. These decisions do not execute or create permissions. The host must provide trusted route evidence, deduplicate, persist counters and fence ownership. All actual writes still pass operation-specific gates. If there is no host adapter, perform this protocol with available tools, not fake effects or background activity.

**v19 execution rule:** Do not emit a terminal response or progress update on detecting a blocker. Execute the next diagnostic, repair, alternative or independent action immediately. Recovery decisions are executable requests to the host, not user-facing updates. Only a genuinely exhausted external dependency or actual execution limit permits suspension.
