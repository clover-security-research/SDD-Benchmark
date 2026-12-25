# Research: Workspace Dashboards

Findings come from reading the repository. Each item resolves a planning unknown; none needed outside input.

## R1. Feature flag system
- **Finding**: The repo has no feature-flag system (no `FeatureFlag` model or `useFlag` hook). The spec's "reuse the feature-flag system" assumption does not hold here.
- **Decision**: Add a small `plane.utils.dashboards.feature` helper. The `dashboards` flag is `DashboardWorkspaceSettings.is_enabled` (per workspace, default **off** until GA). Instance toggles are `InstanceConfiguration` keys `DASHBOARDS_ALLOW_PUBLIC` and `DASHBOARDS_ALLOW_EXTERNAL_METRICS` (default `1`), added in `utils/instance_config_variables`. The workspace endpoint exposes the resolved booleans to web and Space.
- **Rationale**: Matches how other instance toggles work (`ENABLE_SIGNUP` etc.) with no new infrastructure. Per-workspace gating stays possible.
- **Alternatives**: env-var-only flag (not per workspace); building a general flag service (out of scope).

## R2. Visibility resolution
- **Finding**: Workspace analytics scopes by active `ProjectMember` rows (`get_analytics_filters`). Restricted guests (`guest_view_all_features=False`) see only issues they created (`issue_hidden_from_guest`). Workspace admins are not exempt from membership in the dashboard rule (FR-015 says projects the *viewing person belongs to*).
- **Decision**: `VisibilityScope(project_ids, restricted_project_ids, user_id_for_restricted)` is built from active `ProjectMember` rows intersected with the widget's projects, excluding archived/deleted projects. Restricted guests add `created_by=user` for the projects where `guest_view_all_features=False`. The scope hash is the digest of the sorted project IDs, the sorted restricted IDs, and the user ID **only when restricted** (so identical scopes still share cache entries, as FR-016 allows).
- **Rationale**: One choke point; cache correctness follows from the key.
- **Alternatives**: per-user cache keys (hit rate fails SC-003); trusting the endpoint caller to filter (error-prone).

## R3. Widget compute engine
- **Decision**: One ORM aggregation per widget over `Issue.issue_objects` filtered by scope + widget filters + dashboard filters. Measures: count, estimate points (sum of `estimate_point` values), cycle progress (completed/total in cycle). Group-bys map to annotated columns. Assignee and label groupings use the through tables. Table widgets are limited to 50 rows with allow-listed columns.
- **Rationale**: Mirrors existing analytics code (`build_analytics_chart`), keeps queries index-friendly. No custom query language (out of scope).
- **Alternatives**: raw SQL (harder to keep visibility rules aligned).

## R4. Result cache
- **Decision**: Redis via `django_redis`, key `dash:res:{workspace_id}:{widget_id}:{widget_version}:{filters_hash}:{scope_hash}`, TTL 5 min; dashboard request is a batch endpoint (one call returns all widgets) to meet the 800 ms target. A per-key lock (`cache.add`) prevents stampedes at Monday-09:00 load. A widget config edit bumps `version`, so old entries are never read.
- **Rationale**: Satisfies FR-016, the "older cached results never shown" edge case, and SC-003 (many viewers share a scope).
- **Order of operations**: authenticate → authorize dashboard → build scope → cache read. Access removal is therefore effective on the next request (FR-005) even with warm caches.

## R5. Public revocation within 1 minute
- **Decision**: Public page address = `anchor` (random 32-byte URL-safe token, stored with a unique index, same pattern as `DeployBoard.anchor`). Embed code = Django `signing` token over `{share_id, generation, exp}` (365 days). Verification checks signature and expiry (no DB) and then a Redis **share-state** entry `dash:share:{share_id}` = `{generation, active}` with a 30 s TTL, populated from the DB on miss. Every state change (toggle off, rotate, dashboard delete, workspace/instance disable, owner ineligible) writes the DB, bumps `generation` where relevant and deletes the Redis key synchronously. Worst case, a missed delete expires within 30 s, below the 60 s requirement.
- **Rotate**: bumps `generation`, so old embed codes and the old anchor (anchor is regenerated) fail.
- **Rationale**: One Redis GET per load keeps the embed path well under 300 ms; the revocation bound is explicit.
- **Alternatives**: stateless-only JWT (cannot revoke); DB lookup per load (slower, more load on the primary).
- **Public response cache**: keyed by `share_id:generation:widget_version`, TTL 30 s.

## R6. External metric fetching (SSRF)
- **Finding**: `plane.utils.url_security` already provides pinned, per-hop validated fetch with redirect following, plus `read_capped_body`; `plane.utils.ip_address.is_blocked_ip` covers private, loopback, link-local, CGNAT and IPv6 transition ranges.
- **Decision**: Wrap them in `utils/dashboards/external.py`, with timeout 10 s, 1 MB cap, 5 hops, and `allowed_ips` = the workspace's Internal sources **minus** any loopback, link-local or metadata range (filtered when parsing and again at fetch time). Save-time validation (http/https, no localhost) uses the same module. JSON path uses a small dependency-free dotted/bracket path evaluator (`a.b[0].c`) and requires a finite number.
- **Rationale**: Reuses security-reviewed code; FR-022/023 and SC-011 are covered by the pinned connection. Test connection returns status plus a 4 KB excerpt, editors only, throttled per user and per widget.
- **Alternatives**: new HTTP client; a JSONPath library (extra dependency for a simple need).

## R7. Header secrets
- **Decision**: Store the header value in `DashboardWidget.secret_header_value` encrypted with `encrypt_data` (Fernet from `SECRET_KEY`). Serializers never include it; they expose `has_secret: bool` and the header *name*. An update with an absent or null `header_value` keeps the stored one; an explicit new string replaces it. It is excluded from activity payloads, logs (log scrubbing in fetch errors), and duplicate (unless the duplicator is the owner or an editor of the source).
- **Rationale**: FR-020 as written; the same encryption helper already exists.

## R8. Digests
- **Scheduling**: a beat task every minute scans `DashboardDigest` rows whose `next_run_at <= now`, claims each with `UPDATE ... WHERE next_run_at = old` (once-per-occurrence, DST-safe because `next_run_at` is computed in the digest's timezone via `zoneinfo` and stored in UTC), then enqueues one send task per digest. The send task fans out per recipient.
- **Content**: Member recipients: skip if no access, build the scope for that member, render PNGs from the member-scoped results. External recipients: aggregate-only scope = digest author's ∩ owner's project memberships, assignee names anonymized, Table widgets show the row count only, no CSV. Each email is a separate message with `unsubscribe` token = signed `{digest_id, recipient_id}`; the unsubscribe endpoint needs no login and only flips that recipient.
- **Send now**: owner/editor only, throttled (e.g. 3 per digest per 10 min), trigger recorded as `manual`.
- **Logging**: `DashboardDigestRun` rows (digest, trigger, recipient count, status).
- **Rationale**: Follows existing `bgtasks` + `django_celery_beat` pattern and the `templates/emails` convention.

## R9. Rendering
- **PNG**: `matplotlib` with the Agg backend in the worker, light theme (decision 10 in the spec). Deterministic with no browser. Alternatives: `sharp` in `apps/live` from SVG (cross-service hop), headless Chromium (heavy).
- **Web grid**: use `react-grid-layout` (12 columns, draggable and resizable). Charts: use whatever the existing analytics UI uses in `@plane/propel` charts. Confirm during implementation which chart components Propel exports; fall back to Recharts only if Propel lacks the type.

## R10. External refresh scheduling
- **Decision**: A beat task every minute selects external widgets whose `next_fetch_at <= now`, whose dashboard `last_opened_at` is within 24 h, and whose workspace/instance allow external widgets; it enqueues fetches in chunks over a rate-limited queue with a per-host concurrency cap. Opening a dashboard updates `last_opened_at` at most once per 5 min (a cache guard). 20,000 dashboards in 5 min is about 67 dashboards/s fan-out; chunked tasks and the global thread pool cover it.
- **Last-good value**: `last_value`, `last_value_at`, `history` (bounded to the last 48 points for the sparkline), `last_error` (editors only).

## R11. Public renderer
- **Decision**: `apps/space/app/dashboards/[anchor]` and an embed route fetch `/api/public/dashboards/...`. The API returns a purpose-built `PublicWidgetSerializer`: label+value series only; an assignee dimension is replaced with "Assignee N"; the project label shows only if the owner marked the project as exposed (otherwise "Project N"); Table → `{row_count}`; External → `{value, unit, sparkline}`. A separate serializer, not a field-filtered shared one, so that new fields never leak by default (FR-040).
- Embed uses a frame-friendly CSP (`frame-ancestors *` for the embed route only); the public page does not.

## R12. Activity feed
- **Finding**: Workspace-level activity is only user-activity today; there is no generic workspace activity model.
- **Decision**: Add `DashboardActivity` (workspace, dashboard, actor, verb, field, old/new values) written by `dashboard_activity_task`, and expose it at `GET /workspaces/<slug>/dashboards/activity/`. Surface it in the existing workspace activity area where the web app lists activity. Secrets are never included.

## R13. Concurrency
- **Decision**: Optimistic concurrency via `version` on widgets and a `layout_version` on the dashboard; PATCH requires `If-Match`/`version` and returns 409 with the current server state on mismatch (spec edge case).

## R14. Rate limits (spec says "chosen defaults")
Test connection 10/min/user; Send now 3/10 min/digest; public and embed 120/min/IP and 600/min/share; unsubscribe 20/min/IP. Add the scopes to DRF `DEFAULT_THROTTLE_RATES` in `settings/common.py`.
