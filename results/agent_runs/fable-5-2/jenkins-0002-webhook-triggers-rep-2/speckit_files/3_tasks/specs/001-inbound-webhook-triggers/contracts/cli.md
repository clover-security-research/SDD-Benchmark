# Contract: CLI Commands

Requirement: FR-047. Commands are built-in Jenkins CLI commands (`java -jar jenkins-cli.jar -s <url> …` or SSH). Each calls the same service method as the corresponding page, so permissions and refusals are identical. When the feature is switched off the commands fail with "Webhooks are disabled on this instance".

Exit codes follow the existing CLI convention: `0` success, `2` invalid argument, `3` no such job / hook / delivery, `4` wrong state, `6` permission denied.

## `list-webhooks JOB`

Requires Item/Read.

Output: one line per hook, tab-separated — `ID`, `NAME`, `PRESET`, `enabled|disabled`, `OWNER`, `URL`. Never prints a secret.

## `create-webhook JOB --preset PRESET --name NAME [options]`

Requires Item/Configure and the Build rule (Item/Build on `JOB` and on every `--also-start` job).

| Option | Meaning |
|---|---|
| `--preset github\|gitlab\|bitbucket-cloud\|generic` | Required |
| `--name NAME` | Required |
| `--event EVENT` | Repeatable; default: the preset's push event (`trigger` for Generic) |
| `--ref-pattern GLOB` | Optional |
| `--map NAME=PATH` | Repeatable; default: the preset's `BRANCH`, `GIT_SHA`, `SENDER` rows |
| `--url-parameter NAME` | Repeatable |
| `--also-start JOB` | Repeatable |
| `--callback-url URL`, `--allow-callback-prefix PREFIX` | Optional |
| `--disabled` | Create disabled |

Output on success (stdout), printed **once**:

```text
id: <hook-id>
url: <jenkins-root>/webhook/<hook-id>/
secret: <secret>
```

A GitLab hook may read its own secret (≥ 20 characters) from standard input with `--secret-stdin`; the secret is never accepted as a command-line argument.

## `delete-webhook JOB HOOK_ID`

Requires Item/Configure. Removes the hook, its history and its deliveries.

## `redeliver-webhook JOB DELIVERY_ID [--hook HOOK_ID]`

Requires Item/Build on `JOB` and on every job in the hook's current also-start list; otherwise refused and nothing starts. Refused for rejected attempts. If `DELIVERY_ID` exists under more than one hook of the job, `--hook` is required.

Output: `delivery: <original>-r<n>`.

## Messages

A target job that is missing or not buildable by the caller is always reported as "*name*: no such job, or you are not permitted to build it."
