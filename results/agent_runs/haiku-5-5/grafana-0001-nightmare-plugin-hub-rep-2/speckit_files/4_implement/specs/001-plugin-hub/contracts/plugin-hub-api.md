# Contract: Plugin Hub API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Plan**: [../plan.md](../plan.md)

Plugin Hub exposes two surfaces. Both are used by the frontend in `public/app/features/plugins/hub/` and by other API clients.

1. **App SDK resources** in the `plugins.grafana.app` group (version `v0alpha1`), generated from `apps/plugins/kinds/` with `make gen-apps`. Used for reading and listing entries, policies, keyring metadata and stack installations, with standard watch and list semantics.
2. **Custom routes** for lifecycle actions, which need server-side checks beyond CRUD (separation of duties, verification, download, reconciliation). These are thin HTTP routes registered in `pkg/api/` that call the `pluginhub` service.

Nothing in this contract changes the existing `POST /api/plugins/:pluginId/install` route, which keeps serving public installs unchanged.

## Availability and common rules

- **Feature gate**: every route and resource returns `404 Not Found` unless the `pluginHub` toggle is on and the Enterprise license feature is present (FR-040). `404` is used instead of `403` so the feature's existence is not revealed to unlicensed stacks. Decision recorded here; change it if product prefers otherwise.
- **Account scope**: every request resolves the account from the caller's stack. Entries from other accounts are returned as `404` (FR-008), never `403`, so entry IDs cannot be probed.
- **Authentication**: standard Grafana session or API token. No new auth mechanism.
- **Errors**: use the platform's standard error response body. Machine-readable `reason` codes come from the FR-015 vocabulary below.

### Reason codes (FR-015)

| `reason` | Meaning | Typical HTTP status |
|---|---|---|
| `unverified_signature` | Signature missing where required, or cannot be verified | 422 |
| `invalid_signature` | Signature present but invalid, or files modified after signing (FR-020) | 422 |
| `key_not_in_keyring` | `keyId` not in the account keyring (FR-018) | 422 |
| `origin_mismatch` | Install origin does not match `rootUrls` (FR-019) | 422 |
| `internal_list_violation` | Unsigned plugin whose ID is not on the internal list (FR-021, FR-023) | 422 |
| `untrusted_source` | Source not on the allowed-source list (FR-011, FR-012) | 422 |
| `checksum_mismatch` | A manifest file checksum does not match after unpacking (FR-013) | 422 |
| `source_unreachable` | Artifact source temporarily unavailable; retryable (edge case) | 503 with `Retry-After` |
| `not_approved` | Install of an entry whose status is not `approved` (FR-010) | 409 |
| `revoked` | Entry revoked; no new install or update (FR-006) | 409 |
| `already_exists` | Same plugin ID and version already in the account (FR-007) | 409 |
| `already_approved` | Concurrent approval lost the race (edge case) | 409 |
| `self_approval` | Approver is the submitter (FR-004) | 403 |
| `missing_permission` | Caller lacks the required action (FR-002, FR-009) | 403 |
| `major_version_boundary` | Pin or update would cross a major version without an explicit action (FR-035) | 409 |

## 1. App SDK resources (`plugins.grafana.app/v0alpha1`)

| Kind | Plural | Scope | Read permission | Write |
|---|---|---|---|---|
| `CatalogEntry` | `catalogentries` | Namespaced (account) | `plugins.catalog:read` | Through custom routes only (not direct create/update) |
| `AccountPluginPolicy` | `accountpluginpolicies` | Namespaced (account) | `plugins.catalog:read` | Account admin via custom route |
| `AccountKeyring` | `accountkeyrings` | Namespaced (account) | Account admin | Account admin via custom route; private key never returned |
| `StackInstallation` | `stackinstallations` | Namespaced (account, stack) | `plugins:install` or stack admin | Through custom routes and the reconciler only |

**Rules**
- Direct create, update and delete of `CatalogEntry` and `StackInstallation` are refused. Status and approval fields change only through the lifecycle routes, so the separation-of-duties and verification checks cannot be bypassed.
- `AccountKeyring` responses include `keyId`, public key and metadata only. The private signing key is stored by reference (`privateKeyRef`) and is never returned (FR-027).
- Template secret values are never in any response (FR-028). Responses carry `secretFields` (names) and `secretFieldsSet` (booleans).

## 2. Custom routes

All paths are under `/api/plugins-hub/` (proposed; final prefix is confirmed with the API owners during implementation).

### Catalog and lifecycle

| Method and path | Permission | Purpose | Success |
|---|---|---|---|
| `GET /entries` | `plugins.catalog:read` | List public grafana.com entries merged with approved private entries. Query: `signatureLevel`, `status`, `pluginId`, `page`, `limit`. Each row has `signatureLevel` and `source` (FR-039 applies to custom sources). | 200 |
| `GET /entries/{entryName}` | `plugins.catalog:read` | Detail: plugin ID, version, signature level, status, `approvedBy`, `installedInThisStack`, manifest summary, file list (with checksums), requested permissions, diff against previously approved version, `template` (non-secret settings and secret field names only, masked). Submitted entries are shown to curators only (acceptance scenario 1 of US1). | 200 |
| `POST /entries` | `plugins.catalog:submit` | Submit a signed build. Body: `archiveRef` (uploaded artifact or allowed-source URL), optional `template`. Creates a `CatalogEntry` in `submitted`. | 201 |
| `POST /entries/{entryName}/approve` | `plugins.catalog:curate` | Approve. Body: `reviewedPermissions` (must equal `requestedPermissions`). Records `approvedBy` (FR-003). | 200 |
| `POST /entries/{entryName}/revoke` | `plugins.catalog:curate` | Revoke an approved entry (FR-006). Body: optional `reason`. | 200 |

**Submit rules**: `submitted` status on creation. Refuses `already_exists` (FR-007). Refuses a template with a field in both settings and secrets.

**Approve rules**: `self_approval` (403) when caller equals `submittedBy`, even with `curate` (FR-004). `missing_permission` (403) without `curate`, including account admins who lack `curate` (acceptance scenario 3). Returns `already_approved` (409) for a lost race. Copies the template into `approvedTemplate` (frozen snapshot, see data model).

### Install and stack actions

| Method and path | Permission | Purpose | Success |
|---|---|---|---|
| `POST /stacks/{stackId}/installations` | `plugins:install` | Install an approved entry into the stack. Body: `entryName` (or `pluginId` + `version`). Runs source check before download (FR-012), prefetches archive and manifest assets (FR-014), verifies, applies `approvedTemplate` for datasource plugins (FR-026). Returns the `StackInstallation`. | 202 (async, status polled via `GET`) |
| `GET /stacks/{stackId}/installations` | `plugins:install` or stack admin | List installed plugins with `installedVersion`, `latestApprovedVersion`, `pinned`, `pinnedVersion`, `behind`, `status`, `lastFailure` (FR-033). | 200 |
| `DELETE /stacks/{stackId}/installations/{pluginId}` | `plugins:install` | Remove an installed plugin from the stack. | 200 |
| `POST /stacks/{stackId}/installations/{pluginId}/pin` | `plugins:install` | Pin to `version` (must be an approved version, FR-032). Audited. | 200 |
| `DELETE /stacks/{stackId}/installations/{pluginId}/pin` | `plugins:install` | Unpin. Audited. | 200 |
| `GET /stacks/{stackId}/installations/{pluginId}/template-preview` | `plugins.catalog:read` | The non-secret settings the install will apply and the names of secret fields, secret values masked (FR-025). Visible before install (spec Decision on templates). | 200 |

**Install rules**
- `not_approved` (409) unless status is `approved` (FR-010).
- `revoked` (409) for revoked entries (FR-006).
- `missing_permission` (403) without `plugins:install` (FR-009).
- Source not on the allowed list returns `untrusted_source` (422) before any download (FR-012).
- Verification failure returns the specific reason, and nothing is loaded (US2 scenario 2).
- Install into a stack that already has the plugin is an update, not a duplicate.

### Account policy and keyring

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /account/policy` | `plugins.catalog:read` | Internal plugin IDs and allowed sources. |
| `PUT /account/policy` | Account admin | Replace internal plugin IDs and allowed sources. Adding a `custom` source and changing internal IDs are audited. The public source cannot be removed (FR-011). |
| `GET /account/keyring` | Account admin | `keyId`s, public keys, `upstreamKeysIncluded`, `signingKeyId`. Never the private key. |
| `PUT /account/keyring/signing-key` | Account admin | Create or replace the account signing key. Private key is stored through `pkg/services/secrets` and only referenced. |
| `POST /account/keyring/trusted-keys` | Account admin | Add a trusted public key (multiple keys supported, FR-022). |
| `DELETE /account/keyring/trusted-keys/{keyId}` | Account admin | Remove a trusted key. Existing installs are re-verified at their next update check, not removed. |

### Stack auto-provisioning opt-in

| Method and path | Permission | Purpose |
|---|---|---|
| `PUT /stacks/{stackId}/auto-provisioning` | Account admin | Opt the stack in or out (FR-029, FR-030). Body: `{ "enabled": true }`. Audited. |

## 3. Behavioral contracts

- **Auto-provisioning** (FR-029): after an approval, the reconciler installs the entry into every opted-in stack that does not already have the plugin. It uses the same install path and verification as a manual install.
- **Updates** (FR-031, FR-034, FR-035): the reconciler applies the latest approved version within the current major version to unpinned installs. It does not require curation review. Failed verification keeps the old version and sets `lastFailure` (FR-036).
- **Pins** (FR-032): a pinned plugin is never moved by the reconciler. Reported as `pinned` and `behind` when a newer approved version exists.
- **Revocation** (FR-006, edge cases): revoked entries are removed from the install offer. Installed copies keep running and show `revoked`. The reconciler never moves a stack onto a revoked version.

## 4. Stability

- Routes and kinds are `v0alpha1` and may change before GA. The App SDK kinds are the stable read surface for the frontend once generated.
- Changes that touch unified storage contracts follow `pkg/storage/unified/AGENTS.md` (backward-compatible in both directions).
- Public routes for installs of public plugins (`POST /api/plugins/:pluginId/install`) are not changed by this contract.
