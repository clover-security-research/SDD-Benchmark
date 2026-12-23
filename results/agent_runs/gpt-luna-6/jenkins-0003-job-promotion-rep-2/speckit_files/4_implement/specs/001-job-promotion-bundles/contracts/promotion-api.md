# Promotion HTTP and CLI Contract

This contract is implemented by Jenkins core through Stapler endpoints and `CLICommand` extensions. HTTP paths are rooted at the Jenkins context path and `/promotion/api/v1`; clients must not assume Jenkins is deployed at `/`. Requests use the authenticated Jenkins user or automation account. Browser POSTs require the normal Jenkins crumb/session protections. Controller-to-controller endpoints additionally require a trusted instance identity and a signed request.

## Common representations

JSON requests and responses use UTF-8. The `Authorization` scheme is the same Jenkins authentication configured by the controller. A preview response contains item action, path, type, masked field differences, and compatibility warnings; it never contains portable secret values or ciphertext. Staged bundle bodies are bounded by the destination’s configured maximum and staging retention.

### Preview response

```json
{
  "previewId": "opaque-id",
  "expiresAt": "2026-12-23T10:00:00Z",
  "state": "READY",
  "items": [
    {
      "relativePath": "team/build",
      "itemType": "hudson.model.FreeStyleProject",
      "action": "UPDATE",
      "changes": [
        {"field": "builders[0].command", "old": "echo old", "new": "echo new"},
        {"field": "credentials.password", "old": "••••", "new": "••••", "secret": true}
      ],
      "warnings": []
    }
  ],
  "warnings": []
}
```

The JSON shape is illustrative; `previewId`, paths, action values, and mask behavior are contractual. Clients must treat fields they do not recognize as opaque and must never infer secret values from diffs.

## HTTP operations

| Method and path | Purpose | Success |
|---|---|---|
| `POST /promotion/api/v1/bundles` | Upload a file bundle as multipart form data, or request a linked pull, and stage a preview. Form fields include the destination `target`, selected relative paths, optional passphrase, and `mode` (`PREVIEW` by default or `PREVIEW_AND_APPLY` for release automation). | `200` with Preview response, or with the applied transaction result for `PREVIEW_AND_APPLY`; protected targets return a request instead of applying. |
| `GET /promotion/api/v1/previews/{previewId}` | Read the current preview owned by the authenticated actor or an authorized reviewer. | `200` with Preview response. |
| `POST /promotion/api/v1/previews/{previewId}/apply` | Apply an unprotected-folder preview, or create a protected-folder request if the target or an ancestor is protected. Body may include an idempotency key. | `200` with applied transaction result, or `202` with request ID and `OPEN` state. |
| `POST /promotion/api/v1/previews/{previewId}/refresh` | Refresh an open request’s source content and preview without opening another request. | `200` with replacement Preview response. |
| `GET /promotion/api/v1/requests?folder={path}&state={state}` | List promotion requests visible to the caller. | `200` with request summaries. |
| `POST /promotion/api/v1/requests/{requestId}/approve` | Approve and apply an open request. Requires permission to configure the protected folder and a different user from the requester. | `200` with applied result. |
| `POST /promotion/api/v1/requests/{requestId}/deny` | Deny an open request. | `200` with updated request state. |
| `GET /promotion/api/v1/history/{itemPath}` | Read applied promotion history for an item. Requires `Item.READ`. | `200` with redacted history entries. |
| `GET /promotion/api/v1/sources/{linkId}/items?path={relativePath}` | Browse the linked source item tree. | `200` with visible source entries and item types. |
| `POST /promotion/api/v1/sources/{linkId}/pull` | Ask a trusted source controller to return the selected bundle content for preview. Controller signature, timestamp (no more than five minutes old), nonce, and trust are mandatory. | `200` with staged preview or a structured connection/trust error. |
| `POST /promotion/api/v1/handoffs` | Create a short-lived, one-use signed source-side handoff for the selected source item(s) and a verified destination. The browser submits it to the destination, where the user’s destination session reviews the preview. | `201` with a destination form-post handoff token and expiry. |
| `GET /promotion/api/v1/statistics` | Read promotion counters and preview-to-apply duration aggregates. Requires controller management permission. | `200` with counters. |
| `POST /promotion/api/v1/folders/{folderPath}/sources` | Add a named source-controller link to a folder. Requires folder configure permission. | `201` with link ID and observed identity fingerprint; the link remains unusable until verified. |
| `POST /promotion/api/v1/folders/{folderPath}/sources/{linkId}/verify` | Follow redirects, inspect the final response, and verify the source instance identity. | `200` with verified fingerprint, final HTTP status, and bounded sanitized excerpt. |
| `DELETE /promotion/api/v1/folders/{folderPath}/sources/{linkId}` | Remove a folder-scoped source link. | `204`. |
| `PUT /promotion/api/v1/folders/{folderPath}/protection` | Enable or disable protected-folder review. Requires folder configure permission. | `200` with the resulting protection state. |
| `POST /promotion/api/v1/trusted-controllers` | Accept a destination controller identity. Requires controller administration permission. | `201` with accepted fingerprint and administrator identity. |
| `DELETE /promotion/api/v1/trusted-controllers/{fingerprint}` | Revoke a trusted controller. | `204`. |

The source trust administration endpoint accepts/revokes a destination controller identity only for a controller administrator. Folder link creation, retesting, and protection updates are scoped to the folder and require its existing configure permission.

### Apply result

An applied result contains `transactionId`, `state: "APPLIED"`, per-item `CREATE`/`UPDATE` outcomes, and redacted warnings. An unchanged item is reported in preview and not rewritten. A protected-folder submission returns a request, not an applied result. A request cannot be approved by its requester.

### Errors

Error bodies contain a stable `code`, a human-readable `message`, and optional bounded `details`. They never include secrets, passphrases, authorization headers, or raw untrusted configuration.

| HTTP status | Codes and meaning |
|---|---|
| `400` | `INVALID_BUNDLE`, `INVALID_PATH`, `UNSUPPORTED_SCHEMA`, `WRONG_PASSPHRASE`, `CONFLICT`, `STALE_PREVIEW`, `ITEM_LIST_CHANGED`. No mutation has occurred for invalid/stale/conflicting previews. |
| `401` / `403` | `AUTHENTICATION_REQUIRED`, `PERMISSION_DENIED`, `CONTROLLER_NOT_TRUSTED`. |
| `404` | `PREVIEW_NOT_FOUND`, `REQUEST_NOT_FOUND`, `SOURCE_NOT_FOUND`; also used where revealing resource existence would bypass item permissions. |
| `409` | `APPLY_FAILED`, `ROLLBACK_FAILED`, `REQUEST_NOT_OPEN`, `SELF_APPROVAL`, or concurrent target modification. The response identifies whether rollback completed. |
| `413` | `BUNDLE_TOO_LARGE`, before destination item changes. |
| `422` | `SOURCE_UNAVAILABLE`, `IDENTITY_MISMATCH`, `INVALID_SIGNATURE`, `EXPIRED_SIGNATURE`, `REPLAYED_NONCE`, or a controller response that is not an identity response. Details include HTTP status, content type, and a short sanitized response excerpt where useful. |
| `410` | `PREVIEW_EXPIRED` or `REQUEST_EXPIRED`. |

## CLI commands

Commands are registered by `@Extension` classes extending `CLICommand`. They use the caller’s authenticated Jenkins identity and the same item-level authorization rules as HTTP operations.

```text
job-bundle-export JOB --output FILE [--passphrase-stdin]
job-bundle-inspect FILE [--passphrase-stdin] [--format text|json]
job-bundle-import FILE --into FOLDER [--passphrase-stdin] [--apply]
promotion-preview-apply PREVIEW_ID
promotion-request-list [--folder FOLDER] [--state OPEN|APPROVED|EXPIRED]
promotion-request-approve REQUEST_ID
promotion-request-deny REQUEST_ID
```

`job-bundle-import` previews by default and writes the preview ID and redacted preview to stdout; `promotion-preview-apply` applies that exact staged preview. `--apply` is the release-automation shortcut: it creates and evaluates a preview and applies in one authenticated operation when the destination is not protected. For protected folders it creates a request and prints the request ID. Export requires `EXTENDED_READ` for a redacted export; extracting portable secret values also requires `CONFIGURE`. Commands return non-zero on invalid input, authorization failure, rejected bundle, failed apply, or failed rollback. Output is JSON only when requested or when the command’s documented machine-readable flag is used; diagnostics go to stderr and are redacted.

## Bundle file format

A generated file is a ZIP archive:

```text
manifest.json
items/<normalized-relative-path>/config.xml
```

`manifest.json` is UTF-8 JSON with `schemaVersion`, `bundleId`, `sourceController`, `exportedBy`, `exportedAt`, `partial`, `items`, plugin references, secret-protection metadata, and payload digests. Each item record has its relative path, Jenkins item type, config entry, config digest, and secret-envelope references. Secret fields use a random bundle content key and AES-GCM with unique 12-byte nonces, a 128-bit tag, and associated data bound to bundle ID, item path, and field path. A file export wraps the content key using a passphrase-derived PBKDF2-HMAC-SHA-256 key, at least a 128-bit random salt, and a stored bounded work factor. A linked transfer wraps the content key with RSA-OAEP-SHA-256 for the verified destination identity. A bundle with secret envelopes must use passphrase protection for a file export; a bundle with no secrets may mark `secretProtection` as `NONE`.

Readers must validate schema version, all digests, normalized unique paths, entry count, and XML before applying. They must enforce the configured size cap against actual compressed input and aggregate expanded bytes, reject unsafe or duplicate paths, validate KDF parameters before deriving a key, and map validated entries to generated staging paths rather than extracting archive-provided paths. Unknown optional manifest fields are ignored; unknown required schema versions are rejected. Re-exporting or applying a bundle does not rewrite source metadata.

## Authorization rules

- Export reads only source items the actor may inspect; inaccessible descendants are omitted and set `partial: true`.
- Recoverable secret extraction additionally requires `Item.CONFIGURE` for the source item.
- Destination creation requires `Item.CREATE` on the parent; update requires `Item.CONFIGURE` on each existing target; conflicts are never resolved by replacing an item of a different type.
- Folder link/protection management requires configure permission on that folder. Acceptance of a trusted controller requires controller administration permission.
- Approvals require folder configure permission and a user distinct from the requester. Reading history requires item `READ`.
- Release automation uses a dedicated authenticated Jenkins identity and receives no permission bypass.
