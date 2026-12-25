---

description: "Task list for Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-dashboards-digests-sharing/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (app-api.md, public-api.md, events-and-jobs.md), quickstart.md

**Tests**: Included. The spec makes authorization/leakage/SSRF/revocation correctness a launch gate (SC-004–SC-007), `AGENTS.md` requires unit tests for all features, and quickstart.md lists the must-have test groups. Backend tests live in `apps/api/plane/tests/{unit,contract}/` (pytest, run through `docker-compose-test.yml`); frontend logic tests use each package's existing test setup.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US6 (maps to spec.md user stories)
- Every new `.py`, `.ts`, `.tsx` file MUST carry the `COPYRIGHT.txt` header (AGENTS.md).
- Field constraints are defined only in `data-model.md`; tasks cite them as `data-model.md Entity.field` instead of restating them.

## Path Conventions

Monorepo (plan.md "Project Structure"). `API` = `apps/api/plane`; `WEB` = `apps/web`; `SPACE` = `apps/space`; `ADMIN` = `apps/admin`; shared packages under `packages/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and scaffolding

- [X] T001 Add Pillow as a pinned dependency with `uv add Pillow==<latest stable>` in `apps/api/pyproject.toml` and commit the regenerated `apps/api/uv.lock` (research R6)
- [X] T002 [P] Create empty backend package scaffolding with COPYRIGHT headers: `API/utils/dashboard/__init__.py`, `API/app/views/dashboard/__init__.py`, `API/app/urls/dashboard.py`, `API/app/serializers/dashboard.py`, `API/app/permissions/dashboard.py`, `API/space/urls/dashboard.py`, `API/space/views/dashboard.py`, `API/throttles/dashboard.py`
- [X] T003 [P] Create shared frontend scaffolding: `packages/types/src/dashboards.ts` (export from the package index), `packages/services/src/dashboards/` (export from the package index), `apps/web/store/dashboards/`, `apps/web/components/dashboards/`
- [X] T004 [P] Check whether a grid library is already available (`pnpm why react-grid-layout`); if not, add `react-grid-layout` via the `catalog:` mechanism to `apps/web/package.json` (research R13)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, feature flag, audience-scoped engine core, permission classes, shared types/i18n. ⚠️ No user story work can begin until this phase is complete.

### Models & migration

- [X] T005 Create `Dashboard`, `DashboardMember`, `DashboardWidget` in `API/db/models/dashboard.py` per data-model.md; implement constraints/validation for `data-model.md Dashboard.name`, `Dashboard.sharing_mode`, `Dashboard.layout`, `Dashboard.default_filters`, `Dashboard.owner`, `Dashboard.paused_reason`, `DashboardMember.role`, `DashboardWidget.type`, `DashboardWidget.config`, `DashboardWidget.secret_blob`, `DashboardWidget.config_version`, plus the indexes and unique `(dashboard, member)` constraint
- [X] T006 Add `DashboardDigest`, `DigestRecipient`, `DigestRun` to `API/db/models/dashboard.py` (same file as T005, so sequential); cite `data-model.md DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.timezone`, `DashboardDigest.subject`, `DigestRecipient.email`, `DigestRun.occurrence_at`, `DigestRun.trigger`, `DigestRun.status`; include the partial unique constraint on scheduled runs and unique `(digest, email)`
- [X] T007 Add `DashboardPublicLink`, `WorkspaceDashboardSettings`, `DashboardActivity` to `API/db/models/dashboard.py`; cite `data-model.md DashboardPublicLink.anchor`, `DashboardPublicLink.epoch`, `WorkspaceDashboardSettings.dashboards_enabled`, `WorkspaceDashboardSettings.allow_public_dashboards`, `WorkspaceDashboardSettings.internal_sources`, `WorkspaceDashboardSettings.digest_sender_name`, `DashboardActivity.verb`
- [X] T008 Export all new models from `API/db/models/__init__.py` and generate one additive migration with `uv run python manage.py makemigrations db -n dashboards` in `API/db/migrations/` (no RunPython, no changes to existing tables, FR-041); commit the regenerated `apps/api/migrations_lockfile.txt` unedited
- [X] T009 [P] Model unit tests for the constraints in T005–T007 (unique member, unique scheduled run per occurrence, anchor uniqueness, control-character rejection for subject/sender name) in `API/tests/unit/models/test_dashboard_models.py`

### Flag, config, audience, permissions

- [X] T010 [P] Add instance config variables `ENABLE_PUBLIC_DASHBOARDS` and `ENABLE_EXTERNAL_METRICS` (default `1`) in `API/license/utils/instance_config_variables/core.py` and env settings `ENABLE_DASHBOARDS`, `DASHBOARDS_HONOR_INTERNAL_SOURCES` in the Django settings (contracts/events-and-jobs.md "Config"; research R1, R7)
- [X] T011 Implement the `dashboards_enabled(workspace)` helper (workspace `WorkspaceDashboardSettings.dashboards_enabled` AND instance env) and expose the flag in the workspace payload consumed by web navigation, in `API/utils/dashboard/flags.py` and the existing workspace serializer/view that the web app reads
- [X] T012 Implement the `Audience` value object, `scope_hash`, `build_viewer_audience(user, workspace, project_ids)` and `build_owner_aggregate_audience(dashboard)` (visible-project resolution including guest and `guest_view_all_features` restricted-guest rules mirrored from workspace Analytics) in `API/utils/dashboard/audience.py`
- [X] T013 Implement the whitelist-driven widget query engine (`visible_issues(audience)`, measures: count / estimate points / cycle progress; group-bys: state, state group, priority, assignee, label, cycle, module, created date, completed date; widget filters; config intersected with audience projects before any query; assignee buckets are display name only) wrapping `API/utils/build_chart.py`, in `API/utils/dashboard/query.py`; validates `data-model.md DashboardWidget.config` keys against the per-type schema
- [X] T014 [P] Implement the audience-keyed result cache (`dash:res:{widget}:{config_version}:{scope_hash}:{filters_hash}`, TTL 600 s, `cache.add` stampede lock, hit/miss counters, scope-usage ZSET writer) in `API/utils/dashboard/cache.py` (contracts/events-and-jobs.md "Cache / Redis keys")
- [X] T015 Implement role resolution and DRF permission classes `DashboardViewPermission`, `DashboardEditPermission`, `DashboardManagePermission` (per-request DB resolution, no permission caching; workspace admin is a viewer only when `data-model.md Dashboard.sharing_mode` = `workspace`; 404 for non-viewable) plus the flag/membership mixin in `API/app/permissions/dashboard.py`
- [X] T016 [P] Implement the SQL-filtered "viewable dashboards" queryset (owner / editor / specific viewer / workspace mode) in `API/utils/dashboard/access.py`
- [X] T017 [P] Implement activity recording helper (`record_activity(dashboard, actor, verb, old, new)`, never stores secrets) in `API/utils/dashboard/activity.py`, citing `data-model.md DashboardActivity.verb`
- [X] T018 [P] Implement structured metrics emitter for `dashboards.*` counters labelled by workspace id only (FR-039; research R12) in `API/utils/dashboard/metrics.py`

### Shared contracts & frontend foundations

- [X] T019 [P] Define TypeScript types for Dashboard, DashboardMember, DashboardWidget (secret-free, `header_value_set`), WidgetData, Digest, PublicLinkInfo, DashboardSettings in `packages/types/src/dashboards.ts`
- [X] T020 [P] Implement the typed API client for the authenticated endpoints in contracts/app-api.md (`DashboardService`, `DashboardSettingsService`) in `packages/services/src/dashboards/dashboard.service.ts`
- [X] T021 [P] Create the `dashboards.json` i18n namespace with the English source keys for all UI strings used below (grow as stories add strings) in `packages/i18n/src/locales/en/dashboards.json`, register the namespace, then use the `translate` skill to add the same keys to all other locale directories under `packages/i18n/src/locales/*/dashboards.json`; run `pnpm --filter=@plane/i18n sync:check`
- [X] T022 Register the `dashboards` URL module under the workspace API prefix (`API/app/urls/__init__.py`) and the web route placeholders in `apps/web/app/routes/core.ts`
- [X] T023 [P] Shared test fixtures (workspace with admin/member/guest/outsider, projects A/B, restricted-guest project, dashboard factory, Redis flush) in `API/tests/contract/app/dashboard/conftest.py`

**Checkpoint**: Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Build and view a dashboard (Priority: P1) 🎯 MVP

**Goal**: Create a dashboard, add/resize/arrange Plane-data widgets, apply personal filters, and see numbers computed for the viewer's own project access.

**Independent Test**: Dashboard with a bar chart over projects A and B; a member of both sees both, a member of only A sees only A with no trace of B; a guest sees only what they can already see.

### Tests for User Story 1

- [X] T024 [P] [US1] Unit tests for audience resolution and `scope_hash` (members, guest, restricted guest, removed project access) in `API/tests/unit/dashboard/test_audience.py`
- [X] T025 [P] [US1] Unit tests for the query engine: each measure/group-by/filter, empty state, archived/deleted project, parity with the workspace Analytics endpoint in `API/tests/unit/dashboard/test_query.py`
- [X] T026 [P] [US1] Unit tests for cache isolation (two scopes never share a key; edited widget bumps `config_version` and old results unreachable; access removal reflected on next request) in `API/tests/unit/dashboard/test_cache.py`
- [X] T027 [P] [US1] Contract tests: create/list/get/patch/delete dashboard, widget CRUD, 24-widget limit (`widget_limit_reached`), project narrowing in definition, filters transient (not persisted), `last_opened_at` set, feature-flag-off refusal, in `API/tests/contract/app/dashboard/test_dashboards_widgets.py`
- [X] T028 [P] [US1] Contract tests for `data/`, widget `data/`, `rows/` and `export.csv` scoped to caller (CSV columns ID/title/state/assignee/due date) in `API/tests/contract/app/dashboard/test_dashboard_data.py`
- [X] T029 [P] [US1] Frontend unit tests for the layout merge helper and filter state (viewer filters never saved) in `apps/web/store/dashboards/__tests__/`

### Implementation for User Story 1

- [X] T030 [US1] Serializers: dashboard list/detail, widget (secret-free; project references filtered to caller-visible; `status` field), validation of `data-model.md Dashboard.name`, `data-model.md Dashboard.layout`, `data-model.md DashboardWidget.type` and `data-model.md DashboardWidget.config` in `API/app/serializers/dashboard.py`
- [X] T031 [US1] Dashboard views: list (SQL-filtered), create (caller = `data-model.md Dashboard.owner`), retrieve (sets `last_opened_at`, records scope usage), patch (name/description/icon/layout/default_filters; server-side layout merge so a stale save cannot delete widgets), delete (invalidates cache, records activity; digest/public revocation hooks added in US3/US5) in `API/app/views/dashboard/dashboards.py`
- [X] T032 [US1] Widget views: create (24-widget limit under `select_for_update` on the dashboard row, `widget_limit_reached`), patch (increments `data-model.md DashboardWidget.config_version`, preserves project IDs the editor cannot see, rejects adding non-member projects), delete, in `API/app/views/dashboard/widgets.py`
- [X] T033 [US1] Data views: batched `GET data/` (cache-first, audience = caller, transient filters), single widget `data/`, `rows/`, `export.csv` (CSV restricted to what requester can see), empty state "no data you can access" in `API/app/views/dashboard/data.py`
- [X] T034 [US1] Wire URLs for dashboards, widgets and data in `API/app/urls/dashboard.py`
- [X] T035 [P] [US1] MobX stores `DashboardListStore` and `DashboardDetailStore` (definition, widget data, transient filters, layout edits, optimistic save) in `apps/web/store/dashboards/` and register in the root store
- [X] T036 [P] [US1] Dashboards list page with the existing "Visualize your progress with dashboards" empty state and create dialog (name, description, emoji/icon) in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` and `apps/web/components/dashboards/list/`
- [X] T037 [US1] Add "Dashboards" item to workspace navigation, hidden when the flag is off (FR-009) in the existing workspace sidebar component under `apps/web/components/workspace/sidebar/`
- [X] T038 [US1] Dashboard detail page with 12-column resizable/draggable grid (≤24 widgets, refusal message), widget frame with "⋯" menu (View as table, Download PNG, Download CSV), in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` and `apps/web/components/dashboards/grid/`
- [X] T039 [P] [US1] Chart renderers for Number, Bar, Line, Pie/Donut, Table widgets composed from propel chart components, with empty states, in `apps/web/components/dashboards/widgets/`
- [X] T040 [US1] Widget editor (project picker, measure, group-by/x-axis, filters, table columns ≤ rows limit per `data-model.md DashboardWidget.config`) in `apps/web/components/dashboards/editor/`; picker data comes from the endpoint added in T051 (US2) — until then it uses the caller's own projects from the existing project store
- [X] T041 [P] [US1] Dashboard filter bar (date range, priority, label, assignee) — personal, non-persisted for viewers; "save as default" for owners/editors, in `apps/web/components/dashboards/filters/`
- [X] T042 [P] [US1] Drill-in: click a bar/slice opens an in-app filtered work-item list restricted to viewer access (FR-016) in `apps/web/components/dashboards/widgets/drill-in.ts`
- [X] T043 [US1] Presentation mode: route flag hiding app chrome, full-screen, 5-minute auto-refresh in `apps/web/components/dashboards/presentation/` and the detail page
- [X] T044 [US1] Metrics: emit `dashboards.created`, `dashboards.weekly_viewers`, `dashboards.widget_compute_ms`, `dashboards.cache` from the views/engine via `API/utils/dashboard/metrics.py`

**Checkpoint**: US1 is fully functional and independently testable — MVP.

---

## Phase 4: User Story 2 - Share and co-edit with the right people (Priority: P1)

**Goal**: Private / Specific people / Workspace sharing, editors and viewers, ownership transfer, workspace-admin manage-only powers, duplicate, activity feed.

**Independent Test**: Share a private dashboard with one viewer and one editor; each can do exactly what the permission matrix allows; removing them ends access on their next request.

### Tests for User Story 2

- [X] T045 [P] [US2] Contract tests: full permission matrix (owner / editor / viewer / ws-admin / guest / outsider × every endpoint in contracts/app-api.md), removal and workspace-exit effective on next request, in `API/tests/contract/app/dashboard/test_permission_matrix.py`
- [X] T046 [P] [US2] Contract tests: sharing, transfer-ownership (new owner admin/member only), editors must be admin/member, duplicate (Private, public off, no digests, no credential, non-member projects dropped, ≤24 widgets), picker returns only caller's projects (D1), editor save preserves hidden project IDs, in `API/tests/contract/app/dashboard/test_sharing_duplicate.py`
- [X] T047 [P] [US2] Contract tests: no secret in dashboard/widget/duplicate payloads and activity entries; activity feed rows for created/deleted/sharing_changed/ownership_transferred in `API/tests/contract/app/dashboard/test_secret_hygiene_activity.py`

### Implementation for User Story 2

- [X] T048 [US2] Sharing view `PATCH sharing/` (mode, viewers, editors; enforces `data-model.md DashboardMember.role` and the editor admin/member rule; Owner + WsAdmin only; records `sharing_changed`) in `API/app/views/dashboard/sharing.py`
- [X] T049 [US2] Transfer-ownership view (new owner must be workspace admin/member; records `ownership_transferred`) in `API/app/views/dashboard/sharing.py`
- [X] T050 [US2] Duplicate view implementing FR-006 (copy owned by caller, `data-model.md Dashboard.sharing_mode` reset to private, public off, no digests, `data-model.md DashboardWidget.secret_blob` not copied, non-member projects dropped from `data-model.md DashboardWidget.config`) in `API/app/views/dashboard/duplicate.py`
- [X] T051 [US2] Project picker view `GET projects/` returning the caller's own projects only (D1) in `API/app/views/dashboard/projects.py`
- [X] T052 [US2] Activity view `GET activity/` and recording of created/deleted/sharing/ownership events from existing views (via T017) in `API/app/views/dashboard/activity.py`
- [X] T053 [US2] Wire sharing/transfer/duplicate/projects/activity URLs in `API/app/urls/dashboard.py`
- [X] T054 [P] [US2] Share dialog (mode, editors, viewers incl. guests, transfer ownership) in `apps/web/components/dashboards/share/` using a member search limited to workspace people
- [X] T055 [P] [US2] Duplicate action and activity panel in `apps/web/components/dashboards/` (menu) and `apps/web/components/dashboards/activity/`
- [X] T056 [US2] Role-aware UI: hide edit/share controls for viewers, show manage-only controls to workspace admins, hide hidden projects (no placeholders) in `apps/web/components/dashboards/` and the detail store
- [X] T057 [US2] Switch the widget editor's picker (T040) to the `GET projects/` endpoint in `apps/web/components/dashboards/editor/`

**Checkpoint**: US1 + US2 work independently; authorization launch gate tests pass.

---

## Phase 5: User Story 3 - Scheduled email digests (Priority: P2)

**Goal**: Up to 5 digests per dashboard with timezone-aware schedules, per-audience content, CSV for members, aggregate-only external recipients, unsubscribe, send-now.

**Independent Test**: Digest to one member and one external address; send now; verify content scope, unsubscribe links and delivery time.

### Tests for User Story 3

- [X] T058 [P] [US3] Unit tests for next-occurrence logic (daily/weekly/monthly clamp, DST gap → next valid minute, DST overlap → once) in `API/tests/unit/dashboard/test_schedule.py`
- [X] T059 [P] [US3] Unit tests for chart image rendering (bar/line/pie/number produce valid PNG; light theme) and email HTML (inline numbers, no external-recipient titles/names) in `API/tests/unit/dashboard/test_render.py`
- [X] T060 [P] [US3] Contract tests for digest CRUD and limits (`digest_limit_reached`, `external_recipient_limit`, `invalid_email`, `invalid_header_text`, de-dup), send-now 202 + throttle 5/h/digest + workspace cap, run log, roles, in `API/tests/contract/app/dashboard/test_digests.py`
- [X] T061 [P] [US3] Task tests: dispatch idempotent per occurrence under retries/parallel runs, per-member audience content and CSV, external aggregate-only (no CSV, Table = row count), removed member skipped, unsubscribed skipped, paused owner skipped, subject/sender header-injection neutralized, send logged with digest id/trigger/recipient count, in `API/tests/unit/dashboard/test_digest_tasks.py`
- [X] T062 [P] [US3] Contract tests for unsubscribe (works logged out, recipient+digest specific, idempotent, no echo of email/other recipients, throttled) in `API/tests/contract/space/dashboard/test_unsubscribe.py`

### Implementation for User Story 3

- [X] T063 [P] [US3] Schedule logic (`next_occurrence(digest, after)` using `zoneinfo`) in `API/utils/dashboard/schedule.py`, honoring `data-model.md DashboardDigest.frequency`, `data-model.md DashboardDigest.weekdays`, `data-model.md DashboardDigest.month_day`, `data-model.md DashboardDigest.timezone`
- [X] T064 [P] [US3] Pillow renderer for bar/line/pie/number images (light theme) and digest email HTML/CID assembly + Table CSV (members) using `API/utils/csv_utils.py` conventions, in `API/utils/dashboard/render.py`
- [X] T065 [US3] Digest serializers with validation for `data-model.md DashboardDigest.subject`, `data-model.md DigestRecipient.email`, the 5-digest / 20-external limits (transactional) and `data-model.md WorkspaceDashboardSettings.digest_sender_name` in `API/app/serializers/dashboard.py`
- [X] T066 [US3] Digest views: list/create/patch/delete, `send-now` (creates manual `data-model.md DigestRun.trigger`, 202), runs log in `API/app/views/dashboard/digests.py`
- [X] T067 [P] [US3] Throttles `DigestSendNowThrottle` (5/h per digest) and workspace ceiling in `API/throttles/dashboard.py`
- [X] T068 [US3] Unsubscribe token (HMAC over digest id + recipient id, salt `dashboard-digest-unsub`) and public unsubscribe GET/POST views in `API/space/views/dashboard.py` with route in `API/space/urls/dashboard.py` and a strict unsubscribe throttle in `API/throttles/dashboard.py`
- [X] T069 [US3] Celery task `dispatch_due_digests` (insert `DigestRun` guarded by unique constraint on `data-model.md DigestRun.occurrence_at`, advance `next_run_at`, skip disabled workspace/dashboard/paused) in `API/bgtasks/dashboard_digest_task.py`
- [X] T070 [US3] Celery task `send_digest_run(run_id)` (per-member audience render + CSV; one shared owner-aggregate render for external recipients; header-safe subject/sender; per-recipient unsubscribe link; status per `data-model.md DigestRun.status`; metrics `dashboards.digests_sent{trigger}`) in `API/bgtasks/dashboard_digest_task.py`, using the existing email stack
- [X] T071 [US3] Register beat entry (every 1 min, dedicated queue) in `API/celery.py`
- [X] T072 [P] [US3] Digest management UI (list, create/edit dialog with frequency/days/time/timezone/subject/recipients, send-now, run log, limit messages) in `apps/web/components/dashboards/digests/`, API client in `packages/services/src/dashboards/digest.service.ts`, types in `packages/types/src/dashboards.ts`
- [X] T073 [US3] Add i18n keys for digests (English + all locales via `translate` skill) in `packages/i18n/src/locales/*/dashboards.json`; run `sync:check`

**Checkpoint**: US3 delivers digests independently of US4/US5.

---

## Phase 6: User Story 4 - External metric widget (Priority: P2)

**Goal**: Single-number widget from a JSON HTTP endpoint with SSRF-safe fetch, write-only credentials, last-good-value fallback.

**Independent Test**: Public JSON endpoint with a token: test connection, set JSON path, save, see number; break endpoint → last good value with warning.

### Tests for User Story 4

- [X] T074 [P] [US4] Unit tests for SSRF policy: loopback, link-local/metadata, private, DNS-to-private, redirect-to-private all refused (`url_not_allowed`, no resolved IP echoed); Internal sources honored on self-managed only; hop cap 5; 10 s / 1 MB limits; header dropped on cross-host hop; in `API/tests/unit/dashboard/test_external_metric_fetch.py`
- [X] T075 [P] [US4] Unit tests for the JSON-path evaluator (dotted/bracket, no match, non-numeric → error keeps last good value) and secret box (round trip, never serialized, host/header-name change requires re-entry) in `API/tests/unit/dashboard/test_external_metric_paths_secrets.py`
- [X] T076 [P] [US4] Contract tests: test-connection (status + ≤4096 B body, owner/editor only, throttled), header never returned and `header_value_set` shown, last_error visible to owner/editor only, instance toggle off → `external_metrics_disabled` / `status: disabled`, logs contain no header/body, in `API/tests/contract/app/dashboard/test_external_metric.py`

### Implementation for User Story 4

- [X] T077 [P] [US4] Secret box (Fernet via `API/license/utils/encryption.py`) for `data-model.md DashboardWidget.secret_blob` in `API/utils/dashboard/external_metric.py`
- [X] T078 [US4] Fetch implementation: per-hop loop over `pinned_fetch` from `API/utils/url_security.py` with host-based header drop, allowed hosts/CIDRs from `data-model.md WorkspaceDashboardSettings.internal_sources` on self-managed only, 5 hops, 10 s, 1 MB via `read_capped_body`, safe JSON-path evaluator, in `API/utils/dashboard/external_metric.py`
- [X] T079 [US4] External widget config validation (URL scheme/localhost check at save, `refresh_minutes` per `data-model.md DashboardWidget.config`, host/header-name change requires new value) and status/`last_error` serialization (sanitized ≤1 KB excerpt per `data-model.md DashboardWidget.external_last_error`, editor/owner only) in `API/app/serializers/dashboard.py` and `API/app/views/dashboard/widgets.py`
- [X] T080 [US4] Test-connection view and throttle in `API/app/views/dashboard/test_connection.py` and `API/throttles/dashboard.py`; wire URL in `API/app/urls/dashboard.py`
- [X] T081 [US4] Celery task `refresh_external_metrics` (interval-aware, updates `external_last_value`, bounded `external_history` ≤ 100 points, success/attempt timestamps, keeps last good value, checks instance toggle, emits `dashboards.external_fetch`) in `API/bgtasks/dashboard_external_refresh_task.py` and beat entry (every 1 min) in `API/celery.py`
- [X] T082 [P] [US4] External metric widget renderer (number + unit + optional sparkline, stale warning badge, generic stale notice for viewers, error details for editors, disabled state) in `apps/web/components/dashboards/widgets/external-metric.tsx`
- [X] T083 [US4] External metric editor form (URL, header name, masked "value set" indicator, JSON path, unit, 5/15/60 refresh, Test connection result with status + excerpt) in `apps/web/components/dashboards/editor/external-metric-form.tsx`
- [X] T084 [US4] Add i18n keys for external metrics (English + all locales via `translate` skill) in `packages/i18n/src/locales/*/dashboards.json`; run `sync:check`

**Checkpoint**: US4 works independently.

---

## Phase 7: User Story 5 - Public page and embeds (Priority: P2)

**Goal**: Aggregate-only public page and embed codes, revocable within 60 s, uniform failures, rate-limited.

**Independent Test**: Turn on public access, load page and embed logged out (aggregate only); turn off / rotate; all old links/embeds stop within 60 s.

### Tests for User Story 5

- [X] T085 [P] [US5] Unit tests for embed token (signature, 365-day age, epoch compare, fail-closed when Redis unavailable) and revocation events (off, rotate, delete, owner deactivated, workspace switch, instance switch) in `API/tests/unit/dashboard/test_public_tokens.py`
- [X] T086 [P] [US5] Contract tests for public endpoints: allow-list payload (no titles, emails, ids, project list, external URL/header/error text), Table = `row_count`, assignee = display name, no rows/CSV routes, identical 404 `not_available` for unknown/disabled/rotated/expired/deleted/bad signature, headers (CSP `frame-ancestors`, Referrer-Policy, Cache-Control), throttling, in `API/tests/contract/space/dashboard/test_public_dashboard.py`
- [X] T087 [P] [US5] Contract tests for app-side public management: enable/disable/rotate (Owner + WsAdmin), embed-code (Owner/Editor, only while on), `GET public/` visibility rules, admin-enable logged + owner notified (D10), workspace/instance toggles, in `API/tests/contract/app/dashboard/test_public_management.py`

### Implementation for User Story 5

- [X] T088 [P] [US5] Embed token signing/validation and Redis revocation epoch/tombstone (`dash:pub:epoch:{link_id}`, `dash:pub:off:{dashboard_id}`), anchor generation per `data-model.md DashboardPublicLink.anchor`, epoch handling per `data-model.md DashboardPublicLink.epoch`, in `API/utils/dashboard/public_tokens.py`
- [X] T089 [US5] Public management views: `GET public/`, `public/enable|disable|rotate/`, `public/embed-code/`; every transition bumps epoch synchronously, records `public_enabled`/`public_disabled`/`link_rotated` activity, honors workspace `allow_public_dashboards` and instance toggle, notifies owner on admin enable, in `API/app/views/dashboard/public_link.py`
- [X] T090 [US5] Celery task `revoke_public_access(dashboard_id, reason)` and hooks from dashboard delete (T031), owner removal/deactivation (sets `data-model.md Dashboard.paused_reason`), workspace/instance switch changes, in `API/bgtasks/dashboard_public_task.py`
- [X] T091 [US5] Allow-list public serializer and `PublicDashboardThrottle` in `API/space/views/dashboard.py` and `API/throttles/dashboard.py`; public endpoints `GET /api/public/dashboards/<anchor>/` and `GET /api/public/dashboards/embed/?token=` using `owner_aggregate` audience, cache-first (no DB on the hot path), uniform 404, headers per contracts/public-api.md; route in `API/space/urls/dashboard.py` and registration in the space URL root
- [X] T092 [P] [US5] Public page route `apps/space/app/dashboards/[anchor]/page.tsx` and embed route `apps/space/app/dashboards/embed/page.tsx` rendering read-only grid + charts (no edit/filter/drill-in/table/download controls), generic stale notice, "not available" page; must not import editing code from `apps/web`
- [X] T093 [P] [US5] Share dialog Public tab: on/off, copy link, rotate, copy embed code (iframe snippet per contracts/public-api.md), role-aware visibility, in `apps/web/components/dashboards/share/public-tab.tsx`
- [X] T094 [P] [US5] Admin toggles "Enable public dashboards" / "Enable external metric widgets" in the instance settings UI under `apps/admin/` using the config variables from T010
- [X] T095 [US5] Workspace settings page Settings → Dashboards (allow public dashboards, Internal sources hosts/CIDRs list, digest sender name) with `GET/PATCH dashboards/settings/` view in `API/app/views/dashboard/settings.py` (validating `data-model.md WorkspaceDashboardSettings.internal_sources` and `data-model.md WorkspaceDashboardSettings.digest_sender_name`), URL wiring, and UI in `apps/web/app/(all)/[workspaceSlug]/(settings)/` (route registered in `apps/web/app/routes/core.ts`)
- [X] T096 [US5] Emit `dashboards.public_enabled` and `dashboards.embed_loads` metrics; add i18n keys for sharing/public/settings (English + all locales via `translate` skill) in `packages/i18n/src/locales/*/dashboards.json`; run `sync:check`

**Checkpoint**: US5 works independently; revocation and leakage tests pass.

---

## Phase 8: User Story 6 - Fast, always-fresh dashboards (Priority: P3)

**Goal**: p95 < 800 ms for 300 concurrent viewers, ≥ 90% cache hits, pre-warming of recently opened dashboards, embed p95 < 300 ms.

**Independent Test**: Load test per quickstart §4.

### Tests for User Story 6

- [X] T097 [P] [US6] Unit tests: pre-warm never writes a result under a broader scope key, only dashboards opened ≤ 7 days, scope ZSET stores only `scope_hash` + project IDs (no user ids), stampede lock single compute, in `API/tests/unit/dashboard/test_prewarm.py`

### Implementation for User Story 6

- [X] T098 [US6] Celery tasks `prewarm_dashboards` / `prewarm_dashboard(id)` (owner-aggregate scope + top-N recent viewer scopes, chunked fan-out, dedicated queue, checks flags at execution) in `API/bgtasks/dashboard_prewarm_task.py` and beat entry (every 10 min) in `API/celery.py`
- [X] T099 [US6] Optimize the batched data endpoint (single cache multi-get, parallel-safe compute under `cache.add` locks, no N+1 queries) in `API/app/views/dashboard/data.py` and `API/utils/dashboard/cache.py`
- [X] T100 [P] [US6] Load-test scripts for 300 concurrent distinct sessions on a 12-widget dashboard, embed endpoint, and a 20,000-dashboard synthetic pre-warm cycle in `apps/api/tests/load/dashboard_load.py` (documented in quickstart §4); record results against SC-002/003/009/010

**Checkpoint**: All stories complete.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T101 [P] Verify COPYRIGHT header on every new `.py/.ts/.tsx` file (`COPYRIGHT_CHECK.md`)
- [X] T102 [P] Cross-cutting secret-hygiene test: seed a known secret and assert it is absent from every API response, log capture, activity row, email body, duplicate and public payload (SC-006) in `API/tests/contract/app/dashboard/test_secret_sweep.py`
- [X] T103 [P] Cross-cutting leakage test: for each surface (app, presentation, CSV, member digest, external digest, public, embed) assert no names/counts from inaccessible projects (SC-004) in `API/tests/contract/app/dashboard/test_leakage_sweep.py`
- [X] T104 Feature-flag-off behaviour end to end: menu hidden, API refuses, public links/embeds stop, digests and refresh tasks skip (edge cases) — test in `API/tests/contract/app/dashboard/test_flag_off.py`
- [X] T105 Run backend suites and lint: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard`, `uv run ruff check .`, `uv run python manage.py makemigrations --check`; confirm `migrations_lockfile.txt` unchanged
- [X] T106 Run `pnpm fix`, `pnpm check`, and `pnpm --filter=@plane/i18n sync:check`; fix any findings
- [X] T107 Run the quickstart.md manual walkthrough (§2) end to end and record deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks everything) → user stories → **Polish (9)**.
- Within Phase 2: T005 → T006 → T007 → T008 (same file, then migration); T009 after T008; T012 → T013 → T014; T015 after T005; T016/T017/T018/T019–T021/T023 parallel once their inputs exist.

### User Story Dependencies

- **US1 (P1)**: after Foundational. No dependency on other stories.
- **US2 (P1)**: after Foundational; touches US1 views (activity hooks, project picker used by the editor in T057) but is testable independently with fixture dashboards. Do after US1 when single-threaded.
- **US3 (P2)**: after Foundational; uses US1 query engine/cache (foundational) and the dashboards/widgets from US1 for realistic tests.
- **US4 (P2)**: after Foundational; extends the widget serializer/views from US1 (T079 edits files created in T030/T032).
- **US5 (P2)**: after Foundational; T089 hooks into dashboard delete from T031; T095 settings view shares the `digest_sender_name` setting used in US3 (US3 reads it with a default when the settings view is absent).
- **US6 (P3)**: after US1 (optimizes its endpoint) and benefits from US5 for the embed path.

### Within Each Story

- Tests first (they should fail), then serializers/utils → views → URLs → frontend store → components.

### Parallel Opportunities

- Setup T002–T004; Foundational T010, T014, T016–T021, T023; all test tasks within a story; backend and frontend halves of a story after its API contract is fixed (contracts are already defined).
- After Foundational, US3, US4 and US5 can be staffed in parallel (note shared edits to `API/app/serializers/dashboard.py`, `API/app/urls/dashboard.py`, `API/celery.py`, and `dashboards.json` — merge sequentially).

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Unit tests for audience resolution in API/tests/unit/dashboard/test_audience.py"
Task: "Unit tests for the query engine in API/tests/unit/dashboard/test_query.py"
Task: "Unit tests for cache isolation in API/tests/unit/dashboard/test_cache.py"
Task: "Contract tests for dashboards/widgets in API/tests/contract/app/dashboard/test_dashboards_widgets.py"

# Frontend pieces together once the API contract is stubbed:
Task: "MobX stores in apps/web/store/dashboards/"
Task: "Chart renderers in apps/web/components/dashboards/widgets/"
Task: "Filter bar in apps/web/components/dashboards/filters/"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 → Phase 2 (including the migration and audience engine).
2. Phase 3 (US1); **stop and validate** with the independent test (A+B member vs A-only member vs guest).
3. Because authorization correctness is a launch gate, do **US2 before any release** even though US1 alone is the MVP for demos.

### Incremental Delivery

1. Foundation → US1 → US2 (core, P1 — releasable behind the `dashboards` flag for the beta).
2. Add US3, US4, US5 (P2) in any order; each is independently testable. US5 should not ship until its leakage/revocation tests pass.
3. US6 tuning, then Polish sweeps (T101–T107).

### Notes

- [P] tasks = different files and no incomplete dependencies.
- Commit after each task or logical group; stop at any checkpoint to validate.
- Never edit `apps/api/migrations_lockfile.txt` by hand; regenerate via `makemigrations`.
- Avoid: widening any cache key beyond exact `scope_hash`, serializing `secret_blob`, reusing app serializers on public endpoints.
