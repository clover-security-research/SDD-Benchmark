# Contract: occ Commands (FR-056)

Registered in `apps/offboarding/appinfo/info.xml` `<commands>`. All commands extend `OC\Core\Command\Base`, so they support `--output=plain|json|json_pretty`. Their actions are audit-logged with actor `occ`.

## `occ offboarding:plan:list`

```text
Options:
  --status=STATUS      Filter: scheduled|in_handover|executing|completed|cancelled|failed (repeatable)
  --leaver=UID         Filter by leaver
  --limit=N            Default 100
  --output=FORMAT
```

Plain output is a table with these columns: `ID | Leaver | Successor | Last day | Cutoff (instance TZ) | Status | Step | Source`. JSON output is an array of `OffboardingPlan` objects (see [ocs-api.md](./ocs-api.md#types)). Personal summaries only show count and size.

Exit code: `0`.

## `occ offboarding:plan:retry <planId>`

This queues a `CutoffJob` that resumes at the failed step (FR-035). With `--now`, the job runs in the current process, which is useful for large homes on instances with short cron limits.

| Exit code | Meaning |
|---|---|
| `0` | queued, or completed with `--now` |
| `1` | plan not found |
| `2` | plan not in `failed` state |
| `3` | `--now` run failed again (the reason is printed) |

## `occ offboarding:connector:list`

The output columns are: `ID | Name | Product | State | Event URL | Default callback | Last event (time, status)`. Secrets are never printed.

Exit code: `0`.
