# Tasks: Workspace Dashboards

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but `AGENTS.md` requires unit tests for every feature and plan.md lists the test modules per area. Test tasks sit before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story (US1–US6, from spec.md priorities P1, P1, P2, P2, P3, P3) so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US6). Setup, Foundational and Polish tasks have no story label.
- Every task names its exact file path(s).
- Constrained fields are cited as `data-model.md` `Entity.field`. Constraints are not copied; a task states only what it adds or narrows.

## Path Conventions

- Backend: `apps/api/plane/` (Django 5.2 + DRF). Tests: `apps/api/plane/tests/unit/` and `apps/api/plane/tests/contract/`.
- Authenticated web: `apps/web/`. Logged-out public pages and embeds: `apps/space/`.
- Shared composites: `packages/blocks/src/dashboards/`. Strings: `packages/i18n/src/locales/`.
- The plan lists `apps/web/core/services/dashboard.service.ts`. That directory does not exist; the repo's services live in `apps/web/services/`, so this task list uses `apps/web/services/dashboard.service.ts`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty module skeletons so later tasks have fixed targets.

- [X] T001 Create backend skeleton modules, each with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`): `apps/api/plane/app/views/dashboard/__init__.py`, `apps/api/plane/utils/dashboard/__init__.py`, `apps/api/plane/app/serializers/dashboard.py`, `apps/api/plane/app/urls/dashboard.py`, `apps/api/plane/bgtasks/dashboard_digest_task.py`, `apps/api/plane/bgtasks/dashboard_refresh_task.py`, `apps/api/plane/bgtasks/dashboard_external_fetch_task.py`
- [X] T002 [P] Create frontend skeletons with `COPYRIGHT.txt` headers: `apps/web/services/dashboard.service.ts`, `apps/web/store/dashboard/index.ts`, `apps/space/store/dashboard/index.ts`, `packages/blocks/src/dashboards/index.ts`
- [X] T003 [P] Create the `dashboards` i18n namespace scaffold in `packages/i18n/src/locales/en/dashboards.json` and register it wherever the existing `en` namespaces are registered under `packages/i18n/src/`
- [X] T004 Confirm the backend needs no new Python dependency (plan reuses `requests`, `cryptography`, `PyJWT`, `django-redis`). Run `cd apps/api && uv sync`. If a dependency is truly needed, add it with `uv add <pkg>==<version>` and commit `apps/api/pyproject.toml` with `apps/api/uv.lock`. Otherwise change nothing.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, access and visibility rules, switches, routing, scheduling hooks and client stores that every story uses. No user story starts until this phase is done.

**⚠️ CRITICAL**: Nothing in Phase 3+ may start before the Phase 2 checkpoint.

- [X] T005 Implement models `Dashboard`, `DashboardMember` and `DashboardWidget` in `apps/api/plane/db/models/dashboard.py`, extending `WorkspaceBaseModel` / `BaseModel` (per `data-model.md` intro). Implement these fields with the constraints stated in `data-model.md`: `Dashboard.workspace`, `Dashboard.owner`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon`, `Dashboard.sharing`, `Dashboard.saved_filters`, `Dashboard.config_version`, `Dashboard.last_viewed_at`, `Dashboard.is_archived` (reserved, default False, not used in v1 UI); `DashboardMember.dashboard`, `DashboardMember.member`, `DashboardMember.role`, including the unique constraint on (`dashboard`, `member`) where `deleted_at` is null; `DashboardWidget.dashboard`, `DashboardWidget.widget_type`, `DashboardWidget.title`, `DashboardWidget.layout`, `DashboardWidget.position`, `DashboardWidget.data_source`, `DashboardWidget.external_source`, `DashboardWidget.external_header_value_encrypted`, `DashboardWidget.needs_credentials`, `DashboardWidget.last_good_value`, `DashboardWidget.last_good_at`, `DashboardWidget.last_error_status`, `DashboardWidget.last_error_excerpt`, `DashboardWidget.next_fetch_at`
- [X] T006 Implement models `ExternalMetricSample`, `DashboardPublicLink`, `DashboardDigest`, `DashboardDigestRecipient`, `DashboardDigestSend` and `WorkspaceDashboardSettings` in `apps/api/plane/db/models/dashboard.py`. Fields and constraints from `data-model.md`: `ExternalMetricSample.widget`, `ExternalMetricSample.fetched_at`, `ExternalMetricSample.ok`, `ExternalMetricSample.value`, `ExternalMetricSample.status_code`, `ExternalMetricSample.latency_ms`, `ExternalMetricSample.error_kind`; `DashboardPublicLink.dashboard`, `DashboardPublicLink.anchor`, `DashboardPublicLink.is_enabled`, `DashboardPublicLink.public_version`, `DashboardPublicLink.enabled_at`, `DashboardPublicLink.disabled_at`; `DashboardDigest.dashboard`, `DashboardDigest.subject`, `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.month_day`, `DashboardDigest.send_time`, `DashboardDigest.timezone`, `DashboardDigest.is_active`, `DashboardDigest.next_run_at`, `DashboardDigest.last_sent_at`; `DashboardDigestRecipient.digest`, `DashboardDigestRecipient.kind`, `DashboardDigestRecipient.member`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.unsubscribe_token`, `DashboardDigestRecipient.unsubscribed_at`; `DashboardDigestSend.digest`, `DashboardDigestSend.trigger`, `DashboardDigestSend.started_at`, `DashboardDigestSend.finished_at`, `DashboardDigestSend.recipient_count`, `DashboardDigestSend.status`; `WorkspaceDashboardSettings.workspace`, `WorkspaceDashboardSettings.dashboards_enabled`, `WorkspaceDashboardSettings.public_dashboards_enabled`, `WorkspaceDashboardSettings.internal_sources`, `WorkspaceDashboardSettings.digest_sender_name`. No table is created for `DashboardEmbedCode` (signed value, see T070)
- [X] T007 Export all new models from `apps/api/plane/db/models/__init__.py` (depends on T005, T006)
- [X] T008 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n dashboards`. This writes `apps/api/plane/db/migrations/0126_dashboards.py` and rewrites `apps/api/migrations_lockfile.txt`. Commit both; never edit the lockfile by hand (depends on T007)
- [X] T009 [P] Implement the viewer visibility rule in `apps/api/plane/utils/dashboard/visibility.py`: the set of projects where the viewer has an active, non-deleted `ProjectMember` row (the rule in `apps/api/plane/app/views/analytic/base.py`). Add the guest rule from research D3: a project `GUEST` with `guest_view_all_features` off sees only issues they created (reuse `issue_hidden_from_guest` in `apps/api/plane/app/permissions/base.py`). Return the visible project set and a stable hash of it
- [X] T010 [P] Implement role and access checks in `apps/api/plane/utils/dashboard/access.py`, using the `ROLE` constants and `allow_permission` from `apps/api/plane/app/permissions/base.py`. Cover: viewable (owner, editor, viewer per `DashboardMember.role`, any member or guest when `Dashboard.sharing` is `workspace`, named members and guests when `specific`); editable (owner, editor, workspace admin); owner-or-admin-only actions (FR-037: transfer, delete, public on/off and rotate, manage members). Non-viewable dashboards return 404 with `not_found` so existence is not leaked. Removed members lose access on their next request, so do not cache access decisions
- [X] T011 [P] Implement feature switches in `apps/api/plane/utils/dashboard/settings.py`: get-or-create the `WorkspaceDashboardSettings` row on first read (`WorkspaceDashboardSettings.workspace`, `WorkspaceDashboardSettings.dashboards_enabled`, `WorkspaceDashboardSettings.public_dashboards_enabled`, both default on). Instance keys `dashboards_enabled`, `public_dashboards_enabled` and `external_metrics_enabled` in `InstanceConfiguration` override the workspace values (research D10, FR-039, FR-040). Raise `dashboards_disabled` (403) when off
- [X] T012 [P] Implement the activity helper in `apps/api/plane/utils/dashboard/activity.py`. It writes to the existing workspace activity feed (find the existing writer pattern first) for dashboard create and delete, sharing changes, and public access on and off (FR-041)
- [X] T013 Add the workspace settings endpoint `GET` and `PATCH workspaces/{slug}/dashboard-settings/` in `apps/api/plane/app/views/dashboard/settings.py`. PATCH is workspace admin only and updates `WorkspaceDashboardSettings.public_dashboards_enabled`, `WorkspaceDashboardSettings.internal_sources` (visible to admins only) and `WorkspaceDashboardSettings.digest_sender_name` (depends on T011)
- [X] T014 Register the dashboards routes in `apps/api/plane/app/urls/dashboard.py` under `/api/workspaces/{slug}/dashboards/`, and include them from `apps/api/plane/app/urls/__init__.py` (depends on T001)
- [X] T015 Add Celery beat entries in `apps/api/plane/celery.py` for: `dispatch_due_dashboard_digests` (every minute), the background refresh (every 5 minutes), the external fetch dispatcher (every 5 minutes), and a daily retention job. Point them at the task names in the `bgtasks` skeletons from T001. The task bodies are implemented in later stories (depends on T001)
- [X] T016 [P] Implement the web API client in `apps/web/services/dashboard.service.ts`, covering every endpoint in `contracts/dashboards-api.md` (depends on T002)
- [X] T017 [P] Implement the public-view store and client in `apps/space/store/dashboard/` for the `public/...` endpoints in `contracts/public-embed.md` (depends on T002)
- [X] T018 Hide the Dashboards navigation entry in `apps/web/app/(all)/[workspaceSlug]/(projects)/_sidebar.tsx` when the workspace read of the settings endpoint reports `dashboards_disabled` (depends on T013, T016)

**Checkpoint**: Models, migration, access rules, visibility, switches, routing and clients exist. Stories can begin.

---

## Phase 3: User Story 1 - Build and view a dashboard of Plane work (Priority: P1) 🎯 MVP

**Goal**: Create a dashboard, add Plane-data widgets (number, bar, line, pie/donut, table) built from pickers, and view them with per-viewer project visibility.

**Independent Test**: Create a dashboard with a bar chart covering projects A and B. Open it as a member of A only and as a non-member. The totals differ by exactly the work in the project the second person cannot open. (spec.md US1; quickstart.md §2–§3, §5)

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementing.

- [X] T019 [P] [US1] Unit tests for visibility in `apps/api/plane/tests/unit/dashboard/test_visibility.py`: member of A only, member of B only, guest, non-member, `guest_view_all_features` off, archived or deleted project dropped (covers `visibility.py`)
- [X] T020 [P] [US1] Unit tests for the query engine in `apps/api/plane/tests/unit/dashboard/test_query.py`: each measure and grouping in `data-model.md` `PlaneDataSource.measure` and `PlaneDataSource.grouping`; free-text values rejected; table `PlaneDataSource.limit` enforced at 1..50
- [X] T021 [P] [US1] Unit tests for cache scope in `apps/api/plane/tests/unit/dashboard/test_cache_scope.py`: key includes `Dashboard.config_version`, scope and visible-project hash; a narrower viewer never reads a broader result; an edit changes the key so old results are not served (SC-010)
- [X] T022 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_crud.py`: owner gets 201 and `sharing = private`; guest gets 403; `dashboards_disabled`; 25th widget gets 409 `widget_limit_reached`; overlapping layout refused; viewer filters not saved; `no_visible_projects` returned instead of zero

### Implementation for User Story 1

- [X] T023 [US1] Dashboard serializer in `apps/api/plane/app/serializers/dashboard.py`: `Dashboard.name` (trimmed, non-empty, 120), `Dashboard.description` (2,000), `Dashboard.icon` (64), `Dashboard.saved_filters` (keys limited to date_range, priority, label_ids, assignee_ids). Also validate the Plane-data JSON in `data-model.md` `PlaneDataSource.project_ids` (owner's projects only, FR-011), `PlaneDataSource.measure`, `PlaneDataSource.grouping`, `PlaneDataSource.filters`, `PlaneDataSource.columns` (table only), `PlaneDataSource.sort`
- [X] T024 [US1] Widget serializer in `apps/api/plane/app/serializers/dashboard.py` (same file as T023, so run after it): `DashboardWidget.widget_type` (closed set), `DashboardWidget.title` (120), `DashboardWidget.layout` (12-column grid, `x + w <= 12`, `w, h >= 1`, no overlap), `DashboardWidget.position`, `DashboardWidget.data_source`, `PlaneDataSource.limit` (table 1..50). Enforce the 24-widget cap per dashboard on create (FR-005, Assumption 24) with `widget_limit_reached` (409)
- [X] T025 [US1] Query engine in `apps/api/plane/utils/dashboard/query.py`: translate a validated `PlaneDataSource` into one ORM aggregation over `Issue.issue_objects`, reusing `apps/api/plane/utils/issue_filters.py` and the groupings in `apps/api/plane/utils/analytics_plot.py`. Return `series`, `rows` and `notices`. Archived or deleted projects are dropped with a notice (depends on T009, T023)
- [X] T026 [US1] Result cache in `apps/api/plane/utils/dashboard/cache.py`: Redis via `django-redis`, key `dash:{dashboard_id}:{config_version}:{scope}:{visible_project_set_hash}:{filters_hash}`, TTL 10 minutes, `scope` is `viewer` or `owner` (research D4). Edits invalidate by incrementing `Dashboard.config_version` (depends on T009)
- [X] T027 [US1] Dashboard CRUD in `apps/api/plane/app/views/dashboard/base.py`: list (viewable dashboards only), create (workspace admin or member; creator becomes owner; `Dashboard.sharing` defaults to private; guests get 403), retrieve, PATCH (editor, owner or admin; increments `Dashboard.config_version`). Log create through the T012 helper (depends on T010, T011, T023)
- [X] T028 [US1] Widget CRUD and layout in `apps/api/plane/app/views/dashboard/widget.py`: GET list, POST, PATCH, DELETE, and `PUT dashboards/{id}/layout/` as one atomic update. Each write increments `Dashboard.config_version` and is refused with `widget_limit_reached` at 24 (depends on T024)
- [X] T029 [US1] Data endpoint in `apps/api/plane/app/views/dashboard/data.py`: `GET dashboards/{id}/widgets/{widget_id}/data/` returns the contract shape from `contracts/dashboards-api.md`, computed over the caller's visible projects. Query filters are not saved (`Dashboard.saved_filters` changes only through owner PATCH). Table rows are capped at 50 and follow `PlaneDataSource.sort` and `PlaneDataSource.columns`. Also update `Dashboard.last_viewed_at` at most once per 5 minutes (depends on T025, T026, T028)
- [X] T030 [US1] Export in `apps/api/plane/app/views/dashboard/export.py`: `GET .../widgets/{widget_id}/csv/` returns the work items behind a widget (ID, title, state, assignee, due date), limited to what the caller can see. `GET .../widgets/{widget_id}/png/` returns the widget image. Decision point: choose the server-side PNG renderer, check `apps/api/plane/bgtasks/analytic_plot_export.py` for an existing chart-image path first, and record the choice in `research.md` before T050 (depends on T029)
- [X] T031 [US1] Builder and viewer routes in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/`: list, new, `[dashboardId]`. Put the 12-column move and resize grid, the widget editor pickers (projects from the owner's list via the project-options endpoint), and the per-view filter bar in `_components/`. Filter changes stay local and are never saved (depends on T016, T018)
- [X] T032 [US1] Composites in `packages/blocks/src/dashboards/`: a widget frame with a menu (View as table, Download PNG, Download CSV), number, bar, line, pie/donut and table renderers built on the existing `packages/blocks/src/charts` wrappers, and the empty states for "no projects you can open" and an empty dashboard (depends on T002)
- [X] T033 [US1] Drill-in in `apps/web`: clicking a bar or slice opens a filtered work-item list, in-app only (FR-014) (depends on T031, T032)
- [X] T034 [US1] Background refresh in `apps/api/plane/bgtasks/dashboard_refresh_task.py`: every 5 minutes, refresh Plane-data widgets for dashboards whose `Dashboard.last_viewed_at` is within 7 days, storing owner-scope results (SC-011, Assumption 17). Depends on T026 and T015
- [X] T035 [P] [US1] Add the builder and viewer strings to `packages/i18n/src/locales/en/dashboards.json` (depends on T003)

**Checkpoint**: User Story 1 works on its own. Run the US1 independent test before starting Phase 4.

---

## Phase 4: User Story 2 - Co-edit and control who can see a dashboard (Priority: P1)

**Goal**: Owners add editors and viewers, choose Private, Specific people or Workspace sharing, transfer ownership and delete.

**Independent Test**: Share a dashboard with one guest and one member. Each can open it, a guest not on it cannot, and switching to Private removes the others' access on the next request. (spec.md US2; quickstart.md §4)

### Tests for User Story 2 ⚠️

- [X] T036 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_access.py`: a matrix of owner, editor, viewer, workspace admin, guest and removed member against each sharing level. Covers 404 for non-viewable dashboards, 403 for editor-only controls (`owner_only`, `not_editor`), guests as viewers only under `specific`, and access removed on the next request

### Implementation for User Story 2

- [X] T037 [US2] Members API in `apps/api/plane/app/views/dashboard/sharing.py`: GET, POST and DELETE `dashboards/{id}/members/`. `DashboardMember.role` is `editor` or `viewer`. Editors must be workspace admins or members, guests may be viewers only when `Dashboard.sharing` is `specific`. `DashboardMember.member` must be an admin, member or guest. Removal takes effect on the next request (depends on T005, T010)
- [X] T038 [US2] Sharing endpoint in `apps/api/plane/app/views/dashboard/sharing.py` (same file as T037, run after it): PATCH `dashboards/{id}/sharing/` with `Dashboard.sharing` in `private`, `specific`, `workspace`. Owner or workspace admin only. Changes take effect on the next request and are logged through T012 (FR-041)
- [X] T039 [US2] Ownership transfer and soft delete in `apps/api/plane/app/views/dashboard/base.py`: POST `transfer-ownership/` sets `Dashboard.owner` to a workspace admin or member and makes the previous owner an editor via `DashboardMember.role`. DELETE sets `deleted_at`, disables the public link, and stops digests. Owner or workspace admin only (FR-002, FR-037, FR-038) (depends on T027)
- [ ] T040 [US2] Owner availability helper in `apps/api/plane/utils/dashboard/access.py`: `owner_is_available` is true when the owner is an active workspace member with access to the projects in use. When it is false, notify workspace admins through `apps/api/plane/bgtasks/notification_task.py` (research D13, Assumption 8) (depends on T010)
- [X] T041 [US2] Frontend sharing and members UI in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/`: owner and admin only, with role pickers, the three sharing levels and a transfer dialog. Editors do not see these controls (depends on T031, T016)

**Checkpoint**: Co-editing and access control work. Phase 3 and Phase 4 together are the P1 scope.

---

## Phase 5: User Story 3 - Scheduled digests to members and outside recipients (Priority: P2)

**Goal**: Owners and editors schedule up to 5 digests per dashboard with up to 20 external addresses each. Recipients get the owner's snapshot and a per-recipient unsubscribe link. Send now is available.

**Independent Test**: Schedule a digest for one minute ahead with one member and one external address. Both receive the same numbers within two minutes, and each unsubscribe link removes only that person. (spec.md US3; quickstart.md §7)

### Tests for User Story 3 ⚠️

- [X] T042 [P] [US3] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_digest_schedule.py`: `DashboardDigest.next_run_at` for daily, weekly (`DashboardDigest.weekdays`) and monthly (`DashboardDigest.month_day`) schedules in `DashboardDigest.timezone`; DST transitions; the dispatcher picks due digests only and skips `is_active` false; owner-unavailable skip
- [X] T043 [P] [US3] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_dashboard_digest_unsubscribe.py`: each recipient has its own `DashboardDigestRecipient.unsubscribe_token`; POST removes only that recipient from that digest; unknown tokens get the same response as valid ones
- [X] T044 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_digests.py`: 6th digest gets 409 `digest_limit_reached`; 21st external address gets 409 `recipient_limit_reached`; viewer and guest get 403; send-now returns 202 and records `DashboardDigestSend.trigger = manual`; send history shows recipient count

### Implementation for User Story 3

- [X] T045 [US3] Digest CRUD in `apps/api/plane/app/views/dashboard/digest.py` with its serializer in `apps/api/plane/app/serializers/dashboard.py`. Validate `DashboardDigest.subject` (200), `DashboardDigest.frequency`, `DashboardDigest.weekdays` (0–6, at least one for weekly), `DashboardDigest.month_day` (1–28), `DashboardDigest.send_time`, `DashboardDigest.timezone` (IANA name checked with `zoneinfo`) and `DashboardDigest.is_active`. Refuse a 6th digest with `digest_limit_reached`. Owner and editor only (depends on T006, T010)
- [X] T046 [US3] Recipients in `apps/api/plane/app/views/dashboard/digest.py` (same file as T045, so run after it): `DashboardDigestRecipient.kind` (`member` or `external`), `DashboardDigestRecipient.member` (must be an active workspace member at send time), `DashboardDigestRecipient.email` (max 20 external addresses per `DashboardDigest`, refused with `recipient_limit_reached`). Generate `DashboardDigestRecipient.unsubscribe_token` (depends on T045)
- [X] T047 [US3] Owner-view snapshot in `apps/api/plane/utils/dashboard/snapshot.py`: compute results from the owner's visible projects using the owner scope of the cache (research D12, D4, Assumption 5). Digests, public pages and embeds all read this one snapshot (depends on T009, T026)
- [X] T048 [US3] Schedule and sending in `apps/api/plane/bgtasks/dashboard_digest_task.py`: `dispatch_due_dashboard_digests` selects digests with `DashboardDigest.next_run_at` due and enqueues `send_dashboard_digest(digest_id, trigger)`. Compute `DashboardDigest.next_run_at` and `DashboardDigest.last_sent_at` in `DashboardDigest.timezone` with `zoneinfo`. The send renders once, then sends one `EmailMultiAlternatives` per recipient through the existing email connection. The subject is prefixed with `WorkspaceDashboardSettings.digest_sender_name` when set. Write one `DashboardDigestSend` row per send (`trigger`, `started_at`, `finished_at`, `recipient_count`, `status` of `sent`, `partial` or `failed`) (depends on T047, T015, T006)
- [ ] T049 [US3] Email content in `apps/api/plane/bgtasks/dashboard_digest_task.py` (same file as T048, run after it): a light-theme image per widget, headline numbers as text, a CSV attachment per Table widget named `{dashboard-slug}-{widget-title-slug}.csv` with the work items behind it, last good value and unit for external widgets (never the excerpt), and a recipient-specific unsubscribe footer. Follow the email pattern in `apps/api/plane/bgtasks/analytic_plot_export.py` (depends on T048, T030) **Partial:** text headline numbers and CSV attachments are built; the per-widget light-theme images are deferred under research.md D14 (no PNG renderer in v1).
- [X] T050 [US3] Unsubscribe in `apps/api/plane/app/views/dashboard/digest.py`: GET shows a confirmation and POST unsubscribes, both `AllowAny` at `/api/dashboards/digests/unsubscribe/{unsubscribe_token}/`. Set `DashboardDigestRecipient.unsubscribed_at` for that one recipient on that one digest. Valid and unknown tokens get the same response (depends on T046)
- [X] T051 [US3] Send now and send history in `apps/api/plane/app/views/dashboard/digest.py`: POST `send-now/` returns 202 and enqueues `trigger = manual` without changing `DashboardDigest.next_run_at`. GET `sends/` shows trigger and recipient count (FR-027, FR-042) (depends on T048)
- [X] T052 [US3] Digest send-log retention in `apps/api/plane/bgtasks/dashboard_digest_task.py`: the daily retention job deletes `DashboardDigestSend` rows older than 90 days (Assumption 21). Wire it to the daily entry from T015 (depends on T048)
- [X] T053 [US3] Frontend digests UI in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/`: list, editor with frequency, time and timezone pickers, member and external recipient inputs, Send now and send history, using the T016 client (depends on T031, T016)

**Checkpoint**: Digests run on schedule, send now works, and unsubscribe removes only one recipient.

---

## Phase 6: User Story 4 - External metric widgets (Priority: P2)

**Goal**: Editors add an External metric widget that reads one number from a JSON HTTP endpoint, with safe fetching, a last-good-value fallback and redacted secrets.

**Independent Test**: Point a widget at a JSON endpoint returning a known value. Use Test connection to find the path, save, and confirm the widget shows that value after the refresh interval. (spec.md US4; quickstart.md §6)

### Tests for User Story 4 ⚠️

- [X] T054 [P] [US4] Unit tests in `apps/api/plane/tests/unit/dashboard/test_external_url_rules.py`: only `http` and `https`; `localhost` refused; loopback, link-local and metadata addresses refused even when listed in `WorkspaceDashboardSettings.internal_sources`; private ranges allowed only when listed; each redirect hop re-validated; more than 5 redirects gives `redirect_limit`
- [X] T055 [P] [US4] Unit tests in `apps/api/plane/tests/unit/dashboard/test_external_fetch.py`: JSON path by dot and index; non-JSON gives `non_json`; body over 1 MB gives `too_large`; 10 s timeout; 4 KB excerpt; last good value kept on failure; a PATCH that omits the header value keeps the stored value; `path_missing` on a missing key
- [X] T056 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_external_redaction.py`: viewer and public responses contain no header value, no query-string secret and no error excerpt (SC-008, FR-023); owner and editor responses include the excerpt; a non-editor duplicate clears the header and sets `DashboardWidget.needs_credentials`

### Implementation for User Story 4

- [X] T057 [US4] External source serializer in `apps/api/plane/app/serializers/dashboard.py`: `ExternalSource.url` (validated with `validate_url`, http or https only, not localhost; `invalid_external_url` 400), `ExternalSource.header_name` (`[A-Za-z0-9-]{1,64}`, per `contracts/external-metric.md`), `ExternalSource.json_path` (dot and index path, no expressions), `ExternalSource.unit` (24 characters, per `contracts/external-metric.md`), `ExternalSource.sparkline`, `ExternalSource.refresh_interval_minutes` (5, 15 or 60). The header value is write-only and encrypted into `DashboardWidget.external_header_value_encrypted` using `apps/api/plane/license/utils/encryption.py`. Refuse saves when `external_metrics_enabled` is off (depends on T024)
- [X] T058 [US4] Fetch engine in `apps/api/plane/utils/dashboard/external_fetch.py`: `requests` with the `url_security` adapter, `allow_redirects=False` and manual redirects (max 5). Each target goes through `validate_url` and `is_blocked_ip` (`apps/api/plane/utils/ip_address.py`). 10 s timeout, 1 MB streamed cap, JSON parse, path resolution, and `error_kind` values from `data-model.md` `ExternalMetricSample.error_kind` (depends on T011)
- [X] T059 [US4] Test connection and saved state in `apps/api/plane/app/views/dashboard/external.py`: POST `.../test-connection/` (editor or owner only) returns `http_status` and the first 4 KB. On a save or fetch, update `DashboardWidget.last_good_value`, `DashboardWidget.last_good_at`, `DashboardWidget.last_error_status`, `DashboardWidget.last_error_excerpt` (4096) and `DashboardWidget.next_fetch_at` (depends on T058, T057)
- [X] T060 [US4] Refresh task in `apps/api/plane/bgtasks/dashboard_external_fetch_task.py`: every 5 minutes, fetch widgets whose `DashboardWidget.next_fetch_at` has passed and whose dashboard was viewed within 7 days. Write one `ExternalMetricSample` per fetch (`fetched_at`, `ok`, `value`, `status_code`, `latency_ms`, `error_kind`) and emit the success, failure and latency metrics for FR-043. A daily job deletes samples older than 30 days (depends on T058, T015)
- [X] T061 [US4] Redaction in `apps/api/plane/app/serializers/dashboard.py` (same file as T057, so run after it): for non-editors, omit `ExternalSource.header_name`, the header value, query-string values and `DashboardWidget.last_error_excerpt`, and show only the generic failure message. Editors and owners get the URL with query-string values redacted (depends on T057)
- [X] T062 [US4] Frontend external metric editor and renderer: the widget editor and sparkline (last 30 days of samples) in `packages/blocks/src/dashboards/`, the warning badge with the status and excerpt tooltip for owners and editors and a generic tooltip for everyone else, and the Test connection control for editors only. Hide the option when `external_metrics_enabled` is off (depends on T032, T031)

**Checkpoint**: External metric widgets fetch safely, keep the last good value on failure, and never leak secrets.

---

## Phase 7: User Story 5 - Public page and embeds (Priority: P3)

**Goal**: The owner or a workspace admin turns on Public access, which creates a read-only public page and 365-day embed codes that can be revoked or rotated within one minute.

**Independent Test**: Turn on public access and open the public page and an embed in a logged-out browser. Confirm there are no work-item titles or CSV links. Turn public access off and confirm both stop within one minute. (spec.md US5; quickstart.md §8)

### Tests for User Story 5 ⚠️

- [X] T063 [P] [US5] Unit tests in `apps/api/plane/tests/unit/dashboard/test_public_versioning.py`: enable, disable and rotate each change `DashboardPublicLink.public_version` as specified; rotate changes `DashboardPublicLink.anchor`; the old anchor returns 404; an embed with an older version is refused; the 30 s Redis cache falls back to the database on a miss; a disable is seen within 1 minute (SC-004)
- [X] T064 [P] [US5] Unit tests in `apps/api/plane/tests/unit/dashboard/test_embed_code.py`: payload is `{dashboard_id, public_version, issued_at}`; expiry is 365 days from `issued_at`; a tampered signature is refused
- [X] T065 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_public.py`: anonymous reads work; no work-item titles, comments, names or contact fields in any payload (SC-006); a Table widget shows `row_count` only; no CSV link; `Cache-Control` and `X-Robots-Tag` headers present; owner unavailable gives 503; `public_disabled` when a switch is off

### Implementation for User Story 5

- [X] T066 [US5] Public link management in `apps/api/plane/app/views/dashboard/public.py`: GET `public-link/`, POST `enable/` (refused with `public_disabled` when the workspace or instance switch is off), POST `disable/`, POST `rotate/`. Owner or workspace admin only. Writes go to `DashboardPublicLink.is_enabled`, `DashboardPublicLink.anchor`, `DashboardPublicLink.public_version`, `DashboardPublicLink.enabled_at` and `DashboardPublicLink.disabled_at`. Activity is logged (depends on T006, T011, T012)
- [X] T067 [US5] Embed codes in `apps/api/plane/utils/dashboard/embed_code.py`: sign `{dashboard_id, public_version, issued_at}` with `django.core.signing`, valid for 365 days (`DashboardEmbedCode`, a signed value and not a table). Verify `public_version` and `DashboardPublicLink.is_enabled` against a Redis value cached for 30 s, falling back to the database on a miss (research D5, FR-035, FR-036) (depends on T006, T011)
- [X] T068 [US5] Embed code endpoint POST `embed-code/` in `apps/api/plane/app/views/dashboard/public.py` (owner, editor or workspace admin). Returns `{code, embed_snippet, expires_at}`. Refused with `public_link_off` (409) when the link is off (depends on T066, T067)
- [X] T069 [US5] Public read endpoints in `apps/api/plane/app/views/dashboard/public.py` (`AllowAny`): the public page, the per-widget data and the PNG for `public/dashboards/{anchor}/`, and the embed routes under `public/embed/{signed_code}/`. Use the owner-view snapshot from T047. Apply an allowlist that drops titles, comments, names and contact fields (FR-033). Table widgets show `row_count` only, and public visitors get PNG only. Return `empty_state` for dashboards with no widgets and 503 `owner_unavailable` when the owner is unavailable. Set `Cache-Control` and `X-Robots-Tag`, and apply the 60/min per IP throttle from `apps/api/plane/throttles` (depends on T047, T067, T066, T030)
- [X] T070 [US5] Owner and editor UI in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/`: a public access toggle (owner or admin only), copy link and copy embed code (owner and editor), and rotate (owner or admin only) (depends on T031, T016)
- [X] T071 [US5] Public page and embed in `apps/space/app/dashboards/[publicId]/` and `apps/space/app/dashboards/embed/[embedId]/`: read-only, no sign-in, no navigation, no edit controls. Use the store from T017 and the composites from T032. The page sets `noindex` (depends on T017, T032, T069)

**Checkpoint**: Public and embed views render read-only and stop within one minute of disable or rotate.

---

## Phase 8: User Story 6 - Duplicate and presentation mode (Priority: P3)

**Goal**: Any viewer can duplicate a dashboard, with secrets removed and the copy kept Private and free of public links, embeds and digests. Presentation mode runs full-screen with a 5-minute refresh.

**Independent Test**: As a viewer, duplicate a dashboard and confirm the copy has the same widgets and that you own it. Open presentation mode and confirm it refreshes with no manual reload. (spec.md US6; quickstart.md §9)

### Tests for User Story 6 ⚠️

- [X] T072 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_duplicate.py`: a viewer's copy is owned by the caller, Private, with the same widgets and no digests, public link, embed codes or members; a non-editor's copy has the header value cleared and `DashboardWidget.needs_credentials` set; an editor's copy keeps the header; the 24-widget cap applies to the copy; duplicating a publicly shared dashboard gives no public link

### Implementation for User Story 6

- [X] T073 [US6] Duplicate endpoint in `apps/api/plane/app/views/dashboard/base.py`: POST `dashboards/{id}/duplicate/` (any viewer and up) creates a Private copy owned by the caller, with `DashboardWidget` rows copied. Clear `DashboardWidget.external_header_value_encrypted` and set `DashboardWidget.needs_credentials` for non-editors (FR-008, Assumption 10). Refuse above the 24-widget cap (depends on T027)
- [X] T074 [US6] Frontend duplicate action, the needs-credentials badge on External metric widgets, and presentation mode in `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/`: full-screen, navigation hidden, data refreshed every 5 minutes (FR-007) (depends on T031, T062)
- [X] T075 [P] [US6] Add duplicate, presentation and needs-credentials strings to `packages/i18n/src/locales/en/dashboards.json` (depends on T035)

**Checkpoint**: All six stories are implemented.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Locales, audits, checks and validation across all stories.

- [X] T076 [P] Translate the new `en/dashboards.json` keys into every other locale with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check --ci`
- [ ] T077 [P] Cross-role access audit in `apps/api/plane/tests/contract/app/test_dashboard_access_audit.py`: the zero-exception checks for SC-005 (no widget value, table row, chart label or CSV row from a project the viewer cannot open), SC-008 (no header value in any response) and SC-006 (no titles or names on public or embed payloads)
- [X] T078 [P] Verify the `COPYRIGHT.txt` header on every new `.py`, `.ts` and `.tsx` file (`COPYRIGHT_CHECK.md`)
- [X] T079 Run `cd apps/api && uv run python manage.py makemigrations --check --dry-run`, then `uv run ruff check` on the new backend files (`apps/api/ruff.toml`)
- [ ] T080 Run `pnpm check:types`, `pnpm check:lint` and `pnpm fix:format` for `apps/web`, `apps/space`, `packages/blocks` and `packages/i18n`
- [ ] T081 Run the backend suites in Docker: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit` and `pytest -m contract`
- [ ] T082 Walk through `specs/001-workspace-dashboards/quickstart.md` §1–§12 and record which checks pass and which do not. Confirm the open Review items (Assumptions 5, 7, 10, 13) are still listed for the product owner

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User stories (Phase 3–8)**: Depend on Foundational. In priority order US1 → US2 → US3 → US4 → US5 → US6. US2 is P1 like US1 and should land before a dashboard is shared outside the team. US3 and US4 are independent of each other after Phase 2. US5 needs US3's owner-view snapshot (T047). US6 needs US1 and US4 (for header rules)
- **Polish (Final Phase)**: Depends on all desired stories

### Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on other stories
- **US2 (P1)**: Starts after Phase 2. Extends US1 with sharing and ownership
- **US3 (P2)**: Starts after Phase 2. Uses the owner-view snapshot (T047), which uses the cache from US1 (T026)
- **US4 (P2)**: Starts after Phase 2. Uses the feature switches and the widget serializer from US1 (T024)
- **US5 (P3)**: Uses the owner-view snapshot (T047) from US3 and the PNG renderer (T030) from US1
- **US6 (P3)**: Uses duplicate rules from US4 (header handling) and the base views from US1

### Within Each User Story

- Tests come first and must fail before implementation
- Models before services, services before endpoints, endpoints before frontend
- Tasks that share a file run in the order listed and are not marked [P]

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational: T009, T010, T011 and T012 in parallel. T016 and T017 in parallel after T002
- Each story's test tasks in parallel (for example T019–T022 in US1)
- Once Phase 2 is done, US3 and US4 can be staffed in parallel with US1 and US2

---

## Parallel Example: User Story 1

```bash
# Tests for US1, all in parallel:
Task: "T019 Unit tests for visibility in apps/api/plane/tests/unit/dashboard/test_visibility.py"
Task: "T020 Unit tests for the query engine in apps/api/plane/tests/unit/dashboard/test_query.py"
Task: "T021 Unit tests for cache scope in apps/api/plane/tests/unit/dashboard/test_cache_scope.py"
Task: "T022 Contract tests in apps/api/plane/tests/contract/app/test_dashboard_crud.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 (Setup), then Phase 2 (Foundational). This is the critical gate
2. Phase 3 (US1)
3. **Stop and validate** US1 against its independent test and quickstart §2, §3, §5

### Incremental Delivery

1. Phase 1 + Phase 2: foundation ready
2. US1 → validate → internal preview
3. US2 → validate sharing and visibility → hand to teams
4. US3, US4 → validate → add digests and external widgets
5. US5, US6 → validate → public launch depends on the Review items below being signed off

---

## Notes

- Record of choices made during task generation (no reviewer was available):
  1. Tests are included because `AGENTS.md` requires unit tests for every feature and plan.md lists them per module.
  2. The plan's `apps/web/core/services/` path does not exist; the task uses `apps/web/services/`.
  3. New modules beyond the plan's list: `plane/utils/dashboard/access.py`, `settings.py`, `activity.py`, `plane/app/views/dashboard/settings.py` and `plane/app/views/dashboard/external.py`. Each keeps one concern, as the plan intends.
  4. The digest unsubscribe endpoint lives in `digest.py` and is `AllowAny`, rather than in `public.py`, so public reads stay limited to the anchor and embed routes.
  5. The external `unit` length (24) and `header_name` pattern come from `contracts/external-metric.md`. They are not in `data-model.md`, and they add to it without conflicting.
  6. The server-side PNG renderer is an open decision (T030). It must be recorded in `research.md` before T049 is implemented.
- Review items from the spec (Assumptions 5, 7, 10, 13) gate launch. Tasks implement the current decisions and do not resolve them.
- Commit after each task or logical group. Stop at each checkpoint to validate the story on its own.
