# Data Model: Plugin Hub

**Feature**: `001-plugin-hub-catalog` | **Date**: 2026-11-29 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All persisted entities are Grafana App SDK kinds in API group `pluginhub.grafana.app`, version `v0alpha1`. They are defined in CUE under `apps/pluginhub/kinds/` and stored in unified storage. Namespace scoping is how account and stack isolation works (FR-038):

- **Account namespace** (`[plugin_hub] account_namespace`): `CatalogEntry`, `SigningKey`, `AllowedSource`.
- **Stack namespace** (the instance's own namespace): `Installation`, `Pin`, `StackSettings`.

Every request is authorized against the namespace in its URL. No handler resolves a resource in a namespace other than the request's account or stack namespace. The account namespace is derived from configuration, never taken from the request body.

## Entity relationships

```text
Account (namespace)
 ├── SigningKey *            (keyring; separate from Grafana public keys)
 ├── AllowedSource *         (extra artifact hosts)
 └── CatalogEntry *          (one per pluginId+version)
       ├── manifest          (embedded, parsed from signed MANIFEST.txt)
       ├── artifact          (blob reference + sha256)
       └── template?         (non-secret jsonData + InlineSecureValues)

Stack (namespace) ── belongs to exactly one Account
 ├── StackSettings (singleton, name "default")
 ├── Installation *          (one per pluginId) ──refs──> CatalogEntry (by pluginId, version)
 └── Pin *                   (one per pluginId)  ──constrains──> Installation
```

Audit events are emitted, not stored by this feature (see [contracts/audit-events.md](./contracts/audit-events.md)).

---

## CatalogEntry

One plugin version in an account catalog (FR-001).

- Name: `<pluginId>--<semver with "." and "+" replaced by "-">`. This is deterministic, so a duplicate submission fails with `AlreadyExists` (FR-004).
- Labels `pluginhub.grafana.app/plugin-id` and `pluginhub.grafana.app/phase` support list filtering.

| Field | Type | Rules |
|---|---|---|
| `spec.pluginId` | string | Required. Must match `plugin.json` `id` and manifest `plugin`. Regex `^[a-z0-9]+(-[a-z0-9]+)*$`, max 190 characters. |
| `spec.version` | string | Required. Strict semver. Must match `plugin.json` `info.version` and manifest `version`. |
| `spec.signatureLevel` | enum `grafana \| commercial \| community \| private` | Taken from the verified manifest, never from client input. `private-glob` is rejected (R3). |
| `spec.source.kind` | enum `upload \| url \| public` | `public` is only produced by federation views. It is never stored as a submitted entry. |
| `spec.source.url` | string? | Only for `url`. It must pass the private fetch guard at submit time. It is recorded for provenance only and is never used to install (R8). |
| `spec.artifact.blobUid` | string | Set by the server. |
| `spec.artifact.sha256` | string | Set by the server. Rechecked on every install fetch. |
| `spec.artifact.sizeBytes` | int | At most `max_archive_bytes`. |
| `spec.manifest` | Manifest (below) | Set by the server from the verified `MANIFEST.txt`. |
| `spec.pluginType` | enum `datasource \| panel \| app \| renderer \| secretsmanager` | From `plugin.json`. |
| `spec.hasBackend` | bool | True if `plugin.json` has `backend: true` or the archive has executables (`executable` field or files with an executable mode bit). |
| `spec.requestedPermissions` | list of `{action, scope}` | From `plugin.json` `iam.permissions` and app `roles`. |
| `spec.internal` | bool | Label only (FR-017). Only `pluginhub.trust:write` can set it. It has no effect on verification. |
| `spec.template` | Template? | Only for `pluginType=datasource` (FR-031). |
| `spec.submittedBy` | `{uid, login, type}` | Set by the server from the caller identity. Immutable. |
| `status.phase` | enum `submitted \| approved \| rejected \| revoked` | Written only by the lifecycle routes. |
| `status.decidedBy` | `{uid, login}`? | Approver, rejecter or revoker. |
| `status.decidedAt` | timestamp? | |
| `status.reason` | string? | Required for reject and revoke. Max 2000 characters. Visible to the submitter. |
| `status.template.secureFields` | map `name → configured \| notConfigured` | Computed. Never a value. |
| `status.previousApproved` | string? | Name of the latest approved entry with the same `pluginId` and a lower version. Used for the review diff. |

**Validation (admission, on create)**:

- The caller has `pluginhub.entries:submit`.
- The archive passes strict extract (no symlinks, no absolute paths, no traversal, size cap).
- `MANIFEST.txt` is v2 and clearsigned.
- `keyId` resolves to an `active` `SigningKey` in **this** account namespace (`retired` and `revoked` keys are rejected).
- The signature verifies.
- Every file is listed in the manifest with a matching SHA-256 value.
- `rootUrls` is non-empty.
- Manifest `plugin` and `version` match `plugin.json`.
- The plugin ID does not collide with a core plugin ID or a grafana.com public plugin ID, unless an earlier `CatalogEntry` in this account already owns that ID.
- Every URL in the manifest asset list is on the private allowed sources.

**Validation (admission, on update)**:

- `spec.*` is immutable once `status.phase != submitted`.
- `spec.artifact`, `spec.manifest`, `spec.submittedBy` and `spec.signatureLevel` are always immutable.
- Client writes to `status` are rejected.

### State transitions (FR-002)

```text
           approve (curate, actor ≠ submitter)
submitted ───────────────────────────────────► approved ──revoke (curate, reason)──► revoked
    │
    └──reject (curate, reason)──► rejected
```

Any other transition is rejected with `409 Conflict`. `rejected` and `revoked` are terminal.

### Visibility (FR-007)

| Phase | Visible to |
|---|---|
| `approved`, `revoked` | Everyone with `pluginhub.entries:read` in any stack of the account. `revoked` entries are shown as revoked and are not installable. |
| `submitted`, `rejected` | The submitter (`spec.submittedBy.uid`) and holders of `pluginhub.entries:curate`. |

## Manifest (embedded value)

The parsed contents of the signed `MANIFEST.txt`. The format is the existing `signature.PluginManifest`.

| Field | Type | Notes |
|---|---|---|
| `plugin` | string | |
| `version` | string | |
| `signatureType` | SignatureType | |
| `keyId` | string | Resolved within the account keyring (private level) or the Grafana keyring (public levels) only. |
| `signedByOrg`, `signedByOrgName` | string | Shown only. |
| `rootUrls` | list of strings | Required to be non-empty for `private`. |
| `files` | map `path → sha256` | Shown as the review file list. |
| `assets` | list of URLs? | Every entry must match the private allowed sources. Prefetched only after approval and verification (FR-013). |

## Template (embedded value)

| Field | Type | Notes |
|---|---|---|
| `type` | string | Must equal `spec.pluginId`. |
| `access` | enum `proxy \| direct` | |
| `url` | string? | Non-secret. Shown in full. |
| `jsonData` | object | Non-secret. Shown in full. Keys must not match the secret-like name heuristic (`password`, `token`, `secret`, `apiKey`, `privateKey`, case-insensitive). If they do, the request is rejected and the submitter is told to move the value to `secure`. |
| `secure` | `common.InlineSecureValues` | Values are write-only through the secrets service. Reads return names and references only. |

## SigningKey (account keyring, FR-021)

- Name: the `keyId`.
- Write requires `pluginhub.trust:write`.

| Field | Type | Rules |
|---|---|---|
| `spec.keyId` | string | Unique in the account. Must not equal a known Grafana public key ID. Regex `^[A-Za-z0-9._-]{4,64}$`. |
| `spec.publicKey` | string | An ASCII-armored OpenPGP public key. It is parsed at admission and must contain exactly one primary key that can sign. **Private key material is rejected.** |
| `spec.state` | enum `active \| retired \| revoked` | |
| `status.fingerprint` | string | Computed. |
| `status.createdAt`, `status.stateChangedAt` | timestamp | Key age is shown in the UI (spec assumption, OQ3). |
| `status.stateChangedBy` | `{uid, login}` | |

**State transitions**:

```text
active ──retire──► retired
active ──revoke──► revoked
retired ──revoke──► revoked
```

`revoked` is terminal. A key is never deleted while any non-revoked `CatalogEntry` references it. Revoking is the only way to stop a key from verifying.

**Verification semantics**:

- Submission requires the key to be `active`.
- Load and reconcile verification accept `active` and `retired` keys.
- `revoked` keys and missing keys fail verification.

## AllowedSource (FR-011, FR-012, FR-023)

Write requires `pluginhub.trust:write`.

| Field | Type | Rules |
|---|---|---|
| `spec.host` | string | A hostname, with an optional `:port`. No wildcards in v1. |
| `spec.scheme` | enum `https` | Only `https` in v1. |
| `spec.pathPrefix` | string? | If set, the request path must start with it after `path.Clean`. |
| `spec.allowPrivateNetwork` | bool, default `false` | Lets this host resolve to RFC 1918, ULA or loopback addresses. Cloud-metadata addresses (`169.254.169.254`, `fd00:ec2::254`) are **always** refused. |
| `spec.description` | string | |

The account artifact store (in-process) and, for public levels only, the grafana.com hosts are built-in sources. They are not stored as `AllowedSource` resources and cannot be removed or added to.

## StackSettings (singleton per stack, FR-025)

Name: `default`. Write requires `plugins:install` in the stack.

| Field | Type | Default |
|---|---|---|
| `spec.autoProvision` | bool | `false` |
| `spec.autoProvisionTemplates` | bool | `false` |
| `spec.datasourceOrgId` | int | `1`. The org where template data sources are created (self-managed). |

## Installation (per stack, per plugin ID; FR-010, FR-015, FR-027)

- Name: the `pluginId`.
- Create, update and delete require `plugins:install` in the stack.
- Deleting it uninstalls the plugin.

| Field | Type | Rules |
|---|---|---|
| `spec.pluginId` | string | |
| `spec.version` | string | The requested version. Changing the major version here is the explicit major upgrade (FR-026). |
| `spec.trigger` | enum `manual \| auto` | `auto` is set by the auto-provisioning controller. |
| `spec.applyTemplate` | bool | Requires the request to have the confirmation flag set (see the contract). Applied once. |
| `spec.overwriteExisting` | bool, default `false` | Required if a non-Hub copy of this plugin ID exists on the stack (edge case "Plugin already present"). |
| `status.state` | enum `pending \| installing \| loaded \| failed \| unloaded` | |
| `status.runningVersion` | string? | |
| `status.desiredVersion` | string? | Computed by the reconciler. |
| `status.updateAvailable` | string? | The newest approved version that pinning or a major version boundary holds back. |
| `status.pinBroken` | bool | True when the pinned version is revoked. |
| `status.lastError` | `{code, message, at}`? | Codes: `fetch_refused`, `fetch_failed`, `checksum_mismatch`, `unsafe_archive`, `signature_invalid`, `key_revoked`, `root_url_mismatch`, `entry_not_approved`, `conflict_existing`, `rate_limited`. |
| `status.datasourceUid` | string? | Set if a template was applied. |
| `status.approvedAt` | timestamp | Copied from the entry and used for the update-lag metric. |

**State machine**:

```text
pending → installing → loaded
                     ↘ failed (previous version, if any, keeps running; staging removed)
loaded  → installing (update) → loaded | failed (previous keeps running)
loaded  → unloaded (revocation, key revoked, verification failure, pinned version revoked)
unloaded → installing (eligible version becomes available, unpinned only)
```

## Pin (per stack, FR-028, FR-029)

- Name: the `pluginId`.
- Create and delete require `plugins:install` in the stack.

| Field | Type | Rules |
|---|---|---|
| `spec.pluginId` | string | |
| `spec.version` | string | Must reference an existing `approved` `CatalogEntry` at the time the pin is created. |
| `spec.reason` | string? | |

The reconciler never changes a pinned installation, except to unload it when the pinned version is revoked (FR-029, FR-030).

## Cached keyring file (instance-local; R16)

The file is `<install_path>/.keyring.json`, mode `0600`. It is written by the reconciler and holds `{keyId, publicKey, state∈{active,retired}}` entries. It is used only when the Hub API is unavailable or the feature is disabled. Revoked keys are removed from it on the next reconcile, and it is never a source of truth while Hub is enabled.
