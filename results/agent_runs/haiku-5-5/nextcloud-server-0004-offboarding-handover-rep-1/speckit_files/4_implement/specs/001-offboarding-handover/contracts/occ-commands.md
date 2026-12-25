# Contract: Command-line Tools

**Scope**: FR-064. Administrators list plans and connectors and retry a failed plan from the command line. Commands are `occ` commands in `apps/offboarding/lib/Command/`, registered in `appinfo/info.xml`.

## `occ offboarding:plan:list`

Lists plans.

| Option | Default | Meaning |
|--------|---------|---------|
| `--status=<status>` | all | Filter by status (FR-003). Repeatable. |
| `--output=<table\|json>` | `table` | Output format. |

Output columns: `id`, `leaver`, `successor`, `last_working_day`, `cutoff_at`, `status`, `failed_step`, `source`.

Exit code `0` on success.

## `occ offboarding:connector:list`

Lists connectors.

| Option | Default | Meaning |
|--------|---------|---------|
| `--output=<table\|json>` | `table` | Output format. |

Output columns: `id`, `name`, `hr_product`, `state`, `event_url`, `default_callback_url`. The secret is never printed.

## `occ offboarding:plan:retry <planId>`

Retries a `failed` plan from the failed step (FR-027). Completed steps are not repeated (User Story 3, AS 7).

| Result | Exit code |
|--------|-----------|
| Run completed | `0` |
| Run failed again; plan `failed`, failed step printed | `1` |
| Plan not found | `2` |
| Plan not in `failed` state | `3` |

Permissions: the command runs as the system, so it needs no user permission check. It is an administration tool on the server, not an API. The same audit entries as a UI retry are written (FR-062), with the actor recorded as `occ`.
