# CLI Contract (commands registered via `CLICommand` extensions)

Auth by `-auth user:token`; same permission outcomes as HTTP. Passphrase read from stdin/`--passphrase-file`/prompt — never as an argument value logged to history.

| Command | Usage | Result |
|---|---|---|
| `export-bundle` | `export-bundle ITEM... [--passphrase-file F] > out.jbundle` | Bundle on stdout; skipped items on stderr |
| `import-bundle` | `import-bundle FOLDER [--apply] [--passphrase-file F] < in.jbundle` | Preview table (default) or applied result; protected folder → prints request id, exit 0 |
| `inspect-bundle` | `inspect-bundle [--passphrase-file F] [--diff ITEMPATH] < in.jbundle` | Manifest, item list, (with passphrase) unmasked secrets; offline operation, no controller state change |
| `list-promotion-requests` | `list-promotion-requests [FOLDER] [--state S]` | id, folder, state, requester, expiry |
| `approve-promotion-request` | `approve-promotion-request ID` | Approves and applies; exit non-zero if refused |

Exit codes follow `CLICommand`: 0 ok; 3 not permitted/refused (`AccessDeniedException`); 1 failure (wrong passphrase, invalid bundle, conflict).
