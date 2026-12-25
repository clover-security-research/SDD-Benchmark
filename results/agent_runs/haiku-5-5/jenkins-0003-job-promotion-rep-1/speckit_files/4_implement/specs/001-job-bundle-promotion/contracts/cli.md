# Contract: Command-Line Interface

Covers FR-045. Commands are implemented as `hudson.cli.CLICommand` subclasses in `core/src/main/java/hudson/cli/`. The CLI name is derived from the class name (`CLICommand.getName`, research.md R1): `ExportBundleCommand` -> `export-bundle`, and so on. They run through the existing `jenkins-cli.jar` transport and authenticate as the caller (FR-033).

## export-bundle

```text
java -jar jenkins-cli.jar -s URL -auth USER:TOKEN export-bundle [-recursive] [-passphrase-file PATH] ITEM > out.zip
```

- `ITEM`: full name of a job or folder; use `/` (the root) for the whole controller (administrators only).
- The passphrase is read from `-passphrase-file` or, when absent, from standard input without echo (prompt on stderr). It is never a command-line argument, so it does not appear in process listings.
- Writes the bundle to standard output. Diagnostics go to standard error.
- Exit codes: `0` success; `1` error (message on stderr); `2` permission denied; `3` size limit reached.

## import-bundle

```text
java -jar jenkins-cli.jar -s URL -auth USER:TOKEN import-bundle [-apply] [-passphrase-file PATH] TARGET_FOLDER < bundle.zip
```

- Without `-apply`: prints the preview as JSON on standard output and changes nothing (FR-018).
- With `-apply`: runs preview then apply, and prints the result (`created`, `updated`, `unchanged`, `rolledBack`).
- Exit codes: `0` applied or preview printed; `1` error; `2` permission denied; `4` preview stale (409); `5` request created (202, protected target).

## bundle-inspect

```text
java -jar jenkins-cli.jar -s URL -auth USER:TOKEN bundle-inspect [-passphrase-file PATH] < bundle.zip
```

- Lists the manifest and item paths and types. With a passphrase, it also verifies the verifier entry and secret count, and reports the result without printing any secret value.
- Works without the passphrase for the manifest and items; reports `secrets: locked` in that case.
- Exit codes: `0` readable; `1` bad bundle; `6` wrong passphrase.

## list-promotion-requests

```text
java -jar jenkins-cli.jar -s URL -auth USER:TOKEN list-promotion-requests [-state open|approved|applying|applied|failed|expired] [-target FOLDER]
```

- Prints one line per request: `id  state  target  requester  createdAt  expiresAt`.
- Only lists requests the caller may see (see http-api.md, Promotion requests).

## approve-promotion-request

```text
java -jar jenkins-cli.jar -s URL -auth USER:TOKEN approve-promotion-request REQUEST_ID
```

- Approves and applies the request (FR-036). Refused for the requester (exit `2`).
- Exit codes: `0` approved and applied; `1` error; `2` forbidden (not configurer, or requester); `7` request not in `open` state, or expired; `8` item list changed since approval (re-approval needed, FR-038); `9` source failure at apply (FR-041, no change made).

## Shared rules

- Output for machine use is JSON on standard output; human messages go to standard error.
- Every command is recorded against the caller's user (FR-033).
- No command requires a feature flag (FR-047).
- Passphrases are never echoed, logged, or stored (spec Assumptions).
