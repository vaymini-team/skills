# Practical execution (v30)

## Startup — no installation campaign
Read only the active `SKILL.md` and adopted policy. Print version; ask speed only if no verified answer has already been supplied. On Windows use the installed root (not the repository or a guessed historical folder):

```powershell
$skillRoot = Join-Path $HOME '.agents\skills\end-to-end-implementation'
# Adjust to the actual loaded skill root if different.
& (Join-Path $skillRoot 'verify-installation.ps1')
```

If script execution is restricted, respect that restriction; use an existing permitted interpreter or native hash commands instead. Example with a verified interpreter absolute path: `& $pythonExe (Join-Path $skillRoot 'controller\installation.py')`. Both checks print a single result. Python integrity checking uses only its standard library. Do not install Python, jsonschema, or run the package's test suite for normal pickup. If neither verifier is supported, record verification as unavailable and reconcile actual loaded files/policy before affected writes. Package integrity is not authorization. Retain a receipt for this unchanged installation/session; recheck after changes, recovery or mixed-path evidence.

## Ticket action, not a new campaign
At pickup obtain current ticket/board state, exact four refs, authorized ownership, existing PR heads and targets, original outstanding criteria, approvals and environment. Check whether the code is already integrated. If a ready PR is the missing delivery step, integrate it safely via DEV, verify the exact new head, proceed to TEST/PROD under current gates. If the PR is unready, fix the real missing criterion, not every conceivable defect. For an existing superseded PR, verify inclusion and record disposition using authorized operations. No duplicate PR, direct TEST patch or blind side selection. A legitimate acceptance-only ticket must meet its own current approved criteria; do not invent an implementation commit. Do not close product work as FULL if a required change remains unintegrated. Source-only closure needs explicit approval and accountable open debt as before.

## Short reads and fewer tool calls
Use available authenticated routes once verified. For Git refs request only the four branch names. With authorized GitHub CLI use `gh pr list --repo OWNER/REPO --state open --json number,title,headRefName,baseRefName,isDraft,updatedAt --limit 30` and narrow to the active ticket/PR. For a known issue use `gh issue view NUMBER --repo OWNER/REPO --json number,state,title,updatedAt`; read body or recent comment only for a missing criterion. Cache current evidence with source/revision/stamp. Do not fetch duplicate rendered HTML and markdown when one representation is enough. When raw output is necessary capture to an approved redacted local file, project or page with the bundled utilities before reading into context. If a connector has no pre-filtering, use a permitted CLI/browser alternative or smallest targeted page; don't claim post-hoc filtering saved tokens.

## Actual action boundary
A trusted harness should call `decide_execution`, `execute_cycle`, `run_slice`, direct-work and evidence-read guards, not just verify the installation. The dedicated existing-PR action needs `read_existing_pr_evidence` and the same expected-head, scope, review, checks, owner-fence and publication guards as other Git writes. Host must verify actual post-merge result before promotion. In unmanaged agent mode these are executable instructions, not automatic interception: immediately before each edit/test confirm the code review, actual material finding or missing criterion and authorized scope; before publishing verify refs and merge evidence; before closure re-read requirements and issue/board/PROD evidence. Record receipt and continue, not a terminal report. For genuine approvals group only after independent work is exhausted. Use standing Slack authority where supported, handle actual tool confirmation honestly and never turn a Slack failure into a development pause.
