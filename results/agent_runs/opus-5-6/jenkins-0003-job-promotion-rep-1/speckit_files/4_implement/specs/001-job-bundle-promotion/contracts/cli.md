# Contract: CLI Commands

All commands extend `hudson.cli.CLICommand` and run on the controller. They apply the same rules as the [HTTP API](./http-api.md). Commands that import, list requests or approve refuse anonymous users.

| Command | Arguments | Input | Output |
|---|---|---|---|
| `export-bundle ITEM` | `--passphrase-stdin` | Passphrase on the first line | Bundle on stdout; withheld and omitted items on stderr |
| `import-bundle [FOLDER]` | `--apply`, `--passphrase-stdin`, `--json` | Optional passphrase line, then the bundle | Preview or result. No folder means the root |
| `list-promotion-requests [FOLDER]` | `--json` | | ID, state, requester, expiry, current preview ID |
| `approve-promotion-request FOLDER ID PREVIEW_ID` | | | Result; the refreshed preview if review is needed again |
| `bundle-inspect` | `--passphrase-stdin`, `--against FOLDER`, `--configs` | As for `import-bundle` | Manifest, configurations, secret fields as present or withheld |

- There is no option that takes a passphrase value. The line ending is not part of the passphrase.
- Without `--passphrase-stdin`, `export-bundle` withholds every secret, and importing a bundle with secrets fails.
- `bundle-inspect` needs a signed-in user with Overall/Read, never prints a secret value and stores nothing. `--against` needs Item/Create on that folder and reports differences under the preview's visibility rules, so secret differences are shown only with Item/Configure.

```sh
(printf '%s\n' "$PASS"; cat payments.jbundle) |
  java -jar jenkins-cli.jar -s "$URL" -auth @token import-bundle payments --passphrase-stdin --apply
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Preview shown, applied, or promotion request created (the output says which) |
| 1 to 8 | Existing `CLICommand` meanings: 2 wrong arguments, 3 an input that is invalid or an item or request that does not exist or is not visible, 4 wrong state, 6 missing permission |
| 16 | Blocked; nothing applied |
| 17 | Target or source changed; review the new preview |
| 18 | Apply failed and was rolled back |
