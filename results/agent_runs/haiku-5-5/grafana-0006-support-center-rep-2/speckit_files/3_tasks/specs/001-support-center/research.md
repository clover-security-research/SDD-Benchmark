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
- **Alternatives considered**: Tailing the log file (rejected by FR-015; file may not be configured). A custom logger wrapper per package (rejected: misses third-party and Go-standard-library log output).

## R5. Process-wide logger level changes for recipes (FR-039, FR-040, FR-041)

- **Decision**: Recipes write `support_logging_override` rows (logger name, target level, applied_at, ends_at, applied_recipe_uid). Every replica runs a reconciler every 10 seconds (the bounded delay for FR-041) that computes the desired level per logger from active rows and sets it locally, reverting to the configured level when no row applies or the row ends. "Stop now" sets `ends_at = now`, so every replica reverts on the next tick.
- **Replica rule for restart (FR-040)**: Each process records its start time in memory. A replica applies an override only when `override.applied_at >= replica.startedAt`. After a restart the replica therefore ignores overrides applied before it started, which restores the configured level without touching other replicas. The restarted replica also keeps the configured level until a new recipe is applied.
- **Rationale**: One shared table with a poll-based reconciler gives convergence within the bounded delay on any replica count, with no new service. Comparing `applied_at` against process start time avoids a per-replica row table.
- **Clock note**: `applied_at` and `ends_at` are written from the database's clock source when possible (`CURRENT_TIMESTAMP`-style). Where that is not practical, the server's clock is used; the spec allows no skew tolerance (spec Assumptions "Recipe clock").
- **Verify**: The logger-level API in `pkg/infra/log` (`log.New`, `log.Logger`) may not expose a per-name level setter. If not, add a small level registry in `pkg/infra/log` (keyed by logger name) that the existing filter consults. **Task**: T-log-level.
- **Alternatives considered**: Publishing changes over an in-process bus (rejected: does not cross replicas). Restarting the server (rejected by US6).

## R6. Connectivity recording (FR-008, FR-009, FR-010, FR-012)

- **Decision**:
  - **Extra endpoints**: Use the existing outbound HTTP client provider in `pkg/infra/httpclient` with the same transport options as alert notifications (FR-012). Follow redirects manually (`CheckRedirect` returns `http.ErrUseLastResponse` and the loop records each hop), up to 10 hops, with a 15-second context timeout per endpoint (FR-011). Record each hop in a recording with the same shape as FR-009. Run endpoints with bounded concurrency (4).
  - **Data sources**: Call the data source health check through the existing plugin health path. Record every HTTP exchange that Grafana itself performs in that call by wrapping the outbound transport it provides. Mark each recording with `coverage`: `full` when the datasource's HTTP traffic goes through Grafana's transport, or `grafana-side` when it does not (see the open risk below).
- **Open risk (needs a decision before public preview)**: Out-of-process (gRPC) datasource plugins perform their own HTTP calls inside the plugin process. Grafana cannot record those exchanges from the server process. FR-008/FR-009 and SC-003 assume full capture. Planning decision: ship with `coverage` markers and show "Grafana-side only" in the viewer; this meets FR-008's "one recording per data source" and records the request Grafana itself sent, but it does **not** meet "every outgoing exchange" for out-of-process plugins. Flagged for product/security review in the plan's Complexity and Risk notes.
- **Verify**: Confirm the health check entry point, whether plugins receive an injected HTTP client, and how `pkg/infra/httpclient` middleware can be added per call. **Task**: T-conn-capture.
- **Alternatives considered**: A forward proxy in front of plugin HTTP (rejected: new process, breaks TLS for plugins, not in scope). Parsing plugin logs (rejected: not a faithful request record).

## R7. Redaction (FR-017, FR-018, SC-009)

- **Decision**: Two layers in `supportbundlesimpl/redact.go`:
  1. Settings keys: reuse `setting.RedactedValue` for every settings key (the existing rule; FR-017 says "password, secret, token or key" and `RedactedValue` already covers those plus additional patterns).
  2. Header and body values: a fixed deny-list of credential header names (`Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key`, `X-Auth-Token`, and any header whose lower-cased name contains `token`, `secret`, `key` or `password`) replaced with a fixed mask. Log lines and recorded bodies get a key/value pattern pass for the same key words (`password=`, `token:`, `"secret":` and similar).
- **Rationale**: One redaction rule for settings (existing), one rule for transport data (new), applied before storage (FR-017), so no unredacted copy exists in the archive.
- **Verify**: Confirm the exact set of patterns `RedactedValue` applies so the header rule is a superset. **Task**: T-redact.
- **Alternatives considered**: Redacting on read in the viewer (rejected: the archive, the share page and the cURL export would each need the same logic and an unredacted copy would remain in storage).

## R8. Recipe signing and canonical form (FR-033 to FR-038)

- **Decision**: Ed25519 (`crypto/ed25519`). The signed bytes are the canonical JSON of the recipe `payload` object: keys sorted, no insignificant whitespace, HTML escaping disabled, numbers restricted to integers, and no other types, so Go's `encoding/json` output over `map[string]any` is deterministic. The envelope is `{ "payload": {...}, "keyId": "...", "signature": "<base64>" }`. Verification: (1) `keyId` must equal the first 16 hex characters of `SHA-256(publicKey)` for a publisher trusted in the relevant scope; (2) signature check over the canonical payload bytes; (3) `expiresAt` must be after the server's current time.
- **Rationale**: The payload uses only types whose canonical encoding Go produces deterministically, so no third-party JCS library is needed. Restricting the grammar keeps the signed content unambiguous.
- **Verify**: Confirm the repo does not already carry a canonical-JSON dependency that would be preferred. **Task**: T-recipe-canon.
- **Alternatives considered**: RFC 8785 (JCS) library (adds a dependency for a narrow grammar). Signing the raw uploaded bytes (rejected: whitespace changes would break signatures across publishing tools).

## R9. Built-in publisher and key material

- **Decision**: The Grafana Labs Support publisher is a constant Ed25519 public key compiled into `supportbundlesimpl/publishers_builtin.go`, with a non-removable flag (FR-036).
- **Blocker for real use**: The actual public key value must come from the Grafana Labs support team. Implementation uses a clearly marked placeholder value in tests and fails closed (no built-in publisher trusted) when the key is absent or malformed.
- **Alternatives considered**: Loading the built-in key from configuration (rejected: an operator could replace it, which would defeat the "cannot be removed" requirement).

## R10. Recipe scheduling across replicas (FR-039, edge case "bundle step fires while replica restarts")

- **Decision**: Bundle steps are rows in the applied-recipe table with `bundle_due_at` and a lease (`claimed_until`). The 10-second reconciler claims due rows with an atomic conditional update (set `claimed_by`, `claimed_until = now + 5 min`, only where unclaimed or expired). A lease that expires without completion is re-claimed by a surviving replica, so the bundle is created or marked failed, never silently dropped.
- **Rationale**: Uses the same reconciler tick as R5, no new scheduler.
- **Alternatives considered**: An in-memory timer (rejected: lost on restart). The existing background job scheduler (**Verify**: the spec assumes it exists; if it cannot run a per-row due job, the same poll loop is used).

## R11. Frontend approach

- **Decision**: New feature code under `public/app/features/support-bundles/` (org page, recipes page, publishers page, server-admin renames) and a new public share page. New data fetching uses RTK Query, per the repo's frontend architecture rule; the existing `state/actions.ts` slice is left untouched for the instance page to keep churn low. Viewers: JSON and logs as text in a read-only code view; recordings as a request list plus a detail pane; the summary as a table; Copy as cURL is built client-side from the recorded method, URL and headers (after redaction, FR-020).
- **Rationale**: Matches the repo's stated patterns (RTK Query, function components, Emotion via `useStyles2`).
- **Security**: All recorded text is rendered as text nodes, never `dangerouslySetInnerHTML`, to prevent XSS from recorded bodies (AGENTS.md security rule). The share page sends `Referrer-Policy: no-referrer` and `Cache-Control: no-store` so the token in the URL does not leak through Referer headers or caches.
- **Alternatives considered**: Rendering HAR through a third-party HAR viewer (rejected: a new dependency and a format that does not carry redaction metadata; see R13).

## R12. Metrics and logs

- **Decision**: Follow `contribute/backend/instrumentation.md` (**Verify** before implementation, required by AGENTS.md). Planned metrics:
  - histogram: bundle creation duration, label `scope` (`organization` | `instance`);
  - counter: bundles created, label `scope`;
  - counter: collectors selected (label `collector`, a bounded set of built-in UIDs only);
  - counter: share links created;
  - counter: share downloads;
  - counter: recipes applied, label `publisher_type` (`built_in` | `instance` | `organization`).
  No org ID, user, bundle UID or link label is used as a label (cardinality). Usage stats (FR-050) are emitted through the existing `usageStats.RegisterMetricsFunc` hook.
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
