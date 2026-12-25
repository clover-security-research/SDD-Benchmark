# Contract: occ commands

**Audience**: Instance operators. **Spec**: FR-052, FR-053. **Research**: R-06.

Run from the Nextcloud root as the web server user, for example `sudo -u www-data php occ <command>`. Commands follow the `occ` conventions of the repo (`--output=json` where a table would otherwise be shown).

## `offboarding:plan:list`

Lists plans, newest first.

```
occ offboarding:plan:list [--status=<status>] [--output=table|json]
```

| Option | Meaning |
|---|---|
| `--status` | Show only plans in this state: `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed` |
| `--output` | `table` (default) or `json` |

Columns: `id`, `leaver`, `successor`, `last_working_day`, `cutoff_at` (UTC), `status`, `failed_step`, `source`, `unverified`.

The command does not print personal folder names, notes or file names (FR-019). Output is limited to the columns above.

Exit codes: `0` on success, including an empty list.

## `offboarding:plan:retry`

Retries a failed plan from the step that failed. Completed steps are not repeated (FR-022).

```
occ offboarding:plan:retry <planId>
```

| Argument | Meaning |
|---|---|
| `planId` | ID from `offboarding:plan:list` |

Behaviour:
- Refused unless the plan is `failed`. The message names the current status.
- Refused if the successor is now disabled or missing, and the message says which account to fix. The plan stays `failed` (Edge Cases).
- Refused if the plan is `unverified`. An admin must confirm it in the web interface first (FR-043).
- On success, the plan moves to `executing` and the step runner picks it up. The command returns immediately; progress is in the plan's activity and the admin audit log.
- Writes an admin audit entry with the actor `occ` and the plan ID (FR-053).

Exit codes: `0` when the plan was queued for retry, `1` when refused, with the reason on stderr.

## `offboarding:connector:list`

Lists HR connectors.

```
occ offboarding:connector:list [--output=table|json]
```

Columns: `id`, `name`, `preset`, `state` (`setup`, `live`, `paused`), `default_callback_url`, `created_at`.

The shared secret is never printed (FR-045).

Exit codes: `0` on success, including an empty list.

## Audit

Every command that changes state writes to the admin audit log with the actor. `occ` runs with the instance's CLI user as the actor (FR-053).
