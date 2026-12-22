# Promotion interfaces

## Bundle format

V1 is a ZIP containing UTF-8 `manifest.json` and numbered `items/<index>.xml` entries. The manifest contains version, source URL and fingerprint, exporter, export time, referenced plugin versions and ordered item records with relative path, detected type and configuration entry. Relative paths use slash-separated Jenkins names with an empty selected-root path. The importer maps the selected root to the caller's chosen name under the target group. Secret slots in XML refer to authenticated, encrypted material with versioned protection metadata. Portable exports use a passphrase-derived key with a fresh salt and bounded KDF parameters. Linked envelopes restrict decryption to the verified recipient. Authenticate the manifest and item bindings with the protected content. Reject unsupported protection parameters before loading item XML. Publish the concrete field schema, algorithm identifiers and interoperability fixtures with the implementation.

## Browser and HTTP

Item actions expose Export Bundle, Promote to… and Promotion History. Folder actions expose source configuration, protection, Promote from…, Import Bundle and Promotion Requests. Global settings cover limits and retention. Put Stapler actions beneath the relevant item/group and use explicit controller-root authorization. Browser forms and API-token callers share these operations.

| Operation | Input | Result |
|---|---|---|
| Export | Item and protected passphrase input when required | Bundle download or safe disclosure/validation error |
| Upload or linked preview | Bundle plus protected passphrase input, or active link plus source path, and target root name | Preview ID, expiry, item actions and warnings, masked side-by-side diff |
| Apply | Preview ID or preview inputs with explicit apply intent | Committed outcome, unchanged outcome, or pending request ID |
| Start handoff | Authorized source selection, configured target and destination | Target preview URL with opaque staging reference |
| Refresh or approve | Request ID and reviewed generation | Updated review, applied outcome or safe failure |
| History or list requests | Authorized item or destination | Visibility-filtered records |
| Verify or retest source | Source URL/link and expected fingerprint where applicable | Verified fingerprint or sanitized failure with HTTP status when available |

Use POST for state-changing actions and sensitive inputs. Target browser requests use the normal session and crumb protections, while valid API tokens use Jenkins' existing handling. Treat unauthorized resources as inaccessible without returning their metadata. Map invalid inputs to 400, inaccessible resources to 403 or 404 as appropriate, stale reviews and conflicting claims to 409, expired authorized references to 410, and excessive uploads to 413. Return 202 when approval is pending. Never place secrets or passphrases in URLs or response diagnostics.

## Controller operations

Expose identity discovery and dedicated authenticated browse, pull and handoff staging operations. Bind authenticated peer requests to the specific operation, destination, selection, payload and freshness context. Require verified identity, request integrity, replay protection and current scope before returning content. Discovery may follow bounded, validated redirects. A failed or expired handoff must be restarted. Following a handoff link only opens the preview under the authorized target session.

## CLI and audit

- `export-bundle ITEM` streams the portable archive to stdout. `bundle-inspect` reads an archive and prints authorized, masked metadata.
- `import-bundle DESTINATION --name NAME` reads a bundle from stdin and produces a preview by default. `--apply` requests preview and apply under the same protection rules.
- `list-promotion-requests DESTINATION` lists visible requests. `approve-promotion-request DESTINATION ID --generation N` binds approval to a revision.
- Supply a passphrase over standard input for export. For import or inspection with a passphrase, select framed stdin mode with a bounded UTF-8 passphrase line followed by archive bytes. Passphrase input travels over the authenticated CLI transport and stays out of arguments. Use Jenkins CLI errors and exit codes.
- Publish a post-commit audit extension event with attempt ID, importer, approver, provenance and item actions. Consumers must tolerate delivery retries. Record export, pull and request counters and preview-to-apply median in bounded telemetry. Emit sanitized fine-grained diagnostics.
