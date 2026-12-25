# Companion change: configuration cheat sheet

Text for https://gitea.com/gitea/docs, prepared for T087 and T115. It is not submitted yet.

## Actions (`actions`)

- `ENVIRONMENTS_ENABLED`: **false**: Enable deployment environments with their own secrets, variables and protection rules. Requires `[audit].RECORD_OUTPUT = database`. Before enabling it, check existing workflows: the `environment` key of jobs was ignored so far, but now a job fails if its environment does not exist. A run that waits for approval, for up to 30 days, keeps occupying its workflow-level concurrency group. The addresses of external gates are restricted by `[security].ALLOWED_HOST_LIST`. Instance administrators can bypass the rules of a held deployment with a reason, which is always recorded.

## Audit (`audit`)

- `ENVIRONMENT_RETENTION_DAYS`: **400**: Days to keep the events of deployment environments, 0 keeps them forever. `gitea admin audit verify` detects changed or missing ones. Events recorded before `[security].SECRET_KEY` was changed can no longer be verified.

## Cron - Check held deployments (`cron.check_held_deployments`)

Releases deployments whose wait time is over, expires those nobody decided about, and asks external gates. Only registered when `[actions].ENVIRONMENTS_ENABLED` is set.

- `ENABLED`: **true**: Enable this task.
- `RUN_AT_START`: **true**: Run the task when Gitea starts.
- `NOTICE_ON_SUCCESS`: **false**: Create a notice when the task succeeds.
- `SCHEDULE`: **@every 10s**: Cron syntax for the schedule. A longer one delays deployments.
