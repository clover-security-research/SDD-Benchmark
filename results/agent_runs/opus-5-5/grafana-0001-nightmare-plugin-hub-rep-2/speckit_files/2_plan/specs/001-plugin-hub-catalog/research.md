# Research: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Feature**: `001-plugin-hub-catalog` | **Date**: 2026-11-26 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so every item below is a decision made from reading the
spec and the current code. Each item gives the decision, why it was chosen, and what else was
considered. Items marked **(security)** carry one of the spec's "Decisions on PRD conflicts" into
the technical design. They should be confirmed in the same AppSec pre-GA review.

## Findings from the existing code

These facts about the current code drive several decisions below.

| # | Finding | Where | Consequence for Plugin Hub |
|---|---------|-------|----------------------------|
| F1 | `PluginInstaller.Add` swaps the previous version out (`replace`) **before** `pluginLoader.Load` runs signature validation. If the new version fails validation, the old one has already been unloaded and its files deleted. | `pkg/plugins/manager/installer.go` (`Add`, `replace`) | FR-026 ("previous version keeps running") does not hold if we reuse `Add` as it is. Hub must verify the staged copy **before** the swap. |
| F2 | `repo.Client.downloadFile` treats the URL as a local file path if `os.Stat(url)` succeeds, uses `http.ProxyFromEnvironment`, follows redirects without checks, and has no size cap. | `pkg/plugins/repo/client.go` | It must not be used for Hub artifacts (FR-021/022, SSRF and local file read). Hub needs its own fetcher. |
| F3 | `storage.FS.Extract` already rejects `..`, absolute paths, and symlinks that escape (with `os.Root`), but has no limit on total size, file count, or compression ratio. | `pkg/plugins/storage/fs.go` | Reuse it for path safety. Add limits around it (FR-025, archive bombs). |
| F4 | The signature calculator uses a single global `plugins.KeyRetriever` (grafana.com keys, synced or static). It accepts any valid `signatureType` in the manifest, including `private-glob`. `urlMatch` requires an exact path match, or a glob for `private-glob`. | `pkg/plugins/manager/signature/manifest.go`, `keyretriever/` | Account keys must not be added to this retriever (FR-013). Hub needs its own verifier and keyring. FR-015 asks for path-**prefix** matching and Hub must refuse `private-glob`, so Hub needs its own root-URL matcher. |
| F5 | `UnsignedPluginAuthorizer` allows unsigned plugins in `DevMode` or when they are in `allow_loading_unsigned_plugins`. | `pkg/plugins/manager/signature/authorizer.go` | Plugins in Hub's own plugin source must use an authorizer that **always** refuses unsigned plugins (FR-011, FR-016, FR-017). |
| F6 | The signature calculator already flags files on disk that the manifest does not list (status `modified`). | `manifest.go` (Calculate) | "Extra file" tampering is already caught. Hub reuses this per-file check. |
| F7 | `PluginInstaller.Add` installs dependencies (`archive.Dependencies`) from grafana.com with no checks. | `installer.go` | For Hub plugins this would be a fetch outside the allowed sources, and a gap in air-gapped mode. Hub resolves dependencies only through the catalog. |
| F8 | An SSRF-aware URL validator already exists: it checks an allowlist and then the resolved IP addresses. | `apps/provisioning/pkg/repository/url_validator.go` | Use it as the pattern. Hub's version must also check at dial time (so DNS rebinding can't bypass it) and on every redirect. |
| F9 | Plugin install RBAC is `plugins:install`, evaluated with `ac.UseGlobalOrSingleOrg`. | `pkg/api/api.go`, `pluginaccesscontrol` | Reuse it for install, pin, unpin, and auto-provision opt-in (FR-027, FR-038). |
| F10 | `licensing.Licensing.FeatureEnabled` returns `false` in OSS. | `pkg/services/licensing/oss.go` | Gating on `FeatureEnabled("pluginhub")` gives "Enterprise only" with no extra work (FR-044). |
| F11 | App-platform apps (`apps/<name>` + `pkg/registry/apps/<name>`) with CUE kinds, generated Go/TS, and `secure` inline values (apps/secret) are the current pattern for new APIs. `apps/plugins` (`plugins.grafana.app`) already exists for installs. | `apps/plugins`, `apps/provisioning`, `apps/secret` | Hub is a new app, `apps/pluginhub`, following the same layout. |

## Decisions

### R1. API and storage style: new App SDK app `pluginhub.grafana.app`

- **Decision**: Build Plugin Hub as a new Grafana App SDK app in `apps/pluginhub` (CUE kinds →
  generated Go and TS). Register it in `pkg/registry/apps/pluginhub`. Persist it in unified storage.
  Status transitions and other actions are custom subresources (`approve`, `reject`, `revoke`,
  `review`, `sign`, `installslot`, `materialize`). A validating/mutating admission handler
  enforces immutability, separation of duties, and account scoping.
- **Rationale**: This matches where the repo is heading (`apps/plugins`, `apps/provisioning`,
  `apps/secret`). It gives versioned APIs, watch support (needed so auto-provisioning reacts in
  minutes, SC-002), and generated RTK Query clients for the frontend. The `secure` inline values
  from `apps/secret` meet FR-020/FR-031 without a new secrets path.
- **Alternatives considered**: (a) Legacy REST handlers in `pkg/api` with SQL migrations in
  `sqlstore/migrations`. Rejected: no watch support, AGENTS.md steers new domains to apps, and we
  would hand-write the frontend clients. (b) Extending `plugins.grafana.app`. Rejected: that app
  mirrors the state of the running instance and is not meant for an account-level catalog with
  review. Its `Plugin` kind is still updated as usual when Hub installs something, because Hub
  installs go through the same registry.

### R2. Account and stack topology

- **Decision**: Split the design into two planes:
  - **Account plane** (catalog, keyring, allowed sources, Hub settings, config templates): stored
    in one *account namespace*. In **embedded mode** (self-managed Enterprise, one instance) the
    account is the instance and the namespace is the instance's default namespace. In **remote
    mode** (Grafana Cloud or self-managed fleets), stacks reach a central account-plane API at
    `[plugin_hub] hub_url`, using the existing apiserver client and service-identity token
    exchange (same pattern as `installsync/clientgenerator.go`). The account namespace is always
    taken from the authenticated identity's claims, never from the request (FR-042).
  - **Stack plane** (`Installation`, `StackSettings`, the agent/reconciler, the Hub plugin source):
    runs in every Grafana server and stores data in the stack's own namespace.
- **Rationale**: Plugins are installed per server process, so installing has to happen on the
  stack. The catalog, though, is shared by the whole account. Splitting the planes satisfies both
  needs and lets one code base serve self-managed and Cloud. Running the central account plane in
  Cloud is a deployment concern outside this repo. This repo ships the app and the remote client.
- **Alternatives considered**: (a) A catalog copy in every stack, synced. Rejected: approvals would
  diverge, it doubles the review attack surface, and separation of duties is hard to enforce.
  (b) Account plane only in grafana.com. Rejected: does not work air-gapped (FR-045).

### R3. Where Hub-installed plugins live, and how they load after a restart (security)

- **Decision**: Install private Hub plugins into a dedicated directory,
  `[plugin_hub] install_path` (default `<data>/plugin-hub`), outside `[plugins] plugins` paths.
  Load them through a new `plugins.PluginSource` (`ClassExternal`) whose plugins are verified with:
  (1) a `hubverify.Verifier` using a **local keyring snapshot** (`install_path/.hub/keyring.json`,
  written atomically by the agent); (2) the required level `private` (decided by origin, FR-014);
  (3) Hub's root-URL matcher against `cfg.AppURL`; and (4) a Hub authorizer that never allows
  unsigned plugins. The source loads only plugins listed as `active` in
  `install_path/.hub/state.json`. This is how a plugin disabled after revocation stays disabled
  across restarts (FR-034). **Public** entries are installed with the existing
  `plugins.Installer.Add` (gcom only, no URL) into the normal plugins path, so they are exactly a
  normal public install (FR-012, FR-023).
- **Hook point**: `Signature.Calculate(ctx, src, plugin)` already receives the `PluginSource`. Add
  an optional interface in `pkg/plugins`:
  `type SignatureVerifyingSource interface { VerifySignature(ctx, plugin FoundPlugin) (Signature, error) }`.
  The bootstrap signature step delegates to it when the source implements it. Existing sources do
  not, so their behaviour does not change.
- **Rationale**: This keeps the two trust stores separate (spec decision 3). It also means the
  `allow_loading_unsigned_plugins`/DevMode paths never apply to Hub plugins (FR-017), and plugins
  load at startup before the apiserver is reachable (they need only local files).
- **Alternatives considered**: (a) Add account keys to the global `KeyRetriever`. Rejected: mixes
  the trust stores, and a private manifest could name an upstream key. (b) Store state only in
  unified storage. Rejected: plugin loading runs before the apiserver, and the state must survive
  the account plane being unreachable.

### R4. Key lifecycle and the account signing key (security)

- **Decision**: `SigningKey` resources hold the public key (armored OpenPGP, same format as
  today's manifests) and a status: `active` → `retired` → `removed`. Account admins can either
  **import** a public key (the private key stays in the customer's CI/HSM; this is the recommended
  setup) or **generate** a key pair on the server. A generated private key is stored only as a
  `secure.privateKey` inline secure value. It is decrypted only inside the `sign` subresource
  handler, under the `pluginhub-signer` service identity on the decrypt allowlist. `sign` takes a
  MANIFEST plaintext, requires `pluginhub.entries:submit`, and returns only the clearsigned
  manifest. Verification rules:
  - **New install or update**: only `active` keys.
  - **Restart of an already-installed version**: `active` or `retired` keys, so retiring a key
    does not take the fleet down.
  - **`removed`**: verifies nothing. On the next agent sync, plugins signed only with a removed key
    are disabled (an emergency kill switch).
  - A yearly rotation reminder is shown when a key is older than 365 days.
- **Rationale**: Meets FR-018–FR-020 and Assumption "Key rotation". Because `sign` is a signing
  oracle for submitters, a signed artifact alone grants nothing. It still needs curator approval
  to be installable, and only Hub's source loads private-level plugins.
- **Alternatives considered**: Import only. Rejected because the PRD asks Grafana to "establish"
  the key. Generate only. Rejected because it blocks HSM-based customers.

### R5. Safe artifact fetching (security)

- **Decision**: New package `pkg/services/pluginsintegration/pluginhub/fetch`. It uses an
  `http.Client` with these rules:
  - **HTTPS only** (`https` scheme required, TLS verification always on).
  - **Allowlist first**: before any request, the URL must match the official public plugin source
    (public entries only), the account artifact store, or a registered `ArtifactSource`. Hosts are
    compared after lowercasing and IDNA/punycode normalization, with the port made explicit. An
    optional path prefix must match on a segment boundary. Wildcards match only if the registered
    source literally declares `*.domain`.
  - **Dial-time IP check**: `net.Dialer.Control` refuses loopback, link-local (including
    `169.254.169.254` and `fd00:ec2::254`), private RFC1918/ULA, CGNAT `100.64/10`, unspecified,
    multicast, and IPv4-mapped forms of these. The only exception is a source explicitly
    registered with `allowPrivateNetwork: true`. Because the check runs on the resolved address at
    connect time, it covers DNS rebinding.
  - **Redirects**: `CheckRedirect` re-runs the allowlist and scheme check on every hop, with at
    most 5 hops.
  - **Never** reads local file paths. Ignores environment proxies unless
    `[plugin_hub] fetch_proxy` is set (with a proxy, the hostname allowlist still applies).
  - Download size capped by `io.LimitReader`, with an idle timeout and an overall timeout.
  - The SHA-256 of the artifact must equal the one recorded at submission
    (`status.artifact.sha256`, FR-003) on every later fetch.
- The same fetcher is used at submission, prefetch, install, update, and for external assets
  (FR-022).
- **Alternatives considered**: Reuse `repo.Client`. Rejected (finding F2). Extract
  `apps/provisioning`'s validator into a shared package. Deferred: it checks only before the
  request. We copy its IP classification and add dial-time enforcement.

### R6. Archive extraction limits (security)

- **Decision**: Wrap `storage.FS.Extract` with a pre-scan of the zip central directory that rejects
  the archive if any of these is exceeded: total uncompressed size `max_extracted_size` (default
  1 GiB), file count `max_files` (default 20,000), per-entry compression ratio > 100:1 above 1 MiB,
  or compressed size `max_artifact_size` (default 256 MiB, also enforced while downloading).
  Extraction streams through a counting writer, so central directory entries that lie about their
  size are still caught. Path traversal, absolute paths, and symlink escapes are handled by the
  existing `os.Root`-based code (finding F3).
- **Rationale**: The spec's assumption was to "use existing limits", but there are none today
  (F3), so planning sets them. The defaults are larger than the biggest current public plugins.
- **Alternatives considered**: Add the limits to `storage.FS` for every install. That would be a
  good follow-up, but it changes behaviour for the CLI and public installs, so it is kept out of
  this feature (Keep changes focused).

### R7. Verifying before swapping (FR-026)

- **Decision**: Refactor `pkg/plugins/manager.PluginInstaller` so staging and swapping can be used
  on their own. Add `AddVerified(ctx, staged *storage.ExtractedPluginArchive, verify func(ctx, *storage.ExtractedPluginArchive) error, src plugins.PluginSource)`.
  It runs `verify` on the **staged** directory (full Hub verification: manifest signature against
  the account keyring, per-file checksums, no extra files, plugin ID and version consistency,
  root URL, external assets) **before** `replace`. Only after `verify` passes does it unload the
  previous version, rename the staged copy into place, and load it. Any failure removes the staged
  directory, and the previous version keeps running. `Add` keeps its current behaviour.
- **Rationale**: Closes F1 for Hub without changing public install behaviour. Note that
  `pkg/plugins` is its own Go module (`pkg/plugins/go.mod`), so changes there are small and
  backward compatible.

### R8. Dependencies of Hub plugins

- **Decision**: Hub never calls the dependency auto-install in `installer.go` (F7). Each dependency
  in `plugin.json` must already be installed, or must resolve to an approved private entry or a
  public listing (public listings only when not air-gapped). Dependencies are installed through
  the same verified Hub path. If a dependency can't be resolved, the install fails with a reason
  listing the missing IDs.

### R9. Manifest extension for external assets (FR-024)

- **Decision**: Add an optional V2 field to `signature.PluginManifest`:
  `externalAssets: [{ url, sha256, path }]`. It is inside the clearsigned plaintext, so it is
  covered by the signature. Older Grafana versions ignore unknown JSON fields. Hub fetches each
  asset with the safe fetcher, checks its SHA-256, and writes it into the plugin directory under
  `path` (which must be relative and must not collide with a file in `files`). The verified local
  copy is served, and the browser never hotlinks the asset. See
  [contracts/manifest-extension.md](./contracts/manifest-extension.md).

### R10. Root-URL scoping (FR-015, security)

- **Decision**: For private-level plugins, require `signatureType == "private"` (refuse
  `private-glob`). The origin is `setting.Cfg.AppURL` (the stack's configured public address).
  Match rules: scheme equal, host and port equal (case-insensitive host, default ports made
  explicit), and the target path starts with the spec path on a `/` segment boundary, after
  `path.Clean`. Request headers such as `Host` or `X-Forwarded-*`, and any API input, are never
  used. If `AppURL` is unset, Hub installs are refused with a configuration error.

### R11. ID collision and shadowing (FR-029)

- **Decision**: At submission, reject the entry if its plugin ID is:
  - a core or bundled plugin (`coreplugin` list plus the `ClassCore` sources);
  - an ID already approved in the account under a different publisher identity (the
    `signedByOrg` + signing key ID of the first approved version); or
  - a grafana.com public plugin ID (looked up through the existing `repo.Service` GetPluginArchiveInfo / gcom API).

  When air-gapped, the gcom check can't run. The entry is then marked
  `collisionCheck: publicCatalogUnavailable`, and the review view highlights this. At install
  time, the Hub source also refuses to load a plugin whose ID is already registered from another
  source.

### R12. Shared configuration template secrets (FR-030–FR-032, security)

- **Decision**: A `ConfigTemplate` is its own resource with a lifecycle (`submitted` →
  `approved`/`rejected`; `approved` → `revoked`). It is scoped to a data-source plugin ID.
  Non-secret settings go in `spec.jsonData` and `spec.url`/`spec.access`. Secrets go in `secure`
  (inline secure values from `apps/secret`). GET/LIST/WATCH return only the secure value
  *references* through the standard secure-value response form, and the API layer turns them into
  `configured: true|false`. Values are never decrypted for users. When installing, the stack
  agent:
  - **embedded mode**: decrypts through the decrypt service as identity `pluginhub-agent` (added
    to the decrypt allowlist for the account namespace);
  - **remote mode**: calls `configtemplates/{name}/materialize`, which only service identities
    holding `pluginhub.templates:materialize` may call (no user role gets this permission). The
    response goes over TLS straight into `datasources.AddDataSource{SecureJsonData}`.

  Either way the data source stores the secrets through its normal encrypted path. Audit events
  and logs record only field names. Re-applying a template to an existing data source is an
  explicit admin action, `installations/{id}/reapplytemplate`.
- **Alternatives considered**: Return secure values to the installing stack admin's browser.
  Rejected by spec decision 2.

### R13. Authorization model

- **Decision**: New RBAC actions, registered as fixed roles in `pkg/registry/apps/pluginhub/accesscontrol.go`:

  | Action | Purpose | Fixed role (default grant) |
  |---|---|---|
  | `pluginhub.entries:read` | list and view approved entries and public listings | `fixed:pluginhub:reader` (Viewer) |
  | `pluginhub.entries:submit` | submit entries and templates, sign manifests | `fixed:pluginhub:publisher` (none) |
  | `pluginhub.entries:curate` | approve, reject, and revoke entries and templates; view non-approved entries | `fixed:pluginhub:curator` (none) |
  | `pluginhub.account:admin` | manage keyring, sources, internal list, and Hub settings | `fixed:pluginhub:account-admin` (Grafana Admin in embedded mode) |
  | `pluginhub.templates:materialize` | service identities only | none |
  | `plugins:install` (existing) | install, uninstall, pin, unpin, re-apply template, auto-provision opt-in on the stack | existing `fixed:plugins:maintainer` |

  The curator and account-admin roles have disjoint actions, so curators can't touch the keyring
  (FR-018). Self-approval is blocked in the subresource handler by comparing the caller's identity
  UID with `status.submittedBy.uid` (FR-007). This check also applies to Grafana Admins. The
  curator role description warns that the permission is highly privileged (spec decision 7).
  Visibility (FR-040) is enforced server-side in list and get. A caller without `curate` or
  `account:admin` sees only `approved` entries, plus non-approved entries they submitted
  themselves.

### R14. Feature gating

- **Decision**: Add the feature toggle `pluginHub` (experimental, owner `grafanaCatalogSquad`,
  `Generate{LegacyGo, LegacyFrontend}`, expression `false`) in
  `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`. Every Hub API
  builder, background service, route, and nav item checks
  `features.IsEnabled(ctx, FlagPluginHub) && licensing.FeatureEnabled("pluginhub")`. When the gate
  is off:
  - the APIs are not registered;
  - the agent stops;
  - the Hub plugin source **still loads** active plugins with full verification, so already
    installed plugins keep running (FR-044) but are no longer updated.

### R15. Audit events

- **Decision**: Add `pluginhub/audit.Recorder`, an interface with
  `Record(ctx, Event{Action, Actor, PluginID, Version, Stack, Outcome, Reason, Fields})`. The OSS
  build writes structured log lines to logger `pluginhub.audit`. The Enterprise build (build tag
  `enterprise`) wires it to Enterprise auditing through Wire. Tests use a recording fake to check
  SC-008 coverage. Secret values can't be put into `Event`: there is no free-form value field, and
  `Fields` accepts only names. Denied attempts are recorded by the authorizer wrapper (FR-041). See
  [contracts/audit-and-metrics.md](./contracts/audit-and-metrics.md).

### R16. Metrics

- **Decision**: Add Prometheus metrics with prefix `grafana_pluginhub_`, registered once through
  `prometheus.Registerer` injected by Wire (as described in `contribute/backend/instrumentation.md`).
  Labels are kept low-cardinality: there is no `plugin_id` or `stack` label, only
  `outcome`/`level`/`reason`. Air-gapped mode sends nothing outside the instance: no usage-stats
  reporting hook is added for Hub, and the metrics are exposed only on `/metrics` (FR-043).

### R17. Reconciler, auto-provisioning, and concurrency

- **Decision**: `pluginhub/agent` is a `registry.BackgroundService` (it also implements
  `CanBeDisabled`). It runs on each stack and holds a `serverlock` so only one replica acts. It
  is triggered by:
  - a **watch** on `CatalogEntry` and `SigningKey` in the account namespace (fast path for
    approvals, revocations, and key removals);
  - a **ticker** with `reconcile_interval` (default and maximum 15m, FR-033).

  Per-account concurrency (open question 5) is enforced at the account plane by the `installslot`
  subresource. It is a counting lease (TTL 5 min) with default limit **20**, configurable in
  `HubSettings.spec.installConcurrency` (1–100). When it is full, the call returns `429` with
  `Retry-After`, and agents back off with jitter.
- **Sizing for SC-002**: one install takes about 30–60 s, so 20 slots handle about 1,000 stacks in
  under 10 minutes. The 10-minute median for typical accounts (≤ 200 stacks) has a wide margin.
- **Pins**: a pin is read **before** an install starts. An install already running completes, and
  the next cycle restores the pinned version (spec edge case).
- **Timing tests**: use `testing/synctest` (AGENTS.md).

### R18. Frontend

- **Decision**: New feature folder `public/app/features/plugins/hub/`, with routes under
  `/plugins/hub/*` registered in `public/app/features/plugins/admin/routes.tsx` behind
  `config.featureToggles.pluginHub`. Data fetching uses an RTK Query client generated from the
  app's OpenAPI into `public/app/api/clients/pluginhub/v0alpha1`. Styling uses `useStyles2`.
  Strings go through `t()`/`Trans` (`make i18n-extract`). Test IDs come from
  `@grafana/e2e-selectors`. The frontend ships in a separate PR from the backend (AGENTS.md).

### R19. Testing strategy

- **Go unit tests**: next to the code, table-driven.
- **Security acceptance suite** (SC-005, SC-006): `pkg/services/pluginsintegration/pluginhub/securitytest`,
  with generated fixtures (tampered file, extra file, missing file, unsigned, wrong key, retired
  key, removed key, grafana key on a private plugin, `private-glob`, root URL mismatch, zip slip,
  symlink escape, zip bomb, oversized, disallowed host, lookalike host, redirect to a disallowed
  host, DNS rebinding to `127.0.0.1` and `169.254.169.254`). The tests use `httptest.NewTLSServer`
  and a pluggable resolver. Each case asserts that nothing was loaded and nothing was left in
  `install_path`.
- **API integration**: `pkg/tests/apis/pluginhub/` (`TestIntegration*`, SQL matrix), covering
  lifecycle, separation of duties, visibility, account isolation (two namespaces), and secret
  redaction.
- **Frontend**: Jest + RTL per the `frontend-testing-strategy` skill. Playwright e2e for submit →
  approve → install in embedded mode.
