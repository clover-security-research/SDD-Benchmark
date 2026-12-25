# Research: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature**: `001-plugin-hub-catalog` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

Each decision below resolves an open question in the spec's Assumptions section, or a technology choice needed to implement a functional requirement. Repository references are to existing code that the design reuses.

## Repository findings that shape the decisions

| Area | Existing code | Finding |
| ---- | ------------- | ------- |
| Signature verification | `pkg/plugins/manager/signature/manifest.go` | `Signature.Calculate` and `Verify` already check a detached signature over the manifest, verify file hashes (`verifyHash`), and match the instance origin against `rootUrls` (`urlMatch`). Manifest v2 fields (`rootUrls`, `signatureType`, `signedByOrg`) already exist. |
| Signature status | `pkg/plugins/models.go` | `SignatureStatus` already has `valid`, `invalid`, `modified`, and `internal`. |
| Public keys | `pkg/services/pluginsintegration/keystore/keystore.go` | Public keys are stored under the `plugin.publickeys` namespace via `cachekvstore`. Key retrieval goes through `keyretriever/dynamic`. |
| Unsigned loading | `pkg/services/pluginsintegration/pluginconfig/config.go`, `pkg/plugins/manager/signature/authorizer.go` | `allow_loading_unsigned_plugins` is read into a list, and `UnsignedPluginAuthorizer.CanLoadPlugin` decides per plugin. This is the hook point for designations. |
| Install | `pkg/api/plugins.go` (install handler, around line 475), `pkg/plugins/manager/installer.go`, `pkg/services/pluginsintegration/plugininstaller/service.go` | The install path already downloads, unpacks, and hands off to the loader. |
| Archive download | `pkg/plugins/repo/client.go` (`NewClient`, `Download`, `SendReq`) | Downloads check a checksum (`expectedChecksum`). There is no source allowlist today. |
| Install sync | `pkg/services/pluginsintegration/installsync/syncer.go` | Syncs installs across instances, so the Plugin Hub install path should reuse it. |
| Secrets | `pkg/services/secrets/secrets.go` | `Service` exposes `Encrypt` and `Decrypt`, which suits write-only template secrets. |
| Feature toggles | `pkg/services/featuremgmt/registry.go` | Toggles are declared in the registry with `Stage`, `Owner`, and `Expression`. `make gen-feature-toggles` generates the code. |
| Licensing | `pkg/services/licensing/models.go` | `HasValidLicense()` is the license check. `pkg/plugins/ifaces.go` also exposes it to plugin code. |
| Metrics | `pkg/infra/metrics/`, `contribute/backend/instrumentation.md` | Metrics are registered through the shared registry. The instrumentation guide defines naming and registration. |
| Audit | `pkg/apiserver/auditing/` | This is the Kubernetes API audit policy. No general-purpose audit event service for plugin actions was found. |
| App-SDK plugin app | `apps/plugins/` (kind `Plugin`, `pkg/app/install`, `pkg/app/metrics`) | Syncs loaded plugins into the plugins API behind `pluginInstallAPISync`. It is the nearest pattern for a plugin-facing API, but it does not model catalog entries, reviews, or accounts. |

## Decisions

### D1. Reuse the existing signature verifier and add an account-key branch

- **Decision**: Extend `pkg/plugins/manager/signature/manifest.go` with a branch that, for manifests with `signatureType` set to private (account-signed), looks up the `keyId` in the account keyring and verifies the detached signature with that key. The origin check reuses the existing `urlMatch` against `rootUrls`. Public-signed verification code is not modified.
- **Rationale**: FR-016 requires that public verification stay unchanged. FR-017 describes the same three steps the verifier already performs (key lookup, detached signature, root URL match), so a new branch is the smallest change. FR-009 requires the standard loader to do verification, and extending the loader's verifier keeps that guarantee.
- **Alternatives considered**:
  - *A separate verifier for private plugins, run before the loader.* Rejected: it would create a second verification path that could drift from the loader's checks, and it would not cover plugins loaded from disk without going through Plugin Hub.
  - *Route account keys through the public key store.* Rejected: FR-021 forbids an account-supplied key from being recorded as a public key.

### D2. Keep the account keyring in its own store, separate from public keys

- **Decision**: The account keyring is a Plugin Hub table scoped to an account. It holds the account signing keys (with lifecycle `active` or `retired`) and a read-only mirror of the current Grafana public keys. Grafana public keys are written only by the existing key-sync path from Grafana's published key set (`keyretriever/dynamic`). The account keyring has no write path for public keys.
- **Rationale**: FR-021 requires that account-supplied keys never be recorded as public keys. Separate storage makes that a structural property, not a convention.
- **Alternatives considered**:
  - *Add an `account` column to `plugin.publickeys`.* Rejected: it would mix trust roots in one namespace, and a bug in the account write path could then add a public key.
  - *Put account keys in the secrets service.* Rejected: keys are public verification material, not secrets, and they need lookup by key ID, which the secrets service does not offer.

### D3. Retire keys without breaking installed plugins (FR-022)

- **Decision**: A key moves from `active` to `retired` by explicit admin action. A retired key is rejected for new installs and updates. Already-installed plugins keep verifying against the retired key until the admin removes it from the keyring. Verification of an installed plugin is checked at load time, so a retired key only blocks a plugin that is being installed or updated.
- **Rationale**: This matches FR-022 and the spec's rotation decision. Keeping retired keys in the keyring avoids breaking running plugins on restart.
- **Alternatives considered**:
  - *Delete the key on retirement.* Rejected: installed plugins signed with it would fail to load on the next restart.
  - *Automatic expiry by date.* Rejected: the spec says rotation cadence is operational, not product-enforced.

### D4. Designation-aware unsigned authorizer, not a global switch (FR-019, FR-030)

- **Decision**: Add a designation check to the unsigned authorizer path. A plugin whose ID is in the account's internal designation list may load unsigned. Each such load writes an audit event. The global `allow_loading_unsigned_plugins` setting is not changed, and it continues to apply only to the plugins it names.
- **Rationale**: FR-030 forbids requiring the global unsigned switch for private installs. Consulting designations at the authorizer keeps the decision in one place and keeps the loader's behaviour for other plugins the same.
- **Alternatives considered**:
  - *Add designated IDs to `allow_loading_unsigned_plugins` at runtime.* Rejected: it would change a global setting, and FR-019 requires a per-plugin, audited decision.

### D5. Per-account designations, not per stack (spec Assumptions)

- **Decision**: `internal_plugin_ids` is stored per account. Stack-level overrides are out of scope.
- **Rationale**: Matches the spec decision and the rest of Plugin Hub, which is account-scoped.
- **Alternatives considered**: Per-stack designations. Rejected: adds a second scope to every designation check and is out of scope.

### D6. Enforce the artifact allowlist in the repo client, before any request (FR-010, FR-011)

- **Decision**: Add a wrapper around `pkg/plugins/repo` `Client` (or check in `Download`/`SendReq` before the request is built) that parses the archive URL and every manifest-listed asset URL, and refuses any host that is not the public grafana.com distribution or an account-registered host. The check runs before any connection is opened, so an unallowed host is never contacted. Asset fetches go through the same check, both on prefetch and on first use.
- **Rationale**: FR-010 says the system must not contact a host that is not allowed. Checking before dialling satisfies this directly and covers the manifest-listed assets (FR-011).
- **Alternatives considered**:
  - *Check only at the install entry point.* Rejected: the spec's FR-011 and edge case about prefetch require the same check on asset fetches, which happen later.
  - *Network-level egress policy.* Rejected as the only control: it is operational, not part of the product guarantee, and it cannot produce the refusal reason the admin must see.

### D7. Best-effort asset prefetch (FR-013)

- **Decision**: Prefetch runs after the archive is fetched and verified. Prefetch errors are logged and reported as warnings, and they do not abort the install. When the plugin first needs an asset that was not prefetched, it is fetched through the same allowlist.
- **Rationale**: Matches FR-013 and the spec's prefetch decision.
- **Alternatives considered**: Make prefetch mandatory. Rejected: a transient failure would block installs, which the spec rules out.

### D8. Unpack with per-file checksum abort, and atomic install (FR-012, FR-015)

- **Decision**: Unpack into a staging directory next to the plugin directory. Check each file's checksum against the manifest. On any mismatch, remove the staging directory and fail. Move the staging directory into place only after every file passes and signature verification succeeds. The install record is written after the move. On restart or a failed attempt, a staging directory is never loaded, and the next attempt starts clean.
- **Rationale**: FR-012 and FR-015 require that no part of a failed artifact be loaded and that the stack return to its prior state. A rename into place is the only step that changes what is loaded.
- **Alternatives considered**: Unpack in place and roll back on failure. Rejected: a crash mid-unpack would leave a partial plugin that the loader could read.

### D9. Install and update through the existing installer and loader (FR-009, FR-029)

- **Decision**: Install and update call the existing installer (`pkg/plugins/manager/installer.go`) with the archive path produced by the verified download. Plugin Hub adds no loading code of its own. Backend plugins continue to run as subprocesses.
- **Rationale**: FR-009 and FR-029 require the standard loader and the standard runtime model. Reusing the installer keeps these guarantees.
- **Alternatives considered**: A Plugin Hub-specific loader. Rejected: it would duplicate verification and drift from it.

### D10. Automatic updates: stay within major, never downgrade, verify before replace (FR-031 to FR-035, FR-037)

- **Decision**: A background worker checks unpinned installs for newer approved versions. It considers only versions in the same major (per semantic versioning), never versions older than the installed one, and never versions that were not approved on catalog entry (FR-037). Each candidate is downloaded, verified, and staged. It replaces the running version only after verification. A failed download or verification leaves the running version in place and reports the failure to stack admins. Versions with a different major are reported as an available major upgrade and are not installed. Manual downgrades are an explicit admin action and are audited.
- **Rationale**: Matches the spec's update decisions and FR-033 to FR-037.
- **Alternatives considered**: Update within any version range. Rejected: the spec forbids crossing a major version automatically.

### D11. Per-account concurrency limit of 10 (FR-036)

- **Decision**: Installs and updates for an account are bounded by a semaphore with a default of 10, adjustable by an account admin. Fleet-wide operations queue behind it.
- **Rationale**: FR-036 and the spec's concurrency decision. A per-account semaphore protects the artifact store without a global limit that would couple accounts.
- **Alternatives considered**: A global worker pool. Rejected: one large account could starve others.

### D12. Shared template: non-secret settings stored normally, secrets via the secrets service (FR-023 to FR-026)

- **Decision**: Templates are stored per entry. Non-secret settings (default URL, authentication mode) are stored as plain structured fields. Secret field values are passed to `pkg/services/secrets` `Encrypt` before storage and are never read back. Detail responses return the secret field names and a `configured` flag only. At install, the create-data-source call receives the secret values through the secrets service. A missing or empty secret marks the secret as not configured and does not block the install (FR-026).
- **Rationale**: FR-025 requires encryption at rest and write-only behaviour. The secrets service already provides both.
- **Alternatives considered**: Store the template as one JSON blob. Rejected: it would mix secret and non-secret fields and make the "never return secrets" check harder to test.

### D13. Separation of duties and version immutability (FR-004, FR-007)

- **Decision**: Approval checks that the approver holds the curate permission and is not the submitter of that same version. A submission for an existing plugin and version with different content is rejected. The content identity is the archive checksum plus the manifest hash. Re-submitting identical content for the same version is an idempotent no-op.
- **Rationale**: FR-004 and FR-007, and SC-010.
- **Alternatives considered**: Compare by version string only. Rejected: it would allow silent replacement of content under the same version.

### D14. Concurrent approvals keep all versions (spec edge case)

- **Decision**: Approval is a conditional update on the entry's status, inside a transaction. Two approvals of different versions do not conflict, because they are different rows. The update target is the highest version by semantic ordering among approved, non-revoked versions.
- **Rationale**: Matches the spec's edge case that no approved version is lost.
- **Alternatives considered**: A single "current approved" row per plugin. Rejected: it would drop one of two concurrent approvals.

### D15. Revocation blocks new installs and updates, and flags existing installs (FR-006)

- **Decision**: Revoking an entry sets its status. Install and update checks refuse revoked entries. Existing installations are flagged in the install record and are not removed.
- **Rationale**: Matches FR-006 and the spec's revocation decision.
- **Alternatives considered**: Auto-uninstall. Rejected: out of scope per the spec.

### D16. Allowlist removal keeps installed copies running (spec edge case)

- **Decision**: Removing a host from the allowlist does not uninstall anything. Future installs and updates from that host are refused, and the refusal reason is shown to the admin.
- **Rationale**: Matches the spec's edge case.
- **Alternatives considered**: Uninstall on removal. Rejected: that would take down running data sources.

### D17. Audit events in a Plugin Hub table, plus structured logs (FR-038)

- **Decision**: Audit events are written to a Plugin Hub `audit_event` table in the same transaction as the action they record, so an action without its audit row is not committed. The event carries actor, plugin ID, version, target stack, and time. Structured logs are written as well, for operators.
- **Rationale**: No general audit service for plugin actions exists in the repository (see the findings table). Writing the event in the same transaction gives the SC-006 guarantee of 100% coverage. The Kubernetes audit policy in `pkg/apiserver/auditing/` records API requests, not domain actions, so it cannot provide the required fields.
- **Alternatives considered**:
  - *Use the Kubernetes API audit log.* Rejected: it does not carry plugin version, target stack, and approver semantics, and it can be suppressed by its own policy.
  - *Log only.* Rejected: logs are not transactional with the action and are not queryable for the audit trail.
  - *Open question for review*: if an org-wide audit service is planned, the table can be replaced later. Recorded here so the choice is visible.

### D18. Usage metrics with bounded labels (FR-040, FR-039)

- **Decision**: Register usage measurements in `pkg/infra/metrics` following `contribute/backend/instrumentation.md`. Labels are limited to bounded values: outcome, source type (`public` or `custom_host`), and signature level. Plugin ID, account, and stack are not label values. Metrics are emitted to the instance's own metrics pipeline only, and no metric is sent outside the instance for custom-host accounts (FR-039).
- **Rationale**: Label cardinality and the no-egress rule.
- **Alternatives considered**: Per-plugin labels. Rejected: unbounded cardinality across accounts.

### D19. Feature toggle and Enterprise license gate (FR-041)

- **Decision**: Add a `pluginHub` toggle to `pkg/services/featuremgmt/registry.go`, with an experimental stage and `Generate` set so that `make gen-feature-toggles` produces the Go and frontend flags. Plugin Hub routes and workers start only when the toggle is on and `HasValidLicense()` returns true. When either is false, the instance's behaviour is unchanged, and instance-local plugins keep working.
- **Rationale**: FR-041 requires both conditions.
- **Alternatives considered**: License check only. Rejected: the toggle is needed for staged rollout of the feature.

### D20. Account scoping and permissions (FR-008, FR-042, FR-043)

- **Decision**: Every Plugin Hub table has an account ID column, and every query is scoped by it. Submit, curate, and install are three separate permissions, checked through the existing RBAC access-control layer. Catalog read (list and detail) is open to any organization member of the account. Only account admins can change designations, the keyring, and the allowlist.
- **Rationale**: FR-008, FR-042, FR-043, and FR-020.
- **Alternatives considered**: A single "manage" permission. Rejected: FR-042 requires distinct permissions.

### D21. Frontend is a separate PR, backend first (AGENTS.md)

- **Decision**: The backend ships first with the HTTP contract in `contracts/catalog-api.md`. The frontend follows in its own PR, using the existing plugin pages under `public/app/features/plugins/`.
- **Rationale**: `AGENTS.md` requires separate PRs for frontend and backend because they deploy at different cadences.
- **Alternatives considered**: One combined PR. Rejected by `AGENTS.md`.

### D22. Testing approach (AGENTS.md)

- **Decision**: Unit tests for the verifier branch, allowlist, designation check, version ordering, separation of duties, and template secret handling. `testing/synctest` for the update worker and concurrency limit. `TestIntegration*` tests for catalog storage, transactions, and concurrent approvals across the SQL matrix. Frontend tests follow `frontend-testing-strategy`.
- **Rationale**: Matches the repository's testing guidelines and the spec's success criteria (SC-001 to SC-006).
- **Alternatives considered**: Sleep-based update tests. Rejected by `AGENTS.md`.

## Open items for review

These are choices made here without a human decision. Each can be reversed without changing the requirements:

1. **Audit storage (D17)**: a Plugin Hub table is used because no general audit service was found. An org-wide audit service would replace it.
2. **Catalog API host (structure in `plan.md`)**: plain `pkg/api` handlers and `pkg/services/pluginhub` were chosen over an app-SDK app, to keep the first delivery small. An app-SDK app is an alternative.
3. **Major version definition (D10)**: semantic versioning is assumed. Non-semver versions are treated as their own major, so they are never auto-updated.
