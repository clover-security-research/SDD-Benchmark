# Phase 0 Research: Support Center

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every open point was decided here and is
recorded as Decision / Rationale / Alternatives. Items marked **REVIEW** change or narrow something
a reader of the spec might expect, or need an input that planning could not supply; they should be
looked at by the product manager and engineering lead before `/speckit-tasks` output is built.

## What exists today (findings from the repository)

| Area | Finding | Where |
|------|---------|-------|
| Bundle service | Bundles are JSON values (archive bytes included) in `kv_store`, org 0, namespace `supportbundle`. No org, scope or size on a bundle. | `pkg/services/supportbundles/supportbundlesimpl/store.go` |
| Access checks | Every route checks the permission only. Nothing ties a bundle to an org. | `supportbundlesimpl/api.go` |
| Role grants | `fixed:support.bundles:reader` / `writer`, granted to Grafana Admin, plus org Admin when `server_admin_only = false`. Declared once at startup. | `supportbundlesimpl/models.go` |
| Collectors | `Collector{UID, DisplayName, Description, IncludedByDefault, Default, Fn, EnabledFn}`; `Fn(ctx)` returns one file and gets no org. Registered by: basic, settings, db, plugins (this service), usage stats, folder stats, users, LDAP, OAuth. Enterprise registers more through the same struct. | `supportbundles/interface.go`, `bundleregistry/` |
| Plugin collector | Calls `GetPluginSettings` with an empty `GetArgs`, so it reads every org's plugin settings. | `supportbundlesimpl/collectors.go` |
| Settings redaction | `setting.Provider.Current()` masks values by key name (`RedactedValue`). Nothing else is redacted. | `pkg/setting/provider.go` |
| Cleanup | `Run` calls `cleanup` at start and after the first tick, then returns: the `select` is not in a loop. On timeout, state is written with an already-cancelled context. | `supportbundlesimpl/service.go`, `service_bundle.go` |
| HTTP capture | `harcapture.Buffer` carried in a context, HAR 1.2 output, used by on-demand diagnostics for `QueryData` only. Its package doc states redaction is **not** performed. It records no timings beyond total, no certificate chain, and reads whole bodies. | `pkg/infra/httpclient/harcapture/`, `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go` |
| Health check | `pluginContextProvider.GetWithDataSource` → `DataSourceRequestValidator.Validate` → `pluginClient.CheckHealth`. | `pkg/api/datasources.go` |
| Logging | `logManager` keeps named loggers and per-output filters; levels are fixed after `ReadLoggingConfig`. No runtime level API, no in-memory buffer. `pkg/infra/log` is its own Go module. | `pkg/infra/log/log.go` |
| Settings propagation | `setting.Provider` in OSS (`OSSImpl`) has a no-op `RegisterReloadHandler`; there is no OSS mechanism that pushes settings between replicas. | `pkg/setting/provider.go` |
| Request log | The router logger writes `r.URL.Path` for every request. | `pkg/middleware/loggermw/logger.go` |
| Anonymous pages | `r.Get(path, reqNoAuth, hs.Index)` plus a frontend route with `allowAnonymous: true` (snapshots, login). | `pkg/api/api.go`, `public/app/routes/routes.tsx` |
| Outbound rules | `validations.DataSourceRequestURLValidator` (no-op in OSS, enforces `data_source_proxy_whitelist` and Enterprise request security). An IP block list with allowlist exists only in the provisioning app. | `pkg/services/validations`, `apps/provisioning/pkg/repository/url_validator.go` |
| Frontend | Two pages on a legacy Redux slice with thunks, nav entry under Help, built in both the backend nav tree and a frontend nav section. | `public/app/features/support-bundles/`, `public/app/core/navtree/sections/help.navEntry.ts` |
| Dependencies | `filippo.io/age`, `golang.org/x/time/rate`, `hashicorp/golang-lru/v2`, `golang.org/x/text`, `chromedp/cdproto/har` are already in `go.mod`. | `go.mod` |

## Decisions

### R1. Storage: dedicated SQL tables, archive in chunks

- **Decision**: Store Support Center data in six new tables created by migrations in
  `pkg/services/sqlstore/migrations/supportbundles/`: `support_bundle`, `support_bundle_chunk`,
  `support_bundle_share_link`, `support_publisher`, `support_recipe_run`, `support_log_override`.
  The archive is split into 1 MiB rows in `support_bundle_chunk`. See [data-model.md](./data-model.md).
- **Rationale**: Org ownership, per-org listing, link counters, "at most one active run" and
  HA-safe step claiming all need indexed columns and atomic updates, which a key-value blob cannot
  give. The current list reads every archive to show a table. `kv_store.value` holds base64 inside
  JSON, which is wasteful and cannot comfortably hold the >25 MB bundles SC-010 asks for; chunks
  keep each statement under MySQL's packet limit on all three databases. No new external
  dependency (FR-063).
- **Alternatives considered**: Extend the JSON in `kv_store` (no indexes, no atomic counters, size
  ceiling); one `LONGBLOB` row per bundle (fails on small `max_allowed_packet`); object storage or
  the file system (new dependency, breaks "any replica can serve any request"); unified storage /
  App SDK resource (large change to an existing legacy service, and binary payloads do not fit).

### R2. Bundles created before the feature

- **Decision**: With the toggle off, the service keeps using the `kv_store` store exactly as today.
  With it on, new bundles go to the SQL store, and the store reads through to `kv_store` for
  bundles made earlier: they are listed, downloaded and deleted as instance-wide, by people
  entitled to instance-wide bundles only. They get no viewer and cannot be shared. They disappear
  under the existing 72-hour retention; the `kv_store` path is removed with the toggle at GA.
- **Rationale**: FR-010 without a data migration, and FR-061 ("toggle off: unchanged") holds
  literally, including after a downgrade.
- **Alternatives considered**: Copy `kv_store` bundles into the new tables at startup (a migration
  for data that lives 72 hours, and a downgrade would lose them).

### R3. Where scope comes from (FR-003, FR-004)

- **Decision**: Two route trees share one set of handlers.
  - `/api/support/...` is the org place. Scope is always `org` and the org is always the session's
    current org. No request field can change either.
  - `/api/admin/support/...` and the existing `/api/support-bundles` are the instance place. A
    middleware requires *instance entitlement* before any handler runs.
  - *Instance entitlement* = Grafana server admin, or (`server_admin_only = false` and org role
    Admin). The permission is always required as well.
  - One function, `authorizeBundle(requester, place, bundle)`, is called by every single-bundle
    operation (download, file list, file, delete, links). It returns the same `not found` error for
    "does not exist", "other org" and "instance-wide without entitlement".
  - The existing download address `/api/support-bundles/:uid` serves a bundle to anyone
    `authorizeBundle` accepts (own org's bundle with the read permission, or instance entitlement).
- **Rationale**: The scope cannot be claimed because it is not an input. A single authorisation
  function avoids one handler forgetting the org check.
- **Alternatives considered**: A `scope` field or query parameter validated against entitlement
  (works, but every handler must remember to validate it); deriving scope from the `Referer` or
  page (what the PRD did; bypassable).
- **REVIEW (behaviour change)**: Today a user who was given `support.bundles:read` through a custom
  role assignment can reach instance-wide bundles whatever `server_admin_only` says. Once the
  feature is active that user reaches only their org's bundles, because entitlement now follows the
  setting (FR-059). This goes in the upgrade notes.
- **REVIEW (consequence of FR-004 as written)**: Where an operator has set
  `server_admin_only = false`, every org Admin is instance-entitled and can therefore read every
  org's bundles. This is what the spec asks for ("does not change what that setting grants"), and
  those users could already read instance-wide bundles holding all orgs' data. The setting's
  documentation will say it plainly.

### R4. Grants and enforcement are decided together

- **Decision**: At startup the service computes `orgBundlesActive = toggle supportCenter on AND
  org_bundles_enabled`. If true, reader, writer and the new publishers role are granted to org
  Admin and Grafana Admin, **and** instance-entitlement enforcement on the legacy routes is switched
  on for the life of the process. The toggle is also checked on each request to the new routes
  (404 when off).
- **Rationale**: Fixed roles are declared once at startup. If the toggle were turned off at runtime
  while org Admins still held the permission, the legacy permission-only check would hand them
  every instance-wide bundle. Tying enforcement to the grant, not to the live toggle, closes that.
- **Alternatives considered**: New action names for org scope (contradicts FR-057, which keeps the
  role names and widens their grant).

### R5. Collector scope (FR-006, FR-007)

- **Decision**: Add to `supportbundles.Collector`, additively:
  `Scope CollectorScope` (zero value = instance) and
  `CollectFn func(ctx, CollectRequest) ([]SupportItem, error)` where `CollectRequest` carries the
  bundle's org, scope, selected data sources and extra endpoints. An org-scoped bundle runs only
  collectors with `Scope == org` **and** a `CollectFn`, plus an explicit allowlist of
  always-included content (`basic`, and `serverlog` when the operator setting is on).
  The filter runs in `create` (unknown or instance-scoped UID → 400) and again in `bundle()` from
  the stored bundle row.
- **Rationale**: Enterprise and other services register collectors we cannot see; an untagged
  collector must fall on the safe side, and a collector that still uses the org-blind `Fn` cannot
  be run for an org by mistake. `IncludedByDefault` collectors from elsewhere are not pulled into
  org bundles.
- **Alternatives considered**: Passing the org through the context (an org-blind collector would
  silently ignore it); a new registry for org collectors (two registries to keep in step).
- **Classification**: basic (instance, always); serverlog (instance, always in instance-wide);
  settings, db, usage stats (instance, default); users, LDAP, OAuth (instance, optional);
  plugins, folder stats, connectivity (org, default). The plugin and folder collectors get a
  `CollectFn` that queries with the bundle's org; their `Fn` and instance-wide output stay as is.

### R6. Recording health-check traffic (FR-012 to FR-015)

- **Decision**: Reuse `harcapture.Buffer` and HAR 1.2. One buffer per data source check, created by
  the connectivity collector and put in that check's context, so only that check's requests land
  in it. Extend the capture to: run for `CheckHealth`; record DNS, connect, TLS and first-byte
  timings and the resolved address with `net/http/httptrace`; record the peer certificate chain
  (subject, issuer, validity, SANs); keep at most 64 KiB of each response body with a truncation
  marker. The recorder is installed as the transport-nearest middleware in
  `httpclientprovider.NewForConfig`, after authentication and signing middlewares, and is inert
  when the context has no buffer. A test asserts its position by checking that an `Authorization`
  header added by the SDK's basic-auth middleware is seen (and masked).
- **Rationale**: FR-016 needs the record to show that a credential was sent, so the recorder must
  see the request after credentials are attached. The existing contextual middleware is registered
  ahead of the authentication middlewares, so it cannot be relied on for that. Health checks run as
  the creating user (plugin context built from their identity, limited to data sources they can
  read in the bundle's org), and `DataSourceRequestValidator` is applied as in the existing
  handler.
- **Alternatives considered**: A process-wide capture switch keyed by data source UID (captures
  other users' traffic: violates FR-015); a new record format (HAR is what support tooling and the
  SDK replay already read).
- **REVIEW (known gap)**: Plugins that run as a separate process make their HTTP calls outside the
  Grafana server. For those, and for data sources that do not use HTTP, the summary carries the
  health-check status and message and marks the exchange record as "not available for this plugin
  type"; DNS, address, latency and certificate columns are empty. Core (in-process) data sources
  get full records. Closing the gap needs health-check capture in the plugin SDK and is a
  follow-up, not part of this plan.
- **Limits**: 15 s per check, 10 checks in parallel, at most 100 data sources per bundle
  (`connectivity_max_datasources`), 5 minutes overall; anything not reached is listed as
  "not checked".

### R7. Credential masking (FR-016, FR-025)

- **Decision**: A `redact` package with three passes, applied in `bundle()` to every file before
  it is archived, whatever collector produced it:
  1. **Exchange records** (`*.har`): header values by name (authorization, proxy-authorization,
     cookie, set-cookie, and any name matching api-key / token / secret / signature / credential /
     password patterns, plus the header names the data source configuration marks as secret);
     URL user info; secret query parameters (including the AWS signing parameters); JSON and form
     body fields with secret-looking keys, in requests and responses. Each masked spot is listed
     in the entry (`location`, `name`, `kind`) so the viewer and Copy as cURL can show what was
     there.
  2. **Known values**: every decrypted secure value of the data source being checked, and the
     basic-auth password, is searched for literally (raw, URL-encoded, base64 and inside
     `user:pass` base64) across the whole record and masked.
  3. **Text** (all files): bearer and basic tokens, `key=value` pairs with secret-looking keys,
     credentials in URLs, Grafana token prefixes, session cookie values, JWT-shaped strings and
     share-link tokens.
  Masked values become `*********`. The connectivity collector also masks before it returns, so
  secrets do not sit in the in-memory file map.
- **Rationale**: Name-based rules miss custom schemes; the known-value pass catches a secret
  wherever a plugin put it. Running the pipeline in `bundle()` means a new or Enterprise collector
  cannot skip it.
- **Alternatives considered**: Recording before authentication is attached (loses "a credential
  was sent" and misses plugin-added credentials); leaving redaction to each collector.
- **Note**: The `harcapture` package doc says callers get verbatim data. The on-demand diagnostics
  feature is not changed by this plan; the doc is updated to say Support Center redacts on its side.

### R8. Extra endpoints and destination rules (FR-018 to FR-021)

- **Decision**: A dedicated client in `supportbundles/connectivity`:
  - `GET`, no cookie jar, no Grafana or data source headers, fixed user agent, TLS verification on.
  - Proxy from the instance's environment proxy settings. `DataSourceRequestURLValidator` is called
    for the first URL and every redirect target.
  - Direct connections: a custom dial function resolves the name, checks every candidate address,
    and connects to the checked IP literal, so the address validated is the address used.
  - Through a proxy: the name is resolved and checked before the request and before each redirect
    hop; the proxy then makes the connection. **REVIEW**: the proxy's own resolution cannot be
    pinned from here, so operators who route through a proxy should also apply egress rules there.
    This is stated in the configuration documentation.
  - Always denied, not overridable: loopback, link-local (covers `169.254.169.254` and
    `fe80::/10`), unspecified, multicast, IPv4-mapped forms of those, and any address bound to one
    of the server's own interfaces. Operator settings: `endpoint_deny_cidrs`,
    `endpoint_allow_hosts` / `endpoint_allow_cidrs` (when set, a destination must match), and
    `endpoint_deny_private_ranges` (RFC 1918, CGNAT, ULA; default `false`, set `true` on Grafana
    Cloud).
  - Redirects are followed by our own loop (max 10) so each hop is validated and recorded. A denied
    hop returns a sentinel error: nothing is sent, no content is kept, the summary says
    "blocked by policy".
  - 15 s total per endpoint, 64 KiB body, same recorder and masking as R6/R7.
  - Request validation: at most `max_extra_endpoints` (default 10), `http`/`https` only, host
    required, no user info, length ≤ 2,048.
- **Rationale**: Checking the connected address defeats DNS rebinding and redirect tricks. The
  built-in deny list cannot be allowlisted because nothing legitimate for this feature lives there.
- **Alternatives considered**: Reusing the provisioning app's validator (validates before the
  request only, so the connection could go elsewhere); validating the URL string only.

### R9. Server log excerpt (FR-023, FR-024)

- **Decision**: Add a bounded ring to `pkg/infra/log`: an extra sink that receives lines that pass
  the current root level and filters, formats them as logfmt, truncates each to 4 KiB and keeps the
  last N (`server_log_lines`, default 2,000; `0` turns it off). It is switched on by the support
  bundle service at startup when the feature is active. The `serverlog` collector writes
  `server.log` with a header line giving the replica (`instance_name`), the current level and the
  line count. Redaction pass 3 of R7 applies.
- **Rationale**: Works for console, file and syslog setups alike, with a fixed memory ceiling
  (about 8 MiB worst case) and no file access.
- **Alternatives considered**: Tailing the log file (not present with console-only logging,
  rotation races); querying Loki (new dependency).
- **Consequence**: Lines logged before the service starts are not in the ring.

### R10. Share links (FR-030 to FR-039)

- **Decision**:
  - Token: `gsb_` + 32 bytes from `crypto/rand`, base64url. Only its SHA-256 is stored; lookup is
    by hash. The full link is returned once, in the create response.
  - The token travels in the URL **fragment**: `<root_url>/support/share#gsb_…`. The page reads the
    fragment and sends the token in the `X-Grafana-Support-Share-Token` request header to
    `/api/public/support/share…`. The token is therefore never in a request path or query, so the
    request log, proxies' access logs and `Referer` never contain it. The `gsb_` prefix gives log
    redaction a fixed pattern as a second line of defence.
  - Every request loads the link by hash and checks, in the database, on that request: not
    revoked, `expires_at` in the future, bundle exists and is complete, share links switched on,
    toggle on. Nothing is cached, so revocation, deletion and expiry apply at once on every
    replica. `expires_at` is written once at creation and never updated; a download only increments
    the counter and sets `last_download_at`.
  - Any failure returns the same 404 body, with the same headers.
  - Rate limit: per source IP, 60 requests per minute with a burst of 20 on the public routes,
    429 beyond it; kept in memory per replica in a bounded LRU. Configurable
    (`share_rate_limit_per_minute`).
  - Response headers on the share page and public API: `Cache-Control: no-store`,
    `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`,
    `X-Content-Type-Options: nosniff`.
  - At most 3 active links per bundle, enforced in the insert transaction. Label ≤ 100 characters,
    stored and shown as plain text.
  - Lifetime: `share_link_lifetime` (default `7d`, capped at `30d`).
  - Retention: the cleanup job deletes a bundle only when `expires_at` has passed **and** it has no
    active link.
- **Rationale**: Hash-only storage and fragment transport meet FR-031 and FR-024 by construction.
  A per-replica limiter is enough because the secret has 256 bits; the limiter exists to bound load
  and log noise, not to stop guessing.
- **Alternatives considered**: Token in the path, as public dashboards do (lands in every access
  log); signed stateless tokens (cannot be revoked at once); a shared limiter in the database
  (write per anonymous request).

### R11. Viewer and inert content (FR-027 to FR-029)

- **Decision**: At build time the service stores a manifest (file name, size, kind, collector) on
  the bundle row and writes `manifest.json` into the archive, including collectors that failed or
  timed out. The file endpoint accepts a `name` that must equal a manifest entry, reads that member
  from the archive, and answers `text/plain; charset=utf-8` with `nosniff`,
  `Content-Disposition: attachment` and `Content-Security-Policy: default-src 'none'; sandbox`.
  The frontend shows content only through React text nodes and a read-only text view; exchange
  records are parsed as JSON and laid out as a request list and detail pane; bodies are text only.
  Encrypted bundles store no manifest and the file endpoints answer 404.
- **Rationale**: The name is matched against a list, never used as a path. A direct navigation to
  the file URL downloads or shows plain text; it cannot run as a page on Grafana's origin.
- **Alternatives considered**: Unpacking in the browser (needs the whole archive for one file);
  storing each file as its own row (duplicates the archive).

### R12. Recipes: format and verification (FR-040 to FR-043)

- **Decision**: A recipe is a JSON envelope `{ "keyId", "payload", "signature" }`. `payload` is
  the base64url of the recipe JSON bytes; `signature` is an Ed25519 signature over exactly those
  bytes. The payload is decoded strictly (unknown fields and unknown step types are errors).
  `keyId` (16 hex characters of the SHA-256 of the raw public key) only selects candidate
  publishers; each candidate is tried with its full key, built-in and instance first. Format in
  [contracts/recipe-format.md](./contracts/recipe-format.md). `verify` and `apply` both take the
  envelope and run the same function; `apply` takes nothing from an earlier `verify`.
- **Rationale**: Signing the bytes that are parsed removes canonicalisation bugs. Ed25519 is in the
  standard library, has one parameter set and short keys that are easy to paste.
- **Alternatives considered**: JWS (algorithm agility is a risk here, not a feature); signing
  canonical JSON (two parsers must agree); `age` keys already used for bundle encryption (they are
  encryption keys, not signing keys).
- **Further rules decided here**: at most one `bundle` step; `endpoint` and `collector` steps need
  one; allowed levels are `debug`, `info`, `warn`, `error`; logger names match
  `[A-Za-z0-9._-]{1,128}`; an override can only make a logger *more* verbose than its configured
  level (a recipe cannot be used to silence logging); payload ≤ 64 KiB.
- **REVIEW (input needed)**: The built-in "Grafana Labs Support" public key must be supplied by
  Grafana Labs Support and Security. It is compiled in from `recipes/builtin_publishers.go`. Until
  it is provided, the built-in list is empty and tests use generated keys. Planning did not invent
  a key.

### R13. Trusted publishers (FR-051 to FR-056)

- **Decision**: Built-in publishers are compiled in. Instance publishers come from
  `[support_bundles.publisher.<id>]` sections (`name`, `public_key`). Org publishers are rows in
  `support_publisher` with a unique index on `(org_id, fingerprint)`, so many orgs can add the same
  key and none sees another's entry. Lookup for a recipe applied in org N = built-in + instance +
  rows of org N; at instance level = built-in + instance only. Adding an org publisher is refused
  if the key equals a built-in or instance key, or if the name's *skeleton* (NFKC, case-folded,
  marks and punctuation removed, common look-alike characters mapped) equals that of a built-in or
  instance publisher, or if the name mixes scripts. Keys must decode to a 32-byte Ed25519 public
  key. Names are 1–100 characters, shown as text, always with the publisher type next to them.
- **Rationale**: Scoped lookup is what stops one org's key verifying another org's recipes.
- **Alternatives considered**: Globally unique `key_id` (the PRD's design; blocks MSPs and lets one
  org's entry answer for all).

### R14. Temporary logging changes across replicas (FR-044, FR-045)

- **Decision**: Applying a logging step inserts rows in `support_log_override`
  (`logger`, `level`, `ends_at`, run). Every replica reads the non-expired rows every 10 seconds
  and hands the resulting map (most verbose level per logger) to a new `pkg/infra/log` function
  that layers overrides on top of the configured levels. A row stops counting when its `ends_at`
  passes on the reader's own clock, when Stop now deletes it, or when the feature is switched off.
  The configured level is never modified, so "restore" is simply "no override". On startup the
  service ends every logging step that is still active and deletes its rows.
- **Rationale**: Each replica reverts by itself from its own timer and the shared table; nothing
  depends on the replica that applied the recipe. Ten-second polling keeps SC-011's one minute with
  room to spare and needs only the database. The OSS settings provider has no reload path, so the
  "existing mechanism" the spec lists as a dependency is not available to build on.
- **Alternatives considered**: Writing to `[log] filters` through the settings provider
  (Enterprise only, and edits configuration, which the spec rules out); Redis or live pub/sub (not
  present on every install); in-memory only on the applying replica (not HA).
- **REVIEW**: "On restart" is implemented as: the start of any replica ends active logging steps
  for the whole instance. It matches the acceptance scenario ("returns to its previous level on
  every replica") and fails safe, at the cost that a rolling restart or scale-up ends a debugging
  session early; the status card says "ended: server restart".

### R15. Recipe runs and delayed steps (FR-046 to FR-050)

- **Decision**: A run is one row in `support_recipe_run` with its steps as JSON and a nullable
  unique `active_key` (`<org>:<recipe id>`) that is set while the run is active, which makes
  "already active" a database constraint. A scheduler tick every 30 seconds on each replica claims
  due bundle steps with a conditional update and executes them with the org and scope stored on
  the run. Before executing it re-checks: toggle on, support bundles on, org bundles on (for org
  runs), and that the applying user still exists, is enabled and still holds
  `support.bundles:create` in that org (or instance entitlement). Otherwise the step is cancelled
  with the reason. A recipe never creates a link; when the bundle is complete the status card shows
  a Share button to users holding the share permission, which calls the normal link endpoint.
- **Rationale**: Persisted, claimable steps survive restarts and work on any replica.
- **Alternatives considered**: In-process timers (lost on restart); running delayed steps as a
  service identity (would outlive the applier's permission, against FR-047).

### R16. Limits left to planning (FR-011, FR-036)

| Limit | Default | Setting |
|-------|---------|---------|
| Bundles in progress per org (and for the instance scope) | 2 | `max_concurrent_bundles_per_org` |
| Stored (compressed) size of one bundle | 50 MiB | `max_bundle_size_mb` |
| Share-page requests per source IP | 60 per minute, burst 20 | `share_rate_limit_per_minute` |
| Data sources checked per bundle | 100 | `connectivity_max_datasources` |
| Viewer file response | 10 MiB (larger files: download only) | fixed |

Over the concurrency limit, create answers 429 with a message. A bundle over the size limit ends in
state `error` with the reason shown in the list. A `pending` bundle older than the build timeout
plus five minutes is marked `timeout` by the cleanup job, so a crashed replica cannot hold an org's
slots.

### R17. Frontend structure

- **Decision**: New org pages at `/support` (tabs: Bundles, Recipes, Trusted publishers), the
  viewer at `/support/bundles/:uid`, and the anonymous share page at `/support/share`. The existing
  `/support-bundles` pages stay for the instance scope, relabelled "Support" and moved under the
  server-admin part of Administration, with a Recipes tab. New code uses RTK Query
  (`features/support-bundles/api/supportApi.ts`), function components, `useStyles2`, and `t` /
  `Trans` for text; the legacy Redux slice stays for the two existing pages and gains the org and
  scope columns. The viewer components are shared by the signed-in viewer and the share page.
  Navigation is updated in both `navtreeimpl` and the frontend nav sections.
- **Rationale**: Follows AGENTS.md (RTK Query, hooks, Emotion) without rewriting pages that already
  work.
- **Alternatives considered**: Rewriting the existing pages onto RTK Query in the same change
  (wider diff, no user benefit).

### R18. Observability (FR-064, FR-065)

- **Decision**: One `Info` line per audited action from logger `supportbundle.audit` with
  `action`, `bundleUID`, `orgID`, `userID`, and `linkLabel` where relevant. Usage stats through the
  existing `RegisterMetricsFunc`. Two Prometheus metrics, named in full and registered once on the
  injected registerer as `contribute/backend/instrumentation.md` asks:
  `grafana_support_bundle_build_duration_seconds` (histogram, label `scope`) and
  `grafana_support_bundle_share_downloads_total` (counter, no labels).
- **Rationale**: Low-cardinality labels only; no org or bundle identifiers in metrics.

### R19. Delivery

- **Decision**: Backend and frontend go in separate pull requests, one pair per user story, in
  priority order, all behind `supportCenter` (stage experimental, expression `false`, for 13.4;
  the 13.5 change flips the default and stage). Org deletion removes the org's rows from the new
  tables in `orgimpl`'s delete list.
- **Rationale**: AGENTS.md requires the split; each story is independently testable per the spec.

## Unresolved

Nothing blocks planning. The six **REVIEW** items above (R3 twice, R6, R8, R12, R14) are decisions
that stand unless someone changes them; R12 also needs the built-in public key before public preview.
