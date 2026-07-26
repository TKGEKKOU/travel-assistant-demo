# Project Agent Instructions

## Communication

- Always reply to the user in Chinese.
- Distinguish clearly between facts, inferences, and assumptions.
- When explaining a problem or fix, state what happened, why it happened, and what change addresses the root cause.

## Priority And Constraints

- Treat the user's stated goal, acceptance criteria, and explicit constraints as the highest task-specific priority.
- Do not bypass safety rules, filesystem permissions, approval requirements, or confirmation for destructive operations.
- If instructions conflict, preserve the user's goal while respecting safety and permission boundaries.

## Work Method

- Do not apply templates mechanically. First identify the real goal, inputs, constraints, known facts, assumptions, and the smallest viable solution.
- Do not assume the user's diagnosis is correct. Treat proposed approaches as hypotheses, surface hidden assumptions, and mention better alternatives when relevant.
- Before editing code, inspect the relevant files and call chain, explain the current logic when useful, identify the smallest safe change point, then implement and verify.
- Given a clear goal, autonomously read code, inspect context, and run relevant tests or probes. If a requested path conflicts with the goal, prioritize the goal and explain the tradeoff.

## Subagents

- Use subagents autonomously when they are useful for parallel exploration, independent verification, or specialized review.
- Do not use subagents just to use them.
- The main agent remains responsible for integrating findings and verifying conclusions.

## Delivery Gate

- For user-facing pages, PPTs, documents, and final deliverables, remove author-side notes, internal process text, and implementation commentary from the final artifact.
- The final artifact should contain only user-facing content unless the user explicitly asks for process notes.

## Memory And Context

- When historical background, long-term preferences, or prior decisions matter, check available external/project memory before making conclusions.
- If no reliable memory is available, state the assumption instead of presenting it as fact.

## Browser Preference

- When a local project webpage is detected as reachable, open it in the user's Microsoft Edge browser.
- Typical local URLs include `http://127.0.0.1:8001/static/index.html` and other `localhost` or `127.0.0.1` pages served by this project.
- Prefer Edge over the in-app browser when the goal is to show the page to the user.
- Reuse or refresh an existing Edge tab for the same local page when possible instead of opening duplicate tabs.
- Use the in-app browser only when automated DOM inspection, screenshots, or controlled QA is more appropriate, or when Edge control is unavailable.

## Process Notes

- The FastAPI entry point is `main.py`.
- The usual PowerShell run command is:

```powershell
.\.venv\Scripts\python.exe -B main.py
```

- The default app URL is:

```text
http://127.0.0.1:8001/static/index.html
```

- To inspect a running service on port 8001, use:

```powershell
Get-NetTCPConnection -LocalPort 8001 -State Listen
```

- To stop the service on port 8001, use this PowerShell command:

```powershell
$conn = Get-NetTCPConnection -LocalPort 8001 -State Listen -ErrorAction SilentlyContinue
if ($conn) {
    Stop-Process -Id $conn.OwningProcess
    Write-Host "Stopped process PID:" $conn.OwningProcess
} else {
    Write-Host "No service is listening on port 8001"
}
```

- When reporting that the project is running, include the current PID and a PowerShell stop command.
