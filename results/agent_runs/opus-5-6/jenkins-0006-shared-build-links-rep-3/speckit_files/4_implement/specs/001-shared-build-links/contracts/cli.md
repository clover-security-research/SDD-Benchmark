# Contract: CLI

```text
create-share-link JOB BUILD -label LABEL [-section SECTION]... (-days N | -expires YYYY-MM-DD) [-downloads N]
```

| Argument | Rules |
|---|---|
| `JOB` | Job full name |
| `BUILD` | Build number |
| `-label` | Required |
| `-section` | Repeatable: `console`, `tests`, `artifacts`, `related`, `rerun` |
| `-days`, `-expires` | Exactly one |
| `-downloads` | 1, 3, 5 or 10. Only with `artifacts` |

Prints the URL alone on standard output. Errors go to standard error and create nothing.

| Exit code | Meaning (as in other core commands) |
|---|---|
| 0 | Created |
| 2 | Invalid arguments |
| 3 | No such job or build, or invalid value |
| 4 | Sharing is off or unavailable |
| 6 | Not permitted, including a section the user may not grant |

The command, REST and the dialog all call `SharedLinkService.create`; none has validation of its own. Delivery is not available from the CLI, as FR-006 lists only label, sections and days.
