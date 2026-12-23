# Promotion HTTP Contract

This contract describes the proposed Jenkins Stapler JSON surface shared by the browser UI and automation. All routes are served by the destination controller unless marked as source-controller routes. They use Jenkins' normal authentication, authorization, and CSRF protections. Mutating operations are POST requests. The route names are feature-owned and may be adjusted to match existing routing conventions during implementation, but the payload and security behavior are normative for the feature.

## Common rules

- JSON requests use `Content-Type: application/json`; file uploads use `multipart/form-data` with a `bundle` file part and required passphrase field. Never put a passphrase in a URL.
- Automation authenticates as its own Jenkins user/API token. Trusted controller links authenticate controller-to-controller pulls; they do not impersonate a human or grant the human destination permissions.
- Every destination operation checks permission against the actual destination folder/item. Source selection/export checks read/configuration-inspection permission for each included item. Inaccessible nested items are omitted and reported in preview/manifest scope metadata.
- GET routes are read-only. All mutation routes require POST and normal Jenkins CSRF validation. Secrets and encrypted secret payloads are never present in responses.
- Item paths are Jenkins full names/relative item paths, never filesystem paths. Clients must use opaque preview/request IDs and must not infer storage paths.
- JSON error body shape: `{"code":"STABLE_CODE","message":"Human-readable safe explanation"}`. Error text must not include secret values or raw secret-bearing XML.

## Destination routes

| Method and route | Request | Success | Authorization and behavior |
|---|---|---|---|
| `POST /promotion/links/test` | `{"sourceUrl":"https://…"}` | `200 {"reachable":true,"controllerId":"…","displayName":"…"}` or a safe validation failure | Folder configurator. Follows only bounded, policy-checked redirects and validates final controller identity; a successful test does not establish trust. |
| `POST /promotion/links` | `{"folderPath":"…","name":"…","sourceUrl":"https://…"}` | `201 {"linkId":"…","state":"PENDING_ACCEPTANCE","controllerId":"…"}` | Folder configurator. Starts administrator-to-administrator acceptance; link cannot pull until state is `ACTIVE`. |
| `GET /promotion/links?folderPath=…` | — | `200 {"links":[…]}` | Folder configurator; returns state and verified identity metadata, never private keys. |
| `POST /promotion/previews` | JSON linked-source request below, or multipart bundle upload | `201 PromotionPreview` | Destination create/configure rights checked for every target. Validates/stages all selected items and reports warnings before any destination item changes. |
| `GET /promotion/previews/{previewId}` | — | `200 PromotionPreview` | Preview creator or a user authorized to apply/review it. Expired/unknown preview returns `404` or `410` without leaking inaccessible content. |
| `POST /promotion/previews/{previewId}/apply` | `{"revision":3,"manifestDigest":"…"}` | `200 {"state":"APPLIED","transactionId":"…","items":[…]}` or `202 {"state":"REQUESTED","requestId":"…"}` | Rechecks current permissions, source and destination versions, warnings, preview revision, and protected-folder state. Protected targets create a request, not an immediate apply. |
| `GET /promotion/requests` | optional `?folderPath=…&state=OPEN` | `200 {"requests":[PromotionRequestSummary,…]}` | Caller must be requester or have configuration rights on the protected folder. |
| `GET /promotion/requests/{requestId}` | — | `200 PromotionRequest` | Same visibility rule as listing. Returns redacted preview only. |
| `POST /promotion/requests/{requestId}/refresh` | `{"expectedRevision":3}` | `200 PromotionRequest` | Requester only while open. Re-fetches linked source versions and refreshes preview without changing the approved item list; new preview revision requires renewed review. |
| `POST /promotion/requests/{requestId}/approve` | `{"expectedRevision":4}` | `200 {"state":"APPROVED","transactionId":"…","approver":"…"}` | A different user from requester with configuration rights on the protected folder. Re-fetches latest source versions for the exact reviewed list; if source paths/versions changed, returns `409 SOURCE_CHANGED` and applies nothing. |
| `POST /promotion/requests/{requestId}/reject` | optional `{"reason":"…"}` | `200 {"state":"REJECTED"}` | Different authorized reviewer; reason is length-limited and treated as untrusted text. |
| `GET /promotion/history?itemPath=…` | — | `200 {"entries":[PromotionHistoryEntry,…]}` | Item read permission. Results contain importer, provenance, manifest digest, redacted changes, and approver when present. |

### Linked preview request

```json
{
  "destinationFolderPath": "Production",
  "source": {
    "kind": "LINKED_CONTROLLER",
    "linkId": "b4ac3f25-8b1f-4e15-a52d-a89bc98526c0"
  },
  "itemPaths": ["Payments/build", "Payments/tests"]
}
```

Each path is resolved relative to the selected linked source. Source requests are signed by the destination controller and bind the destination identity, link ID, canonical item path list, timestamp, and one-time nonce. The source returns only those items after verifying signature, link state, freshness, nonce uniqueness, and its accepted destination identity.

### Bundle upload request

Multipart fields:

- `destinationFolderPath`: required Jenkins item full name.
- `bundle`: required archive file.
- `passphrase`: required for a file-based bundle; never persisted after decryption.
- `selectedPaths`: optional JSON array selecting a subset of manifest paths; omitted means all entries.

Reject upload or expansion above the configured maximum before item XML is loaded. An invalid archive, digest, secret envelope, passphrase, item path, or unsupported item type yields a safe error and no destination changes.

## PromotionPreview response

```json
{
  "previewId": "opaque-id",
  "revision": 1,
  "state": "READY",
  "destinationFolderPath": "Production",
  "sourceKind": "LINKED_CONTROLLER",
  "createdAt": "2026-12-22T12:00:00Z",
  "expiresAt": "2026-12-23T12:00:00Z",
  "manifestDigest": "sha256:…",
  "items": [
    {
      "relativePath": "Payments/build",
      "destinationPath": "Production/Payments/build",
      "itemType": "hudson.model.FreeStyleProject",
      "outcome": "UPDATE",
      "diff": [{"path":"description","before":"old","after":"new"}],
      "warnings": [{"code":"MISSING_CREDENTIAL_ID","credentialId":"deploy-prod"}]
    }
  ]
}
```

`outcome` is `CREATE`, `UPDATE`, `UNCHANGED`, or `BLOCKED`. Diff values for secret fields are always redacted. Warnings may identify missing plugin/version, credential IDs, unmatched label expressions, omitted inaccessible items, or load compatibility concerns. No source secret, destination secret, passphrase, or encrypted secret payload is serialized into this response.

## PromotionRequest response

Request response fields include `requestId`, `protectedFolderPath`, `requester`, `sourceKind`, source link/bundle provenance, fixed `itemPaths`, `previewRevision`, `preview`, `state`, `createdAt`, `expiresAt`, `refreshedAt`, and optional `approver`/`approvedAt`. State is `OPEN`, `APPROVED`, `REJECTED`, `EXPIRED`, or `INVALIDATED`. Responses do not expose secret values or encrypted payloads.

## PromotionHistoryEntry response

Fields include `historyId`, `itemPath`, `transactionId`, `importer`, `sourceKind`, optional `sourceControllerId` or bundle ID, `manifestDigest`, `relativePath`, `outcome`, redacted `previewedChanges`, optional `approver`/`approvedAt`, and `committedAt`. History is immutable and available only to users with item-read permission.

## Status and error codes

| HTTP | Code | Meaning |
|---|---|---|
| `400` | `INVALID_REQUEST` | Invalid path, payload, passphrase field, or requested operation. |
| `403` | `PERMISSION_DENIED` | Authenticated caller lacks required destination/source permission. |
| `404` | `NOT_FOUND` | Resource is absent or not visible to caller. |
| `409` | `PREVIEW_STALE`, `DESTINATION_CHANGED`, `SOURCE_CHANGED`, `LINK_IDENTITY_CHANGED`, `REQUEST_CLOSED` | The user must refresh/review or establish trust again; no changes applied. |
| `410` | `EXPIRED` | Preview, staged payload, or request expired. |
| `413` | `BUNDLE_TOO_LARGE` | Compressed upload or expanded aggregate data exceeds configured limit. |
| `422` | `BUNDLE_INVALID`, `ITEM_LOAD_FAILED`, `UNSUPPORTED_TYPE` | Input passed transport checks but cannot safely be staged/applied. Transaction is rolled back if apply began. |
| `502` | `SOURCE_UNAVAILABLE`, `INVALID_CONTROLLER_RESPONSE` | Linked source failed, redirected outside policy, or did not prove expected controller identity. |

## Source-controller routes

| Method and route | Request | Success | Behavior |
|---|---|---|---|
| `GET /promotion/source/identity` | — | `200 {"controllerId":"…","displayName":"…","publicKey":"…"}` | Public identity metadata used for comparison; includes no secrets. |
| `POST /promotion/source/links/{linkId}/accept` | destination identity and signed challenge | `200 {"state":"ACTIVE","sourceControllerId":"…","destinationControllerId":"…"}` | Source administrator acceptance; validates request and persists accepted destination identity/key. |
| `POST /promotion/source/links/{linkId}/items` | Signed canonical destination request | `200 {"items":[…],"manifestDigest":"…"}` | Verifies trusted link, signature, timestamp, nonce, and source item permissions/scope before returning selected configuration. No user account on source is required. |

Source pull responses use the same versioned manifest and secret envelope representation. The transfer is protected by verified HTTPS, and the destination immediately re-protects imported secret values using its own Jenkins secret handling.
