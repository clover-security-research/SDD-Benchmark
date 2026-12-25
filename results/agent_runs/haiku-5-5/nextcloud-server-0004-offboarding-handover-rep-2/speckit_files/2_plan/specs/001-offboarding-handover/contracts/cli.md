# Contract: command-line tools

**Feature**: `001-offboarding-handover` | **Covers**: FR-050, US8 scenario 6 | **Plan**: [../plan.md](../plan.md)

Commands are registered by the offboarding app and run through `occ`. They follow the output conventions of existing `occ` commands: a table by default, and `--output=json` for machine-readable output. Errors go to stderr with a non-zero exit code.

## `occ offboarding:list`

Lists plans.

```text
occ offboarding:list [--status=<status>] [--output=table|json]
```

| Column | Meaning |
|---|---|
| `id` | Plan ID |
| `leaver` | Leaver UID |
| `successor` | Successor UID |
| `last_working_day` | Date |
| `cutoff_at` | Time in instance time zone |
| `status` | One of the six plan statuses (FR-002) |
| `current_step` | Step name, if any |
| `source` | `manual` or connector name |

Exit code `0` on success, including when no plan matches.

## `occ offboarding:retry <planId>`

Resumes a `failed` plan from the failed step (FR-029, US8 scenario 5). The step's status is reset to `pending`; completed steps are not repeated (FR-023).

```text
occ offboarding:retry 42
```

| Outcome | Exit code |
|---|---|
| Plan retried, cutoff started in the next run | `0` |
| Plan not found | `1` |
| Plan not in `failed` status | `1` with a message |
| Successor invalid or missing; plan stays `failed` with a message (spec edge case) | `1` |

Retry only resets state. The cutoff runs in the background job, not in the command, so the command returns promptly.

## `occ offboarding:connector:list`

Lists HR connectors.

```text
occ offboarding:connector:list [--output=table|json]
```

| Column | Meaning |
|---|---|
| `id` | Connector ID |
| `name` | Name |
| `state` | `setup`, `live`, `paused` |
| `event_url` | Endpoint for the HR system |
| `last_event_at` | Time of last received event |

The secret is never printed.

## Out of scope for the CLI

Creating connectors, rotating secrets and sending test events are web-only (contracts/web-api.md). This keeps the secret out of shell history.
