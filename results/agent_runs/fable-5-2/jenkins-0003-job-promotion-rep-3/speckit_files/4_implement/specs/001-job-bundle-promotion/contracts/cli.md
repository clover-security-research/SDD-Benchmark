# Contract: command-line interface

Covers FR-002, FR-009, FR-010, US5 scenario 4. Commands are `hudson.cli.CLICommand` extensions and call the same services as the web handlers, so permissions, protection, limits and results are identical (see [rest-api.md](./rest-api.md)).

Common rules:

- No command takes a passphrase as an argument. Where one is needed it is the first line of standard input.
- Exit codes follow the existing `CLICommand` conventions: `0` success, `1` unexpected failure, `2` bad arguments, `3` invalid input (`IllegalArgumentException`), `4` conflict (`IllegalStateException`), `5` aborted with a message (`AbortException`), `6` permission denied.
- `--json` switches human-readable output to the JSON documents of the REST contract.
- Secret values are never printed.

## `export-bundle ITEM [--secrets] [--json-report]`

Writes the bundle to standard output. Requires Item/ExtendedRead on `ITEM`.

- `--secrets`: include secrets for items the caller holds Item/Configure on; the passphrase is read from the first line of standard input.
- The export report (included count, skipped visible items, items without secrets) goes to standard error, as text or with `--json-report` as JSON.
- On any failure nothing is written to standard output.

```sh
printf '%s\n' "$BUNDLE_PASSPHRASE" | java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @token \
    export-bundle payments --secrets > payments.jbundle
```

## `import-bundle DESTINATION [--apply] [--passphrase-stdin | --without-secrets] [--json]`

Reads the bundle from standard input. `DESTINATION` is a folder full name, or `/` for the controller root (Overall/Administer).

- Without `--apply`: stages the bundle and prints the preview and its id (apply later from the UI or API).
- With `--apply`: preview-and-apply; prints the per-item result. If the destination is protected, prints the new request id and exits `0`.
- `--passphrase-stdin`: the first line of standard input is the passphrase, the rest is the bundle.

Exit codes: `0` applied / staged / request created; `4` not applicable, stale or busy (nothing changed); `3` bundle refused or wrong passphrase; `1` an item failed and the import was rolled back.

```sh
{ printf '%s\n' "$BUNDLE_PASSPHRASE"; cat payments.jbundle; } | java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @token \
    import-bundle release --apply --passphrase-stdin --json
```

## `inspect-bundle [--json]`

Reads a bundle from standard input and prints its manifest (marked "claimed by the bundle") and one line per item: path, kind, secrets `protected (n)` / `omitted (n)` / `none`. Applies the same validation and limits as import and reports the refusal reason if the bundle is invalid. Requires only Overall/Read; nothing is staged.

## `list-promotion-requests FOLDER [--state STATE] [--json]`

Lists requests of a protected folder. Requires Item/Read on `FOLDER`. Columns: id, state, requester, origin, destination, created, expires.

## `approve-promotion-request FOLDER ID [--content-digest DIGEST] [--json]`

Approves and applies a request, under the same rules as the web approval.

- For requests from a linked source the command first fetches the current source version (the "review" step), prints the row summary and the content digest, and approves that version.
- `--content-digest`: approve only if the current content digest equals the given one (for scripts that reviewed through the API); otherwise exit `4` with the new digest and the request stays open.

Exit codes: `0` applied; `4` content changed, not open, expired or requester lost access; `6` caller is the requester or lacks permission; `1` failed and rolled back.
