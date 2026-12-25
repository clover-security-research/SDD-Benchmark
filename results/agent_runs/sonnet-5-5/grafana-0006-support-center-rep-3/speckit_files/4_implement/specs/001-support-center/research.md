# Research: Support Center

No NEEDS CLARIFICATION remained in the spec; the items below record design decisions made after reading the existing code (`pkg/services/supportbundles`, `pkg/infra/log`, `pkg/setting`).

## R1. Where bundle metadata lives
- **Decision**: Keep bundles in the existing namespaced KV store; add JSON fields `orgId`, `scope` (`org`|`instance`), `recipeRunUid`, `replica`. Missing `scope` on read = `instance`, `orgId` = 0 (FR-009, no migration needed).
- **Rationale**: Existing routes/data keep working (SC-009). List filtering by org is in-memory; bundle counts are small.
- **Alternatives**: Move bundles to SQL — larger blast radius, tar blobs in DB; rejected.

## R2. SQL for new entities
- **Decision**: New migrations create `support_share_link`, `support_trusted_publisher`, `support_recipe_run`, `support_log_override`.
- **Rationale**: Token-hash lookup, atomic `download_count` increments, unique key-id constraints, and cross-replica polling need real tables (FR-022/033/040).
- **Alternatives**: KV JSON (no atomic counters/unique constraints); unified storage (out of scope, extra compat constraints).

## R3. Connectivity: capturing "every outgoing HTTP exchange" of a health check
- **Finding**: Data source health checks run in backend plugin processes (gRPC `CheckHealth`); Grafana cannot intercept the plugin's own HTTP calls.
- **Decision**: For each data source record (a) the `CheckHealth` result and (b) a Grafana-side recorded GET probe of the data source URL via the guarded recording client, both in that data source's HAR; additionally attach plugin-side exchanges when the plugin is in-process or exposes them. Document the limitation in the viewer ("plugin-internal requests not captured").
- **Risk**: Falls short of FR-010 wording for out-of-process plugins; flagged for product review. Probe sends no data source credentials (so no secrets enter HAR); health-check headers are never available to Grafana.
- **Alternatives**: Forcing plugins through a Grafana proxy — not possible generically.

## R4. Outbound-destination restrictions (FR-010)
- **Finding**: The repo has no general outbound SSRF guard; only `data_source_proxy_whitelist` (DS proxy allow-list) and secure SOCKS proxy settings.
- **Decision**: Add `connectivity` guarded `http.Transport` with a `net.Dialer.Control` hook validating the *resolved* IP at connect time (defeats DNS rebinding) and on every redirect hop. Always block loopback, unspecified, link-local (incl. 169.254.169.254, fd00:ec2::254) and multicast. Private ranges allowed by default (corporate proxies/IdPs are commonly internal) but blockable with `connectivity_block_private = true`; `connectivity_allowed_cidrs` can re-allow. Respect `data_source_proxy_whitelist` for data-source probes. Refusals appear in the summary with the reason.
- **Alternatives**: Allow-list only — breaks the main use case; hostname-only check — rebinding bypass.

## R5. Credential masking in HAR (FR-012/018)
- **Decision**: `redact` package: mask header names (authorization, proxy-authorization, cookie, set-cookie, x-api-key, anything containing token/secret/key/password), URL userinfo and query params matching the same patterns, and JSON/form body fields matching them, replacing values with `*********`. Copy-as-cURL renders `<REDACTED:Authorization>` style placeholders, generated client-side from masked values.
- **Alternatives**: Storing raw and masking at view time — leaks via archive download; rejected.

## R6. Runtime log-level overrides and HA consistency
- **Decision**: Add `log.SetLevelOverride(logger, level)` / `ClearLevelOverride` to `pkg/infra/log` (mutable filter map consulted by `logManager`). Source of truth is table `support_log_override` (logger, level, previous_level, expires_at, run_uid). Each replica reconciles every 5 s (worst case apply ≈ 5 s < 10 s SC-007), applying active rows and clearing expired/removed ones; the applying replica also schedules an immediate local apply. "Stop now" deletes rows → all replicas restore on next tick. Overlap handling: overrides stack per logger; effective level = latest unexpired row; base level is the configured one and is restored when no rows remain.
- **Restart semantics**: A restarted process starts with config levels and ignores rows created before its start time, satisfying "restored on restart" for that replica; other replicas continue until expiry. Noted trade-off: a restarted replica diverges until row expiry.
- **Alternatives**: Pub/sub (no new external dependency allowed); `log.Reload` (not timed or per-logger).

## R7. Log excerpt
- **Decision**: `pkg/infra/log/ringbuffer.go` — a lock-protected ring (capacity = max of configured excerpt length, default 2,000) added as a logger sink at startup when the toggle is on; stores formatted lines with `orgId` attribute when present in contextual attributes. Org bundles include lines with matching `orgId` plus unattributed lines filtered by an allow-list of server-level loggers (server, migrator, plugins, cleanup); everything else dropped. The line text passes through `redact`. Replica name (hostname) recorded.
- **Alternatives**: Read log file — not available with console-only logging.

## R8. Recipe signing format
- **Decision**: Ed25519. Recipe = JSON `{version, title, publisherKeyId, expiresAt, steps[], signature}`; signature is over the RFC 8785-style canonical JSON of the document without `signature`. Key id = first 16 hex chars of SHA-256(public key bytes). Verification fetches candidate publishers by key id **in scope order** (org, instance, built-in) and verifies against the actual key bytes of each; ids colliding with another scope are rejected at registration (FR-029, US5-3). Built-in Grafana Labs key is compiled in; instance keys come from `[support_bundles] additional_publisher_keys`.
- **Alternatives**: x509/cosign — heavy; PGP — less standard in Go stdlib.

## R9. Share links and public access
- **Decision**: Token = 32 random bytes base64url; store SHA-256 only; lookup by hash. Public routes under `/api/support-bundles/shared/:token/...` with `NoAuth` and a per-IP + global failure limiter (in-memory token bucket; documented as per-replica). Every failure returns the same 404 body. Tokens redacted from request logs (path scrubbing in the middleware used). Expiry = `created_at + link_ttl`, never updated. Cleanup keeps bundles with an active link.
- **Alternatives**: Signed stateless tokens — cannot revoke immediately.

## R10. Permissions
- **Decision**: Keep action names `support.bundles:read|create|delete`; add `support.bundles:share` (writer role) and `support.bundles.publishers:write` (new role). Grants: org Admin and Grafana Admin scoped to org when `org_bundles_enabled`; otherwise existing server-admin-only behavior (`FixedRoleRegistrations`). Instance-wide bundles require Grafana Admin (`server_admin_only` semantics preserved).
- **Alternatives**: Reusing delete for share — spec requires writer to cover sharing explicitly.

## R11. Viewer data access
- **Decision**: Backend routes list/stream individual files from an unencrypted tar (`/files`, `/files/*path`) with size cap and `Content-Type: text/plain` + `X-Content-Type-Options: nosniff`; HAR rendered client-side as text only.

## R12. Config and telemetry
- **Decision**: New `[support_bundles]` keys: `org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `log_excerpt_lines`, `max_additional_endpoints`, `additional_publisher_keys`, plus connectivity keys from R4. Usage stats keys per FR-039; Prometheus `grafana_support_bundle_duration_seconds{scope}` and `grafana_support_bundle_share_downloads_total`. Audit via `log.New("supportbundle.audit")` one line per event, never the token.
