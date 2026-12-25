# Tasks: Workspace Dashboards

**Input**: Design documents from `/specs/001-workspace-dashboards/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and research.md R15 names the test files. Tests are not written test-first; each story's tests land with that story's implementation.

**Organization**: Tasks are grouped by user story (spec priority order) so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1 to US6, from spec.md. Setup, Foundational and Polish tasks have no story label.
- Constrained fields are cited as "data-model.md" followed by the exact `Entity.field` in code formatting, for example: data-model.md `Dashboard.name`. Config sub-keys are cited as `DashboardWidget.config.<key>`.

## Decisions recorded for this list

- **D1 Story order**: spec priority. P1: US1, US2. P2: US3, US4. P3: US5, US6.
- **D2 Renderer ownership**: Playwright lives in `apps/digest-renderer/` (own `pyproject.toml`, `uv.lock`, Dockerfile), not in `apps/api`. Plan.md mentions an `apps/api` renderer group; that is dropped so Chromium stays out of the API image, which is the stated intent in research R8.
- **D3 Contract gaps filled**: `contracts/dashboards-api.md` has no endpoint for per-widget CSV or PNG download, which FR-009 and FR-014 require. T043 and T088 add them, and the contract is updated in the same task.
- **D4 Personal filters**: a viewer's own filter state is kept client-side (per user and dashboard). The contracts define no server-side store for it. Saved defaults stay server-side (data-model.md `Dashboard.filter_defaults`).
- **D5 Extra service modules**: `access.py`, `duplicate.py`, `snapshot.py` and `csv.py` are added under `plane/services/dashboard/`. Contracts name them, and plan.md does not list them.
- **D6 Read-only render route**: the public read-only data endpoint and the `apps/space` render page are built in US3, because the digest renderer needs them. US5 extends the same endpoint and pages for public links and embeds. US3 therefore depends on nothing in US5, and US5 depends on US3's read-only route.
- **D7 Position field**: data-model.md indexes `DashboardWidget (dashboard, position)` but defines no `position` field. T011 adds `position` (small integer, ordering within a dashboard). This is a task-level addition.
- **D8 Render token acceptance**: contracts/digest-and-metrics.md §3 says the public data route accepts the render token, while public-and-embed.md §1 lists only the public salt. T077 implements acceptance of the render salt and records it in public-and-embed.md.
- **D9 Activity table**: `DashboardActivity` is created only if the T016 check finds no existing workspace activity mechanism.
- **D10 Public serializers**: the public-surface serializers go in `plane/space/serializers/dashboard.py`, a new file that keeps the public shape separate from the app serializers.
- **D11 Metric timestamp**: research R5 names `last_fetched_at`, which data-model.md does not define. The data-model fields (`last_good_at`, `last_error.at`) are used.
- **D12 Plane-data semantics** (T034, made during US1): (a) date ranges filter work items by `created_at`; (b) `cycle_progress` is the percentage of work items in a cycle that are completed or cancelled, and it is empty (not zero) when no item is in a cycle; (c) group-by values for states, labels, cycles and modules are merged by display name across projects, so "counts per state for A and B combined" is one bar per state name, while assignees stay keyed by user; (d) label and assignee filters use `IssueLabel` and `IssueAssignee` subqueries so an item is not counted twice.
- **D13 Dashboard endpoint refusals** (T037): dashboard-level endpoints return 404 to any caller who cannot view the dashboard, including workspace non-members (contracts/dashboards-api.md, feature gate). The workspace permission decorator is used only for list and create, where a guest or outsider gets 403. A viewer share on a `private` dashboard does not grant access (`access.py` rule 4 corrected during US1).
- **D14 Flag readable by members** (T042, T023): `GET dashboard-settings/` also serves workspace members and guests, who get only `{is_enabled}`, so the sidebar can show Dashboards (FR-048). Admins get the full object and PATCH stays admin-only. Owner and editor detail adds `available_projects` (the owner's active projects) for the widget project picker (FR-012).
- **D15 Shared dashboards layout** (T043): one `dashboards/layout.tsx` wraps both the list and the detail route, instead of a separate `[dashboardId]/layout.tsx`. The header is the same for both, so a second layout would only repeat it.
- **D16 Drill-in and web test runner** (T049, T051): drill-in is a link button under each chart that opens `/{slug}/workspace-views/all-issues/?{param}={key}`, not a click on the bar or slice itself. This is still open for T049. `apps/web` gets a Vitest jsdom project (`vitest.config.ts`, `pnpm test`), with the `@/` alias, for the dashboard tests only.
- **D17 Duplicate copy** (T057): the copy is private, named "{name} (copy)" within the 120-character limit, and is owned by the caller. Guests may duplicate, as the permissions table says, even though they cannot create dashboards (FR-001).
- **D18 Admin management without view** (T055, T056, T058, T059): a workspace admin who is not on a private dashboard reaches the management endpoints (shares, access, transfer, delete) through `resolve_dashboard(admin_can_manage=True)`. Their response carries only `{id, name, access, owner, public_enabled}`, never widgets or data. Detail GET keeps the 404 rule.
- **D19 Access change activity** (T060): changing `Dashboard.access` is written as the `shared` activity verb, because FR-044 counts "changes to sharing". Transfer is not recorded, because no activity verb covers it.
- **D20 Stale widget save** (T061, T064): the save always applies. The response adds `conflict` only when `base_revision` differs, naming the previous editor's display name. The editor dialog stays open with a notice. Share-set PUT removes stale rows with soft delete, and transfer removes the new owner's own share.
- **D21 Render token acceptance** (T077): a render token (salt `plane.dashboard.render`, 10 minutes) is accepted by the public data route only when the signature and age are valid, the dashboard exists and is not deleted, the workspace has dashboards on, and `e` equals `Dashboard.public_epoch`. Render tokens do not need `public_enabled` or the instance and workspace public switches, because digests are not public surfaces. Rotate, on or off during a run makes that run's renders fail, which is accepted.
- **D22 Unsubscribe token**: the raw token is derived with HMAC-SHA256 from `SECRET_KEY` and the recipient id (salt `plane.dashboard.unsubscribe`). `unsubscribe_token_hash` is set when the recipient row is created. One link therefore works for every email sent to that recipient for that digest, and nothing is rotated per run.
- **D23 Renderer origin**: the API sends `dashboard_public_base` from `DASHBOARD_RENDER_PUBLIC_BASE_URL` (env, default `SPACE_BASE_URL`). That origin must be reachable from the renderer container, so local compose may point it at the internal space service.
- **D24 Owner removed**: when the owner is no longer an active member, dispatch sends nothing, leaves `last_run_status` unchanged, advances `next_run_at`, and emails active workspace admins a plain notice. It names the dashboard, never a work-item title or a recipient address.
- **D25 Public table result**: a public table result is `{row_count}`, where `row_count` is the total number of work items behind the table (`total_count`). The table rows are never sent.
- **D26 Digest attachments**: a digest attaches one CSV per table widget, with the fixed FR-014 columns (id, title, state, assignee, due date) for the same newest 50 rows the table shows (FR-027). Chart widgets get a PNG only. Attachments over 10 MB become 7-day presigned links (contracts/digest-and-metrics.md §4).
- **D27 Schedule resolution** (T070): a local time in a DST gap runs at the first valid instant after the gap, found by bisection on the UTC instant. A local time in a fold runs at its first occurrence (zoneinfo `fold=0`). `next_run_at` advances from the scheduled slot, not from now, so a late run cannot run twice.
- **D28 Owner-view snapshot and PNG**: the snapshot and the public data route share one owner-view function (`services/dashboard/snapshot.py`), which uses the owner's visible projects. Render-token requests bypass the precompute cache. The owner's PNG endpoint (T086) renders one widget with a new render token and is open to any role that can view the dashboard.
- **D29 Render page contract** (T075, T076): each widget has `data-widget-id="<uuid>"`. Its `data-widget-ready` attribute is `"true"` when rendered, `"error"` when its data failed, and absent while loading. The renderer screenshots `[data-widget-id="<id>"]` and waits for every requested widget to reach either value. Widget element size is `w * 80` by `h * 60` px, with a 160 px minimum.
- **D30 API shapes for US3** (fixed so frontend and backend match): digest list `GET .../digests/` returns `{digests: [...]}`. A digest item is `{id, subject, frequency, weekdays, day_of_month, local_time ("HH:MM"), time_zone, enabled, next_run_at (UTC), next_run_local (ISO in time_zone), last_run_at, last_run_status, recipients: {members: [{id, display_name, email, unsubscribed_at}], external: [{id, email, unsubscribed_at}]}}`. Send now returns 202 `{queued, recipient_count}`. Unsubscribe is `POST /api/public/dashboards/unsubscribe/{token}/` returning 200 `{status: "unsubscribed"}`, and the space page `/public/dashboards/unsubscribe/:token` has a button that calls it. The render page is `/public/dashboards/:token?theme=light&render=1`, and its data comes from `GET /api/public/dashboards/{token}/`.
- **D31 Digest sender address**: the From address is the instance email setup's `EMAIL_FROM` (the same source as the existing mailers), not `DEFAULT_FROM_EMAIL`, which Plane does not set. The display name is `WorkspaceDashboardSettings.digest_sender_name`, falling back to the workspace name (FR-031). Research R9 names the old setting, so this is a deliberate change.
- **D32 Widget PNG is the owner's view** (T086): a widget PNG is rendered from the owner's projects and saved filters. The endpoint returns it only when the caller's visible projects, hidden count and effective filters match the owner's, and otherwise returns 403 `png_view_differs`. This prevents a viewer from receiving work-item data they cannot see. Refining D28, which allowed any viewer.
- **D33 US4 redirect loop** (T095): `fetch_metric` in `services/dashboard/metrics.py` follows redirects itself over `pinned_fetch` (single hop) instead of calling `pinned_fetch_following_redirects`. Each hop runs `check_url`, the header is sent only to the origin host, and each refusal returns its own code (`redirect_refused`, `too_many_redirects`). The shared helper in `utils/url_security.py` is unchanged.
- **D34 US4 error codes**: besides the contract §5 codes, the API returns `invalid_url`, `invalid_json_path`, `invalid_header`, `invalid_refresh` and `validation_error` for save validation. A body that is not JSON, or a value that is not a number, is `not_a_number`.
- **D35 US4 instance switch**: when `ENABLE_EXTERNAL_METRIC_WIDGETS` is off, creating an external widget and test-connection return 403 `instance_disabled`, PATCH is not gated, and the beat dispatcher fetches nothing.
- **D36 US4 test on unsaved widgets**: test-connection needs a saved widget id, so the editor disables the button for unsaved widgets and shows a hint to save first.
- **D37 US4 Celery imports**: `CELERY_IMPORTS` in `settings/common.py` now lists the dashboard digest, metric and precompute task modules. Before this the worker did not register them, so the digest task was affected too.
- **D38 US4 duplicate** (T101): duplicate copies `header_value_ciphertext` through the existing config deep copy. No code change was needed; a contract test covers the copy and that the response carries no header value.
- **D39 US5 link issue time** (T111): `Dashboard.public_link_issued_at` (nullable datetime, migration `0127_dashboard_public_link_issued_at`) is added beyond data-model.md. The public link token carries this time as `i`, so the owner's copy action re-derives the same link without storing the token.
- **D40 US5 public management rules** (T111): turning on an already-on dashboard, or off an already-off one, is a no-op and does not move `public_epoch`. Rotate and embed-code copy while public access is off return 400 `public_not_enabled`. Embed-code copy also returns 403 `instance_disabled` or `workspace_disabled` when the switches block it. Links and embed codes use `admin_can_manage`, so a workspace admin who only manages gets 403, not 404.
- **D41 US5 no CSV on public routes** (T112, T107): the public data route has no format handling of its own. `?format=csv` is rejected by DRF's format negotiation with a 404 before the view runs, so no CSV representation exists on public surfaces.
- **D42 US5 public external widgets** (T113): results are `{value, unit, status, sparkline}` and the `external` field is `{status}`. `last_error`, the URL and the header never leave the server, and the warning badge shows without its tooltip.
- **D43 US5 public PNG** (T112): the PNG route accepts only public and embed tokens (not render tokens). It renders one widget with a fresh render token. Renderer not configured or unreachable returns 503 `renderer_unavailable`, and a failed render returns 502 `render_failed`. Every token failure returns 404 `dashboard_unavailable`.
- **D44 US5 frame policy and cache headers** (T114, T115): these are set in the route `headers` exports of `apps/space`. The embed route sends `Content-Security-Policy: frame-ancestors *`, and the public and embed HTML send `Cache-Control: max-age=60`. T110 reads the `apps/space` sources and skips when they are not mounted. The api-tests container mounts only `apps/api`, so the test runs locally and skips in that container.
- **D45 US5 dashboard menu and dialog** (T116): the detail page opens the public access dialog from the actions menu for owners, editors and workspace admins. The dialog reads the workspace switch only for admins (`GET dashboard-settings/` is admin-only). Otherwise a refusal from the server explains the block.
- **D46 US5 anonymous throttle** (flag, not changed): the public data routes inherit DRF's `AnonRateThrottle` (30 per minute per IP). Visitors behind one shared IP can get 429 on embeds. The contract tests clear the cache in `plane/tests/contract/space/conftest.py` so that the throttle does not leak between tests.
- **D47 US6 presentation overlay** (T119, T120): presentation mode is a fixed, full-viewport overlay on `dashboards/:dashboardId/present`. Its route is registered in `apps/web/app/routes/core.ts` outside the dashboards layout, so the dashboard header is not rendered. The workspace top navigation and app rail sit beneath the overlay and are covered, not removed. The page asks the browser for full screen when it allows it. Exit is the control in the overlay or the Escape key. The refresh every 5 minutes re-fetches widget data only (research R13), through the same detail store, so personal filters apply. Widgets render with `WidgetCard isPresentation`, which hides the toolbar.
- **D48 T127 locale coverage** (T127): all 21 non-English locales (bg, cs, de, es, fr, id, it, ja, ka-ge, ko, nl, pl, pt-BR, ro, ru, sk, tr-TR, ua, vi-VN, zh-CN, zh-TW) have `dashboards.json` with the 331 English leaf keys in the same order. Plural blocks follow CLDR: bg, de, es, it, nl, id, ja, ko, zh and vi use one/other (or other only), it and fr use one/many/other, pl, cs, sk, ru and ua use one/few/many/other. `pnpm --filter=@plane/i18n sync:check` and `check:sync` (CI) both pass with 100% coverage. `dashboards` was already registered in `NAMESPACES` (T005).
- **D49 T127 untranslated product terms** (T127): "Digest" and "widget" have no glossary entry. Locales either keep the Latin term or use a native word (for example ka-ge uses დაიჯესტი, ru and ua use дайджест, ja uses ダイジェスト, and de keeps Digest), so review them together with the glossary before release. "Viewer" maps to a role noun per locale (for example Observer, Lector, Kijker, Наблюдатель).
- **D50 Owner-view precompute** (T122): "active" dashboards are those with public access on or an enabled digest. The research R3 clause "had a view in the last 24 hours" is not built, because the model has no view tracking and adding a write to every read was out of scope. Dashboards whose owner has left, or whose workspace has dashboards off, are skipped. The run has no batch cap (chunked iteration), and a failing dashboard is logged and does not stop the run.
- **D51 Owner left or removed** (T124): token verification (`owner_is_active` in `services/dashboard/tokens.py`) fails public, embed, public PNG and render tokens while the owner is not an active member, with the usual `dashboard_unavailable` 404. Ownership is not changed, so transfer restores the surfaces. Digests stop at dispatch (D24). The admin notice is queued after commit by `queue_owner_left_notice` when the member owned dashboards with public or digest surfaces. It is hooked into workspace member removal (`destroy`), self-leave (`leave`) and account deactivation (`user/base.py`), because deactivation also removes memberships in workspaces that still have other admins.
- **D52 Observability** (T125): dashboard meters use the global OpenTelemetry API (`services/dashboard/observability.py`). The repo installs no global MeterProvider (`push_instance_metrics` builds its own), so the instruments are no-ops until a provider is wired. Wiring it is outside this task. Attributes are a fixed set (run outcome, error code), with no ids. Delivery lag is recorded for scheduled runs only. Renderer duration is the call time divided by the number of widgets, recorded only when the call returns. Digest and metric log lines now carry `dashboard_id`. `test_logging_redaction.py` runs the metric, digest and precompute paths with sentinel secrets and scans every log record.
- **D53 COPYRIGHT check** (T128): `addlicense` is not installed here, so the header was checked by script: the first five lines of each new or changed `.py`, `.ts` and `.tsx` file must contain the three header lines from `COPYRIGHT.txt`. Migrations are skipped, as CI skips them, and the existing migrations have no header either.
- **D54 Release note location** (T133): the repo has no release-notes file or CHANGELOG (only `docs/linting.md`). The note text is in research R6 for the release PR description.
- **D55 Verification scope** (T129, T130, T131, T134): T132 (privacy sign-off) is not done and needs a human reviewer. T134 (quickstart V1 to V9) is not done: the scenarios need several signed-in users, outbound email, the renderer container, public and embed pages in other origins, and a 300-open load test, and none of that was run in this pass. Pre-existing `ruff format` differences in `apps/api/plane/settings/common.py` and `plane/bgtasks/page_version_task.py` are outside this feature and were not changed (CI runs `ruff check` only).
- **D56 Chart click drill-in** (T049): `BarChart` and `PieChart` in `packages/blocks` take an optional `onItemClick(payload)` prop, typed in `packages/types/src/charts/index.ts` (`TBarChartProps`, `TPieChartProps`). It is passed to recharts `onClick` on the bars and pie cells, so the chart itself is the click target and the generic chart gains no drill-in logic. `widget-card.tsx` passes it only when the group-by has a work-item filter (the same check as the link buttons), so date buckets get no handler. The link buttons stay as the keyboard-accessible route to the same URL, and the chart container gets `cursor-pointer` when drill-in is on. Presentation mode keeps the click, as it keeps the buttons. Public surfaces (`apps/space`) do not render `WidgetCard`, so they get no drill-in. Tests: `widget-card-drill-in.test.tsx` stubs the charts (recharts needs layout that jsdom lacks) and checks the handler, the button route, the date case and presentation mode. `@plane/types` resolves to `dist`, so it must be rebuilt (`pnpm build` in `packages/types`) before the web type check sees the new prop.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, packages and configuration that every later phase uses.

- [X] T001 Add `react-grid-layout` to the pnpm catalog in `pnpm-workspace.yaml` and reference it as `catalog:` in `apps/web/package.json`; check its licence and bundle size (research.md §4 item 5)
- [X] T002 [P] Create the digest renderer project in `apps/digest-renderer/`: `pyproject.toml` (Playwright dependency), `uv.lock`, and `Dockerfile`. Set `required-version` to match `apps/api/pyproject.toml`, and use the same uv image version as the API Dockerfiles.
- [X] T003 [P] Add a `dashboard-renderer` service to `docker-compose-local.yml`: builds `apps/digest-renderer`, reachable on the internal network only, with a memory limit and `DASHBOARD_RENDERER_TOKEN` from env (plan.md, Structure; research.md R8)
- [X] T004 [P] Add settings to `apps/api/plane/settings/common.py`: `DASHBOARD_RENDERER_URL`, `DASHBOARD_RENDERER_TOKEN`, render-token lifetime 10 min, embed lifetime 365 days, digest artifact retention 30 days (contracts/digest-and-metrics.md §6). Document the variables in the env example file used by `setup.sh`.
- [X] T005 [P] Create the English source namespace `packages/i18n/src/locales/en/dashboards.json` (empty object for now) and register the namespace wherever the i18n package lists namespaces (check `packages/i18n/src` for the registry)
- [X] T006 [P] Create package skeletons, each with the COPYRIGHT header: `apps/api/plane/services/dashboard/__init__.py`, `apps/api/plane/app/views/dashboard/__init__.py`, `apps/api/plane/app/serializers/dashboard.py`, `apps/api/plane/app/urls/dashboard.py`, `apps/api/plane/space/views/dashboard.py`, `apps/api/plane/space/urls/dashboard.py`, `apps/api/plane/space/serializers/dashboard.py`, `apps/api/plane/bgtasks/dashboard_digest_task.py`, `apps/api/plane/bgtasks/dashboard_metric_task.py`, `apps/api/plane/bgtasks/dashboard_precompute_task.py`
- [X] T007 [P] Create test package directories with `__init__.py`: `apps/api/plane/tests/unit/services/dashboard/`, `apps/api/plane/tests/contract/space/` (the `apps/api/plane/tests/contract/app/` directory already exists)
- [X] T008 [P] Create frontend folders with index files: `apps/web/components/dashboards/`, `apps/web/store/dashboards/`, `apps/space/app/dashboards/`, `apps/space/store/dashboards/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, feature gate, token and settings plumbing, and URL registration. No user story can start until this phase is complete.

**⚠️ CRITICAL**: All tasks in this phase must be done before any user story starts.

- [X] T009 Create `Dashboard` (WorkspaceBaseModel, soft delete through BaseModel) in `apps/api/plane/db/models/dashboard.py` with fields `name` (data-model.md `Dashboard.name`), `description` (data-model.md `Dashboard.description`), `icon` (data-model.md `Dashboard.icon`), `owner` (data-model.md `Dashboard.owner`), `access` (data-model.md `Dashboard.access`), `layout_columns` (data-model.md `Dashboard.layout_columns`), `filter_defaults` (data-model.md `Dashboard.filter_defaults`), `public_enabled` (data-model.md `Dashboard.public_enabled`), `public_epoch` (data-model.md `Dashboard.public_epoch`). Add indexes `(workspace, owner)` and `(workspace, access)`. Add the derived `widget_count` property from child rows (data-model.md `Dashboard.widget_count`).
- [X] T010 Add `DashboardShare` to `apps/api/plane/db/models/dashboard.py` with unique `(dashboard, user)`, fields `dashboard` (data-model.md `DashboardShare.dashboard`), `user` (data-model.md `DashboardShare.user`), `role` (data-model.md `DashboardShare.role`)
- [X] T011 Add `DashboardWidget` to `apps/api/plane/db/models/dashboard.py` with fields `dashboard` (data-model.md `DashboardWidget.dashboard`), `widget_type` (data-model.md `DashboardWidget.widget_type`), `title` (data-model.md `DashboardWidget.title`), `layout` (data-model.md `DashboardWidget.layout`), `config` (data-model.md `DashboardWidget.config`, with the external sub-keys listed in T012 and T029), `revision` (data-model.md `DashboardWidget.revision`), `last_updated_by` (data-model.md `DashboardWidget.last_updated_by`), and `position` (added per D7). Add index `(dashboard, position)`.
- [X] T012 Add `DashboardMetricSample` to `apps/api/plane/db/models/dashboard.py` with index `(widget, fetched_at)`, fields `widget` (data-model.md `DashboardMetricSample.widget`), `fetched_at` (data-model.md `DashboardMetricSample.fetched_at`), `status` (data-model.md `DashboardMetricSample.status`), `value` (data-model.md `DashboardMetricSample.value`), `status_code` (data-model.md `DashboardMetricSample.status_code`), `response_excerpt` (data-model.md `DashboardMetricSample.response_excerpt`)
- [X] T013 Add `DashboardDigest` to `apps/api/plane/db/models/dashboard.py` with index `(enabled, next_run_at)`, fields `dashboard` (data-model.md `DashboardDigest.dashboard`), `subject` (data-model.md `DashboardDigest.subject`), `frequency` (data-model.md `DashboardDigest.frequency`), `weekdays` (data-model.md `DashboardDigest.weekdays`), `day_of_month` (data-model.md `DashboardDigest.day_of_month`), `local_time` (data-model.md `DashboardDigest.local_time`), `time_zone` (data-model.md `DashboardDigest.time_zone`), `enabled` (data-model.md `DashboardDigest.enabled`), `next_run_at` (data-model.md `DashboardDigest.next_run_at`), `last_run_at` (data-model.md `DashboardDigest.last_run_at`), `last_run_status` (data-model.md `DashboardDigest.last_run_status`), `last_manual_send_at` (data-model.md `DashboardDigest.last_manual_send_at`)
- [X] T014 Add `DashboardDigestRecipient` to `apps/api/plane/db/models/dashboard.py` with unique `(digest, email)`, fields `digest` (data-model.md `DashboardDigestRecipient.digest`), `member` (data-model.md `DashboardDigestRecipient.member`), `email` (data-model.md `DashboardDigestRecipient.email`), `is_external` (data-model.md `DashboardDigestRecipient.is_external`), `unsubscribed_at` (data-model.md `DashboardDigestRecipient.unsubscribed_at`), `unsubscribe_token_hash` (data-model.md `DashboardDigestRecipient.unsubscribe_token_hash`), `bounced_at` (data-model.md `DashboardDigestRecipient.bounced_at`)
- [X] T015 Add `WorkspaceDashboardSettings` to `apps/api/plane/db/models/dashboard.py` as a OneToOne with Workspace, fields `workspace` (data-model.md `WorkspaceDashboardSettings.workspace`), `is_enabled` (data-model.md `WorkspaceDashboardSettings.is_enabled`), `internal_sources` (data-model.md `WorkspaceDashboardSettings.internal_sources`), `digest_sender_name` (data-model.md `WorkspaceDashboardSettings.digest_sender_name`), `public_dashboards_allowed` (data-model.md `WorkspaceDashboardSettings.public_dashboards_allowed`)
- [X] T016 Check for an existing workspace activity model (search `apps/api/plane/db/models` and `apps/api/plane/bgtasks` for activity models that accept non-issue entities). Record the result in research.md R12. Only if none fits, add `DashboardActivity` to `apps/api/plane/db/models/dashboard.py` with the fields in data-model.md §2.8 (data-model.md `DashboardActivity.verb`, `trigger`, `recipient_count`, and so on; no recipient addresses).
- [X] T017 Export all new models from `apps/api/plane/db/models/__init__.py`
- [X] T018 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n dashboards`. This creates `apps/api/plane/db/migrations/0126_dashboards.py` and updates `apps/api/migrations_lockfile.txt`. Commit both. Do not hand-edit either file.
- [X] T019 [P] Add instance switches `ENABLE_PUBLIC_DASHBOARDS` (default "1") and `ENABLE_EXTERNAL_METRIC_WIDGETS` (default "1") in `apps/api/plane/utils/instance_config_variables/core.py`, and expose them through the existing instance-config endpoint (research R10, FR-045)
- [X] T020 [P] Create `apps/api/plane/services/dashboard/access.py`: the feature gate (data-model.md `WorkspaceDashboardSettings.is_enabled`, created lazily), caller role resolution (owner, editor, viewer, none) against `Dashboard.owner` and `DashboardShare.role`, the workspace admin check, and the `instance_disabled` and `workspace_disabled` checks (contracts/dashboards-api.md, Feature gate and Permissions table)
- [X] T021 [P] Create `apps/api/plane/services/dashboard/tokens.py`: public and embed token sign and verify (salt `plane.dashboard.public`, payload `{d, e, i}`, check order from contracts/public-and-embed.md §1), render token sign and verify (salt `plane.dashboard.render`, 10-minute lifetime, `{dashboard_id, epoch, run_id}`), and unsubscribe token generation with SHA-256 hashing for `DashboardDigestRecipient.unsubscribe_token_hash`
- [X] T022 [P] Create `apps/api/plane/services/dashboard/activity.py`: a single writer for dashboard activity, using whichever target T016 chose. It must never record recipient addresses (FR-044, FR-032).
- [X] T023 Create `apps/api/plane/app/views/dashboard/settings.py`: `GET` and `PATCH workspaces/{slug}/dashboard-settings/`, workspace admin only. Fields `is_enabled`, `internal_sources`, `digest_sender_name`, `public_dashboards_allowed`. Validate internal sources as contracts/dashboards-api.md §7 requires (FR-020, FR-046, FR-047).
- [X] T024 Register dashboard URLs: `apps/api/plane/app/urls/dashboard.py`, included from `apps/api/plane/app/urls/__init__.py`, and export the views from `apps/api/plane/app/views/__init__.py`
- [X] T025 [P] Register space URLs: `apps/api/plane/space/urls/dashboard.py`, included from the space URL configuration, and export the views from the space views package
- [X] T026 [P] Add shared test fixtures and factories in `apps/api/plane/tests/unit/services/dashboard/conftest.py` and `apps/api/plane/tests/contract/app/conftest.py`: workspace, admin, member, guest, projects A and B, a dashboard with widgets, and a flag-on settings row. Follow `apps/api/plane/tests/TESTING_GUIDE.md`.
- [X] T027 [P] Create the dashboard API client and root MobX store in `apps/web/store/dashboards/` and the API service module, following the existing patterns in `apps/web/store`

**Checkpoint**: Models, migration, feature gate, token helpers, settings endpoint and URL registration exist. User stories can start.

---

## Phase 3: User Story 1 - Build and view a dashboard of project charts (Priority: P1) 🎯 MVP

**Goal**: A workspace member creates a dashboard, adds Plane-data widgets (number, bar, line, pie, table), and every viewer sees each widget computed only over projects they can open.

**Independent Test**: Create a dashboard as a member with a bar chart over projects A and B, a number widget and a table. Open it as a member of A only. Totals exclude B, the notice says one project is hidden, and the table shows at most 50 rows.

### Tests for User Story 1

- [X] T028 [P] [US1] Unit tests for the visibility intersection, `hidden_project_count` and empty versus zero handling in `apps/api/plane/tests/unit/services/dashboard/test_visibility.py` (research R2, FR-013, SC-008)
- [X] T029 [P] [US1] Unit tests for the Plane-data query over `build_graph_plot`: each widget type, each measure, the table 50-row cap, and the `DashboardWidget.config` allowlists, in `apps/api/plane/tests/unit/services/dashboard/test_widget_query.py`
- [X] T030 [P] [US1] Contract tests for dashboard create, list and detail in `apps/api/plane/tests/contract/app/test_dashboard_base_app.py`: member creates (201), guest refused (403), owner set, empty widgets with `empty_state`, role-shaped detail
- [X] T031 [P] [US1] Contract tests for data scoping in `apps/api/plane/tests/contract/app/test_dashboard_data_app.py`: member of A only gets `hidden_project_count` = 1, guests get the same result, all-hidden gives `empty_reason` `no_visible_projects` and not zero
- [X] T032 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_widget_app.py`: personal filters do not change saved defaults, only owner or editor can save `filter_defaults`, the 25th widget is refused with `widget_limit`

### Implementation for User Story 1

- [X] T033 [US1] Implement `apps/api/plane/services/dashboard/visibility.py`: intersect `DashboardWidget.config.project_ids` with the caller's active `ProjectMember` rows (`is_active`, `deleted_at` null, the same rule as `apps/api/plane/app/views/analytic/base.py`), compute `hidden_project_count`, and set `empty_reason` to `no_visible_projects` or `projects_archived`
- [X] T034 [US1] Implement `apps/api/plane/services/dashboard/widget_query.py`: Plane-data queries through `build_graph_plot`, `issue_filters` and `get_analytics_filters`. Measures `DashboardWidget.config.measure`, grouping `DashboardWidget.config.group_by`, and table columns `DashboardWidget.config.table_columns` (table capped at 50). Result shapes follow contracts/dashboards-api.md §4.
- [X] T035 [US1] Implement `apps/api/plane/services/dashboard/precompute.py` as the cache layer: key `dash:w:{widget_id}:r{revision}:p{sha256(sorted visible project ids)}:f{sha256(filters)}`, 10-minute TTL, and a `cached` flag (research R3). Bumping `DashboardWidget.revision` invalidates old keys.
- [X] T036 [US1] Implement the owner and editor serializer and the viewer serializer in `apps/api/plane/app/serializers/dashboard.py`. The viewer shape omits shares, digest details, and external header fields (contracts/dashboards-api.md §1, FR-024).
- [X] T037 [US1] Implement `GET` and `POST workspaces/{slug}/dashboards/`, and `GET` and `PATCH workspaces/{slug}/dashboards/{id}/` in `apps/api/plane/app/views/dashboard/base.py`. Create refuses guests (FR-001) and returns the `empty_state` hint. PATCH saves `filter_defaults` for owner and editor only (FR-006).
- [X] T038 [US1] Implement Plane-data widget create, update and delete in `apps/api/plane/app/views/dashboard/widget.py`. Project ids must be the owner's active projects (FR-012). The 24-widget limit is checked under a row lock on the dashboard and returns `widget_limit` (FR-005; `Dashboard.widget_count`). `revision` starts at 1 and increments on each save (data-model.md `DashboardWidget.revision`).
- [X] T039 [US1] Implement `PUT workspaces/{slug}/dashboards/{id}/layout/` in `widget.py`: bulk move and resize on the 12-column grid (data-model.md `DashboardWidget.layout`). Layout-only changes do not bump `revision` (contracts/dashboards-api.md §3).
- [X] T040 [US1] Implement `GET workspaces/{slug}/dashboards/{id}/data/` in `apps/api/plane/app/views/dashboard/data.py`. It applies the viewer's query parameters over `Dashboard.filter_defaults`, uses visibility, widget_query and precompute, and returns `results`, `hidden_project_count`, `empty_reason`, `computed_at` and `cached` (contracts/dashboards-api.md §4, FR-013).
- [X] T041 [US1] Implement `GET workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/csv/` in `apps/api/plane/app/views/dashboard/data.py`: one row per work item behind the chart, with columns id, title, state, assignee and due date (FR-009, FR-014). Add the endpoint to `contracts/dashboards-api.md` §4 (D3).
- [X] T042 [US1] Add the "Dashboards" sidebar item behind the `dashboards` flag in `apps/web/components/workspace/sidebar/helper.tsx`, using the settings endpoint from T023 (FR-048)
- [X] T043 [US1] Add the dashboard routes to `apps/web/app/routes/core.ts`, and create `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` (list), `[dashboardId]/layout.tsx` and `[dashboardId]/page.tsx` (grid view and edit, with the empty-grid explanation from US1 scenario 1)
- [X] T044 [US1] Create the grid component `apps/web/components/dashboards/dashboard-grid.tsx` on react-grid-layout with 12 columns, movable and resizable widgets, saved through the layout endpoint (FR-005)
- [X] T045 [US1] Create `apps/web/components/dashboards/widget-card.tsx` and `apps/web/components/dashboards/widget-editor.tsx` for Plane-data widgets: project multi-select from the owner's projects (FR-012), measure, group-by, widget filters, table columns, and charts from `@plane/blocks/charts/*` (FR-010, FR-011)
- [X] T046 [US1] Create `apps/web/components/dashboards/empty-states.tsx`: empty grid explanation, the `no_visible_projects` message (not zero), the `projects_archived` notice for editors, and the "N projects hidden" notice
- [X] T047 [US1] Add a "View as table" toggle and "Download CSV" to `widget-card.tsx` (FR-014, FR-009)
- [X] T048 [US1] Create `apps/web/components/dashboards/filter-bar.tsx` for date range, priority, label and assignee. Owner and editor can save defaults. Other viewers' changes are personal, stored client-side per user and dashboard (D4, FR-006).
- [X] T049 [US1] Implement drill-in in `widget-card.tsx`: clicking a bar or slice opens the filtered work-item list in the app (FR-015). Drill-in is not rendered on public surfaces.
- [X] T050 [US1] Add English strings for US1 UI to `packages/i18n/src/locales/en/dashboards.json`
- [X] T051 [US1] Add component tests for the widget editor and the filter store using the `apps/web` test runner (check `apps/web/package.json` for its command)

**Checkpoint**: US1 is functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Co-edit and share dashboards (Priority: P1)

**Goal**: The owner adds editors and viewers, sets access to Private, Specific people or Workspace, transfers ownership, duplicates, and deletes. Edits to the same widget resolve as last save wins with a notice.

**Independent Test**: As owner, add an editor, share with a guest and set access to Workspace. Verify each person's access against the permissions table. As a viewer, duplicate the dashboard and check that the copy is owned by the viewer and has every widget.

### Tests for User Story 2

- [X] T052 [P] [US2] Contract tests for the permissions matrix on sharing and access in `apps/api/plane/tests/contract/app/test_dashboard_sharing_app.py`: editor add and remove, viewer add and remove, editors cannot change access (403), guests cannot be editors, private dashboards are hidden (404), workspace dashboards visible to guests
- [X] T053 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_duplicate_app.py`: the copy is owned by the caller with all widgets, layout and filter defaults, no digests or shares, `public_enabled` false; transfer is allowed to admin or member only and refused for guests
- [X] T054 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_conflict_app.py`: a removed editor is refused on the next request (FR-043), and a stale `base_revision` still saves and returns the `conflict` block

### Implementation for User Story 2

- [X] T055 [US2] Implement `PUT` and `GET workspaces/{slug}/dashboards/{id}/shares/` in `apps/api/plane/app/views/dashboard/base.py`. Editors must be admin or member; viewers may be member or guest (FR-003, FR-004, FR-043). Cite `DashboardShare.user`, `DashboardShare.role`.
- [X] T056 [US2] Add access changes to PATCH in `base.py`: owner or workspace admin only, using the `Dashboard.access` enum (FR-003, FR-042)
- [X] T057 [US2] Implement `apps/api/plane/services/dashboard/duplicate.py` and `POST workspaces/{slug}/dashboards/{id}/duplicate/` (research R14, FR-007). Copy widgets with new ids and `revision` 1. Reset `Dashboard.public_enabled` to false and `Dashboard.public_epoch` to 0. Do not copy digests or shares.
- [X] T058 [US2] Implement `POST workspaces/{slug}/dashboards/{id}/transfer/` in `base.py`: owner or workspace admin; the target must be an admin or member. Changes `Dashboard.owner` (FR-002).
- [X] T059 [US2] Implement soft delete in `DELETE workspaces/{slug}/dashboards/{id}/` in `base.py`: owner or workspace admin. Cascades to widgets, shares and digests, and digests stop at once (FR-044).
- [X] T060 [US2] Record activity for dashboard create, delete and share changes through `apps/api/plane/services/dashboard/activity.py` (FR-044)
- [X] T061 [US2] Return the `conflict: {widget_changed_since_open, updated_by}` block on widget PATCH when `base_revision` differs, and let the save proceed (research R11). Uses `DashboardWidget.last_updated_by` and `DashboardWidget.revision`. Edit `apps/api/plane/app/views/dashboard/widget.py`.
- [X] T062 [US2] Create `apps/web/components/dashboards/sharing-dialog.tsx`: access selector (Private, Specific people, Workspace), editor picker (admin or member), viewer picker (member or guest)
- [X] T063 [US2] Create `apps/web/components/dashboards/dashboard-actions.tsx` with Duplicate, Transfer ownership and Delete (with confirm)
- [X] T064 [US2] Show the widget-changed notice in `widget-editor.tsx` when PATCH returns `conflict` (edge case, research R11)
- [X] T065 [US2] Add English strings for sharing and actions to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Scheduled digests to members and external recipients (Priority: P2)

**Goal**: An editor schedules a digest of a dashboard to workspace members and up to 20 external addresses. Each recipient gets their own email with the owner's snapshot: a PNG per widget, numbers inline, and a CSV per table. Send now is available, with a 5-minute limit.

**Independent Test**: Create a digest for two minutes ahead with one member and one external address. Both receive an email within two minutes that shows the owner's view. Then press Send now and confirm an immediate email.

**Cross-story note**: this story creates the read-only public data endpoint and render page (D6). US5 extends them.

### Tests for User Story 3

- [X] T066 [P] [US3] Unit tests for schedule math in `apps/api/plane/tests/unit/services/dashboard/test_digest_schedule.py`: daily, weekly and monthly; a time zone of Europe/Warsaw; a DST gap runs at the first valid instant; a DST fold runs once; `next_run_at` is UTC and `next_run_local` is in the dashboard's time zone (research R7)
- [X] T067 [P] [US3] Unit tests for dispatch in `apps/api/plane/tests/unit/bgtasks/test_dashboard_digest_task.py` with mocks: skips when the owner is inactive, skips and records `skipped_no_widgets` when there are no widgets, advances `next_run_at` in the same transaction, and uses `SKIP LOCKED`
- [X] T068 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_digest_app.py`: 6th digest refused with `digest_limit`; 21 external addresses refused with `external_recipient_limit`; Send now returns 202; a second send within 5 minutes returns 429 `manual_send_rate_limited`
- [X] T069 [P] [US3] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_unsubscribe_space.py`: unsubscribe affects only that digest, is idempotent, reveals nothing for an unknown token, and the public data endpoint accepts a render token but rejects a tampered one

### Implementation for User Story 3

- [X] T070 [US3] Implement schedule math in `apps/api/plane/services/dashboard/digest.py` with stdlib `zoneinfo` (research R7). Inputs `DashboardDigest.frequency`, `DashboardDigest.weekdays`, `DashboardDigest.day_of_month`, `DashboardDigest.local_time`, `DashboardDigest.time_zone`. Output `DashboardDigest.next_run_at`.
- [X] T071 [US3] Implement `apps/api/plane/services/dashboard/snapshot.py`: builds the owner snapshot once per run with a new `run_id`, using the owner's visible projects at send time (contracts/digest-and-metrics.md §2 step 1, D5)
- [X] T072 [US3] Implement `apps/api/plane/services/dashboard/csv.py`: work-item CSV (id, title, state, assignee, due date) for Plane-data widgets (FR-014), and table CSV of up to 50 rows (FR-027)
- [X] T073 [US3] Implement `apps/api/plane/services/dashboard/render.py`: the renderer client for `POST /render/widgets` using a render token (contracts/digest-and-metrics.md §3). Store PNG and CSV files in S3 under `dashboards/digests/{digest_id}/{run_id}/`. If the attachments exceed 10 MB, link them with signed URLs valid for 7 days (contracts/digest-and-metrics.md §4).
- [X] T074 [US3] Implement the public read-only data endpoint `GET /api/public/dashboards/{token}/` in `apps/api/plane/space/views/dashboard.py`, accepting render-salt tokens (D8). Use the public serializer in `apps/api/plane/space/serializers/dashboard.py`: no titles, emails or contact details; table shows `row_count` only; external shows `status` only.
- [X] T075 [US3] Create the read-only render page in `apps/space/app/dashboards/` for `/public/dashboards/:token?theme=light&render=1`, with a `data-widget-ready="true"` attribute per widget. Register the route in `apps/space/app/routes.ts`. US5 reuses this page (D6).
- [X] T076 [US3] Implement the renderer service in `apps/digest-renderer/`: `POST /render/widgets` with bearer auth from `DASHBOARD_RENDERER_TOKEN`, headless Chromium through Playwright, element screenshot at device scale factor 2, 60 s timeout, browser recycled after 50 renders, at most 4 concurrent pages, no request bodies logged (contracts/digest-and-metrics.md §3)
- [X] T077 [US3] Accept render-salt tokens in `apps/api/plane/services/dashboard/tokens.py` and check the epoch on each call. Record the acceptance in `contracts/public-and-embed.md` §1 (D8).
- [X] T078 [US3] Create email templates `apps/api/templates/emails/dashboards/digest.html` and `digest.txt`: light theme, PNG via `cid:`, numbers inline, "no-data" notice for failed PNGs, per-recipient unsubscribe footer, no recipient list (contracts/digest-and-metrics.md §4, FR-027, FR-028)
- [X] T079 [US3] Implement `send_dashboard_digest(digest_id, trigger, scheduled_for=None)` in `apps/api/plane/bgtasks/dashboard_digest_task.py`. Build the snapshot once, then send one email per active recipient. Set `From` from `WorkspaceDashboardSettings.digest_sender_name` with `DEFAULT_FROM_EMAIL` (FR-031), and add `List-Unsubscribe` headers (FR-030). Skip `DashboardDigestRecipient.unsubscribed_at` and `bounced_at`. Set `DashboardDigest.last_run_status`. A single failed render adds a text notice. If every render fails, the run fails and retries once after 2 minutes.
- [X] T080 [US3] Implement `dispatch_due_digests` in `dashboard_digest_task.py`: select due enabled digests with `FOR UPDATE SKIP LOCKED` and limit 200. Skip and notify admins when the owner is gone. Mark `skipped_no_widgets` when there are no widgets. Advance `next_run_at` in the same transaction as the queueing (contracts/digest-and-metrics.md §1).
- [X] T081 [US3] Add the beat entry for `dispatch_due_digests` every minute in `apps/api/plane/celery.py`
- [X] T082 [US3] Implement digest CRUD and `POST .../digests/{digest_id}/send-now/` in `apps/api/plane/app/views/dashboard/digest.py`. Owner and editor only. The 5-digest limit is checked under a row lock on the dashboard. Send-now uses a cache lock and `DashboardDigest.last_manual_send_at` for the 5-minute limit, returning 429. The default subject follows the Assumptions: "{dashboard name} – {send date}" (data-model.md `DashboardDigest.subject`).
- [X] T083 [US3] Add digest and recipient serializers in `apps/api/plane/app/serializers/dashboard.py`. External addresses are visible to editors only. Limit 20 external addresses per digest (FR-026; `DashboardDigestRecipient.is_external`, `DashboardDigestRecipient.email`, `DashboardDigestRecipient.member`).
- [X] T084 [US3] Implement the unsubscribe page `apps/space/app/routes.ts` plus `apps/space/app/dashboards/unsubscribe` at `GET /public/dashboards/unsubscribe/:token`, and `POST /api/public/dashboards/unsubscribe/{token}/` in `apps/api/plane/space/views/dashboard.py`. It is per digest and per recipient, has no login, is idempotent, and reveals no dashboard, email or workspace name (contracts/public-and-embed.md §5, FR-030).
- [X] T085 [US3] Record digest created, deleted and sent activity with trigger and recipient count through `activity.py` (FR-032). No recipient addresses.
- [X] T086 [US3] Implement `GET workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/png/` in `apps/api/plane/app/views/dashboard/data.py`, rendered through the renderer (FR-009, FR-014). Add the endpoint to `contracts/dashboards-api.md` §4 (D3).
- [X] T087 [US3] Create `apps/web/components/dashboards/digest-dialog.tsx` and `digest-list.tsx`: frequency, time, time zone, subject, member picker and up to 20 external emails, next run in the time zone, the reason for `skipped_no_widgets`, and Send now with the rate-limit message
- [X] T088 [US3] Add English strings for digests to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 to US3 work independently, and the renderer runs in the local stack.

---

## Phase 6: User Story 4 - External metric widgets (Priority: P2)

**Goal**: An editor adds a widget showing one number from an external HTTP(S) endpoint, tests the connection, sets the JSON path and refresh interval, and keeps the last good value when a fetch fails. Viewers never see the header.

**Independent Test**: Point a metric widget at a JSON endpoint that needs a token header. Use Test connection, set the JSON path and confirm the number. Make the endpoint fail and confirm the last value stays with a warning badge.

### Tests for User Story 4

- [X] T089 [P] [US4] Unit tests for URL rules in `apps/api/plane/tests/unit/services/dashboard/test_metric_url_rules.py` with a fake resolver: scheme, localhost, internal sources, re-validation on each redirect, and the 5-redirect cap (FR-018 to FR-020)
- [X] T090 [P] [US4] Unit tests for JSON path extraction in `apps/api/plane/tests/unit/services/dashboard/test_metric_json_path.py`: non-number, boolean, string and missing path produce the error codes from contracts/digest-and-metrics.md §5
- [X] T091 [P] [US4] Unit tests for header encryption in `apps/api/plane/tests/unit/services/dashboard/test_secrets.py`: round trip, and decryption failure gives `header_unreadable`
- [X] T092 [P] [US4] Unit tests for `fetch_metric_widget` in `apps/api/plane/tests/unit/bgtasks/test_dashboard_metric_task.py` with a mocked fetch: 10 s timeout, 1 MB cap, last good value kept on failure, error sample stored with a 4 KB excerpt
- [X] T093 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_external_app.py`: test-connection responses and error codes, the header never appears in viewer or duplicate responses, saves refused for `http` schemes other than allowed, and `instance_disabled` when the instance switch is off

### Implementation for User Story 4

- [X] T094 [US4] Implement `apps/api/plane/services/dashboard/secrets.py`: Fernet with a key derived from `SECRET_KEY` by HKDF with salt `plane.dashboard.header` (research R6). Stores `DashboardWidget.config.header_value_ciphertext`.
- [X] T095 [US4] Implement `apps/api/plane/services/dashboard/metrics.py`: URL validation on save and on every redirect (data-model.md `DashboardWidget.config.url`), through `validate_url` and `resolve_and_validate` in `apps/api/plane/utils/ip_address.py`. Fetch through `pinned_fetch_following_redirects` with a 10 s timeout, `read_capped_body` at 1 MB, and at most 5 redirects. Extract the number at `DashboardWidget.config.json_path`. Update `DashboardWidget.config.last_good_value`, `last_good_at`, `last_error` and `next_fetch_at`, following `DashboardWidget.config.refresh_minutes`.
- [X] T096 [US4] Extend `apps/api/plane/app/views/dashboard/widget.py` for external metric widgets: `DashboardWidget.config.header_name`, and `header_value`, where omitted keeps the saved value and an empty string clears it. Return `has_header_value` only. `refresh_minutes` uses the enum (FR-016, FR-024). `unit` is `DashboardWidget.config.unit`.
- [X] T097 [US4] Implement `apps/api/plane/app/views/dashboard/external.py`: `POST .../widgets/{widget_id}/test-connection/` (owner and editor, one fetch, `persist=False`, 200 or 422 with the codes in contracts/dashboards-api.md §4) and `GET .../widgets/{widget_id}/sparkline/` (last 7 days, `ok` only, max 200 points). Test connection never echoes the header (FR-017).
- [X] T098 [US4] Implement `dispatch_due_metric_fetches` and `fetch_metric_widget` in `apps/api/plane/bgtasks/dashboard_metric_task.py`. Select with `FOR UPDATE SKIP LOCKED`. Write `DashboardMetricSample` rows with `status`, `value`, `status_code` and `response_excerpt` (4 KB cap). The header is never logged.
- [X] T099 [US4] Add beat entries in `apps/api/plane/celery.py`: `dispatch_due_metric_fetches` every minute and `prune_metric_samples` daily at 04:00 UTC. Implement `prune_metric_samples` in `apps/api/plane/bgtasks/dashboard_precompute_task.py`, removing samples older than 7 days (FR-023).
- [X] T100 [US4] Enforce `ENABLE_EXTERNAL_METRIC_WIDGETS` and return 403 `instance_disabled` on external widget create and test-connection, in `widget.py` and `external.py`
- [X] T101 [US4] Make duplicate copy the header ciphertext and never return the value. Edit `apps/api/plane/services/dashboard/duplicate.py` (FR-024, research R14).
- [X] T102 [US4] Return the viewer shape `{value, unit, status, sparkline}` for external widgets, with `last_error` for the badge tooltip. Make sure no read-only response carries the header name or value. Edit `apps/api/plane/app/serializers/dashboard.py` and `data.py`.
- [X] T103 [US4] Create `apps/web/components/dashboards/external-metric-editor.tsx`: URL, header name and value (masked as "saved" after save), JSON path, unit, refresh of 5, 15 or 60 minutes, and Test connection with status and 4 KB excerpt (FR-017, SC-009)
- [X] T104 [US4] Add the external-metric card in `apps/web/components/dashboards/widget-card.tsx`: the number, sparkline, and warning badge with a tooltip showing status and excerpt (FR-022)
- [X] T105 [US4] Add the "Internal sources" section under the dashboard settings in the workspace settings routes, backed by the settings endpoint from T023 (FR-020, FR-046)
- [X] T106 [US4] Add English strings for external metrics to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 to US4 work independently.

---

## Phase 7: User Story 5 - Public page and embedded dashboards (Priority: P3)

**Goal**: The owner or a workspace admin turns on public access. Owners and editors copy a public link or an embed code. Visitors see read-only charts and totals with no titles, comments or contacts. Rotate and turn-off invalidate every link and embed.

**Independent Test**: Turn on public access, copy the embed code and open it in a page with no Plane login. Charts and totals show, with no titles, comments or contacts. Turn access off and confirm the embed shows unavailable.

### Tests for User Story 5

- [X] T107 [P] [US5] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_public_data_space.py`: the SC-006 scan of every public JSON response for work-item titles, comments and emails; a `format=csv` request is not accepted; tables show `row_count` only; PNG only
- [X] T108 [P] [US5] Contract tests in `apps/api/plane/tests/contract/space/test_dashboard_public_epoch_space.py`: rotate, turn-off, turn-on-again, 365-day expiry, tampered token, and workspace-disallowed. Each case gives `dashboard_unavailable` with no data.
- [X] T109 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_public_app.py`: on, off, rotate, links and embed codes, with the permission matrix and `instance_disabled` and `workspace_disabled` codes
- [X] T110 [P] [US5] Test in `apps/api/plane/tests/contract/space/test_dashboard_embed_frame_space.py`: only `/embed/dashboards/*` sends `frame-ancestors *`, and other space routes keep their existing policy

### Implementation for User Story 5

- [X] T111 [US5] Implement `apps/api/plane/app/views/dashboard/public.py`: `POST .../public/` (on or off, with `Dashboard.public_epoch` incremented, and the instance and workspace check through `WorkspaceDashboardSettings.public_dashboards_allowed`), `POST .../public/rotate/`, `GET .../public/links/` (owner and editor), and `POST .../public/embed-codes/` (owner and editor, `expires_at` = issued + 365 days). Uses `Dashboard.public_enabled` and `Dashboard.public_epoch` (contracts/dashboards-api.md §5, FR-033 to FR-040).
- [X] T112 [US5] Extend the public data endpoint in `apps/api/plane/space/views/dashboard.py` to accept public and embed tokens. Add the PNG endpoint `.../widgets/{widget_id}/png/`. Failures return 404 `dashboard_unavailable` with no hint of which check failed. Data responses send `Cache-Control: private, no-store`, and HTML sends `max-age=60` (contracts/public-and-embed.md §2 to §3).
- [X] T113 [US5] Confirm the public serializer in `apps/api/plane/space/serializers/dashboard.py` returns no titles, emails or contact details, and external widgets return `status` only (FR-035, FR-036, FR-037)
- [X] T114 [US5] Create the public page and embed routes in `apps/space/app/routes.ts` (`/public/dashboards/:token` and `/embed/dashboards/:token`), the shells in `apps/space/app/dashboards/`, and the read-only store in `apps/space/store/dashboards/`. Read-only with no controls, and the unavailable message "This dashboard is unavailable."
- [X] T115 [US5] Send `Content-Security-Policy: frame-ancestors *` only on the embed route, leaving other space routes unchanged (contracts/public-and-embed.md §4)
- [X] T116 [US5] Create `apps/web/components/dashboards/public-access-dialog.tsx`: toggle, copy public link and embed code (owner and editor), rotate, and the reason shown when the instance or workspace disallows public dashboards (FR-033, FR-034, US5 scenario 8)
- [X] T117 [US5] Add English strings for public access to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: US1 to US5 work independently.

---

## Phase 8: User Story 6 - Presentation mode (Priority: P3)

**Goal**: Anyone who can view a dashboard can open it full screen, with navigation hidden and data refreshing every 5 minutes.

**Independent Test**: Open a dashboard in presentation mode, confirm navigation is hidden, and confirm the figures refresh within 5 minutes of a source change.

- [X] T118 [P] [US6] Component test in `apps/web/components/dashboards/__tests__/presentation-mode.test.tsx`: navigation hidden, data refreshes every 5 minutes, exit returns to the normal view with the viewer's own filters
- [X] T119 [US6] Create `apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/present/page.tsx`: full screen, navigation hidden, refresh every 5 minutes, personal filters kept (FR-008, research R13)
- [X] T120 [US6] Add a "Present" action for all viewers in `apps/web/components/dashboards/dashboard-actions.tsx` (permissions table)
- [X] T121 [US6] Add English strings for presentation mode to `packages/i18n/src/locales/en/dashboards.json`

**Checkpoint**: All six stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Scheduled jobs that remain, cross-story rules, localisation, observability, and the verification gates.

- [X] T122 [P] Add the beat entry for `precompute_owner_views` every 5 minutes in `apps/api/plane/celery.py`, implemented in `apps/api/plane/bgtasks/dashboard_precompute_task.py`. It fills the owner-view cache for active dashboards, those with public access on, and those with an enabled digest (research R3).
- [X] T123 [P] Add the beat entry for `delete_digest_artifacts` daily at 04:30 UTC in `apps/api/plane/celery.py`, implemented in `dashboard_digest_task.py`, deleting artifacts older than 30 days (contracts/digest-and-metrics.md §6)
- [X] T124 Handle the owner leaving or being removed from the workspace: digests stop, public page and embeds show unavailable, admins are notified (spec Edge Cases and Assumptions). Implement in `apps/api/plane/services/dashboard/access.py` and hook into workspace member removal. Add a contract test in `apps/api/plane/tests/contract/app/test_dashboard_owner_removed_app.py`.
- [X] T125 [P] Add observability: structured logs and metrics per contracts/digest-and-metrics.md §7. Add `apps/api/plane/tests/unit/services/dashboard/test_logging_redaction.py` to verify no tokens, header names or values, addresses or work-item titles appear in logs.
- [X] T126 Add the renderer integration test in `apps/digest-renderer/tests/test_render_widgets.py`. Add the renderer to `docker-compose-test.yml`. Check the image size and memory-per-render budget (research R8 risk).
- [X] T127 Add the `dashboards` namespace to every locale in `packages/i18n/src/locales/*/dashboards.json` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`
- [X] T128 Check that every new `.py`, `.ts` and `.tsx` file has the COPYRIGHT header (`COPYRIGHT_CHECK.md`)
- [X] T129 Run the backend dashboard suite with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard`, then the full suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`
- [X] T130 Run repo checks: `pnpm check`, `pnpm check:lint`, `pnpm check:types`, and `cd apps/api && uv run ruff check .`
- [X] T131 Confirm `apps/api/migrations_lockfile.txt` matches the migration graph (`migration-check.yml` rule, AGENTS.md)
- [ ] T132 Privacy review gate: digest CSVs sent to external recipients include work-item titles (spec Assumptions, research §4 item 2). Record the sign-off in `specs/001-workspace-dashboards/research.md` §4 before beta. **Needs a human reviewer; code can merge without it, beta cannot ship without it.**
- [X] T133 Document in the release notes that rotating `SECRET_KEY` makes stored header values unreadable, and that editors must re-enter them (research R6 open item)
- [ ] T134 Walk through quickstart.md scenarios V1 to V9 against the local stack and record the results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: depends on Foundational. This is the MVP.
- **US2 (Phase 4)**: depends on US1 (dashboard and widget endpoints). Independent of US3 to US6.
- **US3 (Phase 5)**: depends on US1 and US2, and on the renderer from Setup (T002, T076).
- **US4 (Phase 6)**: depends on US1 (widget endpoints), and on Foundational (secrets, settings). Independent of US2, US3, US5.
- **US5 (Phase 7)**: depends on US3 (T074, T075, T077: read-only route and render page) and US1 (data).
- **US6 (Phase 8)**: depends on US1 only.
- **Polish (Phase 9)**: depends on the stories it covers. T122 to T123 can follow US3 and US4. T127 to T134 wait until all stories land.

### Within Each User Story

- Tests are written with their implementation and must pass before the checkpoint.
- Models (Phase 2) before services, services before views, views before frontend.
- Each story ends with its checkpoint, which is the point to validate it independently.

### Parallel Opportunities

- Setup: T002 to T008 can run in parallel (different files).
- Foundational: T019, T020, T021, T022, T025, T026 and T027 can run in parallel after the models (T009 to T018) are done.
- Within each story: all test tasks marked [P] can run in parallel.
- Across stories: once Foundational and US1 are done, US2, US4 and US6 can proceed in parallel. US3 waits for US2. US5 waits for US3.

---

## Parallel Example: User Story 1

```bash
# Tests for US1, in parallel:
Task: "Unit tests for visibility intersection in apps/api/plane/tests/unit/services/dashboard/test_visibility.py"
Task: "Unit tests for widget query in apps/api/plane/tests/unit/services/dashboard/test_widget_query.py"
Task: "Contract tests for dashboard base in apps/api/plane/tests/contract/app/test_dashboard_base_app.py"

# Backend services for US1, after the tests exist:
Task: "visibility.py in apps/api/plane/services/dashboard/visibility.py"
Task: "precompute.py in apps/api/plane/services/dashboard/precompute.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1
4. **Stop and validate** against US1's independent test and quickstart V1 to V2
5. Demo: a dashboard of project-scoped charts, with the hidden-project notice

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: MVP
3. US2: co-edit and share
4. US3: digests (needs the renderer container running)
5. US4: external metrics
6. US5: public page and embeds (privacy review gate T132 applies before beta)
7. US6: presentation mode
8. Polish

---

## Notes

- [P] tasks touch different files and have no dependency on each other
- [Story] labels map each task to a spec user story for traceability
- Every constrained data-model field is cited in at least one implementing task (T009 to T016 and the story tasks that use them)
- Each story is independently completable and testable at its checkpoint
- Commit after each task or logical group, following repo conventions
- Digest CSVs to external recipients are the main privacy risk (T132)
