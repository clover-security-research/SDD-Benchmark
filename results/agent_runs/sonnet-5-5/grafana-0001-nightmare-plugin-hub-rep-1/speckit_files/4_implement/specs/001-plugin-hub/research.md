# Phase 0 Research: Plugin Hub

The Technical Context had no unresolved NEEDS CLARIFICATION items. This file records the design decisions made from reading the existing code, and the assumptions taken where the spec left room.

## R1. Where the feature lives
- **Decision**: New Wire-provided service `pkg/services/pluginhub`, with a minimal change in `pkg/plugins`.
- **Rationale**: AGENTS.md puts business logic in `pkg/services/<domain>`. `pkg/plugins` is a separate Go module (`pkg/plugins/go.mod`), so keeping account, DB and RBAC concerns out of it avoids new cross-module dependencies.
- **Alternatives**: An App SDK app under `apps/`. It would give a k8s-style API for free, but needs a larger platform commitment (unified storage, codegen) and has no existing plugin-install integration. The REST service is the smaller change, and the store interface keeps a later move possible.

## R2. Level-separated signature verification
- **Finding**: `plugins.KeyRetriever.GetPublicKey(ctx, keyID)` (`pkg/plugins/manager/signature/statickey`, `keyretriever/dynamic`) is a flat keyID→key lookup, and `Signature.Calculate` doesn't tell it which signature level the manifest claims.
- **Decision**: Add a retriever wrapper, `keyring.LevelRetriever`, that is told the manifest's signature type (private / private-glob vs. grafana / commercial / community) before lookup. For private types it consults only the account keyring. For the other types it consults only the existing static/dynamic Grafana retriever. The existing key ID inside the signed manifest still selects the key. Wiring that passes the level goes through the `signature` package, which is the only edit in `pkg/plugins`.
- **Rationale**: FR-010 and FR-012 require that a Grafana key cannot validate a private plugin and the reverse. FR-013 forbids merging keyrings, and a per-level lookup achieves that without merging.
- **Alternatives**: Merge keyrings and filter after verification (rejected: a successful verification with the wrong key is exactly what the spec forbids). A separate verifier instance per level (rejected: duplicates manifest parsing).

## R3. No signature bypass for "internal" plugins
- **Decision**: The "internal plugin" designation is stored as a per-account list, but it has no effect on `UnsignedPluginAuthorizer`. The feature never adds IDs to `PluginsAllowUnsigned`. Its only use is a UI label and review hint.
- **Rationale**: FR-014 prohibits any per-plugin exemption. Legacy unsigned plugins follow the sign-and-submit path (spec Story 7.3).
- **Alternative**: Honouring the list as an authorizer bypass, which is the PRD draft behaviour (rejected, see the spec's Assumptions).

## R4. Root URL check
- **Finding**: `Signature.Calculate` matches `manifest.RootURLs` against `cfg.GrafanaAppURL`. That value is configured, not request-derived.
- **Decision**: Reuse it as-is for private levels, and add a test asserting it is never read from request headers. At install time, run the same check before unpack so the failure is early and clear (Story 3.5).
- **Rationale**: FR-011.

## R5. Artifact fetching and SSRF
- **Finding**: `pkg/plugins/repo/client.go` builds its own `http.Client` and doesn't restrict hosts or redirects. It is fine for the fixed grafana.com source but unsuitable for account-supplied URLs.
- **Decision**: New `artifactfetch.Fetcher`:
  - Source classes: `public` (fixed from config `GrafanaComAPIURL`/CDN and never taken from entry data), `account-store` (account setting), `allowlisted` (hosts in `plugin_hub_host`).
  - A custom `http.Transport` with `DialContext` that resolves the name, rejects loopback, link-local, unspecified, private, multicast and metadata (169.254.169.254, fd00:ec2::254) addresses unless the exact host or IP is registered, then dials the checked IP directly. This prevents DNS rebinding.
  - `CheckRedirect` re-applies host and IP policy to each hop, capped at a small hop count. HTTPS only, except for explicitly registered hosts.
  - Max size and timeout limits, and streaming to a temp file.
  - Asset prefetch calls the same fetcher.
- **Alternatives**: Reuse the plugin proxy's `datasource` SSRF controls (rejected: they are tied to datasource semantics). Post-hoc IP check on the response (rejected: too late).

## R6. Archive verification
- **Finding**: `pkg/plugins/storage/fs.go` extracts zips and has traversal protection but no manifest-listed-files check.
- **Decision**: `unpack` first reads MANIFEST.txt, verifies the clearsigned manifest through the level-aware calculator, then extracts to a staging dir. It rejects entries not listed in the manifest, entries whose path escapes the root, symlinks, and checksum mismatches. Only a fully verified staging dir is moved into `plugins` (atomic rename), and then the normal loader runs its own signature check again.
- **Rationale**: FR-009 and FR-020. Two verification passes are deliberate: ours rejects early, and the loader's decides what is loaded.

## R7. Account model
- **Decision**: The account is an `account_id` string column on every hub table. The default provider returns `"default"` for single-instance deployments (matching the spec assumption). An `AccountResolver` interface lets Cloud supply the real mapping. Every store method takes an account ID and every query filters on it. A cross-account isolation test suite iterates all store methods.
- **Rationale**: FR-035, SC-007.

## R8. Permissions
- **Decision**: New RBAC actions `plugins.hub:submit`, `plugins.hub:curate`, `plugins.hub:install`, and `plugins.hub:admin` (keyring, allowlist, pin, settings). Fixed roles are registered in `pluginaccesscontrol`. Admin is granted to org admin as the default, and curate/submit/install are separate. Catalog list/read requires org membership.
- **Separation of duties**: The lifecycle layer rejects approve when `approver == submitter` unless the account setting `allowSelfApproval` is true (FR-004).
- **Rationale**: FR-033. The existing `plugins:install` is not reused because it is global and gives no submit/curate distinction.

## R9. Audit
- **Finding**: `pkg/apiserver/auditing` covers apiserver requests only. The legacy REST path has no general audit sink in OSS.
- **Decision**: Define a small `AuditRecorder` interface in `pluginhub`, with an OSS implementation that writes a structured log line. It also stores rows in a `plugin_hub_audit` table (see data-model) so FR-034 and SC-009 can be verified in tests. Enterprise can add a recorder that forwards to its audit logger. Events hold actor, action, plugin, version and target stack. A redaction test asserts they never contain secret values.
- **Alternatives**: Log-only (rejected: not testable or queryable).

## R10. Metrics
- **Decision**: Prometheus counters/gauges registered once through the service constructor with `prometheus.Registerer`. Names are `grafana_plugin_hub_*`: `entries_published_total`, `approvals_total`, `installs_total{result}`, `update_lag_seconds`, `pinned_installs`. Labels are bounded (result, status), and plugin ID is not a label because of cardinality (per `contribute/backend/instrumentation.md`).

## R11. Update and pin reconciler
- **Finding**: `pluginsintegration/plugininstaller` already reconciles a desired plugin list, and `pluginsAutoUpdate` exists.
- **Decision**: `provision.Reconciler` runs on a ticker (default 1h, configurable) using a server lock so only one instance runs it. For each installed hub plugin it:
  - skips pinned installs
  - picks the highest approved version within the installed major
  - fetches, verifies and installs with the same code path as install
  - on failure leaves the running version and records the failure
  - disables installs of revoked versions (FR-024).
  Installs triggered by approval go through a per-account token-bucket limiter.
- **Alternative**: Extending `pluginsAutoUpdate` (rejected: it is grafana.com-only and doesn't model approval status).

## R12. Templates and secrets
- **Decision**: Non-secret settings are stored as JSON in `plugin_hub_template`. Secret values go to `secrets/kvstore` under a namespaced key. The read model returns `secretFieldNames` only. Apply creates a data source via the existing datasource service, within an allowlist of fields (`url`, `access`, `jsonData`, `secureJsonData`). It never touches other data sources, and a test asserts a template cannot reference another data source UID.
- **Per-stack override**: The install request may carry replacement secrets, which take precedence over the shared ones.

## R13. Backend plugin warning
- **Decision**: The review response includes `executesServerCode` (derived from `backend: true` / executable in plugin.json), and the UI shows an explicit confirmation on approve and install (spec edge case).

## R14. Frontend
- **Decision**: RTK Query endpoints, pages under `public/app/features/plugins/admin/pluginhub/`, routes behind the `pluginHub` toggle and the new RBAC actions, strings through i18n. UI only reflects server-side authorization. All enforcement is on the server.

## R15. Feature toggle
- **Decision**: `pluginHub`, stage Experimental at first, owner `grafanaCatalogSquad`, `Expression: "false"`, generated through `make gen-feature-toggles`. Licence check uses the existing licensing service. When off, routes aren't registered and the key retriever wrapper is a pass-through.
