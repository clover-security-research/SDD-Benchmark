# Contract: CLI Commands

**Package**: `jenkins.webhooks.cli` (`@Extension` subclasses of `hudson.cli.CLICommand`)
**Requirements**: FR-041, FR-004, FR-007, FR-037, FR-046

Commands are not listed by `help` and fail with "No such command" when the feature is disabled.
Exit codes follow `CLICommand` conventions: `0` success, `3` bad argument, `6` permission denied
(`AccessDeniedException`), `1` other errors.

## list-webhooks

```text
java -jar jenkins-cli.jar -s $URL -auth @creds list-webhooks JOB [--format text|json]
```

- Permission: Item/Read on `JOB`.
- Text output, one hook per line, tab separated:
  `ID  NAME  PRESET  ENABLED  OWNER  URL  EVENTS(comma)  REF_PATTERN`
- JSON output: array of the exported Hook shape (see [rest-api.md](./rest-api.md)), never `secret`.

## create-webhook

```text
create-webhook JOB --preset github|gitlab|bitbucket-cloud|generic --name NAME
               [--event EVENT]... [--ref-pattern GLOB] [--map PARAM=PATH]... [--also-start JOB]...
               [--callback-url URL] [--allow-callback-prefix PREFIX]... [--disabled]
               [--secret-stdin]   # GitLab only: read a user-chosen secret from stdin
```

- Permission: Item/Configure on `JOB`, Item/Build on `JOB` and on every `--also-start` job (FR-007).
- Preset defaults (mappings, ref source, events: `push`/`Push Hook`/`repo:push`/all) apply unless overridden;
  any `--map` replaces the default mappings entirely.
- Output (stdout), printed once:
  ```text
  id: <hookId>
  url: <JENKINS_URL>/webhook/<hookId>/
  secret: <secret>
  ```
  (no `secret` line if `--secret-stdin` was used).
- Errors: 20-hook limit, unknown/forbidden also-start job (named), invalid path, invalid URL → exit `3`.

## delete-webhook

```text
delete-webhook JOB HOOK_ID
```

- Permission: Item/Configure on `JOB`. Unknown hook → exit `3`.

## redeliver-webhook

```text
redeliver-webhook JOB DELIVERY_ID
```

- Permission: Item/Build on `JOB` (the hook's job). Delivery looked up across the job's hooks by delivery ID
  (most recent match); `rejected` deliveries → exit `3` "rejected deliveries cannot be redelivered".
- Output: the new delivery ID (`<DELIVERY_ID>-r<n>`).
- Builds run as the CLI user; jobs that user may not build are skipped with the standard note.
