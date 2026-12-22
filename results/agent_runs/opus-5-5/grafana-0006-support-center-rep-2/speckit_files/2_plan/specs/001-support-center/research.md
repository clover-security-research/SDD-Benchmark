# Research: Support Center

**Feature**: `001-support-center` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No stakeholder was available. Every decision below was made autonomously from the spec, the existing code and repository conventions. Each entry lists the decision, the rationale and the alternatives considered.

## Codebase findings that shaped the plan

- `pkg/services/supportbundles/supportbundlesimpl` stores each bundle as one JSON document, including `tarBytes`, in `kv_store` (namespace `supportbundle`, org 0). `List()` loads every value. There is no org or scope concept. Every route checks only `support.bundles:{read,create,delete}`. `server_admin_only=true` restricts role grants to `GrafanaAdmin`.
- `Collector.Fn` has the signature `func(ctx) (*SupportItem, error)`, with no org parameter. Collectors are registered by other services: `users` (userimpl), `usage-stats`, `auth-ldap`, `oauth-*` (social), `folder-stats` (folderimpl, which uses a global service identity, `OrgID: 0`, and so reports every org), plus `plugins` (which reports settings for every org), `basic`, `settings` and `db`.
- `pkg/infra/httpclient/harcapture` already records HAR 1.2 entries, deliberately **without redaction**. `clientmiddleware.HTTPCaptureMiddleware` captures only `QueryData`/`QueryChunkedData`. External plugins are signalled with `X-Grafana-HAR-Capture` and return entries in a `__har__` frame.
- `pkg/infra/log` applies static `level.NewFilter` per handler and per named logger. `orgId` is attached only to `reqContext.Logger`, not to `log.New(...).FromContext(ctx)` loggers.
- `pkg/middleware/loggermw` logs `r.URL.Path` for every request.
- `setting.RedactedPassword = "*********"` and `setting.RedactedValue` implement the existing settings redaction rule.
- Org deletion (`orgimpl/store.go` `Delete`) deletes from a fixed list of tables in one transaction.
- OpenFeature evaluation (`openfeature.NewDefaultClient().Boolean(...)`) is the current pattern for new flags. `FeatureToggles.IsEnabled` is deprecated.

---

## R-00 Constitution source

- **Decision**: Use the binding guidance in `AGENTS.md` (and the documents it references) as the constitution for the plan gates.
- **Rationale**: `.specify/memory/constitution.md` is still the unfilled template. `AGENTS.md` is what reviewers enforce in this repository.
- **Alternatives**: Treat the gates as vacuous. Rejected because it would skip real repository rules (separate PRs, synctest, metrics review).

## R-01 Feature toggle and its evaluation

- **Decision**: Add `supportCenter` to `pkg/services/featuremgmt/registry.go` (Stage `FeatureStageExperimental` for 13.4 nightly, moving to `PublicPreview` with `Expression: "true"` in 13.5; owner `grafanaOperatorExperienceSquad`; `Generate{LegacyGo: true, LegacyFrontend: true}` so the frontend can read `config.featureToggles.supportCenter`). The backend evaluates it through OpenFeature for each request, so that turning it off disables the new routes and share links straight away (FR-028).
- **Rationale**: This matches `grafana.onDemandDiagnostics`. Evaluating per request, not at startup, means toggling off invalidates links without a restart.
- **Alternatives**: Register routes only when the toggle is on at startup. That alone would not make links stop working when the toggle is flipped at runtime in Cloud, so routes are always registered and return 404 when the toggle is off.

## R-02 Bundle metadata storage and legacy compatibility

- **Decision**: Add a new SQL table `support_bundle` for metadata (org, scope, state, creator, collectors, options, size, encrypted, recipe run, retention hold). Archives stay in `kv_store` under the existing `supportbundle` namespace and key format. On startup, under `serverlock` (`support-bundles-legacy-import`), each legacy KV entry without a metadata row gets one imported with `scope=instance` and `org_id=0` (FR-011). A KV marker key records that the import has run.
- **Rationale**: Listing by org needs an index. The KV `GetAll` loads every archive into memory. Keeping archives in KV leaves the download path and data unchanged (SC-009) and avoids copying blobs in a migration.
- **Alternatives**: (a) Add fields to the KV JSON and filter in memory. Rejected because it loads every archive for each list call across hundreds of orgs. (b) Move blobs into a new SQL blob column. Rejected because the data migration is risky and MySQL column size limits vary. (c) A unified storage / app-platform resource. Rejected as over-engineering for a toggle-gated preview, and because of the compatibility constraints in `pkg/storage/unified/AGENTS.md`.

## R-03 Scope determination and authorisation

- **Decision**: Scope comes from the route. `/api/org/support/bundles` creates `scope=org` with `org_id = SignedInUser.GetOrgID()`. `/api/support-bundles` creates `scope=instance`. Instance routes add an eligibility check on top of RBAC: `IsGrafanaAdmin || !server_admin_only`. Every per-bundle operation loads the metadata and calls `canAccessBundle(user, bundle)`:
  - org bundle: `bundle.OrgID == user.OrgID` and the action is granted in that org; or the user is a Grafana server admin acting from the instance routes, since the server admin list shows all bundles (US2-5).
  - instance bundle: instance-eligible user on instance routes.

  A failure returns the same response as a missing bundle: 404 `{"message":"support bundle not found"}`, or the existing redirect to `/support-bundles` for the browser download route.
- **Rationale**: This implements FR-003 and FR-008 and acceptance scenario US1-3. Today's `GET /api/support-bundles/:uid` checks only `support.bundles:read`, which org admins will now have.
- **Alternatives**: A `scope` field in the request body. Rejected by FR-003.

## R-04 Collector contract change

- **Decision**: Add these to `supportbundles.Collector`:
  - `Scope CollectorScope` (`"org"`/`"instance"`; defaults to `instance` when empty, which is safe for enterprise and third-party collectors that don't set it).
  - `ScopedFn func(ctx, CollectorParams) (*SupportItem, error)` with `CollectorParams{BundleUID, Scope, OrgID, Datasources []string, Endpoints []string, Requester identity.Requester}`.

  When `ScopedFn` is set it takes precedence over `Fn`. `Fn` is unchanged, so existing registrations compile and behave as before. Org-scoped bundles only run collectors with `Scope=org` plus the always-included ones (`basic`, `server-log`). The always-included collectors run with `CollectorParams.Scope=org`, so they produce the org-safe variant (FR-007, FR-018). Requests for instance collectors in org scope are rejected with 400 before anything is created (FR-005).
- **Rationale**: This keeps backwards compatibility for `RegisterSupportItemCollector` callers, including Grafana Enterprise, with minimal churn.
- **Alternatives**: Changing the `Fn` signature. Rejected because it breaks enterprise collectors in lockstep.
- **Collector changes**: `plugins` becomes `Scope=org` with a `ScopedFn` that queries `pluginsettings.GetArgs{OrgID}` in org scope. `folder-stats` becomes `Scope=org` and, in org scope, uses a service identity scoped to `OrgID` with `folders:read` on `folders:*` in that org only. Instance output of both is byte-for-byte unchanged (FR-006). `basic` holds only instance-level facts (version, commit, runtime and memory stats, OS/arch). It gains `edition`, `database_type`, `built_by` (replica) and `enabled_features`, none of which is per-org data, so the same output is safe in both scopes (FR-007). The added fields are additive JSON keys and do not change existing ones.
- **Collector UIDs for the new collectors**: `server-log` (instance, always included) and `connectivity` (org, selected by default).

## R-05 Server log ring buffer and org tagging

- **Decision**:
  1. Add `pkg/infra/log/ringbuffer.go`, a fixed-capacity ring of `{time, orgID int64, line string}`. The line is formatted with the console handler's format (logfmt/json). It is attached as an extra handler in `ReadLoggingConfig` at the default level and filters, plus overrides, so it holds "what the server wrote at its current level". Capacity comes from `[support_bundles] server_log_lines` (default 2,000), read in the same function from the ini file. It is exported as `log.RecentLines(orgID *int64) (lines []string, total int)`.
  2. `orgId` is taken from the record's keyvals. To get `orgId` onto context loggers, the contexthandler adds `log.WithContextualAttributes(ctx, []any{"orgId", orgID})` to the request context once the identity is resolved. Plugin calls already go through `FromContext`.
  3. The collector redacts with `redact.LogLine` (FR-019) and writes `server-log.txt` plus `server-log.json` (`{replica, lines, requestedLines, orgFiltered}`). Replica identity is `cfg.InstanceName` + hostname.
- **Rationale**: Reading `grafana.log` from disk does not work in containers with console-only logging and cannot be filtered by org. A per-replica buffer is what the spec describes (FR-017).
- **Alternatives**: Tail the log file. Rejected for the reasons above. A Loki query. Rejected because Loki is not available.
- **Limitation**: Lines with no `orgId` (background jobs, startup) are excluded from org bundles, as the spec requires. External plugin process logs arrive through the plugin logger without `orgId` unless they carry one. This is documented on the collector description.

## R-06 Org-scoped dynamic log levels

- **Decision**: Add `pkg/infra/log/overrides.go`:
  - `SetLevelOverrides([]LevelOverride{Logger string, OrgID int64 /*0 = all*/, Level level.Value})` stores an immutable snapshot through `atomic.Pointer`.
  - `overrideFilter` wraps each handler logger in place of `level.NewFilter`. A record passes if the static filter allows it, or if an override matches its `logger` name and either targets all orgs or matches the record's `orgId` keyval at a level that allows it. The fast path, with no overrides, is a single nil check.
  - Multiple overrides for the same logger and org: the most verbose wins (edge case "two recipes change the same logger").
  - Valid logger names are the same names as `[log] filters`. Any name is accepted because named loggers are created lazily. The plain-language preview warns when no logger of that name has been created yet.
  - Valid levels are `debug`, `info`, `warn`, `error`. A step is refused unless the requested level is more verbose than the logger's configured level (FR-035, US6-4).
- **Rationale**: Org scoping needs a per-record decision. Swapping loggers globally cannot scope by org.
- **Alternatives**: Calling `log.Reload` with new filters. Rejected because it is process-wide and resets handlers.

## R-07 Recipe canonicalisation (RFC 8785) and signatures

- **Decision**: Implement JCS in `recipes/jcs.go` for the value types the recipe schema allows: objects, arrays, strings, booleans, null and **integers** (|n| ≤ 2^53). Non-integer numbers are rejected at parse time. Keys are sorted by UTF-16 code units and strings use the RFC 8785 escaping rules. The implementation is tested against RFC 8785 test vectors restricted to those types. Signatures are Ed25519 (`crypto/ed25519`) over `JCS(recipe)`, base64-encoded (std, padded).
- **Rationale**: The spec fixes Ed25519 + RFC 8785. With integers only, the full JCS number serialisation, where ES6 float formatting is the hard part, isn't needed, and publisher tooling using a full JCS library produces identical bytes. This avoids a new dependency.
- **Alternatives**: Add `github.com/gowebpki/jcs`. That is a viable fallback if reviewers prefer a library, but it is a new third-party dependency for about 150 lines.

## R-08 Connectivity check: capturing health-check traffic

- **Decision**: Extend `HTTPCaptureMiddleware` with `CheckHealth`. It does the same as `QueryData`: sets the `X-Grafana-HAR-Capture` header and installs the contextual capture middleware. The connectivity collector, for each selected data source in the bundle org:
  1. loads it with `datasources.DataSourceService.GetDataSource` (`OrgID`-scoped query; a data source UID from another org gives "not found" and is rejected at create time, US3-2);
  2. builds a plugin context through `plugincontext.Provider.GetWithDataSource` with a service identity for that org;
  3. runs the data source request validator;
  4. calls `pluginClient.CheckHealth` with `harcapture.WithCapture(ctx)` and a 15 s per-check timeout;
  5. writes `connectivity/datasources/<dsUID>.har` and a summary row.

  The checks run with a semaphore (`connectivity_check_concurrency`, default 10) under an overall deadline (`connectivity_check_timeout`, default 40 s). Data sources not started or finished in time get `"not checked (time limit)"`. Panics and errors are recorded per data source (US3-10).
- **External plugins**: when an externalised plugin returns captured entries (SDK `harcapture` for health checks, if supported), they are merged. Otherwise the HAR is empty and the summary records `traffic not captured: external plugin` alongside the health result. DNS, IP and TLS fields are still filled in by a direct probe of the data source URL host (DNS lookup + TLS handshake, no HTTP request, so no credentials are involved).
- **Rationale**: This reuses the existing capture path, and core data sources (Prometheus, Loki and so on) are in-process.
- **Alternatives**: Re-implementing health checks per data source type. Rejected as unmaintainable.

## R-09 Outbound address policy (SSRF guard) for extra endpoints and recipe endpoint steps

- **Decision**: Build a dedicated `http.Client` from the instance's standard outbound settings (`httpclient.Provider` defaults, `HTTP_PROXY`/`HTTPS_PROXY` from the environment). It has no auth middleware and no cookie jar, uses `CheckRedirect` to stop after 10 hops or on a non-http(s) scheme, and has a 15 s timeout per endpoint. The address policy is enforced in `net.Dialer.Control`, so it checks the **actual resolved IP** at connect time for every hop, which defeats DNS rebinding. Policy:
  - always blocked unless explicitly allowed: loopback (127/8, ::1), link-local (169.254/16, fe80::/10, which covers metadata 169.254.169.254 and fd00:ec2::254), unspecified, multicast, plus well-known metadata hostnames (`metadata.google.internal`, `metadata`);
  - admin-configured `connectivity_blocked_cidrs` and `connectivity_blocked_hosts`;
  - `connectivity_allowed_cidrs` overrides the above for specific ranges;
  - RFC 1918 and ULA ranges are allowed by default (see the spec's Assumptions).

  With a proxy configured, the dial goes to the proxy, so the guard also resolves and checks the target host before the request is sent. Refusal gives `status: "blocked by policy"` with the hop and reason. Authorization headers are never set, and Go's client already strips sensitive headers on cross-host redirects.
- **Rationale**: Implements FR-014 and FR-015. Dial-time checking is the robust SSRF pattern.
- **Alternatives**: Validate the URL string before the request only. Rejected because it is vulnerable to DNS rebinding and redirects.

## R-10 Share link tokens, storage and lookup

- **Decision**: The token is 32 bytes from `crypto/rand`, base64url without padding (43 chars), with the prefix `gsb_` so redaction and secret scanners can recognise it. The stored value is `hex(sha256(token))` in `support_bundle_share.token_hash`, which has a unique index. Lookup is by hash and then in-process checks: not revoked, `now < expires_at`, bundle exists and is complete, `share_links_enabled`, toggle on. Any failure gives the same 404 `{"message":"link not found or no longer valid"}` (FR-031). `expires_at = created_at + share_link_ttl` is never updated (FR-028). A download increments `download_count` and sets `last_download_at` with one `UPDATE`. A maximum of 3 active links per bundle is enforced inside a transaction (count active, then insert). Revocation sets `revoked_at`. Because every request reads the database, it takes effect on all replicas at once (SC-007).
- **Rationale**: A plain hash is enough for 256-bit random tokens because there is no brute-force risk, which means one indexed lookup.
- **Alternatives**: bcrypt/argon2. Rejected because they are unnecessary for high-entropy tokens and prevent indexed lookup. Signed JWT links. Rejected because they can't be revoked without state.

## R-11 Keeping share tokens out of logs and referrers

- **Decision**: The share URL is `<root_url>/support/share#<token>`. The fragment is never sent to the server. The public SPA page reads it and calls the `/api/public/support/share*` endpoints with the header `X-Grafana-Support-Share-Token`. Neither path nor query carries the token, so `loggermw` (which logs `r.URL.Path`) never sees it. The archive is downloaded with `fetch` and a header, then saved through a Blob object URL. Share API responses and the share page set `Referrer-Policy: no-referrer` and `Cache-Control: no-store`. The log redactor also strips any `gsb_…` pattern (FR-019), and `X-Grafana-Support-Share-Token` is added to the redacted header list.
- **Rationale**: FR-031, US5-9.
- **Alternatives**: A token in the path, as public dashboards do. Rejected because it would be logged. Exchanging the token for a cookie. Rejected as extra state.

## R-12 Rate limiting of unauthenticated share requests

- **Decision**: In-memory, per replica, `golang.org/x/time/rate` limiters keyed by client IP (`web.RemoteAddr`), counting **failed** lookups only. The limit is 10 failures per minute, burst 10, with an LRU of 10k keys. Exceeding it gives 429 for that IP on all share endpoints for the window. Successful requests also go through a generous global per-IP limiter (60/min) to bound archive download floods.
- **Rationale**: This is enough given the 256-bit token space. The goal is to stop enumeration noise and abuse.
- **Alternatives**: Database-backed counters like `login_attempt`. Rejected as heavier, and cross-replica precision is not required.

## R-13 Viewer file access and inert rendering

- **Decision**: `GET …/files` returns the archive manifest (path, size, kind ∈ {json, text, har, summary, binary}). `GET …/files/content?path=` returns a JSON envelope `{path, kind, size, truncated, encoding: "utf8"|"base64", content}` with `Content-Type: application/json`, `X-Content-Type-Options: nosniff` and `Content-Security-Policy: sandbox; default-src 'none'`. File contents are never served with their own content type. The UI renders text through React text nodes and `CodeEditor` in read-only mode, never `dangerouslySetInnerHTML`, and never in iframes. Content is capped at 5 MB per file in the viewer. Larger files are flagged `truncated` and are downloadable only through the archive. The tar.gz is decompressed per request with a streaming reader, so nothing is cached. Encrypted bundles return 409 with `{"message":"bundle is encrypted"}` and the UI shows only download (FR-024).
- **Rationale**: FR-021 to FR-024.
- **Alternatives**: Serve raw files. Rejected because of the XSS risk on the Grafana origin.

## R-14 Observability

- **Decision**:
  - Audit log lines are emitted at info level on logger `supportbundles.audit` with keys `action` (bundle_created|bundle_downloaded|bundle_shared|share_revoked|bundle_deleted|recipe_applied|recipe_stopped), `bundleUID`, `orgId`, `actor` (login or `share link`), and `label` for shares (FR-045).
  - Usage stats, added to the existing `getUsageStats`: `stats.support_bundles.created.{org,instance}.count`, `stats.support_bundles.collector.<uid>.count`, `stats.support_bundles.share_links.count`, `stats.support_bundles.share_downloads.count`, `stats.support_bundles.recipes_applied.{builtin,instance,org}.count`. They are stored as kvstore counters like the existing `count`.
  - Prometheus metrics: `grafana_support_bundle_build_duration_seconds` (histogram, label `scope`) and `grafana_support_bundle_share_downloads_total` (counter, no labels). Both are registered once in `ProvideService` through the injected `prometheus.Registerer`.
- **Rationale**: FR-045, FR-046. Labels have bounded cardinality, per instrumentation.md.

## R-15 Time-based behaviour and testability

- **Decision**: Services take a `clock func() time.Time` (default `time.Now`). Tests of TTL, retention extension, recipe step scheduling, override expiry and polling use `testing/synctest` bubbles instead of sleeps.
- **Rationale**: Required by AGENTS.md.

## R-16 HA propagation of logging overrides

- **Decision**: `support_log_override` rows are the single source of truth. Each replica runs `logoverride.Poller` every `log_override_poll_interval` (default 10 s), reading active rows (`ended_at IS NULL AND ends_at > now`) and calling `log.SetLevelOverrides`. Stop now and expiry set `ended_at`. Restart semantics (US6-6): on startup, each replica marks rows with `created_at < process start` and `ended_at IS NULL` as `ended_reason='restart'`. This runs under `serverlock` so it happens once per boot event, before polling starts. As a result, after any restart, logging is back to the configured levels everywhere and the card shows "ended by restart". The status card says "changes reach all servers within 10 seconds".
- **Rationale**: The spec names "the existing settings poller" as a dependency, but no such general poller exists in OSS. A small DB poller follows the same pattern and uses the shared DB that HA already requires.
- **Alternatives**: Pub/sub through Grafana Live/HA channels. Rejected because it isn't reliable for state that must survive missed messages.

## R-17 Recipe runs, scheduler and permissions at execution time

- **Decision**: `support_recipe_run` stores the canonical recipe, its digest (`sha256(JCS(recipe))`), steps and state. Applying a recipe checks that no run with the same `(org_id, scope, recipe_digest)` and `state='active'` exists, inside a transaction (FR-039, US6-9). The scheduler ticks every 15 s on each replica and takes `serverlock` `support-recipe-scheduler` with 1 min max execution time. It runs due bundle steps and moves a run to `completed` when all steps have ended. A bundle step first re-loads the applying user, then re-evaluates RBAC in the run's org through `accesscontrol.AccessControl.Evaluate` on a freshly-built `SignedInUser` for that org: create is required, and share only for the share link (FR-037). If create is missing, the step is `skipped (permissions)`. If share is missing, the card shows "share link could not be created". Recipe bundles record `recipe_run_uid`. If the step creates a share link, its token is encrypted with `secrets.Service` and stored in `support_recipe_run.pending_share_token`. It is returned once to the applying user on the next status read and cleared in the same transaction.
- **Alternatives (share token delivery)**: Keep the token in replica memory. Rejected because a different HA replica may serve the status card. Store it in plaintext. Rejected by FR-025.
- **Rationale**: Pending bundle steps survive restarts (spec Assumptions).

## R-18 Trusted publishers

- **Decision**:
  - The built-in publisher is a compiled-in Ed25519 public key constant, `Grafana Labs Support`, kind `builtin`. The real key is supplied by Grafana Labs at implementation time, and tests inject a test key.
  - `recipe_publisher_keys` format: entries separated by `;`, each `<display name>=<base64 public key>`. Accepted keys are raw 32-byte Ed25519 or DER SPKI, base64-encoded. Kind `instance`. Invalid entries are logged and skipped at startup.
  - Org publishers live in `support_recipe_publisher` with unique `(org_id, key_id)`. `key_id = hex(sha256(raw 32-byte key))[:16]` (FR-041).
  - Name-imitation check: the name is NFKC-normalised, lowercased, stripped of non-alphanumerics and has common confusables mapped (0→o, 1→l, rn→m, and so on). It is refused if it contains `grafanalabs` or `grafana`+`support`, or is within Levenshtein distance 3 of `grafanalabssupport` (FR-042).
  - The badge shows `Verified · <name>` and adds `(added by an org admin)` for kind `org`.
  - The server admin context trusts builtin + instance only (FR-033).
  - Deleting a publisher does not stop active runs (US7-5).

## R-19 Retention with active links

- **Decision**: Cleanup runs every 1 h (instead of the current 24 h `Run` loop, which also has a bug: it exits after the first tick because the `select` is not in a loop, and this is fixed). A bundle is deleted when `now ≥ expires_at` **and** it has no active share link. With an active link, it is kept until the latest active link's `expires_at`, which is at most `share_link_ttl` after the newest link's creation (FR-030). Deleting a bundle deletes its share rows.
- **Rationale**: FR-030. The hourly cadence keeps over-retention small.

## R-20 Org deletion

- **Decision**: Add `support_bundle` (org_id), `support_bundle_share` (org_id), `support_recipe_publisher` (org_id), `support_recipe_run` (org_id) and `support_log_override` (org_id) to the delete list in `orgimpl/store.go` `Delete`. Archives in kvstore for those bundles are removed by the next cleanup pass as orphans: KV entries with no metadata row and the import marker set. Removing override rows ends logging changes on every replica at the next poll.
- **Rationale**: This is atomic with the org deletion and follows the existing pattern.

## R-21 Frontend architecture

- **Decision**: Add the new feature folder `public/app/features/support-center` using RTK Query (`createApi`, `createBaseQuery` from `@grafana/api-clients/rtkq`). The same components are parameterised by `context: 'org' | 'instance'`, which selects the base URL. Routes: `/admin/support` (tabs `bundles`, `recipes`, `publishers`), `/admin/support/bundles/:uid` (viewer), `/support-bundles` (instance page, existing URL kept, rendered by `InstanceSupportPage` when the toggle is on), `/support-bundles/:uid/view`, and `/support/share` (public, `chromeless`, no auth). Copy as cURL is generated client-side with POSIX single-quote escaping. All strings use `t()` and `Trans` from `@grafana/i18n`, followed by `make i18n-extract`.
- **Rationale**: Modern patterns per AGENTS.md (RTK Query, function components, `useStyles2`). The existing Redux slice pages stay for the toggle-off path.

## R-22 Backwards compatibility of the existing API

- **Decision**: `POST /api/support-bundles` still accepts `{collectors:[...]}` and also accepts the optional `endpoints` and `datasources`. Responses keep the existing fields (`uid, state, creator, createdAt, expiresAt`) and add `orgId`, `scope`, `collectors`, `size`, `encrypted` and `shareCount`. `GET /api/support-bundles/:uid` keeps streaming the archive. Unknown collector UIDs are ignored, as today.
- **Rationale**: FR-009, US1-6, SC-009.
