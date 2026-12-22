# Research: Support Center

**Feature**: `001-support-center` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

This document resolves every open technical question from the plan's Technical Context. Nobody was available to answer
questions, so each decision below is an informed choice that follows the spec and the existing code base. Each entry gives
the decision, the reasoning, and the alternatives that were considered.

## Baseline: what exists today

Read before designing (all paths repo-relative):

| Area | Current state | Consequence for this feature |
|---|---|---|
| `pkg/services/supportbundles/interface.go` | `Bundle{UID, State, Creator, CreatedAt, ExpiresAt, TarBytes}`; `Collector{UID, DisplayName, Description, IncludedByDefault, Default, Fn(ctx), EnabledFn}` | Collector has no scope and `Fn` gets no org. Bundle has no org/scope. |
| `pkg/services/supportbundles/supportbundlesimpl/store.go` | Bundles stored as JSON (tar bytes included) in `kv_store`, org `0`, namespace `supportbundle`. Stats counter in namespace `supportbundlestats`. | Bundle storage has no migration to worry about. New fields can be added to the JSON with zero-value defaults. |
| `supportbundlesimpl/api.go` | `/api/support-bundles` list/create/download/delete/collectors. Only the action is checked; there is **no per-bundle org check**. | FR-003 has to add a per-bundle check in the service layer. |
| `supportbundlesimpl/models.go` | `support.bundles:{read,create,delete}`; fixed roles `fixed:support.bundles:{reader,writer}`. Granted to `Grafana Admin`, plus org `Admin` when `server_admin_only=false`. | Role names stay. Add `support.bundles:share` and a new publisher role. |
| `supportbundlesimpl/service.go` `Run` | 24h ticker, but `select` runs only once and then returns (pre-existing bug: cleanup runs only at startup and after the first tick). | Retention (FR-026) needs a real loop. Fix it as part of this work. |
| `supportbundlesimpl/service_bundle.go` | Builds the tar.gz in memory and optionally encrypts it with `age` (`public_keys`). A collector error is logged and skipped. | Add the failure note (edge case "Collector fails") and the redaction pass (FR-018). |
| Collectors registered elsewhere | `usagestats`, `folder` (`folder-stats`, queries with `OrgID: 0` as a global service account), `ldap`, `socialimpl` (OAuth), `userimpl` (users) | Every collector must declare a scope. `folder-stats` and `plugins` need an org-filtered branch. |
| `pkg/infra/log` (its own Go module) | `logManager` with per-logger level filters built once from ini (`[log] filters`). Composite loggers are swapped through `SwapLogger`. | Runtime overrides can reuse the same swap mechanism. A ring buffer can be added as one more sink. |
| `pkg/services/contexthandler/contexthandler.go:154` | The request logger is created with `"orgId", reqContext.OrgID` | Org attribution of log lines can rely on the `orgId` key. |
| `pkg/infra/httpclient/httpclientprovider` | Middleware chain for Grafana's outgoing HTTP client provider. Core (in-process) data sources are built with this provider (`pluginsintegration/coreplugin/coreplugins.go`). | A context-gated recording middleware can capture core data source traffic during a health check. |
| `pkg/services/org/orgdelete` | `Registrar.RegisterDelete(Renderer)` adds SQL deletes to the org deletion transaction | Use it to remove the new tables' rows when an org is deleted. |
| `pkg/services/publicdashboards` + `pkg/api/api.go:200` | Anonymous page route pattern (`reqNoAuth` + `hs.Index`) and anonymous `/api/public/...` routes | Pattern for the share page. |
| `pkg/infra/serverlock` | DB-backed lock that HA replicas share | Makes sure a recipe's bundle step runs exactly once. |
| `public/app/features/support-bundles/` | `SupportBundles.tsx`, `SupportBundlesCreate.tsx`, a Redux slice in `state/` | Extend in place. Add viewer, share, recipes and publishers pages. |
| `pkg/services/navtree/navtreeimpl/navtree.go:226` | "Support bundles" sits under the Help menu | Add **Administration → Support** and rename the instance page **Server admin → Support**. |

## R1. Feature toggle name and gating

- **Decision**: Register `supportCenter` in `pkg/services/featuremgmt/registry.go`. Stage: `FeatureStagePublicPreview`,
  `Expression: "false"` for the 13.4 nightly (switched to `"true"` for 13.5 by a separate change), `Generate{Go: true, React: true}`,
  `Owner: identityAccessTeam` (`.github/CODEOWNERS` assigns `/pkg/services/supportbundles/` to `@grafana/identity-access-team`).
  Run `make gen-feature-toggles`. On the backend every new route, collector, background loop and role grant is registered
  only when `features.IsEnabledGlobally(featuremgmt.FlagSupportCenter)`. On the frontend new routes and nav items check
  `config.featureToggles.supportCenter`.
- **Rationale**: The spec and PRD fix the name `supportCenter`, so it is used as is even though the registry recommends
  `component.featureName` for new flags. A global (not per-org) check is needed because the toggle also controls
  server-wide behaviour: log level overrides and the log ring buffer.
- **Alternatives**: `supportbundles.center` (follows the new naming convention but contradicts the spec and PRD).
  OpenFeature per-request evaluation (not needed: the toggle is instance-wide).

## R2. Bundle storage: keep `kv_store`, extend the JSON

- **Decision**: Keep bundles in `kv_store` (org `0`, namespace `supportbundle`). Add JSON fields `scope`, `orgId`,
  `creatorId`, `collectors`, `size`, `encrypted`, `recipeRunUid`, `replica`, `failedCollectors`, `retainUntil`. A missing
  `scope` decodes as `instance` and a missing `orgId` as `0` (FR-008). `List()` stops decoding `TarBytes`: it decodes into
  a struct without that field, and the list endpoint never returns it.
- **Rationale**: Existing bundles and existing download links keep working with no data migration (SC-008). The download
  address `/api/support-bundles/:uid` stays keyed by UID only, which the org-0 namespace already supports. The volume is
  small (a few bundles per org; bundles expire after 72h).
- **Alternatives**:
  - A new `support_bundle` SQL table: cleaner queries, but needs a data migration of blobs and gives two sources of truth
    during rollout. Rejected.
  - Storing org bundles under their own org ID in `kv_store`: org deletion would then remove them automatically, but UID
    lookup for the unchanged download address would need a scan across orgs. Rejected.
- **Org deletion**: `kv_store` deletion by `org_id` does not reach these org-0 rows. The retention loop (R12) also removes
  bundles whose `orgId` no longer exists. New SQL tables are cleaned up through `orgdelete.Registrar` in the same
  transaction as the org deletion, so links stop working at once even before the bundle blob is removed.

## R3. Authorization model (FR-003, FR-041–FR-044)

- **Decision**:
  - Actions: keep `support.bundles:read|create|delete`. Add `support.bundles:share`. Add
    `support.publishers:read|write` for publisher management.
  - Roles: `fixed:support.bundles:reader` (read) and `fixed:support.bundles:writer` (read, create, delete, **share**) keep
    their names. New `fixed:support.publishers:writer` (`support.publishers:read`, `support.publishers:write`).
  - Grants: with the toggle on and `org_bundles_enabled=true`, all three roles go to basic role `Admin` (basic role grants
    apply per org) and to `Grafana Admin`. With `org_bundles_enabled=false` the grants fall back to today's
    `FixedRoleRegistrations(serverAdminOnly)` logic.
  - **Instance-level access** = has the action **and** (`server_admin_only=false` **or** `requester.GetIsGrafanaAdmin()`).
    This puts `server_admin_only` (FR-043) on top of RBAC. Org admins now hold the same actions but still cannot reach
    instance-wide bundles or the server admin page at the default.
  - One authorization function in the service layer, `canAccessBundle(requester, bundle, action) bool`:
    `bundle.Scope == org && bundle.OrgID == requester.GetOrgID() && hasAction` **or** `hasInstanceAccess(action)`. Every
    operation that loads a bundle by UID calls it, including the existing download handler. A refusal returns the same
    `404 {"message":"support bundle not found"}` as a missing bundle.
  - The legacy download handler currently *redirects* to `/support-bundles` when a bundle is missing or not complete.
    That stays the same for "not found / not allowed / not complete", so the two cases still cannot be told apart
    (FR-003).
- **Rationale**: Existing role names and actions are kept (FR-041). No scope-based RBAC is needed, because bundles are
  not RBAC resources. The org check sits in one helper, which can be tested exhaustively for SC-005.
- **Alternatives**: RBAC scopes such as `support.bundles:scope:instance`. This would break existing custom roles that
  grant the action without a scope. Rejected.

## R4. Collector scope and org-aware collection (FR-004, FR-005, FR-009)

- **Decision**: Extend `supportbundles.Collector` with `Scope CollectorScope` (`"org"` | `"instance"`; the **zero value is
  treated as `instance`**, so collectors registered outside this repo, for example Enterprise ones, never appear in org
  bundles by accident). Keep `Fn CollectorFunc` with the same signature. Add
  `supportbundles.CollectionFromContext(ctx) Collection` returning `{Scope, OrgID, BundleUID, Connectivity}`, so
  org-scoped collectors read the org from the context. Existing collectors work unchanged in instance bundles.
  - `basic` (instance, always included): in org bundles it writes `basic.json` with version, edition, commit/build,
    environment (OS, arch, Go version, database type) and replica identity only. No memory or goroutine stats are
    removed from instance bundles.
  - `server-log` (new, instance, always included): see R7.
  - `plugins` (org): in org bundles it lists plugin settings only for `OrgID == bundle org`. Plugin definitions are
    instance metadata but not sensitive, so they stay.
  - `folder-stats` (org): in org bundles it queries `GetFolders` with `OrgID: bundle org` and an org-scoped service
    identity.
  - `connectivity` (new, org): see R5.
  - `settings`, `db`, `usage-stats`, `users`, `ldap`, `oauth`: instance.
  - The `Default` flags follow FR-009 (users, LDAP and OAuth not preselected; everything else preselected).
  - The always-included collectors `basic` and `server-log` are scoped `instance` but have an org-safe branch. The
    service allows them in org bundles **only** because they are always included **and** declare `OrgSafe: true`. The
    org collector picker shows them as "always included".
- **Rationale**: The `Fn` signature stays compatible with every existing registration, including out-of-tree ones.
  "Unknown means instance" fails closed.
- **Alternatives**: Change `Fn` to `func(ctx, Collection)`. This breaks every registration, including Enterprise ones.
  Rejected.

## R5. Connectivity collector: capturing plugin HTTP traffic (FR-010–FR-014)

- **Decision**:
  1. Add `pkg/services/supportbundles/connectivity` with an `exchangeRecorder` held in the context
     (`connectivity.WithRecorder(ctx, rec)`), and a new `httpclientprovider.SupportRecorderMiddleware()`. It is
     appended **last** in `NewForConfig`'s middleware list so it sees the request after basic auth, custom headers and
     SigV4 have been applied. When there is no recorder in the context it does nothing (one context lookup per
     request).
  2. For each selected data source (bounded worker pool, concurrency 5, `context.WithTimeout(15s)`), build the plugin
     context with `plugincontext.Provider.GetWithDataSource` using a service identity for the bundle's org, call
     `pluginClient.CheckHealth`, and record the status and message.
  3. **In-process (core) data sources**: their HTTP clients come from Grafana's provider, so every exchange is captured.
     **External (out-of-process) plugins**: their HTTP traffic happens in another process and cannot be observed. The
     summary records the health check result with `capture: "unavailable (external plugin)"`. The collector also runs a
     network probe against the data source's configured URL host (DNS lookup, TCP connect, TLS handshake; **no HTTP
     request and no credentials**) to fill the DNS, resolved IP, latency and TLS-expiry columns. No request log is
     produced for those data sources (edge case "no HTTP traffic").
  4. Data sources whose plugin has no backend or no health check are listed as `not checkable` with the reason.
  5. Additional endpoints: a dedicated `http.Client` built from `sdkhttpclient` with the instance's proxy settings,
     `CheckRedirect` limited to 10 hops, a 15s timeout per endpoint, and the destination policy from R6. The recorder
     is attached the same way.
  6. Output files: `connectivity/datasources/<datasource-uid>.har`, `connectivity/endpoints.har`,
     `connectivity/summary.json` (see [contracts/bundle-files.md](./contracts/bundle-files.md)).
  7. HAR 1.2 structs are written in-package (`har.go`). No new dependency. The TLS chain goes into the custom
     `_tls` field (subject, issuer, notBefore, notAfter, SANs, PEM) taken from `resp.TLS.PeerCertificates`.
  8. The body is captured with `io.LimitReader(64KiB+1)`, and `_truncated` is set when the limit is hit. The body is
     treated as binary (size and MIME type only) when `Content-Type` is not textual or `Content-Encoding` is still set
     after transport decompression. The middleware re-wraps the body so the plugin still sees the full response.
- **Rationale**: This is the only way to see the exact exchanges without changing plugins, and it covers the common core
  data sources (Prometheus, Loki, Elasticsearch, InfluxDB, Graphite, Tempo, Postgres/MySQL have no HTTP and are "not
  checkable" for request logs but still get a health check row). Being honest about out-of-process plugins is better
  than inventing traffic.
- **Alternatives**:
  - Replaying the data source request ourselves: this would not be "what the plugin sent", and it would need credentials.
    Rejected.
  - A plugin SDK change to stream exchanges back over gRPC: long-term option, out of scope for 13.5. Recorded as
    follow-up.

## R6. Outbound destination policy, SSRF (FR-013)

- **Decision**: Add `connectivity.DestinationPolicy{AllowPrivate bool, AllowList []hostMatcher}`, enforced in **two places**:
  1. **Form and recipe validation** (synchronous, before any request): scheme must be `http` or `https`; the URL must
     parse; it must not contain user info; the host must not be an IP literal in a forbidden range; there may be at most
     `connectivity_max_endpoints` endpoints. Errors name the rule broken (`endpoint_scheme`, `endpoint_forbidden_address`,
     `endpoint_limit`, …).
  2. **Dial time** (`net.Dialer.Control`): the resolved IP is checked against the forbidden ranges on every connection,
     including every redirect hop. This is the only reliable defence against DNS rebinding and "redirects to metadata".
     A refused dial is recorded as `blocked by policy`.
  - Always forbidden: loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`, which covers
    `169.254.169.254` and the AWS IPv6 IMDS `fd00:ec2::254`, added explicitly), unspecified (`0.0.0.0`, `::`), multicast
    (`224.0.0.0/4`, `ff00::/8`), and IPv4-mapped variants of these.
  - Private (`10/8`, `172.16/12`, `192.168/16`, `100.64/10` CGNAT, `fc00::/7`): allowed for instance bundles. For org
    bundles allowed only when the **requested host name** matches `connectivity_private_allow_list` (exact host,
    `*.suffix` wildcard or CIDR).
  - **Proxy**: when an outgoing proxy is configured, the dial goes to the proxy and not the target. In that case the
    target host is resolved and checked **before** the request is sent, and the proxy address itself is exempt (the
    server admin configured it). Limitation, documented: a proxy that resolves DNS differently could reach a different
    IP. This is accepted because the proxy is under the operator's control.
- **Rationale**: Validation-time checks give the user a clear message (acceptance US2-5). Dial-time checks make the
  policy hold.
- **Alternatives**: Reuse `validations.DataSourceRequestURLValidator`. It is a no-op in OSS and checks URLs, not
  resolved IPs. Rejected as the sole control, but it is still called so Enterprise request filtering applies.

## R7. Server log ring buffer and org filtering (FR-016, FR-017)

- **Decision**:
  - In `pkg/infra/log`, add `ringbuffer.go`: a fixed-capacity, mutex-guarded ring of `Record{Time, Level, Logger,
    KeyVals []any}`. It is registered as an extra sink in `logManager` with the same level filters as the root logger
    (configured level, ini filters, plus runtime overrides from R8), so it holds the lines that are logged "at the
    current log level". The capacity is set from `[support_bundles] server_log_lines` (default 2000) through a new
    `log.EnableRecentLinesBuffer(n)` called from the support bundle service at startup when the toggle is on.
  - Key-values are **copied with values formatted to strings** at capture time, so that no references to live objects
    are kept.
  - Collector `server-log` → `server.log` (logfmt). Instance bundles get every line. Org bundles get only lines whose
    `orgId` (or `org_id`) key equals the bundle org. The header states
    `# lines scanned: N, lines included: M, replica: <id>`.
  - Redaction: the shared redactor (R9) runs on keys. The `supportShareToken` key and any value that matches the token
    format with the share-link prefix are removed. Share tokens never reach the log in the first place (R10).
- **Rationale**: The ring buffer is in memory, so it needs no file access (it works with console-only logging and in
  containers), and it does not depend on the log file's location or rotation. `orgId` is already attached to
  request-scoped log lines.
- **Alternatives**: Tail `grafana.log`. This does not work with console-only logging (the usual setup in containers),
  and it cannot filter reliably by org. Rejected.

## R8. Runtime log level overrides with HA propagation (FR-031–FR-033, SC-004)

- **Decision**:
  - `pkg/infra/log`: add `SetLevelOverrides(map[string]string) error`. It validates the levels, stores them, and rebuilds
    each named logger's composite filter (the same code path as `initialize`, applied to `loggersByName`) with the
    precedence **override > ini filter > mode level**. Loggers created later through `New("logger", name)` also check
    the overrides. An empty map restores the configured state exactly.
  - Persistence: SQL table `support_log_level_override` (see [data-model.md](./data-model.md)). Each replica runs a
    reconcile loop every `recipe_poll_interval` (default **15s**, so SC-004's "within 1 minute" holds even with clock
    skew). The loop reads the non-expired overrides, resolves conflicts (latest `created_at` wins per logger), and calls
    `SetLevelOverrides`. When the last override for a logger expires or is deleted, the next reconcile drops it, which
    restores the next active recipe's level or the configured level (edge case "two recipes").
  - Local expiry does not wait for the poll: each replica also arms a timer at the earliest `expires_at`, so the revert
    happens on time even if the database is slow.
  - **Restart semantics**: FR-032 ("undone when the server restarts") and the HA edge case ("a replica that starts after
    a recipe was applied picks up the active overrides") look like they conflict. They are resolved with a
    `refreshed_at`/`refreshed_by` heartbeat on each active override row, which every replica updates on each reconcile.
    A replica that has just started **does not apply** existing overrides on its first poll. It waits one interval and
    applies them only if *another* replica refreshed them in that window (HA scale-out or rolling restart). If nobody
    else did (single node, or every replica restarted), it marks the recipe run `stopped` with reason
    `server restarted` and deletes the overrides.
- **Rationale**: The database is the only state every replica shares and that exists in every install (FR-048: no new
  external dependencies). Polling matches how SSO settings are reloaded in HA (`ssosettingsimpl.Service.Run`).
- **Alternatives**:
  - Grafana Live / HA pubsub: it needs Redis for HA. Rejected (FR-048).
  - Remote cache: not shared without Redis or Memcached. Rejected.

## R9. Redaction (FR-011, FR-017, FR-018)

- **Decision**: New package `pkg/services/supportbundles/redact` with one rule set used by every path:
  - `SensitiveName(name)` is true when the lower-cased name **contains** any of `password, secret, token, key, auth,
    credential, session, signature, cookie`, or is exactly one of `authorization, proxy-authorization, cookie,
    set-cookie, x-amz-security-token, x-amz-date`. (Including `x-amz-date` is deliberate, so a SigV4 signature cannot be
    recomputed from it.)
  - The marker is `*********` (same as today's settings collector).
  - `RedactJSON(bytes)`: walks objects and replaces the values of sensitive keys. It runs on every collector output that
    parses as JSON before compression (FR-018). Non-JSON files go through format-specific redactors (HAR: headers,
    query string, `postData.params`, `postData.text` when form-encoded, and URL user info; logs: key-values).
  - HAR entries are redacted **inside the recorder**, before they are stored in memory, so unredacted values never
    reach the bundle.
  - Also redacted in the URL: the values of sensitive query parameters (`?api_key=*********`).
- **Rationale**: One rule set gives consistent behaviour, and SC-007 can be tested with a single corpus. "Contains
  `key`" over-redacts (for example `monkey`), which is the safe failure direction.
- **Alternatives**: Per-collector ad-hoc redaction. This is what happens today and it is what SC-007 warns against.
  Rejected.

## R10. Share links (FR-021–FR-028)

- **Decision**:
  - Token: 32 bytes from `crypto/rand`, base64url without padding, prefixed `gsb_` (43+4 chars). Only
    `sha256(token)` (hex) is stored in `support_bundle_share.token_hash` (unique index).
  - **Token is never in a URL path or query.** The share URL is `<root_url>/support-share#gsb_...`. A URL fragment is
    never sent to the server, so it cannot end up in Grafana's router logs, trace attributes, reverse-proxy logs or
    `Referer` headers. The share page reads `location.hash` and calls the anonymous API with header
    `X-Grafana-Support-Share-Token`. The download is done with `fetch` plus a blob save, because the header cannot be
    attached to a plain link.
  - Anonymous routes are registered without `reqSignedIn`: `GET /support-share` (renders `hs.Index` like public
    dashboards), and `GET /api/support-share`, `/api/support-share/files`, `/api/support-share/files/*`,
    `/api/support-share/download`. Responses set `Referrer-Policy: no-referrer`,
    `Cache-Control: no-store, private`, `X-Content-Type-Options: nosniff`, and for file content also
    `Content-Security-Policy: sandbox; default-src 'none'` and `Content-Disposition: attachment`.
  - A token lookup checks hash → link not revoked → `expires_at > now` → bundle exists and `state == complete` → share
    links enabled → toggle on. Any failure returns the same 404 `{"messageId":"support-share.unavailable"}` ("link no
    longer available").
  - **Rate limiting**: per client IP (`c.RemoteAddr()`, which already honours the reverse proxy settings), an in-memory
    LRU of `golang.org/x/time/rate` limiters (already a dependency, used in `pkg/api/frontend_logging.go`). Failed
    lookups cost a token: rate 10/min, burst 20. When exceeded, the response is `429` with no lookup. Successful lookups
    are not limited by this limiter. Limits are per replica, which is acceptable because the token space is 2^256.
  - Limits: at most 3 active links per bundle. The check runs inside the create transaction with
    `SELECT COUNT(*) ... WHERE revoked_at IS NULL AND expires_at > now`. The fixed expiry `share_link_lifetime` defaults
    to `168h`. Downloads only increment `download_count` and set `last_download_at`.
  - Sharing is allowed only when the bundle is `complete` (US4-9). Encrypted bundles get a link that only offers
    download (FR-020): `GET /api/support-share` returns `encrypted: true` and the file routes return 404.
  - Audit log lines use the link UID and label, never the token (FR-045).
- **Rationale**: This follows the hash-only token storage of API keys and service account tokens. Keeping the token in
  the fragment meets "never in Grafana's logs" structurally instead of relying on log scrubbing.
- **Alternatives**: Token in the path, like public dashboards (`/public-dashboards/:accessToken`). It leaks into router
  logs, traces and proxies. Rejected for a link that grants access to diagnostic data.

## R11. Recipes: format, canonicalization, signatures (FR-029–FR-037)

- **Decision**:
  - Document: JSON `{ "recipe": {...}, "signature": "<base64 std>" }`. The schema is in
    [contracts/recipe-document.md](./contracts/recipe-document.md). Size limit 64 KiB, at most 50 steps.
  - Canonical JSON for signing: **RFC 8785 (JCS)** restricted to the types recipes use (objects, arrays, strings,
    integers, booleans). Implementation: decode with `UseNumber`, refuse floats and duplicate keys, then re-encode with
    sorted keys, no insignificant whitespace, and Go's standard string escaping with HTML escaping turned off
    (`SetEscapeHTML(false)`). Signers in other languages use any JCS library. The contract includes a test vector.
  - Signature: `crypto/ed25519` from the standard library.
  - Public keys are accepted as PEM `PUBLIC KEY` (PKIX) or as base64 of the raw 32 bytes, and normalised to raw bytes.
    **Key ID** = the first 16 lower-case hex characters of `sha256(raw 32-byte key)`.
  - Publisher resolution order: built-in → instance (config) → current org (DB, org page only). Because org publishers
    cannot register a key ID that already belongs to a built-in or instance publisher (FR-040), the order cannot be
    abused.
  - Built-in Grafana Labs Support key: a Go constant in `pkg/services/supportbundles/recipes/builtin.go`. The real key
    material comes from Grafana Labs Support before GA. Until then a placeholder key is used and **tests inject keys**.
    This is recorded as a release dependency.
  - Instance publishers: `[support_bundles] recipe_publishers`. Format: entries separated by `;`, each
    `<display name>=<public key>`. Invalid entries are logged and skipped at startup.
  - Validation errors are specific and name the step: `recipe_signature_invalid`, `recipe_untrusted_key`,
    `recipe_expired`, `recipe_step_unknown_type[3]`, `recipe_log_level_duration[1]`,
    `recipe_log_level_org_publisher[1]`, `recipe_collector_unknown[2]`, `recipe_collector_instance_scope[2]`,
    `recipe_endpoint_*[4]`.
  - Unknown step types are refused (`profile` included, as the spec defers it to 13.7).
  - Applying a recipe requires `confirm: true` in the request body (FR-035). The UI only sends it from the
    confirmation modal that lists every step.
  - Duplicate apply (FR-037): column `active_key` = `<scope>:<org_id>:<recipe_id>` while the run is active, set to
    `NULL` when it ends, with a **unique index** on `active_key`. SQLite, MySQL and Postgres all allow many `NULL`s in a
    unique index, so this is a portable "partial unique index". A concurrent duplicate apply on another replica fails on
    insert, and the API maps that to `409 recipe_already_active` plus the existing run's UID.
  - **Bundle step scheduling**: `support_recipe_run.next_action_at`. A loop on every replica (same interval as R8) picks
    due runs and executes the step inside `serverlock.LockExecuteAndRelease("support-recipe-run-<uid>")`, so exactly one
    replica creates the bundle. Before it runs, the step re-checks the toggle and the applying user's current
    permissions (`create`, and `share` if the step shares). If a check fails, the step is marked `failed` with the
    reason (edge case "bundle step when feature off / permission lost").
  - The publisher that verified a run is stored on the run. Deleting an org publisher does not stop running recipes
    (US7-5).
- **Rationale**: Ed25519 is in the Go standard library and has small keys that can be pasted. JCS is the standard for
  JSON signing.
- **Alternatives**:
  - JWS/JOSE: heavier, and the content is opaque to the user, who must be able to read the steps. Rejected.
  - Signing the raw bytes: brittle when the document is pasted (whitespace changes). Rejected.
  - `minisign`/`age`-style formats: need a new dependency. Rejected.

## R13. Bundle viewer and file access (FR-019, FR-020)

- **Decision**: The server lists the archive files and serves individual files from the stored tar.gz (decompressed
  on demand, no cache: bundles are small and short-lived). Paths are normalised with `path.Clean`. Paths that are
  absolute after stripping `/bundle/`, or that contain `..`, NUL or backslashes, are refused with 400 (edge case "file
  paths that try to leave the bundle"). File lookup is an exact match against tar entry names, so the filesystem is
  never touched.
  - Response: `Content-Type: text/plain; charset=utf-8` for `.log` and `.txt`, `application/json` for `.json` and
    `.har`, with `nosniff` and the sandbox CSP.
  - Frontend renders: `<pre>`/`CodeEditor` read-only for text and JSON; a custom `HarViewer` (request list built on
    `InteractiveTable`, detail pane on `Splitter`) for HAR; `InteractiveTable` for `summary.json`. Bodies are always
    rendered as text nodes in `<pre>`, never with `dangerouslySetInnerHTML` or in iframes (FR-019).
  - **Copy as cURL** (FR-015) is built on the client from the HAR entry (`har-to-curl.ts`) and copied with
    `ClipboardButton`. Every value equal to the redaction marker becomes `<REDACTED:header-name>` (and
    `<REDACTED:query-param>` for query parameters), single-quoted with shell-safe escaping.
  - The same React components back the in-app viewer and the anonymous share page. Only the data-source adapter
    differs (authenticated API vs. share API with the header).
  - Encrypted bundles (`encrypted: true`): the viewer and file endpoints return 404 / show "encrypted bundles can only
    be downloaded".
- **Alternatives**: Ship a third-party HAR viewer. It adds a dependency, and most render HTML previews. Rejected.

## R12. Retention, cleanup and audit

- **Decision**:
  - Fix `Run` so it loops. The interval drops from 24h to **1h**, so share-linked bundles are removed within an hour of
    their last link ending (FR-026).
  - Expiry: delete a bundle when `now >= expiresAt` **and** it has no active link. When a bundle has active links,
    `retainUntil = max(active link expires_at)` is shown in the UI.
  - The same loop deletes bundles whose org no longer exists, expired share-link rows (older than 30 days, kept for
    audit display), and recipe runs that ended more than 30 days ago.
  - The loop runs under `serverlock` so replicas don't race.
  - Audit (FR-045): `s.log.Info("Support bundle audit", "action", "created|downloaded|shared|share_revoked|deleted|recipe_applied|recipe_stopped", "bundleUID", ..., "orgID", ..., "actor", login|"share link", "shareLabel", ..., "recipeID", ...)`.
    Logger name `supportbundle.audit`, so operators can route it.
- **Alternatives**: Hook into Grafana Enterprise auditing. Not available in OSS. The log line approach matches the spec.

## R14. Metrics and usage stats (FR-046)

- **Decision**:
  - Inject `prometheus.Registerer` into `ProvideService` (Wire, `make gen-go`). Register with `promauto.With(reg)`:
    - `grafana_support_bundle_build_duration_seconds` histogram, label `scope` ∈ {org, instance}. Buckets: 1, 5, 15, 30,
      60, 120, 300, 600, 1200.
    - `grafana_support_bundle_share_downloads_total` counter, no labels.
  - Usage stats (`usageStats.RegisterMetricsFunc`, existing): keep `stats.bundles.count`. Add counters persisted in the
    existing `supportbundlestats` kv namespace:
    `stats.support_bundles.created.{org,instance}.count`, `stats.support_bundles.collector.<uid>.count` (bounded by the
    registered collector set), `stats.support_bundles.share_links.created.count`,
    `stats.support_bundles.share_downloads.count`, `stats.support_bundles.recipes.applied.{builtin,instance,org}.count`.
    Increments use `kvstore` get+set in a transaction-free best-effort way, like today's counter.
- **Rationale**: This follows `contribute/backend/instrumentation.md`: full names, `_total` and `_seconds` suffixes,
  bounded labels, no global registration.

## R15. Frontend structure

- **Decision**: Extend `public/app/features/support-bundles/`:
  - Pages: `SupportCenterPage.tsx` (tabs: Bundles, Recipes, Trusted publishers) mounted at `/admin/support` (org) and
    `/admin/server/support` (instance, which reuses the same components with `scope="instance"`). The existing
    `/support-bundles` and `/support-bundles/create` routes keep working. With the toggle on they redirect to the
    instance page for instance-capable users and to the org page otherwise.
  - Data fetching: **RTK Query** (`api.ts` with `createApi` over `getBackendSrv`), following the AGENTS.md pattern. The
    old Redux slice stays only for the toggle-off path and is deleted when the toggle is removed at GA.
  - Components: `BundleList`, `CreateBundleForm` (collector picker, data source picker, endpoint list with client-side
    validation mirroring R6's static checks), `ShareLinksPanel`, `ShareCreatedModal`, `BundleViewer`, `HarViewer`,
    `ConnectivitySummaryTable`, `RecipeVerifyPanel`, `RecipeStatusCard`, `PublishersTable`.
  - Anonymous page `/support-share` (`chromeless: true`, no nav), `SupportSharePage.tsx`.
  - i18n through `t()` / `<Trans>` with `make i18n-extract`. E2E selectors added to `@grafana/e2e-selectors`.
  - Navigation: `navtreeimpl` adds `Support` under the Administration "General" section (`ActionRead|ActionCreate`
    in the current org), and renames the instance node to "Support" under Server admin (instance access). The Help menu
    link keeps pointing to whichever page the user can reach.
- **Alternatives**: A new app plugin. It would make the anonymous share page and the core RBAC wiring harder.
  Rejected.

## R16. Testing strategy

- **Backend**: unit tests next to the code, table-driven, using `testing/synctest` for every time-based behaviour
  (link expiry, override expiry and restore, recipe wait, reconcile loop, retention). Do not use sleeps (AGENTS.md).
  - Authorization matrix test covering SC-005: {org admin A, org admin B, server admin, editor} × {org-A bundle, org-B
    bundle, instance bundle} × {list, get, download, files, share, revoke, delete}. Missing, refused and not-complete
    must give identical responses.
  - Redaction corpus test for SC-007: fake core data source HTTP servers with basic auth, bearer, API key header,
    cookie and SigV4. Assert that no credential substring appears anywhere in the tar, the files API or the share API.
  - SSRF tests: a custom resolver in tests maps hosts to forbidden IPs; redirect to `169.254.169.254`; DNS answer
    changing between validation and dial.
  - Store tests on SQLite. `TestIntegration*` for the new SQL store, so it runs across the SQL matrix.
  - Migration golden test update (`pkg/services/sqlstore/migrations/migration_ids_golden_test.go`).
  - `pkg/infra/log`: tests for override precedence, restore, and ring buffer capacity and filtering.
- **Frontend**: Jest + React Testing Library following the `frontend-testing-strategy` skill: create form validation,
  HAR viewer rendering bodies as text (an `<script>` body is asserted to stay as text), cURL generation, share page
  states. Playwright E2E: org admin creates, views and shares a bundle, then opens the share link in a fresh context.
- **Regression for SC-008**: API test replaying the pre-feature request shapes (`POST {collectors}`, `GET /:uid`,
  `DELETE /:uid`) as a server admin, plus decoding of a bundle JSON fixture captured from the current version.

## R17. Rollout and PR split

- **Decision**: Separate PRs for backend and frontend (AGENTS.md). Order: (1) `pkg/infra/log` ring buffer and overrides;
  (2) toggle, collector scope and org isolation (the FR-003 fix also hardens the toggle-off path *only* where it changes
  no behaviour; see plan Complexity notes); (3) connectivity collector; (4) share links; (5) recipes and publishers;
  (6) frontend pages; (7) docs: a new page `docs/sources/troubleshooting/support-bundles/`, plus updates to the RBAC pages under
  `docs/sources/administration/roles-and-permissions/access-control/` and the configuration reference
  `docs/sources/setup-grafana/configure-grafana/_index.md` (follow `docs/AGENTS.md`).
- **Toggle off**: all new code paths are inert, and the existing handlers behave as before (FR-047). The org-isolation
  check also runs with the toggle off, but there every bundle is `instance` and only instance-capable users hold the
  actions at the default, so behaviour does not change.
