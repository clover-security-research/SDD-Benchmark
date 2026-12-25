# CLI Commands (`hudson.cli.CLICommand`)

| Command | Arguments | Notes |
|---|---|---|
| `export-bundle` | `ITEM`, `-passphrase-file`/stdin passphrase, output to stdout | per-item permission rules; omitted items reported on stderr |
| `import-bundle` | `FOLDER` (empty for root, admins), bundle on stdin, `-passphrase-file`, `-apply` | prints preview rows; with `-apply`, applies or opens a request (message says which) |
| `bundle-inspect` | bundle on stdin, `-passphrase-file`, `-json` | manifest, paths, secrets section |
| `list-promotion-requests` | `[FOLDER]`, `-state` | requester or Configure holders |
| `approve-promotion-request` | `ID` | Configure, not requester |

Passphrase is read from file or stdin only, never from a positional argument, so it does not land in process lists or the CLI log. Exit codes follow `CLICommand` conventions (3 permission, 4 not found, 1 invalid input).
