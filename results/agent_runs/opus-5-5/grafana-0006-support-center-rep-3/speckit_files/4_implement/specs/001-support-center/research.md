# Phase 0 Research: Support Center

**Feature**: `001-support-center` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so each decision below was made from the spec, the existing code and the repository conventions (AGENTS.md, `contribute/backend/*.md`). Every unknown in the plan's Technical Context is resolved here.

---

## R-01 Where the feature lives

- **Decision**: Extend the existing `pkg/services/supportbundles` package instead of starting a new service. New sub-packages:
  - `supportbundlesimpl` (existing): HTTP API, bundle building, scope checks, cleanup, wiring.
  - `supportbundles/redact`: the bundle-wide redaction step (FR-016, FR-022, FR-023).
  - `supportbundles/connectivity`: the connectivity collector, the endpoint prober and the outbound address guard (FR-014–FR-020).
  - `supportbundles/sharelink`: share link store, token hashing and the unauthenticated handlers (FR-027–FR-032).
  - `supportbundles/recipes`: recipe parsing, RFC 8785 canonicalisation, Ed25519 verification, publishers, recipe runs, the step scheduler and the log-level override reconciler (FR-035–FR-045).
  - `pkg/infra/log`: in-memory ring buffer handler and a runtime logger-level override API (FR-021, FR-037).
- **Rationale**: Collectors, roles, routes, the KV store, encryption with `public_keys` and the cleanup loop already live in `supportbundlesimpl`. AGENTS.md: "follow existing patterns", "business logic in `pkg/services/<domain>/`". Sub-packages keep each security-sensitive part (redaction, SSRF guard, signature checks) small and unit-testable.
- **Alternatives considered**: A new `pkg/services/supportcenter` service. Rejected because it would duplicate the collector registry and route registration, and server admins' existing scripts call the existing endpoints. An app-platform (`apps/`) resource. Rejected for v1: the existing API is legacy `/api/...`, backward compatibility (FR-010, SC-008) is the main constraint, and unauthenticated share access does not fit the k8s-style API.

## R-02 Bundle storage and backward compatibility (FR-003, FR-005, FR-011, FR-012, FR-052)

- **Decision**: Add a SQL table `support_bundle` that holds bundle **metadata** (UID, org, scope, state, creator, collectors, recipe run, times, size, encrypted flag, file manifest). Archive bytes stay in the existing KV namespace `supportbundle` (org 0, key = UID) in the existing JSON shape, so rolling back or turning the toggle off still works. On startup a backfill (under `serverlock`) imports KV bundles that have no metadata row as `scope=instance`, `org_id=0`.
- **Rationale**:
  - The current `store.List()` reads the whole namespace, including every archive's bytes, and filters nothing. Org-scoped listing for many orgs needs an indexed `org_id` column.
  - Keeping the archive in KV means existing download addresses (`GET /api/support-bundles/:uid`) keep their path and the legacy code path still finds the bytes (SC-008).
  - Bundles live at most 72 h (plus share link retention), so the backfill touches few rows and runs once per replica start (idempotent).
  - SQL plus KV both work on SQLite and on HA MySQL/Postgres without new dependencies (FR-052).
- **Alternatives considered**: Adding `orgId`/`scope` to the KV JSON only. Rejected: listing still loads all archives, and there are no indexes for share link and recipe lookups. Moving archives into the SQL table. Rejected: changes the storage of an existing feature and its rollback path for no user benefit.

## R-03 Scope decision and per-bundle authorisation (FR-004, FR-005, FR-013, FR-047)

- **Decision**:
  - Requests carry an explicit target: `scope` in the create body (`"org"` or `"instance"`), or the bundle's own stored scope/org for operations on an existing bundle.
  - Missing `scope` in the create body means `instance` (keeps `{"collectors":[...]}` scripts working, FR-010, US2.2). An org admin sending that gets `403`, so old scripts fail closed.
  - **Instance authorisation**: `server_admin_only = true` → caller must be Grafana server admin (`identity.Requester.GetIsGrafanaAdmin()`). `server_admin_only = false` → caller must hold the relevant `support.bundles:*` action (today's behaviour, an explicit operator choice).
  - **Org authorisation**: caller holds the action in their **current org** (RBAC already evaluates permissions per org, so team grants stay in their org, FR-013) and `bundle.org_id == requester.GetOrgID()`.
  - A single helper `authorizeBundle(ctx, requester, bundle, action)` is called by every handler (list, info, download, files, share, revoke, delete). On failure it returns the same `404` as an unknown UID (FR-005). The legacy download handler's redirect behaviour for "not found" is kept.
- **Rationale**: Route middleware `ac.Middleware` only proves the caller holds an action somewhere in their current org. Per-row checks are needed because UIDs are guessable once leaked.
- **Alternatives considered**: Encoding scope in the route (`/api/org/support-bundles` vs `/api/support-bundles`). Rejected: FR-004 says scope must not come from which page/route was used, and a single set of endpoints keeps the existing URLs.

## R-04 Roles and permissions (FR-046)

- **Decision**:
  - Keep `fixed:support.bundles:reader` and `fixed:support.bundles:writer` names. Writer gains new action `support.bundles:share`.
  - New role `fixed:support.publishers:writer` with action `support.publishers:write` (list/add/delete org publishers).
  - Grants: when the `supportCenter` toggle is on and `org_bundles_enabled = true`, grant all three roles to basic role `Admin` and to `Grafana Admin`. Otherwise keep today's grants (`FixedRoleRegistrations(serverAdminOnly)`).
  - Applying a recipe needs `support.bundles:create` in the target context (FR-038). Stopping a run needs the same.
  - The feature toggle is marked `RequiresRestart: true` because role grants and route registration are decided at startup.
- **Rationale**: Matches the existing `FixedRoleRegistrations` pattern and lets RBAC (including enterprise custom roles) assign the share/publisher actions to teams.
- **Alternatives considered**: Separate org and instance actions (e.g. `support.bundles.instance:create`). Rejected: FR-047 says `server_admin_only` keeps controlling instance access, and a second action family would change what the existing reader/writer roles mean.

## R-05 Collector scope and org filtering (FR-006–FR-009)

- **Decision**:
  - Add `Scope supportbundles.CollectorScope` (`"org"` | `"instance"`) to `supportbundles.Collector`. Registry rejects (logs and ignores) collectors without a scope, so new collectors must choose.
  - Change `CollectorFunc` to `func(ctx context.Context, req supportbundles.CollectRequest) (*SupportItem, error)`, where `CollectRequest` carries `Scope`, `OrgID`, connectivity options and the requester. Existing collectors are updated in place (all are in this repo: users, oauth-*, auth-ldap, folder-stats, usage-stats, db, settings, plugins, basic).
  - Classification exactly as FR-008. `plugins` and `folder-stats` filter by `req.OrgID` when `req.Scope == org`; instance output unchanged.
  - `basic` in org scope drops nothing today about other orgs, but gets a `replica` field and the org-scope variant must never add per-org data (FR-034).
  - Collector failures become `errors.json` entries (collector UID + redacted message) and do not fail the bundle.
- **Rationale**: A collector can only filter if it knows the bundle's org, and the signature change makes every collector reviewable at compile time.
- **Alternatives considered**: Putting the org in `context.Context`. Rejected: implicit, and a collector that forgets to read it would silently leak all orgs.

## R-06 Connectivity check: recording data source traffic (FR-014–FR-016, FR-019, FR-020)

- **Decision**:
  - Reuse `pkg/infra/httpclient/harcapture` (already records HAR 1.2 entries for the on-demand diagnostics feature) and extend `clientmiddleware.HTTPCaptureMiddleware` with a `CheckHealth` method that installs the same contextual capture middleware via `sdkhttpclient.WithContextualMiddleware`. This captures core (in-process) plugins such as Loki and Prometheus.
  - External (gRPC) plugins: the capture header is set, but HTTP traffic is not returned for health checks. Their request log contains no entries and the summary notes `traffic not captured (external plugin)`. The health result and the server-side probe (below) are still recorded.
  - Extend `harcapture` with: a 64 KB response-body cap with a truncation marker (FR-015), TLS certificate chain capture from `resp.TLS.PeerCertificates` (subject, issuer, not-before/after, SANs), and a hook to run redaction before serialisation.
  - Summary columns DNS/IP/TLS-expiry come from a **server-side probe** of each data source URL host: DNS lookup, TCP connect, TLS handshake (no HTTP request, no credentials). Pass/fail is the plugin health status.
  - Data sources are loaded with the datasources service for `req.OrgID` under a service identity for that org; selected UIDs that do not belong to that org are rejected at create time (FR-014).
  - Concurrency 8, per-data-source timeout 30 s, overall connectivity budget 5 min; anything not started in budget is `not_run` (FR-020, edge cases). Plugins without health check support → `not_checked` with reason.
  - Request logs are `.har` files (HAR 1.2), matching what `grafana.onDemandDiagnostics` produces, so the viewer and support tooling handle one format.
- **Rationale**: The capture plumbing already exists and is tested. HAR is a standard format that support engineers can open in browser dev tools.
- **Alternatives considered**: Wrapping the global `httpclient.Provider` with a recording middleware. Rejected: would record every outbound request instance-wide. Running the health check from the API handler goroutine. Rejected: bundles build in the background.

## R-07 Redaction (FR-016, FR-022, FR-023, FR-026)

- **Decision**: New package `supportbundles/redact` with:
  - `Headers(h, extraNames)`: replaces values of `Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, data-source-configured custom header names (`httpHeaderName*` in jsonData) and API-key header names, and any header whose lower-cased name contains `token|secret|password|key|auth|signature`. Names are kept.
  - `URL(u)`: strips user-info and redacts query values whose name contains those terms.
  - `LogLine(keyvals)`: redacts values whose key matches the same terms.
  - `JSON(b)`: the existing settings rule (`password|secret|token|key` → `*********`) applied recursively to object keys.
  - A bundle-wide pass in `service_bundle.go` runs the right redactor per file type before `compress` (FR-023): `.har` → structured HAR redaction, `.json` → JSON rule, `.log` → already redacted at capture, `.md` and other text → a line-based pass that redacts `key: value` / `key=value` pairs whose key matches the credential terms (existing collectors keep their own redaction too).
  - Marker: `[REDACTED]` for headers/URLs/logs (cURL placeholders read naturally), `*********` kept for the existing settings JSON rule.
  - The `harcapture` package doc that says redaction is not performed is updated: diagnostics can opt in to the same redactor later; this feature always redacts.
- **Rationale**: One redactor shared by every collector, testable with table tests, and applied before bytes ever reach the archive or the share path.
- **Alternatives considered**: Redacting only in the viewer. Rejected: archives are downloadable and shareable.

## R-08 Additional endpoints and outbound protection (FR-017, FR-018)

- **Decision**:
  - Client built from the instance's standard outgoing settings (`httpclient.Provider` with proxy-from-environment, same as data proxy), with `CheckRedirect` limited to 10 hops and a 15 s per-endpoint timeout.
  - A `connectivity.Guard` checks every **resolved IP at dial time** with `net.Dialer.Control`, so DNS rebinding and redirects are covered. Default deny in org context: loopback, link-local (incl. `169.254.169.254`, `fd00:ec2::254`), unspecified, multicast; plus admin-configured `connectivity_blocked_cidrs`. `connectivity_allowed_cidrs` lets server admins re-allow specific private ranges. Instance (server admin) bundles: only loopback and metadata addresses denied.
  - When an outbound proxy is configured the dial goes to the proxy, so the guard additionally resolves the target host itself before sending and refuses if any resolved address is blocked (best effort with a proxy; documented).
  - Blocked targets get `result=blocked`, no body, and the reason in the summary.
  - URL input validation: at most `connectivity_max_endpoints`, `http`/`https` only, max 2,048 chars, parseable, host required; failures → `400` with a message.
- **Rationale**: Hostname checks alone are bypassable via DNS or redirects; the spec requires connection-time checks.
- **Alternatives considered**: Reusing `validations.DataSourceRequestURLValidator`. Rejected: the OSS implementation is a no-op and it validates hostnames, not resolved IPs. It is still called in addition, so enterprise validators keep applying.

## R-09 Server log ring buffer and org filtering (FR-021, FR-022, FR-033)

- **Decision**:
  - Add `log.RingBuffer` in `pkg/infra/log`: a fixed-size (`server_log_lines`) buffer of structured records (`time`, `level`, `logger`, keyvals) registered as an extra handler at the default log level, so it holds what the server logs at the current level. It records its start time.
  - Records are stored structured, not as formatted text, so redaction (R-07) and org filtering work on keys rather than regexes. Output file `server.log` is logfmt; a header line states replica ID, buffer start time, line count and whether org filtering was applied.
  - Org filtering for org-scoped bundles: keep a line only if `orgId` (or `org_id`) equals the bundle org, **or** it has no org attribution and carries none of the user/data-source/request keys (`userId`, `uname`, `user`, `login`, `email`, `datasource`, `dsUID`, `dsName`, `path`, `url`, `remote_addr`, `referer`, `traceID`, `query`). The key list lives in code next to its tests. Lines with a different org are always dropped.
  - Replica identity is `cfg.InstanceName` (hostname by default), recorded in `basic.json` and the log header.
- **Rationale**: Logs today go to stdout/file only; HA means each replica has its own buffer, which the spec accepts (edge case "bundle built on a different replica").
- **Alternatives considered**: Reading the log file from disk. Rejected: many installs log only to console, and the file holds raw unredacted text.

## R-10 Runtime log-level overrides across replicas (FR-037, FR-039, FR-040, SC-006)

- **Decision**:
  - `pkg/infra/log` gains `SetFilterOverrides(map[string]string) error` which merges overrides into each handler's filters and re-runs `logManager.initialize` (it already swaps loggers in place), and `KnownLoggerNames() []string` (from `loggersByName`).
  - Overrides are rows in `support_log_override`. Each replica runs a reconciler every 10 s that reads active rows (`valid_until > now AND stopped_at IS NULL`), computes "most verbose wins" per logger and applies them, falling back to the configured `[log] filters` when none remain. This gives apply/expire/stop within 1 minute on every replica (SC-006) and a restart restores the configured levels automatically until the next reconcile re-applies still-active rows.
  - Limits: max active overrides `max_active_log_overrides` (default 10) counted in SQL at apply time; `trace` only in instance context; logger names must be in `KnownLoggerNames()` of the applying replica or in a static list of known names (`tsdb.*`, `datasource.httpclient`, etc.).
  - Toggle off → reconciler does not run → configured levels stay.
- **Rationale**: Polling SQL uses no new infrastructure (FR-052), works on SQLite single node, and the latency budget is generous.
- **Alternatives considered**: Grafana Live / HA pub-sub. Rejected: optional infrastructure (Redis) and not available on all installs. Changing `cfg` and calling `log.ReadLoggingConfig`. Rejected: closes and re-opens file handlers.
- **Restart edge case**: The spec says "a restart also restores it". Decision: after restart a replica first applies configured levels; still-active overrides are re-applied by the reconciler so other replicas and the restarted one stay consistent until expiry. The status card shows each override's remaining time; per-replica status is out of scope for v1.

## R-11 Share links (FR-027–FR-032, SC-009)

- **Decision**:
  - Token: 32 random bytes from `crypto/rand`, base64url (43 chars). Stored as `SHA-256(token)` hex in `support_bundle_share_link.token_hash` (unique index). Lookup by hash, constant-time compare not needed beyond the DB equality on a hash.
  - Link shape: `<root_url>/support/share#<token>`. The token sits in the URL **fragment** so it never reaches server access logs, proxies or `Referer`. The chromeless page reads the fragment and calls the public API with header `X-Grafana-Support-Share-Token`. The archive download is a `POST` with the token in a form field so the browser streams it natively.
  - Public endpoints are registered with `reqNoAuth`, do not read or create sessions, set `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff` and a restrictive `Content-Security-Policy` on file responses.
  - Every failure (malformed, unknown, expired, revoked, bundle gone, feature off, sharing disabled) returns `404 {"message":"not found"}`.
  - Rate limit: per client IP token bucket (`golang.org/x/time/rate`, as in `pkg/api/frontend_logging.go`), 10 req/s burst 20 for valid use, and failures counted separately: 20 failures per 10 minutes per IP → `429`. In-memory per replica (acceptable: guessing 256-bit tokens is infeasible; the limit protects resources).
  - No revocation cache: every request reads the link row, so revoke is effective immediately on all replicas (SC-009).
  - Max 3 active links per bundle, enforced in a transaction (count active then insert).
  - Lifetime `share_link_ttl` from creation; downloads only increment `download_count` and set `last_download_at`.
  - Bundle retention: cleanup skips bundles with an active link and removes the bundle once the last link expired/was revoked (FR-032). Cleanup runs every hour (was 24 h) under `serverlock` so share expiry and bundle removal are timely.
- **Rationale**: Public-dashboard and snapshot routes show the established pattern for `reqNoAuth` + chromeless pages.
- **Recipe-created links** (FR-037 `share: true`): the token is needed later on the status card. Decision: keep only the hash permanently; the plaintext token is encrypted with the secrets service (`secrets.Service.Encrypt`, envelope encryption) in `token_reveal_encrypted` and the status card offers **Reveal link** once, to users with `support.bundles:share` who can access the bundle; the encrypted copy is wiped on first reveal, revoke or expiry. This keeps "shown exactly once" true for recipe links too.

## R-12 Bundle viewer and file access (FR-024–FR-026)

- **Decision**:
  - At completion, the builder records a file manifest (path, size, content type) in the metadata row. File content is served by reading the archive and returning the single tar entry whose name exactly matches a manifest path; any other path → `404` (no filesystem paths involved; traversal impossible).
  - Responses for file content are `text/plain; charset=utf-8` (or `application/json` for `.json`/`.har`) with `Content-Disposition: attachment` for direct navigation, `nosniff` and CSP `default-src 'none'`. The React viewer renders text with `<pre>`/`CodeEditor` read-only, HAR entries in a table and detail pane using React text nodes only (no `dangerouslySetInnerHTML`, no iframes).
  - Copy as cURL is generated client-side from HAR entries; redacted values appear as `[REDACTED]` placeholders.
  - Encrypted bundles (`public_keys` set): `encrypted=true`, no manifest, viewer/file/share endpoints return `409` for authorised callers (UI hides actions).
- **Alternatives considered**: Storing extracted files separately. Rejected: doubles storage.

## R-13 Recipe format, canonicalisation and signature (FR-035, FR-036, FR-044)

- **Decision**:
  - Document: `{"recipe": {...}, "signature": "<base64 Ed25519 signature>"}`; full schema in [contracts/recipe-format.md](./contracts/recipe-format.md). Strict decoding (`json.Decoder.DisallowUnknownFields`, duplicate keys rejected) into Go structs.
  - Signature is over the RFC 8785 (JCS) canonical bytes of the `recipe` object. The recipe schema allows only strings, booleans, integers within ±2^53 and arrays/objects of those, so canonicalisation reduces to UTF-16-code-unit key sorting, RFC 8785 string escaping and integer formatting. Implement in `recipes/jcs.go` (~150 lines) and test against RFC 8785 Appendix vectors restricted to those types; floats are rejected by the schema.
  - Ed25519 via the standard library `crypto/ed25519`. Key ID = first 16 hex chars of `SHA-256(raw 32-byte public key)`, always computed.
  - Verify on paste (`/verify`) and again on apply (`/apply`), which receives the same document bytes; the server stores the canonical recipe bytes and signature on the run row.
  - Expiry `expiresAt` is RFC 3339; checked on verify and apply.
- **Rationale**: Avoids a new dependency for a small, fully-specified algorithm with a constrained input domain.
- **Alternatives considered**: `github.com/gowebpki/jcs`. Acceptable fallback if review prefers a library; not needed with the restricted schema.

## R-14 Publishers and trust sets (FR-042–FR-045)

- **Decision**:
  - Built-in Grafana Labs Support key: Go constant (base64 Ed25519 public key) in `recipes/builtin.go`, display name "Grafana Labs Support", origin `builtin`.
  - `recipe_publisher_keys`: comma-separated entries, each `<base64 Ed25519 public key>:<display name>` (the display name may contain spaces but not commas). Invalid entries are skipped with a startup warning (FR-048). Origin `configured`, org 0, read-only.
  - Org publishers in `support_recipe_publisher` with unique `(org_id, key_id)`; on insert also reject key IDs present in the built-in/configured set.
  - Display-name imitation check: normalise (Unicode NFKC, case-fold, strip non-letters/digits) and reject names equal to, containing, or contained in any built-in/configured name, plus a fixed deny list (`grafana`, `grafanalabs`). Org publishers always render as "<name> (added by this org)".
  - Deleting a publisher affects new verifications only; active runs continue (spec US7.6).
- **Alternatives considered**: Global uniqueness of key IDs (PRD). Rejected per spec Assumptions.

## R-15 Recipe runs and step scheduling (FR-037–FR-041, edge cases)

- **Decision**:
  - Apply = one transaction: verify, check duplicate active run `(org_id, recipe_id, state='active')`, check override limits, insert `support_recipe_run` and `support_log_override` rows, compute `bundle_due_at = applied_at + afterMinutes`.
  - `endpoint` and `collector` steps are merged into the bundle step's request; without a `bundle` step they are rejected at verify time (nothing to attach to).
  - Scheduler: `Service.Run` loop every 30 s calls `serverlock.LockExecuteAndRelease("support-recipe-scheduler", ...)`, picks runs with `bundle_due_at <= now AND bundle_uid IS NULL AND state='active'`, builds the bundle with `creator = applied_by` (stored login and user ID) and `recipe_run_uid` set, then creates the share link if requested. Due steps missed during downtime run on the next tick (edge case).
  - Run state: `active` → `completed` when all overrides expired and bundle step done; `stopped` on Stop now (sets `stopped_at` on overrides, cancels pending bundle); `failed` if the bundle step errors.
  - Stop now and toggle off both stop overrides via the reconciler.
- **Rationale**: Uses existing `serverlock` and the `Run` loop pattern; no new scheduler dependency.

## R-16 Org deletion (edge case)

- **Decision**: Add `support_bundle`, `support_bundle_share_link`, `support_recipe_publisher`, `support_recipe_run`, `support_log_override` to the org deletion table list in `pkg/services/org/orgimpl/store.go` (existing pattern). Archives in KV for deleted orgs are removed by the cleanup loop (metadata row gone → orphaned KV entry with `orgId` set is deleted). Overrides disappear with their rows, and the reconciler restores levels on the next tick.

## R-17 Configuration (FR-048)

- **Decision**: New keys in `[support_bundles]` in `conf/defaults.ini` and `conf/sample.ini`: `org_bundles_enabled = true`, `share_links_enabled = true`, `share_link_ttl = 168h`, `server_log_lines = 2000`, `connectivity_max_endpoints = 10`, `recipe_publisher_keys =`, plus `connectivity_allowed_cidrs =`, `connectivity_blocked_cidrs =`, `max_active_log_overrides = 10`. Parsed in `supportbundlesimpl` (as `enabled`/`server_admin_only` are today) into a `config` struct with validation: non-positive or unparsable values fall back to the default with a `Warn` log at startup. Bounds: `share_link_ttl` 1h–720h, `server_log_lines` 100–100,000, `connectivity_max_endpoints` 0–50.
- `server_log_lines` must be known before the logger is fully initialised; the ring buffer is created in `ProvideService` and attached with `log.AddHandler` (new) so it only holds lines logged after Support Center starts; the buffer start time documents this.

## R-18 Feature toggle (FR-049)

- **Decision**: Register `supportCenter` in `pkg/services/featuremgmt/registry.go`: `Stage: FeatureStageExperimental` for 13.4 (moved to `FeatureStagePublicPreview` with `Expression: "true"` at 13.5 in a later PR), `Owner: grafanaOperatorExperienceSquad`, `RequiresRestart: true`, `Generate: {Go: true, React: true}`, `FrontendOnly: false`. Run `make gen-feature-toggles`. The spec names the toggle `supportCenter`, so the newer `grafana.` prefix used by some toggles is not applied.
- With the toggle off: no new routes, no new roles/grants, no ring buffer, no reconciler/scheduler, legacy handlers keep their current behaviour (list from KV, no scope checks needed because grants are server-admin only by default).

## R-19 Observability (FR-050, FR-051)

- **Decision**:
  - Audit lines: `s.log.Info("Support bundle created", "bundleUID", uid, "orgID", orgID, "scope", scope, "user", login)` and similar for downloaded/shared/revoked/deleted/recipe applied/stopped/publisher added/removed. Share downloads log `shareLinkID` and `shareLinkLabel`, never the token; a unit test asserts the token is absent from captured log output.
  - Usage stats (existing `RegisterMetricsFunc`): `stats.support_bundles.created.org.count`, `...created.instance.count`, `stats.support_bundles.collector.<uid>.count` (bounded by registered collectors), `stats.support_bundles.share_links.count`, `stats.support_bundles.share_downloads.count`, `stats.support_recipes.applied.<builtin|configured|org>.count`. Keep `stats.bundles.count` unchanged. Counters persisted in the existing `supportbundlestats` KV namespace.
  - Prometheus (registered with `promauto.With(reg)` on the injected registerer, full names per `contribute/backend/instrumentation.md`): `grafana_support_bundle_duration_seconds` histogram with label `scope` (2 values), `grafana_support_bundle_share_downloads_total` counter (no labels).

## R-20 Frontend

- **Decision**:
  - Extend `public/app/features/support-bundles/`. New data fetching with RTK Query (`createApi` + `createBaseQuery` from `@grafana/api-clients/rtkq`, as in `publicDashboardApi.ts`); the existing redux thunks stay for the server admin pages until they are migrated in the same feature folder.
  - Routes: `/admin/support` (org page with tabs Bundles · Recipes · Trusted publishers), `/admin/support/bundles/:uid` (viewer), `/admin/support/create`; server admin keeps `/support-bundles` and `/support-bundles/create`, gains `/support-bundles/:uid` viewer and `/support-bundles/recipes`; public chromeless `/support/share`.
  - Nav: org node "Support" under Administration (`navtreeimpl/admin.go`); server admin node renamed "Support" under Server admin; help-menu entry kept when toggle off.
  - All strings via `t()`/`Trans` and `make i18n-extract`; e2e selectors via `@grafana/e2e-selectors`.
- **Rationale**: AGENTS.md patterns (RTK Query, function components, `useStyles2`). Frontend and backend land in separate PRs.

## R-21 Testing strategy

- **Decision**:
  - Go unit tests per package (table tests for redaction, guard, JCS, signature, filtering, scope authorisation matrix); `testing/synctest` for TTLs, reconciler ticks, scheduler and timeouts (AGENTS.md: no sleeps).
  - `TestIntegration*` for SQL stores (share link limit, publisher uniqueness, run duplicate check, org deletion) across the DB matrix.
  - API tests with `webtest`/`httptest` for the org-isolation matrix (org admin A vs bundles of org B / instance) and the legacy script compatibility (SC-008).
  - Frontend: Jest + RTL per `frontend-testing-strategy`; one Playwright spec for create → view → share → open signed-out → revoke.
