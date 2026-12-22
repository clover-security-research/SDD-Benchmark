# Data Model: Plugin Hub (`pluginhub.grafana.app/v0alpha1`)

**Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

The kinds below are defined in CUE under `apps/pluginhub/kinds/`. Go and TS code is generated from them with `make gen-apps`. Storage is unified storage, managed by the App SDK. No legacy SQL tables are added. Cluster-scoped kinds belong to the **account** and namespaced kinds belong to a **stack** (research R-2).

Common rules for every kind:

- `metadata.labels["pluginhub.grafana.app/account"]` is set by the mutation hook from the request identity and cannot be changed. Reads and lists filter on it. A mismatch returns `NotFound` (FR-002).
- Clients never see secret values. Fields under `secure` are inline secure values, so a read only returns the reference name.
- Every state change emits an audit event (see [contracts/audit-events.md](./contracts/audit-events.md)).

---

## CatalogEntry (cluster-scoped, account)

One immutable plugin version (spec entity "Catalog Entry"; FR-010 to FR-018).

| Field | Type | Notes / validation |
|---|---|---|
| `metadata.name` | string | Set by the server: `pe-` + hex(sha256(`pluginId@version`))[:40]. Clients cannot set it. Unique per `(pluginId, version)` (FR-013). |
| `metadata.labels[pluginhub.grafana.app/plugin-id]` | string | Copy of `spec.pluginId`, used for list filtering. |
| `spec.pluginId` | string | From the verified manifest. Pattern `^[0-9a-z]+-([0-9a-z]+-)?(app|panel|datasource)$` (the existing plugin ID convention) or a legacy ID allowed by `HubSettings.internalPluginIds`. **Immutable.** |
| `spec.version` | string | SemVer 2.0, from the manifest. Must equal `plugin.json` `info.version`. **Immutable.** |
| `spec.origin` | enum `private` \| `public` | `public` entries are created only by the federated public listing (read-through). They are never submitted. **Immutable.** |
| `spec.pluginType` | enum `app` \| `panel` \| `datasource` \| `secretsmanager` | From `plugin.json`. |
| `spec.artifact.url` | string | **Private**: the submitted URL. It must match an allowed source exactly (FR-020/021). **Public**: always built by the system from `GrafanaComURL` and never accepted from input (FR-022). **Immutable.** |
| `spec.artifact.sha256` | string (64 hex) | Fingerprint computed by the server at submit time (FR-011, D-1). **Immutable.** |
| `spec.artifact.sizeBytes` | int64 | Recorded at submit time. |
| `spec.manifest` | object | The parsed signed manifest: `plugin`, `version`, `keyId`, `signedByOrg`, `rootUrls[]`, `files{path: sha256}`, `assets[]{url, sha256}`. **Immutable.** |
| `spec.review` | object | Derived on the server at submit time: `hasBackend` (bool), `executables[]`, `permissions[]` (from `plugin.json` `iam.permissions`), `externalAssets[]`, `fileCount`. **Immutable.** |
| `spec.templateRef` | string? | The name of the `ConfigTemplate` that is currently approved, if any. It is changed only by the template approval route. |
| `status.phase` | enum `submitted` \| `approved` \| `rejected` \| `revoked` | See the state machine below. |
| `status.signatureLevel` | enum `grafana` \| `commercial` \| `private` \| `internal` | **Derived** from the key set that verified the signature (FR-012, D-5). It is never read from input. |
| `status.signingKeyRef` | string | The `SigningKey` name, for private and internal entries. |
| `status.submittedBy` / `approvedBy` / `rejectedBy` / `revokedBy` | `{uid, type}` | Actor identities. |
| `status.submittedAt` / `decidedAt` / `revokedAt` | RFC 3339 | |
| `status.rejection.reason` | string | Max 2 000 characters. It is visible to the author (US2 AS6). |
| `status.revocation` | `{reason, securityCritical: bool}` | FR-046. |
| `status.needsResigning` | bool | Set when its signing key is retired (US6 AS3). |
| `status.conditions[]` | metav1.Condition | |

**Validation and admission**

- Plain `create`, `update`, and `patch` are denied for anyone other than the app's service identity. Objects are created only through `POST /submissions`, and status changes only through the transition routes.
- On update, `spec` must be byte-identical (immutability), except for `spec.templateRef`, which only the service identity may change.
- Submit-time rejections (the request returns `400`/`422` with a reason and no object is created): the URL is not on an allowed source, the fetch fails, the archive exceeds the limits, there is path traversal or a symlink that escapes, `MANIFEST.txt` is missing or invalid, the signature does not verify against the **account** key set, any file hash is wrong or a file is unsigned, `rootUrls` is empty, the manifest `signatureType` conflicts with the derived level, a manifest asset is not on an allowed source or has no checksum, or the `(pluginId, version)` already exists (`409`).

**State machine (FR-014)**

```text
             approve (curate, approver ≠ submitter)
 submitted ───────────────────────────────▶ approved ──revoke (curate)──▶ revoked
     │
     └──reject (curate, reason required)──▶ rejected
```

No other transitions exist. Terminal states are `rejected` and `revoked`. A transition that is not allowed returns `409 Conflict`.

---

## ConfigTemplate (cluster-scoped, account)

A shared data-source configuration (FR-060 to FR-064, D-10).

| Field | Type | Notes |
|---|---|---|
| `spec.pluginId` | string | Must refer to an entry with `pluginType = datasource`. |
| `spec.appliesFromVersion` | string? | Optional minimum version. |
| `spec.datasource.name` | string | Default name for the data source. |
| `spec.datasource.url` | string | Non-secret. |
| `spec.datasource.access` | enum `proxy` | Only `proxy` is supported. |
| `spec.datasource.jsonData` | map[string]any | Non-secret settings. The validator rejects keys that look secret (`password`, `token`, `secret`, `apiKey`, `privateKey`, case-insensitive), so they must go in `secure`. |
| `secure` | map[string]InlineSecureValue | Secret settings. They are write-only, and a read returns only the reference name. The API contract adds `status.secureFields: [{name, configured: bool}]` for display (FR-062). |
| `status.phase` | enum `pending` \| `approved` \| `rejected` | Any change to `spec` or `secure` resets it to `pending` (FR-063). |
| `status.approvedBy`, `status.approvedAt`, `status.approvedGeneration` | | Installs only use the template when `approvedGeneration == metadata.generation`. |

---

## SigningKey (cluster-scoped, account)

The account's private keyring (FR-035, FR-036, R-9). This trust set is kept **separate** from the Grafana public keys.

| Field | Type | Notes |
|---|---|---|
| `spec.description` | string | |
| `status.keyId` | string | OpenPGP key ID (16 hex characters), set by the server. Must be unique within the account. |
| `status.publicKey` | string | ASCII-armoured public key. This is the only key material ever returned. |
| `status.algorithm` | `ed25519` | |
| `status.state` | enum `active` \| `rotated` \| `retired` | `active` signs and verifies. `rotated` verifies only. `retired` does neither. Exactly one key per account is `active`. |
| `status.createdAt`, `rotatedAt`, `retiredAt` | RFC 3339 | |
| `secure.privateKey` | InlineSecureValue | Generated on the server. It is decrypted only by the `sign` route under the app's service identity and is never returned. |

Transitions: `active → rotated` (the `rotate` route creates a new `active` key) and `rotated → retired` (the `retire` route). You cannot retire the `active` key.

---

## HubSettings (cluster-scoped singleton `default`, account)

| Field | Type | Notes |
|---|---|---|
| `spec.allowedSources[]` | `{scheme: "https", host, port}` | Exact match only. `host` cannot contain `*` and cannot be an IP in a blocked range unless `allowInternalAddress: true` is set explicitly (FR-021, FR-023). |
| `spec.internalPluginIds[]` | string | Must not collide with any public catalog plugin ID. This is checked against the bundled list and, when not air-gapped, the grafana.com catalog (FR-034). |
| `spec.airGapped` | bool | Turns off public listing, grafana.com key sync for the Hub, and external telemetry (D-12). |
| `spec.publicCatalogEnabled` | bool | Defaults to true. Forced to false when `airGapped` is true. |

Only `pluginhub.settings:write` holders (account admins) can write it.

---

## Installation (namespaced, stack)

The record of a plugin on one stack (spec entity "Installation"; FR-040 to FR-047, FR-070 to FR-074).

| Field | Type | Notes |
|---|---|---|
| `metadata.name` | string | `spec.pluginId`. There is one installation per plugin per stack. |
| `spec.pluginId` | string | |
| `spec.targetVersion` | string? | Explicit version. Required to move to a new major version (FR-071). |
| `spec.pin` | string? | If set, the stack stays on this version (FR-072). Validation: it must point to an `approved` entry that is not revoked (FR-073). |
| `spec.applyTemplate` | bool | Defaults to false. When true and an approved template exists, a data source is created (FR-064). |
| `spec.replaceExisting` | bool | Required if a plugin with the same ID is already installed outside the Hub (FR-047). |
| `spec.trigger` | enum `manual` \| `auto_provision` | Set by the server. |
| `status.installedVersion` | string | |
| `status.installedSha256` | string | |
| `status.signatureLevel` | enum | Copied from the verified load. |
| `status.state` | enum `Pending` \| `Installing` \| `Installed` \| `Throttled` \| `Failed` \| `Disabled` | `Disabled` means the installed version was revoked as security-critical. |
| `status.lastResult` | `{outcome, reason, at, version}` | The failure reason never contains secret values. |
| `status.majorUpdateAvailable` | string? | US5 AS3. |
| `status.revoked` | `{version, securityCritical}`? | Notification shown to stack admins (FR-046). |
| `status.pinInvalid` | bool | The pinned version was revoked after the pin was set. |
| `status.datasourceRef` | string? | UID of the data source created from the template. |

Resolving the target version (FR-070): use `pin` if set. Otherwise use `targetVersion` if set. Otherwise use the newest `approved` and not-revoked entry with the same major as `installedVersion`, or the newest approved entry overall on first install.

## StackSettings (namespaced singleton `default`, stack)

| Field | Type | Notes |
|---|---|---|
| `spec.autoProvision` | bool | Defaults to false (FR-042). Requires `pluginhub.installations:write` on the stack. |

---

## Audit Event (log record, not stored as a kind)

`{action, actor{uid,type}, accountId, pluginId, version, stack, outcome, reason, trigger, time}`. See [contracts/audit-events.md](./contracts/audit-events.md). Secret values are never included (FR-080).

## Relationships

```text
Account (cluster scope)
 ├── HubSettings (1)
 ├── SigningKey (1 active, n rotated/retired) ──verifies──▶ CatalogEntry.status.signingKeyRef
 ├── CatalogEntry (n) ──templateRef──▶ ConfigTemplate (0..1 approved per pluginId)
 └── Stack (namespace) (n)
      ├── StackSettings (1)
      └── Installation (n, one per pluginId) ──resolves to──▶ CatalogEntry (pluginId, version)
```
