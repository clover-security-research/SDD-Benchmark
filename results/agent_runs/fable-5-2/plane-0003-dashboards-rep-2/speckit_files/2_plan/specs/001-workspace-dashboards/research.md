# Phase 0 Research: Workspace Dashboards

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here from the specification and from what the repository already does. Each entry gives the decision, why, and what else was considered. Entries marked **[Confirm]** are the ones most worth a second look by the PRD author or engineering lead.

## 1. What the repository already provides

| Need | Existing code | How the plan uses it |
|---|---|---|
| Backend stack | Django 5.2, DRF 3.18, Celery 5.5 (+ `django_celery_beat`), PostgreSQL (psycopg 3), Redis (`django_redis` cache), Python 3.12, uv | New code is added to `apps/api/plane` in the existing apps (`db`, `app`, `space`, `license`, `bgtasks`, `utils`) |
| Visibility rule of workspace Analytics | `plane/utils/date_utils.py::get_analytics_filters` — work items of non-deleted, non-archived projects in which the user has an active `ProjectMember` row | Reused as the base of the dashboard scope (decision 4) |
| Guest visibility inside a project | `plane/app/views/issue/base.py` — a project guest sees only work items they created unless `project.guest_view_all_features` | Same three-way rule applied per project in the dashboard scope |
| Chart aggregation | `plane/utils/build_chart.py` (`x_axis_mapper`, `build_analytics_chart`) | Extended with the estimate-points and cycle-progress measures |
| Publishing mechanism | `plane/db/models/deploy_board.py::DeployBoard` (`anchor`, `entity_name`, `entity_identifier`, `is_disabled`), public API under `api/public/` (`plane/space`) and the `apps/space` app | A `dashboard` entity type is added (decision 9) |
| Protected outbound fetch | `plane/utils/url_security.py` (`pinned_fetch`, `read_capped_body`) and `plane/utils/ip_address.py` (`is_blocked_ip`, `resolve_and_validate`) — resolve once, validate, connect to the validated IP, never auto-follow redirects | Used for every external-metric request (decision 6) |
| Secret storage | `plane/license/utils/encryption.py` (`encrypt_data` / `decrypt_data`, Fernet keyed from `SECRET_KEY`) | Used for the header value (decision 7) |
| Instance switches | `plane/license/models/instance.py::InstanceConfiguration` + `plane/utils/instance_config_variables/core.py` + `get_configuration_value` | Three new keys (decision 12) |
| Email | `EmailMultiAlternatives` + `get_email_configuration()` + `templates/emails/**` | Digest email (decision 8) |
| Spreadsheet-safe text | `plane/utils/csv_utils.py::sanitize_csv_row` | Used for every CSV the feature produces |
| Rate limiting | DRF throttles: global `AnonRateThrottle` (30/min), `plane/throttles/asset.py`, `plane/authentication/rate_limit.py` | New scoped throttles in `plane/throttles/dashboard.py` (decision 13) |
| Charts in the UI | `packages/blocks/src/charts/*` (recharts) | Widget renderers are built on them |
| Sidebar entry and wording | `apps/web/components/workspace/sidebar/user-menu.tsx` already links to `/:workspaceSlug/dashboards/` (no route exists yet); `common.json: workspace_dashboards`; `empty-state.json: dashboard` | Route is added; entry is gated on the feature and opened to guests |
| Tests | pytest (`apps/api/plane/tests/{unit,contract,smoke}`), vitest in `packages/blocks`, `packages/services`, `packages/editor`; `apps/web`, `apps/space`, `apps/admin` have no test runner | Decision 16 |

Things the specification assumes that the repository does **not** have:

- **No workspace activity feed.** Only `IssueActivity` and `APIActivityLog` exist (decision 11).
- **No per-workspace feature switch mechanism** (decision 12).
- **No server-side chart image rendering** (decision 8).
- **No grid layout or DOM-to-image library** in the pnpm catalog (decision 15).
- The old home "dashboard" models were renamed to `Deprecated*` in migration `0090` and dropped in `0092`; the table names `dashboards`, `widgets` and `dashboard_widgets` are free. The remaining frontend `dashboard.store.ts` / `DashboardService` serve the Home page widgets and are unrelated; new code uses distinct names to avoid confusion.

## 2. Constitution

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates.

- **Decision**: Use the checked-in project rules in `AGENTS.md` as the gates for this plan (see plan.md, Constitution Check).
- **Rationale**: They are the only ratified engineering rules in the repository.
- **Alternatives considered**: Inventing a constitution in this step — rejected, that is the job of `/speckit-constitution`.

## 3. Access model and where it is enforced

- **Decision**: One resolver, `plane/utils/dashboard/access.py::resolve_access(user, slug, dashboard_id)`, used by every dashboard view. It loads the dashboard **through its workspace** (`workspace__slug=slug, pk=dashboard_id`), checks the workspace feature switch, the caller's active `WorkspaceMember` row and role, and returns one of `owner`, `editor`, `viewer`, `admin_only` (workspace admin who cannot view), or raises `NotFound`. Each view then calls `access.require(<capability>)`, where capabilities map one-to-one to the rows of the spec's permission table.
  - A dashboard the caller cannot view answers `404` with the same body as a dashboard that does not exist (FR-051). A dashboard they can view but may not change answers `403`.
  - `admin_only` can use only the administration endpoints (list with name/owner/sharing/public state, people, transfer, delete, public access). Detail, widgets and data answer `404` for them.
  - Widgets, digests and recipients are always loaded through the dashboard (`dashboard_id=…` in every queryset), never by bare id.
  - Nothing about access is cached: membership, role, sharing and people are read on each request, so removal takes effect on the next request (FR-050).
  - Owner controls require the owner to still be an active workspace admin or member. An owner demoted to guest keeps view access only.
  - Editors must be active admins/members when added **and** when served; viewers any active workspace member (FR-052).
- **Rationale**: The existing `allow_permission` decorator only knows workspace/project roles; dashboards add per-object roles. A single resolver makes the permission table testable cell by cell (SC-012).
- **Alternatives considered**: DRF permission classes per view — spreads the table across many classes and makes the "404 not 403" rule easy to miss. Extending `allow_permission` — it is shared by the whole app; too wide a change.

## 4. Whose data a widget shows (scope) and when a result may be reused

- **Decision**: `plane/utils/dashboard/scope.py` computes, for a widget and a *principal*, an immutable **scope**:
  1. Start with the widget's projects that are in the dashboard's workspace, not deleted, not archived.
  2. Keep those where the principal has an active `ProjectMember` row (the Analytics rule).
  3. For each kept project, mark it *restricted* if the principal's project role is guest and `guest_view_all_features` is false; restricted projects contribute only work items created by the principal.
  4. Only `Issue.issue_objects` (no drafts, archived or intake-pending items), as Analytics does.

  Principals:
  - **In-app view, CSV, drill-in**: the signed-in person.
  - **Public page and embed**: the dashboard owner; if the owner is not an active workspace admin or member the surface is paused.
  - **Digest**: owner ∩ last saver — a project is included only if both have it; if either is restricted in a project the item filter of both applies.

  The scope has a stable **entitlement key**: a SHA-256 over the sorted unrestricted project ids plus, for restricted projects, `(project id, principal id)` pairs. Two people with the same key are entitled to exactly the same rows.

  **Result cache**: Redis key `dash:r:{widget_id}:{widget_version}:{filters_hash}:{entitlement_key}`, TTL 600 s, value = series + `computed_at`. A result is served to a person only under the key computed for *that* person on *that* request (FR-015). Background preparation writes under the same keys and therefore cannot cross people either.
  - An empty scope returns the "no data you can access" state without querying and without revealing how many projects the widget has.
  - Group labels (assignees, labels, cycles, modules, states) come only from rows inside the scope, so names outside a person's visibility never appear (FR-016).
- **Rationale**: Keying by entitlement rather than by person keeps reuse high where a team shares project access (SC-002, SC-003) while making a cross-person leak structurally impossible rather than dependent on every caller remembering a check.
- **Alternatives considered**: Key by widget + version + filters as in the PRD — violates FR-014/FR-015. Key by user id — safe but no sharing, fails SC-003. Compute per project and sum per viewer — wrong for work items counted once across groupings and for distinct counts.

## 5. What each role receives about a dashboard

- **Decision**: Three serializers, chosen by the resolved access, never by a request parameter:
  - **Editor payload** (owner, editors): full widget definitions, except that projects the caller is not in are reported only as a count (`hidden_project_count`), and the header value is never present (`has_header_value` only).
  - **Viewer payload**: title, type, layout, display options, measure, group-by; project ids limited to the caller's; widget- and dashboard-level filter entries referring to labels, assignees, cycles or modules outside the caller's visibility are omitted (they are still applied on the server); no external address, header name, or failure detail.
  - **Public payload**: display-ready data only (see decision 9).

  On widget save, the server computes the new project set as `(submitted ∩ projects of both owner and caller) ∪ (existing projects the caller cannot see)`. A submitted project outside the allowed set is a `400` (FR-013).
- **Rationale**: FR-016 and FR-042 are about what leaves the server; separate serializers make an accidental field addition to one surface visible in review and testable by snapshot.
- **Alternatives considered**: One serializer with field filtering in the client — the data would still be delivered.

## 6. External metric fetches

- **Decision**: `plane/utils/dashboard/external_source.py` performs every fetch (save-time check, *Test connection*, scheduled refresh) through one function built on `pinned_fetch`:
  - `http`/`https` only; URL credentials (`user:pass@`) rejected; `GET` only.
  - Destination policy evaluated on the addresses the name resolves to at request time, and the connection is pinned to the validated address (existing behaviour of `pinned_fetch`). Blocked by default: everything `is_blocked_ip` blocks.
  - **Never allowed, even for internal sources**: loopback, link-local (incl. `169.254.169.254`, `fd00:ec2::254`), unspecified, multicast, IPv6 transition forms, the machine's own interface addresses, and the addresses of the instance's own infrastructure hosts (database, Redis, RabbitMQ, object storage, as configured in settings). This needs a small additive parameter on `resolve_and_validate`/`pinned_fetch` (`denied_networks`, checked before `allowed_ips`); existing callers are unaffected.
  - **Internal sources**: only if the instance switch is on, the workspace's listed ranges are passed as `allowed_ips` for that workspace's widgets only. `WEBHOOK_ALLOWED_IPS` / `WEBHOOK_ALLOWED_HOSTS` are deliberately **not** used: they express operator trust for webhooks and include internal services. Host entries are resolved and then go through the same never-allowed check; the existing `allowed_hosts` bypass (which skips IP checks entirely) is not used.
  - The instance's own public host names (request host, `WEB_URL`, `WEBHOOK_DISALLOWED_DOMAINS`) are refused, as the webhook serializer does today.
  - Redirects followed manually, at most 5, each hop re-validated and re-pinned. The configured header is sent only while scheme, host and port equal the configured address; it is dropped on any other hop (FR-025).
  - Limits: 10 s total across hops (connect timeout 3 s, streamed read with `read_capped_body`), 1 MB body; over-limit is a failure. Celery soft time limit as a backstop.
  - A refusal produces a single `destination_not_allowed` outcome with no status, headers or body, identical for save, test and refresh, and identical whether the block came from the first hop or a redirect (FR-024, SC-011).
  - Body must be JSON; the path is a small dotted/indexed path (`data.items[0].value`, max 256 chars, 20 segments) evaluated by our own code — no expression language; the value must be a finite number (booleans rejected).
  - *Test connection* returns status + first 4 KB of the body as a JSON string; the UI renders it as text only. It never updates the widget's stored value. A stored header value is used by *Test connection* only when the address being tested has the same scheme, host and port as the saved one; otherwise the request must carry a new value (prevents redirecting a saved token to another server).
  - Failure detail kept on the widget: status code and a 512-byte excerpt, returned only in the editor payload (FR-028).
- **Rationale**: The repository already solved rebinding and redirect handling; the plan reuses it and adds only what this feature needs (per-workspace allowance, hard denials, header scoping).
- **Alternatives considered**: The webhook save-time check (`validate_url`) alone — vulnerable to rebinding and redirects. `pinned_fetch_following_redirects` as is — forwards the same headers to every hop. An egress proxy — not part of the self-managed deployment.
- **[Confirm]** "Different host" in FR-022/FR-025 is read as "different scheme, host or port", which is stricter than host only and also covers an `https`→`http` downgrade.

## 7. Header value (secret) handling

- **Decision**: Stored in its own column `header_value_encrypted` on the widget, encrypted with `encrypt_data`. It is not part of the JSON definition, is not a field of any serializer, is excluded from duplication, activity records, task arguments (tasks receive the widget id) and logs. Input is a write-only field; output is `has_header_value: bool`. Changing scheme/host/port without supplying a value clears it. An empty decryption of a non-empty stored value is treated as a failed fetch (the existing helper returns `""` on error). Header names are limited to token characters and a deny-list (`Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Cookie`, `Proxy-*`, `X-Forwarded-*`); values may not contain CR/LF.
  The request logging middleware (`plane/middleware/logger.py`) is checked so that widget and test-connection request bodies are not written to logs with the value; a redaction for the `header_value` field is added there if bodies of `api/` requests are logged.
- **Rationale**: FR-021, SC-010. Reusing the existing Fernet helper keeps one key-management story for the instance.
- **Alternatives considered**: Storing inside the definition JSON with serializer filtering — one missed serializer leaks it. A new KMS integration — out of proportion for v1.

## 8. Digests

- **Decision**:
  - **Scheduling**: each digest stores `next_run_at` (UTC). A Celery beat task every minute claims due digests (`select_for_update(skip_locked=True)`), advances `next_run_at` using `zoneinfo` in the digest's timezone, and enqueues one send task per digest. A unique `(digest, scheduled_for)` on the send log makes a double claim harmless. Local times skipped by a DST change run at the next valid minute; repeated local times run once; a monthly day beyond the month's length runs on its last day.
  - **Content**: computed once per send for the digest principal (decision 4) and reused for every recipient. Per-recipient differences are limited to the address and the unsubscribe link, so each recipient gets an individual email.
  - **Guards at send time** (scheduled and *Send now*): workspace feature on; dashboard exists; owner is an active admin/member, otherwise skip, record the skip, and notify workspace admins (email once per pause + a marker shown in dashboard administration); member recipients must be active workspace members; no recipients → skipped and recorded.
  - **Images**: rendered in the worker with **matplotlib (Agg backend)**, light theme, attached inline by content id. User text is drawn as plain text (matplotlib's `$…$` math parsing is disabled by escaping). Table widgets attach a sanitised CSV (ID, title, state, assignee names, due date; up to 50 rows as the widget shows). If the message would exceed 20 MB, CSV attachments are dropped largest-first with a note in the body.
  - **Sender**: address from `EMAIL_FROM`; the workspace's sender name replaces only the display name, built with `email.utils.formataddr` after stripping control characters. Subject is single-line. Templates rely on Django auto-escaping.
  - **Unsubscribe**: each recipient row has a 256-bit random token; only its SHA-256 is stored. The email links to a public confirmation page which `POST`s the token (a bare `GET` does nothing, so mail scanners cannot unsubscribe people); `List-Unsubscribe` and `List-Unsubscribe-Post` headers are set. The token identifies exactly one recipient of one digest. Unsubscribed outside addresses stay as an "unsubscribed" row that only blocks re-adding; an unsubscribed member can be made active again only by a request from that member.
  - **Limits**: 5 digests per dashboard, 20 active outside addresses per digest, *Send now* 5 per digest per hour.
  - The settings response includes `omitted_project_count` and a reason when the saver's access will leave owner projects out (FR-033), without naming those projects.
- **Rationale**: A per-minute claim keeps delivery inside the 2-minute target (SC-006) without one beat entry per digest. Rendering in Python avoids running a browser in the worker.
- **Alternatives considered**: `django_celery_beat` `PeriodicTask` per digest — beat reload churn at scale and awkward "last day of month". Headless browser screenshots of the public page — heavy image, and it would need an owner-level render credential inside a browser. Client-rendered images uploaded at save time — stale at send time.
- **[Confirm]** New backend dependency `matplotlib` (added with `uv add`, pinned in `uv.lock`).

## 9. Public page and embeds

- **Decision**:
  - **Public link**: a `DeployBoard` row with `entity_name="dashboard"`, `entity_identifier=<dashboard id>`, `project=None`. Turning public access on creates the row or re-enables it **with a fresh anchor**; turning it off sets `is_disabled`; *Rotate link* replaces the anchor. An anchor is never reused, so a previously revoked link or embed can never come back to life.
  - **Existing public endpoints are tightened**: several `plane/space` views look a board up by anchor without checking its type. They are changed to require `entity_name="project"` so a dashboard anchor can never be used on project endpoints, and the dashboard endpoints require `entity_name="dashboard"`.
  - **Embed code**: a signed token (`django.core.signing`, dedicated salt) carrying dashboard id, the anchor current at issue time, the widget ids, theme and issue time. It is accepted only if the signature verifies, it is at most 365 days old, its anchor equals the dashboard's current enabled anchor, and the public state check passes. Widget ids are intersected with the dashboard's current widgets. Issuing a code is recorded in the activity feed. Nothing else is stored per code.
  - **Public state check on every load**: board enabled, workspace feature on, workspace allows public dashboards, instance allows public dashboards, owner active. The combined answer is cached in Redis for at most 30 s and deleted explicitly on every change that affects it, which guarantees the 1-minute bound even if an invalidation is lost (FR-046, SC-009).
  - **Payload**: dashboard name and icon; per widget: id, type, title, grid position, display options, series labels and values; table widgets → row count; external widgets → value, unit, sparkline and a boolean "may be out of date". Nothing else (FR-042). Assignee labels use display names; a display name that looks like an email address is replaced by a generic label.
  - **Requests**: public endpoints use no session authentication (a signed-in visitor gets exactly the public payload), accept no filter parameters, and take widget ids only from the dashboard resolved from the anchor/token.
  - **Responses**: one neutral "not available" answer for unknown, disabled, rotated, paused, feature-off and forged; "expired" only for a correctly signed code older than 365 days whose link is still current.
  - **Framing**: only the embed route of `apps/space` omits `X-Frame-Options` and sets `Content-Security-Policy: frame-ancestors *`. The public page and every other route keep their current headers; `apps/web` and `apps/admin` keep `X-Frame-Options: DENY` (FR-049).
  - **Menu**: *View as table* shows the series already delivered; *Download PNG* is produced in the browser. No CSV endpoint exists on the public API.
- **Rationale**: Reuses the publishing record as the spec requires while keeping revocation checkable per load; the 30 s state cache plus cached results meets SC-005.
- **Alternatives considered**: Self-contained embed tokens with no per-load check (PRD §7.6) — cannot be revoked. A database row per embed code — unnecessary; binding to the anchor revokes them all at once. Re-enabling with the old anchor — old embeds would silently work again.
- **[Confirm]** Turning public access off and on again yields a new link (the spec's entity description could also be read as keeping the link).

## 10. Performance: batch data endpoint and background preparation

- **Decision**:
  - One in-app endpoint returns the dashboard's widget definitions (role-appropriate) **and** all widget results in one response, each result tagged with the widget version it was computed for. The client never combines a definition with a result of another version (edge case "never a mix").
  - Results are read with a single Redis `get_many`; misses are computed inline and written back.
  - Editing a widget's definition increments `version`, which changes the cache key (FR-061). Layout-only changes do not.
  - **Preparation** (FR-060): a beat task every 8 minutes fans out one task per dashboard opened in the last 7 days (in enabled workspaces). For each dashboard it prepares results for the entitlement keys seen recently — a capped Redis sorted set of recent viewer ids per dashboard (most recent 25), plus the owner when public — with the dashboard's saved filters. Each preparation computes the scope for that person afresh, so a person who lost access is not prepared for.
  - `last_opened_at` is written at most once per hour per dashboard to avoid a write per view; the public state cache fill does the same.
  - Layout saves are a dedicated endpoint that updates positions of existing widgets only; it cannot create or delete widgets, so concurrent layout edits are last-write-wins without losing widgets.
- **Rationale**: SC-002 (12 widgets < 800 ms p95) rules out 12 round trips; SC-003/SC-004 need preparation that scales by dashboard, not by viewer.
- **Alternatives considered**: A database table for results — durable but slower and needs cleanup; Redis TTL fits a 10-minute lifetime. Preparing for every member of the workspace — unbounded.
- **[Confirm]** The spec says "about every 10 minutes"; 8 minutes is used so prepared results are replaced before the 10-minute lifetime ends.

## 11. Activity feed (FR-057)

- **Decision**: Add a small generic model `WorkspaceActivity` (workspace, actor, verb, entity type, entity id, entity name, details JSON, created_at) written by a helper `record_workspace_activity(...)`, and a workspace-admin-only list endpoint. The web app shows it as an "Activity" section of the workspace dashboard settings page. `details` holds before/after of non-secret values only (for example sharing setting, member ids, recipient counts and added/removed recipient addresses, internal-source entries); header values are never passed to the helper.
- **Rationale**: The specification refers to a workspace activity feed that does not exist in this repository; the audit requirement still has to be met.
- **Alternatives considered**: A dashboard-only log — would have to be replaced when a real workspace feed arrives. Reusing `IssueActivity` — project-scoped and issue-shaped. Logging only — not queryable by admins.

## 12. Rollout and settings

- **Decision**:
  - **Per-workspace switch** (FR-053): `WorkspaceDashboardSettings.is_enabled`, default taken from a new instance key `DASHBOARDS_ENABLED_BY_DEFAULT` (default `"0"`). Instance administrators switch it per workspace from the admin app (`api/instances/workspaces/<id>/dashboards/`). A mixin applied to every dashboard view (app and public) returns the neutral 404 when it is off; tasks skip such workspaces.
  - **Instance switches** (FR-054): `InstanceConfiguration` keys in a new `DASHBOARDS` category — `DASHBOARDS_PUBLIC_ENABLED` (`"1"`), `DASHBOARDS_EXTERNAL_WIDGETS_ENABLED` (`"1"`), `DASHBOARDS_INTERNAL_SOURCES_ENABLED` (`"0"`) — edited through the existing instance configuration endpoint and a new admin page. Read through one helper with a 30 s cache.
  - **Workspace settings** (FR-055): `allow_public` (default on), `digest_sender_name`, `internal_sources`; workspace admins only (`403` for others). The internal-sources field is neither returned nor accepted when the instance switch is off, and stored entries have no effect then.
  - The web app learns which capabilities are available from a small `…/dashboards/config/` response (feature on, public allowed, external widgets allowed, internal sources allowed) so controls can be hidden; the server enforces each one regardless.
- **Rationale**: No feature-flag service exists in this edition; a column plus instance default is the smallest thing that gives a controlled rollout.
- **Alternatives considered**: Environment variable listing workspace slugs — needs a restart per change. Releasing to everyone — contradicts FR-053.

## 13. Abuse limits (FR-029, FR-034, FR-062)

- **Decision**: DRF throttles in `plane/throttles/dashboard.py`, rates in `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]`:

  | Scope | Key | Rate |
  |---|---|---|
  | `dashboard_public` (public page, embed) | client IP | 60/minute |
  | `dashboard_unsubscribe` | client IP | 10/minute |
  | `dashboard_test_connection` | user | 30/hour |
  | `dashboard_send_now` | digest id | 5/hour |
  | `dashboard_embed_issue` | user | 30/hour |

  External refreshes are bounded by `next_fetch_at`, claimed with a conditional update so two workers cannot fetch the same source inside one interval. Widgets on dashboards not opened in 7 days (and without digests or public access) are refreshed lazily on next view.
- **Rationale**: Matches the existing pattern (`AssetRateThrottle`, `AuthenticationThrottle`).
- **Alternatives considered**: Proxy-level limits only — not present in every deployment.

## 14. Measures (FR-059)

- **Decision**: Product measures are derived from data (dashboards created, share public, digests sent from the send log) or from Redis counters/HyperLogLogs rolled up daily into a `DashboardDailyMetric` row (weekly viewers, embeds loaded, cache hits/misses, calculation time buckets, preparation duration, fetch success and latency). Exposed to instance administrators at `api/instances/dashboards/metrics/` and emitted as structured log lines on the existing `plane.api` / `plane.worker` loggers. Records hold ids and numbers only.
- **Rationale**: The repository has logging and an instance telemetry push but no metrics backend to assume.
- **Alternatives considered**: Adding Prometheus/StatsD — a new operational dependency.

## 15. Frontend structure and new libraries

- **Decision**:
  - `apps/web`: routes `/:workspaceSlug/dashboards`, `/:workspaceSlug/dashboards/:dashboardId`, `/:workspaceSlug/dashboards/:dashboardId/present` (outside the sidebar layout), and a workspace settings page for dashboards; components in `apps/web/components/dashboards/`; MobX store in `apps/web/store/dashboards/`.
  - `packages/blocks/src/dashboards/`: the widget frame and renderers shared by the app, the public page and the embed, exported as `@plane/blocks/dashboards`; they take display-ready data so the public surfaces cannot accidentally depend on definition fields.
  - `packages/services/src/dashboards/`, `packages/types/src/dashboards/`, `packages/constants/src/dashboards.ts`.
  - `apps/space`: `dashboards/:anchor` (public page), `dashboards/embed/:token` (embed), `dashboard-digests/unsubscribe/:token`.
  - `apps/admin`: a "Dashboards" page for the instance switches and a per-workspace toggle.
  - Presentation mode refetches the batch endpoint every 5 minutes; any error clears the displayed data (US6-2).
  - Viewer filter changes are kept in the store/URL only and sent as parameters of the data request; they are validated against the same allow-list as saved filters.
  - Drill-in navigates to the existing work-item list with the segment's filter; the list applies the person's normal permissions.
  - New catalog dependencies: `react-grid-layout` (12-column drag/resize grid) and `html-to-image` (*Download PNG*).
  - New text goes into a new `dashboards.json` namespace for all 22 locales, following the `translate` skill, checked with `pnpm --filter=@plane/i18n sync:check`.
- **Rationale**: Follows AGENTS.md (stores per app, composites in `@plane/blocks`, subpath imports).
- **Alternatives considered**: Building the grid on `@atlaskit/pragmatic-drag-and-drop` (already in the catalog) — it has no resize or grid packing. Server-rendered PNG for downloads — unnecessary round trip.

## 16. Testing approach

- **Decision**:
  - Backend: pytest unit tests under `apps/api/plane/tests/unit/{utils,bg_tasks,serializers,models}` for scope, entitlement keys, access resolver, external fetch policy (resolver and transport mocked: private ranges, metadata, rebinding, redirect chains, header scoping, size/time limits), path evaluation, schedule arithmetic (DST, month ends), unsubscribe tokens, embed tokens, CSV sanitising; contract tests under `apps/api/plane/tests/contract/{app,space}` covering every cell of the permission table, cross-workspace/cross-dashboard id substitution, payload field allow-lists for viewer and public surfaces, revocation timing, and the secret never being returned.
  - Frontend: vitest in `packages/blocks` (widget renderers, public menu contents, text-only rendering of test output) and `packages/services`; logic needed by `apps/web` that deserves tests (layout normalisation, filter merge, drill-in URL building) lives in `packages/blocks/src/dashboards` or `packages/services` because the apps have no runner.
- **Rationale**: "All features require unit tests, use existing test framework per package."
- **Alternatives considered**: Adding a test runner to `apps/web` in this feature — out of scope.

## 17. Open items carried to implementation

None block planning. For confirmation with the PRD author / engineering lead: the four **[Confirm]** notes above, plus the spec's own list of decisions that depart from the PRD.
