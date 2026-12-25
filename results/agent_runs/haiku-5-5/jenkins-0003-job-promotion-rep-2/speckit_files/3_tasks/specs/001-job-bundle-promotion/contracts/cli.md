# Contract: Command-Line Interface

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R15, R21)

FR-002 and FR-007 require export and import to be available as command-line operations. They are Jenkins CLI commands (`CLICommand` subclasses, registered as extensions, as the existing commands in `cli/src/main/java/hudson/cli` are). They are run with the standard CLI, for example `java -jar jenkins-cli.jar -s $ROOT -auth user:token <command>`.

## Common rules

- Authentication is the CLI's usual one (user and API token). The token's user is the actor (FR-034).
- The passphrase is never a command-line argument. It is read from standard input when `--passphrase-stdin` is given, or from the file named by `--passphrase-file` (which must be readable only by its owner). Passing it as an argument is refused, so it cannot appear in shell history or process listings (FR-003).
- Output is human-readable by default. `--json` prints the same structure as the HTTP import response in [http-api.md](http-api.md).
- Exit codes: `0` success or nothing to do; `1` failure; `2` usage error; `3` refused by permissions, protection (request created) or preview-only mode. `3` is used when a protected folder turns the apply into a request, so scripts can tell it apart from a failure.

## export-bundle

```text
export-bundle <item-path> --output <file> [--passphrase-stdin | --passphrase-file <file>]
```

- Writes the bundle to `<file>` (refuses to overwrite unless `--force`).
- `<item-path>` is a job or folder (`team/deploy`). Folder exports include only items the user can read with `EXTENDED_READ`.
- Refused before writing when the bundle exceeds the limit (FR-006); the message names the limit.

## inspect-bundle

```text
inspect-bundle <file> [--passphrase-stdin | --passphrase-file <file>]
```

- Prints the manifest and item list. Without a passphrase it prints only the manifest (no secret values and no item configurations). With the passphrase it also verifies the secrets can be decrypted (FR-004, US4 scenario 1).
- A wrong passphrase fails and reveals nothing beyond the manifest (Edge Cases).

## import-bundle

```text
import-bundle <folder-path> --file <file> [--apply] [--passphrase-stdin | --passphrase-file <file>] [--json]
```

- Without `--apply`, prints the preview and changes nothing (FR-008, FR-009).
- With `--apply`, previews and applies in one call (FR-009). On a protected folder it creates a promotion request and exits with `3`.
- Refuses an import whose passphrase is wrong before writing anything (FR-013).

## promote

```text
promote <folder-path> --link <name> --item <relative-path> [--item <relative-path> ...] [--apply] [--json]
```

- Pulls from a linked source (FR-017). Without `--apply`, prints the preview.
- Refused with a clear message when the link is not accepted on the source (US8 scenario 4).
- No passphrase: pulls are protected to the target's identity (FR-019).

## link-add / link-test / link-remove

```text
link-add <folder-path> --name <name> --url <root-address>
link-test <folder-path> --name <name>
link-remove <folder-path> --name <name>
```

- `link-add` prints both fingerprints for comparison (FR-016). Requires `Item.CONFIGURE` on the folder.
- `link-add` prints the HTTP status and first 2 KB of the response when the source is not a Jenkins identity page (FR-015).

## protect

```text
protect <folder-path> (--on | --off)
```

- Requires `Item.CONFIGURE` on the folder (FR-032).

## requests

```text
requests <folder-path> [--state open|approved|applied|failed|expired] [--json]
request-approve <folder-path> <request-id>
request-refresh <folder-path> <request-id>
request-apply <folder-path> <request-id>
```

- `request-approve` is refused for the requester (FR-024).
- `request-refresh` is refused for anyone except the requester (US7 scenario 2).

## Out of scope for the CLI in this version

- Trust administration (`bundle-admin/trust` in [http-api.md](http-api.md)) is UI and HTTP only, because it needs an administrator's explicit action on the source.
