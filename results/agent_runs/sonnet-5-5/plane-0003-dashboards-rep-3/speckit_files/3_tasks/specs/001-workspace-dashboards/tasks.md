---

description: "Task list for Workspace Dashboards, Scheduled Digests & Sharing"
---

# Tasks: Workspace Dashboards, Scheduled Digests & Sharing

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R12), data-model.md, contracts/ (app-api.md, public-api.md, digest-email.md), quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for all features, and plan.md/quickstart.md call for pytest `unit`/`contract` tests, vitest tests and automated content scans (SC-004/005/010). Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story (spec.md) so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US7 (user-story phases only)
- Constrained fields are cited as `data-model.md` `Entity.field`; the canonical constraint lives there and is not restated here.

## Path Conventions

- Backend: `apps/api/plane/…` (abbreviated `api/` below = `apps/api/plane/`)
- Web: `apps/web/…`; Space (public): `apps/space/…`; Admin: `apps/admin/…`
- Shared: `packages/types/src/`, `packages/i18n/src/locales/<lang>/`
- Every new `.py`, `.ts`, `.tsx` file MUST start with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).
- Legacy `DeprecatedDashboard*` models/migrations MUST remain untouched (R1).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, scaffolding, configuration

- [ ] T001 Add matplotlib via `cd apps/api && uv add matplotlib==<latest stable>`; commit updated `apps/api/pyproject.toml` and `apps/api/uv.lock`
- [ ] T002 [P] Create backend package skeletons with COPYRIGHT headers: `apps/api/plane/utils/dashboards/__init__.py`, `apps/api/plane/app/views/dashboard/__init__.py`, `apps/api/plane/app/urls/dashboard.py`, `apps/api/plane/space/urls/dashboard.py`
- [ ] T003 [P] Add instance config variables `ENABLE_PUBLIC_DASHBOARDS`, `ENABLE_EXTERNAL_METRIC_WIDGETS` (default "1") and `IS_MULTI_TENANT` (default false) to `apps/api/plane/utils/instance_config_variables/core.py` and expose them in `apps/api/plane/license/` instance endpoints (R3b, R4)
- [ ] T004 [P] Create i18n namespace `dashboards.json` in every locale directory under `packages/i18n/src/locales/<lang>/` (`en` as source with all keys; other locales same keys, use the `translate` skill) and register it in the i18n index (`packages/i18n/src/locales/index` / namespace loader)
- [ ] T005 [P] Add the shared test fixtures for dashboards (workspace with admin, member A in P1+P2, member B in P1, guest G in P1, external email) in `apps/api/plane/tests/conftest_dashboards.py` and hook into `apps/api/plane/tests/conftest.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, permissions, visibility/cache core, flag plumbing used by every story

**⚠️ CRITICAL**: No user-story work can begin until this phase is complete

- [ ] T006 Create `WorkspaceDashboard`, `WorkspaceDashboardMember`, `WorkspaceDashboardSettings`, `WorkspaceDashboardActivity` models in `apps/api/plane/db/models/dashboard.py` (table prefix `workspace_dashboard*`; extend `WorkspaceBaseModel`/`BaseModel`) per `data-model.md` `WorkspaceDashboard.name`, `WorkspaceDashboard.owner`, `WorkspaceDashboard.access`, `WorkspaceDashboard.layout_version`, `WorkspaceDashboard.saved_filters`, `WorkspaceDashboard.is_public`, `WorkspaceDashboard.public_anchor`, `WorkspaceDashboard.share_generation`, `WorkspaceDashboard.last_opened_at`, `WorkspaceDashboardMember.role`, `WorkspaceDashboardSettings.is_enabled`, `WorkspaceDashboardSettings.allow_public`, `WorkspaceDashboardSettings.internal_sources`
- [ ] T007 Create `WorkspaceDashboardWidget` model in `apps/api/plane/db/models/dashboard.py` per `data-model.md` `WorkspaceDashboardWidget.type`, `WorkspaceDashboardWidget.config`, `WorkspaceDashboardWidget.position`, `WorkspaceDashboardWidget.version`, `WorkspaceDashboardWidget.external_url`, `WorkspaceDashboardWidget.external_header_value_enc`, `WorkspaceDashboardWidget.external_header_host`, `WorkspaceDashboardWidget.refresh_interval_min`, `WorkspaceDashboardWidget.last_history`, `WorkspaceDashboardWidget.last_error` (depends on T006)
- [ ] T008 Create `WorkspaceDashboardDigest`, `WorkspaceDashboardDigestRecipient`, `WorkspaceDashboardDigestLog` models in `apps/api/plane/db/models/dashboard.py` per `data-model.md` `WorkspaceDashboardDigest.frequency`, `WorkspaceDashboardDigest.weekdays`, `WorkspaceDashboardDigest.day_of_month`, `WorkspaceDashboardDigest.timezone`, `WorkspaceDashboardDigestRecipient.email`, `WorkspaceDashboardDigestRecipient.unsubscribe_token`, `WorkspaceDashboardDigestLog.trigger`, `WorkspaceDashboardDigestLog.status` including the unique constraints listed there (depends on T006)
- [ ] T009 Export the new models in `apps/api/plane/db/models/__init__.py`, then generate the single additive migration: `cd apps/api && uv run python manage.py makemigrations db -n workspace_dashboards` (expected `0126_*`); commit the rewritten `apps/api/migrations_lockfile.txt` without hand edits (depends on T006–T008)
- [ ] T010 [P] Implement role/permission helpers `can_view`, `can_edit`, `can_manage` and `visible_dashboards(user, workspace)` queryset (404 for non-visible, workspace-flag check → 404 when off) in `apps/api/plane/app/permissions/dashboard.py` (R3, FR-003/004/010)
- [ ] T011 [P] Implement viewer project scope (same rule as workspace Analytics; guests only own projects) and scope hash in `apps/api/plane/utils/dashboards/visibility.py` (R2, FR-014)
- [ ] T012 [P] Implement result-cache and share-state cache helpers (key `dash:res:{widget_id}:{version}:{scope_hash}:{filters_hash}`, `dash:share:{id}` TTL 60 s, `dash:pub:…`, invalidation helpers) in `apps/api/plane/utils/dashboards/cache.py` per the Redis keys in `data-model.md` (Non-persistent: Widget Result) (R2, R5)
- [ ] T013 [P] Implement measure/group-by compute (count, estimate points, cycle progress × state, state group, priority, assignee, label, cycle, module, created/completed date) reusing Analytics querysets and `plane.utils.build_chart`, with `no_data` marker for empty scope, in `apps/api/plane/utils/dashboards/compute.py` (FR-011/012/014)
- [ ] T014 [P] Implement activity recorder (`created`, `deleted`, `access_changed`, `owner_transferred`, `public_on/off`, `link_rotated`, `digest_sent`) and metric emitters named per FR-041 in `apps/api/plane/utils/dashboards/activity.py` using `WorkspaceDashboardActivity` (FR-040/041, R9)
- [ ] T015 [P] Implement instance/workspace settings reader (instance toggles with short cache, `WorkspaceDashboardSettings` get-or-create, `IS_MULTI_TENANT`) in `apps/api/plane/utils/dashboards/settings.py`
- [ ] T016 [P] Extend TypeScript types for the new API in `packages/types/src/dashboard.ts` (dashboard, widget display definition, widget result, digest, share links, settings; legacy types kept intact)
- [ ] T017 [P] Unit tests: visibility scope (member/guest/admin), scope hash stability, cache key differs by scope and by widget version, no_data on empty scope in `apps/api/plane/tests/unit/utils/test_dashboard_visibility_cache.py`
- [ ] T018 [P] Unit tests for permission helpers and `visible_dashboards` (private/specific/workspace, admin-not-on-dashboard, flag off → 404) in `apps/api/plane/tests/unit/permissions/test_dashboard_permissions.py`

**Checkpoint**: Foundation ready – user stories can begin

---

## Phase 3: User Story 1 – Build and view a dashboard (Priority: P1) 🎯 MVP

**Goal**: Members create dashboards, add Number/Bar/Line/Pie/Donut/Table widgets on a 12-col grid, and every viewer sees data computed only over their own projects, with personal filters, drill-in, per-widget menu, presentation mode.

**Independent Test**: Bar chart over P1+P2; open as A (both) and B (P1 only) → totals differ, B's payload has no P2 data; repeated opens by different scopes never share cached figures.

### Tests for User Story 1 ⚠️ (write first, must fail)

- [ ] T019 [P] [US1] Contract tests for create/list/get/patch/delete/layout/widgets CRUD, 24-widget limit (`widget_limit_reached`), version conflict (409 `conflict`) per `contracts/app-api.md` in `apps/api/plane/tests/contract/app/test_dashboard_crud.py`
- [ ] T020 [P] [US1] Contract tests for `GET /data/`: per-viewer narrowing, guest narrowing, two scopes never cross-served, filter params not persisted, widget edit invalidates cache, `no_data` for empty scope, archived project handled in `apps/api/plane/tests/contract/app/test_dashboard_data.py`
- [ ] T021 [P] [US1] Contract tests for CSV: limited to accessible projects, formula neutralisation (`=`,`+`,`-`,`@`, tab, CR), sign-in required, 10k cap in `apps/api/plane/tests/contract/app/test_dashboard_csv.py`
- [ ] T022 [P] [US1] Unit tests for config validation per widget type (`data-model.md` `WorkspaceDashboardWidget.config`, `WorkspaceDashboardWidget.position`, project ids within workspace) and hidden-project placeholder preservation (R12) in `apps/api/plane/tests/unit/serializers/test_dashboard_widget_serializer.py`
- [ ] T023 [P] [US1] Vitest tests for dashboard store (viewer filters local only, widget limit, conflict handling) in `apps/web/core/store/dashboard.store.test.ts`

### Implementation for User Story 1

- [ ] T024 [P] [US1] Implement role-aware serializers (dashboard list/detail, widget display definition, widget create/update validating `data-model.md` `WorkspaceDashboardWidget.config`, `WorkspaceDashboardWidget.position`, restricted-project placeholders) in `apps/api/plane/app/serializers/dashboard.py`
- [ ] T025 [P] [US1] Implement CSV export with formula neutralisation in `apps/api/plane/utils/dashboards/csv.py` (R7)
- [ ] T026 [US1] Implement dashboard list/create/retrieve/update(name, description, icon, saved_filters, layout)/delete viewsets, with `last_opened_at` debounce (1/min), 404 on non-visible, editors blocked from `access`/`owner`/`is_public`, in `apps/api/plane/app/views/dashboard/dashboard.py` (FR-001/004/010; depends on T010, T024)
- [ ] T027 [US1] Implement widget create/patch/delete with 24-widget cap enforced under row lock (`data-model.md` `WorkspaceDashboard` Constraints), `version` bump + `layout_version` bump + cache invalidation, 409 on stale version, plus bulk `PATCH /layout/` for changed widgets in `apps/api/plane/app/views/dashboard/widgets.py` (FR-006, R11; depends on T026)
- [ ] T028 [US1] Implement `GET /{id}/project-options/` (caller's own projects only) in `apps/api/plane/app/views/dashboard/widgets.py` (FR-013)
- [ ] T029 [US1] Implement `GET /{id}/data/` (viewer scope, filters date/priority/label/assignee not persisted, cache read/write via `cache.py`, per-request membership recheck) in `apps/api/plane/app/views/dashboard/data.py` (FR-007/009/014/015; depends on T011–T013)
- [ ] T030 [US1] Implement `GET /{id}/widgets/{wid}/csv/` in `apps/api/plane/app/views/dashboard/export.py` (FR-016; depends on T025)
- [ ] T031 [US1] Register routes in `apps/api/plane/app/urls/dashboard.py` and include in `apps/api/plane/app/urls/__init__.py`; add `GET /dashboard-settings/features/` view in `apps/api/plane/app/views/dashboard/settings.py` returning `{enabled, public_allowed, external_enabled}`
- [ ] T032 [P] [US1] Web service class `apps/web/core/services/dashboard.service.ts` covering dashboards, widgets, data, csv, features endpoints
- [ ] T033 [US1] MobX store `apps/web/core/store/dashboard.store.ts` (dashboards, widgets, per-viewer filters kept as local/URL state only, conflict handling) and register it in the root store (depends on T032)
- [ ] T034 [P] [US1] Dashboard list page and create modal in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` and `apps/web/core/components/dashboards/list/`
- [ ] T035 [P] [US1] 12-column grid with drag/resize (use an existing layout library if one is present in `apps/web`, otherwise CSS grid + pointer drag per R10) in `apps/web/core/components/dashboards/grid/`
- [ ] T036 [P] [US1] Widget renderers (Number, Bar, Line, Pie/Donut, Table, "No data" and restricted-project states) reusing Analytics chart components in `apps/web/core/components/dashboards/widgets/`
- [ ] T037 [US1] Widget editor (type, project picker from `project-options`, measure, group-by, filters, table columns, restricted-project placeholders keep/remove) in `apps/web/core/components/dashboards/widget-editor/`
- [ ] T038 [US1] Dashboard detail page with viewer filter bar (date, priority, label, assignee), drill-in from bar/slice to the filtered work-item list, and widget ⋯ menu (View as table, Download PNG, Download CSV) in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx` and `apps/web/core/components/dashboards/detail/` (FR-016/017)
- [ ] T039 [US1] Presentation mode (Fullscreen API, hidden chrome, 5-minute refetch) in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/present/page.tsx` (FR-008)
- [ ] T040 [US1] Sidebar "Dashboards" item reusing the existing translation key, hidden when the workspace flag is off, in the workspace sidebar under `apps/web/core/components/workspace/sidebar/` (FR-042, FR-039)
- [ ] T041 [US1] Fill `en` strings (and mirrored keys in all locales) for list/grid/widget editor/presentation in `packages/i18n/src/locales/*/dashboards.json`

**Checkpoint**: US1 fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 – Share with the right people and co-edit (Priority: P1)

**Goal**: Private / Specific / Workspace access, editors, owner transfer, admin override, immediate permission revocation.

**Independent Test**: Share with guest G only; second guest cannot see it; B as editor can add widgets but `PATCH /sharing/` → 403.

### Tests for User Story 2 ⚠️

- [ ] T042 [P] [US2] Contract tests: list never reveals non-visible dashboards (name/existence), private/specific/workspace matrix, guest with workspace access gets narrowed data, editor refused on sharing/transfer/public/delete, admin-not-on-dashboard cannot read content but can transfer/share/delete, removed member refused on data/export/presentation refresh in `apps/api/plane/tests/contract/app/test_dashboard_sharing.py`
- [ ] T043 [P] [US2] Contract tests: widget editor project picker returns only the editor's projects; payloads never name inaccessible projects; hidden projects preserved on editor save in `apps/api/plane/tests/contract/app/test_dashboard_project_privacy.py`
- [ ] T044 [P] [US2] Vitest tests for share panel role handling in `apps/web/core/components/dashboards/share/share-panel.test.tsx`

### Implementation for User Story 2

- [ ] T045 [US2] Implement `PATCH /{id}/sharing/` (access per `data-model.md` `WorkspaceDashboard.access`; viewers[]/editors[] per `data-model.md` `WorkspaceDashboardMember.role`; editors must be admin/member, viewers may be guests) and `POST /{id}/transfer-ownership/` (new owner admin/member per `data-model.md` `WorkspaceDashboard.owner`) in `apps/api/plane/app/views/dashboard/sharing.py`, recording activity (FR-002/003/004/005/040)
- [ ] T046 [US2] Add member sync hooks: on workspace member removal/deactivation or role demotion, drop dashboard memberships, suspend dashboards' public access and pause digests for that owner (signal/handler in `apps/api/plane/db/models/dashboard.py` or `apps/api/plane/utils/dashboards/lifecycle.py`) (FR-009, Edge cases)
- [ ] T047 [US2] Register sharing routes in `apps/api/plane/app/urls/dashboard.py`
- [ ] T048 [P] [US2] Share panel (access level, specific people, editors, transfer owner; hidden for non-manage roles) in `apps/web/core/components/dashboards/share/`
- [ ] T049 [US2] Wire share panel and role-aware UI (editor vs viewer vs admin-only manage actions) into the detail page `apps/web/core/components/dashboards/detail/` and store methods in `apps/web/core/store/dashboard.store.ts`
- [ ] T050 [P] [US2] Add share/role strings to `packages/i18n/src/locales/*/dashboards.json`

**Checkpoint**: US1 + US2 independently functional

---

## Phase 5: User Story 3 – External metric widget (Priority: P2)

**Goal**: Single-number external JSON widget with SSRF-safe fetch, write-only secret, last-good value with stale badge.

**Independent Test**: Public JSON endpoint renders value; `169.254.169.254`, localhost and redirect-to-private are refused; reopening shows header only as "set"; host change drops stored secret.

### Tests for User Story 3 ⚠️

- [ ] T051 [P] [US3] Unit tests for SSRF (loopback, link-local/metadata, private, redirect-to-private per hop, DNS rebind via pinning, >5 hops, internal-source allow-list honoured only when not multi-tenant, metadata never allow-listed), 10 s timeout, 1 MB cap in `apps/api/plane/tests/unit/utils/test_dashboard_external_fetch.py`
- [ ] T052 [P] [US3] Unit tests for secrets: encryption round-trip, host binding (`data-model.md` `WorkspaceDashboardWidget.external_header_host`), redaction from excerpts/logs/errors in `apps/api/plane/tests/unit/utils/test_dashboard_secrets.py`
- [ ] T053 [P] [US3] Contract tests: no non-editor response contains URL/header name/path; no response contains header value; test-connection editor-only, ≤ 4096 B redacted excerpt; header omit/null semantics; `external_disabled`, `url_blocked` codes; last-good value + generic stale for viewers; JSON path non-number keeps last value in `apps/api/plane/tests/contract/app/test_dashboard_external.py`

### Implementation for User Story 3

- [ ] T054 [P] [US3] Implement header secret encrypt/decrypt, host binding and redaction helpers in `apps/api/plane/utils/dashboards/secrets.py` (R4; FR-020/021)
- [ ] T055 [US3] Implement external fetch via `plane.utils.url_security.pinned_fetch_following_redirects` (GET, `max_redirects=5`, timeout 10 s, `read_capped_body` 1 MB), JSON-path extraction, allow-list filtering of internal sources (drop link-local/metadata, ignore when `IS_MULTI_TENANT`) in `apps/api/plane/utils/dashboards/external.py` (R4; FR-022–024; depends on T054)
- [ ] T056 [US3] Extend widget serializer for external fields: save-time URL validation reusing webhook validators + `validate_url` per `data-model.md` `WorkspaceDashboardWidget.external_url`, allowed intervals per `data-model.md` `WorkspaceDashboardWidget.refresh_interval_min`, write-only `header_value`, `header_secret_set`, host change clears `external_header_value_enc`, redacted display definition for non-editors, instance toggle check in `apps/api/plane/app/serializers/dashboard.py` (FR-018/020/021/026; depends on T054)
- [ ] T057 [US3] Implement `POST /{id}/widgets/test-connection/` (editor-only, synchronous, stored secret only when host matches) in `apps/api/plane/app/views/dashboard/widgets.py` and register route (FR-019)
- [ ] T058 [US3] Implement external refresh Celery task (per-minute beat finds widgets due by `refresh_interval_min`; stores `last_value`, `last_history` ≤ 48 points, `last_error` with ≤ 1 KB redacted excerpt per `data-model.md` `WorkspaceDashboardWidget.last_history`, `WorkspaceDashboardWidget.last_error`; records fetch success/latency metric) in `apps/api/plane/bgtasks/dashboard_refresh_task.py` and add beat entry in `apps/api/plane/celery.py`
- [ ] T059 [P] [US3] External widget editor form (URL, header name/value write-only with "set" state + replace/clear, JSON path, unit, interval 5/15/60, Test connection result panel) in `apps/web/core/components/dashboards/widget-editor/external-form.tsx`
- [ ] T060 [P] [US3] External widget renderer (value, optional sparkline, warning badge, generic message for viewers, status/excerpt for editors, disabled state) in `apps/web/core/components/dashboards/widgets/external-widget.tsx`
- [ ] T061 [P] [US3] Add external-metric strings to `packages/i18n/src/locales/*/dashboards.json`

**Checkpoint**: US3 independently functional

---

## Phase 6: User Story 4 – Scheduled email digests (Priority: P2)

**Goal**: Up to 5 digests per dashboard, per-recipient visibility, external aggregates only, PNG + CSV, unsubscribe, Send now.

**Independent Test**: Weekly digest to member B + external address; Send now → B's CSV narrowed, external email has no titles/CSV; unsubscribe works; 6th digest / 21st external refused.

### Tests for User Story 4 ⚠️

- [ ] T062 [P] [US4] Unit tests for schedule computation (daily/weekly/monthly, IANA timezone, DST wall-clock, monthly day 31 clamp per `data-model.md` `WorkspaceDashboardDigest.day_of_month`), idempotent dispatch via `WorkspaceDashboardDigestLog` unique constraint in `apps/api/plane/tests/unit/bgtasks/test_dashboard_digest_schedule.py`
- [ ] T063 [P] [US4] Contract tests: 5-digest limit (`digest_limit_reached`), 20-external limit (`external_recipient_limit`), de-duplication across members/externals, send-now rate-limit 429 and manual log, unsubscribe idempotent and scoped to that digest+address in `apps/api/plane/tests/contract/app/test_dashboard_digests.py`
- [ ] T064 [P] [US4] Content-scan tests (SC-004/SC-005): rendered member email narrowed to the recipient's projects incl. CSV; rendered external email contains no titles, comments, emails/avatars, external URL/header, no CSV, Table shows count only, scoped to digest author; removed/inactive/unsubscribed recipients get nothing in `apps/api/plane/tests/unit/bgtasks/test_dashboard_digest_content.py`
- [ ] T065 [P] [US4] Unit tests for PNG rendering (non-empty PNG for each widget type, Agg backend, no-data chart) in `apps/api/plane/tests/unit/utils/test_dashboard_render.py`

### Implementation for User Story 4

- [ ] T066 [P] [US4] Implement matplotlib (Agg, light theme) PNG rendering for Number/Bar/Line/Pie/Donut/Table in `apps/api/plane/utils/dashboards/render.py` (R6)
- [ ] T067 [P] [US4] Implement payload sanitizers for external/public content classes (whitelist: type, title, layout, aggregates, labels, unit, stale; Tables → row count; assignee display name only) in `apps/api/plane/utils/dashboards/redaction.py` (FR-029/034)
- [ ] T068 [P] [US4] Digest email template with inline CID PNGs, inline numbers, unsubscribe link in `apps/api/plane/templates/emails/dashboards/digest.html` per `contracts/digest-email.md`
- [ ] T069 [US4] Digest serializers and viewsets: list/create/patch/delete enforcing 5 digests and ≤ 20 externals per `data-model.md` `WorkspaceDashboardDigest.frequency`, `WorkspaceDashboardDigest.weekdays`, `WorkspaceDashboardDigest.day_of_month`, `WorkspaceDashboardDigest.timezone`, `WorkspaceDashboardDigestRecipient.email`, lower-casing and de-duplication, `unsubscribe_token` generation, in `apps/api/plane/app/views/dashboard/digests.py` and `apps/api/plane/app/serializers/dashboard.py` (FR-027)
- [ ] T070 [US4] Implement `dispatch_due_digests` (beat every minute; due-time calc with `zoneinfo`, monthly clamp, skip paused) and `send_digest_to_recipient` (member scope vs external author scope, PNG + CSV for members only, sender name from `WorkspaceDashboardSettings.digest_sender_name`, `WorkspaceDashboardDigestLog` idempotency, activity record with trigger and recipient count) in `apps/api/plane/bgtasks/dashboard_digest_task.py` and register the beat entry in `apps/api/plane/celery.py` (FR-028–032, R6; depends on T066–T068)
- [ ] T071 [US4] Implement `POST /{id}/digests/{did}/send-now/` (DRF throttle 3/min per dashboard-user + Redis lock; trigger=manual) in `apps/api/plane/app/views/dashboard/digests.py` and register routes in `apps/api/plane/app/urls/dashboard.py` (FR-030)
- [ ] T072 [US4] Anonymous unsubscribe endpoint `GET/POST /api/public/dashboards/digests/unsubscribe/{token}/` in `apps/api/plane/space/views/dashboard.py` and route in `apps/api/plane/space/urls/dashboard.py`, plus minimal confirmation page in `apps/space/app/dashboards/unsubscribe/[token]/page.tsx` (FR-031)
- [ ] T073 [P] [US4] Digest management UI (list, schedule form with frequency/weekdays/day/time/timezone/subject, member picker, external emails with limits, Send now) in `apps/web/core/components/dashboards/digests/` and service methods in `apps/web/core/services/dashboard.service.ts`
- [ ] T074 [P] [US4] Add digest strings to `packages/i18n/src/locales/*/dashboards.json`

**Checkpoint**: US4 independently functional

---

## Phase 7: User Story 5 – Public page and embeds (Priority: P2)

**Goal**: Owner/admin-controlled public page + embed, aggregate-only, revocable within 1 minute, cache-only per visit.

**Independent Test**: Enable public, load page/embed anonymously, disable or rotate → both 404 within 60 s; old embeds die on rotation; warm embed hits zero DB queries.

### Tests for User Story 5 ⚠️

- [ ] T075 [P] [US5] Unit tests for embed tokens (signature, `exp` ≤ 365 d, generation binding, tamper rejection) in `apps/api/plane/tests/unit/utils/test_dashboard_public_tokens.py`
- [ ] T076 [P] [US5] Contract tests: enable requires `confirm_projects` equal to preview; editor cannot enable/disable/rotate; links only while public on; disable/rotate/delete/owner-removal/workspace `allow_public` off/instance toggle off → uniform 404 within share-state TTL for page and earlier embeds; headers (`Cache-Control`, `X-Robots-Tag`, framing) in `apps/api/plane/tests/contract/space/test_dashboard_public.py`
- [ ] T077 [P] [US5] Content-scan test (SC-005): public/embed payloads contain no titles/rows/comments/emails/avatars/external URL/header/path/CSV links/filters/drill-in URLs, Tables only `row_count` in `apps/api/plane/tests/contract/space/test_dashboard_public_content.py`
- [ ] T078 [P] [US5] Performance-guard test: warm embed request with `django_assert_num_queries(0)`; cold miss performs one DB read then caches in `apps/api/plane/tests/contract/space/test_dashboard_embed_queries.py` (FR-038)

### Implementation for User Story 5

- [ ] T079 [P] [US5] Implement signed embed tokens (PyJWT, dedicated-salt key from `SECRET_KEY`, payload `{did, gen, exp}`) in `apps/api/plane/utils/dashboards/public_tokens.py` (R5)
- [ ] T080 [US5] Implement public state machine endpoints: `GET /public/preview/`, `POST /public/enable/` (validate `confirm_projects`, set `data-model.md` `WorkspaceDashboard.public_anchor`, bump `WorkspaceDashboard.share_generation`, set `public_enabled_by/at`), `POST /public/disable/`, `POST /public/rotate/`, `GET /public/links/` (editors, only while on) in `apps/api/plane/app/views/dashboard/public.py`; each transition writes share-state cache immediately and records activity (FR-033/036/037; depends on T012, T079)
- [ ] T081 [US5] Implement auto-off hooks (dashboard delete, owner removed/deactivated, workspace `allow_public` false, instance `ENABLE_PUBLIC_DASHBOARDS` off) that flip share-state cache immediately in `apps/api/plane/utils/dashboards/lifecycle.py` and from the sharing/settings/delete views (FR-037)
- [ ] T082 [US5] Implement anonymous public page + embed views (verify anchor/token → Redis share state → cached payload built under owner scope through `redaction.py`; uniform 404; per-IP throttle; GET only; response headers per `contracts/public-api.md`) in `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/dashboard.py` (FR-034/035/038; depends on T067, T079)
- [ ] T083 [US5] Extend `refresh_active_dashboards` (beat every 10 min; dashboards with `last_opened_at` in the last 7 days; batch fan-out via Celery group; recompute public payload under owner scope and recently seen viewer scopes from `dash:scopes:{id}`; emit refresher-duration metric) in `apps/api/plane/bgtasks/dashboard_refresh_task.py` and register in `apps/api/plane/celery.py` (FR-043, R8)
- [ ] T084 [P] [US5] Public enable confirmation dialog (project list), public toggle, rotate, copy link/embed code in `apps/web/core/components/dashboards/share/public-access.tsx`
- [ ] T085 [P] [US5] Read-only public renderer (page route denies framing; embed route allows) with charts/totals only, no CSV/drill/filter/edit controls, in `apps/space/app/dashboards/[anchor]/page.tsx`, `apps/space/app/embed/dashboards/[token]/page.tsx` and `apps/space/core/services/dashboard.service.ts`
- [ ] T086 [P] [US5] Add public-sharing strings to `packages/i18n/src/locales/*/dashboards.json` (and space strings if space uses its own namespace)

**Checkpoint**: US5 independently functional

---

## Phase 8: User Story 6 – Duplicate a dashboard (Priority: P3)

**Goal**: Viewers/editors duplicate into a private copy without leaking restricted data or secrets.

**Independent Test**: As viewer B duplicate; copy is owned by B, Private, no editors/digests, public off; only B's projects kept; external widgets are unconfigured placeholders; guests not offered Duplicate.

### Tests for User Story 6 ⚠️

- [ ] T087 [P] [US6] Contract tests: owner/editor copy keeps external settings except secret value; plain viewer copy keeps only viewer's projects and strips external URL/header; guest → 403; copy is private with no editors/digests and public off; widget cap respected in `apps/api/plane/tests/contract/app/test_dashboard_duplicate.py`

### Implementation for User Story 6

- [ ] T088 [US6] Implement `POST /{id}/duplicate/` in `apps/api/plane/app/views/dashboard/duplicate.py` per `contracts/app-api.md`, register route in `apps/api/plane/app/urls/dashboard.py`, record activity (FR-001; US6 scenarios 1–4)
- [ ] T089 [P] [US6] Duplicate action in dashboard menu (hidden for guests) and store/service call in `apps/web/core/components/dashboards/detail/`, `apps/web/core/store/dashboard.store.ts`, `apps/web/core/services/dashboard.service.ts`
- [ ] T090 [P] [US6] Add duplicate strings to `packages/i18n/src/locales/*/dashboards.json`

**Checkpoint**: US6 independently functional

---

## Phase 9: User Story 7 – Administer availability (Priority: P3)

**Goal**: Instance toggles, workspace settings (internal sources, sender name, allow public), workspace flag.

**Independent Test**: Toggle external metrics off → widgets can't be added/fetched and show disabled; workspace allow_public off → public pages go dark; multi-tenant ignores internal sources; flag off → no sidebar item/access.

### Tests for User Story 7 ⚠️

- [ ] T091 [P] [US7] Contract tests: `GET/PATCH /dashboard-settings/` admin-only; `internal_sources` rejected/ignored per `data-model.md` `WorkspaceDashboardSettings.internal_sources` (link-local/metadata entries rejected, ignored on multi-tenant); `allow_public` false darkens public pages; instance toggles disable external widgets/public; flag off → all endpoints 404 in `apps/api/plane/tests/contract/app/test_dashboard_settings.py`

### Implementation for User Story 7

- [ ] T092 [US7] Implement `GET/PATCH /api/workspaces/{slug}/dashboard-settings/` (admin; `allow_public`, `digest_sender_name`, `internal_sources` validation) in `apps/api/plane/app/views/dashboard/settings.py` and register route (FR-039)
- [ ] T093 [US7] Enforce toggles in the data path: external widget create/fetch/render honours `ENABLE_EXTERNAL_METRIC_WIDGETS` (disabled state), public views/enable honour `ENABLE_PUBLIC_DASHBOARDS` and workspace `allow_public` (`public_disabled`) in `apps/api/plane/app/views/dashboard/widgets.py`, `apps/api/plane/utils/dashboards/external.py`, `apps/api/plane/app/views/dashboard/public.py`
- [ ] T094 [P] [US7] Instance admin toggles for public dashboards and external metric widgets in `apps/admin/` instance settings (e.g. `apps/admin/app/(all)/(dashboard)/general/` or the existing config form) using the new instance config keys
- [ ] T095 [P] [US7] Workspace dashboard settings page (internal sources — hidden on multi-tenant —, digest sender name, allow public toggle) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/dashboards/page.tsx` and `apps/web/core/components/dashboards/settings/`
- [ ] T096 [P] [US7] Add admin/settings strings to `packages/i18n/src/locales/*/dashboards.json` and admin locale namespace if applicable

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T097 [P] Aggregate invariant test across app API: no response to a non-editor contains external URL/header/path, none contains a header value, none names an inaccessible project (SC-004/SC-005) in `apps/api/plane/tests/contract/app/test_dashboard_invariants.py`
- [ ] T098 [P] SSRF end-to-end test through test-connection and refresher (direct, redirect, changed DNS) asserting 100% blocked (SC-010) in `apps/api/plane/tests/contract/app/test_dashboard_ssrf_e2e.py`
- [ ] T099 [P] Load/perf scripts for `GET …/data/` (300 concurrent, 12 widgets), embed endpoint, and 20,000-dashboard refresh cycle in `apps/api/plane/tests/perf/dashboards/` (SC-002/003/007/009)
- [ ] T100 [P] Web vitest tests for widget renderers and presentation refresh interval in `apps/web/core/components/dashboards/widgets/widgets.test.tsx`
- [ ] T101 [P] Space vitest tests ensuring public renderer shows no CSV/drill/filter controls in `apps/space/core/components/dashboards/public-renderer.test.tsx`
- [ ] T102 Verify all locales have identical key sets: `pnpm --filter=@plane/i18n sync:check`
- [ ] T103 Verify COPYRIGHT headers on all new `.py/.ts/.tsx` files and run `pnpm fix` then `pnpm check` (format, lint, types)
- [ ] T104 Run `cd apps/api && uv run ruff check . && uv run ruff format --check .`; verify migration lockfile matches the graph (`migration-check.yml` rules)
- [ ] T105 Run automated checks from `quickstart.md` (`pytest -m unit -k dashboard`, `pytest -m contract -k dashboard`, `pnpm turbo run test --filter=web --filter=space`) and walk through the manual scenarios 1–7

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; BLOCKS all stories (T006→T007/T008→T009 are sequential; T010–T018 parallel after models exist where they import them)
- **US1 (P1)**: after Phase 2
- **US2 (P1)**: after Phase 2; builds on US1's views/UI (T045+ extend T026 area) but testable independently with API fixtures
- **US3 (P2)**: after Phase 2; needs widget views from US1 (T027, T057 share `widgets.py`)
- **US4 (P2)**: after Phase 2; needs compute/visibility; T067 redaction is shared with US5
- **US5 (P2)**: after Phase 2; T082 depends on T067 (US4) – implement T067 first or move it earlier when US5 precedes US4
- **US6 (P3)**: after US1 (and US3 for external placeholders)
- **US7 (P3)**: after Phase 2; T093 touches US3/US5 code
- **Polish**: after desired stories complete

### Within Each Story

Tests first (must fail) → serializers/utils → views → URLs → web service/store → components → i18n.

### Same-file sequencing notes

`apps/api/plane/app/views/dashboard/widgets.py` (T027, T028, T057, T093), `apps/api/plane/app/serializers/dashboard.py` (T024, T056, T069), `apps/api/plane/app/urls/dashboard.py` (T031, T047, T071, T088), `apps/api/plane/bgtasks/dashboard_refresh_task.py` (T058, T083), `apps/api/plane/celery.py` (T058, T070, T083) and every `dashboards.json` task must not run in parallel with each other.

---

## Parallel Examples

**Foundational**: T010, T011, T012, T013, T014, T015, T016 together once T009 is done.

**US1 tests**: T019, T020, T021, T022, T023 together. **US1 UI**: T034, T035, T036 together after T033.

**US3**: T051, T052, T053 together; then T059, T060, T061 together.

**US4**: T062–T065 together; T066, T067, T068 together.

**US5**: T075–T078 together; T084, T085, T086 together after T082.

---

## Implementation Strategy

### MVP First (US1 only)

1. Phase 1 → Phase 2 → Phase 3 (US1)
2. **STOP and VALIDATE**: quickstart scenario 1 (visibility); pytest `-k dashboard` for US1 tests
3. Keep the workspace flag off by default (`WorkspaceDashboardSettings.is_enabled=False`) until ready

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (sharing; ship together with US1 for team adoption, both P1)
2. US3 external metrics, US4 digests, US5 public/embeds (each independent; US5 and US4 share `redaction.py`)
3. US6 duplicate, US7 administration, then Polish

### Parallel Team Strategy

After Phase 2: Dev A US1→US2 (web + sharing), Dev B US3 + US7 backend, Dev C US4 digests, Dev D US5 public/space. Resolve the shared-file ordering in "Same-file sequencing notes" by merging frequently.

---

## Notes

- Constrained-field citations use `data-model.md` `Entity.field`; implement those constraints exactly as defined there.
- Tests are required to fail first; commit after each task or logical group.
- Never edit `migrations_lockfile.txt` by hand.
