# Research: Support Center

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every technical unknown in the plan. Each entry gives the decision, the rationale, and the alternatives considered. Decisions taken without a stakeholder (the spec has no live clarification) are marked **Decision (no stakeholder)** so they can be reviewed. The "Open items" section at the end lists what is still unverified and what is blocked.

## Current state found in the repository

- `pkg/services/supportbundles/` already provides: `interface.go` (`Collector`, `Bundle`, `State`), `supportbundlesimpl/` with `ProvideService`, a KV-backed store (`store.go`, namespace `supportbundle`, 72-hour expiry, tar bytes stored inside the JSON value), a `bundle()` builder that runs collectors and writes `tar.gz` (optionally age-encrypted via `public_keys`), routes under `/api/support-bundles` gated by fixed roles `support.bundles:read|create|delete`, and four collectors (`basic`, `settings`, `db`, `plugins`).
- `FixedRoleRegistrations(serverAdminOnly)` grants the roles to `GrafanaAdmin`, plus `OrgAdmin` when `server_admin_only = false`.
- `pkg/infra/httpclient/harcapture/` already exists. It records datasource HTTP traffic into a context buffer and serialises HAR 1.2. Its package doc says redaction is **not** performed. It is used by `pkg/api/ds_query_diagnostics.go`, `ds_query_dashboard_diagnostics.go` and `pkg/services/diagnostics/`.
- `pkg/infra/httpclient/httpclientprovider/` builds the datasource HTTP client middleware chain (tracing, metrics, basic auth, custom headers, SigV4 for AWS, response limit, redirect limit, optional HTTP logger).
- `pkg/infra/log/log.go` has a per-name filter model (`logManager`, `logWithFilters`, `ReadLoggingConfig`, `Reload`). There is no in-memory log buffer today.
- `pkg/services/ngalert/ngalert.go` takes `httpclient.Provider`. `setting.go` defines `InstanceID`.
- The Go module list has no RFC 8785 (JSON canonicalisation) library.
- Metrics convention (`contribute/backend/instrumentation.md`): register on the injected `prometheus.Registerer` via `promauto.With(reg)`; do not use package-level `promauto`; put the full metric name in `Name`; use only pre-defined label values. `pkg/services/diagnostics/metrics.go` is the in-repo example.
- Frontend: `public/app/features/support-bundles/` (page, create form, legacy actions/reducers), route `/support-bundles` in `public/app/routes/routes.tsx` gated by `cfg.supportBundlesEnabled`, nav entry under Help (`help.navEntry.ts`). `frontend_settings.go` exposes `supportBundlesEnabled`.
- Migrations live in `pkg/services/sqlstore/migrations/`.
- `.specify/memory/constitution.md` is the unfilled template.

---

## R-01 Storage split: KV for bundles, SQL for constrained state

**Decision**: Keep bundle metadata and archive bytes in the existing KV store, with one added field `organization_id` (absent or `0` means instance-wide). Store share links, publishers, recipe runs and log-level overrides in new SQL tables.

**Rationale**:
- FR-040 requires existing bundles to keep working with no change to their download links. Leaving them in KV, with a default for the new field, needs no data migration.
- FR-019 (max 3 active links), FR-034 (one run per recipe per org) and SC-006 (cross-replica override state) need atomic conditional inserts and unique indexes. The KV store offers neither.

**Alternatives considered**:
- *Everything in KV*: rejected. No transactions and no unique constraint, so limits would race and idempotency would depend on luck.
- *Move bundles into SQL*: rejected. Requires migrating existing tar blobs, changes FR-040 behaviour, and is a larger change than the spec needs.

**Consequence**: `List()` still loads all KV values and filters by org in memory. This is acceptable because retention is 72 hours. Recorded as a known limit in the data model.

---

## R-02 Redaction: one pass over every file, before compression and encryption

**Decision**: Add `pkg/services/supportbundles/redaction`. `bundle()` passes every `SupportItem` through it before `compress()` and before `encrypt()`. The pass has three rules:
1. **Structured JSON** (`*.json`, and HAR `*.har` after parse): object keys whose name contains `password`, `secret`, `token` or `key` (case-insensitive) have their value replaced with `*********`. HAR entries additionally mask request and response headers in the credential set below, and URL query parameters whose names are credential-like.
2. **Credential headers** (case-insensitive): `Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, any header containing `api-key`, `apikey` or `x-api-key`, and any header containing `token`.
3. **Text files** (logs, summary markdown): line-level masking of `(password|secret|token|key)\S*\s*[=:]\s*\S+`.

Replacement is always `*********`, as the spec says.

**Rationale**: One choke point satisfies FR-014 for every current and future collector and cannot be skipped by a new collector. Doing it before encryption keeps the encrypted path equally redacted.

**Alternatives considered**:
- *Redact in `harcapture` at capture time*: rejected for this feature. It would change the existing diagnostics endpoints, whose maintainers chose verbatim capture on purpose, and it would hide the rule from bundles that are not HAR. It is still a valid follow-up for the diagnostics path (see Open items).
- *Redact per collector*: rejected. Easy to forget, and the spec says "every file".

**Risk accepted**: Over-masking, for example `keyword` or `public_keys` becoming masked. Tests pin the expected masking for the settings and HAR fixtures. Non-credential values that contain the words are masked too; this is preferred over leaking.

---

## R-03 Data-source health-check HAR capture

**Decision**: For each selected data source, run the health check under `harcapture.WithCapture(ctx)` and write one HAR file per data source. The check goes through the same backend path as the existing diagnostics code (`pluginClient.CheckHealth` in `pkg/api/datasources.go`), so plugin-side HTTP exchanges come back through the SDK `__har__` frame path that diagnostics already uses. The check is run under a 15-second deadline (edge case and FR-007 timeout).

Data sources with no health check (plugin does not implement `CheckHealth`) are recorded as `not checkable` in the summary, not as failures (spec edge case). Detection uses the plugin's capability (the SDK's "not implemented" response) and must be confirmed with a test plugin during implementation (Open items).

**Rationale**: Reuses a path that is already proven to deliver plugin HTTP traffic, so the new feature inherits its capture behaviour and limits (`maxCapturedTotalBytes`).

**Alternatives considered**: Re-implementing a health-check HTTP client in the bundle package. Rejected: it would not record the request exactly as the plugin sent it (FR-008), which is the point of the feature.

---

## R-04 Extra endpoint fetcher

**Decision**: `pkg/services/supportbundles/connectivity` fetches each extra URL with GET through `httpclient.Provider` from `pkg/infra/httpclient`, using the same options as other outbound server requests:
- timeout 15 s per URL (FR-009);
- redirects followed up to 10 (FR-009, a redirect loop stops at 10);
- response body read through a 64 KB cap (FR-007);
- scheme check: only `http` and `https`, validated at submission (spec scenario 4);
- at most `connectivity_max_endpoints` (default 10) per bundle;
- concurrency 5, so the worst case is about 30 s for 10 endpoints;
- each URL recorded into its own `harcapture` buffer, written into one `endpoints.har`.

Recipe `endpoint` steps are validated and fetched by the same function (FR-029, FR-045).

**Open point**: FR-011 says the same proxy and certificate settings as alert notifications must be used. The notifier path that owns those settings was not confirmed in this pass (Open items). The fallback is the `httpclient.Provider` already injected into `ngalert`, with the proxy and TLS settings it uses.

**Alternatives considered**: `net/http` default client. Rejected: no proxy or TLS parity with notifications (FR-011) and no HAR capture hook.

**Finding (T051)**: The outbound notification path is `services/notifications/webhook.go`, `NewTLSClient(tlsConfig)`. It sets `Proxy: http.ProxyFromEnvironment`, uses the webhook's TLS config (nil by default, so normal verification), and a 30 s timeout. It does not use `httpclient.Provider`. The default `httpclient.Provider` client also uses `http.ProxyFromEnvironment` and normal TLS verification (SDK `backend/httpclient`), so the endpoint fetch takes the proxy and TLS defaults from the injected provider. The parity test `TestConnectivityClientVerifiesTLSLikeNotifications` checks that both refuse an untrusted certificate. A structural comparison is not possible, because the provider returns a middleware `RoundTripperFunc`, not an `*http.Transport`.

---

## R-05 Server log excerpt: in-memory ring buffer

**Decision**: Add `pkg/infra/log/logbuffer.go`, a bounded ring of formatted log lines. It is attached to the log handler chain in `ReadLoggingConfig` after the level filter, so it holds only lines at the current effective level (spec Assumptions). Capacity is `server_log_lines` at startup (default 2,000, validated max 10,000). The `logexcerpt` collector copies the last N lines and records `replica` (from `cfg.InstanceID`, falling back to the hostname) in `basic.json`, which satisfies FR-013.

**Rationale**: The spec says the excerpt is an in-memory snapshot, lost on restart. A ring buffer bounds memory and time without touching the log files.

**Consequences**:
- A change to `server_log_lines` takes effect after restart. Recorded as a limit.
- If `[log] enabled = false` there is no buffer. The excerpt file then says so, rather than being missing.

**Alternatives considered**: Reading the log file from disk. Rejected: file rotation, multiple modes (syslog, console), and no bound on line count without reading the whole file.

---

## R-06 Runtime log-level overrides and the reconciler

**Decision**:
- Add `SetLoggerLevelOverride(name, level)` and `ClearLoggerLevelOverride(name)` to `logManager` in `pkg/infra/log/log.go`. They update the per-name filter and re-swap the affected named loggers, under the existing `mutex`. They reuse the code path of `initialize` for named loggers, so no new logging path is introduced.
- Store active overrides in `support_log_level_override` (`logger_name`, `level`, `created_at`, `ends_at`, `created_by`, `recipe_run_id`, `ended_at`).
- `pkg/services/supportbundles/schedule` runs a reconciler on every replica every **15 seconds**. Each tick: (a) applies every override with `ends_at > now` and `ended_at IS NULL` that was created after this process started; (b) reverts overrides whose `ends_at <= now`, setting `ended_at`; (c) claims and runs due recipe bundle steps (R-07).
- Reverting restores the level that was in effect before the override, which is the configured level for that name.
- Stop: sets `ended_at` and reverts immediately on the replica that handled the request. Other replicas revert within one tick. Idempotent: a second stop finds `ended_at` set and does nothing.

**Rationale**: SC-006 needs reversion within 1 minute on every replica. A 15-second tick on the shared database meets that with a margin, needs no settings-sync mechanism (which was not verified, see Open items), and survives restarts because state is in SQL.

**Restart semantics (decision, no stakeholder)**: FR-028 says a restart restores the level. A replica applies an override only if it was created after that replica started. So a restarted replica comes up at its configured level, as the spec requires, while the other replicas keep the override until its end time. The alternative, re-applying active overrides after restart, would contradict FR-028 for that replica. Recorded here for product review.

**Alternatives considered**:
- `time.AfterFunc` per override: lost on restart, and only on the replica that applied it. Rejected.
- Settings sync (the spec's dependency): mechanism not verified; would couple recipe timing to config propagation. Rejected for now.

---

## R-07 Recipe verification, canonical form and scheduled bundle steps

**Decision**:
- **Signature**: Ed25519 over the canonical JSON bytes of the recipe `body` object (everything except `signature`). Verification uses only the public key stored for the recipe's `publisher` identifier (FR-044).
- **Canonical JSON**: The in-repo encoder decodes the body with `json.Decoder.UseNumber`, rejects floats and non-integer numbers, and encodes with sorted object keys, no insignificant whitespace, `SetEscapeHTML(false)`, and UTF-8 strings. This matches RFC 8785 for the restricted grammar the recipe format allows (contracts/recipe-format.md). The grammar is documented so that a publisher tool and the verifier agree.
- **Verification order**: parse; find publisher by `publisher` identifier; reject unknown publisher; check `expiresAt` against now; verify signature; validate steps (logger names against the `[log] filters` set and the known logger list, levels, `log_level` duration ≤ 1,440 minutes, endpoint URLs, collector UIDs, `bundle.afterMinutes`). Any failure refuses the whole recipe; nothing is applied (FR-025, SC-007).
- **Recipe identity**: The recipe `id` plus org ID is unique in `support_recipe_run`. Re-applying returns the existing run (FR-034).
- **Scheduled bundle step**: `support_recipe_run` holds `bundle_due_at`, `bundle_state` (`scheduled`, `running`, `done`, `cancelled`). The reconciler claims a due step with an atomic conditional update (`WHERE bundle_state = 'scheduled' AND bundle_due_at <= now`), so exactly one replica creates the bundle. Stop cancels a scheduled step. If the bundle already exists, it is deleted with its links when the run is deleted (spec edge case).

**Rationale**: The signature covers a byte form that both sides can reproduce. The grammar restriction avoids the one hard part of JCS (number formatting), so no third-party encoder is needed.

**Alternatives considered**: Signing the raw JSON text. Rejected: whitespace and key order would make the signature brittle. Adding an RFC 8785 module: deferred, see the complexity table in plan.md.

---

## R-08 Publishers and the built-in Grafana Labs Support key

**Decision**:
- Publisher identifier = first 16 hex characters of SHA-256 of the 32-byte raw Ed25519 public key (FR-027).
- Three sources, merged at verification time:
  1. the built-in Grafana Labs Support key, in code, usable in every org (FR-026);
  2. instance publishers from `[support_bundles] recipe_publisher_keys`, usable in every org (FR-026, US6 scenario 3);
  3. organization publishers in `support_recipe_publisher` with `org_id` set, usable only in that org (FR-026).
- A publisher added by an org admin does not verify in another org (US6 independent test): the lookup is scoped to the recipe's org plus instance sources.
- Removing an org publisher stops future verification. Runs already applied keep their recorded state (US6 scenario 4).

**Blocked**: The built-in key's public key material is supplied by Grafana Labs and is not in this repository. Until it is supplied, the built-in source is an empty constant, so only instance and org publishers verify. Tests use a test publisher. This is a dependency of the Recipes work, not of the plan. See the final report.

**Alternatives considered**: Storing org publishers in `[support_bundles]` config. Rejected: org admins cannot edit server config (FR-026).

---

## R-09 Permissions and the scope gate

**Decision**:
- Existing actions stay: `support.bundles:read|create|delete` (FR-035).
- New actions: `support.bundles:share` (creating and revoking links) and `support.publishers:manage` (FR-035). Recipe apply and stop reuse `support.bundles:create` at org scope and the instance-scope rule at instance scope (FR-032).
- Fixed roles: writer (`create`, `delete`, `read`) and reader (`read`) are granted to `OrgAdmin` **always** (FR-036: org admins hold them in their own org). A new sharer role (`share`) and a publisher-manager role (`publishers:manage`) are granted to `OrgAdmin`, and to `GrafanaAdmin` in every case.
- **Scope gate** (`access.go`): a single function `canUseScope(user, scope)` decides instance-scope access. For `scope = instance` it requires `GrafanaAdmin` when `server_admin_only` is true (the default) and the action permission otherwise. For `scope = organization` it requires the action permission in the current org. Every handler that reads, creates, downloads, shares or deletes calls it, so an org admin cannot touch an instance bundle even though the role grant allows the endpoint.
- Share endpoints do not use RBAC at all for the anonymous path. The token is the grant (FR-037).

**Rationale**: The existing grants depend on `server_admin_only`, which is what made org bundles impossible. Splitting the RBAC grant from the instance-scope check keeps `server_admin_only` meaning "who can create instance-wide bundles" (FR-036) and keeps old callers working (SC-009).

**Behaviour change to call out**: With `server_admin_only = true`, org admins now reach the bundle endpoints. The list endpoint returns only their org's bundles and the scope gate rejects instance-scope access. This is intended by FR-001.

**Alternatives considered**: Changing `FixedRoleRegistrations` to grant by scope. Rejected: role grants are per org, not per bundle scope, so the gate has to be in the handler.

---

## R-10 HTTP API shape

**Decision**: Keep `/api/support-bundles` for existing callers. Add the new surface beside it (full contract: contracts/support-bundles-api.md):
- `POST /api/support-bundles` accepts an optional `scope` (`organization` | `instance`) and `extraUrls`. A request with only `collectors` (legacy) is treated as `instance` for GrafanaAdmin callers and as `organization` for others, and the response adds `organizationId` and `scope` (FR-005).
- Organization-scoped reads use the existing list endpoint, filtered by the current org in the handler.
- `POST /api/support-bundles/:uid/shares`, `DELETE /api/support-bundles/:uid/shares/:linkId`, `GET /api/support-bundles/shared/:token` (anonymous), `GET /api/support-bundles/shared/:token/files/:name`, `GET /api/support-bundles/shared/:token/download`.
- Recipes: `POST /api/support-bundles/recipes` (paste/verify), `GET /api/support-bundles/recipes`, `POST /api/support-bundles/recipes/:runId/stop`.
- Publishers: `GET|POST /api/support-bundles/publishers`, `DELETE /api/support-bundles/publishers/:id`.
- Anonymous routes are registered outside the signed-in group. Their handlers never call `ac.Middleware`, so they cannot be reached by a session-less request through any other path.

**Rationale**: Extends the current API rather than introducing a second bundle API, so the frontend and the legacy scripts stay on one resource.

**Alternatives considered**: A separate `/api/support/...` root. Rejected: duplicates the bundle resource and its KV store access.

---

## R-11 Share links

**Decision**:
- Token: 32 bytes from `crypto/rand`, encoded with `base64.RawURLEncoding` (43 characters). Link: `https://<grafana>/support/shared/<token>` built from `cfg.AppURL`-style root URL. Shown once at creation (FR-017).
- Storage: only `SHA-256(token)` in `support_bundle_share_link.token_hash` (unique index). The plaintext is never stored or logged.
- Limit: at most 3 active links per bundle, enforced by an `INSERT ... SELECT ... WHERE (SELECT COUNT(*) ...) < 3` statement, so two concurrent creates cannot both pass.
- Expiry: `expires_at = created_at + share_link_ttl` (default 168 h). Checked at every access, not only by cleanup (SC-005). Downloads do not change it (FR-022).
- Revocation: sets `revoked_at`; checked at every access.
- Bundle delete revokes all its links in the same handler (FR-021). Cleanup keeps a bundle while it has an unexpired, unrevoked link (FR-023).
- Not-found and expired return the same 404 body ("not found or expired") so existence is not revealed (spec edge case).
- No rate limiting, by design (spec edge case); the token length is the control.
- Encrypted bundles: share creation refused (FR-016).
- Download counter: `UPDATE ... SET download_count = download_count + 1, last_downloaded_at = ?` and a counter metric (R-12).

**Alternatives considered**: Storing the token in plain text for display later. Rejected by FR-017.

---

## R-12 Metrics

**Decision** (both in `supportbundlesimpl/metrics.go`, registered through `promauto.With(reg)` with the registerer injected into `ProvideService`):
- `grafana_support_bundle_creation_duration_seconds`, histogram, label `scope` with values `organization` and `instance` (FR-043).
- `grafana_support_bundle_share_downloads_total`, counter, no labels (FR-043).

Both names are fully written out in `Name`, with no `Namespace` split, as the instrumentation guide asks. Labels are pre-defined and bounded. No user input reaches a label.

**Alternatives considered**: A `grafana_` `Namespace` with split names (the diagnostics style). Rejected: the guide asks for full names in `Name`.

---

## R-13 Usage statistics and logging

**Decision**:
- Extend `getUsageStats` with: bundles created per scope; collectors selected (counter of selected collector UIDs); share links created; share downloads; recipes applied per publisher type (`builtin`, `instance`, `organization`) (FR-042).
- Log one `Info` line per create, download, share, delete, recipe apply and stop with `bundleId`, `orgId`, `userLogin`, and `shareLabel` for shares (FR-041). Logs never include the token or any recipe secret.

**Alternatives considered**: Per-event DB audit table. Rejected: the spec asks only for log lines and usage stats.

---

## R-14 Frontend structure and data fetching

**Decision**: Keep the `support-bundles` folder. Add `org/`, `viewer/`, `shares/`, `recipes/`, `publishers/` and `shared/` (see plan.md). New data fetching uses RTK Query in `state/api.ts` (AGENTS.md), not the legacy actions and reducers used by the instance page. The instance page keeps its current behaviour and only gains the rename and the always-included server-log note.

Routes: `/admin/support` (org page, Administration section), `/admin/support/recipes`, `/admin/support/publishers`, and `/support/shared/:token`, which is registered as a public route with no sign-in requirement (the same approach as public dashboards; confirm the exact pattern in `routes.tsx` during implementation). `/support-bundles` stays as the Server admin page.

Viewer rules: JSON and logs as text, never HTML. HAR as a request list with a detail pane (headers, status, timing, body as text only, spec Q3). Summary as a table. Encrypted bundles show download only (FR-016).

**Alternatives considered**: Extending the legacy actions and reducers. Rejected: AGENTS.md asks for RTK Query, and the new surface is large.

---

## R-15 Feature toggle and configuration

**Decision**:
- Feature toggle `supportCenter` in `pkg/services/featuremgmt/registry.go`, stage `FeatureStagePublicPreview`, with the stage and removal plan from FR-038. Regenerate with `make gen-feature-toggles`. Every new backend route and every new frontend route checks the toggle. When the toggle is off, the existing behaviour is unchanged.
- Configuration in `[support_bundles]` (contracts/configuration.md): `org_bundles_enabled` (true), `share_links_enabled` (true), `share_link_ttl` (`168h`), `server_log_lines` (2000, max 10000), `connectivity_max_endpoints` (10), `recipe_publisher_keys` (empty). Each new key is validated at startup, and invalid values fail startup with a clear message.

**Alternatives considered**: A separate `[support_center]` section. Rejected: FR-039 requires the existing section.

---

## R-16 Gates, testing and PR split

**Decision**:
- The constitution is the unfilled template, so AGENTS.md is the governing guidance (Constitution Check in plan.md).
- **Testing**: unit tests beside each new file; `TestIntegration*` for SQL stores so they run in the SQLite/MySQL/Postgres matrix; `synctest` for every time-based case (15-second endpoint timeout, 15-second reconciler, 1-minute restore bound, expiry at 7 days, 240-minute override); frontend Jest/RTL and Playwright per the testing skills.
- **PRs**: backend PR first (contracts and migrations), frontend PR second, depends only on the contract. Both behind `supportCenter`.

**Alternatives considered**: One combined PR. Rejected by AGENTS.md.

---

## Open items

These do not block the plan. Each has a stated fallback and a task for the first implementation step. None is marked resolved here.

1. **FR-011 notification proxy and TLS source** (R-04). The alert-notification HTTP settings were not located in this pass. Fallback: the injected `httpclient.Provider`. Task: find the notifier's proxy and TLS settings and add a parity test.
2. **Plugin "not checkable" detection** (R-03). The exact SDK response for a plugin without `CheckHealth` must be confirmed with a test plugin. Fallback: treat an unimplemented-method error as `not checkable`.
3. **Settings propagation between replicas**. The spec lists it as a dependency, but the mechanism was not confirmed. The plan does not rely on it (R-06). If it exists and is reliable, it can replace the 15-second reconciler for overrides only after measurement. This is not required for SC-006.
4. **Built-in Grafana Labs Support key** (R-08). **Blocked**: public key material must be supplied by Grafana Labs. The built-in source stays empty until then; all other recipe paths are testable with a test publisher.
5. **Diagnostics HAR redaction** (R-02). The existing diagnostics endpoints record credentials verbatim (documented in `harcapture`). Out of scope for this feature; flag for the security review and a possible follow-up.
6. **Restart semantics of log overrides** (R-06). Decided above (no stakeholder). Needs product confirmation.
7. **Frontend public route pattern** (R-14). Confirm how public dashboards register their anonymous route before writing the share page.
