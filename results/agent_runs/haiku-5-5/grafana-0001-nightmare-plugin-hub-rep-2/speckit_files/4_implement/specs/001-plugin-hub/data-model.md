# Data Model: Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities map to App SDK kinds in `apps/plugins/kinds/` (see plan Structure Decision). All kinds are namespaced by account (FR-008). Field names are logical; exact CUE names are set during implementation and must match the generated code.

## Entity overview

| Entity (spec) | Kind (plan) | Scope | Written by |
|---|---|---|---|
| Catalog Entry | `CatalogEntry` | account | author (submit), curator (approve, revoke) |
| Shared Configuration Template | embedded in `CatalogEntry` | account | author (at submit) |
| Account Signing Key and Keyring | `AccountKeyring` | account | account admin |
| Internal Plugin List | `AccountPluginPolicy.internalPluginIds` | account | account admin |
| Allowed Artifact Source | `AccountPluginPolicy.allowedSources` | account | account admin |
| Stack Installation | `StackInstallation` | account + stack | install action, reconciler |
| Audit Event | emitted through `AuditSink`, not stored in these kinds | account | every lifecycle action |

## CatalogEntry

One plugin build (one version) offered to an account.

| Field | Type | Rules |
|---|---|---|
| `accountId` | string | Required. Immutable. Entries are never visible across accounts (FR-008). |
| `pluginId` | string | Required. Plugin ID from the manifest. Immutable after submit. |
| `version` | string | Required. Semver. Unique per (`accountId`, `pluginId`, `version`) (FR-007). |
| `signatureLevel` | enum: `public`, `commercial`, `private` | Derived from the manifest's signature type. Must be `private` for account-submitted entries. Public entries come from grafana.com and are not stored. |
| `source` | URL (host must be on allowed list at submit and at install) | Required for install (FR-011, FR-012). |
| `manifest` | object (parsed, summarized) | Required. Parsed manifest summary (FR-005). |
| `files` | list of { path, sha256 } | Required. From manifest checksums (FR-013). |
| `requestedPermissions` | list of string | Required. Permissions the build requests (FR-005). |
| `status` | enum: `submitted`, `approved`, `revoked` | See state transitions. |
| `submittedBy` | identity | Required. Author identity. |
| `submittedAt` | timestamp | Required. |
| `approvedBy` | identity | Set on approval only (FR-003). |
| `approvedAt` | timestamp | Set on approval only. |
| `reviewedPermissions` | list of string | Set on approval. Permissions approved by the curator (edge case: new permissions need a new submission). |
| `revokedBy`, `revokedAt` | identity, timestamp | Set on revoke (FR-006). |
| `previousApprovedVersion` | string (optional) | The most recent approved version of the same plugin, used for the diff (FR-005). |
| `template` | SharedConfigurationTemplate (optional) | Only for `datasource` plugins to be pre-configured (FR-024). |

**Validation rules**
- A `submitted` entry is visible to curators, not installable by stack admins (acceptance scenario 1, FR-010).
- Submission is refused if the same (`pluginId`, `version`) already exists in the account (FR-007).
- `submittedBy` must not equal the approver on approve (FR-004).
- Approval requires the `plugins.catalog:curate` permission (FR-002); the service re-checks this.
- An entry cannot be re-approved after approval (two curators racing: exactly one approval wins, the other sees "already approved"; enforced by the unified storage resource version check).

**Signature/verification fields** are not stored on `CatalogEntry`. Verification happens at install time against the current keyring (research R-03), so a key rotation or key removal is reflected at the next install.

## SharedConfigurationTemplate

Attached to a `CatalogEntry` of a datasource plugin.

| Field | Type | Rules |
|---|---|---|
| `nonSecretSettings` | map<string, string/bool/number> | Visible to any catalog member before install (spec Decision on templates). |
| `secretFields` | list of string (field names) | Names only are visible. Values are stored encrypted (FR-027). |
| `secretValues` | encrypted blobs, keyed by field name | Never returned by any read API (FR-027, FR-028). Write-only. |

**Validation rules**
- A field name cannot appear in both `nonSecretSettings` and `secretFields` (rejected at submit).
- The template a stack sees is the one at approval (spec: template changes after approval are not applied to existing installs; see R-07 and the entry's frozen template snapshot below).

**Frozen snapshot**: At approval, the template is copied into `approvedTemplate` on the entry. The detail view and install use `approvedTemplate` only (spec User Story 5, scenario 4). Any later edit to a draft template affects nothing until a new version is submitted.

## AccountKeyring

The account's signing key and trusted public keys (FR-018, FR-022).

| Field | Type | Rules |
|---|---|---|
| `accountId` | string | Required. Immutable. |
| `signingKey` | { keyId, publicKey, privateKeyRef } | `privateKeyRef` points to a secret in `pkg/services/secrets`. The private key value is never returned. Optional: an account without a signing key can still accept submissions but cannot install private builds (edge case). |
| `trustedKeys` | list of { keyId, publicKey, addedBy, addedAt } | Must hold more than one key (rotation is deferred but must not require changes to verification rules; spec Assumptions). |
| `upstreamKeysIncluded` | boolean | When true, the Grafana public keys from the existing keystore are trusted for public plugins (FR-022, FR-017). |

**Validation rules**
- `keyId` is unique within the keyring.
- A `private` plugin is verified only against keys in `trustedKeys` or the signing key's public part (FR-018). A key not in the keyring rejects the plugin (acceptance scenario 2).

## AccountPluginPolicy

Account-level policy (one per account).

| Field | Type | Rules |
|---|---|---|
| `internalPluginIds` | list of string | Plugin IDs allowed to load unsigned (FR-021). Account-wide only; a stack cannot add its own (spec Decision). Never allows an invalid or modified signature. |
| `allowedSources` | list of { host, kind: `public` \| `private` \| `custom`, registeredBy, registeredAt } | `public` (grafana.com) is always present and cannot be removed (FR-011). `private` is the account's artifact store. `custom` must be registered by an account admin. |

**Validation rules**
- Removing a source does not uninstall anything. The installed copy keeps running but cannot be updated from that source, and the stack shows the reason (edge case).
- Adding a `custom` source is an account-admin action and is audited.

## StackInstallation

One plugin installed in one stack (spec: Stack Installation).

| Field | Type | Rules |
|---|---|---|
| `accountId`, `stackId` | string | Required. Immutable. |
| `pluginId` | string | Required. Unique per (`stackId`, `pluginId`). |
| `installedVersion` | string | Required once installed. |
| `catalogEntryRef` | reference to `CatalogEntry` (account, pluginId, version) | Source of the installed artifact. |
| `autoProvisioned` | boolean | True when installed by the reconciler (FR-029). |
| `pinned` | boolean | FR-032. |
| `pinnedVersion` | string (optional) | Required when `pinned` is true. Must be an approved version at pin time. |
| `latestApprovedVersion` | string | Maintained by the reconciler (FR-033). |
| `behind` | boolean | True when `latestApprovedVersion` is newer than `installedVersion` (same major, or any newer when pinned). FR-033. |
| `status` | enum: `installing`, `running`, `failed_verification`, `behind`, `revoked`, `source_unavailable`, `source_removed` | Derived from the latest verification and revocation state. Multiple conditions may hold; `status` reports the most actionable one. |
| `lastFailure` | { reason, at } (optional) | Reason from FR-015 vocabulary: `unverified_signature`, `untrusted_source`, `checksum_mismatch`, `source_unreachable`, `key_not_in_keyring`, `origin_mismatch`, `internal_list_violation`. Recorded on update failure (FR-036). |
| `lastUpdateCheckAt` | timestamp | Set by reconciler. |

**Validation rules**
- `pinnedVersion` may be any approved version, not only the current one (FR-032).
- A pin to a revoked version keeps running but is marked `revoked` (edge case).
- Auto-provisioning installs only when no `StackInstallation` exists for (`stackId`, `pluginId`). A stack-level pin takes precedence (edge case).
- Updates never cross a major version (FR-035). The reconciler compares major numbers before applying.

## Audit Event (not stored in the kinds above)

Emitted through `AuditSink` for: submit, approve, revoke, install, pin, unpin, update (FR-037).

| Field | Rules |
|---|---|
| `actor` | Identity of the user or system process (`reconciler` for auto actions). |
| `action` | One of the seven actions above. |
| `pluginId`, `version` | Required. |
| `stackId` | Required for stack-scoped actions (install, pin, unpin, update). |
| `accountId` | Required. |
| `occurredAt` | Required. |
| `outcome` | `success`, or the FR-015 failure reason. |

## State transitions

### CatalogEntry.status

```text
            submit (FR-001)
  (none) ───────────────────► submitted
                                 │  approve by curator ≠ submitter (FR-002, FR-003, FR-004)
                                 ▼
                              approved ──── revoke by curator (FR-006)
                                 │               │
                                 │               ▼
                                 │            revoked  (terminal for new installs and updates;
                                 │                      installed copies keep running)
                                 ▼
                    (new version submitted; never re-enters same version — FR-007)
```

- `submitted → approved` is the only path to `approved` (FR-003).
- `approved → revoked` is the only transition out of `approved`.
- There is no transition from `revoked` back to `approved`. A fix is a new version.

### StackInstallation lifecycle

```text
  (none) ──install (FR-009) / auto-provision (FR-029)──► installing
  installing ──verify OK──────────────────────────────► running
  installing ──verify fails (FR-013, FR-020)──────────► failed_verification  (nothing loaded)
  running ──newer approved version (same major)──────► behind  ──update (FR-031)──► running
  running ──pin (FR-032)──────────────────────────────► pinned (stays on pinnedVersion)
  pinned ──newer approved version──────────────────────► pinned + behind (reported, not applied; FR-033)
  running/pinned ──entry revoked (edge case)──────────► revoked (keeps running; never auto-moved)
  running ──update fails verification (FR-036)────────► running (old version); lastFailure recorded
  running ──source removed from allowed list─────────► source_removed (keeps running; not updatable)
  any ──remove by stack admin─────────────────────────► (none)
```

## Validation rule summary (traceability)

| Rule | Spec reference |
|---|---|
| Account isolation on every kind | FR-008 |
| Unique (pluginId, version) per account | FR-007 |
| Only `approved` entries installable | FR-010 |
| Author cannot approve own submission | FR-004 |
| Curate permission required to approve | FR-002 |
| Allowed-source check before download | FR-011, FR-012 |
| Checksum match for every manifest file | FR-013 |
| Keyring lookup by keyId; origin matches rootUrls | FR-018, FR-019 |
| Internal list never allows bad signatures | FR-021 |
| Template secrets never read back | FR-027, FR-028 |
| Auto-provisioning only for opted-in stacks | FR-029, FR-030 |
| Pins respected by updates | FR-032 |
| Major version boundary | FR-035 |
| Failed update keeps old version and records reason | FR-036 |
