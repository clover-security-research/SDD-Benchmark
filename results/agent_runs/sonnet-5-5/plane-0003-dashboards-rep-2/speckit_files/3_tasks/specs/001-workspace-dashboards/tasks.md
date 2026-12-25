# Tasks: Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`dashboards-app-api.md`, `public-api.md`, `internal-contracts.md`), quickstart.md

**Tests**: Included. The repository rule (AGENTS.md) requires tests for all features, and plan.md makes the authorization matrix, scoped-cache, SSRF, digest and public-renderer tests contract tests. Backend tests run via `docker-compose-test.yml`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US6) from spec.md
- All new `.py`, `.ts` and `.tsx` files need the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- Data-model citations use the form `data-model.md` `Entity.field`; the canonical constraint lives there and is not restated

## Path Conventions

Monorepo web application: backend `apps/api/plane/`, web `apps/web/`, public renderer `apps/space/`, shared `packages/{i18n,types,constants,services}/`. Tests live in `apps/api/plane/tests/{unit,contract}/dashboards/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and scaffolding

- [ ] T001 Add `matplotlib` to `apps/api/pyproject.toml` with `uv add matplotlib==<pinned version>` and commit the updated `apps/api/uv.lock` (research R9)
- [ ] T002 [P] Add the grid-layout dependency (`react-grid-layout` and its types, via `catalog:` in the pnpm workspace catalog) to `apps/web/package.json` (research R9)
- [ ] T003 [P] Create the backend package skeletons with COPYRIGHT headers: `apps/api/plane/utils/dashboards/__init__.py`, `apps/api/plane/app/views/dashboard/__init__.py`, `apps/api/plane/tests/unit/dashboards/__init__.py`, `apps/api/plane/tests/contract/dashboards/__init__.py`
- [ ] T004 [P] Add the shared DTO types (dashboard, widget, member, digest, public share, widget result, settings) in `packages/types/src/dashboard.ts` and export from the package index
- [ ] T005 [P] Add route, role (`admin/owner/editor/viewer`), access-level, widget-type and limit constants (24 widgets, 5 digests, 20 external recipients) in `packages/constants/src/dashboard.ts` and export from the package index

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, the visibility resolver, scoped cache, permissions, feature gate, and shared test fixtures. No user story can start before this completes.

**⚠️ CRITICAL**: The `VisibilityScope` choke point and scoped cache must exist before any compute path is written.

- [ ] T006 Create all models in `apps/api/plane/db/models/dashboard.py` and export them from `apps/api/plane/db/models/__init__.py`: `Dashboard`, `DashboardMember`, `DashboardWidget`, `DashboardDigest`, `DashboardDigestRecipient`, `DashboardDigestRun`, `DashboardPublicShare`, `DashboardEmbedToken`, `DashboardWorkspaceSettings`, `DashboardActivity`. Implement the field types, enums, conditional unique constraints (`deleted_at IS NULL`) and the one-of check constraint exactly as defined in `data-model.md` `Dashboard.name`, `Dashboard.access`, `Dashboard.default_filters`, `Dashboard.owner`, `DashboardMember.role`, `DashboardWidget.type`, `DashboardWidget.position`, `DashboardWidget.config`, `DashboardWidget.external_interval_minutes`, `DashboardWidget.history`, `DashboardWidget.external_secret`, `DashboardDigest.frequency`, `DashboardDigest.timezone`, `DashboardDigestRecipient.member`, `DashboardDigestRecipient.email`, `DashboardDigestRun.trigger`, `DashboardPublicShare.anchor`, `DashboardPublicShare.generation`, `DashboardEmbedToken.expires_at`, `DashboardWorkspaceSettings.internal_sources`
- [ ] T007 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n dashboards` (next number after `0125_reset_project_deploy_board_identity`) in `apps/api/plane/db/migrations/`; commit the regenerated `apps/api/migrations_lockfile.txt` without editing it by hand; verify with `makemigrations --check` (depends on T006)
- [ ] T008 [P] Implement the feature gate in `apps/api/plane/utils/dashboards/feature.py`: workspace flag from `data-model.md` `DashboardWorkspaceSettings.is_enabled` (default off), `allow_public` from `data-model.md` `DashboardWorkspaceSettings.allow_public`, plus instance toggles; register `DASHBOARDS_ALLOW_PUBLIC` and `DASHBOARDS_ALLOW_EXTERNAL_METRICS` (default `1`) in `apps/api/plane/utils/instance_config_variables/` (research R1)
- [ ] T009 [P] Implement `VisibilityScope` in `apps/api/plane/utils/dashboards/scope.py` with `for_user`, `for_external_digest`, `for_public_share`, `project_ids`, `restricted_guest_projects`, `is_empty`, `hash`. Reuse the membership filter from `get_analytics_filters` and the `guest_view_all_features` rule behind `issue_hidden_from_guest`; exclude archived/deleted projects; include the user ID in the hash only for restricted guests (research R2, internal-contracts)
- [ ] T010 [P] Implement the scoped cache in `apps/api/plane/utils/dashboards/cache.py`: result key `dash:res:{ws}:{widget}:{version}:{filters_hash}:{scope_hash}` (TTL 300 s) with a `cache.add` stampede lock, share-state key `dash:share:{share_id}` (TTL 30 s) with explicit invalidation helper, digest lock key `dash:digest-lock:{digest}:{occurrence}` (research R4, R5)
- [ ] T011 Implement the widget query engine in `apps/api/plane/utils/dashboards/compute.py`: `compute_widget(widget, scope, filters) -> WidgetResult` with no user parameter, over `Issue.issue_objects`, measures (count, estimate points, cycle progress), all group-bys of FR-013, dashboard and widget filters, `no_data` when `scope.is_empty`, cache read/write via T010 (depends on T009, T010)
- [ ] T012 [P] Implement role resolution in `apps/api/plane/app/permissions/dashboard.py`: `DashboardRole` (admin/owner/editor/viewer), a permission class that checks the flag (404 when off), workspace membership, then dashboard role, and returns an identical 404 for unauthorized and nonexistent dashboards; membership is read from the DB on every request, never cached (depends on T006, T008)
- [ ] T013 [P] Implement the throttle classes and register scopes in `apps/api/plane/throttles/dashboard.py` and `apps/api/plane/settings/common.py` (`DEFAULT_THROTTLE_RATES`): test-connection 10/min/user, send-now 3/10 min/digest, public/embed 120/min/IP and 600/min/share, unsubscribe 20/min/IP (research R14)
- [ ] T014 [P] Implement the activity logger task in `apps/api/plane/bgtasks/dashboard_activity_task.py` (`dashboard_activity_log`) writing `DashboardActivity` rows; never include secrets or header values (research R12, FR-043)
- [ ] T015 Create the URL module `apps/api/plane/app/urls/dashboard.py` (empty route list initially) and register it in `apps/api/plane/app/urls/__init__.py`; create `apps/api/plane/space/urls/dashboard.py` and register it in the space URL conf (depends on T003)
- [ ] T016 [P] Create shared test fixtures in `apps/api/plane/tests/conftest_dashboards.py` (or the package's existing conftest pattern): workspace with flag on; personas admin, member-A+B, member-A, guest (restricted and view-all), non-member; two projects with issues; helper to build a dashboard with widgets
- [ ] T017 [P] Add the i18n namespace skeleton: create `packages/i18n/src/locales/en/dashboards.json` and the same empty-key file for all 22 locales, and register the namespace in the i18n package (use the `translate` skill when filling locale content)

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Build and view a dashboard (Priority: P1) 🎯 MVP

**Goal**: Members create dashboards, add Number/Bar/Line/Pie/Table widgets on a 12-column grid, apply personal filters, and each viewer sees data scoped to their own project membership.

**Independent Test**: Create a dashboard with a bar widget over two projects; open as member of both, member of one, and a guest; totals differ and the A-only viewer sees no trace of B.

### Tests for User Story 1

> Write these first and confirm they fail before implementing.

- [ ] T018 [P] [US1] Unit tests for `VisibilityScope` (membership intersection, archived projects, restricted guest, hash equality for identical scopes and difference otherwise) in `apps/api/plane/tests/unit/dashboards/test_scope.py`
- [ ] T019 [P] [US1] Unit tests for `compute_widget` (all measures and group-bys, filters, `no_data` on empty scope) and the scoped cache (version bump invalidates; scope A never served to scope B) in `apps/api/plane/tests/unit/dashboards/test_compute_cache.py`
- [ ] T020 [P] [US1] Contract tests for dashboard CRUD, widget CRUD, 24-widget limit (`widget_limit_reached`, 422), `layout_version`/`version` 409 conflicts, guests 403 on create, flag-off 404, and the authorization matrix (including identical 404 body for unauthorized and nonexistent, no project name/ID leakage) in `apps/api/plane/tests/contract/dashboards/test_dashboards_crud.py`
- [ ] T021 [P] [US1] Contract tests for `GET /data/` and `/widgets/<wid>/data/`, `table`, `csv` and `drill` per contracts/dashboards-app-api.md guarantees 1–3, including archived-project and all-projects-hidden edge cases, in `apps/api/plane/tests/contract/dashboards/test_dashboards_data.py`
- [ ] T022 [P] [US1] Web unit tests for the `DashboardStore` (personal filters sent as query params and never PATCHed) in `apps/web/store/dashboards/dashboard.store.test.ts` using the package's existing test runner

### Implementation for User Story 1

- [ ] T023 [P] [US1] Serializers in `apps/api/plane/app/serializers/dashboard.py` for dashboard, widget, and widget result: enforce `data-model.md` `Dashboard.name`, `Dashboard.default_filters`, `DashboardWidget.position`, `DashboardWidget.config` and `DashboardWidget.type` validation; replace unreachable `config.project_ids` with `{restricted: true}` placeholders and preserve them on save (data-model note under DashboardWidget); never emit project names/IDs outside scope
- [ ] T024 [US1] Dashboard views in `apps/api/plane/app/views/dashboard/base.py`: list (viewable only), create (admin/member; caller becomes owner per `data-model.md` `Dashboard.owner`), retrieve, PATCH with `layout_version` optimistic concurrency (`data-model.md` `Dashboard.layout_version`), delete (owner/admin); update `data-model.md` `Dashboard.last_opened_at` throttled to once per 5 min (depends on T012, T023)
- [ ] T025 [US1] Widget views in `apps/api/plane/app/views/dashboard/widget.py`: create (422 `widget_limit_reached` at 24), PATCH/DELETE with `version` check returning 409 with current state; bump `data-model.md` `DashboardWidget.version` on any `config` change; `GET project-options/` returning only the caller's own projects (depends on T023)
- [ ] T026 [US1] Data views in `apps/api/plane/app/views/dashboard/data.py`: batch `GET /data/` and single-widget data (authorize → build scope → cache read), `table` (≤50 rows, allow-listed columns), `csv` (ID, title, state, assignee, due date), and `drill` returning the in-app filter descriptor; all via `compute_widget` with a scope (depends on T011, T023)
- [ ] T027 [US1] Wire routes for T024–T026 in `apps/api/plane/app/urls/dashboard.py` and emit activity entries for created/deleted via T014 (depends on T024, T025, T026)
- [ ] T028 [P] [US1] Frontend service in `packages/services/src/dashboard/` (following the existing `dashboard/` layout) with typed methods for dashboards, widgets, data, table, csv, drill, project-options
- [ ] T029 [US1] `DashboardStore` and widget store in `apps/web/store/dashboards/dashboard.store.ts` (+ `widget.store.ts`) holding dashboards, widgets, and personal unsaved filters; register in the root store (depends on T028)
- [ ] T030 [P] [US1] Web routes under `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/`: list page, `[dashboardId]` page; register in the app route config and make the existing sidebar "Dashboards" entry and empty state lead to creation (FR-045, gated on the flag)
- [ ] T031 [P] [US1] Grid component using `react-grid-layout` (12 columns, drag/resize, ≤24 widgets, `layout_version` conflict handling) in `apps/web/components/dashboards/grid/`
- [ ] T032 [P] [US1] Widget card components (Number, Bar, Line, Pie/Donut, Table) using `@makeplane/propel` chart components (fall back to Recharts only if Propel lacks the type), with states `ok`, `no_data`, `restricted` ("Restricted project"), `error`; and the ⋯ menu (View as table, Download PNG, Download CSV) in `apps/web/components/dashboards/widgets/`
- [ ] T033 [P] [US1] Widget editor in `apps/web/components/dashboards/editor/`: type, project picker (from `project-options`), measure, group-by, widget filters, table columns; Restricted placeholders retained on save
- [ ] T034 [P] [US1] Dashboard filter bar (date, priority, label, assignee) in `apps/web/components/dashboards/filters/`, personal only; drill-in navigation to the work-item list from a bar/slice click
- [ ] T035 [US1] Compose list and detail pages, create-dashboard modal (name, description, logo) in `apps/web/components/dashboards/` and the route pages (depends on T029–T034)
- [ ] T036 [US1] Add `en` strings for all US1 UI under `dashboards.*` in `packages/i18n/src/locales/en/dashboards.json` and matching keys in all other locales (use the `translate` skill)

**Checkpoint**: US1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Share with people and co-edit (Priority: P1)

**Goal**: Owner sets Private/Specific/Workspace access, manages editors/viewers, transfers ownership; presentation mode; access removal takes effect on the next request.

**Independent Test**: Share with a guest, add an editor, remove both; access ends on their next request, including a presentation refresh.

### Tests for User Story 2

- [ ] T037 [P] [US2] Contract tests for access levels, members CRUD (editors must be admin/member; guests may be viewers), removal effective on next request with a warm cache, workspace-guest access, Private dashboard 404 for non-editor non-admin, in `apps/api/plane/tests/contract/dashboards/test_dashboards_sharing.py`
- [ ] T038 [P] [US2] Contract tests for ownership transfer and owner ineligibility (demoted to guest or removed ⇒ `paused_reason=owner_ineligible`, public and digests paused until admin transfers), in `apps/api/plane/tests/contract/dashboards/test_dashboards_ownership.py`
- [ ] T039 [P] [US2] Contract test that an editor lacking a project sees only their own projects in the picker and that existing widgets over other projects are preserved on save, in `apps/api/plane/tests/contract/dashboards/test_dashboards_editor_restricted.py`

### Implementation for User Story 2

- [ ] T040 [US2] Member views in `apps/api/plane/app/views/dashboard/member.py`: `GET/POST /members/`, `DELETE /members/<member_id>/` (owner/admin), validating role eligibility per `data-model.md` `DashboardMember.role` and uniqueness per `data-model.md` `DashboardMember.member`; `POST /transfer-ownership/` (owner/admin, target admin/member per `data-model.md` `Dashboard.owner`) (depends on T012)
- [ ] T041 [US2] Extend PATCH in `apps/api/plane/app/views/dashboard/base.py` so `access` (`data-model.md` `Dashboard.access`) changes are owner/admin only; extend `apps/api/plane/app/permissions/dashboard.py` so `specific`/`private` consult `DashboardMember` on every request
- [ ] T042 [US2] Owner-eligibility handling: a signal/hook on workspace member role change or removal sets `data-model.md` `Dashboard.paused_reason` and invalidates share-state (T010) in `apps/api/plane/utils/dashboards/eligibility.py`, wired in `apps/api/plane/db/signals/` (or the repo's existing signal location); activity entries for sharing changes and transfers via T014
- [ ] T043 [US2] Routes for members and transfer in `apps/api/plane/app/urls/dashboard.py` (depends on T040, T041)
- [ ] T044 [P] [US2] Share modal in `apps/web/components/dashboards/share/` (access level, people picker restricted by role eligibility, editors/viewers list, transfer ownership); service and store methods in `packages/services/src/dashboard/` and `apps/web/store/dashboards/`
- [ ] T045 [P] [US2] Presentation mode route `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/presentation/` with full-screen chrome-free layout, 5-minute refresh via the single-widget data endpoint, and an access-denied state on 404
- [ ] T046 [US2] Add US2 strings (`dashboards.*`) to all locales (use the `translate` skill)

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - External metric widget (Priority: P2)

**Goal**: Single-number widgets from a JSON endpoint, write-only secret, SSRF-safe pinned fetch, last-good value with warning badge.

**Independent Test**: Point a widget at a stub JSON endpoint, test, save, break the endpoint; the last-good value and a badge remain, and viewers see only a generic message.

### Tests for User Story 3

- [ ] T047 [P] [US3] SSRF contract/unit tests (loopback, link-local, metadata, private, redirect to internal, endless redirects, >10 s, >1 MB, DNS rebinding between validation and fetch, Internal source allows `10.x`, metadata/loopback blocked even if listed) in `apps/api/plane/tests/contract/dashboards/test_external_ssrf.py`
- [ ] T048 [P] [US3] Contract tests for secrets: never returned (`has_secret` only), update with absent/null `header_value` keeps the secret, never in logs/activity/errors, duplicate does not copy it for non-owners; JSON-path unit tests (`a.b[0].c`, non-numeric, no match) in `apps/api/plane/tests/contract/dashboards/test_external_secrets.py` and `apps/api/plane/tests/unit/dashboards/test_json_path.py`
- [ ] T049 [P] [US3] Tests for test-connection (editor+ only, throttled, 4 KB excerpt, stored secret used when `header_value` omitted), refresh task selection (due, recently opened, allowed by workspace/instance), failure keeps last good value, and the instance toggle disabling fetches, in `apps/api/plane/tests/contract/dashboards/test_external_refresh.py`

### Implementation for User Story 3

- [ ] T050 [US3] `apps/api/plane/utils/dashboards/external.py`: `fetch_external_metric(widget, *, testing=False)` wrapping `pinned_fetch_following_redirects` (`timeout=10`, `max_redirects=5`) and `read_capped_body(1 MB)`; `allowed_ips` = workspace `data-model.md` `DashboardWorkspaceSettings.internal_sources` minus loopback/link-local/metadata (filtered at parse and at fetch); save-time URL validation for `data-model.md` `DashboardWidget.external_url` (http/https, no localhost); dependency-free JSON path evaluator requiring a finite number; error text scrubbed of header values
- [ ] T051 [US3] Encrypt/decrypt header value with `plane.license.utils.encryption` for `data-model.md` `DashboardWidget.external_secret`; serializer support in `apps/api/plane/app/serializers/dashboard.py` for `external_header_name`, `external_json_path`, `external_unit`, `external_interval_minutes` (`data-model.md` `DashboardWidget.external_interval_minutes`) and `has_secret`; the secret field is never serialized (depends on T050)
- [ ] T052 [US3] Test-connection view in `apps/api/plane/app/views/dashboard/widget.py` (`POST /widgets/test-connection/`, throttled by T013) returning `{status, excerpt_4kb, extracted_value}` (depends on T050, T051)
- [ ] T053 [US3] Refresh tasks in `apps/api/plane/bgtasks/dashboard_external_task.py`: `dashboard_external_scan` (selects `data-model.md` `DashboardWidget.next_fetch_at` due, `Dashboard.last_opened_at` within 24 h, workspace/instance allow) and `dashboard_external_fetch(widget_ids)` in chunks with a per-host concurrency cap; update `last_value`, `last_value_at`, bounded `history` (`data-model.md` `DashboardWidget.history`) and editor-only `last_error`; register the beat entry (every 60 s) in `apps/api/plane/celery.py`
- [ ] T054 [US3] Compute integration: external widgets return `ok` / `error` (last-good plus warning, generic message for viewers, status+excerpt for editors) / `disabled` in `apps/api/plane/utils/dashboards/compute.py` and `data.py`
- [ ] T055 [US3] Workspace settings view in `apps/api/plane/app/views/dashboard/settings.py` (`GET/PATCH /dashboards/settings/`; admin write, member read) validating `internal_sources` per `data-model.md` `DashboardWorkspaceSettings.internal_sources` and `digest_sender_name`; and `GET /dashboards/activity/` (admin); routes in `apps/api/plane/app/urls/dashboard.py`
- [ ] T056 [P] [US3] External widget card (value, unit, sparkline, warning badge, disabled state) and editor section (URL, masked header, JSON path, unit, interval, Test connection result panel) in `apps/web/components/dashboards/widgets/external/` and `editor/`
- [ ] T057 [P] [US3] Workspace admin settings page for Internal sources and sender name in `apps/web/app/(all)/[workspaceSlug]/(settings)/` (follow the existing settings route layout) with components in `apps/web/components/dashboards/settings/`
- [ ] T058 [US3] Add US3 strings to all locales (use the `translate` skill)

**Checkpoint**: US1–US3 work independently.

---

## Phase 6: User Story 4 - Scheduled digests (Priority: P2)

**Goal**: Up to 5 digests per dashboard with member and external recipients, per-recipient content scoping, Send now, unsubscribe.

**Independent Test**: Schedule a digest for one member and one external address, Send now, and compare the two emails (member: PNGs, numbers, CSV; external: aggregate only).

### Tests for User Story 4

- [ ] T059 [P] [US4] Contract tests for digest CRUD limits (`digest_limit_reached`, `external_recipient_limit_reached`), external email validation/lower-casing, editor+ only, send-now throttle and `manual` trigger, in `apps/api/plane/tests/contract/dashboards/test_digests_api.py`
- [ ] T060 [P] [US4] Digest content tests: member email scoped to that member and skipped if access lost; external email has no titles/rows/CSV/contact details, scope = owner ∩ author, assignees anonymized; unsubscribe token scoped to one recipient and digest and idempotent, in `apps/api/plane/tests/contract/dashboards/test_digests_content.py`
- [ ] T061 [P] [US4] Scheduling tests: once per occurrence under concurrent scanners, DST transitions, `next_run_at` recomputed in the digest timezone, in `apps/api/plane/tests/unit/dashboards/test_digest_schedule.py`

### Implementation for User Story 4

- [ ] T062 [P] [US4] `apps/api/plane/utils/dashboards/render.py`: matplotlib (Agg, light mode) PNG per widget type from a `WidgetResult`
- [ ] T063 [P] [US4] `apps/api/plane/utils/dashboards/tokens.py`: `make_unsubscribe_token(digest, recipient)` using `TimestampSigner` salt `dashboards.unsubscribe` (embed token functions added in US5)
- [ ] T064 [P] [US4] Email template `apps/api/templates/emails/dashboards/digest.html` (inline PNGs, inline numbers, per-recipient unsubscribe link, sender name from `DashboardWorkspaceSettings.digest_sender_name` per `data-model.md`)
- [ ] T065 [US4] Digest serializers and views in `apps/api/plane/app/serializers/dashboard.py` and `apps/api/plane/app/views/dashboard/digest.py`: CRUD, enforce `data-model.md` `DashboardDigest.frequency`, `DashboardDigest.days_of_week`, `DashboardDigest.day_of_month`, `DashboardDigest.time_of_day`, `DashboardDigest.timezone`, `DashboardDigest.subject`, recipient rules from `data-model.md` `DashboardDigestRecipient.member` and `DashboardDigestRecipient.email`, max 5 digests and 20 external recipients; compute `next_run_at` via `zoneinfo`; `POST /send-now/` throttled; activity entries (depends on T013, T014)
- [ ] T066 [US4] Tasks in `apps/api/plane/bgtasks/dashboard_digest_task.py`: `dashboard_digest_scan` (claim with `UPDATE … WHERE next_run_at = old`, lock `dash:digest-lock`), `dashboard_digest_send(digest_id, trigger)`, `dashboard_digest_send_recipient(run_id, recipient_id)`; member path uses `VisibilityScope.for_user`, external path uses `for_external_digest` with table row count only and no CSV; skip unsubscribed and no-access recipients; write `DashboardDigestRun` counts only (`data-model.md` `DashboardDigestRun.trigger`); register beat entry every 60 s in `apps/api/plane/celery.py` (depends on T011, T062–T064)
- [ ] T067 [US4] `for_external_digest` in `apps/api/plane/utils/dashboards/scope.py` verified against owner ∩ author memberships (extend T009 if stubbed) and anonymized assignee labels helper shared with public rendering
- [ ] T068 [US4] Unsubscribe endpoint `POST /api/public/dashboards/unsubscribe/` in `apps/api/plane/space/views/dashboard.py` (204, idempotent, signed token, throttled) and route in `apps/api/plane/space/urls/dashboard.py`; unsubscribe page in `apps/space/app/dashboards/unsubscribe/`
- [ ] T069 [P] [US4] Digest management modal (frequency, days, time, timezone, subject, recipients, Send now, list with last-sent) in `apps/web/components/dashboards/digests/` plus service/store methods
- [ ] T070 [US4] Add US4 strings to all locales (use the `translate` skill)

**Checkpoint**: US1–US4 work independently.

---

## Phase 7: User Story 5 - Public page and embeds (Priority: P2)

**Goal**: Unguessable public page and embed codes showing aggregates only; revocation within 1 minute.

**Independent Test**: Enable public access, load page and embed, then turn off / rotate; both stop within 1 minute.

### Tests for User Story 5

- [ ] T071 [P] [US5] Contract tests for the public/embed allow-list serializer: no titles, rows, CSV, owner IDs, emails, `version`, `config`, external URL/header/errors; assignee labels anonymized; project labels only for exposed projects; table row count only, in `apps/api/plane/tests/contract/dashboards/test_public_content.py`
- [ ] T072 [P] [US5] Revocation tests: off, rotate (old anchor and old embeds fail), dashboard delete, workspace/instance disable, owner ineligible, expired embed token (365 d); all return the same 404 body; explicit cache invalidation, and a ≤30 s TTL ceiling; throttle returns 429; embed CSP/`Cache-Control` headers, in `apps/api/plane/tests/contract/dashboards/test_public_revocation.py`

### Implementation for User Story 5

- [ ] T073 [P] [US5] Embed token functions in `apps/api/plane/utils/dashboards/tokens.py`: `make_embed_token(share)` / `verify_embed_token(token)` with `TimestampSigner` salt `dashboards.embed`, 365-day expiry per `data-model.md` `DashboardEmbedToken.expires_at`, payload `{share_id, generation}`
- [ ] T074 [US5] Share state in `apps/api/plane/utils/dashboards/cache.py` and `plane/app/views/dashboard/public_share.py`: enable/disable/rotate state machine over `data-model.md` `DashboardPublicShare.anchor`, `DashboardPublicShare.generation`, `DashboardPublicShare.is_active`, `DashboardPublicShare.exposed_project_ids`; write DB, bump generation where needed, and delete `dash:share:{id}` synchronously on every change; also hook dashboard delete, workspace/instance disable and owner ineligibility (T042) to invalidate (depends on T010, T073)
- [ ] T075 [US5] Views in `apps/api/plane/app/views/dashboard/public_share.py`: `GET /public/` (editor+), `POST /public/` with `enable|disable|rotate` (owner/admin; 403 if workspace or instance disables public), `POST /public/embed-codes/` (editor+; records `DashboardEmbedToken` with `minted_by`); activity entries; routes in `apps/api/plane/app/urls/dashboard.py`
- [ ] T076 [US5] Public allow-list `PublicWidgetSerializer` (separate serializer, not a field-filtered shared one) in `apps/api/plane/space/serializers/dashboard.py` and views in `apps/api/plane/space/views/dashboard.py`: `/p/<anchor>/`, `/p/<anchor>/widgets/<wid>/`, `/e/<token>/`, `/e/<token>/widgets/<wid>/`; verify signature/exp then Redis share state; compute with `VisibilityScope.for_public_share`; public cache keyed `share_id:generation:widget_version` TTL 30 s; single identical 404 for all failures; throttles from T013; `Cache-Control: no-store`; embed route `frame-ancestors *`, page route denies framing (depends on T067, T073, T074)
- [ ] T077 [P] [US5] Space public page `apps/space/app/dashboards/[anchor]/` and embed route variant with a read-only chart renderer that never imports editing components; shows values, sparkline, row count, no menus
- [ ] T078 [P] [US5] Public access panel in the share modal (toggle, copy link, rotate, mint/copy embed code, exposed-projects chooser) in `apps/web/components/dashboards/share/public-access.tsx`; hide when public is disabled by workspace/instance (settings flag from the workspace endpoint)
- [ ] T079 [P] [US5] Workspace `allow_public` toggle in the admin settings page (`apps/web/components/dashboards/settings/`) and instance toggles in the admin app (`apps/admin/`) following its existing configuration page pattern
- [ ] T080 [US5] Add US5 strings to all locales (use the `translate` skill)

**Checkpoint**: US1–US5 work independently.

---

## Phase 8: User Story 6 - Duplicate a dashboard (Priority: P3)

**Goal**: Any viewer duplicates; copy is private, owned by them, scoped to their projects, without secrets, digests, public access or sharing.

**Independent Test**: Duplicate as a viewer who lacks some projects, with an external widget that has a secret.

### Tests for User Story 6

- [ ] T081 [P] [US6] Contract tests: copy is private and owned by the duplicator; layout and saved filters copied; inaccessible projects dropped without names; secret copied only for owner/editor of the source, else "credentials required"; no digests/public share/members copied, in `apps/api/plane/tests/contract/dashboards/test_dashboards_duplicate.py`

### Implementation for User Story 6

- [ ] T082 [US6] `POST /duplicate/` in `apps/api/plane/app/views/dashboard/base.py` (viewer+; widget limit and `data-model.md` `Dashboard.access` forced to `private`; drop `config.project_ids` outside the duplicator's memberships; apply the secret rule from research R7 to `data-model.md` `DashboardWidget.external_secret`); route and activity entry
- [ ] T083 [P] [US6] Duplicate action in the dashboard menu and list, "credentials required" widget state, in `apps/web/components/dashboards/`; service/store method
- [ ] T084 [US6] Add US6 strings to all locales (use the `translate` skill)

**Checkpoint**: All user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T085 [P] Metrics (FR-044): record adoption, load latency, cache hit/miss and external-fetch outcome counters in `apps/api/plane/utils/dashboards/metrics.py` and call from compute, data views and external fetch
- [ ] T086 [P] Workspace activity feed surface for `DashboardActivity` (FR-043) in `apps/web/components/dashboards/activity/` backed by `GET /dashboards/activity/`
- [ ] T087 [P] Full authorization matrix regression across all personas and every endpoint (SC-004, SC-010) in `apps/api/plane/tests/contract/dashboards/test_authorization_matrix.py`
- [ ] T088 [P] Performance spot-check script (12 widgets, 300 concurrent users in one minute; embed p95 <300 ms; ≥90% hit on second pass) in `apps/api/plane/tests/performance/dashboards_load.py` per quickstart.md §5
- [ ] T089 Confirm all 22 locales have identical keys: `pnpm --filter=@plane/i18n sync:check`
- [ ] T090 Run `pnpm check` (format, lint, types) and `pnpm fix` where needed; verify COPYRIGHT headers on every new `.py/.ts/.tsx` file
- [ ] T091 Run the backend suite `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k dashboards` and `makemigrations --check`
- [ ] T092 Execute the quickstart.md manual scenarios A–I and record any deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none; start immediately
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phase 3–8)**: depend on Foundational
  - US1 first (MVP); US2 builds on US1's views and permissions
  - US3, US4, US5 each depend on US1 (compute and data views) and can proceed in parallel after it
  - US6 depends on US1 and uses US3's secret rules
- **Polish (Phase 9)**: after the desired stories

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies
- **US2 (P1)**: after US1's views (T024); independently testable via its own personas
- **US3 (P2)**: after US1; T055 settings view is also used by US4 (sender name) and US5 (`allow_public`)
- **US4 (P2)**: after US1; shares the settings view (T055) for sender name; T067 extends T009
- **US5 (P2)**: after US1 and US2 (T042 owner eligibility); the embed tokens (T073) are independent of US4
- **US6 (P3)**: after US1; secret-copy rule requires US3 fields (T051)

### Within Each Story

- Tests first (must fail), then models/serializers → services → views → routes → web service/store → components → i18n
- `apps/api/plane/app/urls/dashboard.py`, `serializers/dashboard.py`, `compute.py` and `base.py` are shared files: tasks editing them in different stories are sequential, not [P]

### Parallel Opportunities

- Setup: T002–T005 together
- Foundational: T008, T009, T010, T012, T013, T014, T016, T017 once T006 is done where needed
- US1: tests T018–T022 together; web tasks T030–T034 together after T029
- US3/US4/US5 backend work can run in parallel by different developers after US1

## Parallel Example: User Story 1

```text
# Tests together:
T018 test_scope.py · T019 test_compute_cache.py · T020 test_dashboards_crud.py · T021 test_dashboards_data.py · T022 dashboard.store.test.ts

# Web components together (after T029):
T031 grid · T032 widget cards · T033 editor · T034 filter bar
```

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup → Phase 2 Foundational (the `VisibilityScope` and scoped cache are the heart of the feature)
2. Phase 3 US1 → **stop and validate** with quickstart scenarios A, B, C
3. Keep the `dashboards` flag off by default until GA

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (sharing and co-edit, still P1)
2. US3 external metrics → US4 digests → US5 public/embeds (each shippable alone; US5 carries the highest exposure risk, so land its revocation tests first)
3. US6 duplicate, then Polish

### Parallel Team Strategy

After US1: Dev A US2, Dev B US3 + settings, Dev C US4, Dev D US5 (backend `space` app and Space UI), converging on the shared files noted above.

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- Migrations: only via `makemigrations`; commit the regenerated `migrations_lockfile.txt`
- Translations: all 22 locales must have the same keys as `en`
- Never log or serialize header values; never return project names or IDs outside the caller's scope
