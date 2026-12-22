# Contract: CLI Commands

These commands are registered with `@Extension` subclasses of `hudson.cli.CLICommand` in `jenkins.promotion.cli`. They run as the authenticated CLI user, so all permission rules match the HTTP API ([http-api.md](./http-api.md)). Passphrases are **never** accepted as arguments (FR-004).

**`--passphrase-stdin` convention**: the first line of stdin (up to `\n`, with a trailing `\r` stripped, at most 1,024 bytes) is the passphrase. For commands that also read a bundle, the remaining bytes of stdin are the bundle.

Exit codes follow `CLICommand`: `0` success, `1` error, `2` bad arguments, `3` not found, `6` permission denied. The command-specific codes are listed below.

## `export-bundle`

```text
java -jar jenkins-cli.jar export-bundle ITEM [ITEM…] [--no-secrets] [--passphrase-stdin] > out.jenkins-bundle.zip
```

- `ITEM` is a full name. Each item needs Item/ExtendedRead. Several items must share the same parent; otherwise exit `2` "items must be siblings".
- Secrets are included for items with Item/Configure unless `--no-secrets` is set. If the bundle would include secrets, `--passphrase-stdin` is required, otherwise exit `2`.
- Writes the bundle to stdout. Prints `secrets: ALL|PARTIAL|NONE` on stderr.

## `import-bundle`

```text
( printf '%s\n' "$PASS"; cat out.jenkins-bundle.zip ) | \
  java -jar jenkins-cli.jar import-bundle FOLDER --passphrase-stdin [--apply] [--format json|text]
```

- `FOLDER` is a folder full name, or `/` for the root (Overall/Administer).
- Without `--apply`: a dry run that prints the preview and stages nothing. With `--apply`, the result is one of the following:

| Result | Exit code |
|---|---|
| `APPLIED` | `0` |
| `REQUESTED` (prints the request ID) | `0` |
| `BLOCKED` | `4` |
| `FAILED` | `5` |
| `ITEM_BUSY` | `7` |
| `WRONG_PASSPHRASE` and other bundle errors | `1` |

- `--format json` prints the JSON documented in http-api §2 and §3.

## `bundle-inspect`

```text
java -jar jenkins-cli.jar bundle-inspect [--passphrase-stdin] [--show-secrets] [--item PATH] < x.jenkins-bundle.zip
```

- Needs Overall/Read and changes nothing.
- Prints the manifest, the signature status (`signed by <fp>`, `unsigned` or `INVALID`) and each item's `config.xml`.
- Secrets are shown as `••••` unless both `--passphrase-stdin` and `--show-secrets` are given **and** the scheme is passphrase. RSA-scheme bundles can only be opened by their recipient controller, and only shown masked.
- Applies the same limits and path validation as import.

## `list-promotion-requests`

```text
java -jar jenkins-cli.jar list-promotion-requests FOLDER [--state OPEN|APPROVED|APPLIED|FAILED|EXPIRED|WITHDRAWN|ALL] [--format json|text]
```

Needs Item/Read on `FOLDER`. Text columns: `ID  STATE  REQUESTER  APPROVER  SOURCE  ITEMS  CREATED  EXPIRES`.

## `approve-promotion-request`

```text
java -jar jenkins-cli.jar approve-promotion-request FOLDER REQUEST_ID [--format json|text]
```

Same rules as the HTTP `approve` endpoint. Exit codes:

| Result | Exit code |
|---|---|
| `APPLIED` | `0` |
| `SELF_APPROVAL` | `6` |
| `SOURCE_CHANGED` (returned to `OPEN`) | `8` |
| `REQUEST_EXPIRED` / `REQUEST_NOT_OPEN` | `9` |
| `FAILED` | `5` |
