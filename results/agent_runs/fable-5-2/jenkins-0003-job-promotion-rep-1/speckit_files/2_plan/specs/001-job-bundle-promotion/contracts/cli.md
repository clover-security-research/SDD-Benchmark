# Contract: CLI Commands

All commands are standard Jenkins CLI commands (`java -jar jenkins-cli.jar -s URL -auth user:token <command> …`). Each performs the same permission checks as its web counterpart and acts as the authenticated user. Exit codes follow the existing convention: `0` success, `2` invalid input, `3` item not found or invalid argument, `4` invalid state, `6` permission denied, `1` unexpected error.

A passphrase is never a command argument. Where one is needed, the option `-passphrase-stdin` declares that the **first line of standard input** (terminated by `\n`, not included in the passphrase) is the passphrase.

## `export-bundle ITEM [-secrets -passphrase-stdin]`

- stdout: the bundle (ZIP). stderr: summary line with the number of items exported, items left out, and items whose secrets were omitted.
- Without `-secrets`: no secrets in the bundle.
- With `-secrets`: `-passphrase-stdin` is required; secrets are included for items the user may configure. Passphrase shorter than 12 characters → exit `2`.
- Permission: `Item.EXTENDED_READ` on `ITEM`.

```sh
printf '%s\n' "$BUNDLE_PASSPHRASE" | jenkins-cli export-bundle team/build -secrets -passphrase-stdin > build.zip
```

## `import-bundle DESTINATION [-apply] [-passphrase-stdin] [-json]`

- `DESTINATION`: full name of a folder, or `/` for the top level.
- stdin: the bundle; with `-passphrase-stdin`, the passphrase line followed immediately by the bundle bytes.
- Without `-apply`: stages and prints the preview (table, or JSON with `-json`) including `stagedId` and `previewDigest`. The staged import can then be applied from the web interface or the HTTP API.
- With `-apply`: preview and apply in one call; prints each item's outcome and all warnings. If a protected folder is involved, prints the created request id and exits `0` with the text `REQUEST_CREATED`; nothing is applied.
- Exit `4` when the import is not applicable (conflict, not permitted row, busy) or was rolled back; exit `2` for an invalid bundle or wrong passphrase.

```sh
{ printf '%s\n' "$BUNDLE_PASSPHRASE"; cat build.zip; } | jenkins-cli import-bundle team -apply -passphrase-stdin
```

## `inspect-bundle [-item PATH] [-json]`

- stdin: the bundle. Prints the manifest and the item list; with `-item`, that item's configuration.
- Secret values are never printed: placeholders are shown as `********`, and `secrets.json` is summarised as mode, algorithm and counts only. No passphrase is accepted.
- The bundle is validated with the same limits as an import; nothing is staged.
- Permission: `Jenkins.READ`.

## `list-promotion-requests [FOLDER] [-state STATE] [-json]`

- Lists requests visible to the user (requester, or may configure every protected folder involved), optionally under `FOLDER`: id, state, destination, origin, requester, created, expires, current `previewDigest`.

## `approve-promotion-request ID -preview-digest DIGEST`

- Approves request `ID` against the preview with that digest. The digest is required so that a script cannot approve content it has not fetched.
- Refused (exit `6`) when the user is the requester or may not configure every protected folder involved.
- Exit `4` with a message and the current digest when the preview changed, the source changed, or the source is unreachable; the request stays open.
- On success prints each item's outcome.
