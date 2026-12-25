# Contract: Plugin Hub API and Configuration

**Feature**: `001-plugin-hub-catalog` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This Grafana exposes Plugin Hub through App SDK resources in the `plugins` API group (`apps/plugins`) and through a small set of actions on those resources. It also has configuration keys and a feature toggle. The contract is described here, not in full OpenAPI. Generated specs appear after `make swagger-gen` and `make generate` in `apps/plugins`.

Unless stated, every request is authenticated and authorised. Responses never include secret values (FR-032).

## Feature toggle

| Name | Default | Stage | Notes |
|---|---|---|---|
| `pluginHub` | `false` | experimental | Enabled with `[feature_toggles] pluginHub = true`. Also requires a valid Enterprise or Cloud license (research R11). |

With the toggle off, or without a valid license, all Hub endpoints return `403` or `404` (no resources are listed) and existing plugin behaviour is unchanged (FR-047, SC-011).

## Permissions

| Permission | Required for |
|---|---|
| `plugins.hub:submit` | Create a submission (FR-006). |
| `plugins.hub:curate` | Approve or revoke an entry (FR-006). |
| `plugins.hub:install` | Install, pin, unpin, and upgrade a stack installation (FR-006). |
| `plugins.hub:read` | Read the catalog. Any org member (FR-009). Submitted entries require submit or curate (FR-009). |
| `plugins.hub:admin` | Manage account keys, internal designations, artifact allowlist, and templates (FR-017, FR-020, FR-015). |

Permissions are independently grantable (FR-007). Approval by the submitter is refused (FR-008).

## Resources

### `PrivatePlugin` (catalog entries)

Namespaced by account. Versioned, following the App SDK resource conventions in `apps/plugins/kinds/`.

- `GET /apis/plugins.grafana.app/v0alpha1/namespaces/{ns}/privateplugins` — list. Filters: `status`, `pluginID`. Non-`approved` entries are returned only to users with `submit` or `curate`.
- `GET /apis/plugins.grafana.app/v0alpha1/namespaces/{ns}/privateplugins/{name}` — read one entry. Includes the template's non-secret settings and masked secret placeholders.
- `POST /apis/plugins.grafana.app/v0alpha1/namespaces/{ns}/privateplugins` — submit. Requires an archive reference and a signature. Returns `201` with `status: submitted`, or `409` for a duplicate `(pluginID, version)` (FR-005), or `422` with a reason for a missing, invalid, or mismatched signature (US1 scenario 6).
- `POST .../privateplugins/{name}/approve` — approve. Requires `curate`. Returns `409` if the caller is the submitter (FR-008). Returns `409` if the entry is not `submitted`.
- `POST .../privateplugins/{name}/revoke` — revoke. Requires `curate`. Entry must be `approved`. Terminal (FR-002).
- `GET .../privateplugins/{name}/review` — curator review view: manifest summary, complete file list, requested permissions, and diff against the most recently approved version or a `firstVersion` flag (FR-004, SC-002). No archive download required.

### `PrivatePluginTemplate` (within the entry)

- `PUT .../privateplugins/{name}/template` — set or change the template. Requires `curate`. Secret values are accepted here and written to GSM. The response carries only masked placeholders. Changes apply to new installs only (FR-033). Decision (research R8, plan): template changes require `curate` at every status, so that a template cannot change between review and install without a curator.

### Stack installations

- `POST /apis/plugins.grafana.app/v0alpha1/namespaces/{ns}/stacks/{stackID}/hubinstalls` — install an approved entry. Requires `install`. Body: `{ "name": "<privateplugin name>", "orgID": <optional> }`. Returns `202` with an install operation ID. Final state is `installed` or `failed` with a reason (FR-022). Returns `409` when a different version is already installed (FR-024).
- `GET .../hubinstalls/{id}` — operation status, including the failure reason (for example: `signature_unverifiable`, `signature_modified`, `origin_not_allowed`, `checksum_mismatch`, `host_not_allowlisted`) and any `prefetchFailures` (FR-023).
- `POST .../hubinstalls/{pluginID}/pin` and `.../unpin` — require `install` (FR-039).
- `POST .../hubinstalls/{pluginID}/upgrade-major` — explicit major-version install. Requires `install`. Audited (edge case).

### Account keyring

- `GET .../accountkeys` — list key ID, status, and public key fingerprint. Requires `admin`. No private material is returned.
- `POST .../accountkeys` — add a key. Requires `admin`. Audited (FR-017).
- `POST .../accountkeys/{keyID}/retire` and `DELETE .../accountkeys/{keyID}` — status changes. Audited. Removal never causes unsigned fallback (FR-017).

### Internal plugin designations

- `GET .../internalplugins` and `PUT .../internalplugins/{pluginID}` / `DELETE .../internalplugins/{pluginID}`. Require `admin`. Audited. Changes take effect on the next load attempt (US5 scenario 5).

### Artifact host allowlist

- `GET .../artifacthosts` and `POST .../artifacthosts` / `DELETE .../artifacthosts/{host}`. Require `admin`. Audited (FR-020). Removing a host does not unload running plugins; new installs and updates from that host are refused (edge case).

## Errors

Errors use the standard App SDK error envelope. Hub reasons are stable machine-readable codes so that the UI and support tooling can match them:

| Code | Meaning |
|---|---|
| `signature_missing` | No manifest signature. |
| `signature_invalid` | Signature does not verify. |
| `signature_modified` | Signed content changed after signing (FR-010, US5 scenario 4). |
| `signature_unverifiable` | Key not in keyring or key removed (FR-017). |
| `origin_not_allowed` | Install origin not in `rootUrls` (FR-012). |
| `host_not_allowlisted` | Custom host not on the allowlist (FR-020). |
| `checksum_mismatch` | Archive file does not match manifest checksum (FR-021). |
| `duplicate_version` | Entry for `(pluginID, version)` exists (FR-005). |
| `separation_of_duties` | Approver is the submitter (FR-008). |
| `forbidden_feature_off` | Toggle off or no valid license (FR-046, FR-048). |

## Configuration

Settings live in `conf/defaults.ini` (defaults) and `conf/custom.ini` (overrides). Existing keys are not changed.

| Key | Default | Notes |
|---|---|---|
| `[feature_toggles] pluginHub` | `false` | Feature toggle. |
| `[plugins] allow_loading_unsigned_plugins` | unchanged | Instance-wide switch. Hub does not change it (FR-016). |
| `[plugin_hub] install_concurrency` | `2` | Per-stack bound on concurrent Hub installs (research R6). Proposed name; finalised in implementation. |
| `[plugin_hub] update_check_interval` | `24h` | Upper bound for update checks (FR-035). Jitter is applied within the window. |

## Metrics (names proposed; finalised per `contribute/backend/instrumentation.md`)

| Metric | Type | Labels |
|---|---|---|
| `grafana_plugin_hub_entries_published_total` | counter | `outcome` |
| `grafana_plugin_hub_approvals_total` | counter | `outcome` |
| `grafana_plugin_hub_installs_total` | counter | `outcome`, `source_type` |
| `grafana_plugin_hub_update_lag_seconds` | histogram | none |
| `grafana_plugin_hub_pinned_installs` | gauge | none |

No plugin ID, stack ID, or account ID is used as a label (research R10).

## Compatibility

- Additive only. No existing `apps/plugins` kind field is removed or repurposed.
- `Plugin` and install responses from the existing API are unchanged when the toggle is off.
- Changes to kinds that unified storage serves follow `pkg/storage/unified/AGENTS.md`: both directions must remain compatible while API-layer callers and storage deploy on different cadences.
