# Phase 0 Research: Support Center

No `NEEDS CLARIFICATION` markers remain. Items below are the technical decisions, made with no one available to ask.

## R1. Bundle metadata storage
- **Decision**: Keep archive bytes in the existing KV namespace `supportbundle`. Add SQL table `support_bundle` for metadata (org, scope, state, creator, origin recipe, replica, expiry). Legacy KV-only bundles are read as `scope=instance, org_id=0`.
- **Rationale**: Filtering by org and extending retention needs indexed queries that the KV store cannot do. Reusing KV for bytes keeps old download links working (FR-008).
- **Alternatives**: Put everything in KV and filter in memory (no org index, risks cross-org leaks via listing). Put bytes in SQL (large rows, MySQL packet limits).

## R2. Collector scope and always-included
- **Decision**: Add `Scope` (`org|instance`) and `AlwaysIncluded` to `Collector`. Existing `IncludedByDefault` is kept as an alias, so third-party registrations still compile. The runner derives `orgID` from the bundle and passes it by context (`supportbundles.OrgIDFromContext`). Org-scoped collectors must use it.
- **Rationale**: Bundle jobs run with service identity (A12), so isolation must be explicit. A shared helper plus tests with two orgs enforce it.
- **Alternatives**: Run collectors with the creator's identity. This fails once a recipe step outlives the user (spec edge case).

## R3. Server log excerpt
- **Decision**: A ring-buffer `gokit` log handler in `pkg/infra/log`, added to the composite loggers at init. It stores formatted lines with a parsed `orgId` when present. Capacity comes from `[support_bundles] log_excerpt_lines` (default 2000). Lines are captured at the current effective level, so recipe debug levels show up. Org bundles drop lines with a different org ID and record the omitted count.
- **Rationale**: Memory-only per FR-015, and no file parsing. The excerpt names the replica by hostname.
- **Alternatives**: Tail the log file (not always configured, can't filter by org reliably).

## R4. Connectivity recording and redaction
- **Decision**: Reuse `harcapture.WithCapture` and the `http_capture_middleware`. Run the data source health check through the plugin client with the capture context. Feed the HAR to a new `redact` pass before it is written. Redaction covers authorization, cookie, set-cookie and `*key*`/`*token*`/`*secret*` headers, signature query parameters (e.g. `X-Amz-Signature`), URL userinfo, and JSON or form body fields matching the FR-017 names. The placeholder is `<REDACTED>`. The cURL generator in the frontend uses the already-redacted HAR. Bodies are capped at 64 KB.
- **Rationale**: `harcapture` documents that it records verbatim, so redaction must be applied outside it, before the archive. Per A1, redaction wins over replayability. Running it on the stored file means the share page and cURL are safe by construction.
- **Alternatives**: Change `harcapture` itself (it is used by the other diagnostics endpoint, so behaviour would change there).

## R5. Data-source health checks
- **Decision**: Call `pluginClient.CheckHealth` per org data source with a 30 s timeout and bounded parallelism of 10. Failures and unsupported plugins are recorded in the summary (A13). The summary row records DNS, resolved IP and TLS expiry from the first HAR entry, falling back to a direct DNS lookup.
- **Rationale**: Bounded time (edge case) and the same health path the UI uses.

## R6. Additional endpoints and SSRF guard
- **Decision**: A dedicated `http.Client` built from the same proxy and transport settings used for alert notifications, plus a `DialContext` control hook that rejects IPs in link-local (`169.254.0.0/16`, `fe80::/10`), cloud metadata (`169.254.169.254`, `fd00:ec2::254`) and, by default, loopback. `CheckRedirect` re-validates each hop and caps at 10. 15 s timeout, GET only, `http`/`https` only, max 10 URLs. Resolved IPs are checked at dial time, so DNS rebinding cannot bypass the check. `[support_bundles] endpoint_allowlist` and `endpoint_denylist` (CIDR/host lists) let a server admin tune this. Blocked results are recorded as `blocked`.
- **Rationale**: FR-012 and FR-014. Checking at dial time is the only reliable place.
- **Alternatives**: Validate the URL host string up front (bypassable by DNS and redirects).

## R7. Multi-replica log overrides
- **Decision**: Persist overrides in SQL `support_log_override` (logger, level, prior level, ends_at, run_id, status). Each replica runs a loop (default every 10 s, via `Run`) that reads active rows and applies them with `log.SetLoggerLevelOverride`. It reverts expired or stopped rows and clears stale state at start, which makes restart restore previous levels. The applying replica also applies immediately. Overlapping overrides are reference-counted per logger, and the original level is saved once.
- **Rationale**: FR-031 and FR-039 need all replicas with no new dependency. SQL already exists, and the 10 s poll meets the 60 s target. `testing/synctest` can drive the loop in tests.
- **Alternatives**: Redis pub/sub or the HA ring (not guaranteed to be present). Extending `[log] filters` in config (needs a restart).

## R8. Dynamic log levels
- **Decision**: Add a small API on `logManager` to override a named logger's level at runtime. The manager already rebuilds per-name loggers in `initialize`, so overrides are stored in a map consulted there and applied to the live logger with a `Swap`. Logger existence is validated against `loggersByName`, and levels against the fixed set (`debug|info|warn|error`).
- **Rationale**: The existing `filters` mechanism is read-only at startup.

## R9. Share links
- **Decision**: Token is 32 random bytes (`crypto/rand`), base64url. Only SHA-256 is stored, and the lookup is by hash with constant-time comparison. Public routes sit under `/api/support/shared/:token/...` plus a frontend page at `/support/shared/:token`. They are mounted outside the signed-in-user middleware, are `GET`-only, and use a per-IP token-bucket limiter with a failed-lookup penalty. Every failure returns the same 404 body. Expiry is `created_at + 7d` (`share_link_ttl`), never extended. Max 3 active links per bundle, checked in a transaction. A global `share_links_enabled` setting disables creation and resolution. Responses set `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, and a strict CSP. File content is served as `text/plain`.
- **Rationale**: FR-020 to FR-027. A8 requires inert rendering.
- **Alternatives**: Signed stateless tokens (cannot be revoked instantly).

## R10. Retention
- **Decision**: Cleanup keeps its daily cadence and a bundle's `retain_until = max(created+72h, latest active link expiry)`. Cleanup also deletes expired link rows, and bundle deletion revokes links in the same transaction. On startup, any `pending` bundle is set to `error` (A9). The existing `Run` function fires cleanup only once, so a loop that repeats is added.

## R11. Recipe format and signing
- **Decision**: JSON envelope `{recipe, signature}`. `recipe` holds `id, title, publisherKeyId, expiresAt, steps[]`. The signature is Ed25519 over the RFC 8785 canonical JSON of `recipe`, so any altered step fails. The key ID is the first 16 hex characters of SHA-256 of the raw 32-byte public key. Unknown step types, unknown loggers, invalid levels, durations over 1,440 min and missing expiry cause refusal. The Grafana Labs public key is embedded in the binary. Instance publishers come from `[support_bundles] trusted_publishers` (`id:name:base64key`). Org publishers live in SQL and are scoped by org.
- **Rationale**: Ed25519 is stdlib, small and deterministic. Canonical JSON avoids whitespace ambiguity. A6 requires expiry.
- **Alternatives**: JWS or X.509 (heavier, no benefit).

## R12. Recipe execution and permissions
- **Decision**: A run row records applier, org, publisher, steps and per-step status. A unique partial constraint on `(org_id, recipe_id)` for active runs enforces FR-034. Log-level steps need publisher type `builtin|instance`, or else the applier must be a server admin (FR-032). Bundle steps are scheduled by the runner loop from the persisted `due_at`, not from in-memory timers, so any replica can fire them. The step is claimed with a conditional `UPDATE`, so it fires only once. The bundle is created as the recorded applier login, with the run's org.
- **Rationale**: Survives restart and multi-replica.

## R13. Permissions
- **Decision**: Keep `support.bundles:read|create|delete`. Add `support.bundles:share` (to the writer role) and `support.bundles.publishers:write` with a new `fixed:support.bundles.publishers:writer` role. Grants: OrgAdmin (scoped to the org) and GrafanaAdmin, subject to `server_admin_only`. The existing `FixedRoleRegistrations(serverAdminOnly)` function is extended without changing its signature. A new `[support_bundles] org_bundles_enabled` (default true when `supportCenter` is on) controls org-level access. Instance-wide bundle endpoints additionally check `IsGrafanaAdmin` when `server_admin_only` is true.
- **Rationale**: FR-035 to FR-037.

## R14. Observability
- **Decision**: One structured log line per event, with no token or URL. Prometheus: `grafana_support_bundle_creation_duration_seconds{scope}` (histogram) and `grafana_support_bundle_share_downloads_total` (counter). Usage stats gain `stats.support_bundles.*` keys. Metrics are registered once in `ProvideService`, per `contribute/backend/instrumentation.md`.

## R15. Frontend
- **Decision**: Extend `public/app/features/support-bundles` with RTK Query endpoints. The public share page renders chromeless using the existing `pageNav`-less route options, with no signed-in-only calls. Cross-cutting rendering rules: everything shown is plain text via React (never `dangerouslySetInnerHTML`). A "Copy as cURL" helper builds quoted commands with shell escaping. Nav: "Administration → Support" for org admins and "Server admin → Support" for the renamed page, via `navtree.go`. Old `/support-bundles` URLs keep working.

## R16. Delivery split
- **Decision**: PR 1 backend: toggle, migrations, store, scope, authz, log buffer. PR 2: connectivity and redaction. PR 3: share links. PR 4: log override API and recipes. PR 5 onward: frontend, one PR per area. Frontend and backend stay in separate PRs per AGENTS.md.
