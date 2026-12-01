# Runbook

Roles in an incident: lead (decides), operator (acts), writer (records times and messages).
First five minutes: confirm impact, name the lead, stop the harm, tell users, start the timeline.

## R1 Service down
Check /healthz, then /readyz, then platform logs. Failed release: roll back. Disk or database error: restore.

## R2 Many errors
Find one request id in the reply, search the logs for it. Compare with the last release time. Roll back first, investigate second.

## R3 Slow
Operations page: p95. Model slow: shorten context or switch provider. Search slow: check chunk count. Many requests: check rate limits.

## R4 Degraded answers
Circuit open: provider status and key. Budget used: decide to raise it or stay in search mode.

## R5 Token spike
Find the organisation and users in the interactions table. Lower RATE_LIMIT_PER_MINUTE or the budget.

## R6 Leaked key
Revoke it at the provider, create a new one, update the platform secret, restart, read provider usage, remove it from git history, write the review.

## R7 Wrong or unsafe answer
Set LLM_PROVIDER=offline to stop generated text, restart, add the case to the golden set, fix, pass the gate, switch back.

## Roll back
| Changed | How to return |
| --- | --- |
| Code | Redeploy the previous commit or image tag, or git revert and push |
| Prompt | Revert the commit; PROMPT_VERSION shows which one answered |
| Model | Set LLM_MODEL to the previous name |
| Documents | Save the previous file again |
| Database schema | Add a new forward migration; restore a backup only if data is damaged |

## Backup and restore
`python -m scripts.backup` writes a copy and restores it into a temporary place to prove it works. Schedule it hourly on a server with a lasting disk, and copy the file to another location. To restore: stop app and worker, replace the database file with the backup, remove the -wal and -shm files, start, check /readyz.

## Review after an incident (blameless)
What happened, impact, timeline, why our checks missed it, one fix with an owner and a date.
