# Contract: Workflow Syntax and Configuration

## Workflow syntax

```yaml
jobs:
  deploy:
    environment: production
  deploy-eu:
    environment:
      name: ${{ inputs.target }}
      url: https://eu.example.com
```

| Rule | Behaviour |
|---|---|
| Contexts for `name` | `github`, `gitea`, `needs`, `strategy`, `matrix`, `vars`, `inputs` |
| Matching | trimmed, ignores letter case |
| `url` | optional; falls back to the environment's URL if it is invalid or needs runner-only contexts |
| Jobs with `uses:` | `environment` is not allowed, as today; declare it inside the called workflow |
| Reusable and organisation-provided workflows | the environment is looked up in the repository where the run takes place |

## Failure messages

Shown in the job summary.

| Case | Message |
|---|---|
| Unknown environment | `Environment "prodution" does not exist in this repository. An administrator can create it under Settings → Environments.` |
| Empty or unresolvable name | `The environment name of job "deploy" could not be determined: <error>` |
| Feature off, environment exists | `Environment "production" is defined, but deployment environments are disabled on this instance.` |
| Branch policy | `Branch "feature/x" is not allowed to deploy to environment "production".` |

## Precedence

- Secrets: environment, then the secrets the job would have without an environment.
- Variables: environment, repository, owner, global.
- Runs from fork pull requests receive no environment secrets or variables. `pull_request_target` runs are not affected.

## Configuration

```ini
[actions]
;; Allow deployment environments with protection rules.
;; Requires [audit] RECORD_OUTPUT to be enabled, otherwise this setting has no effect.
;ENVIRONMENTS = false

[audit]
;; Days to keep "actions:environment" events, independent of RETENTION_DAYS. 0 keeps them forever.
;ENVIRONMENT_RETENTION_DAYS = 365

[cron.process_deployments]
;ENABLED = true
;SCHEDULE = @every 30s

[cron.delete_old_environment_audit_events]
;ENABLED = true
;SCHEDULE = @midnight

[cron.verify_environment_audit_events]
;ENABLED = true
;SCHEDULE = @midnight
```

If `ENVIRONMENTS = true` while audit recording is disabled, startup logs an error that names both settings, and the admin configuration page shows the feature as inactive with the reason.
