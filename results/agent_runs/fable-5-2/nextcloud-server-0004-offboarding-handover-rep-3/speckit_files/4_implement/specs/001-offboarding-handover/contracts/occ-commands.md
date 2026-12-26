# Contract: Command line (`occ`)

Registered in `apps/offboarding/appinfo/info.xml`. All commands extend the repository's base command and support `--output=plain|json|json_pretty`. Running `occ` is a server-administrator action; actions are recorded in the audit log with actor `occ`.

| Command | Arguments and options | Result |
|---|---|---|
| `offboarding:plans:list` | `--status=<status>` (repeatable), `--leaver=<uid>` | Table: ID, leaver, successor, last working day, cutoff, status, current step, source. No personal-folder names. |
| `offboarding:plans:retry` | `<plan-id>` | Resumes a `failed` plan at the failed step and runs it in the foreground. Exit code `0` on completion, `1` if the plan is not `failed` or the run fails again (the failed step and reason are printed). |
| `offboarding:connectors:list` | — | Table: ID, name, product, state, event address, last event time, rejected count. Never the secret. |
| `offboarding:stats` | — | The aggregate figures of FR-071 (no identities). See research R-25. |

Role handover on a retry from the command line still uses the stored `successor_set_by` to compute the cap (research R-20); running `occ` does not raise it.
