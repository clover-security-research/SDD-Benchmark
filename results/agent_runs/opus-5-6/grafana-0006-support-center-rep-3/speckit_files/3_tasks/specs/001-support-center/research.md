# Phase 0 Research: Support Center

All paths are relative to the repository root. Findings were checked against the current checkout (`13.4.0-pre`, Go 1.27.4). No open clarifications remain; items that need a human are listed at the end.

## R1. Storage: new tables, not `kv_store`

**Decision**: Four new tables (`support_bundle`, `support_bundle_share`, `support_recipe_run`, `support_publisher`) added through one new migration file. Bundles created before the feature stay in `kv_store` and are read from there as instance-wide bundles until they expire.

**Rationale**:
- Revocation, the 3-link limit, the 3-pending limit and "create once in HA" need conditional updates and unique constraints. `kvstore.Set` is read-then-write, so a concurrent download-counter write could undo a revocation, and a late build could recreate a deleted bundle.
- Token lookup needs an index across orgs.
- `pkg/infra/kvstore/sql.go` logs full values at debug level. A recipe that raises `infra.kvstore.sql` would copy bundles and recipes into the server log.
- Listing `kv_store` loads every archive into memory.

**Alternatives considered**: `kv_store` with `serverlock` (no compare-and-set; see above); App Platform resources (unsuited to archives of tens of MB, anonymous token lookup and atomic claims).

**Consequence**: `migrations.go` calls new migrations a last resort and requires `testdata/migration_ids.txt` to be regenerated deliberately by a human. This is a review gate for the backend storage PR (see Complexity Tracking in plan.md). Independently, the debug lines in `kvstore/sql.go` stop logging values.

## R2. Feature toggle

**Decision**: Register `supportCenter` with `Generate{LegacyGo: true, React: true}`, `RequiresRestart: true`, `Expression: "false"`, stage experimental. The backend evaluates it once in `ProvideService` through the OpenFeature client and keeps the result for the process lifetime.

**Rationale**: The spec fixes the name. `verifyFlagName` accepts a name without a dot only for legacy targets. Fixed-role grants are declared at startup; if the toggle could change at runtime, org admins could hold `support.bundles:*` while the old permission-only handlers were active, which would expose instance bundles. One latched value makes grants and checks agree.

**Alternatives considered**: `grafana.supportCenter` (contradicts the approved name); per-request evaluation as `contribute/feature-toggles.md` recommends (unsafe for the reason above).

13.5 changes stage to public preview with `Expression: "true"`; GA removes the toggle.

## R3. Authorization model

**Decision**: The route middleware checks that the caller holds the action in the current org. A single function, `authorizeOwner(requester, owner)`, then decides on every item and is the only path to the store for handlers:

| Item owner | Allowed when the action is held and |
|---|---|
| org N | `org_bundles_enabled` and the caller's current org is N, **or** the caller is a Grafana Admin |
| instance (org 0) | the caller is a Grafana Admin, **or** `server_admin_only = false` |

A refusal is returned as "not found". With `server_admin_only = false`, org admins keep access to instance-wide bundles but do **not** gain other orgs' org-scoped bundles.

**Rationale**: `ac.Middleware` evaluates only the current org and knows nothing about the item. Once the Admin role holds these actions, a permission check alone exposes every bundle by UID.

**Alternatives considered**: RBAC scopes per bundle (adds a resolver and scope migration for what is a single org comparison).

Grafana Admin access uses `GetIsGrafanaAdmin()`, not a role name, so service accounts and individually assigned users get org-scoped access only while `server_admin_only = true`.

## R4. Passing scope to collectors

**Decision**: Keep `CollectorFunc(ctx)`. Add `Scope` to `Collector` and a `BundleRequest` (scope, org, requester, connectivity options) carried in the context with `supportbundles.WithBundleRequest` / `BundleRequestFromContext`. An empty `Scope` is treated as `instance`.

**Rationale**: Enterprise registers collectors too; the signature stays compatible and an undeclared collector is never offered to org admins.

`plugins` passes `OrgID` to `GetPluginSettings` (0 means all orgs today) and returns an error in org scope if settings cannot be loaded; today that error is only logged. `folder-stats` sets `OrgID` and uses a requester in that org instead of `OrgID: 0` with global permissions. Both fail if no `BundleRequest` is present while Support Center is active.

## R5. Defects in existing code that must be fixed

| Defect | Where | Fix |
|---|---|---|
| `Run` cleans up at start and once more, then exits | `service.go` `Run` | Loop until the context ends |
| Timeout state is written with the already cancelled context, so bundles stay pending | `service_bundle.go` `startBundleWork` | Use a fresh context; sweep pending rows older than 20 minutes |
| Failed build sends twice on an unbuffered channel and leaks a goroutine | same | Buffered channel, single send |
| Late build can overwrite or recreate a bundle | `store.go` `Update` | `UPDATE … WHERE uid = ? AND state = 'pending'` |
| `healthCheckEndpoint` closes `resp.Body` before checking `err` and panics when an IdP is unreachable | `socialimpl/support_bundle.go` | Check `err` first |
| One collector panic fails the whole bundle | `service_bundle.go` | Recover per collector |
| A `dbCollector` query error returns the wrong `err` variable | `db_collector.go` | Return `errD` |

These fixes apply with the toggle off too, except that no new files or redaction are added there.

## R6. Recording data source traffic

**Finding**: `coreplugins.go` registers only Graphite, TestData and Grafana as in-process plugins. Prometheus, Loki, Elasticsearch, SQL and all others run as separate gRPC processes, whose HTTP calls Grafana cannot see. Plugin SDK v0.300.0 can return captured traffic, but only for `QueryData` (`backend/har_capture_middleware.go`), not `CheckHealth`. Recording in-process calls alone would leave most data sources without any evidence.

**Decision**: Three sources, all through one new recorder in `pkg/services/supportbundles/recording`:

1. **In-process plugins**: a client middleware active only for `CheckHealth` with a recorder in the context records every exchange.
2. **External plugins, own traffic**: the middleware asks for capture with the existing `X-Grafana-HAR-Capture` header and reads a reserved `__har__` member from `CheckHealthResult.JSONDetails`. The member is always removed before the result is used and passes the full redactor whatever the plugin did. This needs a matching SDK change and rebuilt plugins; until then the reply has no such member and the summary says the plugin does not support recording.
3. **Probe**: for every data source with an `http`/`https` URL whose own traffic was not recorded, Grafana makes one `GET` to the configured URL through `DataSourceService.GetHTTPTransport`, so configured TLS, proxy and authentication apply. Redirects are not followed. It supplies DNS result, address, certificate, latency and status, and is recorded with `_source: "grafana_probe"`, never presented as the plugin's traffic. It gives no access beyond what the data source proxy already gives the same user.

The health result always decides pass or fail; the probe only explains it. Data sources with a non-HTTP address (SQL and similar) get a name lookup only.

**Rationale**: The probe is what makes US3 useful from the first release. `harcapture` in this repository is not reused because it documents that it stores credentials verbatim, reads bodies fully and covers queries only.

**Alternatives considered**: Running a query instead of a health check to use the SDK's existing capture (needs a valid query per plugin type and may return customer data); waiting for the SDK (no evidence for most data sources at launch).

How in-process calls and the probe are recorded:
- Registered through `sdkhttpclient.WithContextualMiddleware`, so only this check's requests are seen. No concurrent traffic is captured.
- `httptrace.ClientTrace` supplies DNS result, connected address, timings and, through `WroteHeaderField`, the headers actually written. The contextual middleware sits outside basic auth, custom headers and SigV4, so reading only `req.Header` could miss them.
- Certificates come from `resp.TLS`, or from `tls.CertificateVerificationError` when verification fails.
- The response body is teed while the plugin reads it; the plugin sees an unchanged stream. Capture stops at 64 KB plus a margin as long as the longest known secret form. Redaction runs first, then truncation to 64 KB, so a secret cut at the boundary is still recognised.
- `gzip` and `deflate` bodies are decoded within the same bounds. Bodies that cannot be decoded or are not valid UTF-8 are omitted with a note.
- When the check ends or times out, the recorder is sealed. A plugin that ignores cancellation cannot add to it later.

**Limits**: 15 seconds per check, 10 in parallel, 10 minutes for the collector, 500 exchanges per data source, 40 MB of recorded bodies per bundle, 1 MB per request body. Checks beyond the budget are reported as skipped with the reason.

**Identity**: The check uses the requesting user and `DataSourceCache.GetDatasourceByUID`, which enforces query permission, then `DataSourceRequestValidator`. For manual bundles the request context is copied with `contexthandler.CopyWithReqContext`, detached from cancellation, so OAuth pass-through works. A scheduled recipe bundle has no session; pass-through data sources get an explanatory note.

## R7. Additional endpoints (SSRF)

**Decision**: A dedicated HTTP client, not the shared provider. Policy is enforced in `net.Dialer.Control`, which sees the IP actually being connected to after resolution, on every hop.

Always blocked, not configurable: loopback, unspecified (`0.0.0.0/8`, `::`), link-local (`169.254.0.0/16`, `fe80::/10`), multicast and broadcast, `fd00:ec2::/32`, `100.100.100.200`, `168.63.129.16`. IPv4-mapped, NAT64 (`64:ff9b::/96`) and 6to4 forms are unwrapped before the check.

Then, in order: `connectivity_denied_destinations`, `connectivity_allowed_destinations` (when set, only these), `data_source_proxy_whitelist` (when set) and `DataSourceRequestURLValidator`.

Redirects are followed by hand, at most 10. Each hop must be `http`/`https`, have no user info, and pass the whole policy. No cookie jar, no connection reuse, no `Referer`, TLS verification on, 15 seconds in total.

**Outbound proxy**: The dialer then connects to the proxy, so its address is exempt and the requested host is resolved and checked first. If Grafana cannot resolve the host itself, the request is blocked unless the host is in `connectivity_allowed_destinations`: the proxy might resolve it to a forbidden address. The summary states that a proxy was used and that the final address was not observed.

**Alternatives considered**: Checking the URL before the request (defeated by DNS rebinding and redirects).

## R8. Redaction

**Decision**: One package, `pkg/services/supportbundles/redact`, is the only route from a collector to the archive. It fails closed: an error or panic omits the file and records the omission in `manifest.json`.

- **Known secrets**: decrypted secrets of all checked data sources, plus any value seen in a sensitive header during recording. Each is matched raw, URL-escaped, JSON-escaped, HTML-escaped, hex and in the base64 variants, including `user:password`. The set applies to every file in the bundle, including the log. Secrets shorter than 4 characters cannot be replaced safely in free text, so bodies of that data source are omitted.
- **Keys**: any key containing `password`, `secret`, `token` or `key`, plus everything `setting.RedactedValue` masks. Structures below such a key are masked leaf by leaf.
- **Recordings**: authentication, proxy-authentication, cookie and signature headers; user info and sensitive query parameters in every URL, including `Location`; JSON, form and XML bodies. Truncated JSON is handled by a tolerant scanner.
- **Text**: `Authorization`-style values, bearer tokens, JWTs, URL credentials, `key=value` pairs and `/support/shared/<token>`.

`RedactedURL` in `pkg/setting` masks passwords as `xxxxx`; the new package uses `*********` throughout as FR-023 requires.

**Accepted cost**: the key rule also masks harmless values such as `token_rotation_interval_minutes`. The spec requires the broad rule.

## R9. Server log: capture, attribution and level changes

**Current state**: `pkg/infra/log` filters each named logger per handler with a static `level.NewFilter`. `orgId` appears in request logs and in about 60 packages as an ordinary key; a frontend log or plugin can supply the same key.

**Decision**: Replace the per-handler filter chain with one composite that (1) decides per handler whether the line passes, (2) appends passing lines to the ring, and (3) removes a private attribution marker before formatting.

- **Attribution**: `log.WithOrgAttribution(ctx, orgID)` stores the org under an unexported type. `FromContext` emits it as a marker only code in this package can create, so message text and user-controlled keys can never set it. Lines carrying two different orgs, or none, are unattributed.
- **Where it is set**: the context handler after authentication (also on `ReqContext.Logger`), the plugin `ContextualLoggerMiddleware` from `PluginContext.OrgID`, the alert rule context in `ngalert`, and Support Center jobs. This covers data source activity first. Lines written by external plugin processes arrive over a shared stream without an org, so they remain unattributed and are withheld, as is code that does not call `FromContext`. Since most data sources are external, org excerpts and org recipes cover what Grafana itself logs about them (`datasources`, `query_data`, `data-proxy-log`, `plugin.instrumentation`), not the plugin's internal log.
- **Coverage check**: an early task measures the attributed share for data source queries, health checks and alert evaluation, and adds missing `FromContext` calls in `pkg/api/pluginproxy`, `pkg/services/datasources`, `pkg/services/query` and `pkg/services/ngalert`.
- **Ring**: entries are rendered at log time, limited to 8 KB each. Capacity is 10 × `server_log_lines` entries and 32 MB, whichever is reached first, so a busy org does not immediately push out a quiet one. The excerpt takes the last `server_log_lines` lines that qualify. It exists only while Support Center is active.
- **Level changes**: an immutable snapshot behind an atomic pointer maps logger → (org or instance, level, deadline). It is consulted only for lines the configured filter would drop, so it can only add detail. The deadline is checked on every line, so a replica that lost the database still ends on time.

**Alternatives considered**: matching on the `orgId` key (forgeable); reading log files (not present in container setups, unstructured); a separate ring per org (memory grows with the number of orgs).

**Limitations to document**: startup lines before service initialisation are not retained; with `[log] enabled = false` the excerpt says so; loggers inside external plugin processes keep their own level, so a recipe naming one (for example `tsdb.prometheus`) shows the unknown-logger warning.

## R10. Propagating level changes and scheduling in HA

**Finding**: There is no general shared settings poller or job scheduler. SSO settings has a private poller (`ssosettingsimpl`), and `serverlock` offers mutual exclusion only. The PRD's assumption does not hold.

**Decision**: The Support Center background service, already registered in `background_services.go`, runs one loop with a 15-second tick:

1. Load active runs and swap the log-level snapshot. This meets the 1-minute limit for apply and **Stop now**.
2. Claim due bundle steps with a conditional update (`bundle_state = 'scheduled'` → `'running'`) and insert the bundle row in the same transaction. One affected row means this replica builds it.
3. Every minute, mark pending bundles older than 20 minutes as timed out. Every hour, delete expired data.

**Restart rule (FR-040)**: On its first successful poll a replica records the runs already active and ignores their level changes for its lifetime. This does not compare clocks. Until that poll succeeds, no change is applied.

**Crash during a build**: the claimed step is not retried; the bundle times out and the card shows the failure. This preserves "created only once".

**Pending limit reached**: the step stays scheduled and is retried each tick, then fails after 30 minutes.

**Clocks**: replicas are assumed to be synchronised within a few seconds, as sessions and alerting already require.

## R11. Limits under concurrency

- **3 pending bundles per org**: nullable `pending_slot` (1 to 3) with a unique index on (`org_id`, `pending_slot`). NULLs are distinct on SQLite, MySQL and PostgreSQL, so finished and instance-wide bundles are unaffected. Instance-wide bundles have no limit, so existing scripts keep working.
- **3 active links per bundle**: the transaction first increments `lock_seq` on the bundle row, which serialises creators on all three databases, then counts and inserts.

## R12. Share links

**Decision**: The outermost HTTP middleware (before tracing, metrics and request logging) recognises `/support/shared/<token>` and `/api/support/shared/<token>/…`, moves the token into the request context and replaces it with `-` in `URL.Path`, `RawPath` and `RequestURI`. It also scrubs the `Referer`. Handlers read the token only from the context.

**Rationale**: Paths are logged or traced in at least five places (`loggermw`, `request_tracing`, `gziper`, `web/context.go`, `render` client). Removing the token once, first, covers these and future ones. Matching is done on the cleaned, decoded path so unusual encodings are covered too.

**Known effect**: a redirect by `enforce_domain` or the subpath middleware loses the token. Links are built from `root_url`, so a correct link never triggers those redirects.

**Page**: The link opens the normal frontend through `hs.Index` with a chromeless route and `allowAnonymous`. For this view the server blanks analytics and frontend-agent settings and preloads no app plugins, because those scripts read `window.location`. It works even when anonymous access is off.

**Validity**: one query by SHA-256 hash on every request, with no cache. Unknown, expired, revoked, disabled and malformed tokens return the same 404 body. The page itself always returns the same HTML.

**Headers**: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow, noarchive`. File responses add `Content-Type: text/plain`, `X-Content-Type-Options: nosniff` and `Content-Security-Policy: default-src 'none'; sandbox`.

**Rate limits**: `golang.org/x/time/rate`, already used in the repository: 5 requests/s with burst 60 per client address (bounded LRU) and 50 requests/s per replica. The client address can be forged through `X-Forwarded-For`, so the replica-wide limit is the real bound. Guessing 256-bit tokens is infeasible regardless.

## R13. Recipes and signatures

**Decision**: `crypto/ed25519` over `jsontext.Value.Canonicalize()` from the Go 1.27 standard library, which implements RFC 8785. No new dependency. Verified in this toolchain: members are sorted, numbers normalised and duplicate names rejected. `encoding/json/jsontext` is already imported in `pkg/plugins/backendplugin/chunked`.

Decoding is strict: unknown members, duplicates, trailing data and documents over 64 KB are refused. The signed `keyId` selects the publisher from those valid for the target only.

**Apply**: the client sends the whole document again and the server repeats every check. Nothing from the verify call is trusted.

**Re-checking permission for delayed steps**: the applier's typed ID is stored, and `authn.Service.ResolveIdentity(ctx, orgID, id)` loads current status, org membership and permissions when the step runs. `authorizeOwner` is then applied as for a request.

**Sharing by recipe**: the run records only that a link may be created. **Reveal** changes `share_state` from `available` to `revealed` and creates the link in one transaction, so the token exists only in that response.

## R14. Publishers

**Decision**: Three sources merged at lookup: built-in (compiled in), instance (`recipe_publisher_keys`, parsed at startup) and org (table). `keyId` is the first 16 hex characters of SHA-256 over the raw 32-byte key. Input is base64 of the raw key or a PEM `PUBLIC KEY`. Names are compared after Unicode NFKC, case folding and whitespace collapse; control and bidirectional characters are refused.

If an instance publisher is later configured with a key an org already added, the instance entry wins for display and trust.

The production Support key is not available. The built-in list ships empty rather than with a placeholder; a release check fails public preview while it is empty.

## R15. Frontend

**Decision**: New directory `public/app/features/support-center/` with function components, `useStyles2` and an RTK Query API (`createApi` with `createBaseQuery`), as in `AGENTS.md`. The existing `support-bundles` pages stay for the toggle-off case and are deleted at GA. Text and logs are rendered as React text nodes; `dangerouslySetInnerHTML` is not used. Long lists use `@tanstack/react-virtual`, already a dependency.

**Navigation**: both the server tree (`navtreeimpl`) and the client tree (`core/navtree/sections`) must change. **Administration → Support** goes to `/admin/support`. A new **Server admin** section under Administration contains **Support** at the existing `/support-bundles` address. The entry under Help is removed while the toggle is on.

**Copy as cURL**: built in the browser from the redacted recording. Values are single-quoted for POSIX shells; values with control characters use `$'…'` with escapes, so a pasted terminal escape cannot break out. `--globoff`, `--url` and `--data-raw` prevent interpretation of URLs and of bodies starting with `@`.

## R16. Metrics, audit and usage statistics

- Metrics are registered with `promauto.With(reg)` and named in full, per `contribute/backend/instrumentation.md`.
- Audit lines come from the `supportbundle.audit` logger at info level.
- Usage counters extend the existing `supportbundlestats` namespace. Like today's counter they can lose an increment when replicas write simultaneously, which is acceptable for aggregate statistics. OAuth collectors are counted under one name.

## Items that need a human

1. The production Grafana Labs Support public key (blocks public preview, not development).
2. Deliberate review of the four-table migration and the regenerated golden file.
3. Product confirmation of the deviations in the spec and of withdrawing the deprecation notice.
4. Agreement with the plugin SDK owners on health-check capture (R6, source 2). The release does not depend on it.
5. Baselines for SC-002 and SC-003 from ticket data.
