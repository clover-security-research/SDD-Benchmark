# Contract: CLI command `create-share-link`

**Feature**: `001-shared-build-links` | Class: `jenkins.share.cli.CreateShareLinkCommand extends hudson.cli.CLICommand` (`@Extension`).

```text
java -jar jenkins-cli.jar -s <JENKINS_URL> -auth <user>:<token> \
  create-share-link JOB BUILD --label LABEL [--sections LIST] [--days N | --expires-on YYYY-MM-DD] \
  [--download-limit N] [--editable-param NAME]...
```

| Argument / option | Required | Meaning |
|---|---|---|
| `JOB` | yes | Job full name (`hudson.model.Job`, resolved like `set-build-description`) |
| `BUILD` | yes | Build number, or permalink (`lastSuccessfulBuild`, …) |
| `--label` | yes | Link label (1–200 chars) |
| `--sections` | no | Comma-separated: `console,tests,artifacts,related,rerun`. Default: none (Summary only) |
| `--days` | one of | Lifetime in days, 1..max. Any integer is accepted (CLI is more flexible than the dialog's presets) as long as it is ≤ max |
| `--expires-on` | one of | Expiry date (end of day, controller time zone) |
| `--download-limit` | no | 1, 3, 5 or 10. Requires `artifacts` |
| `--editable-param` | no, repeatable | String/Choice parameter editable on Run again. Requires `rerun` |

Delivery options aren't offered on the CLI. Use the REST endpoint instead.

**Behaviour**: It calls `ShareLinkService.create` with the same validation and permission checks as the dialog and REST (FR-008). It runs as the CLI-authenticated user. The anonymous user is rejected (FR-002).

**Output**: On success it prints the link URL followed by a newline on stdout and exits with `0`. On error it prints a message on stderr and exits with:

| Exit code | Cause |
|---|---|
| 0 | Created |
| 2 | Malformed command line (`CmdLineException`) |
| 3 | Validation failed, e.g. unknown section, lifetime over max, job/build not found (`IllegalArgumentException`) |
| 4 | Feature disabled, sharing disallowed on job, or section disabled controller-wide (`IllegalStateException`) |
| 6 | Permission denied (`AccessDeniedException`) |

These follow the standard `CLICommand` return-code mapping.
