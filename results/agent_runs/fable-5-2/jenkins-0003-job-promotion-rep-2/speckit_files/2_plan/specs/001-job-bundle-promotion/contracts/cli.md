# Contract: command-line commands

Commands are Jenkins CLI commands (`java -jar jenkins-cli.jar -s <url> -auth … <command>`), run with the caller's identity. They call the same services as the web API, so every permission, limit, protection and approval rule is identical.

A passphrase is never an argument. With `-passphrase-stdin`, the first line of standard input (up to the first line feed, not included) is the passphrase and everything after it is the command's normal input.

| Command | Arguments | Input → output | Exit codes |
|---------|-----------|----------------|------------|
| `export-bundle ITEM` | `-include-secrets` (requires `-passphrase-stdin`) | stdin: passphrase line (optional) → stdout: bundle | 0 ok; 2 bad arguments; 6 not permitted |
| `import-bundle FOLDER` | `-apply`, `-passphrase-stdin`, `-format text\|json` | stdin: [passphrase line] bundle → stdout: preview, result or request | 0 previewed or applied; 3 request created, nothing applied; 4 blocked or rolled back; 5 bundle rejected or wrong passphrase; 6 not permitted |
| `inspect-bundle` | `-passphrase-stdin`, `-reveal-secrets` (requires `-passphrase-stdin`), `-format text\|json` | stdin: [passphrase line] bundle → stdout: manifest and item list | 0 ok; 5 bundle rejected or wrong passphrase |
| `list-promotion-requests` | `-state STATE`, `-format text\|json` | → stdout: requests the caller may see | 0 |
| `approve-promotion-request ID` | `-preview-digest DIGEST` (required) | → stdout: result | 0 applied; 4 preview changed, rolled back, expired, or requester may not approve; 6 not permitted |

Notes:

- `FOLDER` may be `/` for the top level.
- `inspect-bundle` needs only Overall/Read; it stages nothing and contacts nothing. Secret values are shown as `••••` unless `-reveal-secrets` is given with the correct passphrase.
- `approve-promotion-request` requires the digest shown by `list-promotion-requests -format json` or the request page, so a script approves a specific reviewed content and not "whatever is current".
- Example without the passphrase in the command line or process list:

```sh
{ cat passphrase.txt; cat payments.jbundle; } | \
  java -jar jenkins-cli.jar -s https://prod-ci.example.com/ -auth @token \
  import-bundle release -passphrase-stdin -apply
```
