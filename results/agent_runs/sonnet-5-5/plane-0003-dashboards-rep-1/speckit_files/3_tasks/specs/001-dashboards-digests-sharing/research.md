# Phase 0 Research: Dashboards

All Technical Context unknowns are resolved below. The constitution is an unfilled template, so there were no constitution-driven constraints; `AGENTS.md` conventions were used instead.

## Repository findings that shape the design

- Latest DB migration is `0125_reset_project_deploy_board_identity`; the legacy home-dashboard models were renamed `DeprecatedDashboard*` (migration 0090), so the name `Dashboard` is free. New table names are prefixed `dashboard_` to avoid any clash.
- No feature-flag framework exists in this checkout (`grep` finds none). FR-009 needs a workspace-level `dashboards` flag.
- Published-project sharing uses `DeployBoard` (`plane/db/models/deploy_board.py`) with an `anchor` (`uuid4().hex`), served unauthenticated from `plane/space/views`.
- SSRF-safe outbound fetch already exists: `plane/utils/url_security.py` (`pinned_fetch_following_redirects`, `read_capped_body`) on top of `plane/utils/ip_address.py` (`is_blocked_ip`, `resolve_and_validate`). Webhooks use env `WEBHOOK_ALLOWED_IPS` / `WEBHOOK_ALLOWED_HOSTS`.
- Fernet helper: `plane/license/utils/encryption.py` (key derived from `SECRET_KEY`).
- Instance toggles live in `plane/utils/instance_config_variables/core.py` (+ admin app UI).
- Analytics visibility: `plane/app/views/analytic/*` filters by `project__project_projectmember__member=request.user` (active, not deleted); the project listing at `analytic/base.py` ~L430 handles guests; project model has `guest_view_all_features` (restricted guests see only items they created/are assigned — must be mirrored in the dashboard engine).
- Beat schedule in `plane/celery.py` (DatabaseScheduler); Redis available via `django-redis`; throttles live in `plane/throttles` and `plane/*/rate_limit.py`.
- No Pillow / matplotlib / headless browser in `apps/api/pyproject.toml`.

## Decisions

### R1 — Feature flag (FR-009)
- **Decision**: `WorkspaceDashboardSettings.dashboards_enabled` (default **False** until rollout) gated additionally by an instance env `ENABLE_DASHBOARDS` (default on in self-managed 1.13). A single helper `dashboards_enabled(workspace)` is called by a DRF permission mixin, the public views, the beat tasks and the web navigation (exposed in the workspace/user-settings payload).
- **Rationale**: no flag system exists; a per-workspace column is the smallest thing that satisfies "API refuses, links/digests stop when off" and lets Cloud ops flip it by workspace.
- **Alternatives**: environment-only flag (not per workspace); introducing a new flag service (out of scope, large).

### R2 — Audience-scoped computation (FR-013/014, D2, D3, D7)
- **Decision**: Introduce an `Audience` value object: `kind ∈ {viewer, owner_aggregate}`, `user_id`, `workspace_role`, and the **sorted set of visible project IDs + a per-project restricted-guest map**. `scope_hash = sha256(kind | sorted project ids | restricted-guest project ids)`. The widget's configured projects are *intersected* with the audience's set before any query. Cache key = `dash:res:{widget_id}:{config_version}:{scope_hash}:{filters_hash}`.
- **Rationale**: viewers with identical access share results (SC-003) but never see data from broader access; editing a widget bumps `config_version`, so old keys are unreachable (US6.3). "Narrower or equal only" is satisfied by exact-scope matching (strictly safer than subset reuse).
- **Alternatives**: per-user cache (poor hit rate at Monday peak); computing broad then filtering (impossible for aggregates).

### R3 — Query engine
- **Decision**: Reuse `plane/utils/build_chart.py` x-axis/y-axis mappers where they fit; add dashboard-specific measures (count, estimate points, cycle progress) and group-bys (created/completed date). Implementation is a whitelist-driven builder: only enumerated measure/group-by/filter keys are accepted (no free-form queries — out of scope), so there is no injection surface.
- **Restricted guests**: the engine applies the same issue-visibility rule as Analytics for guests (`guest_view_all_features=False`) via one function `visible_issues(audience)`; tests assert parity with the Analytics endpoint.

### R4 — Co-editing and roles (FR-001–003, FR-008)
- **Decision**: Role resolution is computed per request from DB (no caching of permissions) → access changes apply on the next request. Permission classes: `DashboardViewPermission` (owner, editor, specific viewer, workspace member if mode=workspace, workspace admin only when mode=workspace), `DashboardEditPermission`, `DashboardManagePermission` (owner or workspace admin — sharing, ownership, delete, public toggle). Workspace admins are deliberately *not* viewers of private/specific dashboards (spec US2.5).
- Concurrency: "last save wins per widget" → widgets saved individually with `config_version`; layout saved as a single JSON of `{widget_id: {x,y,w,h}}` merged server-side so a stale layout save cannot delete widgets.
- Unlisted-in-list rule: list queryset filters by role at SQL level so non-authorized dashboards never appear.

### R5 — Editor project picker & hidden projects (D1, edge case)
- **Decision**: The picker endpoint returns the *requesting editor's* projects only. The widget serializer emits, for each widget, `projects` entries filtered to the requester's visible set, with **no** hint that other projects exist (no count, no placeholder). Saving a widget by an editor preserves project IDs the editor cannot see (merge: server keeps the hidden IDs, replaces only the visible subset), and rejects adding any project the editor is not a member of.

### R6 — Chart images for digests
- **Decision**: Add **Pillow** (`uv add Pillow==<pinned>`) and render PNGs server-side with a small drawing module (bar, line, pie/donut, number tiles), light theme only (spec). Digest emails attach images inline (CID) and repeat numbers as HTML text for accessibility. Table CSV attachments produced with the existing `plane/utils/csv_utils.py` conventions.
- **Rationale**: no headless browser or renderer exists in the repo; a browser in the worker image is heavy and a new attack surface for rendering user content. Pillow ships wheels (no system libs).
- **Alternatives**: matplotlib (heavy); headless Chromium (ops cost, SSRF surface); `cairosvg` (system libs).
- **Risk**: visual fidelity vs the web charts is simplified; accepted for v1.

### R7 — External metric fetch (FR-017–023, D4, D5, D9)
- **Decision**: `external_metric.fetch()` calls `pinned_fetch_following_redirects` with `allowed_ips/hosts` computed by policy: on self-managed, workspace *Internal sources* (hosts/CIDRs) merged in; on Cloud (`IS_CLOUD`-style instance check, falling back to a `DASHBOARDS_HONOR_INTERNAL_SOURCES` env defaulting to true only for self-managed) the list is ignored. Requests are made **without** the credential header on any hop whose host differs from the configured host, which requires a per-hop header policy: implemented by looping hops in `external_metric.py` using `pinned_fetch` (single hop) instead of the redirect helper, so the header can be dropped when `urlsplit(hop).hostname != configured_host`. Limits: 5 hops, 10 s timeout, 1 MB via `read_capped_body`. JSON path via a small, safe dotted/bracket evaluator (no `eval`, no `jsonpath` library execution of expressions).
- **Secret storage**: header *value* encrypted with Fernet in `DashboardWidget.secret_blob`; serializers expose only `header_value_set: bool`. A save without a new value keeps the old one; changing the **URL host** or header **name** requires re-entering the value (prevents exfiltrating the secret to a new host via an edit).
- **Logging**: fetch logging records widget id, status, latency only — never headers or body; error excerpt stored (truncated 1 KB, control chars stripped) in `last_error` and returned only to owner/editors.
- **Instance toggle**: `ENABLE_EXTERNAL_METRICS`; when off, create/test/refresh refuse and widgets serialize as `disabled`.
- **Test connection**: owner/editor only, throttled, same policy, returns status + first 4 KB.

### R8 — Public page and embeds, revocation (FR-031–036, D6)
- **Decision**: `DashboardPublicLink` row holds `anchor` (new `secrets.token_urlsafe(32)`, unique — not the predictable-length `uuid4().hex` default) and `epoch` (int). Embed token = `django.core.signing`-style HMAC token over `{dashboard_id, link_id, epoch, issued_at}` with 365-day max age. Validation: verify signature + age, then compare token epoch with **Redis** value `dash:pub:epoch:{link_id}` (and a `dash:pub:off:{dashboard_id}` tombstone). Any revocation event (off, rotate, delete, owner deactivated, workspace/instance switch off) increments the epoch / sets the tombstone synchronously with the DB change, giving revocation effective immediately, far inside the 60 s budget. If Redis is unavailable the endpoint **fails closed** (404-equivalent).
- Public payloads are built by a dedicated *allow-list serializer* (never the app serializer), computed with `owner_aggregate` audience. Table widgets return `{row_count}` only; endpoints for rows/CSV do not exist on the public router.
- One uniform "not available" response (same body, status 404, same headers) for unknown/disabled/expired/rotated.
- Public results come from the pre-warmed owner-aggregate cache so embed loads do no DB work (SC-009): cache hit → no DB. On a cache miss (rare, since pre-warm keeps public scopes hot) the widget is computed synchronously once under a per-key lock.
- Rate limit: new `PublicDashboardThrottle` (per IP via `get_client_ip`), plus a stricter one for unsubscribe.
- Embeds: iframe served from `apps/space`; `Content-Security-Policy: frame-ancestors *` only on the embed route, `X-Frame-Options` omitted there, and retained (DENY) on the public page.

### R9 — Digests (FR-024–030, D2, D3)
- **Decision**: Beat task `dispatch_due_digests` every minute: select enabled digests whose `next_run_at <= now`; for each, `INSERT` a `DigestRun(digest, occurrence_at)` guarded by unique constraint → exactly-once per occurrence even with retries/parallel workers; then enqueue `send_digest_run`. `next_run_at` is recomputed with `zoneinfo`; DST gap → next valid minute; DST overlap → first occurrence only. A 2-minute SLA is met by 1-minute ticks plus a dedicated queue.
- Per-recipient content: members → `Audience(viewer)` of that member (active workspace member check at send time); external → `owner_aggregate` content computed once and shared. Members' Table CSV is produced from their audience; externals get none. Recipients removed from the workspace are skipped.
- Owner deactivated → digests paused (D11).
- Unsubscribe: per-(digest, recipient) HMAC token (`salt=dashboard-digest-unsub`), `/unsubscribe/<token>` on the public router, idempotent, reveals nothing; rate-limited.
- Header safety: subject/sender name validated to reject `\r`/`\n` and control characters at the serializer and again at send.
- Send now: throttled to 5/hour/digest and a workspace-wide ceiling; logged with `trigger=manual`.
- Logging: `DigestRun` stores digest id, trigger, recipient count, status.

### R10 — Pre-warming and performance (FR-040, US6)
- **Decision**: Beat task every 10 min fans out per workspace → per dashboard chunks (`prewarm_dashboard`) for dashboards with `last_opened_at` within 7 days. Scopes to warm: the owner-aggregate scope plus the top-N viewer scopes recorded in a Redis sorted set `dash:scopes:{dashboard_id}` updated on each open (store only `scope_hash` + the project-id list, never user ids). Cache TTL 10 min (spec: widget result lifetime).
- A dashboard load endpoint returns all widget results in one call (batched, cache-first) to hit p95 < 800 ms; the frontend does not issue N requests. Results for widgets are computed in a thread-safe way with a per-key lock (`cache.add`) to prevent stampedes at 09:00.
- Throughput: 20,000 dashboards / 5 min ≈ 67/s; chunked Celery fan-out with a dedicated queue; validated with the load test in quickstart.
- External metric refresh is a separate task honoring each widget's 5/15/60-minute interval; history kept to a bounded number of points (e.g., 100).

### R11 — Activity feed and notifications (FR-038, D10)
- **Decision**: Reuse the workspace activity mechanism if one exists for workspace-level events; otherwise add `DashboardActivity` rows (actor, verb, field, old/new) shown in the existing activity UI patterns. Because workspace-level activity infrastructure for non-issue entities was not found in the quick scan, the plan adds a small `DashboardActivity` model (see data-model) and surfaces it in the dashboard's activity panel and workspace activity listing. The owner is notified by email when an admin turns on public access.

### R12 — Metrics (FR-039)
- **Decision**: Emit structured logs/counters through the existing logger and OTLP setup (`plane/utils/logging.py`, `otlp_endpoints.py`) with names `dashboards.*`; persist only low-cardinality counters in Redis → telemetry task. No new analytics store.

### R13 — Frontend
- **Decision**: Grid via a maintained React grid layout library already present in the repo if any (check at implementation time with `pnpm why react-grid-layout`); otherwise add `react-grid-layout` through the `catalog:` mechanism. Charts via propel chart components used by workspace Analytics. Presentation mode = route flag hiding the app chrome + `setInterval` refresh (5 min). Viewer filter changes live in component/MobX state only and are sent as query params; saved defaults require edit permission.
- i18n: new `dashboards.json` in every locale directory, `en` authoritative; use the `translate` skill and run `sync:check`.

### R14 — Migration safety (FR-041)
- **Decision**: One migration creating only new tables (+ indexes) and a second one for instance/workspace defaults if needed; no `RunPython` backfills, no alterations of existing tables. Regenerate `migrations_lockfile.txt` with `makemigrations`.

## Open items / risks (none block the plan)

1. Unified "workspace activity feed" for non-issue entities was not confirmed in the repo; R11 assumes adding `DashboardActivity`. Revisit during task generation after reading `plane/bgtasks/issue_activities_task.py` patterns.
2. Pillow chart fidelity (R6) is intentionally basic.
3. Grid library choice (R13) is verified at implementation time.
4. Cloud vs self-managed detection for Internal sources (R7) needs a single authoritative setting; plan uses a dedicated env var so behavior is explicit and testable.
