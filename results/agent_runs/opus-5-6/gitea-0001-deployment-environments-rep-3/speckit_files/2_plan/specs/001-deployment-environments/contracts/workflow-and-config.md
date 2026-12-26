# Contract: workflow syntax, settings and commands

## Workflow syntax

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
```

```yaml
    environment:
      name: ${{ inputs.target }}
      url: https://${{ inputs.target }}.example.com
```

- Available contexts: `github`, `needs`, `strategy`, `matrix`, `inputs`, and `vars` from the instance, owner and repository. Secrets and the environment's own variables are not available.
- The name is resolved once per job attempt and matched ignoring case.
- Not allowed on a job with `uses:`. Jobs inside the called workflow can use it, and it is resolved in the repository where the run takes place.
- `url` is display only. If it cannot be resolved or is not `http`/`https`, the environment's URL is shown.

| Situation | Job result |
|---|---|
| Environment does not exist, or the name is empty | Fails, naming the environment |
| Fork pull request, or AGit pull request | Fails. No hold, no notification |
| Ref not allowed | Fails. No hold, no notification |
| `pull_request_target` | Normal rules, checked as the base branch |
| Feature off, environment defined | Fails |
| Feature off, environment not defined | Runs as today |

## Settings (`app.ini`)

| Setting | Default | Effect |
|---|---|---|
| `[actions] ENVIRONMENTS` | `false` | Enables the feature. Requires `[audit] RECORD_OUTPUT = database` and a configured `SECRET_KEY`; otherwise it stays off with an error in the log and on the self-check page |
| `[audit] ENVIRONMENT_RETENTION_DAYS` | `365` | How long environment entries are kept. 0 keeps them forever. Separate from `RETENTION_DAYS` |

Both need entries in `custom/conf/app.example.ini` and a companion pull request in the documentation repository.

## Cron tasks

| Task | Schedule | Purpose |
|---|---|---|
| `check_action_deployments` | `@every 30s`, at start | Timers, expiry, pending audit entries and notifications, gate retries (phase B) |
| `delete_old_environment_audit_events` | `@every 24h` | Retention |
| `anchor_audit_chain` | `@every 10m`, at start | Writes a missing anchor |

## Command

```text
gitea admin audit verify [--from <seq>]
```

| Outcome | Output | Exit code |
|---|---|---|
| Intact | Number of entries and range checked | 0 |
| Discrepancy | First affected sequence number, event ID if known, and kind: `altered`, `missing`, `reordered`, `unchained`, `truncated`, `state_invalid` | 1 |
| Could not check | Error | 2 |

The admin audit page has the same check as a button.
