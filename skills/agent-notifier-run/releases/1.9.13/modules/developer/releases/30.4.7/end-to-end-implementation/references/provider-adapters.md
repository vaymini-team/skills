**v18:** Use `controller.execution.decide_execution` for active project dispatch; older entry-point descriptions are internal compatibility layers. Apply the mandatory final queue gate and nonblocking [operating cadence](operating-cadence.md).

# Provider-neutral host adapters

Native skill installation and features vary by product, version and account. Consult the host's current official instructions; no native support is assumed. Use the entire skill folder where Agent Skills is supported; otherwise paste BROWSER-PROMPT.md in persistent instructions or attach the package and explicitly invoke SKILL.md.

| Host | Execution approach |
|---|---|
| ChatGPT / ChatGPT Work | Native skill if available; otherwise persistent prompt/task attachment. Work may have action tools; use only actual permissions. |
| ChatGPT browser, Claude browser, Gemini browser, DeepSeek chat | Standalone browser prompt. Use available repository/browser tools only; no assumed shell or new-chat creation. |
| Claude Code, Codex CLI/IDE, Gemini CLI | Native skill where supported, or persistent agent instructions referencing SKILL.md; use actual shell/edit/Git/test tools. |
| Codex web / other hosted coding agents | Native skill or task prompt as supported; verify sandbox, remote write and test access separately. |
| Agent Notifier or other supervisor | Optional controller contract, schema validation, durable checkpoints and actual ownership enforcement. |

No host may promise a new chat, background work, quota reset, terminal access or durable checkpoint unless it has that capability. Chat-only delivery is a usable artifact or exact instructions with honest execution limitations. If a provider's conversation is locked, manual fallback is a new chat with the recovery record and original assignment. Do not assume cross-session memory is sufficient.


## v13 startup speed gate
For each standalone interactive session ask **How fast do you want to go?** before undertaking the task only if the user has not already supplied a verified current answer. Managed assignments use the inherited verified selection. FAST activates the full existing workflow; other responses have no defined execution policy and wait. Do not repeat the question inside the active session. Verified automatic rollover of the same active assignment may inherit FAST; standalone manually opened sessions ask only if no verified current answer exists; managed assignments inherit the verified selection. Persist the selection evidence and task/session binding; no selection may expand authority. For controller dispatch use `controller.startup_policy.decide_session` before the existing recovery/lifecycle planner; older APIs remain underlying compatibility helpers, not startup entry points. Host must implement the actual question, user-response capture and trusted rollover verification.


## v14 provider continuity
Use `controller.execution.decide_execution` as the current reference entry; the v13 startup API is an underlying compatibility entry. The host supplies verified limit observations and a current authorized route registry, preserves state, fences and reserves a single successor, and checks actual restored access before resuming. See `provider-failover.md`. Automatic same-task failover preserves verified FAST; a manually opened fresh session asks again. The planner does not execute live actions.

## v15 lean FAST harness behavior
Codex, Claude Code, Antigravity and DeepSeek Harness must load the core skill or standalone browser prompt using their actual supported instruction mechanism. The same FAST rules apply regardless of provider. Do not configure optional four-reviewer panels, repeated review or test loops, or frequent approval prompts. A harness adapter should dispatch the next action, reuse valid evidence and keep routine status internal; report in short plain English and create human-readable tickets when authorized. See [lean delivery](fast-delivery.md). Host-mandatory tools, permission gates and stricter project policy remain binding. The skill does not install or modify host settings.

## v16 Slack and GitHub
All providers/harnesses have standing owner approval to use Slack and GitHub for assigned work. Use available authenticated tools without repeated service-use authorization prompts; actual access and scoped mutations remain governed. Do not install integrations, expose secrets or bypass mandatory permissions automatically.
