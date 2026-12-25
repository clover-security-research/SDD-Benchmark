# Research: Workspace Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves the technical unknowns for the plan. No `NEEDS CLARIFICATION` markers remain in `plan.md`. Where the spec or PRD left a choice open, the decision below was made without a human reviewer, and it is listed under **Decisions made without a reviewer** so it can be confirmed later.

## Repository facts used

| Fact | Where | Used for |
|---|---|---|
| Analytics counts only work in projects where the user is an active `ProjectMember` (`project_projectmember__member`, `is_active`, `deleted_at` null) | `apps/api/plane/app/views/analytic/base.py` | Viewer visibility rule (FR-012) |
| Analytics computes groupings with `build_graph_plot`, `issue_filters`, and valid field lists | `apps/api/plane/utils/analytics_plot.py`, `plane/utils/issue_filters.py` | Reuse for widget measures and groupings (FR-010) |
| Analytics CSV/PNG export runs as a Celery task that sends email | `apps/api/plane/bgtasks/analytic_plot_export.py` | Pattern for digest email and CSV attachments |
| Celery beat schedule is declared in `plane/celery.py` with `crontab` and `schedule` | `apps/api/plane/celery.py` | Digest dispatcher and refresh schedule |
| `DeployBoard` and `ProjectDeployBoard` use a random `anchor` (uuid hex) for public links | `apps/api/plane/db/models/deploy_board.py`, `project.py` | Public link anchor pattern (FR-030, FR-034) |
| `Page.access` is a public/private switch for published pages | `apps/api/plane/db/models/page.py` | "Existing published-page sharing model" (spec Dependencies) |
| `url_security.py` provides an SSRF-safe requests adapter with IP pinning and `get_connection_with_tls_context` | `apps/api/plane/utils/url_security.py` | External metric fetches (FR-019 to FR-021) |
| `ip_address.py` provides `validate_url`, `is_blocked_ip` | `apps/api/plane/utils/ip_address.py` | Save-time URL checks (FR-020) |
| `encryption.py` encrypts configuration values | `apps/api/plane/license/utils/encryption.py` | Header value at rest (FR-018, SC-008) |
| `InstanceConfiguration` stores instance keys with an `is_encrypted` flag | `apps/api/plane/license/models/instance.py` | Instance-level switches (FR-039) |
| Workspace roles: `ROLE.ADMIN=20`, `MEMBER=15`, `GUEST=5`; `allow_permission` decorator | `apps/api/plane/app/permissions/base.py` | Role checks in dashboard views |
| `issue_hidden_from_guest` restricts project guests to issues they created when `guest_view_all_features` is off | `apps/api/plane/app/permissions/base.py` | Stricter guest rule (decision D3) |
| Test markers `unit`, `contract`, `smoke`, `slow`; `--nomigrations`; Docker test stack | `apps/api/pytest.ini`, `AGENTS.md` | Test layout |
| `apps/web` already depends on `recharts`; `packages/blocks` has chart wrappers (`charts/bar-chart`, `line-chart`, `pie-chart`, etc.) | `apps/web/package.json`, `packages/blocks/package.json` | Chart rendering (no new chart library) |
| `apps/space` is the logged-out app with its own `app/` routes and store | `apps/space/app` | Public page and embed host |

## Decisions

### D1. Backend location and API style
- **Decision**: New models in `plane/db/models/dashboard.py`; new DRF views in `plane/app/views/dashboard/`, routed in `plane/app/urls/dashboard.py`. Public reads live in `plane/app/views/dashboard/public.py` with `AllowAny`.
- **Rationale**: Matches how `analytic`, `page`, and `cycle` are organized. Keeps all authenticated routes in one place for permission review.
- **Alternatives considered**: A new Django app `plane/dashboards` (rejected: existing apps are split by concern, not by feature, and adding an app means new `INSTALLED_APPS` and migration plumbing); the `plane/space` package for public reads (rejected: `plane/space` is bound to project and deploy-board routes and would mix token rules).

### D2. Plane-data query engine
- **Decision**: Widget config stores a declarative spec (projects, measure, grouping, filters, columns, sort, limit) validated by a serializer. `plane/utils/dashboard/query.py` translates it into one ORM aggregation over `Issue.issue_objects`, reusing `issue_filters` for filter keys and the `build_graph_plot` groupings.
- **Rationale**: FR-010 forbids a custom query language, so the spec is a closed set of choices. Reusing the analytics groupings keeps numbers consistent with Analytics.
- **Alternatives considered**: Storing raw ORM kwargs (rejected: injection surface and no validation); per-widget SQL (rejected: duplicate logic and not portable).

### D3. Viewer visibility rule
- **Decision**: A viewer's visible project set is the set of projects where they have an active, non-deleted `ProjectMember` row (Analytics rule). In addition, a viewer whose role in a project is `GUEST` with `guest_view_all_features` off sees only issues they created in that project (the `issue_hidden_from_guest` rule).
- **Rationale**: The spec requires the Analytics rule (FR-012, Dependencies). The additional guest rule is stricter and prevents an agency guest from counting work they cannot open in the issue list. Analytics itself does not apply the extra rule; this is recorded as a known difference.
- **Alternatives considered**: Exactly the Analytics rule (rejected: would let a restricted guest see aggregate counts over work they cannot open, against the spirit of SC-005); a new permission model (rejected: duplicates existing rules).
- **Review flag**: Product should confirm whether Analytics should adopt the same guest rule later.

### D4. Result caching
- **Decision**: Redis via `django-redis`. Key = `dash:{dashboard_id}:{config_version}:{scope}:{visible_project_set_hash}:{filters_hash}`, where scope is `viewer` or `owner`. `config_version` increments on any widget edit. Owner-scope entries serve digests, public pages, embeds, and background refresh. TTL is 10 minutes for viewer scope and 10 minutes for owner scope, matching SC-010's window.
- **Rationale**: Scoped keys make a broader result unreachable from a narrower viewer (Edge Case; SC-005). Versioned keys make widget edits take effect at once (SC-010) without scanning the cache.
- **Alternatives considered**: Per-dashboard single key (rejected: leaks across viewers); database materialized results (rejected: more write load and more moving parts for 20,000 dashboards).

### D5. Public link and embed revocation
- **Decision**: `DashboardPublicLink` has a `public_version` integer and a random `anchor` (uuid hex, like deploy boards). Public page URLs use the anchor. Embed codes are signed (`django.core.signing` with a key derived from `SECRET_KEY`) and carry `dashboard_id`, `public_version`, and `issued_at`. Each embed load checks `public_version` and `is_enabled` against a Redis value cached for 30 seconds, and falls back to the database on a cache miss.
- **Rationale**: Revocation takes effect within 1 minute (FR-035, SC-004) and a 365-day code stays valid until revoked (FR-036) without a DB query on each load (SC-002).
- **Alternatives considered**: A table of embed tokens checked on every load (rejected: DB query per load against SC-002); JWT with PyJWT (acceptable, but `django.core.signing` needs no new dependency).

### D6. Digest scheduling and delivery
- **Decision**: Celery beat task `dispatch_due_dashboard_digests` runs every minute, selects digests whose `next_run_at <= now`, and enqueues `send_dashboard_digest(digest_id, trigger)`. `next_run_at` is computed in the digest's timezone with `zoneinfo`. Sends use `EmailMultiAlternatives` via the existing email connection, with one message per recipient. Each send writes a `DashboardDigestSend` row.
- **Rationale**: One-minute polling meets FR-029 (within 2 minutes) with margin. Per-recipient messages give each recipient their own unsubscribe link (FR-028).
- **Alternatives considered**: One Celery ETA task per digest (rejected: harder to edit or cancel and lost on Redis flush); a single email with many recipients (rejected: unsubscribe links differ per recipient).

### D7. External metric fetching
- **Decision**: `plane/utils/dashboard/external_fetch.py` uses `requests` with the `url_security` adapter, `allow_redirects=False` and manual redirect following (max 5), re-validating each target with `validate_url`. Timeout 10 s; body cap 1 MB via streamed read; the response must parse as JSON; the JSON path is resolved with a simple dot and index path (no expression language). Internal sources are allowed only when listed by a workspace admin, and loopback, link-local, and metadata addresses are always refused (`is_blocked_ip`).
- **Rationale**: Reuses the hardened SSRF path already used by webhooks; redirect re-checking is required by FR-019.
- **Alternatives considered**: `requests` default redirects (rejected: bypasses the address check on redirect); JMESPath (rejected: new dependency, and FR-010 spirit suggests a closed syntax).

### D8. External metric refresh and history
- **Decision**: Each external widget has `refresh_interval_minutes` in {5, 15, 60}. Celery beat runs every 5 minutes and refreshes widgets whose `next_fetch_at` has passed and whose dashboard was opened in the last 7 days. Samples are stored in `ExternalMetricSample`; a daily task deletes samples older than 30 days (Assumption 16).
- **Rationale**: Matches the allowed intervals and SC-007; 5-minute polling is the finest interval in the spec.
- **Alternatives considered**: Fetch on view (rejected: slow views and an outbound request per viewer).

### D9. Secrets
- **Decision**: The header name is stored in clear text; the header value is encrypted with `plane/license/utils/encryption.py` and is never serialized by any serializer used outside the editor scope. The serializer returns `has_header: true` instead of the value. A non-editor duplicate clears the header and sets `needs_credentials: true` (FR-008, Assumption 10).
- **Rationale**: Satisfies FR-018, FR-023, SC-008 and keeps the field out of logs by using a write-only serializer field.
- **Alternatives considered**: Storing the header in clear text (rejected: a database dump would expose tokens).

### D10. Feature flags and switches
- **Decision**: Two switches. Instance switches (`dashboards_enabled`, `public_dashboards_enabled`, `external_metrics_enabled`) live in `InstanceConfiguration`. Workspace switches (`dashboards_enabled`, `public_dashboards_enabled`, Internal sources, digest sender name) live in a new `WorkspaceDashboardSettings` row, one per workspace, created on first read. Both default to on (Assumption 18). An instance switch overrides a workspace switch.
- **Rationale**: Matches FR-039, FR-040 and the PRD §11 default. `InstanceConfiguration` is the existing instance-level store.
- **Alternatives considered**: A new feature-flag service (rejected: none exists in the repo for this scope).

### D11. Frontend placement and stack
- **Decision**: Builder and viewer in `apps/web` under `(projects)/dashboards`, next to Analytics. Public page and embed in `apps/space/app/dashboards/`. Charts: recharts via `packages/blocks` wrappers. Primitives from `@makeplane/propel`. Stores under each app's `store/`.
- **Rationale**: Follows AGENTS.md structure and keeps logged-out routes in the logged-out app.
- **Alternatives considered**: Public pages in `apps/web` (rejected: the web app requires sign-in for all routes).

### D12. Digest and public content from owner view
- **Decision**: `plane/utils/dashboard/snapshot.py` computes the owner-view snapshot using the owner's visible project set. Digests, public pages, and embeds read this snapshot. Public and embed payloads contain only totals and chart labels (FR-033); no titles, comments, names, or contact details.
- **Rationale**: FR-022, FR-027 and Assumption 5.
- **Alternatives considered**: Per-recipient rendering (rejected by FR-026).

### D13. Dashboards-owner-left handling
- **Decision**: When the owner is no longer an active workspace member or loses project access, the dispatcher skips their digests and the public/embed views return an "unavailable" state. Workspace admins get an activity-feed notice and a notification from `plane/bgtasks/notification_task.py`.
- **Rationale**: Assumption 8 and the edge case in the spec.
- **Alternatives considered**: Silently transferring ownership (rejected: changes who sees data without consent).

### D14. Widget PNG renderer
- **Decision**: No server-side chart renderer in v1. `GET dashboards/{id}/widgets/{widget_id}/png/` returns `501` with `code: png_renderer_unavailable` after the viewer check, so a non-viewer still gets `404`. Widget images for people using the app are rendered in the browser from the same recharts components (`packages/blocks` wrappers), and the browser saves the file. The CSV export is server-side and real.
- **Checked first**: `apps/api/plane/bgtasks/analytic_plot_export.py` sends CSV and an HTML email. It has no chart-image code path to reuse. `apps/api/pyproject.toml` has no matplotlib, Pillow, plotly, kaleido, weasyprint or headless-browser package.
- **Options considered**: (a) Server render with matplotlib or Pillow: a new dependency with font and locale handling, and a second chart implementation that would not match the web charts. (b) Headless browser (Playwright or Chromium) in the API image: large image and a new runtime process, out of proportion for v1. (c) Client renders and uploads the PNG to the API for storage: needs a storage model, retention and an upload route, none of which exist in the contract. (d) Chosen: browser rendering for downloads, and `501` on the endpoint until a renderer is chosen.
- **Open item (blocks later tasks)**: digest emails (T049, "a light-theme image per widget") and public-page PNGs (T069, "public visitors get PNG only") have no image source under this decision. Before T049 and T069 are built, a reviewer must pick one of: (a) a server renderer added with `uv add`, (b) the client-upload path with storage, or (c) drop the PNG from email and public pages. This section records the choice for the download endpoint only.

## Decisions made without a reviewer

These were open in the PRD or spec. The decisions above are the recommended defaults. Each one is listed so a reviewer can change it before tasks are generated.

1. **D3 guest rule**: Restricted guests see only their own issues in counts, stricter than Analytics. Reason: SC-005.
2. **D10 defaults**: Workspace and instance switches default to on (Assumption 18), while FR-040 is read as a per-workspace toggle.
3. **D5 signing**: Embed codes use `django.core.signing` instead of a new JWT path. Reason: no new dependency.
4. **D4 TTL**: Results cached 10 minutes. Reason: SC-010 gives 10 minutes for edits to reach viewers.
5. **Public host**: `apps/space`, not `apps/web`. Reason: logged-out routes.

## Open review items carried from the spec

These are product or privacy decisions that the spec already marks **Review**. Planning does not resolve them; they gate launch.

- Assumption 5: aggregate numbers from private projects appear on public pages and embeds.
- Assumption 10: header-value handling on duplicate.
- Assumption 13: digest CSV contains work-item titles and assignee names for external recipients.
- Assumption 7: one cached lookup per embed load must still meet SC-002.
