# Contract: Workflow Syntax and Configuration

## Workflow syntax

A job names at most one environment (FR-005):

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
```

or

```yaml
    environment:
      name: ${{ inputs.target }}
      url: https://example.com
```

| Behaviour | Rule |
|-----------|------|
| Name | string or expression; evaluated once when the job's `needs` are finished and its `if` passed, then fixed |
| Lookup | case-insensitive; the repository's environments first, then its organisation's (FR-011) |
| Unknown name | the job fails with "environment '<name>' does not exist"; nothing is created (FR-010) |
| Untrusted run (fork pull request without `pull_request_target`) | the job fails with an explanatory message; no secrets, no approval request (FR-009) |
| Branch policy does not match | the job fails with "ref '<ref>' is not allowed to deploy to '<name>'" (FR-024) |
| Held | the job is shown as blocked and is not offered to any runner (FR-007) |
| `secrets.*` | organisation < repository < environment; environment values only after release (FR-006, FR-008) |
| `vars.*` | global < organisation < repository < environment on the runner; expressions evaluated by the server (`if`, `concurrency`, `strategy`, `environment`) do not see environment variables |
| Reusable workflow caller job (`uses:`) | `environment` is not allowed on the caller, as on GitHub; jobs inside the called workflow may declare one |
| `url` | accepted and shown on the deployment; not otherwise interpreted |

## Configuration

`custom/conf/app.example.ini`, section `[actions]`:

```ini
;; Deployment environments with their own secrets, variables and protection rules.
;; Requires [audit] RECORD_OUTPUT = database. Set [audit] RETENTION_DAYS to cover your audit period.
;ENVIRONMENTS = false
```

| State | Effect |
|-------|--------|
| `false` (default) | `environment` in workflows is ignored as before; no environment secret or variable reaches any job; settings pages and API routes answer 404; existing environments and history are kept (FR-042) |
| `true` with the audit log disabled | Gitea does not start and names both settings |
| `true` | feature active |

Cron task `[cron.actions_deployments]`: enabled, `@every 1m`. Releases deployments whose wait timer ended and expires deployments waiting longer than 30 days.

No other new setting: the 24-hour re-run window, the 30-day expiry and the 30-day timer limit are fixed.
