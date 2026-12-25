# Contract: command line (`occ`)

Covers FR-055. Commands are declared in `apps/offboarding/appinfo/info.xml` and extend `OC\Core\Command\Base`, so `--output=plain|json|json_pretty` works as for other list commands. Running `occ` requires access to the server account, which is the authorisation for these commands.

No command prints connector secrets, personal-folder names or file names.

## `offboarding:plans:list`

```text
occ offboarding:plans:list [--status=<status>] [--leaver=<uid>] [--stats] [--output=<format>]
```

Lists plans: ID, leaver, successor, last working day, cutoff time, status, source, failed step and reason. `--status` filters by one of the six statuses. `--stats` prints the five metrics of FR-059 instead of the list.

Exit code `0`.

## `offboarding:plans:retry`

```text
occ offboarding:plans:retry <plan-id> [--successor=<uid>]
```

Resumes a `failed` plan at the failed step and runs the remaining steps in the foreground, printing each step's outcome. `--successor` is accepted only when the failure reason is `successor_unavailable`; the account is validated like any successor.

The audit log records the retry with the actor `occ`.

| Exit code | Meaning |
|---|---|
| `0` | plan completed |
| `1` | a step failed again; step and reason are printed |
| `2` | plan not found, not in `failed`, or invalid successor |

## `offboarding:connectors:list`

```text
occ offboarding:connectors:list [--output=<format>]
```

Lists connectors: ID, name, product, state, event address, creation date, number of events in the delivery log.

Exit code `0`.
