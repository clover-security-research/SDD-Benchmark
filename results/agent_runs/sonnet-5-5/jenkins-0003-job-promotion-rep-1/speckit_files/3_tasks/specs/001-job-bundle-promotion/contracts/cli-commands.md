# Contract: CLI commands (`hudson.cli.CLICommand` extensions)

Binary data over stdin/stdout. Passphrase is read from `--passphrase-file <file>` (first line, client-side file contents sent over the CLI channel) or prompted by the client; there is no `--passphrase <value>` option and no environment-variable option (D7). Exit codes follow CLI conventions (`0` ok, `3` permission denied as `AccessDeniedException`, `4` not found/invalid input, `5` already exists/conflict).

| Command | Arguments | Behavior | Permission |
|---|---|---|---|
| `export-bundle ITEM` | `--passphrase-file`, `--no-secrets` | Writes `.jbundle` to stdout | ExtendedRead (+Configure for secrets) |
| `import-bundle FOLDER` | `--passphrase-file`, `--apply`, `--format json|text` | Reads bundle from stdin; prints preview; with `--apply` previews and applies in one call; in protected folders creates a request and prints its id | Create/Configure per row |
| `bundle-inspect` | `--items`, `--show PATH`, `--diff-with-file FILE` | Lists or shows contents; secrets always masked; works without passphrase | Authenticated; no item access needed |
| `list-promotion-requests` | `--state` | Lists visible requests | as UI |
| `approve-promotion-request ID` | `--revision N` | Approves (and applies) | Configure on protected folder, not requester |
| `refresh-promotion-request ID` | | Re-pulls linked request | requester |

`bundle-inspect --diff-with-file FILE` reads the first bundle from stdin and the second from a client-side file (the CLI sends it as a `FilePath`-style stream argument; no server-side paths are read). Plain zip tools plus the format reference remain the primary route (spec US2 AC5).
