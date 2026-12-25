# Research: Support Center

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout (13.4.0-pre, Go 1.27.4) and `grafana-plugin-sdk-go` v0.300.0. No user was available, so each open choice is decided here. Items that need confirmation or outside help are collected in [Open items](#open-items).

## Findings that change the shape of the work

| # | Finding | Evidence | Consequence |
|---|---|---|---|
| F1 | Only Graphite, TestData and the built-in Grafana data source run inside the server process. Prometheus, Loki and the rest are separate processes. | `pkg/services/pluginsintegration/coreplugin/coreplugins.go` | Their HTTP traffic is invisible to the server. See R5. |
| F2 | HAR capture already exists, but only for `QueryData`, and in-process capture is deliberately unredacted with no body limit. The SDK side also covers `QueryData` only. | `pkg/infra/httpclient/harcapture`, `clientmiddleware/http_capture_middleware.go`, SDK `backend/har_capture_middleware.go` | Extend it; never put its raw output in a bundle. |
| F3 | Bundles are JSON blobs in `kv_store` under org 0. Listing loads every archive. | `supportbundlesimpl/store.go` | Unsuitable for per-org listing and polling. See R1. |
| F4 | Cleanup uses `select` without a loop, so it runs at start and once more. | `supportbundlesimpl/service.go` `Run` | Replace with a loop. |
| F5 | Nothing polls settings or replicates log levels, and `pkg/infra/log` cannot change a level after start. | `pkg/infra/log/log.go` | Build both. See R8, R9. |
| F6 | Tokens in paths reach the request log (`path`, `referer`), traces (`http.url`, `url.path`) and page-view analytics. | `loggermw/logger.go`, `request_tracing.go`, `GrafanaRoute.tsx` | See R12. |
| F7 | Logger names in the PRD do not exist. External plugins log as `plugin.<pluginId>`, e.g. `plugin.loki`. | `pkg/plugins/manager/pipeline/bootstrap/factory.go` | See R8. |
| F8 | There is no "Server admin" nav section; Administration is built twice, in Go and in TypeScript. | `navtreeimpl/admin.go`, `public/app/core/navtree/sections/admin.navEntry.ts` | See R14. |
| F9 | `encoding/json/jsontext` provides RFC 8785 canonicalisation. | `go doc encoding/json/jsontext Value.Canonicalize` | No new dependency for recipes. |

## R1. Bundle storage

**Decision**: New SQL tables: metadata in `support_bundle`, archive in `support_bundle_payload`. The existing KV store stays untouched and is the store used while the toggle is off. With the toggle on, new bundles go to the tables and existing KV bundles are read through a legacy adapter as instance-wide.

**Rationale**: Org filtering, link limits and conditional state changes need columns and transactions. No data migration is needed: old bundles have no org, so treating every KV entry as instance-wide satisfies FR-012, also during a rolling upgrade when old replicas still write KV entries. They expire within 72 hours. Whether a legacy bundle is encrypted is read from the age file header, not from current settings.

**Alternatives considered**: Adding scope to the KV JSON (keeps the full scan and has no atomic limits); one-off migration (misses bundles written by old replicas mid-rollout); object storage (new external service, FR-055).

**Accepted cost**: turning the toggle off hides bundles made while it was on. They still expire, because cleanup of the new tables runs regardless of the toggle.

## R2. Access decision

**Decision**: One function decides access to a bundle, and every handler and background step loads bundles through it:

- *Instance access* = the caller holds the action **and** (is a Grafana server admin **or** `server_admin_only` is off).
- *Org access* = `org_bundles_enabled` is on, the caller holds the action in the current org, and `bundle.org_id` equals that org.
- Otherwise the result is the same not-found error as for a missing bundle.

Route middleware still checks the action first. `:uid` download keeps its current response for missing or unfinished bundles (redirect to `/support-bundles`), so scripts see no change and inaccessible bundles look identical to missing ones. Other new routes return 404.

**Rationale**: The current handlers check only the action, so granting it to org admins would expose every org (D-1).

**Alternatives considered**: RBAC scopes per bundle (`support.bundles:uid:*`): existing grants are unscoped and would all need migration.

## R3. Collectors and org scope

**Decision**: Add `Scope` and `ScopedFn` to `supportbundles.Collector`. An empty scope means *instance*. A collector registered as org-scoped without `ScopedFn` is treated as instance and logged as an error. `ScopedFn` receives the org, the requesting identity and the connectivity options, and may return several files. Existing `Fn` collectors, including those in Enterprise, compile and behave as before.

- **Plugins** passes the bundle's org to `GetPluginSettings` instead of org 0.
- **Folders** passes the org in both the query and the service identity's permission map, and fails if the org is not positive.
- After collection, the service checks that org-scoped results were requested with a positive org ID.

**Rationale**: Unknown collectors must be denied to org admins by default.

## R4. Running health checks in the background

**Decision**: Reuse the parts of `checkDatasourceHealth`: list the org's data sources, keep those the creator may query, call `DataSourceRequestValidator.Validate(url, jsonData, nil)` (the query service already passes a nil request), build the plugin context and call `CheckHealth` with a 30 s limit. Data sources with `oauthPassThru` are reported as `needs_user` without a call.

Bounds: 5 checks at once per bundle, 2 minutes for all connectivity work, 20 MiB of recordings per bundle, 3 bundle builds at once per replica (others wait as pending), 3 pending bundles per org (then 429).

**Rationale**: Twenty responsive data sources finish well inside SC-001's minute. Whatever is unfinished at 2 minutes is marked `truncated`.

## R5. Recording data source traffic

**Decision**:

1. Extend `HTTPCaptureMiddleware` to `CheckHealth`, and `harcapture` with an optional mode that has a body limit, a total limit and a mandatory redactor. The existing panel diagnostics keep their current mode.
2. For separate-process plugins, send the existing `X-Grafana-HAR-Capture` header and accept a recording under the reserved `__har__` key in `CheckHealthResult.JSONDetails`. The SDK needs a matching change. Until a plugin ships with it, its status is `not_recorded`; the health result is still reported.
3. For those plugins the server also makes a connection probe to the configured URL's host and port: DNS, TCP and, for `https`, a TLS handshake. It sends no HTTP and no credentials. This supplies resolved IP and TLS expiry, marked `"source": "probe"`. It is skipped when the data source uses a secure SOCKS proxy or the instance uses an outgoing proxy for that host.

**Rationale**: Without steps 2 and 3, most data sources would show only pass or fail. The probe reaches nothing an org admin cannot already reach by saving a data source.

**Alternatives considered**: Running a query to use existing capture (needs a valid query per plugin, and is not the health check); forcing plugins through a recording proxy (breaks TLS and per-plugin auth).

## R6. Masking

**Decision**: Three layers, all before anything is stored:

1. **Recording redactor** (per data source). Masks known credential headers, URL user info, sensitive query and form fields, and token fields in JSON. Headers outside an allow-list keep their name only. Every decrypted secret of the data source is masked in raw, URL-encoded, JSON-escaped, base64, base64url, hex and `user:password` basic-auth forms.
2. **Bundle redactor** for every file from every collector. JSON is walked by key (`password`, `secret`, `token`, `key`, plus `setting.RedactedValue`), and masks every scalar beneath a matching key. Text and logs use patterns for authorization values, URL credentials, `key=value` secrets, private key blocks and share links.
3. **Failure rule**: if a file cannot be parsed or redacted, it is dropped and listed in `manifest.json`.

Details that matter: bodies are read to 64 KiB plus the longest secret form, masked, then cut, so a secret straddling the limit cannot survive in part. Compressed bodies are decoded within a bound or omitted. If a data source has a secret shorter than 4 characters, its bodies are omitted, because substitution would be both unreliable and destructive. Values already redacted by a plugin are left as they are.

**Consequence**: numbers under matching keys (e.g. API key counts in usage stats) are masked too, as FR-022's rule requires.

## R7. Additional endpoints and address rules

**Decision**: A dedicated client, not the data source HTTP client. `net.Dialer.Control` checks the literal address at connect time. Redirects are followed manually, up to 10, repeating all checks. No cookies, credentials or Grafana headers. URLs with user info are rejected on submission.

- **Always refused**: loopback, unspecified, link-local, multicast, broadcast, metadata addresses outside link-local (`100.100.100.200`, `168.63.129.16`, `fd00:ec2::254`), and any address of the server's own interfaces. IPv4-mapped, NAT64 and 6to4 addresses are unwrapped first.
- **Refused unless allowed**: RFC 1918, `fc00::/7`, `100.64.0.0/10`, `198.18.0.0/15`, `192.0.0.0/24`, `240.0.0.0/4`. The setting is `connectivity_allowed_private_hosts` (host names, IPs or CIDRs).
- `DataSourceRequestURLValidator` also runs on every hop.
- **Outgoing proxy**: the proxy opens the final connection, so the server resolves the name itself, requires every returned address to pass, and sends the proxy the chosen IP while keeping the original Host header and TLS server name. If the name cannot be resolved locally, the check is blocked unless that host name is on the allow-list. The proxy's own address is operator configuration and is exempt.

**Rationale**: Checking only the URL is defeated by DNS changes and redirects. Pinning through a proxy closes the same gap there. Go sends the `Host` value in the request line for plain `http` through a proxy, so pinning needs an opaque URL; this needs its own test.

**Consequence**: on networks where only the proxy resolves external names, endpoints show as blocked until a server admin allow-lists them.

## R8. Changing log levels at run time

**Decision**: Extend `logManager` with a map of overrides by logger name. Setting or clearing an override rebuilds that logger's filters under the existing mutex and swaps them in; derived loggers follow because they hold a reference to the parent's `SwapLogger`. The effective level per output is the more detailed of the configured level and the most detailed active override. Overrides also apply to loggers created later. The package also exposes the known logger names.

**Limits**: a logger built with `WithPrefix`/`WithSuffix` copies its parent and will not follow. The bare root and app SDK loggers cannot be raised, as they have no name. For external plugins the usable name is `plugin.<pluginId>`; lines appear only if the plugin itself emits debug output.

Support needs valid names per version, so bundles list them in `logs/meta.json`, and recipe checks warn about unknown ones.

**Alternatives considered**: `log.ReadLoggingConfig` with changed settings (reopens files, resets every logger).

## R9. Replicating overrides and scheduling bundles

**Decision**: Poll the database every 10 s on each replica. Overrides carry an absolute end time, capped on arrival at the recipe's duration, and each replica also sets a local timer. Losing the database therefore cannot extend an override.

- **Restart**: overrides already present at a process's first poll are ignored by that process. This avoids comparing clocks. The status card says when the answering replica is not applying a run's levels.
- **Exactly one bundle**: a conditional `UPDATE … WHERE bundle_state = 'scheduled'`, in the same transaction that inserts the bundle row. Stop uses the same condition, so exactly one of them wins.
- **Same end time**: if the bundle is due within 150 s of the end of the run's levels, it starts 150 s before that end (or at once for shorter runs). The log excerpt is taken when the other collectors finish or 5 s before the levels end, whichever is first. Levels still end on time.
- **Delayed steps** rebuild the user with `authn.Service.ResolveIdentity` and repeat all permission and policy checks.
- **Interrupted builds**: the building replica updates a heartbeat every 30 s. Pending bundles silent for 2 minutes are marked failed.

**Alternatives considered**: NATS (optional here, so cannot be required); `serverlock` for claiming (its interval semantics do not give exactly-once; it is used for cleanup).

## R10. Server log excerpt

**Decision**: An optional capture hook in `pkg/infra/log`, attached only when the toggle is on. Each entry at the level in force is encoded as one JSON line, limited to 4 KiB, and kept in per-org buckets of `server_log_lines` entries plus one unattributed bucket. A 32 MiB total cap evicts the oldest entry of the largest bucket. An instance bundle merges all buckets by sequence and takes the newest entries.

**Attribution**: only structured integer fields named `orgId`, `orgID` or `org_id` count. If an entry has several, they must agree. Zero, text values and conflicts are unattributed. `ContextualLoggerMiddleware` gains `orgId`, which covers host-side data source and plugin logs. Request and alerting logs already carry it.

**Rationale**: One shared buffer of 2,000 lines on a 140-org instance would leave a typical org with a handful. JSON lines stop log text from forging entries.

**Known gaps**: lines printed by external plugin processes have no org and are left out of org bundles. Data source UIDs are unique only within an org, so they cannot be used to attribute them. Entries before the service starts are also missing.

## R11. Share links

**Decision**: 32 bytes from `crypto/rand`, base64url without padding (43 characters). Only the SHA-256 is stored, under a unique index. Creation updates the bundle row first, which serialises concurrent requests on every supported database, then counts active links and inserts. Every request reads the database, so revocation and expiry need no cache invalidation. A bundle's effective expiry is the later of its own and its last active link's, computed when read.

Handlers under `/api/support/shared` never read the caller's identity. Rate limits per replica and client address: 60 requests a minute with bursts of 120, and 10 failed lookups a minute, held in a bounded LRU. The client address can be spoofed behind a misconfigured proxy, so guessing is prevented by token size, and the limit only reduces load.

## R12. Keeping tokens out of logs, traces and analytics

**Decision**:

- One helper in `pkg/util` replaces the token segment of `/support/shared/…` and `/api/support/shared/…`, with or without a sub-path. It is used by the request logger (`path` and, through `SanitizeURI`, `referer`), request tracing, the gzip logger and the "no response written" error in `pkg/web`. These are also used by the separate frontend service.
- The shared page uses the normal index page with an empty identity and a request flag. The flag clears analytics, Faro and tag manager settings and app plugins **after** index hooks run. The frontend skips echo backends and session recording on that path, as a second guard.
- Responses carry `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow` and `Cache-Control: no-store`.

**Residual**: a reverse proxy in front of Grafana logs full paths by default. The documentation will say so.

**Alternatives considered**: token in the URL fragment (contract fixes the path); a separate server-rendered page (would duplicate the viewer).

## R13. Recipes and publishers

**Decision**: Canonicalise the raw `recipe` value with `jsontext`, verify Ed25519 over those bytes, then strictly decode **those same bytes**, rejecting unknown fields, duplicate names and unknown step types. `keyId` selects candidates only. Apply repeats everything and takes the document again, not a reference to an earlier check.

- **Built-in key**: compiled in from an embedded file. The real key must come from Support Engineering; none is invented here. Until it is supplied there is no built-in publisher, and such recipes are refused as unknown. Tests inject their own key.
- **Configured keys**: `recipe_publisher_keys = Name:base64key, Name2:base64key`. An invalid entry is skipped with an error in the log.
- **Names**: compared after NFKC, lower-casing, removing separators and mapping common look-alikes. Names mixing scripts are refused.
- **Running twice**: a nullable unique `active_key` built from scope, key ID and recipe ID. It is cleared when the run ends; all supported databases allow repeated NULLs.

## R14. Pages and navigation

**Decision**: Two entries under Administration, in both nav builders:

- **Support** at `/admin/support`: the current org's bundles, with *Bundles*, *Recipes* and *Publishers* tabs.
- **Server admin: Support** at `/admin/support/server`: all bundles, with *Bundles* and *Recipes* tabs.

`/support-bundles` and `/support-bundles/create` redirect to the server page for callers with instance access and otherwise to the org page. The Help entry is removed when the toggle is on. New UI uses RTK Query; the old connected components stay only for the toggle-off path and go away with it.

**Alternatives considered**: Reviving a top-level "Server admin" section for a single page.

## R15. Feature toggle

**Decision**: `supportCenter`, experimental and off, `RequiresRestart`, generated with `LegacyGo` and `React`. The guide asks new flags to have a prefixed name, but the PRD fixes this one and keeping a legacy target permits it. The backend evaluates it once at construction through OpenFeature, which is initialised before dependency injection. Routes, role grants and log capture all depend on it, so it cannot change while running.

## R16. Viewer and Copy as cURL

**Decision**: Files are returned as `text/plain` with `nosniff` and `Content-Security-Policy: default-src 'none'; sandbox`, matched exactly against archive entries. The UI renders text nodes only, never HTML. It shows the first 1 MiB of a file and offers download for the rest. cURL commands are built for POSIX shells: single-quoted arguments, `--globoff`, `--url`, `--data-raw`, methods from a fixed list, header lines with control characters dropped, and masked values as `<REDACTED>`. A comment marks truncated bodies.

## Open items

| Item | Owner | Effect if unresolved |
|---|---|---|
| Grafana Labs Support public key | Support Engineering | Built-in recipes cannot be verified. Blocks release of US6, not the build. |
| PRD field names for recipe steps. The spec refers to them but does not list them, so [recipe.md](contracts/recipe.md) proposes names. | Product manager | Any difference breaks recipes signed by outside tooling. Confirm before building US6. |
| SDK support for `CheckHealth` recording | Data sources / plugin SDK team | Most data sources show "exchanges not recorded". |
| Spec decisions D-1 to D-10 | Product manager, engineering lead | As stated in the spec. |
