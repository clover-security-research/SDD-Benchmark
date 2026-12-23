# Promotion HTTP Contract

This contract describes the Stapler JSON and multipart surface implemented by the Jenkins core promotion feature. Routes are rooted at `/promotion`; source-controller routes are marked below. Normal Jenkins authentication, authorization, and CSRF protections apply. Mutation routes require POST.

## Common rules

- JSON operations use `Content-Type: application/json`. Bundle imports use `multipart/form-data` with a `bundle` file and passphrase field. Passphrases and API tokens must never appear in URLs.
- Automation authenticates as its own Jenkins user/API token. Controller links authorize signed controller-to-controller pulls; they do not grant the human destination user any item permissions.
- Source URLs must be HTTPS and may not contain user information or fragments. Remote responses are bounded, redirects are restricted, and the expected controller identity is verified.
- Destination operations check permissions on the actual target folder/item. The source administrator accepts a destination controller ID, public key, HTTPS URL, and explicit allowed item path prefixes. A prefix covers itself and descendants. Source items outside those paths are omitted from transfer. The destination preview reports `OMITTED_INACCESSIBLE_SOURCE_ITEMS` when any selected descendants were omitted.
- GET routes are read-only. Item paths are Jenkins logical full names/relative paths, never filesystem paths. Clients use opaque preview/request IDs and never infer controller storage paths.
- JSON errors use `{"code":"STABLE_CODE","message":"Human-readable safe explanation"}`. Error text and persisted transaction failures are sanitized to remove passphrases, secret values, and raw secret-bearing XML.
- Responses and persisted previews/history do not include plaintext secrets or encrypted secret envelopes. Linked secrets travel only in a hybrid-encrypted controller-to-controller envelope. Portable bundle secret values are protected by a passphrase-derived AES-GCM envelope.

## Destination routes

| Method and route | Request | Success | Authorization and behavior |
|---|---|---|---|
| `POST /promotion/links/test` | `{"sourceUrl":"https://…","folderPath":"…"}` | `200 {"reachable":true,"controllerId":"…","displayName":"…"}` | Folder configurator. Tests HTTPS reachability and controller identity; does not establish trust. |
| `POST /promotion/links/create` | `{"folderPath":"…","name":"…","sourceUrl":"https://…"}` | `201 {"linkId":"…","state":"PENDING_ACCEPTANCE","controllerId":"…","destinationControllerId":"…","destinationPublicKey":"…","destinationUrl":"…"}` | Folder configurator. Creates a pending folder-owned link and returns destination identity information for source-admin acceptance. |
| `GET /promotion/links?folderPath=…` | — | `200 {"links":[…]}` | Folder configurator; returns link state and identity metadata, never private keys. |
| `POST /promotion/links/activate` | `{"linkId":"…"}` | `200 {"linkId":"…","state":"ACTIVE"}` | Folder configurator. Checks source acceptance and identity/key continuity. |
| `POST /promotion/links/revoke` or `POST /promotion/links/{linkId}/revoke` | `{}` or `{"linkId":"…"}` | `200 {"state":"REVOKED"}` | Folder configurator. Revokes locally and sends a signed revocation to the source when reachable. |
| `POST /promotion/previews` | Linked JSON request below, or multipart bundle upload below | `201 PromotionPreview` | Checks destination create/configure rights, validates all selected configuration, and stages a preview without changing destination items. |
| `GET /promotion/previews/{previewId}` | — | `200 PromotionPreview` | Checks visibility and current destination permissions. Unknown preview returns `404`; inaccessible preview returns `403`. |
| `POST /promotion/previews/{previewId}/apply` | `{"revision":3,"manifestDigest":"…"}` | `200 {"state":"APPLIED","transactionId":"…","items":[…]}` or `202 {"state":"REQUESTED","requestId":"…"}` | Rechecks preview revision, destination versions, permissions, and linked-source versions. Protected targets create a request instead of applying. Stale/apply failures return `409 PREVIEW_STALE`. |
| `POST /promotion/bundles/export` | `{"itemPaths":[…],"passphrase":"…"}` | `200` ZIP response | Requires read permission for every exported item. Exports only configuration and encrypted secret payload; credential records are not included. |
| `GET /promotion/requests` | optional `?folderPath=…` | `200 {"requests":[…]}` | Requester or user with configuration permission on the protected folder. |
| `POST /promotion/requests/protect` | `{"folderPath":"…","protected":true}` | `200 {"protected":true}` | Folder configurator; stores or removes the protected-folder policy. |
| `POST /promotion/requests/refresh` or `/promotion/requests/{requestId}/refresh` | `{"requestId":"…","expectedRevision":3}` or body without ID on dynamic route | `200 PromotionRequest` | Requester only while open. Re-fetches linked-source configuration for the fixed item list; original expiry does not change. Uploaded-bundle requests cannot refresh. |
| `POST /promotion/requests/approve` or `/promotion/requests/{requestId}/approve` | `{"requestId":"…","expectedRevision":3}` or body without ID on dynamic route | `200 {"state":"APPROVED","transactionId":"…","approver":"…"}` | Different authorized user with folder configuration permission. Revalidates current source and exact staged item list, then applies through the transaction service. |
| `POST /promotion/requests/reject` or `/promotion/requests/{requestId}/reject` | `{"requestId":"…","reason":"…"}` or body without ID on dynamic route | `200 {"state":"REJECTED"}` | Different authorized reviewer. Reason is length-limited and treated as untrusted text. |
| `GET /promotion/history?itemPath=…` | — | `200 {"entries":[PromotionHistoryEntry,…]}` | Requires `Item.READ`; results contain provenance and redacted changes. |

### Linked preview request

```json
{
  "destinationFolderPath": "Production",
  "source": {"kind": "LINKED_CONTROLLER", "linkId": "opaque-link-id"},
  "itemPaths": ["Payments/build", "Payments/tests"]
}
```

The destination signs a canonical request binding its controller ID, link ID, timestamp, one-time nonce, and sorted item paths. The source verifies the destination signature, freshness, replay status, accepted link, and source-admin allowed path prefixes. It returns selected item configuration and metadata. Linked secret values are placed in a hybrid RSA-OAEP/AES-GCM envelope encrypted to the destination controller key; the destination decrypts and re-protects them using Jenkins `Secret` handling before staging.

### Bundle upload request

Multipart fields:

- `destinationFolderPath`: required destination Jenkins item full name or empty for the Jenkins root.
- `bundle`: required archive file.
- `passphrase`: required for encrypted secret payloads; never persisted after decryption.
- `selectedPaths`: optional JSON array of manifest item paths; omitted means all entries.

The compressed upload and expanded entries are bounded by the configured maximum. The archive contains `manifest.json`, configuration entries, and an optional passphrase-encrypted secret envelope. The manifest digest binds canonical manifest fields and configuration entry digests. Traversal paths, duplicate entries, unknown entries, invalid item types, tampered digests, invalid envelopes, and wrong passphrases fail before destination changes.

## PromotionPreview response

The JSON response includes `previewId`, `revision`, `state`, `destinationFolderPath`, `sourceKind`, `sourceReference`, `createdBy`, `createdAt`, `expiresAt`, `manifestDigest`, and `items`. Each item includes `relativePath`, `destinationPath`, `itemType`, `outcome`, `sourceVersion`, `destinationVersion`, `diff`, and `warnings`.

`outcome` is `CREATE`, `UPDATE`, `UNCHANGED`, or `BLOCKED`. The current diff representation is hash-only (`config.xml` path plus before/after digests), so it reveals no individual configuration values. Warning codes include `MISSING_PLUGIN`, `PLUGIN_VERSION_DIFFERENCE`, `CREDENTIAL_ID_NOT_TRANSFERRED`, `UNMATCHED_LABEL`, `ITEM_TYPE_UNAVAILABLE`, and `OMITTED_INACCESSIBLE_SOURCE_ITEMS`. Credential IDs are references only and credential records are never copied.

## PromotionRequest response

Request JSON includes `requestId`, `protectedFolderPath`, `requester`, `sourceKind`, `sourceReference`, fixed `itemPaths`, `previewId`, `previewRevision`, `state`, `createdAt`, `expiresAt`, `refreshedAt`, and optional `approver`/`approvedAt`. States are `OPEN`, `APPROVED`, `REJECTED`, `EXPIRED`, or `INVALIDATED`. Detail responses include a redacted `preview` when it remains available. The default expiry is seven days; refresh does not extend it.

## PromotionHistoryEntry response

Fields include `historyId`, `itemPath`, `transactionId`, `importer`, `sourceKind`, optional `sourceControllerId` or `bundleId`, `manifestDigest`, `relativePath`, `outcome`, `previewedChanges`, optional `approver`/`approvedAt`, and `committedAt`. History is created only after a successful transaction commit and is visible only to users with item-read permission.

## Status and error codes

| HTTP | Code | Meaning |
|---|---|---|
| `400` | `INVALID_REQUEST` | Invalid path, request payload, or operation. |
| `403` | `PERMISSION_DENIED` | Caller lacks required destination/source permission or resource visibility. |
| `404` | `NOT_FOUND` | Requested preview, request, or item was not found. |
| `409` | `PREVIEW_STALE`, `REQUEST_CLOSED`, `LINK_IDENTITY_CHANGED` | Preview/source changed, request is closed/stale, or link identity could not be verified; no changes are applied. |
| `422` | `BUNDLE_INVALID` | Uploaded archive, manifest, passphrase, digest, or item content cannot be safely staged. |
| `502` | `SOURCE_UNAVAILABLE` | Source identity/test operation failed or remote source could not be reached. |

The routes currently return `400` for general linked-preview validation failures, `409 PREVIEW_STALE` for apply failures, and `422 BUNDLE_INVALID` for upload failures. Error responses are sanitized. Oversized bodies may be rejected by the multipart parser before an application JSON error is generated.

## Source-controller routes

| Method and route | Request | Success | Behavior |
|---|---|---|---|
| `GET /promotion/source/identity` | — | `200 {"controllerId":"…","displayName":"…","publicKey":"…"}` | Public controller identity metadata; contains no secrets. |
| `GET /promotion/source/acceptance?linkId=…&destinationControllerId=…` | — | `200 {"accepted":true|false,"sourceControllerId":"…","publicKey":"…"}` | Destination activation polling. Accepted response includes acceptance actor/time. |
| `POST /promotion/source/accept` or `/promotion/source/links/{linkId}/accept` | `linkId`, `destinationControllerId`, `destinationPublicKey`, `destinationUrl`, `allowedItemPaths` form fields | `200 {"state":"ACTIVE","sourceControllerId":"…","destinationControllerId":"…"}` | Source administrator verifies the destination out of band, approves one or more path prefixes, and persists the destination identity/key. This is a human admin acceptance form, not a signed challenge. |
| `POST /promotion/source/links/{linkId}/items` | Signed destination request containing `destinationControllerId`, `timestamp`, `nonce`, `signature`, and `itemPaths` | `200 {"items":[…],"manifestDigest":"…",…}` | Verifies accepted link, signature, freshness, one-time nonce, and approved source path scope. Only selected in-scope items are returned. |
| `POST /promotion/source/links/{linkId}/revoke` | Signed destination revocation request | `200 {"state":"REVOKED"}` | Source removes the accepted destination record. |
| `POST /promotion/source/handoff` | `{"linkId":"…","destinationControllerId":"…","itemPaths":"…"}` or form fields | Redirect to destination `/promotion/showPromotion` | Requires an active accepted link and selected item paths inside the accepted source scope. The destination user authenticates and receives the normal destination preview/permission checks. |

