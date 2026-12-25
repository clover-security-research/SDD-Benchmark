# Research: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature**: `001-plugin-hub-catalog` | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry records the decision, the rationale, and the alternatives considered, in the format Spec Kit requires. Findings cite the repository as it stands on branch `HEAD` (main at `688b14290a6`).

## Planning decisions

These are the planning items that the spec deferred or left as open questions (spec Assumptions and PRD §10). They were decided without a stakeholder, as the `/speckit-plan` instructions require.

### R0. Governing constitution

**Decision**: Use `AGENTS.md` (and the directory-scoped files it names) as the gate source, because `.specify/memory/constitution.md` is an unfilled template with no ratified principles.

**Rationale**: It is the only authoritative, populated guidance in the repository, and it already states the rules that matter here (tests, synctest, metrics, feature toggles, separate frontend and backend PRs, security).

**Alternatives considered**: Treating the Constitution Check as vacuous (rejected: it would hide real repo rules). Filling the constitution from `AGENTS.md` during this step (rejected: constitution authoring is a separate Spec Kit step, `/speckit-constitution`, and this step is scoped to planning).

### R1. Where the catalog state lives

**Decision**: Catalog entries, approvals, templates (non-secret part), pins, revocations, the internal-plugin designation list, and the artifact-host allowlist are App SDK kinds in `apps/plugins` (`apps/plugins/kinds/*.cue`, generated with `make generate`), stored through unified storage. They are namespaced per account.

**Rationale**:
- `apps/plugins` is already the plugin API surface. It has `Plugin` and install kinds, and `installsync` syncs installs into it (`pluginInstallAPISync`).
- Unified storage gives versioned, audited resources with the same access-control model as other kinds.
- `AGENTS.md` says migrations and multi-tenant data are not written against the legacy secrets database, and `pkg/storage/unified/AGENTS.md` requires backward-compatible changes when API-layer callers change. Additive kinds satisfy this.

**Alternatives considered**:
- *Extend the existing `Plugin` kind*: rejected, because it is a read-from-disk view ("Plugins are read from the running instance rather than unified storage") and would mix a disk projection with governed state.
- *SQL tables with migrations in `pkg/services/sqlstore/migrations/`*: rejected for the catalog. It would need postgres and mysql migration runs and per-backend tests, and it duplicates the unified-storage path the platform is moving to. It stays the fallback if unified storage cannot express the required uniqueness rule (FR-005), which is handled in R7 instead.

### R2. Account and stack scope

**Decision**: An *account* is the Grafana Cloud or Enterprise account identified by the license; a *stack* is a Grafana instance that belongs to that account. A self-managed Enterprise install is one account with one stack. Organizations inside a stack are used only for the "stack or organization" install target in the spec, and install state is recorded per stack with an optional org scope.

**Rationale**: Matches the spec's wording ("account holds a private catalog", "installed into their stack or organization"), and the existing licensing environment already identifies the account and its stacks (`pkg/services/licensing`, `Licensing.HasValidLicense()`).

**Alternatives considered**: Treating each org as an account (rejected: FR-003 says entries and keys are account-scoped, and orgs inside a stack share the plugins directory, so per-org catalogs would conflict on disk).

### R3. Internal plugin designation and the unsigned branch

**Decision**: The account's internal-plugin list is checked only inside the `SignatureStatusUnsigned` branch of `signature.Validation.ValidateSignature`, via an extended authorizer. The existing `allow_loading_unsigned_plugins` list stays as is. Present-but-invalid or modified signatures never reach the internal check.

**Rationale**:
- Today `ValidateSignature` calls `authorizer.CanLoadPlugin` only for unsigned plugins (`pkg/plugins/manager/signature/signature.go`). Keeping the new check in that branch preserves FR-015's rule that being on the list does not bypass a present signature.
- `UnsignedPluginAuthorizer.CanLoadPlugin` already returns `true` for any non-unsigned status, so it must not be called as the only gate for signed plugins. The new hook must not change that behaviour, or a modified signed plugin could be accepted. A test pins this down (see the quickstart).

**Name collision (important)**: `plugins.SignatureStatusInternal` already exists and means *core plugin, no signature* (`pkg/plugins/models.go`). The spec's "internal plugin" means *an unsigned first-party plugin the account lists by ID*. The code must not reuse `SignatureStatusInternal` for it. Use the term "internal designation" in code and docs (for example `InternalPluginDesignation`), and keep the spec's "internal plugin" as the user-facing phrase.

**Alternatives considered**: Setting a new `SignatureStatus` for designated plugins (rejected: it would leak into every consumer of signature status, including the UI and support bundles). Reusing `allow_loading_unsigned_plugins` by writing account IDs into the ini file (rejected: it is instance-wide, not per account, and cannot be changed through the API).

### R4. Account keyring

**Decision**: Add a second `plugins.KeyRetriever` implementation, `keyretriever/account`, and compose it with the existing static and dynamic retrievers. Lookup order is by `keyId`: static Grafana key, then synchronized grafana.com keys (existing dynamic retriever), then account keys. Each account key has `keyId`, `publicKey`, `status` (active, retired, removed), and audit history. Only active and retired keys are returned for verification. Removed keys return a key-not-found error.

**Rationale**:
- Verification already selects a key by `keyId` (`signature.Verify(ctx, keyID, block)`), so account keys need no new verification path.
- Keeping account keys in their own retriever avoids letting an account key verify public plugins (FR-014) or letting a grafana.com key verify an account-signed entry under a different account's policy.
- FR-017 (no fallback on removal) is enforced because a missing key is an error, never a reason to try the unsigned branch.

**Alternatives considered**: Writing account keys into the existing `dynamic.KeyRetriever` KeyStore (rejected, see the Complexity Tracking note in plan.md). A single global keyring with an account label check (rejected: a single shared trust store is harder to audit and to scope per FR-003).

### R5. Artifact fetch and source-host checks

**Decision**: Extend `pkg/plugins/repo` with a source-typed fetch. Source types are `public` (grafana.com, unchanged), `private` (account artifact store), and `custom` (host must be on the account allowlist). Hub installs and updates always go through the server. Hosts are checked against the allowlist before any request is made, and redirects are re-checked.

**Rationale**: `repo.Service` already has `GetPluginArchiveByURL`, which is the seam to extend. Keeping the check before the request makes SC-005 (100% of disallowed-host installs refused) testable without a network.

**Important finding**: The existing manifest `rootUrls` check (`pkg/plugins/manager/signature/manifest.go`, around line 188) compares `rootUrls` against `GrafanaAppURL`, which is the URL of the Grafana instance, not the artifact source. FR-012 requires the install origin (artifact source) to match the manifest's allowed origins. Decision: keep the existing `rootUrls` check unchanged for non-Hub plugins, and add a second check for Hub installs that compares the artifact source host against `rootUrls`. For Hub installs `rootUrls` is required (today it is optional, and an absent list skips the check).

**Alternatives considered**: Changing the existing `rootUrls` semantics globally (rejected: it would change behaviour for public and provisioned plugins, against FR-047). Allowing any host and relying on signatures alone (rejected: FR-020 and SC-005 require an allowlist).

### R6. All-or-nothing install, checksums, and concurrency

**Decision**:
- Install path: download to a staging directory, validate every file's checksum against the manifest during unpack (`storage` extraction), validate the signature, and only then atomically replace the target directory (existing `PluginInstaller.replace` staging). Any failure removes the staging directory and leaves no entry in the plugins location.
- Concurrency (the spec deferred this to planning): no account-level distributed throttle in the first delivery. Instead, each stack has a bounded number of concurrent Hub installs (a small process-local semaphore), and background updates add random jitter across the 24-hour window. Revisit with measured data before Cloud rollout (see R9).

**Rationale**: `PluginInstaller.install` already stages downloads and replaces directories after extraction, which gives FR-022 most of the way. A process-local bound and jitter cover the fleet-rollout edge case (many stacks at once) without a new distributed lock. SC-003 is the measurable target that would trigger a distributed throttle if it is missed.

**Alternatives considered**: A distributed per-account throttle via `serverlock` (deferred: it adds a shared bottleneck and a new failure mode before we have data). No bound at all (rejected: a fleet rollout would hammer the artifact store).

### R7. Uniqueness and duplicate submissions

**Decision**: Enforce FR-005 (one entry per plugin ID and version per account) in the catalog service, using a deterministic resource name derived from `(accountID, pluginID, version)`. The create path is a conditional create, so a concurrent duplicate is rejected by storage and not only by a read-then-write check.

**Rationale**: A deterministic name turns uniqueness into a storage-level conflict, which avoids a race between two authors submitting the same version.

**Alternatives considered**: A read-then-write check (rejected: racy). A unique index (only available if R1 falls back to SQL).

### R8. Templates and secrets

**Decision**: Non-secret template settings are stored on the catalog entry. Secret credentials are written through the Grafana Secrets Manager keeper (`pkg/registry/apis/secret`) and are write-only: the API returns only a masked placeholder and a reference. Install creates the data source with non-secret settings and stores secrets through the keeper. The legacy `pkg/services/secrets` package is not used, because it is deprecated for multi-tenant APIs.

**Rationale**: FR-031 (envelope-encrypted via the secrets service), FR-032 (write-only), and the `AGENTS.md`-level direction away from the legacy secrets database all point this way. Template changes apply only to new installs (FR-033), which means the template is copied into the data source at install time and not referenced live.

**Alternatives considered**: Storing secrets in the entry spec (rejected: it violates FR-031 and FR-032). Re-resolving the template on each read (rejected: it would change stack configuration after install, against FR-033).

### R9. Performance and scale assumptions

**Decision**: Planning assumptions (not measured): tens of private plugins per account, a few versions each, hundreds of stacks in the largest fleet. The update check runs once per stack per 24 hours with jitter, so the peak load on the catalog is bounded by stacks/24h, not by plugin count. SC-003 (median under 10 minutes) and SC-007 (p90 update lag under 48 hours) are the acceptance numbers. Add metrics for both (R10) so that the planning items can be revisited with data.

**Rationale**: The spec gives targets but no scale, so the plan states the assumption and makes it observable.

**Alternatives considered**: Event-driven push to all stacks on approval (rejected for the first delivery: it multiplies load at approval time, and the 24-hour poll already meets SC-007; a push can be added later as an optimisation).

### R10. Metrics, audit, and telemetry

**Decision**:
- Usage measures (FR-043): counters for entries published, approvals, installs; gauges or histograms for update lag and pin coverage. Register once, using the naming rules in `contribute/backend/instrumentation.md`. Labels are limited to low-cardinality values (source type, outcome, major-version class). Plugin IDs, stack IDs, and account IDs are not labels.
- Audit (FR-042, FR-017, FR-045): an `audit` interface in the OSS tree with a no-op default, and the Enterprise overlay provides the sink. Audit records carry actor, plugin ID, version, and target, and never carry secret values or credential material.
- Data residency (FR-044): for custom-host-only deployments, no telemetry leaves the instance. The metrics pipeline is local by default; no new outbound telemetry is added.

**Rationale**: Matches `AGENTS.md` review rules on metric naming, duplicate registration, and cardinality. Follows the existing OSS no-op plus Enterprise overlay pattern (as in `pkg/services/licensing/oss.go`).

**Alternatives considered**: Logging audit events as plain logs (rejected: FR-042 requires an audit record, and logs are not durable or queryable as audit data). Per-plugin labels (rejected: cardinality).

### R11. Feature toggle and licensing

**Decision**: Add a `pluginHub` toggle in `pkg/services/featuremgmt/registry.go` (owner: the grafana catalog squad, stage experimental, expression `false`), then run `make gen-feature-toggles`. Enforce it together with `Licensing.HasValidLicense()` (existing `plugins.Licensing` interface), so that the feature is off unless both the toggle and an Enterprise or Cloud license are present. Installed plugins keep running when the license lapses (FR-048).

**Rationale**: Matches existing toggle patterns (`pluginInstallAPISync`, `pluginStoreServiceLoading`). The `Licensing` interface already exists and has an OSS implementation.

**Alternatives considered**: Gating only by license without a toggle (rejected: the spec requires the toggle, FR-046). Gating only by the toggle (rejected: FR-046 requires the license to enforce it).

### R12. Frontend approach

**Decision**: Extend `public/app/features/plugins/admin/` (Browse, PluginDetails, state, api, types, routes) with Hub entries, origin and signature badges, a review page for curators, a submit page for authors, and masked template display. State follows the existing admin Redux pattern in `state/actions.ts` and `reducer.ts`. New UI is covered by React Testing Library tests per `frontend-testing-strategy`, and by Playwright specs for the main flows.

**Rationale**: `AGENTS.md` asks for Redux Toolkit slices and the existing patterns. The admin area already lists plugins and shows details, so the Hub is a filter and extension of it rather than a parallel app.

**Alternatives considered**: A separate Hub app (rejected: it would duplicate the catalog list and the install flow). RTK Query for the new endpoints (possible, but it would diverge from the surrounding admin code; if the admin area migrates later, the migration is separate).

### R13. Keyring rotation (spec follow-up)

**Decision**: Keys have a status (active, retired, removed). Rotation adds a new active key, marks the old key retired (verification still accepts it, so already-installed plugins keep working), and once no approved entry uses it, marks it removed. Removal, add, and replace are audited (FR-017). Rotation is an admin action with a runbook in the docs PR. The runbook is a deliverable, not a code path.

**Rationale**: Keeps key-not-found failures explicit (spec edge case: key rotated or removed, reload fails with key-not-found) and avoids a silent unsigned fallback.

**Alternatives considered**: Hard replace of a key (rejected: it would break approved entries signed with the old key at their next reload).

## Other findings from the codebase

- **Feature gate for unsigned behaviour**: `pluginsintegration/pluginconfig` reads `allow_loading_unsigned_plugins`. This must keep working unchanged (FR-016, FR-047).
- **Plugin signature reference**: `pkg/plugins/manager/signature/statickey` holds the grafana.com public key. Public verification remains as-is (FR-014).
- **Dynamic key sync**: `pkg/services/pluginsintegration/keyretriever/dynamic` syncs grafana.com keys every 10 days. Keeps FR-013 satisfied. Its ManifestKeys shape is reused for account key storage where it fits.
- **Install sync**: `pkg/services/pluginsintegration/installsync` shows the background-service pattern (`registry.BackgroundService`, `registry.CanBeDisabled`, `serverlock`, retry backoff). The updater copies this shape, including infinite retries with capped backoff.
- **Update manager**: `pkg/services/updatemanager` is the reference for a periodic background check.
- **Legacy secrets**: `pkg/services/secrets` is deprecated for multi-tenant use. GSM (`pkg/registry/apis/secret`) is the target.
- **Unpack safety**: `pkg/plugins/storage/fs.go` already rejects rooted paths, unsafe symlinks, and out-of-root targets. Checksum validation is added on top, not instead.

## Alternatives considered (cross-cutting)

- **Build the whole feature in `apps/plugins` only**: rejected. Signature verification, unpack, and loading run in the core plugin pipeline, and moving them would touch the loader for every plugin.
- **Put Hub in the Enterprise repo only**: rejected for OSS hooks. Interfaces, toggle, and no-op defaults belong here so that OSS builds and the feature-off path stay identical (SC-011).

## Open items carried to tasks

These are not blockers for the plan. Resolution recorded under T106:

1. **Overlay file names (not confirmable from this checkout for the sinks and catalog).**
   - Status: partly resolved. The overlay gate is `pkg/extensions/ext.go`, set by `ENTERPRISE_EXT_FILE` in the [Makefile](../../Makefile) (line 123). It is absent here, so Enterprise targets are skipped. The Wire overlay is `wireexts_enterprise.go` (see [pkg/server/doc.go](../../pkg/server/doc.go) and [pkg/server/wireext/doc.go](../../pkg/server/wireext/doc.go)); it is also absent here.
   - Evidence checked: `pkg/extensions/` holds only `main.go`, `enterprise_imports.go`, and its test, all generated by `scripts/ci/generate-enterprise-imports` from a sibling `grafana-enterprise` checkout. `devenv/frontend-service/build-grafana.sh` also tests for `pkg/extensions/ext.go`. The OSS side defines `ProvidePluginHubAuditSink` (a `NoopSink`) in [pkg/services/pluginsintegration/pluginsintegration.go](../../pkg/services/pluginsintegration/pluginsintegration.go), with the comment that the overlay replaces it. No file name for the audit sink, license sink, or Enterprise catalog implementation appears in this checkout, the spec, or the plan.
   - Decision: the OSS side keeps the interfaces and no-op defaults. Do not invent overlay file names. The exact names of the audit sink, license sink, and catalog implementation files are not confirmable from this checkout.
   - Owner: Enterprise repo owners (the `grafana-enterprise` maintainers who own `wireexts_enterprise.go` and `pkg/extensions`) to confirm the file names before the Enterprise tasks are written.

2. **SC-003 measurement method (proposed, pending lead/PM sign-off).**
   - Status: proposed. The spec (SC-003, median approval-to-installed-and-loaded under 10 minutes across a fleet) and the plan do not fix a method.
   - Decision (proposed): use both, with separate roles.
     - Synthetic fleet test in CI: simulate many stacks against the real install and update pipeline, with fake catalog and artifact store and an injected clock (`testing/synctest` rather than sleeps). This verifies the logic that CI can check: the process-local concurrency bound, jitter, and that no install is partially applied. It does not measure real latency.
     - Staging stacks before Cloud rollout: measure the median against real artifact store and network conditions for the SC-003 number, and the R10 metrics for update lag and pin coverage.
   - Open point for the lead: the update check runs once per 24 hours with jitter (R9). A median under 10 minutes from approval to installed only holds if approval triggers an immediate check or push. This needs confirming before the staging measurement is designed.
   - Owner: feature lead and PM to sign off the method.

3. **Cloud date (pending PM confirmation).**
   - Status: pending PM confirmation. The spec Assumptions state "Cloud from 2026-05-18" as a planning input. The spec also notes that the PRD's Cloud date is earlier than the date the spec was written. The date is recorded as stated and has not been changed.
   - Owner: PM.
