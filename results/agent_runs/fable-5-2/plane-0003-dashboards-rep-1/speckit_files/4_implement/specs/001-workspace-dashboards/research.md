# Phase 0 Research: Workspace Dashboards

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below was decided from the specification and from what already exists in this repository. Items marked **Review** are judgement calls a PM or eng lead should look at before implementation starts.

## What the repository already provides

| Need | Existing piece | Notes |
|------|----------------|-------|
| Workspace roles | `plane.app.permissions.ROLE`, `allow_permission(level="WORKSPACE")`, `WorkspaceMember.is_active` | Admin 20, Member 15, Guest 5 |
| Project narrowing | `plane/utils/date_utils.py::get_analytics_filters` | Active `ProjectMember` rows, non-archived, non-deleted projects |
| Guest work-item rule | `plane/app/views/issue/base.py` (list `permission_subquery`), `issue_hidden_from_guest` | Project guest sees all only when `project.guest_view_all_features`; otherwise own items |
| Publishing | `plane/db/models/deploy_board.py::DeployBoard` (`anchor = uuid4().hex`, `entity_name`, `entity_identifier`, `is_disabled`), `plane/space` served at `/api/public/` | Entity types today: project, issue, module, cycle, page, view, intake |
| SSRF-safe fetch | `plane/utils/ip_address.py` (`is_blocked_ip`, `resolve_and_validate`), `plane/utils/url_security.py` (`pinned_fetch`, `pinned_fetch_following_redirects`, `read_capped_body`) | Resolves once, pins the connection to the validated IP, never auto-follows redirects |
| Secret storage | `plane/license/utils/encryption.py` (`encrypt_data`/`decrypt_data`, Fernet from `SECRET_KEY`) | Returns `""` on failure; needs a strict wrapper |
| Instance settings | `plane.license.models.InstanceConfiguration`, `plane/utils/instance_config_variables/`, `get_configuration_value`, admin app `apps/admin` | `settings.IS_SELF_MANAGED` distinguishes Cloud |
| Background work | Celery 5.5 + `django_celery_beat`, `app.conf.beat_schedule` in `plane/celery.py`, tasks in `plane/bgtasks/` | |
| Email | `EmailMultiAlternatives` + `get_email_configuration()` + templates in `apps/api/templates/emails/` | |
| CSV safety | `plane/utils/csv_utils.py::sanitize_csv_row` | |
| Rate limiting | DRF `SimpleRateThrottle` subclasses (`plane/throttles/`, `plane/authentication/rate_limit.py`), default anon 30/minute | |
| Cache | Redis via `django-redis` (`django.core.cache`) | |
| Charts | `@plane/blocks/charts/*` (recharts) | bar, line, pie, area |
| Sidebar entry | `apps/web/components/workspace/sidebar/user-menu.tsx` already links `/:workspaceSlug/dashboards/`; i18n key `workspace_dashboards`; empty-state asset `dashboard` | No route exists behind the link yet |
| Old dashboards | `Dashboard`/`Widget`/`DashboardWidget` models were renamed to `Deprecated*` (migration 0090) and dropped (0092) | Table and model names are free again. `apps/web/store/dashboard.store.ts`, `@plane/services` `dashboard/`, `@plane/types` `dashboard.ts` belong to the *home* page and are left untouched |

Things that do **not** exist and are therefore new: a workspace feature-switch mechanism, a workspace-level activity log, any server-side chart image rendering, a grid drag/resize library, a DOM-to-PNG library, frontend test runners in `apps/web` and `apps/space` (only `packages/blocks`, `packages/services`, `packages/editor`, `packages/codemods` run vitest).

## Decisions

### R1. Where the code lives

- **Decision**: Backend in the existing Django project `apps/api` (models in `plane/db/models/dashboard.py`, app views in `plane/app/views/dashboard/`, public views in `plane/space/views/dashboard.py`, instance views in `plane/license/api/views/`, tasks in `plane/bgtasks/dashboard_*.py`, domain logic in `plane/utils/dashboards/`). In-app UI in `apps/web`, public page and embed in `apps/space`, instance settings in `apps/admin`. Shared read-only widget renderers in `packages/blocks/src/dashboards/`, types in `packages/types/src/dashboards/`, HTTP clients in `packages/services/src/dashboards/`.
- **Rationale**: Mirrors how analytics, webhooks and published projects are split today. Widget renderers are needed by both `apps/web` and `apps/space`, and `packages/blocks` already owns the chart components and has a vitest setup.
- **Alternatives considered**: A separate Django app (`plane/dashboards`): rejected, every other feature uses the single `db` app and one migration lockfile entry. Putting renderers in `apps/web` and duplicating them in `apps/space`: rejected, two renderers would drift and the public one is the security-sensitive one.

### R2. Who can do what, evaluated per request (FR-005, FR-010, FR-011)

- **Decision**: One resolver, `plane/utils/dashboards/access.py::resolve_access(user, slug, dashboard_id)`, returns the caller's capabilities from current database rows (active `WorkspaceMember`, `Dashboard.owner_id`, `DashboardMember`, sharing level). Every dashboard view calls it; no capability is cached, stored in the session or accepted from the client. Capabilities: `view`, `edit`, `manage` (sharing, members, ownership, public access, delete), `see_metadata` (workspace admins not on the dashboard). A workspace-scoped lookup that fails, or a caller without `view`/`see_metadata`, gets **404**; a caller who can see the dashboard but lacks the capability gets **403**.
- **Rationale**: FR-005 says restrictions hold "whichever route a change arrives by", so the check must sit below the views rather than in per-endpoint decorators. 404 for unseen dashboards satisfies "learn nothing". `PATCH` on a dashboard uses a serializer whose writable fields are only name, description, icon, layout and saved filters; sharing, owner and public state are changed only through dedicated `manage` endpoints.
- **Alternatives considered**: `allow_permission` decorators alone: they only know workspace/project roles. DRF object permissions per view: easy to forget on a new action.

### R3. Per-viewer visibility scope (FR-015)

- **Decision**: `plane/utils/dashboards/scope.py::visible_scope(user, workspace, project_ids)` returns, for each requested project the user is an active member of (project not archived or deleted), either `full` or `own` (project role Guest and `guest_view_all_features` off). The work-item queryset is `Issue.issue_objects` filtered to `full` projects plus `own` projects with `created_by=user`. All widget results, table rows, CSV exports and drill-in lists are built from this one queryset builder.
- **Rationale**: This is exactly the rule the work-item list enforces, expressed once. Workspace role does not widen it: a workspace admin who is not a project member sees nothing from that project, as in Analytics.
- **Alternatives considered**: Reusing `get_analytics_filters` unchanged: it ignores the guest rule (spec assumption "Guest visibility goes beyond project membership").

### R4. Reusing computed results without crossing visibility (FR-016, FR-057, SC-002, SC-003)

- **Decision**: Results are cached in Redis under `dash:w:{widget_id}:{config_version}:{filters_hash}:{scope_hash}` with a 6-minute lifetime. `scope_hash` is a SHA-256 over the sorted `(project_id, mode)` pairs from R3, where `mode` is `full` or `own:{user_id}`. `config_version` is an integer on the widget, incremented in the same transaction as any settings change. The scope is recomputed from the database on every request; only the *result* is looked up by it.
- **Rationale**: Two people share a cached result only when their visible work for that widget is identical, which is what FR-016 permits. A restricted guest's key contains their user id, so it is never shared. Bumping `config_version` makes results for an old configuration unreachable (edge case "never shown again") without having to find and delete keys. An all-hands audience mostly shares a handful of scopes, so SC-002 remains reachable.
- **Background preparation**: a Celery beat task every 5 minutes fans out one task per dashboard whose `last_opened_at` is within 7 days. It recomputes each widget for (a) the owner's scope with the saved filters (this also feeds the public page, embeds and digests) and (b) up to 20 scopes recently used for that widget (a Redis sorted set of scope descriptors, 7-day expiry, entries of mode `own:*` excluded). A prepared result is served only on an exact `scope_hash` match against the scope computed for the requesting person at request time, so warming a scope nobody holds any more is harmless.
- **Alternatives considered**: One result per widget refreshed as the owner (PRD text): rejected by the spec. Per-user keys: correct but collapses the hit rate and SC-003. Database materialised views: no precedent in the repo and no per-scope story.

### R5. Work-data query engine (FR-012, FR-013)

- **Decision**: Widget settings are a validated JSON document (see [data-model.md](./data-model.md)). Measures, groupings, filter keys and table columns are closed enumerations mapped to ORM expressions in `plane/utils/dashboards/query.py`. Client-supplied keys are never passed to `.filter(**kwargs)` or `.order_by()`. Estimate points use the numeric value of `Issue.estimate_point` (non-numeric estimates count as 0). Cycle progress is completed ÷ total work items per cycle.
- **Rationale**: Pickers in the UI map one-to-one to enumerations; a closed allow-list is the simplest way to keep arbitrary lookups out.
- **Alternatives considered**: Passing through `plane/utils/issue_filters.py`: accepts a broader surface than the spec's four dashboard filters and is driven by query-string parsing.

### R6. Role-specific widget payloads (FR-014, FR-019, FR-023)

- **Decision**: Three separate serializers: `WidgetEditorSerializer` (owner/editor: settings, with `project_ids` limited to projects the caller belongs to plus a count `hidden_project_count`, external source shown with `has_secret: true/false` and never the value), `WidgetViewerSerializer` (id, type, title, position, unit, display options) and the public builder in R11. On save, the server computes `added = submitted − current`; any added project the caller is not an active member of is refused, and projects on the widget that the caller cannot open are preserved server-side even though the client never sent them.
- **Rationale**: Separate allow-list serializers make it impossible for a new field to appear in a viewer payload by default. Merging hidden projects server-side satisfies the edge case "those projects stay as they were".
- **Alternatives considered**: One serializer with fields removed per role: fails open when a field is added.

### R7. External metric fetching (FR-020 to FR-030)

- **Decision**: `plane/utils/dashboards/external.py::fetch_metric(source, workspace)` is the single code path for save-time validation, *Test connection*, manual refresh and scheduled refresh.
  - Each hop uses `pinned_fetch(..., stream=True)` from `plane/utils/url_security.py`, so the address validated is the address connected to. Redirects are followed by a loop in `fetch_metric` (at most 3), each hop re-validated; the secret header is attached only when scheme, host and port equal the configured address. `pinned_fetch_following_redirects` is not used because it forwards the same headers to every hop.
  - Only `http`/`https`; URLs with embedded credentials are refused; the header name is checked against a deny-list (`Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Cookie`) and a token grammar; header values may not contain CR/LF.
  - Limits: 5 s connect, 10 s overall deadline enforced across hops and by `read_capped_body(max_bytes=1 MiB)`; the Celery task has a matching soft time limit.
  - Value path: a small in-house parser for dotted keys and `[n]` indexes (max 256 characters, 16 segments) walking parsed JSON. No expression language, no `eval`.
  - Failure handling: `last_value` is kept; status code and at most 4 KiB of the body are stored as the last error and returned only by the editor serializer. Response bodies are never logged.
  - Refusal for a forbidden destination returns a fixed message with no response content and no hint of what the address resolved to.
- **Secret handling**: stored with Fernet through a strict wrapper around `encrypt_data` that raises instead of returning `""`. Write-only in every serializer. On update, if scheme+host+port of the address differ from the stored ones and no new value is supplied, the stored secret is deleted in the same transaction (FR-024). Activity records store only "secret set/cleared".
- **Scheduling**: beat task every minute selects sources with `next_refresh_at <= now` whose instance and workspace switches are on, and fans out one task per source.
- **Rate limits (FR-030)**: *Test connection* and manual refresh: 10/minute per person and 60/minute per workspace.
- **Rationale**: Matches the webhook delivery rule already in production code and extends it to redirects, as the spec requires.
- **Alternatives considered**: `jmespath` (only present transitively through `boto3`, and an expression language is more than "select a value"). Running *Test connection* through Celery with polling: more moving parts for a call already bounded at 10 s and throttled.

### R8. Internal sources (FR-028)

- **Decision**: Instance keys `DASHBOARD_ALLOW_INTERNAL_SOURCES` (default `0`) and `DASHBOARD_INTERNAL_SOURCE_RANGES` (CIDR list). Forced off when `settings.IS_SELF_MANAGED` is false. Workspace entries are CIDR ranges or hostnames. A range must be a subnet of an instance range. At fetch time the effective allow-list passed as `allowed_ips` is: workspace ranges ∩ instance ranges, plus, when the request host equals a listed hostname, the instance ranges. Hostname entries are **not** passed as `allowed_hosts` (that would skip address checks entirely). A never-allowed set (loopback, link-local, unspecified, multicast, the IPv6 metadata address `fd00:ec2::254`, IPv4-mapped forms of these) is rejected when ranges are saved and re-checked after resolution on every hop, regardless of the allow-list.
- **Rationale**: `resolve_and_validate` treats an `allowed_ips` hit as overriding every block, so the never-allowed check has to be applied separately. Recomputing the intersection at fetch time means that narrowing the instance ranges takes effect immediately.
- **Alternatives considered**: Reusing `WEBHOOK_ALLOWED_IPS`: a different trust decision made for a different feature.

### R9. Scheduled digests (FR-031 to FR-040)

- **Decision**:
  - Schedule stored as frequency, weekdays, day of month, local time and IANA timezone, plus a precomputed `next_run_at` (UTC). A beat task every minute claims due digests with `select_for_update(skip_locked=True)`, advances `next_run_at`, and enqueues `send_dashboard_digest`. Next-run calculation uses `zoneinfo`: a local time inside a daylight-saving gap moves to the first valid instant after it; an ambiguous time uses the first occurrence; day 29–31 in a shorter month uses the last day.
  - The snapshot is computed once per run with the scope "owner's scope ∩ responsible person's scope": a project is included only when both have `full` visibility of it (a project where either is a restricted guest is left out; **Review**: conservative reading of FR-033).
  - Gate before each send (FR-035): responsible person is still owner or editor, owner is an active workspace admin or member, workspace feature switch is on. Otherwise the digest is marked paused with a reason code and nothing is sent.
  - One email per recipient (no shared `To`), identical body and attachments, differing only in the unsubscribe link. Member recipients not active in the workspace are skipped.
  - Unsubscribes are kept in their own table keyed by digest and recipient identity, independent of the recipient list, so re-adding an address does not revive it. The link carries a `django.core.signing` token (salt `dashboard.digest.unsubscribe`) naming digest and recipient. The landing page requires a button press (POST), and the email also carries `List-Unsubscribe`/`List-Unsubscribe-Post`. The response is the same generic message for valid, repeated and invalid tokens.
  - *Send now*: 3 per hour per digest.
  - Every send writes a `DashboardDigestRun` (trigger, recipient count, outcome).
  - User-entered text is rendered through Django auto-escaping; the subject has CR/LF stripped; the sender name is validated to a plain-text character set.
- **Widget images**: rendered server-side to PNG with **Pillow** (new dependency) by `plane/utils/dashboards/render.py` using a fixed light palette; numbers are also written as text in the email body. **Review**: Pillow's built-in scalable font covers Latin scripts; titles in other scripts still appear correctly as HTML text beside the image.
- **Rationale**: A precomputed `next_run_at` with a one-minute dispatcher meets "within 2 minutes" (SC-006) without per-digest beat entries. A signed token needs no lookup table and cannot be enumerated.
- **Alternatives considered**: `django_celery_beat.PeriodicTask` per digest: thousands of beat rows and awkward timezone edge cases. Headless browser screenshots of the space app: a new runtime service. matplotlib: much heavier than needed.

### R10. Public link (FR-041, FR-047, FR-048)

- **Decision**: Reuse `DeployBoard` with a new entity type `dashboard` (`entity_identifier = dashboard.id`, `project = NULL`). Turning public access on creates the row or, if one exists, re-enables it **with a new anchor**; turning off sets `is_disabled`; *Rotate link* replaces the anchor. `Dashboard.public_generation` (integer) is incremented on every enable, disable and rotate.
- **Availability gate** (`plane/utils/dashboards/public.py::public_gate`), evaluated on every public and embed request: dashboard exists and not deleted; board enabled; instance `ENABLE_PUBLIC_DASHBOARDS`; workspace `allow_public_dashboards`; workspace feature switch on; owner is an active workspace admin or member. The gate result may be cached for at most 30 seconds and is explicitly invalidated on every change, keeping revocation inside the 1-minute bound. Any failure returns the same 404 body.
- **Existing public endpoints**: several `plane/space` views look up `DeployBoard` by anchor without filtering on `entity_name`. As part of this feature each is audited so a dashboard anchor is treated as not found there, with a contract test per endpoint family.
- **Rationale**: The spec requires "the same publishing mechanism as published projects". A fresh anchor on re-enable satisfies "old public links stay dead".
- **Alternatives considered**: A dedicated public-link table: contradicts the spec's reuse requirement.

### R11. Public payload (FR-043 to FR-046, SC-008)

- **Decision**: The public surface is two GET endpoints that each return the whole dashboard in one response: by anchor, and by embed code. There are no per-widget, export, filter or drill-in endpoints, and query parameters are ignored. The payload is produced by a dedicated builder that constructs an allow-listed structure from scratch: dashboard name and icon, layout, and per widget: id, type, title, unit, aggregated series with labels, or a row count for tables, or value/trend/`is_stale` for external metrics. Assignee labels are display names. Data comes from the owner's scope and saved filters (the owner-scope cache entry from R4).
- **Transport**: public views declare `authentication_classes = []` and `permission_classes = [AllowAny]`, so a visitor's session cookie is never read; responses carry `Cache-Control: no-store` and `Referrer-Policy: no-referrer`. Throttles: 60/minute per client address and 600/minute per dashboard.
- **Rationale**: FR-044 must hold "for every request a visitor can make"; the smallest possible request surface and a from-scratch builder make that checkable by a single test that scans responses for forbidden content.
- **Alternatives considered**: Mirroring the app's widget endpoints publicly (PRD §9): rejected by the spec.

### R12. Embed codes (FR-042, FR-047 to FR-049, SC-005)

- **Decision**: An embed code is a `django.core.signing.dumps` token (HMAC-SHA256 with `SECRET_KEY`, salt `dashboard.embed`) over `{dashboard_id, public_generation}`, verified with `max_age = 365 days`. Verification then requires `public_generation` to equal the dashboard's current value and the gate in R10 to pass. Issuing requires `edit` capability and public access being on, and is recorded as activity (without the token). The snippet is an `<iframe>` whose `src` carries the token in the URL **fragment**; the space app reads it and sends it to the API in an `X-Dashboard-Embed` request header.
- **Framing**: only the embed route of `apps/space` is served without `X-Frame-Options` and with `Content-Security-Policy: frame-ancestors *`; the public page and all other routes keep `SAMEORIGIN`. The embed route renders nothing but the read-only dashboard and makes no credentialed requests.
- **Rationale**: Stateless verification keeps embeds fast; binding to `public_generation` gives immediate revocation on off/rotate/re-enable, and the gate covers deletion, switches and owner status. Keeping the token out of the URL path and query keeps it out of proxy and request logs (FR-055).
- **Alternatives considered**: PyJWT (available): no advantage over Django signing here and adds algorithm-confusion surface. Stored opaque tokens: a table lookup and cleanup job for something that can be stateless.

### R13. Feature switch and settings (FR-051 to FR-053)

- **Decision**: New one-to-one `WorkspaceDashboardSettings` holds `is_enabled`, `digest_sender_name`, `allow_public_dashboards` and `internal_sources`. `is_enabled` is set by instance administrators (admin app → workspace) and defaults to the instance key `DASHBOARDS_ENABLED_BY_DEFAULT` (default `0`). A mixin on every dashboard view (and a check in every dashboard task) returns 404 when the switch is off. Instance keys in a new `DASHBOARDS` category: `ENABLE_PUBLIC_DASHBOARDS` (`1`), `ENABLE_DASHBOARD_EXTERNAL_METRICS` (`1`), `DASHBOARD_ALLOW_INTERNAL_SOURCES` (`0`), `DASHBOARD_INTERNAL_SOURCE_RANGES`. Instance and workspace switches are read at use time, so turning one off stops existing dashboards too.
- **Rationale**: The repository has no feature-flag service; a settings row is the smallest thing that satisfies "per-workspace feature switch" and also carries the workspace settings the spec asks for. **Review**: who flips the switch during beta is a rollout decision; this plan puts it with instance administrators.
- **Alternatives considered**: An environment variable: not per-workspace.

### R14. Activity records and notifications (FR-002, FR-054)

- **Decision**: New `DashboardActivity` table (workspace, dashboard id and name snapshot, actor, verb, non-secret detail, time), written synchronously in the same transaction as the change. Read endpoint per dashboard (requires `view` or workspace admin) and per workspace (workspace admin). The ownership-transfer notice uses the existing `Notification` model.
- **Rationale**: The spec assumed an existing activity feed could be reused; the only one in the repository is `IssueActivity`, which is project- and issue-bound. The UI reuses `@plane/blocks/activity` components.
- **Alternatives considered**: Writing into `IssueActivity`: wrong shape and wrong visibility rules.

### R15. Measurements (FR-055)

- **Decision**: OpenTelemetry instruments (the API already depends on `opentelemetry-api`/`sdk`) in `plane/utils/dashboards/telemetry.py`: counters for dashboards created, views, digests sent, embed loads, cache hit/miss, external fetch outcome; histograms for widget computation time, background refresh duration and external fetch latency. Attributes are limited to workspace id, widget type and outcome. Weekly viewers and share of public dashboards are derived by query from `Dashboard`/`DashboardActivity`/a per-week Redis HyperLogLog. Tokens, secrets and unsubscribe links are passed in headers, fragments or POST bodies so they do not reach request logs; a unit test asserts the logger middleware output for these routes.
- **Alternatives considered**: A new analytics table per view: unnecessary write load on the hottest path.

### R16. Frontend libraries

- **Decision**: Add `react-grid-layout` (12-column drag/resize grid, `apps/web` only) and `html-to-image` (*Download PNG*, used from `packages/blocks`) to the pnpm catalog. The public page and embed use a static CSS grid and need no grid library. Charts reuse `@plane/blocks/charts/*`. New strings go in a new `dashboards` i18n namespace, added to every locale with the `translate` skill.
- **Rationale**: The repository's drag-and-drop library (`@atlaskit/pragmatic-drag-and-drop`) has no resize or grid packing; building that is out of proportion. **Review**: two new frontend dependencies.
- **Alternatives considered**: Hand-rolled grid on pragmatic-drag-and-drop; hand-rolled SVG-to-canvas export (does not cover number and table widgets).

### R17. Drill-in, CSV, presentation mode, duplicate

- **Drill-in (FR-018)**: opens a dashboard-owned list route backed by `GET …/widgets/{id}/work-items/?segment=`, which uses the R3 queryset, so the list can never disagree with the chart or exceed the viewer's access. Rows link to the normal work-item page.
- **CSV (FR-017)**: same queryset, streamed, columns ID, title, state, assignee, due date, every row passed through `sanitize_csv_row`; capped at 10,000 rows with a truncation marker row (**Review**: cap value).
- **Presentation mode (FR-009)**: a route outside the sidebar layout that re-requests the dashboard and widget data every 5 minutes through the same authenticated endpoints, so access is re-checked each time; a 403/404 replaces the content with a "no longer available" state.
- **Duplicate (FR-008)**: server-side copy in one transaction: widgets, layout and saved filters; each widget's projects intersected with the caller's memberships; external secrets copied only when the caller has `edit` on the original, otherwise the copy's source is flagged `needs_credentials`.

### R18. Testing approach

- **Decision**: Backend: pytest. Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_*_app.py` and `contract/space/`, unit tests in `plane/tests/unit/{utils,bg_tasks,serializers}/`, following `apps/api/plane/tests/TESTING_GUIDE.md`. Frontend: vitest in `packages/blocks` (widget renderers, public renderer) and `packages/services` (clients). `apps/web`, `apps/space` and `apps/admin` have no test runner; logic that needs tests is placed in the packages. Type, lint and format checks via `pnpm check`.
- **Security-critical test sets** (each maps to a success criterion): visibility matrix (SC-007), public payload scan (SC-008), revocation (SC-009), fetch destination matrix and secret non-disclosure (SC-010).

## Open items carried to implementation

None block planning. The **Review** items above (R9 digest scope intersection and font coverage, R13 who flips the switch, R16 new dependencies, R17 CSV cap) and the exact rate-limit numbers (R7, R9, R11) are recorded defaults that can be changed without altering the design.
