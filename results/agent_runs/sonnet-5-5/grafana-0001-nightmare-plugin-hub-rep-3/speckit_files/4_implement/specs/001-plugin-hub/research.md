# Phase 0 Research: Plugin Hub

All unknowns from the Technical Context are resolved below. No `NEEDS CLARIFICATION` remain.

## R1 — Where does the feature live?
- **Decision**: New Go service `pkg/services/pluginhub/`, wired via Wire, with HTTP routes under `/api/plugin-hub`.
- **Rationale**: Existing plugin installer (`pluginsintegration/plugininstaller`), access control and sqlstore are legacy-service patterns; AGENTS.md says to follow surrounding patterns and keep business logic out of handlers.
- **Alternatives**: `apps/plugins` App SDK resource (rejected: adds app-platform storage/auth complexity not required by spec); standalone microservice (rejected: spec is in-app, air-gap friendly).

## R2 — Signature levels and trust roots (FR-011–FR-014)
- **Decision**: Add an account-keyring `KeyRetriever` (alongside `keyretriever/dynamic` and `statickey`) consulted **only** when the manifest's `signatureType` is `private`. Grafana public keys are used only for `grafana`/`commercial`. A key record carries an authorised level; the manifest `keyId` must resolve in the level's own retriever, so a Grafana key can never satisfy `private`. Add an "allowed root URL contains instance URL" check for private manifests (already present in signature code; confirm and test).
- **Rationale**: Directly implements the spec's security decisions: no sync of Grafana keys into the keyring, no `internal_plugin_ids` bypass.
- **Alternatives**: Merge keys into one set (rejected: level confusion); per-plugin unsigned allow-list (rejected: FR-014).
- **Note**: `PluginsAllowUnsigned` handling in `signature/authorizer.go` and `pluginconfig/config.go` stays untouched (FR-016); tests assert unchanged behaviour with Hub on.

## R3 — Verification points
- **Decision**: Verify at submit (manifest signature + checksums over the uploaded archive), at install (re-verify checksums before unpack; hand off to the normal loader which verifies the signature again), and at update (verify before activate). Archives are staged in a temp directory and moved atomically.
- **Rationale**: FR-004, FR-017, FR-029; leaving no partial install (FR-021).

## R4 — Download source policy and SSRF defence (FR-018–FR-020)
- **Decision**: A single `sources.Downloader` used for archive fetch, prefetch and manifest-listed assets. It: requires HTTPS; resolves the host and checks the **resolved IP** at dial time (custom `net.Dialer.Control`) to block loopback/link-local/private ranges unless that exact host is registered by an admin; disables automatic redirects and re-validates each hop against the allow-list; ignores the stored entry URL host unless it matches the allowed set for the entry's level (public → grafana.com distribution only; private → account artifact store or registered hosts).
- **Rationale**: Prevents DNS-rebinding and redirect-based bypass; the entry's stored URL is untrusted data.
- **Alternatives**: Hostname-only string check (rejected: rebinding, redirects); reuse of the existing repo HTTP client unchanged (rejected: follows redirects, no IP policy). Reuse `pkg/plugins/repo` for the public level.

## R5 — Safe archive unpacking (FR-021)
- **Decision**: Reuse the existing zip extraction in `pkg/plugins/storage`/`filestore` and harden: reject `..`, absolute paths, symlinks/links leaving the plugin dir, and files not in the signed manifest; extract to a temp dir, then rename into place; delete on any failure.

## R6 — Credentials and templates (FR-023–FR-027)
- **Decision**: Template stored as `settings` (JSON, non-secret, schema-validated for data-source plugins only) plus `secure` fields encrypted with the secrets service (`pkg/services/secrets`). API types have no field that can carry secret values on output; responses expose `secureFieldNames` only. On install the data source is created in the installing org through the existing datasources service so normal data-source RBAC applies. Audit/log/metrics code paths take typed structs that exclude secrets; a test scans responses and logs for sentinel secret values (SC-007).
- **Alternatives**: Store secrets in the template JSON blob (rejected); expose a "reveal" endpoint (rejected: write-only per spec).

## R7 — Permissions (FR-035)
- **Decision**: Three new RBAC actions in `pluginaccesscontrol`: `plugins.hub:submit`, `plugins.hub:curate`, `plugins.hub:install`; account-admin operations (keyring, sources, account-wide pin) use the existing org/server admin role. Separation of duties enforced in the service (approver ≠ submitter), not just the UI.
- **Alternatives**: Reuse `plugins:install` (rejected: spec requires distinct submit/curate/install).

## R8 — Account/tenant scoping (FR-002, SC-009)
- **Decision**: Every store method takes an `accountID` derived from the authenticated identity (never from the request) and every query includes it; lookups for other accounts return `ErrNotFound` indistinguishable from missing rows. Cross-account tests included. In OSS/single-tenant builds the account is the instance.

## R9 — Provisioning and concurrency (FR-022, FR-028)
- **Decision**: On approval, enqueue one install job per opted-in stack into a DB-backed job table; a worker pool bounded by a per-account semaphore (default 5, setting `[plugin_hub] max_concurrent_installs`). Failures are recorded per stack and do not stop others. Tests use `testing/synctest`.
- **Alternatives**: In-memory queue only (rejected: lost on restart); external queue (rejected: new dependency).

## R10 — Update reconciler and pinning (FR-029–FR-034)
- **Decision**: Periodic reconciler (modelled on the existing `pluginsAutoUpdate`/`installsync` loops) selects, per install record, the highest **approved**, non-revoked version with the same major (unless the admin allowed major), never lower than installed; skips pinned (stack pin overrides account pin); fetch+verify before activation, else keep running version. Revoked versions beat pins; admins are alerted and installed copies flagged; deactivation follows policy (default deactivate).

## R11 — Audit, metrics, air-gap (FR-036, FR-037)
- **Decision**: Audit events via the existing auditing facility where available (Enterprise) with a structured-log fallback in OSS builds; events contain actor, plugin, version, target stack, outcome and no secrets. Metrics: counters/gauges with bounded labels only (`outcome`, `signature_level`, `action`), never plugin ID or stack ID; update lag as histogram. When the configured plugin sources are custom/air-gapped, nothing is emitted to external destinations.

## R12 — Delivery phasing and PR split
Backend PRs: (1) schema, store, catalog submit/list, toggle, RBAC; (2) signing/keyring; (3) downloader/installer; (4) provisioning, templates; (5) reconciler/pinning; (6) audit/metrics. Frontend PRs follow: catalog merge and detail, review queue, admin pages. Docs ship with GA. Matches the seven phases in the spec.

## R13 — Feature gating
- **Decision**: `pluginHub` toggle in `featuremgmt/registry.go` (Experimental, Enterprise/Cloud), `make gen-feature-toggles`. A single `Enabled()` check (toggle AND license) guards route registration, service start, background jobs, key handling and frontend config. When false, `ProvideService` returns a no-op implementation.
