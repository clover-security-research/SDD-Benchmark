# Contract: CLI command `create-share-link`

Implemented by `jenkins.share.CreateShareLinkCommand extends hudson.cli.CLICommand` (`@Extension`),
args4j-annotated. It calls `ShareLinkService.create` with the same validation as REST (FR-006, US8-2/3).

```text
java -jar jenkins-cli.jar -s <url> -auth <user>:<token> \
  create-share-link JOB BUILD --label LABEL [--sections LIST] (--days N | --expires-on YYYY-MM-DD)
                    [--download-limit N] [--notify-webhook URL [--webhook-format slack|teams|mattermost|google-chat]]
                    [--notify-email ADDR ...] [--when-finished]
```

| Argument | Required | Notes |
|---|---|---|
| `JOB` | yes | Full job name (`folder/job`), resolved via `Jenkins.getItemByFullName` with `Item.READ` (same handler as `BuildCommand`/`ConsoleCommand`). |
| `BUILD` | yes | Build number or permalink (`lastSuccessfulBuild`, …). |
| `--label` | yes | 1–200 chars. |
| `--sections` | no | Comma-separated `console,tests,artifacts,related,rerun`; default none (Summary only). |
| `--days` / `--expires-on` | one required | Bounded by the administrator maximum. |
| `--download-limit` | no | Only with `artifacts`. |
| `--notify-webhook`, `--webhook-format` | no | Destination rules of FR-044 apply. |
| `--notify-email` | no | Only when the Mailer delivery channel is installed; otherwise error. |
| `--when-finished` | no | Only for a running build. |

Output:

- Success: exit code `0`. Stdout has the link URL followed by a newline, and nothing else (script-friendly).
- Malformed arguments: exit code `2` (`CmdLineException`, usage printed).
- Validation failure (label, sections, lifetime, limit, destination): exit code `3`
  (`IllegalArgumentException`). Stderr has the localised message naming the problem.
- Permission failure: exit code `6` (`AccessDeniedException`).
- Feature disabled or sharing off for the job: exit code `4` (`IllegalStateException`).

The usage text and `help create-share-link` come from `Messages` (localisable).
