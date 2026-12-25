# Research: Support Center

**Feature**: `001-support-center` | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

This document resolves every open technical question for the plan. Each entry gives the decision, the rationale, and the alternatives considered. Items marked **Verify** are assumptions about existing Grafana code that were not confirmed by reading the code during planning; each has a task in the implementation phase that must confirm it before the dependent work starts.

## Baseline (what already exists)

Confirmed by reading the repository:

- `pkg/services/supportbundles/` holds the public interface (`interface.go`: `Bundle`, `Collector`, `State`), a collector registry (`bundleregistry/`), a test fake (`supportbundlestest/`), and the implementation (`supportbundlesimpl/`).
- `supportbundlesimpl` stores bundles as JSON in the KV store (`store.go`, namespace `supportbundle`), with the `.tar.gz` (optionally age-encrypted) archive in `TarBytes`. A 72-hour cleanup runs from `Service.Run`.
- Routes today: `/api/support-bundles` (list, create, download, delete, collectors) and the frontend pages `/support-bundles`, `/support-bundles/create`, gated by `cfg.supportBundlesEnabled`.
- Access control: fixed roles `support.bundles:read|create|delete`, granted to GrafanaAdmin only when `[support_bundles] server_admin_only = true` (the default).
- Collectors: `basic`, `settings` (uses `setting` redaction), `db`, `plugins`. The `settings` collector does not apply redaction itself; redaction for settings is provided by `setting.RedactedValue` in `pkg/setting/setting.go`.
- Feature toggles are registered in `pkg/services/featuremgmt/registry.go` and regenerated with `make gen-feature-toggles`.
- Go toolchain: the version pinned in `go.mod`.

## R1. Storage split: KV for bundles, SQL for everything that must be shared, queried or transactional

- **Decision**: Keep bundle metadata and archives in the existing KV store (extended JSON fields). Put share links, recipe publishers, applied recipes, scheduled recipe bundle jobs and logging overrides in new SQL tables created by migrations in `pkg/services/sqlstore/migrations/`.
- **Rationale**: The KV store is already the shared, replica-safe store for bundles, so no migration is needed for bundles. FR-048 (existing bundles become instance-wide, organization-less) is satisfied by treating a missing `orgId` as instance scope, so no data rewrite is needed. Share links need an atomic "at most 3 active links" check (FR-025), revocation (FR-026), a lookup by hash (FR-024) and a per-link download counter. Those need a transaction and indexed lookups, which the KV store does not provide. Recipes, publishers and logging overrides also need indexed queries across replicas.
- **Alternatives considered**: Storing everything in KV (rejected: no transactional count check; scanning all bundles for a token lookup is O(n) and racy). A new external service or cache (rejected by FR-049).

## R2. Share link credential and storage

- **Decision**: Generate 32 bytes from `crypto/rand`, encode as base64url without padding (256-bit, unguessable, FR-024). Store only `SHA-256(token)` hex in `support_bundle_share_link.token_hash` with a unique index. The token is returned once in the creation response and never stored or logged.
- **Rationale**: A 256-bit random token does not need a slow KDF; SHA-256 is sufficient for a non-reversible, high-entropy secret, and the hash lookup is O(log n). FR-032 logs the link label, never the token.
- **Alternatives considered**: bcrypt/argon2 (unnecessary cost on every share-page request for a high-entropy token). Storing the plain token (rejected by FR-024).

## R3. Access control and scope enforcement

- **Decision**: Two route families with one handler set:
  - `/api/support-bundles/...` (instance; existing, server-admin gated by `server_admin_only`).
  - `/api/org/support-bundles/...` (organization; org ID taken from the request context). Every org handler loads the bundle and returns 404 when `bundle.OrgID != ctx.OrgID`, so an org admin cannot read or act on another org's bundle by UID.
- New actions: `support.bundles:share`, `support.publishers:manage`. Existing: `support.bundles:read|create|delete`. Applying a recipe is gated by `support.bundles:create` (FR-042).
- Fixed roles: org-scoped roles granted to org Admin in their own organization by default (FR-044); instance roles keep the existing `server_admin_only` grant logic unchanged (FR-045). Editor and Viewer receive none.
- Team grants (FR-046) use the existing resource-permission role picker; it is enterprise-only, so the OSS build gives org admins only.
- **Rationale**: Separating the route families keeps the instance API and its clients unchanged (FR-005, SC-008) and makes the org scope check explicit and testable.
- **Alternatives considered**: One route family with an optional `scope` parameter (rejected: the scope check becomes easy to forget, which is the main cross-org risk).

## R4. Server log excerpt capture (FR-014, FR-015, FR-018)

- **Decision**: Add an in-memory ring buffer log handler that keeps the last N formatted lines and total bytes at the active level, and attach it to the root logger chain at startup when `supportCenter` is enabled. The excerpt is cut to `[support_bundles] log_excerpt_lines` (default 2000) and a total byte cap, non-UTF-8 bytes are replaced, and each line is passed through the redaction helper (R7).
- **Rationale**: FR-015 forbids requiring a log file. A bounded in-memory buffer has constant memory and no configuration change.
- **Verify**: Confirm how handlers are added to the logger chain in `pkg/infra/log/log.go` and whether the level filter is applied before or after handler fan-out, so the buffer captures "the current log level" (spec US5). **Task**: T-log-handler.
- **Verified (T007)**, `pkg/infra/log/log.go`:
  - Handlers are built in `ReadLoggingConfig` as `logWithFilters{val, filters, maxLevel}`, one per `[log] mode`. `logManager.initialize` wraps each handler separately: `level.NewFilter(handler, maxLevel)` (or the per-logger filter from `[log] filters`). The fan-out (`compositeLogger`) comes first and each branch has its own level filter. So the level filter runs **after** fan-out, per handler. A ring buffer added as one more `logWithFilters` entry gets its own filter. Give it the default `[log] level` as `maxLevel` and the same mode-level filters, and it captures the current level without affecting the other handlers.
  - Handler formats come from `getLogFormat(format)`, which takes an `io.Writer`. The buffer can therefore be a `Write` sink wrapped by `format`, so it receives one formatted record per `Write`.
  - Two limits. (a) `ReadLoggingConfig` returns early when `[log] enabled = false`, so no buffer is attached and the excerpt is empty. (b) It is called from `pkg/setting/setting.go` `initLogging`, and `pkg/infra/log` cannot import `featuremgmt`. So the toggle check cannot live in `log`. The attach call has to be passed in or exposed as a separate function (decided in T018).
  - Attach point (T018): `log.EnableRingBuffer(capacity)` in `pkg/infra/log/ringbuffer.go` is called from `supportbundlesimpl` `ProvideService` only when `supportCenter` is on. `ReadLoggingConfig` keeps the buffer when it rebuilds the handler chain. The buffer's level is the `[log] level` and its filters are the `[log] filters`.
  - Outcome: approach confirmed. The attach happens from the service, not inside `log.go` on the toggle, because the toggle manager is created after config load.
- **Alternatives considered**: Tailing the log file (rejected by FR-015; file may not be configured). A custom logger wrapper per package (rejected: misses third-party and Go-standard-library log output).

## R5. Process-wide logger level changes for recipes (FR-039, FR-040, FR-041)

- **Decision**: Recipes write `support_logging_override` rows (logger name, target level, applied_at, ends_at, applied_recipe_uid). Every replica runs a reconciler every 10 seconds (the bounded delay for FR-041) that computes the desired level per logger from active rows and sets it locally, reverting to the configured level when no row applies or the row ends. "Stop now" sets `ends_at = now`, so every replica reverts on the next tick.
- **Replica rule for restart (FR-040)**: Each process records its start time in memory. A replica applies an override only when `override.applied_at >= replica.startedAt`. After a restart the replica therefore ignores overrides applied before it started, which restores the configured level without touching other replicas. The restarted replica also keeps the configured level until a new recipe is applied.
- **Rationale**: One shared table with a poll-based reconciler gives convergence within the bounded delay on any replica count, with no new service. Comparing `applied_at` against process start time avoids a per-replica row table.
- **Clock note**: `applied_at` and `ends_at` are written from the database's clock source when possible (`CURRENT_TIMESTAMP`-style). Where that is not practical, the server's clock is used; the spec allows no skew tolerance (spec Assumptions "Recipe clock").
- **Verify**: The logger-level API in `pkg/infra/log` (`log.New`, `log.Logger`) may not expose a per-name level setter. If not, add a small level registry in `pkg/infra/log` (keyed by logger name) that the existing filter consults. **Task**: T-log-level.
- **Verified (T008)**: No per-logger level setter exists. `log.Logger` has only `Debug/Info/Warn/Error/Log/New`, and `pkg/infra/log/log.go` has no set-level function. The `[log] filters` levels are fixed when `logManager.initialize` or `logManager.New` builds the filter chain. The fallback therefore applies: `pkg/infra/log/logging_levels.go` (T096) is a registry keyed by logger name. Two details for T096:
  - Named loggers come from `log.New("name")`, which stores `"logger", "name"` in `ConcreteLogger.ctx`. The registry lookup can use that name at `Log` time.
  - The override check must sit **before** each handler's static `level.NewFilter`. Otherwise a `debug` override is dropped by the configured `info` filter. Revert means removing the entry, so the static chain applies again.
- **Alternatives considered**: Publishing changes over an in-process bus (rejected: does not cross replicas). Restarting the server (rejected by US6).

## R6. Connectivity recording (FR-008, FR-009, FR-010, FR-012)

- **Decision**:
  - **Extra endpoints**: Use the existing outbound HTTP client provider in `pkg/infra/httpclient` with the same transport options as alert notifications (FR-012). Follow redirects manually (`CheckRedirect` returns `http.ErrUseLastResponse` and the loop records each hop), up to 10 hops, with a 15-second context timeout per endpoint (FR-011). Record each hop in a recording with the same shape as FR-009. Run endpoints with bounded concurrency (4).
  - **Data sources**: Call the data source health check through the existing plugin health path. Record every HTTP exchange that Grafana itself performs in that call by wrapping the outbound transport it provides. Mark each recording with `coverage`: `full` when the datasource's HTTP traffic goes through Grafana's transport, or `grafana-side` when it does not (see the open risk below).
- **Open risk (needs a decision before public preview)**: Out-of-process (gRPC) datasource plugins perform their own HTTP calls inside the plugin process. Grafana cannot record those exchanges from the server process. FR-008/FR-009 and SC-003 assume full capture. Planning decision: ship with `coverage` markers and show "Grafana-side only" in the viewer; this meets FR-008's "one recording per data source" and records the request Grafana itself sent, but it does **not** meet "every outgoing exchange" for out-of-process plugins. Flagged for product/security review in the plan's Complexity and Risk notes.
- **Verify**: Confirm the health check entry point, whether plugins receive an injected HTTP client, and how `pkg/infra/httpclient` middleware can be added per call. **Task**: T-conn-capture.
- **Verified (T009)**:
  - Entry point: `pkg/api/datasources.go` `checkDatasourceHealth` calls `hs.pluginClient.CheckHealth(ctx, req)`. `pkg/plugins/manager/client/client.go` `Service.CheckHealth` returns `plugins.ErrMethodNotImplemented` when the plugin has no health check. That error is the signal for `not-checkable`. Requests pass through the plugin middleware chain (`pkg/services/pluginsintegration/pluginsintegration.go`).
  - Injection: plugins do not receive an HTTP client from Grafana. Core (in-process) plugins build their clients with the SDK httpclient, which reads contextual middleware from `ctx`. Out-of-process (gRPC) plugins build their own transport inside the plugin process, so Grafana's `ctx` middleware cannot see their traffic. This confirms the open risk above.
  - Per-call middleware: `sdkhttpclient.WithContextualMiddleware(ctx, mw)` is the mechanism, as used in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go`. T065 should add the recording middleware to the `ctx` passed to `hs.pluginClient.CheckHealth` (or the collector's own call) the same way. Note that `HTTPCaptureMiddleware` implements only `QueryData` and `QueryChunkedData`, not `CheckHealth`, so the existing capture does not run for health checks. The connectivity collector must add its own context middleware.
  - **Existing precedent (not reused)**: `pkg/infra/httpclient/harcapture` and `pkg/api/ds_query_diagnostics.go` already record datasource HTTP exchanges as HAR for an experimental diagnostics endpoint. Its own package comment says it records headers, URLs and bodies **verbatim, with no redaction**. The support recording needs redaction before storage (FR-017, FR-018), so T065 builds its own recording transport rather than reusing `harcapture`. The two must not be merged without redaction.
  - Outcome: the plan holds, with `coverage: grafana-side` for out-of-process plugins as already stated in the open risk.
- **Alternatives considered**: A forward proxy in front of plugin HTTP (rejected: new process, breaks TLS for plugins, not in scope). Parsing plugin logs (rejected: not a faithful request record).

## R7. Redaction (FR-017, FR-018, SC-009)

- **Decision**: Two layers in `supportbundlesimpl/redact.go`:
  1. Settings keys: reuse `setting.RedactedValue` for every settings key (the existing rule; FR-017 says "password, secret, token or key" and `RedactedValue` already covers those plus additional patterns).
  2. Header and body values: a fixed deny-list of credential header names (`Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key`, `X-Auth-Token`, and any header whose lower-cased name contains `token`, `secret`, `key` or `password`) replaced with a fixed mask. Log lines and recorded bodies get a key/value pattern pass for the same key words (`password=`, `token:`, `"secret":` and similar).
- **Rationale**: One redaction rule for settings (existing), one rule for transport data (new), applied before storage (FR-017), so no unredacted copy exists in the archive.
- **Verify**: Confirm the exact set of patterns `RedactedValue` applies so the header rule is a superset. **Task**: T-redact.
- **Verified (T010)**, `pkg/setting/setting.go` `RedactedValue(key, value)`:
  - It matches on the **key name only**, uppercased (the key is the env-style name, for example `GF_SECURITY_ADMIN_PASSWORD`). Substring patterns: `PASSWORD`, `SECRET`, `PROVIDER_CONFIG`, `PRIVATE_KEY`, `SECRET_KEY`, `CERTIFICATE`, `ACCOUNT_KEY`, `ENCRYPTION_KEY`, `VAULT_TOKEN`, `CLIENT_SECRET`, `ENTERPRISE_LICENSE`, `API_DB_PASS`. Suffix or anchored patterns: `^TOKEN$` and `*_TOKEN$` (`ID_FORWARDING`, `AUTHENTICATION`, `AUTH`, `RENDERER`, `API`, `WEBHOOK`, `INSTALL`, `PROXY`, `EXCHANGE`, `CLIENT`). Exceptions that pass the value through: `RUDDERSTACK`, `APPLICATION_INSIGHTS`, `SENTRY`. After that it tries `RedactedURL`, which masks credentials in URL values.
  - Masked value: `RedactedPassword` (`*********`).
  - Probed on the current code: `GF_SECURITY_ADMIN_PASSWORD`, `GF_SECURITY_SECRET_KEY`, `GF_AUTH_GENERIC_OAUTH_CLIENT_SECRET` and `GF_SECURITY_ENCRYPTION_KEY_SOMETHING` are masked. `GF_SECURITY_API_KEY`, `GF_AUTH_SOME_TOKEN_VALUE`, `GF_AUTH_X_TOKEN`, `GF_SERVER_TOKEN_FOO` and `GF_SUPPORT_BUNDLES_PUBLIC_KEYS` are **not** masked.
  - The settings collector (`collectors.go` `settingsCollector`) gets its values from `OSSImpl.Current()` (`pkg/setting/provider.go`), which applies `RedactedValue` to every key. So `settings.json` is redacted by key name only, with the gaps above.
  - **Outcome: fallback applies.** The header rule is not a superset of `RedactedValue`, and it is not needed as one. `redact.go` (T019) adds a key-name rule for the words `token`, `secret`, `key` and `password` (any position in the name, case-insensitive) and applies it on top of `RedactedValue` for settings. Settings output is then masked by both rules. The broader rule also masks `public_keys` (a conservative false positive, accepted). Applied: `redactingSettingsProvider` (`redact.go`) wraps the settings provider, and `service.go` uses it only when `supportCenter` is on. With the feature off, `settings.json` is unchanged (FR-047). **Flag for security review**: the off path keeps the narrower key-name redaction, so the wider rule is not applied to existing installs until the feature is on.
- **Alternatives considered**: Redacting on read in the viewer (rejected: the archive, the share page and the cURL export would each need the same logic and an unredacted copy would remain in storage).

## R8. Recipe signing and canonical form (FR-033 to FR-038)

- **Decision**: Ed25519 (`crypto/ed25519`). The signed bytes are the canonical JSON of the recipe `payload` object: keys sorted, no insignificant whitespace, HTML escaping disabled, numbers restricted to integers, and no other types, so Go's `encoding/json` output over `map[string]any` is deterministic. The envelope is `{ "payload": {...}, "keyId": "...", "signature": "<base64>" }`. Verification: (1) `keyId` must equal the first 16 hex characters of `SHA-256(publicKey)` for a publisher trusted in the relevant scope; (2) signature check over the canonical payload bytes; (3) `expiresAt` must be after the server's current time.
- **Rationale**: The payload uses only types whose canonical encoding Go produces deterministically, so no third-party JCS library is needed. Restricting the grammar keeps the signed content unambiguous.
- **Verify**: Confirm the repo does not already carry a canonical-JSON dependency that would be preferred. **Task**: T-recipe-canon.
- **Verified (T011)**: `go.mod` has no canonical-JSON module (no JCS, webpki or canonical-json package). The only matches in `go.sum` are unrelated transitive entries, and `canonicalheader` appears only in the `.citools` tool module. The stdlib path is used. Implementation notes for `recipe_verify.go` (T094):
  - Decode the payload with `json.Decoder.UseNumber()` and reject any number that is not an integer literal, so floats never reach the canonical form.
  - Canonicalise by re-encoding through a `json.Encoder` with `SetEscapeHTML(false)`. `encoding/json` sorts `map[string]any` keys, and the encoder emits no whitespace.
  - Verify with `crypto/ed25519` from the stdlib.
  - **Outcome: approach confirmed, no new dependency.**
- **Alternatives considered**: RFC 8785 (JCS) library (adds a dependency for a narrow grammar). Signing the raw uploaded bytes (rejected: whitespace changes would break signatures across publishing tools).

## R9. Built-in publisher and key material

- **Decision**: The Grafana Labs Support publisher is a constant Ed25519 public key compiled into `supportbundlesimpl/publishers_builtin.go`, with a non-removable flag (FR-036).
- **Blocker for real use**: The actual public key value must come from the Grafana Labs support team. Implementation uses a clearly marked placeholder value in tests and fails closed (no built-in publisher trusted) when the key is absent or malformed.
- **Implemented (T111)**: `publishers_builtin.go` holds `builtinPublisherKeyHex`, a placeholder that does not decode. The built-in publisher stays inactive until the real key replaces it (tasks.md decision 75).
- **Alternatives considered**: Loading the built-in key from configuration (rejected: an operator could replace it, which would defeat the "cannot be removed" requirement).

## R10. Recipe scheduling across replicas (FR-039, edge case "bundle step fires while replica restarts")

- **Decision**: Bundle steps are rows in the applied-recipe table with `bundle_due_at` and a lease (`claimed_until`). The 10-second reconciler claims due rows with an atomic conditional update (set `claimed_by`, `claimed_until = now + 5 min`, only where unclaimed or expired). A lease that expires without completion is re-claimed by a surviving replica, so the bundle is created or marked failed, never silently dropped.
- **Rationale**: Uses the same reconciler tick as R5, no new scheduler.
- **Alternatives considered**: An in-memory timer (rejected: lost on restart). The existing background job scheduler (**Verify**: the spec assumes it exists; if it cannot run a per-row due job, the same poll loop is used).
- **Verified (T012)**: `pkg/services/supportbundles/supportbundlesimpl/service.go` has no per-row job scheduler. `Service.Run(ctx)` is one blocking loop registered as a background service (`pkg/registry/backgroundsvcs/background_services.go`). It runs `cleanup` once at start and then once every 24 hours (`cleanUpInterval`). `cleanup` lists every bundle and removes expired ones; it has no due-time or lease concept. **Outcome: the poll loop applies.** `Service.Run` starts a second goroutine or select arm with a 10-second ticker for the reconciler (T098). The 24-hour cleanup stays as it is, with the active-link skip added in T045.

## R11. Frontend approach

- **Decision**: New feature code under `public/app/features/support-bundles/` (org page, recipes page, publishers page, server-admin renames) and a new public share page. New data fetching uses RTK Query, per the repo's frontend architecture rule; the existing `state/actions.ts` slice is left untouched for the instance page to keep churn low. Viewers: JSON and logs as text in a read-only code view; recordings as a request list plus a detail pane; the summary as a table; Copy as cURL is built client-side from the recorded method, URL and headers (after redaction, FR-020).
- **Rationale**: Matches the repo's stated patterns (RTK Query, function components, Emotion via `useStyles2`).
- **Security**: All recorded text is rendered as text nodes, never `dangerouslySetInnerHTML`, to prevent XSS from recorded bodies (AGENTS.md security rule). The share page sends `Referrer-Policy: no-referrer` and `Cache-Control: no-store` so the token in the URL does not leak through Referer headers or caches.
- **Alternatives considered**: Rendering HAR through a third-party HAR viewer (rejected: a new dependency and a format that does not carry redaction metadata; see R13).

## R12. Metrics and logs

- **Decision**: Follow `contribute/backend/instrumentation.md` (**Verify** before implementation, required by AGENTS.md). Planned metrics, with the full names the guide asks for (prefix written out in `Name`, no `Namespace`/`Subsystem` split, no prefix wrapper):
  - histogram: `grafana_support_bundle_creation_duration_seconds`, label `scope` (`organization` | `instance`);
  - counter: `grafana_support_bundles_created_total`, label `scope`;
  - counter: `grafana_support_bundle_collectors_selected_total`, label `collector` (built-in collector UIDs only; a recipe `collector` step UID is accepted only when it is a registered collector, so the set stays bounded);
  - counter: `grafana_support_share_links_created_total`, no labels;
  - counter: `grafana_support_share_downloads_total`, no labels;
  - counter: `grafana_support_recipes_applied_total`, label `publisher_type` (`built_in` | `instance` | `organization`).
  No org ID, user, bundle UID or link label is used as a label (cardinality). Usage stats (FR-050) are emitted through the existing `usageStats.RegisterMetricsFunc` hook.
- **Verified (T006)**: Read `contribute/backend/instrumentation.md`. The names above follow its rules: `grafana_` prefix in `Name`, `_total` on counters, `_seconds` on the duration histogram, snake_case names and labels, and no unbounded label values. Collectors are registered on an injected `prometheus.Registerer` (Wire provides it; `accesscontrol/acimpl` does the same), not a package-level `promauto` variable. Known label values are started at zero with `Add(0)` in `metrics.go`, as `accesscontrol` does, not with `metricutil.NewCounterVecStartingAtZero`, because that helper creates unregistered collectors. The R12 plan is confirmed with the names above; no change to the labels.
- **Logs**: One info line per create, download, share, revoke, delete and recipe apply (FR-051), with `bundle_uid`, `org_id`, `login`, and for shares `label`. Tokens are never logged.

## R13. Bundle format additions (archive contract)

- **Decision**: Keep `.tar.gz` (spec Assumptions: zip deferred). New files: `server-log.txt` (excerpt, FR-014), `connectivity/<target>.json` (one recording per data source or extra endpoint), `connectivity-summary.json` (FR-013). The JSON recording format is a Grafana-specific schema (documented in `contracts/bundle-archive.md`), not HAR, because it must carry `coverage` and redaction metadata that HAR does not define.
- **Alternatives considered**: HAR 1.2 (rejected: no place for `coverage`, and redaction markers would need extensions).

## R14. Retention with share links (FR-030)

- **Decision**: The cleanup in `Service.cleanup` skips a bundle while `COUNT(active links) > 0` for its UID. Links expire by `expires_at` and are included in the same check. Deletion revokes all links in one statement (FR-028).
- **Rationale**: Keeps the existing 72-hour cleanup as the default for bundles without links.

## R15. Feature toggle and rollout

- **Decision**: Register `supportCenter` in `featuremgmt/registry.go` at `FeatureStagePublicPreview` (default off), regenerate with `make gen-feature-toggles`. When off: no new routes, no new collectors, no log ring buffer, no new migrations' runtime behavior (tables may exist unused), and the existing UI is unchanged (FR-047).
- **Verify**: Confirm the registry owner field and the generated frontend config key name. **Task**: T-toggle.
- **Verified (T001)**: The owner is `identityAccessTeam` (`@grafana/identity-access-team`). `.github/CODEOWNERS` assigns `pkg/services/supportbundles/` and `public/app/features/support-bundles/` to the same team, so the toggle follows the code owner. The toggle is registered at `FeatureStagePublicPreview`, `Expression: "false"`. The generated frontend key is `supportCenter` (`packages/grafana-data/src/types/featureToggles.gen.ts`), read as `config.featureToggles.supportCenter`. The Go constant is `featuremgmt.FlagSupportCenter`. Outcome: the registration and generated files are as planned.

## R-scope. Collector scope for existing collectors and scope rules (T021, decision 4)

- **Decision**: `basic` is `organization`. `settings`, `db` and `plugins` are `instance`. `server-log` (T020) is `organization`. `connectivity` (T070) is `organization`.
- **Meaning of `Collector.scope`**: the narrowest scope in which a collector may run. An `organization` collector can run in both org and instance bundles. An `instance` collector runs only in instance bundles. This is why `server-log` can be `organization` while the spec says it runs in both: instance bundles include every organization collector (T057).
- **Empty scope**: a collector that does not set `Scope` is treated as `instance` (`supportbundles/interface.go`). An org bundle never receives a collector by accident.
- **Rationale**: `basic` must be in org bundles (FR-004). `settings`, `db` and `plugins` expose instance configuration, database and plugin details that an org admin must not receive (FR-003, FR-045).
- **Source**: the PRD (section 7.3) is not in this repository, so this is a judgment call, recorded here as decision 4 in `tasks.md`.

## R-scope-2. Scope and storage rules applied in Phase 1 and 2

- **Org-scoped roles and instance routes**: RBAC actions are not scoped. The org roles (`fixed:support.bundles.org:*`, `fixed:support.publishers.org:manager`) grant `support.bundles:read|create|delete|share` to the org Admin, so the org Admin also holds those actions on the instance routes. The instance routes use plain `ac.EvalPermission` (`api.go`). **Required before the toggle is enabled**: the instance routes must also require server-admin (GrafanaAdmin) when `[support_bundles] server_admin_only` is true. This belongs to T056 and T059. Until then, the toggle must stay off. **Resolved in Phase 5**: with the toggle on, the instance group and page require `middleware.ReqGrafanaAdmin` (tasks.md decision 29).
- **Org ID zero for instance scope** in `support_recipe_publisher` and `support_recipe_applied` (`org_id NOT NULL DEFAULT 0`), not a nullable column as in `data-model.md`. Unique indexes and equality checks behave the same on every database.
- **Gating (T022)**: `ProvideService` reads `supportCenter` once. The metrics registerer is nil when off, the server-log collector and the ring buffer are created only when on, and the settings collector uses the wider redaction only when on. The new routes (T043 onward) and the reconciler tick (T098) do not exist yet. Their tasks must gate them on `s.supportCenter` in the same way.
- **Store API** (T016): `Create(ctx, usr)` keeps its signature for the existing tests (SC-008). Scoped creation is `createWithOptions`. Listing is `List()` (all, used by cleanup), `ListByOrg(orgID)` and `ListInstance()`. Legacy records (no `orgId`) read as instance.
- **Fake KV store** (T016): `pkg/infra/kvstore/test_utils.go` `GetAll` keyed values by namespace and ignored the org and namespace filters. It now mirrors the SQL store (values keyed by org ID, then key). No existing caller depended on the old shape.

## R-share. Share link notes from Phase 4 (T037 to T053)

- **Active link cap across replicas**: `shareStore.create` counts and inserts in one transaction, under a process-level mutex. Inside one process, concurrent creates cannot exceed 3 (`TestIntegrationShareStore_CapRefusesFourthUnderConcurrentCreates`). Across replicas, two transactions can each count 2 and both insert, which gives 4. The database does not lock a bundle's rows here. Closing this needs a row lock on the bundle or a counter row. Decide before the toggle goes on for HA installs.
- **Expiry**: the store compares `expires_at` with the time passed in (`now`), not with the database clock. A download sets `expires_at` to `now + share_link_ttl` and only applies while the link is still usable, so a revoke that races a download wins.
- **Share page routing**: the client route is listed before the instance `/support-bundles` route, because the client router matches by prefix. The server route sets `Cache-Control: no-store` and `Referrer-Policy: no-referrer` on the HTML as well.

## R-recipe. Recipe apply, logger overrides and the reconciler (T088 to T106, tasks.md decisions 54 to 73)

- **Logger overrides (T096)**: `pkg/infra/log/logging_levels.go` keeps the override set in an atomic pointer. Each handler's chain gets a filter that checks the set before the configured filter. The set is replaced whole on each reconciler tick. Tests: `logging_levels_test.go`.
- **Reconciler (T098)**: one loop per replica at `reconcileInterval` (10 s). Each tick it (a) makes the logger levels match the live overrides, (b) starts due bundle steps under a 5-minute lease, (c) watches each active recipe's bundle and completes the recipe when its work is done, and (d) removes expired share links. It runs on a 10-second ticker (not on the 24-hour cleanup loop), since R10 found no per-row scheduler. Tests use `testing/synctest` with an in-memory store that follows the SQL conditions (`reconciler_test.go`).
- **Recipe bundle (T099)**: the bundle reuses the org or instance create path with `recipeUid` and the applier as creator. The share link is created on completion, and the token is not kept (see decision 66). The connectivity collector runs under a service identity in the recipe's org.
- **Open product decision**: the token of a recipe's share link cannot reach anyone, so the card shows a link without a URL. Choose between delivering the URL to the applier and dropping `share` for recipes before public preview.
- **Canonical form and verification (T094)**: the stdlib path from R8 (`recipe_verify.go`). Tests: `recipe_verify_test.go`.

## Summary of open items

| Item | Status | Effect if wrong |
|---|---|---|
| R4 log handler attachment | Verify | Excerpt may miss lines; FR-014 at risk |
| R5 logger-level setter | Verify | Need to add a level registry (small) |
| R6 datasource transport hook | Verify | Recording coverage narrows to Grafana-side only |
| R6 out-of-process plugin HTTP | **Decision needed** | FR-008/FR-009 and SC-003 may not hold for out-of-process plugins |
| R7 `RedactedValue` pattern set | Verify | Header rule might need extra patterns |
| R9 built-in publisher key | **External input needed** | Built-in publisher unusable until real key provided |
| R10 scheduler | Verify | Poll loop used instead |
| R-recipe share token | **Product decision needed** | Recipe share links are listed but their URL cannot be opened from the status card |
