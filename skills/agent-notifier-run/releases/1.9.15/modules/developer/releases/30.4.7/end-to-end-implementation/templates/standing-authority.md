# Standing authorization template (owner adopts once; not a live grant)

- Grant ID / owner / source / expiry and revocation mechanism:
- Project slug, exact repository, canonical policy version and digest:
- Assignment or authorized ticket set; accountable owner and integration role:
- Delivery boundary: DEV / TEST / FULL:
- Allowed routine operations (DEV edit, tests, commit, push, PR, merge, ticket update, TEST promotion, checkpoint, recovery):
- Production release mode: STANDING or MANUAL; explicit permitted production target, permitted release categories and eligible bundled ticket set:
- If STANDING: exact-candidate review and test evidence, artifact identity, risk/eligibility criteria; permitted PROD promotion, deploy, MASTER sync, ticket closure:
- Actual tool permissions and mandatory external checks/approvals; exclusions and cost limits:
- No destructive changes, privilege escalation, new spending or force-push implied:

Once adopted, agents execute all covered steps without asking again. Record derived candidate-specific release evidence, never impersonate a human approver. Explicit read-only or limited assignments, revoked grants and stricter repository rules prevail.

## Standing service-use approval (v16)
- Slack and GitHub: owner-approved for all agents for assigned work; no separate routine service approval required.
- Authorized Slack workspace/channel/thread mapping and GitHub repository/project mapping:
- Task-scoped writes, required coordination and release boundaries; current tool access and restrictions:
- Approval reference: owner instruction granting all LLMs Slack/GitHub use. Record current source and revalidate on recovery; no new account, connector, or privilege is created.
