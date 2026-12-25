# Research: Plugin Hub (Private Plugin Catalog & In-App Provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No clarification session was possible. Every open question was resolved here as a decision, following the spec's own "Decisions on open questions from the PRD" section and the codebase. Items marked **Verify** were checked by reading code but still need confirmation in the implementation phase; they are not assumed to be true.

## R-01 Toolchain and versions

**Decision**: Backend Go 1.27.4 (`go.mod`), workspace via `go.work`. Frontend TypeScript 6, React 19.2.8, Node v26.13.0 (`.nvmrc`), pnpm workspaces. Build and test through the Makefile and `pnpm` scripts in `AGENTS.md`.

**Rationale**: These are the versions the repository already builds and tests with. The plan introduces no new language or framework.

**Alternatives considered**: A standalone service for the catalog (rejected: duplicates account, RBAC and license plumbing that Grafana already provides).

## R-02 Where catalog state is stored

**Decision**: Store all Plugin Hub state as App SDK kinds in the existing `apps/plugins` app: `CatalogEntry`, `AccountPluginPolicy`, `AccountKeyring`, `StackInstallation`. Persistence goes through unified storage. No SQL tables or migrations.

**Rationale**: `apps/plugins` already owns the `plugins.grafana.app` API group. Its `Plugin` and `Meta` kinds show the pattern (CUE kind → generated Go/TS via `make gen-apps` → custom storage wrappers). Unified storage gives namespace (account/stack) scoping and resource versioning, which FR-008 and optimistic concurrency for "exactly one approval" (edge case) need.

**Alternatives considered**:
- SQL tables under `pkg/services/sqlstore/migrations/` (rejected: adds migration matrix work across SQLite/MySQL/Postgres, and no existing plugin state uses SQL in this layer).
- Extend the `Plugin` kind (rejected: `Plugin` is instance-local and read from the running instance; the file comment says search would come back empty).

**Caution**: `pkg/storage/unified/AGENTS.md` requires that API-layer callers and unified storage stay compatible in both directions. The new kinds are additive, so they do not change existing kinds' schemas. **Verify** in the tasks step that adding kinds does not require a unified-storage change.

## R-03 Verifying private plugins against the account keyring

**Decision**: Keep the existing manifest model. `keyId` names the key, `rootUrls` scope the origin, and `files` carries checksums. For `private` and `private-glob` signature types, the key is looked up in the account's `AccountKeyring`, not the instance keystore. For `grafana`, `commercial` and `community` types, the existing public-key path is unchanged. The account keyring also holds the upstream Grafana public keys (FR-022) by reference to the existing keystore, so federated public plugins verify without extra setup.

**Rationale**: `pkg/plugins/manager/signature/manifest.go` already implements `keyId` lookup (through `plugins.KeyRetriever`), `rootUrls` matching (`urlMatch`), checksum verification (`verifyHash`), and the `private`/`private-glob` types. The only missing piece is which keyring the lookup uses. Changing the key source keeps verification rules identical, which is what SC-002 tests.

**Alternatives considered**: A new signature type for account plugins (rejected: duplicates the manifest validation and widens the verification surface).

## R-04 Internal (unsigned-allowed) plugin IDs

**Decision**: An `AccountPluginPolicy` holds the internal plugin ID list. The signature step allows an *unsigned* plugin only when its ID is on the account's list and the plugin was installed through Plugin Hub for that stack. A plugin with a signature *present but invalid or modified* is rejected regardless of the list (FR-021). The instance-wide `allow_loading_unsigned_plugins` setting (`pkg/setting/setting_plugins.go`, `pluginconfig/config.go`) is not read or changed by this feature (FR-023).

**Rationale**: The spec's rule is "listing an ID never allows a bad signature". The existing code already separates "unsigned allowed" (`PluginsAllowUnsigned`) from signature validation. A per-install allowance keeps the instance-wide switch out of the design.

**Open point, decided**: On restart, the loader must re-verify Hub-installed plugins. Decision: the Hub install record (`StackInstallation`) carries the verification outcome, and the Hub plugin source passes the internal allowance to the signature calculator for that plugin ID. **Verify** how `plugins.AddOpts` and the loader's signature validation step can receive this without changing the `Installer` interface (only the `AddOpts` struct is expected to change; its fields are currently unexported, see `pkg/plugins/ifaces.go`).

**Alternatives considered**: Treat internal IDs as a stack-level setting (rejected: the spec's Decision says per-account, and a stack cannot add its own internal IDs).

## R-05 Allowed artifact sources enforced before download

**Decision**: Add a decorator around `pkg/plugins/repo` `Service` (`repo.Service` interface in `pkg/plugins/repo/ifaces.go`) that resolves the entry's source host against the account's allowed list (public grafana.com always; the account's private artifact store; registered custom hosts) and returns an error before any HTTP request. The same check runs for every URL in the manifest's additional assets (FR-014) and for `GetPluginArchiveByURL`.

**Rationale**: FR-012 demands refusal "before downloading anything", and edge case "manifest lists additional asset hosts not on the allowed list" requires the rule per asset. A decorator on the interface makes every install path go through the rule.

**Alternatives considered**: Checking in the API handler (rejected: other callers, such as auto-provisioning, would skip it).

## R-06 Install, checksum failure and rollback

**Decision**: Reuse `PluginInstaller.Add` (`pkg/plugins/manager/installer.go`), which already stages the new version, replaces the previous one, and removes the staging directory. Hub installs add a checksum pass after unpacking (FR-013). On any failure, the staged files are deleted and the previously running version is untouched (FR-036). Verification failures are mapped to the reasons listed in FR-015 (unverified signature, untrusted source, checksum mismatch, source unreachable).

**Rationale**: The installer's replace-and-cleanup path already covers "no partial plugin left loaded" (edge case: source unreachable). The new work is the checksum pass and error classification.

**Alternatives considered**: A separate install pipeline for private plugins (rejected: fork of the same logic, with more drift risk).

## R-07 Reconciler: auto-provisioning, updates and pinning

**Decision**: A new reconciler in `pkg/services/pluginsintegration/pluginhub` runs on a fixed interval (default 2 minutes for auto-provisioning, hourly for updates). It:
- auto-provisions approved entries into opted-in stacks that do not already have the plugin installed (FR-029, FR-030);
- updates unpinned installed plugins to the latest approved version within the current major version (FR-031, FR-035, Decision in spec);
- skips pinned plugins (FR-032) and marks them `pinned` and `behind` (FR-033);
- never moves a stack onto a revoked version (edge case).

Updates do not need curation review (FR-034).

**Rationale**: SC-001 (under 10 min median from approval to install) needs a poll interval well under 10 min. SC-005 (update lag p90 under 48 h) is loose enough for an hourly update pass. A single reconciler keeps pin and major-version rules in one place.

**Alternatives considered**:
- Event-driven fan-out on approval (rejected for now: needs a reliable event bus across apiserver and stack boundaries; polling is simpler and meets SC-001).
- Extending `pkg/services/updatemanager/plugins.go` (rejected: see plan Complexity Tracking; it is public-catalog and `pluginsAutoUpdate`-gated).

**Testing**: Use `testing/synctest` for the interval and for update-lag assertions; do not sleep.

## R-08 Shared templates and secrets

**Decision**: Template non-secret settings are stored in the `CatalogEntry` spec. Template secret fields are encrypted with `secrets.Service.EncryptJsonData` (`pkg/services/secrets/secrets.go`) before storage. The API returns only the names of secret fields and a masked marker (FR-025). Datasource secret fields are write-only. The existing datasource API already reports encrypted fields as `secureJsonFields` (`pkg/api/datasources.go`), and Hub installs reuse that shape. **Verify** that no read path in the apps/plugins storage can return a decrypted secret.

**Rationale**: Reuses the platform secrets service the spec names as a dependency. The `secureJsonFields` shape already exists for datasources, so clients see one convention.

**Alternatives considered**: Storing secrets in the App SDK kind's spec (rejected: unified storage is not an encrypted secret store).

## R-09 Audit events

**Decision**: Define a small `AuditSink` interface in `pluginhub` with one method per action (submit, approve, revoke, install, pin, unpin, update). Each event carries actor, plugin ID, version and target stack. Wire it to the platform's audit mechanism when present.

**Gap, flagged**: The spec says "the standard audit event mechanism is available". In this checkout, `pkg/services` and `pkg/infra` contain no audit package (searched for "audit" under `pkg/infra` and `pkg/services/accesscontrol`; no hit). The audit implementation is likely in the Enterprise tree. **Verify** the actual interface before tasks are written. Until then, the OSS build uses a no-op sink, and the feature stays off in OSS (`pluginHub` is Enterprise/Cloud only).

**Alternatives considered**: Writing events to logs only (rejected: FR-037 and SC-008 need a queryable audit record).

## R-10 Metrics and telemetry

**Decision**: Register metrics through `pkg/infra/metrics` following `contribute/backend/instrumentation.md`:
- counters: entries published, approvals, installs (labelled by outcome), updates applied, verification failures (labelled by reason);
- histograms: update lag (seconds);
- gauge: pinned-plugin coverage per account, sampled by the reconciler.

Labels: outcome and reason only. Plugin IDs, account IDs and stack IDs are not metric labels (cardinality). Metric names are new, so there are no renames that would affect existing dashboards or alerts.

**Rationale**: FR-038 requires usage counts through the standard pipeline. FR-039 forbids sending plugin content externally; these metrics contain no content.

## R-11 Feature gating and licensing

**Decision**: Add a `pluginHub` feature toggle in `pkg/services/featuremgmt/registry.go` (stage experimental, default false, owner: the catalog squad that owns `pluginsAutoUpdate`). Run `make gen-feature-toggles`. Check availability as `pluginHub` on AND the Enterprise license feature from `pkg/services/licensing` (`FeatureEnabled`). When either is off, all Hub endpoints return unavailable, and already-installed plugins keep loading (FR-040).

**Gap, flagged**: The OSS licensing service returns false for every feature (`pkg/services/licensing/oss.go`). The Enterprise license feature name for Plugin Hub is not in this checkout. **Verify** the exact name with the licensing owners; the plan uses a constant that is easy to change.

**Alternatives considered**: Gating only on the toggle (rejected: spec requires Enterprise license gating).

## R-12 Authorization and separation of duties

**Decision**: Add plugin actions `plugins.catalog:read`, `plugins.catalog:submit`, `plugins.catalog:curate` to the plugin action sets in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`, following the existing `plugins:install` and `plugins.app:access` pattern. Reuse `plugins:install` for install and pin. The service layer enforces FR-004 (author cannot approve own submission) and the rule that an account admin without `curate` cannot approve (FR-002). RBAC alone does not enforce separation of duties.

**Rationale**: Existing plugin RBAC already uses action sets with a `ScopeProvider`. The separation-of-duties rule needs a check against the stored author identity, which RBAC cannot express.

## R-13 Frontend placement

**Decision**: Hub UI goes in `public/app/features/plugins/hub/`, beside the existing `public/app/features/plugins/admin/`. Components use function components, Emotion via `useStyles2`, and RTK Query for data, following `AGENTS.md`. Install and pin actions call the custom routes in the API contract. Secret values are never rendered (only masked markers).

**Verify**: Whether the Hub entry point should be a new nav item or a tab in the existing plugin admin page is a product decision not stated in the spec; the plan chooses a tab in the existing admin page to avoid a new top-level route.

## R-14 Public catalog listing (User Story 3)

**Decision**: The catalog list merges public grafana.com entries from `pkg/plugins/repo` (`GetPluginsInfo`) with the account's approved private entries. Each row carries signature level (public or private) and source. The public listing reuses the existing repository client, so no change to grafana.com is required.

**Rationale**: `GetPluginsInfo` already exists (`pkg/plugins/repo/service.go`). The merge is a read-side concern in the API layer.

## Resolved NEEDS CLARIFICATION

None remain unresolved in the plan. Gaps that depend on code outside this checkout (audit interface R-09, licensing feature name R-11) are listed above as **Verify** items and have stated defaults, so the implementation can proceed without blocking.
