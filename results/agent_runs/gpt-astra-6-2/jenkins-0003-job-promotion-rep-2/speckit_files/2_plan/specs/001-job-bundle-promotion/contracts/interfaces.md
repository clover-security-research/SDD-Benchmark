# Promotion interfaces, version 1

All paths below are relative to the Jenkins context path. The proposed Stapler action base B is `promotion/` at the root or under an item's existing URL. Path arguments in JSON are full item names or bundle-relative names as indicated, never filesystem paths. Escape all names, warnings and XML when rendering Jelly.

| Operation | Input | Success |
|---|---|---|
| GET B/export (item) | Optional redacted-only mode | Redacted ZIP attachment |
| POST B/export (item) | Confidential passphrase for authorized secrets | Streamed .jbundle |
| POST B/import (destination) | Multipart bundle, confidential passphrase if encrypted, boolean apply (default false) | Preview, applied result or open request |
| POST B/tree, B/pull (destination) | Named active link, source parent for tree or selected source paths for pull, optional apply for pull | Visible children or import-equivalent result |
| POST B/submit | Caller-bound preview ID and revision | Applied result or open request |
| GET B/requests, B/history | Destination, optional cursor | Visibility-filtered summaries |
| POST B/requests/{id}/refresh or /approve | Expected review revision | Revised open request or disposition |
| POST B/sources/test, /sources/confirm, /protect (relative to B) | Folder-scoped source settings, observed fingerprint, or protected flag | Test diagnostic, verified source or saved policy |
| POST promotion/trusted/accept | Fingerprint, destination folder binding, source scope, secret grant | Administrator acceptance record |

Import is available at folders with Create and at the root to administrators. Root operations still check item rights. Peer browsing and transfer use dedicated POST endpoints under promotion/peer/ with signed requests and responses. Bind protocol version, source and target fingerprints, grant, destination, operation, body digest, timestamp and one-use random nonce in an unambiguous signed encoding. Enforce a five-minute clock window and nonce cache across worker threads. A grant supplies the restricted source identity for item filtering. Require HTTPS and pin the confirmed peer identity. Use standard JCA RSA signatures (SHA256withRSA) and hybrid encryption for the transfer payload (fresh AES-GCM key wrapped with pinned recipient RSA-OAEP, explicit SHA-256/MGF1-SHA-256). Fail closed for unsupported keys. Require matching identity, scope and selection on receipt.

Promote to opens an authenticated target landing page with an expiring opaque selection handle bound to both peers and destination. Resolve it through the verified link, recheck delegation, and render preview. Only deliberate target submission can change configuration. Stapler state changes require POST and normal Jenkins crumb processing for sessions. API tokens retain normal Jenkins token handling.

JSON preview carries previewId, revision, source, destination, expiry, and rows with path, type, action (create/update/unchanged), masked before/after and typed warnings. Reuse that representation in UI and history. Report unresolved or invisible credential references identically. Withhold unreadable target configuration from proposers. Return 200 for preview/applied, 201 for new requests, 400 for invalid input, 403 for unauthorized operations, 404 for invisible objects, 409 for stale state or conflicting type, 410 for expiry and 413 for size limits. Return a stable reason code and safe message. Retried approval returns the recorded disposition.

Server CLI commands export-bundle ITEM, import-bundle DEST [--apply], list-promotion-requests DEST and approve-promotion-request ID use the same services and authenticated actor. Stream bundle bytes on stdout for export and stdin for import. Reserve stderr for diagnostics. Accept passphrases via a separate confidential client-side input, e.g. a protected local file supplied through the client, never a literal argument or server-side path. Provide bundle-inspect as a local CLI client mode taking a file and optional second file for masked comparison without a running controller.
