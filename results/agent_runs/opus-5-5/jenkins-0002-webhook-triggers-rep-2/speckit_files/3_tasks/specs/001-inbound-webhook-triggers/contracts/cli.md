# Contract: CLI commands

**Implements**: FR-042 (and FR-010, FR-011, FR-041 through the same code paths as the UI).
Available through `java -jar jenkins-cli.jar -s $JENKINS_URL -auth … <command>` and SSH CLI. The commands are hidden (they do not appear in `help`, and using them gives "No such command") when `jenkins.webhooks.enabled=false`.

Exit codes follow `CLICommand`: `0` success, `3` bad argument, `5`/`6` permission denied (6 = `AccessDeniedException`), `1` other failure.

## `list-webhooks JOB`

- Permission: Item/Read on JOB.
- Output (stdout, tab-separated, one hook per line, header row):

```text
ID                                NAME     PRESET   ENABLED  OWNER  URL
3f9c…e1                           github   GITHUB   true     alice  https://jenkins.example/webhook/3f9c…e1/
```

- Never prints secrets.

## `create-webhook JOB --preset PRESET --name NAME [options]`

- Permission: Item/Configure on JOB. The caller becomes the owner. FR-011 validation and the 20-hook limit apply.
- Options:
  - `--preset github|gitlab|bitbucket-cloud|generic` (required)
  - `--name NAME` (required)
  - `--event EVENT` (repeatable; default: the preset's first event, for example `push` / `Push Hook` / `repo:push` / `trigger`)
  - `--ref-pattern GLOB`
  - `--map PARAM=PATH` (repeatable; replaces the preset defaults if any are given)
  - `--allow-url-param NAME` (repeatable)
  - `--additional-job FULLNAME` (repeatable)
  - `--callback-url URL`
  - `--allow-callback-prefix PREFIX` (repeatable)
  - `--disabled`
  - `--secret-stdin` (GitLab only: read the secret from stdin)
- Output: printed **once**:

```text
id: 3f9c…e1
url: https://jenkins.example/webhook/3f9c…e1/
secret: Zq3…43chars
```

## `delete-webhook JOB HOOK_ID`

- Permission: Item/Configure. Removes the hook and its delivery history. The URL answers 404 afterwards.

## `redeliver-webhook JOB DELIVERY_ID [--hook HOOK_ID]`

- Permission: Item/Build on JOB. Builds run as the caller (FR-009/FR-041).
- `--hook` is required when DELIVERY_ID exists in more than one hook of JOB. Otherwise exit `3` with "delivery ID is ambiguous; specify --hook".
- A delivery that does not exist, or a rejected request → exit `3`.
- Output: the new delivery ID (`<DELIVERY_ID>-r<n>`).
