# Data Model: Plugin Hub

**Feature**: `001-plugin-hub-catalog` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All resources belong to the App SDK app `pluginhub.grafana.app`, version `v0alpha1`, and are
defined as CUE kinds in `apps/pluginhub/kinds/`. They are all **namespaced**. Account-plane kinds
live in the account namespace. Stack-plane kinds live in the stack's own namespace (see research
R2). The namespace always comes from the authenticated identity, never from the request body.

Standard object metadata (name, namespace, uid, resourceVersion, creationTimestamp, labels) is
implied and not repeated below. "Server-set" fields are written by admission or subresource
handlers. Clients can't set them.

## Account plane

### CatalogEntry

One version of one private plugin. It maps to the spec entity **Catalog Entry**. Public listings
are not stored. They are read live from grafana.com (see `PublicListing` below).

**Name**: `<pluginId>--<version>` (DNS-1123 sanitized). The pair (pluginId, version) must also be
unique, which the field index enforces (FR-004).

| Field | Type | Set by | Rules |
|---|---|---|---|
| `spec.pluginId` | string | submitter | Required. Matches `^[a-z0-9]+(-[a-z0-9]+)*$` (existing plugin ID rules). Must equal the manifest `plugin` and `plugin.json` `id`. |
| `spec.version` | string | submitter | Required. Semver. Must equal the manifest `version` and `plugin.json` `info.version`. |
| `spec.downloadUrl` | string | submitter | Required. `https://`. Must match an allowed source (FR-021). |
| `spec.configTemplateRef` | string? | submitter | Optional. Name of a `ConfigTemplate` for the same plugin ID. Allowed only for `type=datasource`. |
| `status.phase` | enum `submitted\|approved\|rejected\|revoked` | server | See state machine below. |
| `status.signatureLevel` | const `private` | server | Set from origin (FR-014). A manifest that declares anything else is rejected. |
| `status.artifact.sha256` | string | server | Hash of the fetched archive at submission. Every later fetch must match it (FR-003). |
| `status.artifact.size` | int64 | server | Compressed bytes. |
| `status.manifest` | `ManifestSummary` | server | See below. |
| `status.plugin.type` | enum `app\|datasource\|panel\|renderer\|secretsmanager` | server | From `plugin.json`. |
| `status.plugin.hasBackend` | bool | server | `plugin.json` `backend: true`, or executable files present (FR-008/009). |
| `status.plugin.executables` | []string | server | Paths of files matching `plugin.json` `executable` (`*_<os>_<arch>`). |
| `status.plugin.requestedPermissions` | []{action, scope} | server | From `plugin.json` `iam.permissions`. |
| `status.plugin.dependencies` | []{id, version} | server | From `plugin.json` `dependencies.plugins`. |
| `status.publisher` | {signedByOrg, keyId} | server | Identifies the publisher for FR-029. |
| `status.collisionCheck` | enum `ok\|publicCatalogUnavailable` | server | R11. |
| `status.internal` | bool | server | `pluginId` is in `HubSettings.spec.internalPluginIds` (label only, FR-016). |
| `status.submittedBy` | {uid, login} | server | From the request identity. |
| `status.submittedAt` | timestamp | server | |
| `status.decidedBy` | {uid, login}? | server | Approver or rejecter (FR-010). |
| `status.decidedAt` | timestamp? | server | |
| `status.rejectionReason` | string? | curator | Required when rejecting. |
| `status.revokedBy` / `status.revokedAt` / `status.revocationReason` | | server / curator | FR-010, FR-034. |

**ManifestSummary** (server-set, parsed from the verified MANIFEST.txt):
`plugin, version, keyId, signatureType, signedByOrg, signedByOrgName, rootUrls[], time,
files: map[path]sha256, externalAssets: [{url, sha256, path}]`.

**Validation on create** (all must pass, otherwise `422` with a specific `reason`; see
[contracts/pluginhub-api.md](./contracts/pluginhub-api.md#error-reasons)):

1. The caller has `pluginhub.entries:submit`. Otherwise `403`, plus an audit event `submit/denied`.
2. `downloadUrl` and every `externalAssets[].url` pass the allowed-source check (R5).
3. The fetch succeeds within the size limits. The archive extracts into a temporary directory
   within the limits and with no path, link, or traversal problems (R6).
4. MANIFEST.txt verifies against an **active** `SigningKey` in this namespace. The type must be
   `private` (not `grafana`, `commercial`, `community`, or `private-glob`) (FR-005, FR-013,
   US1-5).
5. Every file matches its checksum, and there are no unlisted files. External asset checksums
   match.
6. The plugin ID and version agree across the request, the manifest, and `plugin.json` (edge
   case).
7. No duplicate (pluginId, version) exists (FR-004). The plugin ID does not shadow another plugin
   (FR-029, R11).
8. `configTemplateRef`, if set, refers to a template for the same plugin ID, and the plugin type is
   `datasource`.

**Immutability**: after create, `spec` can't be updated at all (FR-003). Fixes are submitted as a
new version. `status` changes only through the `approve`, `reject`, and `revoke` subresources.
Only `rejected` entries can be deleted, and only by curators. Approved and revoked entries stay
for the audit trail.

**State machine** (FR-002):

```text
           approve (curate, ≠ submitter)
submitted ───────────────────────────────▶ approved ──revoke (curate)──▶ revoked [final]
    │
    └──reject (curate, reason)──▶ rejected [final]
```

Any other transition returns `409 Conflict` (`reason: InvalidTransition`).

### SigningKey

Maps to the spec entity **Account Keyring**: one resource per key.

| Field | Type | Rules |
|---|---|---|
| `spec.keyId` | string | Required. Unique in the namespace. Must equal the OpenPGP key ID that the manifest's `keyId` refers to. |
| `spec.publicKey` | string | Armored OpenPGP public key. Required. Validated by parsing. |
| `spec.origin` | enum `imported\|generated` | `generated` keys get their key pair from the server (R4). |
| `spec.state` | enum `active\|retired\|removed` | Transitions: `active→retired`, `retired→active` (overlap rollback), `active\|retired→removed` (final). |
| `secure.privateKey` | InlineSecureValue | Only when `origin=generated`. Never returned. GET shows only `{name}` or `configured`. |
| `status.createdAt`, `status.retiredAt`, `status.removedAt` | timestamps | Server-set. |
| `status.rotationDue` | bool | `true` when older than 365 days (the reminder from Assumption "Key rotation"). |

Only `pluginhub.account:admin` can write these (FR-018). Every change emits an audit event
(`keyring.add|retire|reactivate|remove`).

**Which keys verify what**:

| Use | Keys accepted |
|---|---|
| Verification at submission, install, or update | `active` |
| Reloading an already installed plugin at startup | `active`, `retired` |
| Anything | never `removed`, never grafana.com public keys (FR-013) |

### ArtifactSource

Maps to the spec entity **Allowed Artifact Source**.

| Field | Type | Rules |
|---|---|---|
| `spec.kind` | enum `accountStore\|registered` | There can be at most one `accountStore`. |
| `spec.host` | string | Lowercase, IDNA-normalized, port explicit (e.g. `artifacts.corp.example:443`). `*.domain` only if `spec.wildcard=true`. IP literals in loopback or link-local ranges are rejected at registration time. |
| `spec.wildcard` | bool | Default `false`. |
| `spec.pathPrefix` | string? | Must start with `/`. Matched on a segment boundary. |
| `spec.allowPrivateNetwork` | bool | Default `false`. Lets this exact host resolve to private or CGNAT ranges (air-gapped fleets). |

Only account admins can write these. Changes are audited (`sources.add|update|remove`). The
official public plugin source (`grafana.com` and the configured gcom CDN) is built in, cannot be
edited, and is **only** used for public entries.

### HubSettings (singleton, name `default`)

| Field | Type | Default | Rules |
|---|---|---|---|
| `spec.enabled` | bool | `false` | The account admin enables Plugin Hub. |
| `spec.airGapped` | bool | `false` | When `true`: no public listing, no gcom collision check, no public key sync (FR-045). |
| `spec.publicCatalogEnabled` | bool | `true` | Forced to `false` when `airGapped`. |
| `spec.internalPluginIds` | []string | `[]` | Labels only (FR-016). Changes are audited (`internal.update`, with the added and removed IDs). |
| `spec.installConcurrency` | int | `20` | Range 1–100 (R17). |
| `spec.autoUpdateWithinMajor` | bool | `true` | When `false`, all stacks behave as if pinned. |

Account admins only.

### ConfigTemplate

Maps to the spec entity **Shared Configuration Template**.

| Field | Type | Rules |
|---|---|---|
| `spec.pluginId` | string | Must be a `datasource` plugin that has an approved or submitted entry. |
| `spec.name` | string | Data source name to create (`{{stack}}` can be used as a placeholder). |
| `spec.url` | string? | Non-secret. |
| `spec.access` | enum `proxy\|direct`? | |
| `spec.jsonData` | map[string]any | Non-secret. Any key that looks like a secret (`password`, `token`, `secret`, `apiKey`, `privateKey`, case-insensitive) is rejected with a "move it to secure" error. |
| `secure` | map[string]InlineSecureValue | Secret fields. On read, each shows as `{configured: true\|false}` (FR-031). |
| `status.phase` | `submitted\|approved\|rejected\|revoked` | Same state machine and same separation of duties as `CatalogEntry`. |
| `status.submittedBy`, `status.decidedBy`, timestamps | | |

Immutable after create. Rotating a secret means submitting a new template (US5-4). At install
time, the newest approved template for the plugin ID is used. Existing data sources change only
through `reapplytemplate`.

### PublicListing (read-only, not stored)

A virtual list that merges in gcom listings (`id, name, type, latestVersion, signatureType,
orgName`). It is fetched through the existing `repo.Service`/gcom client and cached for 10
minutes. It is empty when `airGapped` or `!publicCatalogEnabled`. The `downloadUrl` field is
**never** exposed or accepted (FR-023).

### InstallSlot (lease, not persisted in unified storage)

An in-memory/KV counting lease per account namespace: `{slotId, stack, pluginId, expiresAt}`
with a 5-minute TTL. Its size is capped by `installConcurrency`. It is kept in `kvstore` so the
count is shared across account-plane replicas.

## Stack plane

### Installation

Maps to the spec entity **Installation**. Name = `pluginId`. There is one per plugin per stack.

| Field | Type | Set by | Rules |
|---|---|---|---|
| `spec.pluginId` | string | admin / provisioner | |
| `spec.source` | enum `private\|public` | admin / provisioner | Decides the verification path and fetch source. |
| `spec.pinnedVersion` | string? | admin | Must name an **approved** entry (private) or a listed version (public) (FR-035). Changes require `plugins:install` (FR-027). |
| `spec.applyTemplate` | bool | admin | Create a data source from the newest approved template on install. |
| `status.installedVersion` | string? | agent | |
| `status.entryRef` | string? | agent | The `CatalogEntry` name that was installed. |
| `status.state` | enum `pending\|installing\|active\|disabled\|failed` | agent | See below. |
| `status.reason` | string? | agent | Reason for a failed verification, a revocation, a missing dependency, etc. |
| `status.updateAvailable` | string? | agent | The newest approved version within the same major, when pinned (US6-2). |
| `status.majorUpgradeAvailable` | string? | agent | The newest approved version in a higher major (FR-036). |
| `status.installedAt`, `status.lastCheckedAt` | timestamps | agent | |
| `status.provisionedBy` | enum `manual\|autoProvision` | agent | |

**State transitions**:

```text
pending ─▶ installing ─▶ active
               │            │ revoked & (pinned | no replacement)  ─▶ disabled  (plugin unloaded; FR-034)
               │            │ newer approved within major & !pinned ─▶ installing (update; old keeps running)
               │            │ key removed                           ─▶ disabled
               └─▶ failed (no plugin loaded; previous version, if any, still active)
disabled ─▶ installing   (an admin pins a non-revoked version, unpins with a replacement available, or reinstalls)
any ─▶ (deleted)          uninstall: unload + remove files + delete record
```

The agent mirrors `{pluginId, version, state, entryRef, keyId, manifestSha256}` into the local
file `install_path/.hub/state.json` (atomic write + fsync + rename). The Hub plugin source loads
only entries whose state is `active` (R3).

### StackSettings (singleton, name `default`)

| Field | Type | Default | Rules |
|---|---|---|---|
| `spec.autoProvision` | bool | `false` | Opt-in (FR-038). Changes need `plugins:install` on this stack. Audited. |

## Local (on-disk) state on each stack

| File | Contents | Writer | Reader |
|---|---|---|---|
| `install_path/.hub/keyring.json` | `[{keyId, publicKey, state}]` snapshot of `SigningKey` (no private keys) | agent | Hub plugin source verifier at startup |
| `install_path/.hub/state.json` | Mirror of `Installation` records (see above) | agent | Hub plugin source |
| `install_path/<pluginId>/` | Verified plugin files plus the downloaded external assets | installer (`AddVerified`) | Loader |
| `install_path/.<pluginId>.staging/` | Temporary staged copy. Removed on success or failure. | installer | — |

These files have the same trust level as the existing plugins directory. Write permission on
`install_path` is equivalent to permission to install code, just like `[plugins] plugins` today.

## Relationships

```text
Account namespace
 ├── HubSettings (1)
 ├── SigningKey (0..n) ──verifies──▶ CatalogEntry.status.manifest.keyId
 ├── ArtifactSource (0..n) ──allows──▶ CatalogEntry.spec.downloadUrl, manifest.externalAssets[].url
 ├── CatalogEntry (0..n) ──refs──▶ ConfigTemplate (0..1)
 └── ConfigTemplate (0..n)

Stack namespace (1..n per account)
 ├── StackSettings (1)
 └── Installation (0..n) ──entryRef──▶ CatalogEntry (account ns, private) | PublicListing (public)
```

## Audit Event (not a stored resource)

See [contracts/audit-and-metrics.md](./contracts/audit-and-metrics.md). Fields: `action, outcome
(success|denied|failed), actor{uid,login,type}, account, stack, pluginId, version, reason,
fields[] (names only), timestamp`.
