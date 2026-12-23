# Account Move Interface Contract

The application uses its existing typed tRPC API for control operations and Next.js route handlers for binary transport. All procedures are gated by the `account-move` feature flag. Signed-in operations use `authedProcedure`; administrator batch/review operations use `authedAdminProcedure`. Service methods repeat ownership and authorization checks.

## Control Plane: `accountMove` tRPC Router

| Procedure | Access | Input | Result |
|---|---|---|---|
| `createExport` | Signed-in user | Empty input | Export ID and lifecycle state; link only when ready |
| `getMyExport` | Signed-in user | Empty input | Current export status, size, expiration, and ready download URL |
| `deleteExport` | Signed-in owner | Export ID | Deleted state; public token is invalid immediately |
| `previewImport` | Signed-in user or admin | Staged source ID, or Cal.com origin + API key | Import ID, category counts, planned creates/updates/skips, conflicts, and warnings |
| `confirmImport` | Signed-in user or admin | Import ID and explicit confirmation | Queued import ID/status; never accepts destination user ID for self-service imports |
| `getImportReport` | Initiator; any instance import for admin | Import ID | Status and per-category counts/warnings; no credential material |
| `retryImport` | Initiator; any instance import for admin | Import ID | Queued status and latest report/checkpoints |
| `createAdminImportBatch` | Instance admin | List of staged bundle/link source IDs | Batch ID and one import ID/status per source |
| `listAdminImports` | Instance admin | Cursor, status/date filters | Paginated import/batch metadata and safe source summary |
| `setImportSizeLimit` | Instance admin/config surface | Positive byte count | Persisted/configured maximum; defaults to 200 MiB |

For sign-up by import, use the existing sign-up flow with a validated staged bundle reference and chosen password. The server checks signup availability and email uniqueness before user creation, derives email verification from the signed bundle manifest, then redirects to the bookings page. Admin account creation sends password setup instructions after account creation completes.

## Binary and Public Routes

### `POST /api/account-move/bundles`

- Requires an authenticated user; an admin may stage sources for batch import.
- Accepts multipart `file` and a bounded metadata field. Streams to private object storage and enforces configured bytes while receiving; rejects invalid archive type/version and expanded-size violations during validation.
- Returns only `{ sourceId, sizeBytes, sha256, status }`; never returns archive contents or credentials.
- Does not accept credentials or destination account IDs.

### `GET /api/account-move/exports/{token}`

- Anonymous bearer-link download. Hashes token and requires a matching `READY` export with `expiresAt > now` and no deletion/replacement marker.
- Streams archive as an attachment, sets private/no-store cache policy, and does not redirect to an unauthenticated object URL.
- Returns a generic not-found response for invalid, expired, deleted, and replaced links.

## Source URL and Cal.com Constraints

- Bundle URL input is normalized and fetched server-side using the validated redirect policy in [research.md](../research.md). The caller receives a staged source ID, not a remote URL to be fetched later without revalidation.
- Cal.com API keys are accepted only during preview/fetch, sent as bearer authorization to the selected service origin, redacted from logs/errors, and discarded before response. The normalized source bundle may be retained as the user-authorized import source, but never the key.
- API errors expose only status and a short sanitized response excerpt; strip credentials, cookies, and HTML scripts before report persistence.

## Bundle Contract

The bundle is versioned and validated as described in [data-model.md](../data-model.md). All source IDs are opaque mapping hints only; destination IDs are created on import. A future incompatible format requires a new `formatVersion` and adapter, not reinterpretation of an existing version.

