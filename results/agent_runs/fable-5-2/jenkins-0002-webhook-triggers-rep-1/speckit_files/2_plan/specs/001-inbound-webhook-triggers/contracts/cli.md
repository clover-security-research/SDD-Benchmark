# Contract: CLI commands

Standard Jenkins CLI commands (FR-046). Permissions are those of the UI; `JOB` is a job full
name. Exit codes follow the CLI conventions (0 success, 3 no such job/hook/delivery — also
returned when the feature is switched off, 6 permission denied, 2 bad arguments, 4 refused
because of the object's state, e.g. limits or non-redeliverable delivery).

## `list-webhooks JOB`

Permission: Item/Read. Prints one line per hook, tab-separated:
`ID  NAME  PRESET  ENABLED|DISABLED|SECRET_PENDING  OWNER  URL`. Never prints a secret.
Option `--format json` prints the same model as the REST listing ([job-webhooks.md](job-webhooks.md)).

## `create-webhook JOB --name NAME --preset github|gitlab|bitbucket-cloud|generic [options]`

Permission: Item/Configure, plus Item/Build on every `--also-start` job.

| Option | Meaning |
|---|---|
| `--event EVENT` (repeatable) | events; default: the preset's default selection |
| `--ref PATTERN` | ref pattern |
| `--map PARAM=PATH` (repeatable) | replaces the preset's default mappings |
| `--allow-url-param NAME` (repeatable) | allowed URL parameters |
| `--also-start JOB` (repeatable) | also-start list |
| `--callback-url URL` | hook callback URL |
| `--secret-stdin` | GitLab preset only: read the secret (≥ 16 characters) from stdin |

Output (stdout), the only time the secret is printed:

```text
id: <hook id>
url: <JENKINS_URL>/webhook/<hook id>/
secret: <secret>
```

With `--secret-stdin` the `secret:` line is omitted. The owner is the calling user; there is no
option to name another owner.

## `delete-webhook JOB HOOK_ID`

Permission: Item/Configure. Deletes the hook, its history and its deliveries.

## `redeliver-webhook JOB HOOK_ID DELIVERY_ID`

Permission: Item/Build on `JOB`. Same rules as the UI button (FR-042–FR-045): refused for
`rejected` deliveries and for deliveries received before the secret was last regenerated.
Prints the new delivery ID (`<original>-r<n>`).

## Error messages

Messages about `--also-start` do not distinguish a job that does not exist from one the caller
may not build. A hook ID that belongs to another job is reported as "no such webhook".
