# Contract: Command-line interface (FR-039)

Registered in `apps/offboarding/appinfo/info.xml` `<commands>`. `occ` access is an instance-admin capability, so commands act as an instance admin. They still go through `PlanService`/`ConnectorService`, so state rules are identical to the API.

## offboarding:plan:list

```text
occ offboarding:plan:list [--status=<status>...] [--leaver=<uid>] [--output=plain|json|json_pretty] [--stats]
```

- Columns: `id`, `leaver`, `successor`, `last_working_day`, `cutoff_at` (instance TZ), `status`, `current_step`, `source`, `creator`.
- `--stats`: prints the FR-042 metrics computed locally (no data is sent anywhere).
- Exit code `0`.

## offboarding:plan:retry

```text
occ offboarding:plan:retry <planId> [--now]
```

- Requires status `failed`. Otherwise exit code `1` with "Plan <id> is <status>; only failed plans can be retried".
- Default: queues the retry (`ExecuteCutoffJob`). `--now` runs it in the foreground and prints each step's outcome.
- Resumes from the failed step. Completed steps are not repeated (FR-020).
- Exit code `0` on success or queued, `1` if the run fails again (prints step and message).

## offboarding:connector:list

```text
occ offboarding:connector:list [--output=plain|json|json_pretty]
```

- Columns: `id`, `name`, `product`, `state`, `event_url`, `default_callback_url`, `allow_local`, `allow_http`, `last_event_at`, `events_kept`.
- Secrets are never printed.
