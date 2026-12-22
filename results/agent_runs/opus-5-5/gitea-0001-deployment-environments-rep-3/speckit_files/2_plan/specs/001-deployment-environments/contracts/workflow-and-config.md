# Contract: Workflow Syntax, Runner Payload and Configuration

## Workflow syntax (GitHub-compatible)

```yaml
jobs:
  deploy-prod:
    runs-on: ubuntu-latest
    environment: production            # short form
  deploy-dyn:
    needs: plan
    environment:
      name: ${{ needs.plan.outputs.env }}   # resolved when the job is about to run
      url: https://example.com             # accepted, not used in this version
```

- The key is allowed only on jobs that have steps. On reusable-workflow caller jobs (`uses:`) it is already rejected by `validate.go`.
- Expression context for `name`: `github`, `inputs`, `vars` and `needs`. Secrets, `env` and `matrix` are not available. A matrix job may use `${{ matrix.x }}` because matrix values are substituted when the job is expanded.
- The name is matched case-insensitively: first the run's repository, then its organisation.
- Results:

| Situation | Job result | Summary shown on run page |
|-----------|-----------|---------------------------|
| Feature disabled | Runs as today; key ignored | — |
| Name empty or not found | Failure | `Environment "<name>" not found` |
| Ref not allowed | Failure | `Branch or tag <ref> is not allowed to deploy to environment "<name>"` |
| Rejected / gate timeout / expired / environment deleted | Failure | Reason + who/what decided |
| Run cancelled while waiting | Cancelled | — |

## Runner payload (`runnerv1.Task`)

The protocol does not change. Only an `approved` deployment of a run that is not a fork pull request affects the payload:

- `Secrets`: environment secrets are merged on top of `GetSecretsOfTask(...)`, so environment values win.
- `Vars`: environment variables are merged on top of `GetVariablesOfRun(...)`, so environment values win.
- No other job of the run receives them.

## Configuration (`custom/conf/app.example.ini`)

```ini
[actions]
;; Enable deployment environments: per-environment secrets/variables and protection rules
;; (required reviewers, wait timers, branch/tag policies, external gates). Experimental.
;ENABLE_ENVIRONMENTS = false

[cron.actions_deployment_protection]
;; Releases deployments whose wait timer elapsed, retries external gate deliveries,
;; and rejects deployments whose gate timed out or that waited for 30 days.
;ENABLED = true
;RUN_AT_START = true
;NOTICE_ON_SUCCESS = false
;SCHEDULE = @every 15s
```

The configuration cheat sheet in the documentation repository needs a matching companion PR, as `docs/development.md` requires.
