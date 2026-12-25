# Tasks: Workspace dashboards

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md) and [quickstart.md](quickstart.md).

## Format and path conventions

Paths start at repository root. New paths are proposed. [P] marks independent work within the indicated batch. Apply COPYRIGHT.txt to new Python and TypeScript files. Use strict types, catalog and workspace dependencies, Propel primitives and Blocks subpaths. Include unit coverage for each implementation and localize UI as it lands. Field citations use the record and field descriptions from the model table, including its grouped fields.

## Phase 1 — Setup

- [ ] T001 Prepare the disposable stack, two workspaces, test clock, HTTP and SMTP fixtures and proxy following specs/001-workspace-dashboards/quickstart.md and docker-compose-local.yml.
- [X] T002 [P] Add Pillow via the required uv version in apps/api/pyproject.toml and apps/api/uv.lock and package a licensed Unicode font with its license under apps/api/plane/app/services/dashboards/fonts/.
- [X] T003 [P] Define separate authenticated, aggregate-only and job DTOs, discriminated widget configurations, capabilities and error responses in packages/types/src/dashboards.ts and export from packages/types/src/index.ts per contracts/api.md.

## Phase 2 — Foundation

Complete this phase before any story. Start empty with workspace access off.

- [X] T004 [P] Create shared membership, project, issue and clock fixtures from quickstart scenarios 1–2 in apps/api/plane/tests/dashboards/conftest.py.
- [X] T005 [P] Define BaseModel records, checks, relationships and indexes in apps/api/plane/db/models/dashboard.py per data-model.md (Dashboard.workspace, Dashboard.owner, Dashboard.guest-copy exception, Dashboard.name, Dashboard.description, Dashboard.icon or emoji, Dashboard.audience, Dashboard.defaults, Dashboard.revision, Dashboard.last_opened_at, DashboardMember.dashboard, DashboardMember.user, DashboardMember.role, Widget.dashboard, Widget.title, Widget.kind, Widget.x, Widget.y, Widget.w, Widget.h, Widget.config, Widget.revision, Widget.created_by, Widget.updated_by, WidgetProject.widget, WidgetProject.project).
- [X] T006 [P] Define settings, approved destinations and retained audit records in apps/api/plane/db/models/dashboard_settings.py per data-model.md (DashboardSettings.workspace, DashboardSettings.availability, DashboardSettings.sender display name, DashboardSettings.allow_public, DashboardSettings.public epoch, DashboardSettings.data and permission versions, DashboardSettings.approved hostname or CIDR, Activity.workspace, Activity.actor, Activity.dashboard UUID, Activity.event, Activity.time, Activity.safe change summary).
- [X] T007 Register records in apps/api/plane/db/models/__init__.py and generate the foundation migration in apps/api/plane/db/migrations/ with uv run python manage.py makemigrations db -n dashboard_foundation. Verify generated apps/api/migrations_lockfile.txt. Repeat this procedure with distinct names for each subsequent schema task.
- [X] T008 Implement live availability, membership, capability and owner eligibility checks including guest-copy rights, metadata-only admin management and suspension in apps/api/plane/app/services/dashboards/policy.py.
- [X] T009 [P] Wire workspace feature controls and live instance configuration in apps/api/plane/license/urls.py and apps/api/plane/app/views/dashboard_settings.py per data-model.md (InstanceConfiguration.public and external switches, InstanceConfiguration.public epoch). Implement admin settings GET/PATCH, sender, public gates and irreversible disable epochs.
- [X] T010 Add instance switches in apps/admin/components/dashboards/settings.tsx and workspace controls in apps/web/components/dashboards/settings.tsx, registering each in the respective settings navigation.
- [X] T011 Register workspace routes in apps/api/plane/app/urls/dashboard.py and apps/api/plane/app/urls/__init__.py. Implement common scoped lookup, CSRF, throttling, revision conflicts, atomic parent locks, safe errors and activity writes in apps/api/plane/app/views/dashboard_base.py per contracts/api.md.

## Phase 3 — US1 Build a reusable regional report (P1, MVP)

**Goal** Save and collaboratively maintain an accurate private report.

**Independent test** Run quickstart scenario 1. Verify two open and one completed high-or-higher items, one overdue item, oldest-open ordering, persisted editor changes and denied sharing by the editor.

### Tests

- [X] T012 [P] [US1] Cover list/detail, access, transfer, choices, widgets, layout, settings and results contracts including concurrent limits, stale revisions, invalid IDs and private admin denial in apps/api/plane/tests/dashboards/test_builder.py.
- [X] T013 [P] [US1] Verify query schema semantics, guest predicates, multi-valued joins, empty cycles, local dates and revocation during reads in apps/api/plane/tests/dashboards/test_calculations.py.
- [X] T014 [P] [US1] Exercise creator, editor, grid keyboard controls, failed saves and reloads in apps/web/components/dashboards/builder.test.tsx.

### Implementation

- [X] T015 [US1] Validate metadata, access replacements, defaults, scoped project choices, typed widget predicates, axes, table options and complete nonoverlapping layouts in apps/api/plane/app/serializers/dashboard.py using data-model.md Query schema and Widget.config.
- [X] T016 [US1] Implement paginated CRUD, all audiences, editor grants, owner choices, transfer and deletion in apps/api/plane/app/views/dashboard.py. Audit changes, re-evaluate successor scope, invalidate revisions and provide transactional cancellation and asynchronous purge handling.
- [X] T017 [US1] Implement widget CRUD and atomic layout replacement with collection checks and revision advances in apps/api/plane/app/views/dashboard_widgets.py.
- [X] T018 [P] [US1] Build reader-scoped Issue.issue_objects queries with project and guest predicates before filtering, default merging, local boundaries, urgency and overdue logic in apps/api/plane/app/services/dashboards/query.py per data-model.md (Workspace.timezone, Dashboard.defaults, Widget.config).
- [X] T019 [US1] Batch compatible counts, estimates, cycle progress, all FR-09 groups, chronological throughput and stable limited tables in apps/api/plane/app/services/dashboards/calculate.py. Return typed empty and isolated failure states.
- [X] T020 [US1] Serve results POST under a consistent snapshot with server-selected reader, final permission recheck and authenticated opening timestamps in apps/api/plane/app/views/dashboard_results.py.
- [X] T021 [P] [US1] Implement typed API calls and MobX state for list, details, revisions, capabilities, pending changes and late-response rejection in apps/web/services/dashboard.service.ts and apps/web/store/dashboard.store.ts. Register with the root store.
- [X] T022 [P] [US1] Export accessible Recharts Number, Bar, Line, Pie/Donut and Table views with status states from packages/blocks/src/dashboards/index.tsx through packages/blocks/package.json.
- [X] T023 [US1] Wire gated sidebar, list, creation, appearance, detail and management-by-ID routes in apps/web/app/routes.ts and apps/web/app/(all)/[workspaceSlug]/dashboards/page.tsx. Expose sharing, transfer and deletion by capability.
- [X] T024 [US1] Connect owner choices, metrics, axes, predicates, sorting, columns, saved defaults and widget CRUD in apps/web/components/dashboards/builder.tsx.
- [X] T025 [US1] Render one dashboard with CSS grid, pragmatic drag-and-drop, keyboard resize, conflict recovery and persisted layout in apps/web/components/dashboards/grid.tsx.

## Phase 4 — US2 Read and adapt a report safely (P1)

**Goal** Preserve reader visibility through reuse, exploration and copying.

**Independent test** Run quickstart scenario 2 in both viewing orders. Each guest sees only their qualifying item across outputs. Check five-minute refresh, isolated filters, private copy and immediate access loss.

### Tests

- [X] T026 [P] [US2] Exercise duplicate, results, table, drill, PNG and CSV contracts across mixed scopes, bulk changes, cache races and seven-day warming boundaries in apps/api/plane/tests/dashboards/test_reader.py.
- [X] T027 [P] [US2] Test overlay reset, explicit default saves, presentation timers, stale responses and export contents in apps/web/components/dashboards/reader.test.tsx.

### Implementation

- [X] T028 [US2] Generate a reversible generation-trigger migration under apps/api/plane/db/migrations/ using makemigrations db --empty -n dashboard_generations and verify apps/api/migrations_lockfile.txt. Cover bulk issue, relation, project, membership, settings and configuration changes transactionally.
- [X] T029 [US2] Integrate Redis single-flight results into apps/api/plane/app/services/dashboards/cache.py and dashboard_results.py using every plan step 2 key dimension, bounded concurrency, successful results only, ten-minute maximum, live checks, retry and fail-closed version handling.
- [X] T030 [US2] Register ten-minute Beat warming in apps/api/plane/celery.py and apps/api/plane/bgtasks/dashboard_warm.py. Shard and deduplicate recent owner views, skip inactive parents and preserve opening times.
- [X] T031 [P] [US2] Implement atomic reader duplication, remapped IDs, private guest ownership, inert inaccessible references and lifecycle exclusions in apps/api/plane/app/services/dashboards/duplicate.py and expose POST duplicate in apps/api/plane/app/views/dashboard.py.
- [X] T032 [P] [US2] Implement shared Unicode light PNG rendering in apps/api/plane/app/services/dashboards/render.py and fresh scoped paginated table, validated group drill, formula-safe underlying CSV and PNG endpoints in apps/api/plane/app/views/dashboard_exports.py.
- [X] T033 [US2] Connect personal overlays, explicit save, private duplication and full-screen presentation with five-minute refresh and cleanup in apps/web/components/dashboards/reader.tsx.
- [X] T034 [US2] Wire bar/slice drill and all three menu actions in apps/web/components/dashboards/actions.tsx. Render private PNG via SVG/canvas from fresh authorized data and compare against server output.

## Phase 5 — US3 Email a consistent status report (P2)

**Goal** Deliver one saved owner snapshot to subscribed recipients.

**Independent test** Run quickstart scenario 4. Expect four individual matching messages within 120 seconds, then three after signed-out opt-out and Send now with unchanged next due.

### Tests

- [X] T035 [P] [US3] Cover schedule CRUD, manual UUIDs, unsubscribe GET/POST, DST, day 31, duplicates, concurrency, SMTP outcomes, transfer and deletion in apps/api/plane/tests/dashboards/test_digest.py.
- [X] T036 [P] [US3] Verify schedule validation, disclosure, self-only preview and manual send in apps/web/components/dashboards/digests.test.tsx.

### Implementation

- [X] T037 [US3] Define and migrate apps/api/plane/db/models/dashboard_digest.py per data-model.md (Digest.dashboard, Digest.creator, Digest.subject, Digest.local minute, Digest.IANA zone, Digest.daily/weekly/monthly, Digest.weekday set or day, Digest.revision, Digest.next_due, Digest.last_sent_at, Recipient.digest, Recipient.workspace user, Recipient.external email, OptOut.digest, OptOut.address).
- [X] T038 [US3] Add durable claims and migrate apps/api/plane/db/models/dashboard_delivery.py per data-model.md (Run.digest, Run.scheduled local date/time, Run.manual request UUID, Run.trigger, Run.owner, Run.revisions, Run.snapshot reference, Run.state, Run.count, Delivery.run, Delivery.address, Delivery.opaque unsubscribe ID, Delivery.attempt status, Delivery.timestamps).
- [X] T039 [US3] Compute zoneinfo calendar slots including gaps, folds and skipped days in apps/api/plane/app/services/dashboards/schedule.py. Implement digest CRUD and idempotent Send now in apps/api/plane/app/views/dashboard_digests.py.
- [X] T040 [P] [US3] Implement signed confirmation and persistent address-level opt-out in apps/api/plane/space/views/dashboard_unsubscribe.py and register the anonymous route in apps/api/plane/space/urls/__init__.py.
- [X] T041 [P] [US3] Build expiring private owner snapshots, inline values, per-widget light images and displayed Table CSVs in apps/api/plane/app/services/dashboards/report.py and apps/api/templates/emails/dashboard_digest.html.
- [X] T042 [US3] Register minute scans and isolated mail capacity in apps/api/plane/celery.py and apps/api/plane/bgtasks/dashboard_digest.py. Claim skip-locked slots, enqueue after commit and share dispatch with manual runs.
- [X] T043 [US3] Implement normalized deduplication, live subscription and owner checks before each multipart handoff, sender display, stale snapshot rebuild before first send, cancellation, purge, bounded retries, uncertain outcomes and safe run logs in apps/api/plane/app/services/dashboards/delivery.py.
- [X] T044 [US3] Connect schedule management, next/last send, subscriptions, recipient limits, owner disclosure at selection and sending, and sole-recipient preview guidance in apps/web/components/dashboards/digests.tsx.

## Phase 6 — US4 Publish a reversible summary (P2)

**Goal** Offer revocable anonymous aggregates through page and iframe.

**Independent test** Run quickstart scenario 5. Inspect signed-out content and files, rotate only the page, then disable each gate and verify immediate permanent denial of old grants.

### Tests

- [X] T045 [P] [US4] Test management, embed issuance, anonymous results and every file contract for restricted fields, rotation, parent mismatch, expiry, owner suspension and warmed revocation in apps/api/plane/tests/dashboards/test_publication.py.
- [X] T046 [P] [US4] Check SSR, hydration, labels, tooltips, menus and absent private controls in apps/space/components/dashboards/public.test.tsx.

### Implementation

- [X] T047 [US4] Define and migrate apps/api/plane/db/models/dashboard_publication.py per data-model.md (Publication.dashboard, Publication.active, Publication.anchor, Publication.generation, Publication.instance/workspace epochs, Embed.publication generation, Embed.random ID, Embed.issue and expiry times).
- [X] T048 [US4] Implement management GET, enable, disable, rotate and signed embed issuance in apps/api/plane/app/views/dashboard_publication.py. Audit changes and invalidate generations on deletion or owner suspension, preserving embeds on rotation.
- [X] T049 [US4] Project saved owner results through the contract allowlist before serialization or rendering in apps/api/plane/app/services/dashboards/public.py. Generate captions, anonymize categories and reduce tables to counts.
- [X] T050 [US4] Register page/embed data and table/CSV/PNG routes in apps/api/plane/space/urls/__init__.py and apps/api/plane/space/views/dashboard_public.py. Validate grants, parent and live gates before reuse and response, return generic 404 or private no-store, track anonymous opens and omit tokens from logs.
- [X] T051 [P] [US4] Add capability-aware publication, rotation, disable, copy URL and fresh iframe with expiry in apps/web/components/dashboards/publication.tsx.
- [X] T052 [US4] Register exact routes before catchalls in apps/space/app/routes.ts and render public-only SSR, hydration and aggregate actions in apps/space/components/dashboards/public.tsx with no-store and no-referrer.
- [ ] T053 [US4] Route issued anchor syntax and embeds through apps/proxy/Caddyfile.ce and apps/proxy/Caddyfile.aio.ce respecting /spaces, workspace collisions, log redaction and embed-only framing. Verify Confluence, Notion and Google Sites.

## Phase 7 — US5 Compare operational metrics with Plane work (P2)

**Goal** Add independently refreshed numeric sources across existing report channels.

**Independent test** Run quickstart scenario 3. Verify approval, masked selection, retained credentials, last-good warning, recovery and zero retrievals while disabled.

### Tests

- [X] T054 [P] [US5] Cover settings, test connection, widget edits, redirects, destination rechecks, budgets, masking, duplicate binding, interval claims, stale writes and disabled channels in apps/api/plane/tests/dashboards/test_sources.py.
- [X] T055 [P] [US5] Test picker, retained header operations, diagnostics by role and stale display in apps/web/components/dashboards/source.test.tsx.

### Implementation

- [X] T056 [US5] Define and migrate apps/api/plane/db/models/dashboard_source.py per data-model.md (ExternalSource.widget, ExternalSource.canonical URL/origin, ExternalSource.header name, ExternalSource.encrypted value and key version, ExternalSource.numeric path, ExternalSource.unit, ExternalSource.sparkline, ExternalSource.interval, ExternalSource.next_due, ExternalSource.status, ExternalSource.masked excerpt, ExternalSource.last success and value, Reading.source, Reading.configuration revision, Reading.sampled_at, Reading.value). Extend generation triggers to source changes.
- [X] T057 [US5] Implement self-managed-only normalized approval management in apps/api/plane/app/views/dashboard_settings.py and Settings → Dashboards → Internal sources in apps/web/components/dashboards/settings.tsx.
- [X] T058 [US5] Extend apps/api/plane/utils/url_security.py with opt-in pinned destination policy and implement apps/api/plane/app/services/dashboards/fetch.py per plan step 3 including all DNS answers, TLS, per-hop approval, redirect and header rules, wall deadline and both size caps.
- [X] T059 [US5] Implement versioned workspace/origin-bound encryption, retain/clear/replace, protected duplication, history reset and live switches in apps/api/plane/app/services/dashboards/source.py and apps/api/plane/app/services/dashboards/duplicate.py.
- [X] T060 [US5] Wire save, edit and one-shot source test in apps/api/plane/app/views/dashboard_sources.py and apps/api/plane/app/views/dashboard_widgets.py. Validate restricted numeric paths, mask before truncation, omit unsafe excerpts and restrict diagnostics to editors and owners.
- [X] T061 [US5] Register independent minute claims in apps/api/plane/celery.py and apps/api/plane/bgtasks/dashboard_source.py. Recheck before fetch and commit, reject obsolete writes, prune history and transition unavailable, stale and recovered readings.
- [X] T062 [US5] Integrate stored measurements without on-demand fetches into apps/api/plane/app/services/dashboards/calculate.py, report.py, public.py and apps/api/plane/app/views/dashboard_exports.py. Enforce disabled state across caches, mail and public projections and export only displayed measurements.
- [X] T063 [US5] Connect URL, protected header operations, test status, field picker, unit, interval and sparkline in apps/web/components/dashboards/source.tsx. Render safe warnings and privileged tooltips separately from shared numeric views in packages/blocks/src/dashboards/index.tsx.

## Phase 8 — Polish and cross-cutting concerns

- [X] T064 [P] Implement all FR-33 counters, pseudonymous weekly viewers, latency distributions, reuse, refresh and queue alerts in apps/api/plane/app/services/dashboards/metrics.py. Connect request and worker instrumentation and verify redaction and workspace activity in quickstart scenario 6.
- [X] T065 [P] Synchronize packages/i18n/src/locales/en/dashboards.json across every locale via the translate skill, verify namespace registration and run pnpm --filter=@plane/i18n sync:check.
- [X] T066 [P] Write building, digest and embedding help in docs/dashboards/building.md, docs/dashboards/digests.md and docs/dashboards/embedding.md including owner disclosure and revocation.
- [ ] T067 Run all functional scenarios and repository checks in specs/001-workspace-dashboards/quickstart.md including migration consistency, transfer, suspension, deletion with pending jobs, limit races and zero leakage across mixed viewing orders.
- [ ] T068 Implement and run the staging workload in apps/api/plane/tests/dashboards/load.py with browser timings per specs/001-workspace-dashboards/quickstart.md. Record SC-01–04 results, worker capacity, generation contention and concurrent mail load. Tune and repeat until thresholds pass.
- [ ] T069 Record SC-05 uncoached sessions and release gates in specs/001-workspace-dashboards/quickstart.md. Verify empty rollout, help readiness, plan.md Cloud and self-managed milestones and rollback that blocks queued jobs and revokes epochs while retaining definitions.

## Dependencies and execution order

Setup → foundation → US1 → US2 → {US3, US4} → US5 integration → polish. US3 and US4 share T032 rendering but can ship independently with Plane widgets. US5 transport can start after foundation. Complete channel integration after both P2 consumers exist. This order keeps specification numbering while moving scoped calculations into US1 for the builder acceptance test.

Within each phase start with contract and unit tests, then persist models, connect services and endpoints, integrate UI and run the independent test. Serialize migrations and edits to shared registries, Beat schedules and lockfiles. T009 can run alongside T008. T010 follows T009. T021 and T022 can start against T003 after foundation. Run T068 after instrumentation and functional checks.

## Parallel examples by story

| Story | Independent work |
|---|---|
| US1 | T012–T014 together, then T018 alongside T016 and T021 alongside T022 |
| US2 | T026 with T027, then T031 with T032 |
| US3 | T035 with T036, then T040 with T041 after T038 |
| US4 | T045 with T046, then T051 alongside T049 after T048 |
| US5 | T054 with T055, then prepare UI fixtures while transport is implemented |

## Implementation strategy

Deliver T001–T025 behind workspace availability as the builder MVP. Validate with two collaborators before enabling broader reading. Add US2 and verify mixed scopes before sharing calculation infrastructure with mail and publication. Exercise each P2 channel independently, then repeat each with external readings. Gate rollout on T064–T069.
