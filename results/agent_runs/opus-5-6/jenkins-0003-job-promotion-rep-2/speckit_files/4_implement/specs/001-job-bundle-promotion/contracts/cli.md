# Contract: command line

Commands use the permissions of the CLI user and refuse anonymous users. `-passphrase-stdin` reads one UTF-8 line from standard input; any bundle bytes follow immediately. There is no option taking a passphrase as an argument.

| Command | Input | Output |
|---|---|---|
| `export-bundle ITEM [-passphrase-stdin]` | Passphrase | Bundle on stdout; omitted secrets on stderr |
| `import-bundle FOLDER [-passphrase-stdin] [-apply] [-json]` | Passphrase, then bundle | Preview or result |
| `inspect-bundle [-passphrase-stdin] [-json]` | Passphrase, then bundle | Manifest and items; values never shown |
| `inspect-bundle -compare [-passphrase-stdin] [-json]` | Two passphrase lines if used, then a tar of exactly two bundles | Added, removed and changed items |
| `promote-from FOLDER SOURCE ITEM... [-apply] [-json]` | | Preview or result |
| `list-promotion-requests FOLDER [-json]` | | Requests |
| `show-promotion-request FOLDER ID [-json]` | | Preview with its version |
| `approve-promotion-request FOLDER ID -version VERSION` | | Result |

`FOLDER` is `/` for the top level. Without `-apply`, `import-bundle` and `promote-from` print a preview and the pending ID, which can be applied through the UI or API.

`inspect-bundle` needs Overall/Read. Without a passphrase it lists contents, states that integrity was not verified, and reports secrets as "not compared". With one it reports only equal or different.

```bash
{ printf '%s\n' "$PASSPHRASE"; cat arcade.jbundle; } |
  java -jar jenkins-cli.jar -s "$URL" -auth @token import-bundle games -passphrase-stdin -apply
tar -cf - old.jbundle new.jbundle | java -jar jenkins-cli.jar -s "$URL" inspect-bundle -compare
```

## Exit codes

Standard `CLICommand` codes apply (0 success, 2 bad arguments or unknown item, 3 invalid value, 4 wrong state, 5 rejected bundle or unreachable source, 6 no permission). In addition:

| Code | Meaning |
|---|---|
| 16 | Request created; nothing applied |
| 17 | Preview changed or has blocking rows; nothing applied |
| 18 | Apply failed and was rolled back |
