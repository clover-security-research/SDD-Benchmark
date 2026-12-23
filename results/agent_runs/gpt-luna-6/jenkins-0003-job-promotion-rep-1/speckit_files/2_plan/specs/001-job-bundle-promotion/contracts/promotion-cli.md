# Promotion CLI Contract

These are Jenkins server-side CLI commands registered through core `CLICommand` extensions. They authenticate as the connecting Jenkins user and use the same `PromotionService`, item permissions, preview/apply gates, request state transitions, and audit events as the HTTP API. User IDs are never accepted as an override. Bundle paths are local to the CLI client unless a command explicitly streams standard input/output.

## Commands

| Command | Arguments and options | Behavior / authorization |
|---|---|---|
| `promotion-export ITEM -o FILE` | `ITEM` is a Jenkins full item name. Optional `--passphrase-stdin` reads a passphrase without echo; `-o -` writes bundle bytes to stdout. | Requires permission to inspect the item; access to secret values requires configure permission. Exports nested visible items, marks partial folder exports, excludes credential values, enforces configured size limit. Never writes passphrases or secret values to stderr/logs. |
| `promotion-inspect FILE` | Bundle path or `-` for stdin; optional `--passphrase-stdin` for secret-aware validation. | Validates format, paths, integrity, size, and passphrase without applying. Prints readable manifest and redacted item summaries only. |
| `promotion-import FILE DESTINATION` | Optional `--passphrase-stdin`; `--preview-only`; default behavior prints preview and does not apply; `--apply` requests application after generating a preview. | Requires `Item.CREATE`/`Item.CONFIGURE` as applicable. An unprotected destination can apply after the preview is returned in the command result; a protected destination opens a request and never applies immediately. Destination permission and content digest are rechecked at apply. |
| `promotion-request-list [DESTINATION]` | Optional `--state OPEN|APPROVED|APPLYING|APPLIED|EXPIRED`; optional destination full name. | Lists only requests visible to the caller. |
| `promotion-request-refresh REQUEST_ID` | Request ID. | Requester refreshes an OPEN linked-source request; the selected item list must remain available. |
| `promotion-request-approve REQUEST_ID` | Request ID. | Requires configure permission on the protected destination and a caller different from the requester. Fetches current linked content for the approved item list, validates state/digest, then applies transactionally. |

## Output and failure behavior

- Human-readable output is the default. `--format json` emits the corresponding manifest, preview, request, or history-safe result as JSON with the same redaction rules.
- Mutating commands require a successful Jenkins authentication. API token authentication uses Jenkins' standard CLI transport; interactive CLI prompts must not echo passphrases.
- Invalid bundles, wrong passphrases, missing permissions, stale previews, expired requests, unavailable source items, rejected peer identity, and exceeded limits return non-zero status with a concise actionable error. A failed multi-item apply reports rollback completion; rollback failures identify affected item paths without printing configuration or secret values.
- No command supports `--user`, source credential injection, or a permission-bypass flag.
