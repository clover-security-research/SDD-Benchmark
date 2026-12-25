# Contract: Plugin Hub HTTP API

**Feature**: `001-plugin-hub-catalog` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This contract describes the HTTP API implemented in `pkg/api/pluginhub.go` and backed by `pkg/services/pluginhub`. The handlers only parse requests, check permissions, and map results to responses. All business rules live in the service.

All routes are under `/api/plugin-hub` and require the `pluginHub` toggle and a valid Enterprise license. When either is off, the routes return `404` and the instance behaves as before (FR-041).

## Conventions

- **Account scope**: taken from the authenticated request's account. A client cannot select another account (FR-008).
- **Errors**: `{ "message": string, "reason": string }`. `reason` is a stable code (see Error codes). Responses never include secret values (SC-005).
- **Permissions**: `pluginhub:submit`, `pluginhub:curate`, `pluginhub:install`, `pluginhub:admin`, and `pluginhub:read` (organization member; FR-043). Submit, curate, and install are independent (FR-042).
- **Idempotency**: `POST` routes marked idempotent return the existing result for identical content.

## Catalog

### `POST /api/plugin-hub/entries` (submit)

Submit a signed build. Permission: `pluginhub:submit`.

Request: multipart form with `archive` (the plugin zip) and `source` (`{ "host": string, "path": string }`), or `archiveUrl` for an allowlisted host. Either form is subject to the allowlist (FR-010).

Response `201`: `{ "entry": CatalogEntrySummary }` with `status: "submitted"`.
Response `200`: same entry, when the identical content already exists (idempotent).

Errors:
- `403 forbidden`: missing submit permission.
- `409 version_content_conflict`: same plugin and version with different content (FR-007).
- `422 verification_failed`: manifest or checksum problem (FR-012). Reason names the file.
- `422 host_not_allowed`: archive host is not allowed. No connection is made (FR-010).

### `GET /api/plugin-hub/entries` (list)

Permission: `pluginhub:read`. Query: `status`, `pluginId`, `signatureLevel`, `limit`, `cursor`.

Returns public and approved private entries together. Each item carries `signatureSource: "public" | "account"` (User Story 4). Submitted and revoked private entries are visible to curators and admins only, and are never offered for installation (FR-043, User Story 4 scenario 3).

Response `200`: `{ "items": [CatalogEntrySummary], "nextCursor": string | null }`.

### `GET /api/plugin-hub/entries/{entryId}` (detail)

Permission: `pluginhub:read`.

Returns the entry, its manifest summary, and its template (if any) as non-secret settings and secret field names with a `configured` flag. Never returns a secret value (FR-023, SC-005).

Response `200`: `{ "entry": CatalogEntryDetail, "template": TemplateView | null }`.

### `GET /api/plugin-hub/entries/{entryId}/review` (review package)

Permission: `pluginhub:curate`. Returns the review package (manifest summary, file list, requested permissions, diff or `noPriorVersion: true`). FR-003.

### `POST /api/plugin-hub/entries/{entryId}/approve`

Permission: `pluginhub:curate`. Approval is refused for the submitter of the same version (FR-004).

Response `200`: entry with `status: "approved"`, `approvedBy` set.

Errors:
- `403 forbidden`: missing curate permission (User Story 1 scenario 4).
- `403 self_approval_refused`: approver submitted this version (FR-004, User Story 1 scenario 5).
- `409 invalid_state`: entry is not `submitted`.

### `POST /api/plugin-hub/entries/{entryId}/revoke`

Permission: `pluginhub:admin`. Entry must be `approved`. Flags existing installations (FR-006).

Response `200`: entry with `status: "revoked"`.

## Installation

### `POST /api/plugin-hub/stacks/{stackId}/installations` (install)

Permission: `pluginhub:install` on the target stack or organization (FR-027). Installs reference catalog entries only; the request cannot supply an archive location (FR-014).

Request: `{ "entryId": string, "orgId"?: number, "confirmTemplate"?: boolean }`. When the entry has a template, the install requires `confirmTemplate: true` after the preview (FR-024).

Response `202`: `{ "installation": StackInstallation, "warnings": [ { "reason": "secret_not_configured", "field": string } ] }`. The install runs asynchronously and returns the installation in `installing` state. Failures appear in `state: "failed"` with a reason (FR-035, FR-015).

Errors:
- `403 forbidden`: missing install permission (User Story 2 scenario 4).
- `409 not_approved`: entry is not approved (User Story 4 scenario 3).
- `409 revoked`: entry is revoked (FR-006).
- `422 signature_invalid`: reason names the check that failed (see `verification.md`).
- `422 host_not_allowed`: source or listed asset on an unallowed host (FR-010, FR-011). No connection made.
- `429 concurrency_limit`: account concurrency limit reached; the install is queued (FR-036). Not an error for the caller in the queued case.

### `GET /api/plugin-hub/stacks/{stackId}/installations` (list)

Permission: `pluginhub:install` or `pluginhub:admin` on the stack. Returns installations with `flags` and `pinned`.

### `GET /api/plugin-hub/stacks/{stackId}/installations/{installationId}/preview`

Permission: `pluginhub:install`. Returns the template preview: non-secret settings and secret field names with `willBeConfigured` (FR-024). Never returns secret values.

### `DELETE /api/plugin-hub/stacks/{stackId}/installations/{installationId}` (uninstall)

Permission: `pluginhub:install`. Removes the installation. Not an automatic action for revoked entries (FR-006).

### `POST /api/plugin-hub/stacks/{stackId}/installations/{installationId}/update`

Permission: `pluginhub:install`. Explicit install of a newer approved version. Crossing a major version requires this call (FR-032). Explicit downgrade is allowed here and audited (FR-033 exception, spec edge case).

Request: `{ "version": string, "allowDowngrade"?: boolean }`.

## Pinning and fleet rules

### `PUT /api/plugin-hub/pins/{pluginId}` (pin)

Permission: `pluginhub:admin`. Body: `{ "version": string }`. Target must be approved and not revoked (FR-034).

### `DELETE /api/plugin-hub/pins/{pluginId}` (unpin)

Permission: `pluginhub:admin`.

### `GET /api/plugin-hub/settings` and `PUT /api/plugin-hub/settings`

Permission: read `pluginhub:read`; write `pluginhub:admin`. Holds `installConcurrency` (default 10, FR-036).

## Trust and sources

### `GET /api/plugin-hub/keyring` and `POST /api/plugin-hub/keyring/keys`

Permission: `pluginhub:admin`. Lists account keys and the current Grafana public key IDs (never the account's own key material beyond the public part). `POST` adds an account signing key.

Errors:
- `422 key_is_grafana_public`: body attempted to add a key as a Grafana public key (FR-021). No write.

### `POST /api/plugin-hub/keyring/keys/{keyId}/retire`

Permission: `pluginhub:admin`. Retired keys stop verifying new installs and updates (FR-022).

### `GET /api/plugin-hub/designations` and `PUT /api/plugin-hub/designations`

Read: `pluginhub:read`. Write: `pluginhub:admin` only (FR-020). A user with only `pluginhub:submit` gets `403` (spec edge case).

### `GET /api/plugin-hub/allowlist` and `POST /api/plugin-hub/allowlist`, `DELETE /api/plugin-hub/allowlist/{host}`

Permission: `pluginhub:admin` for changes, `pluginhub:read` for listing. Removing a host does not uninstall anything (research D16).

## Templates

### `PUT /api/plugin-hub/entries/{entryId}/template`

Permission: `pluginhub:submit` for the entry's author, or `pluginhub:curate`. Body: `{ "nonSecretSettings": object, "secrets": { [name]: string | null } }`.

Secret values are sent to the secrets service on write and are not returned. A `null` or empty value sets `configured: false` (FR-026). Response returns the `TemplateView` only (no values).

## Error codes

| Code | HTTP | Meaning |
| ---- | ---- | ------- |
| `forbidden` | 403 | Missing permission |
| `self_approval_refused` | 403 | Approver is the submitter of that version |
| `version_content_conflict` | 409 | Same version, different content |
| `invalid_state` | 409 | Action not valid for current status |
| `not_approved` | 409 | Install of a non-approved entry |
| `revoked` | 409 | Install or update of a revoked entry |
| `verification_failed` | 422 | Archive or manifest check failed |
| `signature_invalid` | 422 | Signature check failed (see verification contract) |
| `host_not_allowed` | 422 | Source or asset host not allowed; no connection made |
| `key_is_grafana_public` | 422 | Attempted to add a Grafana public key from an account request |
| `concurrency_limit` | 429 | Account concurrency limit reached |

## Compatibility

- The API is new. No existing route changes.
- With `pluginHub` off or no license, all routes return `404`, and the existing plugin install routes in `pkg/api/plugins.go` are unchanged.
