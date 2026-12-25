# Research: Support Center

No `NEEDS CLARIFICATION` markers remained in the spec. Decisions below resolve technical choices.

## R1. Storage for bundles and new state
- **Decision**: New SQL tables (`support_bundle`, `support_bundle_share`, `support_publisher`, `support_recipe_run`, `support_log_override`) created via `pkg/services/sqlstore/migrations`. Tar bytes in a blob column (LONGBLOB on MySQL via a raw migration like `kv_store`). Legacy `supportbundle` KV entries are read through (list + download) as `scope=instance, org_id=0`; no data copy.
- **Rationale**: Spec FR-033 requires any replica to serve any request; org filtering, token-hash lookup and counters need indexed queries. Read-through avoids concurrent-migration races between replicas and legacy bundles expire in 72 h anyway.
- **Alternatives**: keep KV (cannot index; whole-namespace scan per request); unified storage resources (heavy, blob handling and public token lookup awkward).

## R2. Scope and org isolation
- **Decision**: `Collector.Scope` (`org|instance`); bundle row stores `org_id`, `scope`. All handlers authorize through one helper: org-scoped bundle → caller org must equal bundle org (or caller is Grafana Admin); instance bundle → Grafana Admin only. Mismatch returns 404. Org page endpoints live under the same `/api/support-bundles` prefix and filter by the caller's current org; server page passes `scope=instance`/all.
- **Rationale**: Reuses the existing route group; 404-on-mismatch satisfies "as if it did not exist".
- **Alternatives**: separate `/api/org/support-bundles` prefix (duplicates handlers, breaks "existing paths unchanged").

## R3. Connectivity check and HAR capture
- **Decision**: Add a `connectivity` collector. Per data source: build the HTTP client from the data source's normal transport options with a recording `http.RoundTripper` (HAR 1.2 entries incl. TLS peer chain, timings via `httptrace`, body capped 64 KB) and run `CheckHealth`. For in-process data sources the recorder captures every exchange. For out-of-process plugins, exchanges inside the plugin are not observable; record the `CheckHealth` result and a recorded GET to the data source URL from the server and note `"capture": "probe"` in the summary row.
- **Rationale**: Honest about what is observable without modifying plugin SDK; keeps bundle completing on failure (spec US2.6).
- **Alternatives**: plugin SDK change to ship HAR back (cross-repo, out of scope); skipping capture for external plugins (loses the most common case).

## R4. Guarded outbound client for endpoints (FR-010)
- **Decision**: Custom `http.Client` using the server's standard `httpclient.Provider` options (proxy, TLS) plus a `DialContext` wrapper that resolves the host, applies the instance's existing outbound allow/deny rules (as used by `host_redirect_validation_middleware` and data proxy settings), and for org-scoped bundles rejects loopback, link-local (incl. 169.254.169.254), private-metadata ranges and re-validates on every redirect and against the *resolved IP at dial time* (prevents DNS rebinding). Config `connectivity_allow_hosts` (server-admin only) permits explicit exceptions. Max 10 redirects, 15 s timeout, GET only, scheme http/https.
- **Rationale**: Validating at dial time is the only robust way to cover DNS and redirects.
- **Alternatives**: URL-string validation only (bypassable).

## R5. Redaction (FR-012/013/015)
- **Decision**: One `redact` package applied in the bundle builder to every file just before archiving, plus applied inside the HAR writer so Copy-as-cURL shows `*********`. Rules: header names (authorization, cookie, set-cookie, proxy-authorization, x-api-key, `*token*`, `*secret*`, `x-amz-*signature*`, `x-amz-security-token`, `x-grafana-*key*`), query params containing password/secret/token/key/signature, JSON keys and `key=value`/`key: value` forms containing those words, and `Bearer`/`Basic` credentials in text. Fail-closed: if redaction of a file errors, the file is replaced with an error note.
- **Alternatives**: redact only settings (existing behaviour; insufficient).

## R6. Server log excerpt
- **Decision**: Add a ring buffer sink in `pkg/infra/log` that receives each formatted line that passes the effective level filter, along with the extracted `orgId` attribute (if any). Capacity = `server_log_lines` (default 2000) *per replica* in memory. Org-scoped bundles include lines with matching `orgId` or no `orgId`; others excluded. Lines pass FR-013 redaction. Bundle records replica identity (hostname + instance ID).
- **Rationale**: No log files required (stdout-only deployments).
- **Alternatives**: tailing log file (not always present, org attribution unavailable).

## R7. Share links
- **Decision**: Token = 32 bytes `crypto/rand`, base64url; store SHA-256 hex in an indexed column; constant-time compare on lookup by hash. Fixed `expires_at = created_at + share_link_ttl`. Public routes `GET /api/support-bundles/shared/:token` (file list), `/files/*`, `/download`, registered without auth middleware but with a per-IP token-bucket (`golang.org/x/time/rate`, already in go.mod) and a response writer that sets `Cache-Control: no-store`, `X-Robots-Tag: noindex`, `X-Frame-Options: DENY`/CSP `frame-ancestors 'none'`, no cookies. Unknown/revoked/expired/encrypted → identical 404 body. Files served with `Content-Disposition: attachment` or `text/plain` + `nosniff`. Retention: bundle `expires_at` extended to `max(own expiry, last link expiry)` when a link is created; cleanup job deletes expired links then bundles.
- **Alternatives**: signed JWT links (cannot revoke or count).

## R8. Recipes, signatures, publishers
- **Decision**: Recipe JSON `{id,title,keyId,expiresAt,steps[],signature}`; signature = Ed25519 over RFC 8785-style canonical JSON (sorted keys, no whitespace) of the content without `signature`. Public key format: base64 raw Ed25519 or PEM; key ID = first 16 hex of SHA-256 of raw key bytes. Publishers: built-in (compiled-in key), instance (`recipe_publisher_keys` in `name:base64key` list), org (table `support_publisher`, unique index on `key_id` across orgs; collision returns a generic conflict). Strict decoding with `DisallowUnknownFields`, limits (≤20 steps, string lengths ≤256, logger names validated against registered logger names).
- **Rationale**: Ed25519 is stdlib; small keys, deterministic.
- **Alternatives**: JWS/cosign (new deps).

## R9. Log-level overrides across replicas
- **Decision**: `pkg/infra/log/overrides.go` exposes `SetOverride(logger, level, expires)`, `ClearOverride`, `Overrides()`; it re-uses the logger manager's per-name swap to apply and restore to the level in effect before any recipe override (stack kept per logger so overlapping recipes restore correctly). Service persists overrides in `support_log_override` (run id, logger, level, previous level, expires_at); every replica reconciles from the table every 15 s and on startup (expired rows ignored, so a restart restores configured levels, and stale rows are cleaned). Stop now deletes rows; replicas converge ≤ one poll interval.
- **Rationale**: No pub/sub dependency; satisfies SC-005 (<1 min).
- **Alternatives**: Redis/remotecache pub-sub (optional dependency).

## R10. Permissions (FR-026/030)
- **Decision**: Add actions `support.bundles:share`, `support.publishers:write`, `support.recipes:apply` (applied by org Admin when allowed). Writer role gains share; new `fixed:support.publishers:writer`. Applying a recipe with `log_level` steps is additionally checked in code: Grafana Admin always; org admin only if `org_log_level_recipes_enabled` (new, default false) and publisher kind ∈ {builtin, instance}. Org-publisher recipes with log_level are rejected at verify time. Step execution re-checks permission at fire time.
- **Alternatives**: purely RBAC-based (cannot express publisher-dependent rule).

## R11. Scheduling bundle steps
- **Decision**: `support_recipe_run` stores step schedule (`fire_at`, status). Each replica's `Run` loop claims due steps with an atomic `UPDATE … WHERE status='scheduled'` (rows-affected = 1) so exactly one replica fires; on startup overdue steps within a grace window (15 min) fire, others are marked `missed`.

## R12. Metrics and usage stats
- **Decision**: `grafana_support_bundle_duration_seconds{scope}` histogram and `grafana_support_share_downloads_total` counter registered via the package's `prometheus.Registerer` in `ProvideService`; usage stats extended in `getUsageStats` (queried from SQL, not process memory).

## R13. Frontend
- **Decision**: RTK Query endpoints in `public/app/features/support-bundles/api`, pages built with `@grafana/ui`, `useStyles2`; viewer renders everything via React text nodes (never `dangerouslySetInnerHTML`). Public page uses a minimal route flagged `allowAnonymous` and no `useSelector` of user data. Routes: `/org/support` (org admins), `/admin/support` (server admins; `/support-bundles` redirects), `/support/shared/:token`. i18n via `t()`.

## R14. Feature toggle and config
- **Decision**: `supportCenter` toggle (stage `privatePreview` initially, owner `@grafana/grafana-operator-experience-squad`; `make gen-feature-toggles`). New keys under `[support_bundles]`: `org_bundles_enabled=true`, `share_links_enabled=true`, `share_link_ttl=168h`, `server_log_lines=2000`, `connectivity_max_endpoints=10`, `recipe_publisher_keys=`, plus decisions-added `org_log_level_recipes_enabled=false`, `connectivity_allow_hosts=`.
