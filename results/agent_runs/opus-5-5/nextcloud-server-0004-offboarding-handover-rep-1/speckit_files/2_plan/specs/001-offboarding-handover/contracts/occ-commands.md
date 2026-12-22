# Contract: occ Commands (FR-053)

Registered in `apps/offboarding/appinfo/info.xml` under `<commands>`. They extend `OC\Core\Command\Base`, so they support `--output=plain|json|json_pretty`. occ runs as the web-server user, which already has instance-admin rights. The commands do not go through `PermissionService`, but they do write audit entries with actor `occ`.

| Command | Arguments / options | Behaviour | Exit codes |
|---|---|---|---|
| `offboarding:list` | `--status=<status>` (repeatable), `--leaver=<uid>`, `--limit=<n>` (default 100) | Table: id, leaver, successor, last working day, cutoff at (instance tz), status, current step, source | 0 |
| `offboarding:retry <planId>` | `--background` (queue instead of running inline) | `failed → executing`. Runs the steps from the failed one, printing progress per step. Prints the final status | 0 completed · 1 failed again · 2 plan not found · 3 plan not in `failed` |
| `offboarding:connectors:list` | — | Table: public id, name, product, state, event URL, default callback URL, allowed hosts, created by, created at. **Never the secret** | 0 |
| `offboarding:stats` | — | Aggregate numbers for FR-057 (no identities) | 0 |

Example:

```text
$ occ offboarding:retry 42
Plan 42 (ben → carla): resuming at step 3 (files)
  [3] files ............ done (1 234 files, 5.2 GB)
  [4] outgoing_shares .. done
  ...
  [8] report ........... done
Plan 42 completed.
```
