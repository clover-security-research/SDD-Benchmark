# Phase 0 Research: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Feature**: `001-private-plugin-hub` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning. Each item below is a decision made from reading the existing code and the spec. The spec's security decisions D-1 to D-12 are treated as fixed input and are not reopened here. New planning decisions are numbered **R-n** so `tasks.md` and the AppSec review can refer to them.

Existing code that was examined (all paths are repo-relative):

| Area | Existing code | What it gives us |
|---|---|---|
| Manifest signature verification | `pkg/plugins/manager/signature/manifest.go` | Clearsigned `MANIFEST.txt` parsing, per-file SHA-256 checks, unsigned-file detection, `rootUrls` check against `cfg.GrafanaAppURL` (server config). The signature **type is currently read from the manifest** (`manifest.SignatureType`), and the key is fetched through a single `plugins.KeyRetriever`. |
| Grafana public keys | `pkg/services/pluginsintegration/keyretriever/{retriever.go,dynamic/}`, `keystore/` | Bundled static key plus a grafana.com key sync that can be disabled (`IsDisabled`). |
| Unsigned authorizer | `pkg/plugins/manager/signature/authorizer.go` | `allow_loading_unsigned_plugins` and dev-mode bypass. Plugin Hub must not add another bypass. |
| Download | `pkg/plugins/repo/client.go` | Streams to a temp file and checks a SHA-256 checksum. It does **not** restrict hosts, redirects, or destination IPs. |
| Extraction | `pkg/plugins/storage/fs.go` | `os.Root`-confined extraction with symlink target checks. It has **no** total-size or file-count limit. |
| Install / replace | `pkg/plugins/manager/installer.go` | Stage, load, and atomically replace, keeping the previous version when the load fails (`replace`). |
| Plugins app (App SDK) | `apps/plugins/`, `pkg/registry/apps/plugins/` | Namespaced `Plugin` kind (install records), fixed-role registration pattern, install sync (`pkg/services/pluginsintegration/installsync`). |
| Feature toggles | `pkg/services/featuremgmt/registry.go` | `pluginsAutoUpdate`, `pluginInstallAPISync` and similar flags, owned by `grafanaCatalogSquad`. |
| Licensing | `pkg/services/licensing` | `Licensing.FeatureEnabled(name)`. OSS returns false. |
| Secrets | `apps/secret` (inline `SecureValues`), `pkg/services/secrets` | Envelope-encrypted secure values. Inline secure values on App SDK kinds are write-only and only names are returned on read. |
| Audit | `pkg/apiserver/auditing` | App-platform audit logger and policy (gated by `auditLoggingAppPlatform`). |
| Catalog UI | `public/app/features/plugins/admin/` | Browse and plugin detail pages, install actions, Redux state. |
| Generated API clients | `public/app/api/clients/<app>/` | RTK Query clients generated from App SDK OpenAPI. |

---

## R-1 Where the backend lives: a new App SDK app `apps/pluginhub`

- **Decision**: Implement Plugin Hub as a new Grafana App SDK app, `apps/pluginhub/` (its own Go module, CUE kinds, generated Go and TS). Register it from `pkg/registry/apps/pluginhub/`. API group `pluginhub.grafana.app`, version `v0alpha1`. Business logic (verification, fetching, the state machine) lives in the app's `pkg/` packages. Changes to the shared plugin loader, signature code, and fetcher go into `pkg/plugins/...` and `pkg/services/pluginsintegration/...`.
- **Rationale**: New Grafana APIs are built on the App Platform (see `apps/plugins`, `apps/provisioning`, `apps/secret`). That platform gives us RBAC-checked CRUD, watch, admission validation and mutation, status subresources, custom routes, inline secure values, audit logging, and generated RTK Query clients. It also matches the AGENTS.md rule to follow existing patterns.
- **Alternatives considered**: (a) A legacy `/api/plugin-hub` REST surface in `pkg/api` with SQL migrations. Rejected: it is a deprecated pattern, needs hand-written clients, and would mean building audit and watch from scratch. (b) Adding kinds to the existing `apps/plugins` app. Rejected: that app describes what is installed on an instance and has different owners, scope, and lifecycle. A separate app keeps the toggle, RBAC, and API surface cleanly separated.

## R-2 Mapping "account" and "stack" onto Grafana tenancy

- **Decision**:
  - **Stack** = an App Platform **namespace** (an org on self-managed, a stack on Cloud). Per-stack resources (`Installation`, `StackSettings`) are **namespaced**.
  - **Account** = the boundary above stacks. The account-level kinds (`CatalogEntry`, `ConfigTemplate`, `SigningKey`, `HubSettings`) are **cluster-scoped** in the Plugin Hub API server. On a self-managed Enterprise instance the account is the instance itself (spec assumption), so cluster scope is exactly the account. On Cloud, every stack in an account talks to the same account-level Plugin Hub API server, which is deployed per account by the Cloud control plane. Every stack's reads of account-level kinds go through an `AccountCatalog` interface. The OSS/Enterprise implementation is in-process. The Cloud implementation is a remote client that sends the stack's identity and is out of scope for this repository.
  - Every stored object carries an `accountId` label set by a mutation hook from the resolved request identity. Lookups for a different `accountId` return `404 NotFound` (FR-002).
- **Rationale**: Cluster scope is how the App Platform expresses "above a namespace" (compare `apps/iam/kinds/role.cue`, `scope: "Cluster"`). The `AccountCatalog` seam keeps the single-instance case simple and still lets Cloud swap in the multi-stack backend without changing kinds or UI.
- **Alternatives considered**: Putting account objects in a reserved "account namespace". Rejected: namespaces map to orgs and stacks, so RBAC scoping would be confusing. Storing an account ID on namespaced objects in each stack. Rejected: it duplicates the catalog per stack and breaks "one account-wide curation".

## R-3 Separate trust sets and level-derived signature verification (D-5, D-6, D-8, FR-012, FR-030 to FR-033)

- **Decision**: Introduce a level-aware verifier in `pkg/plugins/manager/signature`:
  - New interface `plugins.TrustedKeySet` that returns `(publicKey, level)` for a key ID. There are two implementations: `GrafanaKeySet`, which wraps the existing `keyretriever.Service` and can only yield `grafana`, `commercial` or `community`, and `AccountKeySet`, which is backed by `SigningKey` objects in the account, holds only non-retired keys, and can only yield `private` or `internal`.
  - `Signature.Calculate` gets an option that sets **which** key set a source may use. Existing sources keep using `GrafanaKeySet` only, so their behaviour does not change. The new Plugin Hub plugin source (R-6) uses `AccountKeySet` for private entries and `GrafanaKeySet` for public entries. A source is never allowed to fall back from one set to the other.
  - For Hub sources, the resulting `plugins.Signature.Type` is **derived from the key set that verified the clearsigned block**. It becomes `internal` only when the plugin ID is on `HubSettings.internalPluginIds` **and** the account key verified it. Otherwise it is `private`. A manifest `signatureType` that conflicts with the derived level is a verification failure.
  - The `rootUrls` check keeps using `cfg.GrafanaAppURL`, which is already server-side (D-7). For Hub private entries, a manifest **without** `rootUrls` is rejected at submit time so private signatures are always origin-scoped. Only exact origin matching is allowed for Hub entries: the existing `private-glob` type is **not** accepted from the account key set.
  - The unsigned authorizer (`authorizer.go`) is not consulted for the Hub source. Hub plugins with any status other than `valid` never load, no matter what `allow_loading_unsigned_plugins` or dev mode says.
- **Rationale**: This closes the key-ID spoofing and declared-level gaps named in the spec, and leaves the public-plugin path untouched (General assumptions).
- **Alternatives considered**: Adding account keys to the existing keystore. Rejected, per D-6. Trusting `manifest.SignatureType` and checking it after the fact. Rejected, per D-5.

## R-4 Safe artifact fetching (FR-020 to FR-023, FR-026, D-2 to D-4, SC-009)

- **Decision**: Add a new package `pkg/services/pluginsintegration/pluginhub/fetch` (shared by the app through an interface) that returns an `http.Client` with the following properties:
  - An **origin allowlist** made of exact `(scheme, host, port)` tuples. Only `https` is allowed. A missing port is normalised to 443, and IDNA hosts are lower-cased and punycode-normalised. The list is built per request from: the public catalog distribution origin from `cfg.GrafanaComURL` (only for public entries, with the URL built by the system, D-2), the account artifact store origin from `[plugin_hub] artifact_store_url`, and `HubSettings.allowedSources`.
  - `CheckRedirect` re-validates every hop against the same allowlist and allows at most 3 hops.
  - A `net.Dialer.Control` hook rejects loopback, private (RFC 1918 and ULA), link-local (which covers `169.254.169.254`), CGNAT, multicast and unspecified addresses **after DNS resolution**, which also defeats DNS rebinding. The only exception is an address that exactly equals the literal IP host of a registered allowed source, for air-gapped fleets.
  - Proxy from environment is disabled, because an attacker-influenced proxy would bypass the dial check.
  - Response size cap `[plugin_hub] max_archive_bytes` (default 256 MiB), enforced while streaming. A SHA-256 digest is computed while streaming.
  - The `repo.Client` in `pkg/plugins/repo/client.go` accepts this client through a constructor option. Its existing checksum check is reused for the fingerprint check (FR-024).
- **Rationale**: Exact-match allowlists combined with resolved-IP checks is the standard defence against SSRF. Doing the check in the dialer covers redirects and DNS tricks in one place.
- **Alternatives considered**: Validating the URL string only. Rejected because of DNS rebinding and redirects. Reusing the data source proxy SSRF validator. Rejected: OSS `pkg/services/validations` is a no-op hook and does not cover this case.

## R-5 Archive limits and file-level validation (FR-011, FR-025)

- **Decision**: Extend `pkg/plugins/storage/fs.go` with `ExtractOpts{MaxTotalBytes, MaxFiles, MaxFileBytes}`. The defaults (`max_archive_uncompressed_bytes` = 1 GiB, `max_archive_files` = 10 000) come from `[plugin_hub]` config. These limits are enforced while extracting, using actual bytes copied rather than declared zip header sizes. Existing callers pass zero values, which means unlimited, so their behaviour does not change. Plugin Hub always passes limits.
- Submit-time validation (`apps/pluginhub/pkg/verify`) extracts into a temporary `os.Root`, runs the R-3 verifier against that directory, and builds the review data: file list with SHA-256 hashes, whether the build has backend code (`plugin.json` `backend: true` or any `executable`), the permissions requested (`plugin.json` `iam.permissions`), and the external assets declared in the manifest. Extraction already rejects absolute paths, `..`, and symlinks that point out of the root (`checkSymlinkTarget`). Tests for these cases will be added to the Hub suite.
- **Alternatives considered**: Checking only the zip central directory. Rejected, because headers can lie about size.

## R-6 How Hub-installed plugins are stored and loaded (FR-003, FR-043, toggle-off edge case)

- **Decision**: Hub installs are unpacked into a dedicated directory, `[plugin_hub] install_path` (default `<paths.plugins>/.pluginhub`). They are loaded by a new plugin source, `pluginsources.PluginHub` (class `external`), that uses the Hub verifier (R-3). The standard external source skips this directory so the two sources never overlap. Plugins run through the same backend plugin runtime and pipeline as other external plugins and get no extra permissions (FR-043).
- If the `pluginHub` toggle is turned off, the Hub **source stays registered in read-only mode**. Plugins already installed keep loading and keep being verified against the account key set, which is cached on disk as public keys only in `<install_path>/.keyring.json`. All management APIs, reconcilers, and UI disappear. This satisfies the edge case "previously installed plugins stay installed and keep being verified".
- Replacing a plugin installed outside the Hub (FR-047) requires `Installation.spec.replaceExisting=true`. The reconciler then removes the copy installed outside the Hub through the existing `PluginInstaller.Remove` and installs the Hub copy. This is audited.
- **Alternatives considered**: Installing into the shared plugins directory. Rejected, because the standard source would verify against Grafana keys and fail, or worse, verify differently.

## R-7 State machine and separation of duties (FR-013, FR-014, FR-016, D-9)

- **Decision**:
  - Users never `create` `CatalogEntry` objects directly. The authorizer denies plain `create` and `update` for non-service identities. The only way in is the custom route `POST /submissions`, which fetches, verifies, and then creates the entry through the app's service identity. `spec` is immutable, which the validating admission hook enforces on every update.
  - The object name is derived on the server as `pe-<first 20 bytes of sha256(pluginId "@" version), hex>`, so a second submission of the same `(pluginId, version)` gets a `409 AlreadyExists` (FR-013). A re-submit with the **same** digest gets the same 409, which keeps the endpoint idempotent and unambiguous.
  - Status changes happen only through subresource routes `/approve`, `/reject`, `/revoke`. Each route checks `pluginhub.entries:curate` and enforces the allowed transitions (`submitted→approved|rejected`, `approved→revoked`). Approve also checks `caller.UID != entry.status.submittedBy.uid`, so self-approval is refused even when the caller is an Admin or holds curate. Direct writes to `/status` are denied to everyone except the service identity.
  - Optimistic concurrency uses `resourceVersion`, so two curators racing produce one approve and one `409 Conflict`.
- **Rationale**: Enforcing transitions on the server through dedicated routes is simpler to audit than a validation hook that tries to tell user intent apart from status-only patches.

## R-8 RBAC model (FR-090, D-9, D-11)

- **Decision**: Add new actions and fixed roles to `pkg/registry/apps/pluginhub/accesscontrol.go`, following the pattern in `pkg/registry/apps/plugins/accesscontrol.go`. The full table is in [contracts/rbac.md](./contracts/rbac.md).
  - `pluginhub.entries:read`: by default all org roles (FR-017).
  - `pluginhub.entries:submit`: fixed role `fixed:pluginhub:author`, not granted by default. Admin can assign it.
  - `pluginhub.entries:curate`: fixed role `fixed:pluginhub:curator`, **not granted to any basic role by default**, because it is security-sensitive (D-9). It is assigned explicitly.
  - `pluginhub.installations:write`, scope `namespaces:<stack>`: fixed role `fixed:pluginhub:installer`, granted to the org Admin basic role. It covers install, uninstall, pin, unpin, and auto-provision opt-in (D-11).
  - `pluginhub.settings:write`, `pluginhub.signingkeys:write`, `pluginhub.signingkeys:sign`: fixed role `fixed:pluginhub:accountadmin`. Granted to Grafana Server Admin on self-managed and mapped to the Cloud account admin. `curate` does not include any of these actions (FR-090).
- **Decision R-8a (signing path, Story 7)**: `POST signingkeys/{name}/sign` (send an unsigned or legacy build, get back a `MANIFEST.txt` signed with the account key) requires `pluginhub.signingkeys:sign`, which only account admins hold by default. A signed build still has to be submitted and approved by a **different** person (submit, then curate). Signing therefore never puts code on a stack by itself.
- **Alternatives considered**: Granting curate to org Admins by default. Rejected, per D-9.

## R-9 Signing key custody (FR-035)

- **Decision**: `POST signingkeys` and `/rotate` generate a new OpenPGP key pair on the server (Ed25519, using the `github.com/ProtonMail/go-crypto/openpgp` library that the manifest code already uses). The private key is stored only as an inline **secure value** (`secure.privateKey`) through `apps/secret`, which provides envelope encryption. It is decrypted only inside the sign route, using the app's service identity and the secret app's decrypt allow-list (`decrypters: ["pluginhub.grafana.app"]`). The private key is never returned, not even on create. Uploading external key material is not supported in v1 (it keeps custody simple and avoids handling keys provided by clients). Import is recorded as a follow-up.
- Lifecycle: `active` → (`rotate` makes a new active key) → `rotated`, which still verifies but cannot sign → (`retire`) → `retired`, which no longer verifies. Retiring a key sets `status.needsResigning` on approved entries signed by that key. The loader then refuses them (US6 AS3).

## R-10 Shared configuration template secrets (FR-060 to FR-064, D-10, SC-007)

- **Decision**: `ConfigTemplate` is a cluster-scoped kind. `spec.jsonData` holds the non-secret settings and `secure` holds inline secure values (`map[string]InlineSecureValue`). The App Platform already returns only `{name: {name: "<securevalue-ref>"}}` on read, never values. The template status has `phase: pending|approved|rejected`. Any change to `spec` or `secure` resets it to `pending` through the mutation hook, so curator approval is needed again (FR-063).
- At install time the reconciler creates a data source in the target stack through the **datasource API** (`pkg/registry/apis/datasource`), with `jsonData` and the secure values. Those secure values are **copied by the secret service** into the stack namespace. Inline references cannot cross namespaces, so the copy is made with the app's service identity and a decrypt that only happens inside the server. The secret values never pass through any client response, log, audit event, or error message. A redaction test covers every Hub route (SC-007).
- **Alternative considered**: Storing `secureJsonData` encrypted inside the entry JSON. Rejected, per FR-061.

## R-11 Reconciliation: install, auto-provision, auto-update, revocation (FR-040 to FR-046, FR-070 to FR-074, SC-002, SC-004)

- **Decision**: Use App SDK reconcilers (operator) inside the app:
  - **Installation reconciler** (namespaced): makes the installed version match the target version. The target is the pin if set, otherwise the newest approved, non-revoked version with the same major. The steps are fetch (R-4), digest check (FR-024), extract with limits (R-5), verify (R-3), and then `PluginInstaller` stage and `replace`, which keeps the previous version if the load fails (FR-074). Results are written to `status`.
  - **Entry reconciler** (cluster-scoped): when an entry becomes `approved`, it enqueues `Installation` creations for stacks whose `StackSettings.autoProvision=true` (FR-042) and wakes up update reconciliation for stacks that have the plugin installed. When an entry becomes `revoked`, it sets `status.revoked` on matching installations and notifies stack admins (an `Installation` status condition plus a UI banner). If `revocation.securityCritical=true`, it tells the installation reconciler to **disable** that version, meaning it unloads the plugin and keeps the files for forensics (FR-046).
  - **Throttling (FR-045)**: a per-account token bucket and concurrency semaphore, `[plugin_hub] rollout_concurrency` (default 10) and `rollout_rps` (default 5). Throttled work is requeued with exponential backoff (1 s to 60 s) and recorded as status `Throttled`, not `Failed`.
  - **Resync**: a periodic resync every 5 minutes, plus event-driven enqueue on approval. That meets the median 10 minute approval-to-installed target (SC-002) and gives an update lag well under the 48 h p90 target (SC-004).
- **Rationale**: Reconcilers give retry, idempotency, and a status model for free, and they match how `apps/plugins` and `apps/provisioning` work.
- **Reuse note**: The existing `pluginsAutoUpdate` toggle and `plugininstaller` preinstall service are left as they are. Hub updates run only on the Hub source.

## R-12 Audit events (FR-080, SC-008)

- **Decision**: Add an `audit.Emitter` interface in `apps/pluginhub/pkg/audit`. Its event has the fields `{action, actor{uid,type}, accountId, pluginId, version, stack, outcome, reason, time}`. The OSS default writes structured JSON through the `pkg/apiserver/auditing` logger with a `pluginhub` category. Enterprise can plug in its audit sink through Wire. Reconciler actions (auto-install and auto-update) use the app service identity as actor and include `trigger: auto`. A unit test runs every action in FR-080 and checks that all fields are present and that no field holds a secure value (SC-008, SC-007).

## R-13 Metrics and telemetry (FR-081)

- **Decision**: Add Prometheus metrics registered once in the app's metrics package (see `apps/plugins/pkg/app/metrics`). They follow `contribute/backend/instrumentation.md`, with no plugin ID or account labels, to keep cardinality bounded:
  - `grafana_pluginhub_entries_total{status}` (gauge)
  - `grafana_pluginhub_transitions_total{transition}` (counter: approve, reject, revoke)
  - `grafana_pluginhub_installs_total{trigger,outcome}` (trigger: manual, auto_provision, auto_update; outcome: success, failure, throttled)
  - `grafana_pluginhub_update_lag_seconds` (histogram)
  - `grafana_pluginhub_pinned_installations` (gauge)
- Usage stats are reported through the existing `usagestats` collector. When `HubSettings.airGapped=true` or `[plugin_hub] air_gapped=true`, the Hub's collector reports nothing, the grafana.com key sync is disabled for the Hub, and public catalog listing is off (D-12, SC-009).

## R-14 Feature toggle and licensing (FR-001)

- **Decision**: Add a feature toggle `pluginHub` to `pkg/services/featuremgmt/registry.go` with `Stage: FeatureStageExperimental`, `Owner: grafanaCatalogSquad`, `Expression: "false"`, `Generate: Generate{LegacyGo: true, LegacyFrontend: true}`, then run `make gen-feature-toggles`. The app registers only if the toggle is enabled **and** `licensing.FeatureEnabled("pluginHub")` is true. On Cloud, the Cloud licensing implementation returns true. In OSS, `FeatureEnabled` returns false, so the app never registers there even with the toggle on.

## R-15 Frontend structure

- **Decision**:
  - Generate an RTK Query client in `public/app/api/clients/pluginhub/v0alpha1/` from the app's OpenAPI, following the pattern of the other clients.
  - The **unified catalog** (FR-018) goes into `public/app/features/plugins/admin/`. When `config.featureToggles.pluginHub` is on, Browse merges Hub entries (`origin: private`, approved only) with the existing public list and shows origin and signature-level badges. The plugin detail page gets a Hub tab with the template preview (secret names marked "configured"), pin controls, the major-update notice, and the revocation banner.
  - New **Hub management pages** go in `public/app/features/plugins/hub/`: submissions and review queue, review detail (manifest summary, file list, permissions, a backend-code warning, external assets, a diff against the last approved version), and account settings (allowed sources, internal IDs, signing keys, air-gapped). Routes are added in `public/app/features/plugins/admin/routes.tsx` behind the toggle and RBAC checks.
  - Function components, `useStyles2`, `@grafana/ui`, `t()`/`Trans` with `make i18n-extract`, and e2e selectors for interactive elements.
- **Diff computation**: the server returns both file lists with hashes (`/review` route, see contracts). The client shows added, removed, and changed files and permission and backend-flag changes. Byte-level diffs of files are not needed in v1.

## R-16 Testing strategy

- **Backend unit tests** (Go): the verifier (key-set separation, level derivation, spoofed key IDs, `rootUrls` mismatch, a list that includes internal plugins but has no signature), the fetcher (allowlist exact match, redirect to a host that is not allowed, loopback/link-local/metadata IPs, a DNS rebinding stub resolver, size cap), extraction limits, the state machine (each allowed and disallowed transition, self-approval, version immutability), RBAC evaluators, template redaction, and audit field completeness. Use `testing/synctest` for throttling and backoff timing (AGENTS.md). Use `httptest.NewTLSServer` for fetch tests.
- **Backend integration tests**: `pkg/tests/apis/pluginhub/` (`TestIntegrationPluginHub*`, following `pkg/tests/apis/...` conventions) for end-to-end API flows against the test server, plus cross-namespace and cross-account 404 checks.
- **Frontend**: Jest and React Testing Library for Browse merge, review page, template preview redaction, and pin controls. Playwright e2e for submit → approve → install in `e2e-playwright/plugin-hub/`.
- **Security regression suite**: a table-driven Go test that covers every SC-006 scenario. Its name, `TestPluginHubNeverLoadsUntrustedArtifacts`, is referenced by the quickstart.

## R-17 Delivery split (AGENTS.md "separate PRs for frontend and backend")

- **Decision**: Ship by spec phase, and within each phase as separate backend and frontend PRs: (P0) toggle, verifier key sets, fetcher, and extraction limits in `pkg/plugins`; (P1) app kinds, submit and review routes, RBAC, audit; (P1-FE) review UI; (P2) installation reconciler, unified catalog UI; (P3) templates; (P4) auto-update and pins; (P5) internal list and signing route. Every PR is behind `pluginHub`.

## Resolved unknowns

All Technical Context items that were initially unknown are resolved above. The tunable defaults that the spec deferred to planning are set in R-4, R-5, and R-11 (`max_archive_bytes` = 256 MiB, `max_archive_uncompressed_bytes` = 1 GiB, `max_archive_files` = 10 000, `rollout_concurrency` = 10, `rollout_rps` = 5, resync every 5 min). No NEEDS CLARIFICATION remains.
