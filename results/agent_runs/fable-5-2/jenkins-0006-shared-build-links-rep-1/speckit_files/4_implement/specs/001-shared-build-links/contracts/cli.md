# Contract: CLI command `create-share-link`

Implemented as `hudson.cli.CreateShareLinkCommand`. Same permissions, validation and messages as the dialog and `POST <build URL>/share/create` (see [management-api.md](./management-api.md)).

```text
create-share-link JOB BUILD --label LABEL
                  [--sections console,tests,artifacts,related,rerun]
                  [--days N | --expires YYYY-MM-DD]
                  [--download-limit 1|3|5|10]
                  [--email ADDRESS]...
                  [--webhook URL|=]
                  [--send-when-finished]
```

| Argument | Meaning |
|---|---|
| `JOB` | Job full name |
| `BUILD` | Build number |
| `--label` | Required |
| `--sections` | Comma-separated; default none (Summary only) |
| `--days` | 1, 7, 14 or 30, within the administrator's maximum |
| `--expires` | Custom date within the maximum. Neither `--days` nor `--expires` is allowed only for a build kept forever |
| `--download-limit` | Requires `artifacts` |
| `--email` | Repeatable; needs a configured mail sender |
| `--webhook` | Chat webhook URL; `=` reads it from standard input |
| `--send-when-finished` | Defer delivery until the build completes |

**Output**: the link URL on standard output, one line. Exit code 0.

**Errors**: message on standard error, using the same text as the REST `message`. Exit codes follow the existing mapping in `hudson.cli.CLICommand`:

| Code | When |
|---|---|
| 2 | Malformed command line (missing `--label`, unknown option) |
| 3 | Invalid value: no such job or build, unknown section, lifetime over the maximum, invalid download limit or email address |
| 5 | Request refused by a rule: section disabled controller-wide, destination not allowed, sharing disallowed, mail not configured |
| 6 | Missing permission: anonymous caller, no Run/Share, section the caller may not grant |
