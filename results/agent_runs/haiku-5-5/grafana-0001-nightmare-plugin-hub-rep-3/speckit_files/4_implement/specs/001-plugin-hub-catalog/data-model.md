# Data Model: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature**: `001-plugin-hub-catalog` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section and the functional requirements. Storage follows research R1 (App SDK kinds in `apps/plugins`), R4 (keyring), and R8 (templates and secrets). Field names are proposals for the CUE kinds and are finalised during implementation.

## Entities

### CatalogEntry (`PrivatePlugin` kind)

One version of one plugin in an account's private catalog. Belongs to exactly one account.

| Field | Type | Notes |
|---|---|---|
| `accountID` | string | Namespace. Required. Enforces FR-003. |
| `pluginID` | string | Plugin identifier from the manifest. |
| `version` | string | Semver. |
| `signatureLevel` | enum | `private` for Hub entries. `public` and `commercial` appear only in the combined list (FR and US4). |
| `source` | ArtifactSource | See below. |
| `manifestSummary` | object | Parsed manifest: name, type, permissions requested, `rootUrls`. |
| `files` | list of {path, sha256} | Complete file list used for checksum validation (FR-021). |
| `status` | enum | `submitted`, `approved`, `revoked`. See transitions. |
| `submittedBy` | string | Actor who submitted. Used for separation of duties (FR-008). |
| `approvedBy`, `approvedAt` | string, time | Set on approval. |
| `revokedBy`, `revokedAt` | string, time | Set on revocation. |
| `keyID` | string | Key that signed the build. Must reference an account key. |
| `template` | Template (optional) | See below. |

**Identity and uniqueness**: deterministic resource name from `(accountID, pluginID, version)` (FR-005, research R7).

**Validation rules**:
- Signature must verify against an account key at submit time. Missing, invalid, or mismatched signatures reject the submission with a reason and create no entry (US1 scenario 6).
- `submittedBy` must hold the submit permission (FR-006).
- `approvedBy` must not equal `submittedBy` (FR-008).
- `rootUrls` must be present for Hub installs (research R5).

**State transitions**:

```text
(none) --submit--> submitted --approve (curate, not submitter)--> approved --revoke (curate)--> revoked
                       |                                                        (terminal)
                       +--reject (signature/duplicate): no entry created
```

- `revoked` is terminal. A corrected build is a new version (FR-002).
- No transition returns an entry to `approved`.

### ArtifactSource

| Field | Type | Notes |
|---|---|---|
| `type` | enum | `public` (grafana.com), `private` (account artifact store), `custom` (allowlisted host). |
| `url` | string | Required for `custom`. Host must be in the account allowlist (FR-020). |
| `host` | string | Derived. Compared against `rootUrls` (research R5). |

### Template (embedded in CatalogEntry)

| Field | Type | Notes |
|---|---|---|
| `settings` | map of string to string | Non-secret settings. Visible to any org member in the detail view (FR-030). |
| `secretRefs` | map of string to SecretRef | Secret credentials. Values are write-only and stored in GSM (FR-031, FR-032). |

**SecretRef**: `{ keeperRef, maskedValue }`. `maskedValue` is a fixed placeholder such as `********`. The plaintext value is never returned.

**Rules**:
- Template is copied into the new data source at install (FR-033). Later template changes apply only to new installs.
- Templates are scoped to the account (FR-034).

### AccountKey (keyring entry)

| Field | Type | Notes |
|---|---|---|
| `accountID` | string | Namespace. |
| `keyID` | string | Key identifier used in signatures. |
| `publicKey` | string | Armored public key. |
| `status` | enum | `active`, `retired`, `removed`. |
| `history` | list of {action, actor, at} | Add, replace, remove events (FR-017). |

**Rules**: `active` and `retired` keys verify signatures. `removed` keys return key-not-found (no fallback to unsigned, FR-017). Public grafana.com keys are not stored here (research R4).

### InternalPluginDesignation

| Field | Type | Notes |
|---|---|---|
| `accountID` | string | Per account (spec Assumptions). |
| `pluginID` | string | Plugin identifier allowed to load unsigned. |
| `designatedBy`, `designatedAt` | string, time | Audit fields. |

**Rules**: Being designated does not bypass verification of a present signature (FR-015, research R3). Removing an entry stops the plugin loading on its next load attempt (US5 scenario 5).

### ArtifactHostAllowlist

| Field | Type | Notes |
|---|---|---|
| `accountID` | string | Per account. |
| `host` | string | Registered by an account admin. |
| `addedBy`, `addedAt` | string, time | Audit fields. |

### StackInstallation

A plugin installed in a specific stack, or in an organization within a stack.

| Field | Type | Notes |
|---|---|---|
| `stackID` | string | Target stack. |
| `orgID` | int, optional | Organization scope when the install is org-level. |
| `pluginID` | string | |
| `installedVersion` | string | |
| `pinned` | bool | Pin state (FR-039). A pinned install is never auto-updated. |
| `revoked` | bool | Set when the catalog entry is revoked. Install is flagged, not removed (FR-041). |
| `source` | ArtifactSource | Where the installed archive came from. |
| `prefetchFailures` | list of string | Recorded asset prefetch failures (FR-023). |
| `lastCheckedAt` | time | Last update check (FR-035). |

**Rules**:
- A second install of a different version over an existing install is refused with a conflict (FR-024).
- Major-version upgrade requires an explicit install (FR-038). It is audited and does not delete the previous data source configuration (edge case).

### VersionPin

Represented as `StackInstallation.pinned` plus the pinned version (`installedVersion`). A pin removal moves the stack to the latest approved version on the next update cycle (US6 scenario 5).

### ReviewView (derived, not stored)

Computed on read for a curator (FR-004, SC-002):

- `manifestSummary` of the submitted entry.
- `files` (complete list).
- `requestedPermissions` from the manifest.
- `diffFromApproved`: difference against the most recently approved version of the same `pluginID`, or a `firstVersion: true` indicator.

### AuditEvent

| Field | Type | Notes |
|---|---|---|
| `action` | enum | `submit`, `approve`, `revoke`, `install`, `uninstall`, `pin`, `unpin`, `update`, `template_change`, `keyring_change`, `allowlist_change`, `internal_designation_change` (FR-042). |
| `actor` | string | |
| `pluginID`, `version` | string | Where applicable. |
| `target` | string | Stack or account. |
| `outcome` | enum | `success`, `refused`, `failed`. |
| `reason` | string | Human-readable reason. Never contains secret values (FR-045). |
| `at` | time | |

**Rules**: No plaintext secrets, key material beyond the key ID, or credentials in any field.

## Relationships

```text
Account 1 ── * CatalogEntry ── 0..1 Template ── * SecretRef (GSM)
Account 1 ── * AccountKey
Account 1 ── * InternalPluginDesignation
Account 1 ── * ArtifactHostAllowlist
Account 1 ── * Stack ── * StackInstallation ── 1 CatalogEntry (by pluginID + version)
Any action ── * AuditEvent
```

## Invariants (test targets)

1. At most one `CatalogEntry` per `(accountID, pluginID, version)` (FR-005).
2. `approvedBy != submittedBy` for every `approved` entry (FR-008).
3. No transition from `revoked` to any other status (FR-002).
4. No `StackInstallation` is reported as installed unless its files are complete and verified (FR-022).
5. Secret values never appear in any API response, audit event, or log line (FR-032, FR-045, SC-006).
6. A `removed` account key never verifies a signature (FR-017).
7. An automatic update never crosses a major version (FR-038).
8. A pinned installation is never changed by the updater (FR-039, SC-008).
