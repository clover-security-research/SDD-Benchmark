# Phase 0 Research: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Feature**: `001-plugin-hub-catalog` | **Date**: 2026-11-29 | **Plan**: [plan.md](./plan.md)

No one was available to answer questions, so every open point below was decided by the planner. Each decision follows the code already in this repository and the security resolutions in the spec. The spec is authoritative wherever it differs from the PRD.

## Survey of existing code this feature reuses

| Concern | Existing code | Observation |
|---|---|---|
| Manifest parsing and signature verification | `pkg/plugins/manager/signature/manifest.go` (`Signature.Calculate`, `Verify`, `urlMatch`) | It checks the PGP clearsign signature, the per-file SHA-256 values, unlisted files, and root URLs. It uses one `plugins.KeyRetriever` for **every** signature type, and it **skips the root URL check when `rootUrls` is empty**. |
| Public key source | `pkg/services/pluginsintegration/keyretriever` (dynamic keys from grafana.com, or `statickey`) | This is Grafana's public trust root. It is global to the instance. |
| Signature levels | `pkg/plugins/models.go` `SignatureType` (`grafana`, `commercial`, `community`, `private`, `private-glob`) | `private` already exists. Today it means a private signature that Grafana issued and that verifies against Grafana keys. |
| Unsigned bypass | `pkg/plugins/manager/signature/authorizer.go` (`PluginsAllowUnsigned`) | This is the global ID allowlist that the spec forbids Hub from relying on. |
| Install and update | `pkg/plugins/manager/installer.go` (`PluginInstaller.Add`, `install`, `replace`) | It already stages an update in a `.staging` directory, keeps the previous version running, and swaps it in with `os.Rename`. It verifies **at load time, after the swap**, not before it. |
| Archive extraction | `pkg/plugins/storage/fs.go` | It already rejects absolute and `..` paths, but it **allows symlinks** whose targets stay inside the plugin directory. |
| Download client | `pkg/plugins/repo/client.go` | This is a plain `http.Client`. It has no host allowlist, follows redirects by default, and has no private-address guard. |
| Background updates | `pkg/services/updatemanager/plugins.go` (`pluginsAutoUpdate` toggle) | It uses the gcom version check and has no pinning concept. |
| Install state as API resources | `apps/plugins` (`Plugin` kind, `plugins.grafana.app`) and `pkg/services/pluginsintegration/installsync` | This is the pattern for per-stack install records in a namespace. |
| Access control | `pkg/services/pluginsintegration/pluginaccesscontrol` (`plugins:install` in `fixed:plugins:maintainer`, granted to Grafana Admin) | Install and pin reuse this permission. |
| Secrets | `pkg/registry/apis/secret` (secure values and decrypt), `common.InlineSecureValues` (used by `pkg/apis/datasource/v0alpha1`) | Secrets are write-only. Reads return references and names only. |
| Audit | `pkg/apiserver/auditing` (`Logger`, `Sinkable`, `FromContext`, no-op `DefaultLogger` in OSS) | This is a pluggable audit sink. Enterprise supplies real sinks. |
| Licensing | `pkg/services/licensing` (`FeatureEnabled`; OSS returns false) | This gates the feature to Enterprise and Cloud. |
| Feature toggles | `pkg/services/featuremgmt/registry.go` | Toggles are generated with `make gen-feature-toggles`. The owner for plugin catalog work is `grafanaCatalogSquad`. |
| Distributed locking | `pkg/infra/serverlock` | Used to elect the single replica that writes status. |
| Frontend catalog | `public/app/features/plugins/admin` (`Browse`, `PluginDetails`) | The unified catalog UI is built on these. |

## Decisions

### R1. Account and stack mapping (spec assumption "Account model")

- **Decision**:
  - An **account** is a Kubernetes-style namespace that holds the account-scoped Hub resources: entries, keys, allowed sources, and templates. The namespace is set by `[plugin_hub] account_namespace`.
    - Self-managed Enterprise default: the default org's namespace (`default`). The account is the whole installation.
    - Cloud: the deployment sets the account (tenant) namespace that all of its stacks share.
  - A **stack** is one Grafana instance, meaning one plugin directory. HA replicas behind the same `app_url` count as one stack. Per-stack resources (installations, pins, stack settings) live in the stack's own namespace, which is the namespace already used by `installsync` for `Plugin` resources.
- **Rationale**: Plugins are installed per instance on disk, not per org, so the stack has to be the instance. Namespaces are how Grafana's unified storage and App SDK already isolate tenants, which gives FR-038 for free. `installsync` already uses the stack namespace for install records.
- **Alternatives considered**:
  - Org = account. Rejected because plugins are shared across orgs within an instance.
  - A new cross-stack control-plane service. Rejected because it is outside this repo and duplicates unified storage.

### R2. Where the backend lives

- **Decision**: Create a new Grafana App SDK app, `apps/pluginhub`, with API group `pluginhub.grafana.app` and version `v0alpha1`. It has its own Go module, CUE kinds, and generated Go and TypeScript code. It is registered through `pkg/registry/apps` the same way as `apps/plugins`. Lifecycle actions are custom routes on the app.
  - Instance-local behavior lives in `pkg/services/pluginsintegration/pluginhub/`. That covers verification wiring, the strict installer, the reconciler, and the fetch guard.
  - The fetch guard is a small reusable package: `pkg/plugins/repo/fetchguard`.
- **Rationale**: This matches the direction of `apps/plugins`, `apps/provisioning` and the other `apps/` apps. It gives storage, watch, RBAC authorizers, OpenAPI and generated RTK Query clients through existing tooling. Plugin loading has to stay in `pkg/plugins` and `pkg/services/pluginsintegration` because it touches the loader, the pipeline and the installer.
- **Alternatives considered**: Legacy `pkg/api` REST handlers with SQL migrations. Rejected because new resources in this repo go through the App Platform. Legacy handlers also make namespace isolation and watch-driven reconciliation harder.

### R3. Separate trust roots (FR-017, FR-018, FR-019; spec resolution 3)

- **Decision**: Add a **trust root selector** to the signature calculator.
  - `Signature` gets a `KeyRetrieverFor(src plugins.PluginSource, sigType plugins.SignatureType) (plugins.KeyRetriever, error)` hook. The default implementation returns today's global retriever for every type, so behavior for non-Hub plugins does not change.
  - Hub-installed plugins load from a dedicated **Hub plugin source** (`plugins.ClassExternal`, own directory `[plugin_hub] install_path`, default `<data>/plugins-hub`). For that source:
    - `grafana`, `commercial` and `community` resolve only through the existing Grafana `keyretriever.Service`.
    - `private` resolves only through the **account keyring retriever**. That retriever reads `SigningKey` resources in the account namespace, accepts states `active` and `retired`, and treats `revoked` as not found.
    - `private-glob` is rejected for Hub entries in v1. That keeps root URL matching exact.
  - The account retriever is never wired into non-Hub sources.
  - Grafana-issued `private` signatures on plugins installed outside Hub keep verifying against Grafana keys, exactly as they do today.
  - Registering a key whose `keyId` matches a known Grafana key ID is rejected, to avoid ambiguity.
- **Rationale**: Calculate already receives the `PluginSource`, so the source is the natural place to decide which trust root applies. It is also stable across restarts, because install directory equals source equals trust root. The roots are never merged, which satisfies resolution 3.
- **Alternatives considered**:
  - Merging account keys into the dynamic key retriever, as the PRD proposes. Rejected because it breaks resolution 3.
  - A new `SignatureType` value such as `account`. Rejected because the spec keeps `private` as the level, and existing signing tooling understands `private`.

### R4. Root URL enforcement for private Hub plugins (FR-019, US3-AS4)

- **Decision**: For Hub source plugins at level `private`, an empty `rootUrls` makes the signature `invalid`. At least one root URL must exactly match the stack's `app_url`, using the existing `urlMatch` exact branch.
  - Submission validates that `rootUrls` is non-empty.
  - The plugin is still accepted when its root URLs cover only some of the account's stacks. In that case the plugin does not load on the stacks it does not cover, and the install status reports `failed: root URL mismatch`.
- **Rationale**: The existing code skips the check when `rootUrls` is empty. FR-019 requires a positive match.
- **Alternatives considered**: Keep the skip. Rejected because it violates FR-019.

### R5. No unsigned bypass for Hub (FR-020, FR-024; spec resolution 1)

- **Decision**: The Hub source ignores `PluginsAllowUnsigned` and `[plugins] allow_loading_unsigned_plugins`. The Hub validation step requires `SignatureStatusValid` regardless of authorizer output.
  - The "internal" label is a boolean on the catalog entry that only an account admin can set, through the trust write permission. It has no effect on loading or verification.
  - FR-024 is met by a new CLI subcommand, `grafana cli plugins sign`, in `pkg/cmd/grafana-cli/commands/sign_command.go`. It also needs a matching `grafana cli plugins keygen`. It produces a v2 `MANIFEST.txt` with `signatureType: private`, `keyId`, and `rootUrls`, signed with an OpenPGP private key that never leaves the author's machine. Hub stores **public keys only**.
- **Rationale**: Keeps the "signed and verified only" guarantee. Server-side signing would mean holding account private keys in Grafana, which would make any server compromise a signing-key compromise.
- **Alternatives considered**:
  - The PRD's `internal_plugin_ids` bypass. Rejected (spec resolution 1).
  - A server-side signing step at submission. Rejected because of private key custody.

### R6. Strict archive handling and verify-before-swap (FR-014, FR-015, FR-027)

- **Decision**: Add a `StrictExtract` option to `storage.FS` (`pkg/plugins/storage/fs.go`). It rejects **any** symlink entry, directory symlink, absolute path, rooted Windows path, or entry that resolves outside the plugin directory, and it caps the total uncompressed size (`[plugin_hub] max_archive_bytes`, default 512 MiB) to block zip bombs. The new Hub installer (`pluginhub/installer.go`) then does the following:
  1. Extract into a fresh staging directory: `.<id>.hub-staging-<random>` under the Hub install path.
  2. Run `Signature.Calculate` on the staged FS with the Hub trust selector. Require `Valid`, the expected plugin ID and version (a hard error, unlike the soft check in today's installer), and the expected signature level.
  3. Only then call the existing `replace()` swap logic (unload previous, rename staging into place) and load.
  4. On any failure, `os.RemoveAll(staging)`, leave the previous version untouched, and record the failure.
- **Rationale**: FR-027 requires verification before the new version replaces the running one. Today's installer verifies only at load, after the swap. FR-014 requires symlinks to be rejected, but today's extractor allows contained symlinks.
- **Alternatives considered**: Changing the default extractor to reject symlinks. Rejected because some public plugins may rely on contained symlinks, so the change is scoped to Hub.

### R7. Fetch guard and SSRF protection (FR-011, FR-012, FR-013; spec resolution 4)

- **Decision**: Create `pkg/plugins/repo/fetchguard`, which builds an `http.Client` per (account, level) with these properties:
  - **Host allowlist**:
    - Public level: only the host of `cfg.GrafanaComAPIURL` and the grafana.com download host (configured, never taken from entry data).
    - Private level: the account artifact store (served in-process, see R8) plus `AllowedSource` hosts. Matching is exact on scheme `https` and host, with an optional port and path prefix.
  - **`CheckRedirect`**: every hop is checked against the same allowlist. At most 5 hops.
  - **Dialer `Control` hook**: refuses loopback, link-local (including `169.254.169.254`), RFC 1918, RFC 4193 ULA, CGNAT and unspecified addresses after DNS resolution. This defeats DNS rebinding because the check runs on the IP that is actually dialed. An exception applies only when the `AllowedSource` entry has `allowPrivateNetwork: true`, which only an account admin can set (FR-012).
  - **No proxy-environment bypass**: if a proxy is configured, the allowlist is evaluated on the request URL, and the proxy itself must be an allowed source.
  - Public entry download URLs are **built by the server** from plugin ID and version through the existing `repo.Service` (FR-009). They are never read from stored entry fields.
- **Rationale**: There is no shared SSRF guard in the repo today (searching for `IsLoopback` finds only NATS and auth code). A per-level client makes it structurally impossible to fetch a private archive through the public allowlist, or the reverse.
- **Alternatives considered**: Validating only the initial URL. Rejected because it allows redirect and DNS rebinding bypasses.

### R8. Artifact storage and immutability (FR-004)

- **Decision**:
  - **Upload submissions** store the archive through unified storage **resource blob support** (`pkg/storage/unified/resource` `PutResourceBlob`, backed by CDK buckets or SQL) and attach it to the `CatalogEntry`.
  - **Submit-by-URL** fetches the archive once through the fetch guard (private allowlist), verifies it, then copies it into the same blob store.
  - The entry records `spec.artifact.sha256` and size. Installs read through `GET …/catalogentries/{name}/artifact` and re-check the SHA-256 value.
  - After approval, an admission validator rejects any change to `spec.artifact`, `spec.manifest` or `spec.template`. A new version needs a new entry.
- **Rationale**: Copying into an account-owned store makes the artifact immutable even if the external host changes. Most installs then need no external network fetch at all, which shrinks SSRF exposure.
- **Alternatives considered**: Installing directly from the external URL every time. Rejected because the artifact is mutable upstream, there is a TOCTOU gap between approval and install, and every stack would make external fetches.

### R9. Lifecycle enforcement and separation of duties (FR-002, FR-005, FR-007, FR-037)

- **Decision**:
  - `status.phase` (`submitted`, `approved`, `rejected`, `revoked`) is written **only** by the custom routes `approve`, `reject` and `revoke`, through the status subresource with a service identity.
  - The validating admission hook enforces the transition table and rejects client writes to `status`.
  - `approve` compares the caller's identity UID with `spec.submittedBy.uid` and returns `403` if they match.
  - List and get for entries in phase `submitted` or `rejected` are filtered to the submitter and holders of the curate permission. This is done with a field selector plus a post-filter in the app's custom storage wrapper (the pattern used in `apps/plugins/pkg/app/storage_wrapper.go`).
- **Rationale**: Generic Kubernetes update semantics would otherwise let anyone with update rights change the phase.
- **Alternatives considered**: A separate `Approval` resource. Rejected because a single resource with a guarded status is simpler to keep consistent.

### R10. Permissions (FR-036, FR-037)

- **Decision**: Add new RBAC actions in `pkg/services/pluginsintegration/pluginaccesscontrol`, or in the app manifest `roles` block for App SDK authorizers:

  | Action | Fixed role | Default grant |
  |---|---|---|
  | `pluginhub.entries:read` | `fixed:pluginhub:reader` | Viewer |
  | `pluginhub.entries:submit` | `fixed:pluginhub:submitter` | none (delegated explicitly) |
  | `pluginhub.entries:curate` | `fixed:pluginhub:curator` | Grafana Admin (account admin) |
  | `pluginhub.trust:write` (keys, allowed sources, internal label) | `fixed:pluginhub:trust-admin` | Grafana Admin |
  | `plugins:install` (existing; install, uninstall, pin, unpin, stack opt-in) | existing `fixed:plugins:maintainer` | Grafana Admin |

  The curator role description states that approval authorizes server-side code execution. `trust:write` is never included in the curator role.
- **Rationale**: This keeps the existing install permission and adds separate submit, curate and trust permissions, as FR-036 requires. In self-managed Enterprise, "account admin" is the Grafana server admin, the only role that already manages installation-wide plugins.
- **Alternatives considered**: Folding curate into `plugins:write`. Rejected because curate must be its own permission.

### R11. Reconciler, pinning, revocation and auto-provisioning (FR-022, FR-025 to FR-030, SC-002, SC-004)

- **Decision**: `pluginhub/reconciler.go` runs on **every replica**, because each replica has its own plugin directory. It is a `registry.BackgroundService` that is disabled unless the toggle and license are both on.
  - **Triggers**:
    - an informer watch on `CatalogEntry` (account namespace) and on `Installation`, `Pin`, `StackSettings` and `SigningKey`
    - a periodic full resync, `[plugin_hub] reconcile_interval`, default `5m`, with ±20% jitter
  - **Desired version for each `Installation`**:
    - If pinned, the pinned version. If that version is revoked, it is unloaded and `status.pinBroken=true`.
    - Otherwise, the highest semver version that is approved, not revoked, and has the same major version as the installed version (computed with `pkg/plugins/repo/version.go`).
    - A major version change happens only when `spec.version` is changed explicitly.
  - **Each cycle also re-runs verification** on every loaded Hub plugin against the current keyring. Plugins that fail are unloaded, notified, and audited. This covers key revocation and an emptied keyring (FR-022).
  - **Status writes** (`Installation.status`) are done only by the replica holding the `serverlock` for `pluginhub-status-<stack>`. Every replica converges its local disk.
  - **Auto-provisioning**: on approval, a controller in the app creates an `Installation` in each stack namespace whose `StackSettings.autoProvision=true` is set. `applyTemplate` is true only if `autoProvisionTemplates=true` is also set.
  - **Concurrency**: a per-account limiter, `[plugin_hub] max_concurrent_installs`, default `10`, at the artifact endpoint. When the limit is reached it returns `429 Retry-After`. The reconciler backs off with jitter.
  - **Anti-flapping**: the desired version is always computed from a full snapshot of eligible versions, so two quick approvals converge on the highest one.
- **Rationale**: Watch-driven reconciliation plus a 5-minute resync meets SC-002 (under 10 minutes) and SC-004 (under 48 hours), and a default of 10 concurrent installs protects the artifact store during a fleet rollout. This replaces neither `updatemanager` nor `installsync`. Hub-managed plugin IDs are excluded from `updatemanager`'s auto-update so the two do not fight.
- **Alternatives considered**: A single cluster-wide installer. Rejected because the plugin directory is per replica.

### R12. Shared configuration templates and secrets (FR-031 to FR-035; spec resolution 2)

- **Decision**:
  - `CatalogEntry.spec.template` holds `type`, `access`, `url`, `jsonData` (non-secret) and `secure` (`common.InlineSecureValues`). Secret values are written through the secrets service when the entry is created.
  - **API reads return only the secure value names.** This is the existing `InlineSecureValues` behavior. A computed field `status.template.secureFields: {name: configured|notConfigured}` is also exposed.
  - **Install with `applyTemplate=true`**: the Hub controller runs as a service identity that is registered as an allowed decrypter for these secure values. It decrypts server-side, creates the data source in the target org through the datasources service (`secureJsonData` encrypted at rest), and drops the plaintext from memory. Plaintext never crosses an API boundary.
  - The review diff compares `jsonData` values, `url` and `access`, and only the **set of secure field names plus a "changed" flag**. The flag comes from the secure value's version. Secret values are never compared or shown.
  - Audit events and logs include only field names.
- **Rationale**: This satisfies FR-032 and SC-006 and reuses the platform secrets service and data source storage.
- **Alternatives considered**: Returning templates with the PRD's `secureJsonData`. Rejected (spec resolution 2).

### R13. Public catalog federation and air-gapped mode (FR-008, FR-009, FR-041)

- **Decision**:
  - The unified catalog list merges Hub `CatalogEntry` items (approved, plus own and curator-visible items) with the existing grafana.com listing already used by `public/app/features/plugins/admin` through `/api/gnet/plugins`. Every item carries `source: private|public` and `signatureLevel`.
  - **Public installs keep using the existing `plugins:install` and repo flow**, with the public fetch guard.
  - `[plugin_hub] air_gapped = true` does the following:
    - disables public listing, key sync (the dynamic key retriever falls back to static keys) and Hub usage telemetry
    - makes the frontend hide public entries
    - makes a test assert that no outbound request goes to `grafana.com` hosts
- **Rationale**: This reuses existing public catalog plumbing rather than re-hosting it, which the PRD lists as a non-goal.
- **Alternatives considered**: Mirroring public entries into `CatalogEntry`. Rejected because it re-hosts the public catalog.

### R14. Audit (FR-039)

- **Decision**: Define a `pluginhub.AuditEvent` that implements `auditing.Sinkable`.
  - Fields: `action`, `actor{uid,type}`, `account`, `stack`, `pluginId`, `version`, `outcome`, `reason`, `time`.
  - Events are emitted via `auditing.FromContext(ctx)` for request paths, and via `auditing.DefaultLogger` for reconciler paths.
  - Each event is also written to the `pluginhub` structured logger.
  - Secret values and archive contents are never fields of the event type.
- **Rationale**: This plugs into the existing audit pipeline. It is a no-op in OSS and gets real sinks in Enterprise.
- **Alternatives considered**: A new audit table. Rejected because it duplicates the pipeline.

### R15. Metrics (FR-042)

- **Decision**: Register metrics once in `pluginhub/metrics.go` with `prometheus.Registerer` injection, following `contribute/backend/instrumentation.md`:

  | Metric | Type | Labels |
  |---|---|---|
  | `grafana_pluginhub_entries_submitted_total` | counter | `level` |
  | `grafana_pluginhub_entry_decisions_total` | counter | `decision` = approved, rejected, revoked |
  | `grafana_pluginhub_installs_total` | counter | `trigger` = manual, auto, update; `outcome` = success, verification_failed, fetch_failed, error |
  | `grafana_pluginhub_update_lag_seconds` | histogram | approval to running |
  | `grafana_pluginhub_installations` | gauge | `pinned` = true, false |

  There is **no `plugin_id` label**, to keep cardinality bounded.
- **Rationale**: Covers the usage metrics FR-042 lists with bounded cardinality.
- **Alternatives considered**: Per-plugin labels. Rejected because of unbounded cardinality.

### R16. Feature gating (FR-040)

- **Decision**:
  - Add the `pluginHub` toggle to `registry.go`: `FeatureStageExperimental`, owner `grafanaCatalogSquad`, `Expression: "false"`, generate `LegacyGo` and `LegacyFrontend`.
  - The app installer and the background services check `features.IsEnabledGlobally(FlagPluginHub) && licensing.FeatureEnabled("pluginhub")`.
  - When the feature is disabled:
    - the API group is not registered, so its routes return `404`
    - the Hub plugin source is **still scanned** so that installed plugins keep running
    - verification falls back to fail-closed: account keys are cached in `<install_path>/.keyring.json` with the last-known active and retired keys. Revoked keys are never cached.
- **Rationale**: FR-040 requires installed plugins to keep working "under normal signature rules". Without the cached keyring, private plugins could not verify while Hub is disabled. A cache that holds only active and retired keys keeps revocation effective.
- **Alternatives considered**: Unloading all Hub plugins when the feature is disabled. Rejected because it violates FR-040.

### R17. Frontend

- **Decision**: Create `public/app/features/plugins/hub/`, with RTK Query clients generated from the app's OpenAPI into `public/app/api/clients/pluginhub/v0alpha1`.
  - **Pages**:
    - Catalog: extends `admin/pages/Browse.tsx` with source and level badges
    - Submit
    - Review queue
    - Review detail: manifest, files, backend notice, permissions, template with secrets masked, diff
    - Trust settings: keys and allowed sources
    - Per-plugin install dialog: template preview and confirm or decline, pin and unpin, "update available" and "pin broken" states
  - Styling uses Emotion `useStyles2`. Strings go through i18n `t()`, then `make i18n-extract`. Tests use React Testing Library and follow the `frontend-testing-strategy` skill. E2E selectors come from `@grafana/e2e-selectors`.
- **Rationale**: Follows the frontend patterns in AGENTS.md.
- **Alternatives considered**: An app plugin. Rejected because this is core functionality.

### R18. Delivery slicing

- **Decision**: Deliver in separate PRs, because AGENTS.md calls for separate frontend and backend PRs:
  1. Toggle and kinds/app skeleton
  2. Trust roots, strict extract and fetch guard (`pkg/plugins`)
  3. Lifecycle routes, audit and metrics
  4. Installer, reconciler and pins
  5. Templates
  6. CLI signing
  7. Frontend, as one or more PRs
- **Rationale**: Each PR stays focused and reviewable, and the security-critical pieces (PR 2) can get early AppSec review (spec: pre-GA AppSec review).

## Resolved unknowns summary

| Unknown | Resolution |
|---|---|
| Account and stack mapping | R1 |
| Default install concurrency | R11 (10 per account, configurable) |
| Storage for entries and artifacts | R2, R8 (App SDK and unified storage, blob support) |
| How "private" coexists with Grafana-issued private signatures | R3 (trust root chosen by plugin source) |
| Signing tooling for FR-024 | R5 (`grafana cli plugins sign` / `keygen`) |
| Reconciliation interval | R11 (watch plus 5-minute resync) |
| Behavior when the toggle is turned off | R16 |
