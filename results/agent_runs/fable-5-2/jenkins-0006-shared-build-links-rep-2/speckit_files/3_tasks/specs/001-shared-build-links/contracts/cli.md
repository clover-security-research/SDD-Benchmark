# Contract: Command-line interface

One new command, registered like the existing ones in `hudson.cli`. It goes through the same service method as the dialog and the REST create request, so permission checks and validation are identical (FR-012).

## `create-share-link`

```text
java -jar jenkins-cli.jar -s <root> -auth <user>:<token> create-share-link JOB BUILD
     --label TEXT
     [--section console|tests|artifacts|related|rerun]...
     (--days N | --expires DATE)
     [--download-limit 1|3|5|10]
     [--email ADDRESS]...
     [--webhook URL]
     [--send-when-finished]
```

| Argument | Required | Meaning |
|----------|----------|---------|
| `JOB` | yes | Job full name |
| `BUILD` | yes | Build number |
| `--label` | yes | 1–100 characters |
| `--section` | no | Repeatable; none means Summary only |
| `--days` / `--expires` | exactly one | Lifetime in days, or ISO-8601 date/instant |
| `--download-limit` | no | Only with `--section artifacts` |
| `--email` | no | Repeatable, up to 20 |
| `--webhook` | no | Chat incoming-webhook address on a permitted host |
| `--send-when-finished` | no | Only for a running build, with `--email` or `--webhook` |

**Output (stdout)**: one line, the link address. Nothing else, so it can be captured by scripts. The address is not written to the controller's log.

**Errors (stderr)** use the same messages as the REST interface.

| Exit code | When |
|-----------|------|
| 0 | Link created (a failed immediate delivery is reported on stderr as a warning; the link exists) |
| 2 | Malformed command line (args4j `CmdLineException`): missing `--label`, both or neither of `--days` / `--expires`, unknown option value |
| 3 | Invalid request (`IllegalArgumentException`): no such job or build, inapplicable or disabled section, lifetime over the maximum (message states it), invalid limit, email unavailable, webhook not permitted |
| 4 | Sharing is off (`IllegalStateException`): feature off, or switched off for the job or a folder above it |
| 6 | Not allowed (`AccessDeniedException`): anonymous, lacking share permission, or lacking the permission a requested section needs |

These are the standard exit codes of `hudson.cli.CLICommand#main`.

Help text lives in `hudson/cli/Messages.properties` (`CreateShareLinkCommand.ShortDescription`) like the other commands.
