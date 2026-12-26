# Tasks: Workspace Dashboards, Scheduled Digests & Sharing

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/http.md) and [acceptance scenarios](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within a ready batch. Story numbers follow spec.md. Field references use snake_case for descriptive columns in the model table (e.g. sample_time means sample time). Apply the entire referenced row including its relationships, indexes and transitions. Use BaseModel, live uniqueness and copyright headers. Include unit coverage with each change per AGENTS.md and use the plan's pytest and Vitest suites. Register each new view in the corresponding URL module and each new model in apps/api/plane/db/models/__init__.py. For each schema task run uv run python manage.py makemigrations db -n with a descriptive name from apps/api and include generated apps/api/plane/db/migrations/ and apps/api/migrations_lockfile.txt together.

## Phase 1: Setup (Shared Infrastructure)

**Goal** Prepare the existing monorepo.

**Checkpoint** API, workers, Beat and all three browser apps start against empty dashboard storage.

- [X] T001 [P] Pin Pillow using uv 0.12.21 in apps/api/pyproject.toml and apps/api/uv.lock and package Unicode fonts in apps/api/plane/app/services/dashboards/fonts/ for worker and API rendering.
- [X] T002 [P] Prepare capture SMTP, controlled JSON responses and deterministic clocks per specs/001-workspace-dashboards/quickstart.md in apps/api/plane/tests/contract/dashboard_fixtures.py with two workspaces, overlapping project memberships and guest roles.
- [X] T003 Start the local stack per specs/001-workspace-dashboards/quickstart.md and verify service origins and worker connectivity in docker-compose-local.yml.

## Phase 2: Foundational (Blocking Prerequisites)

**Goal** Establish persistence, live authorization and shared interfaces before any story.

**Checkpoint** Disabled workspaces deny reads, writes and jobs while admins retain recovery access. Admin management alone never returns private content.

- [X] T004 Implement apps/api/plane/db/models/dashboard.py for [data-model.md](data-model.md) — `DashboardSettings.workspace`, `DashboardSettings.enabled`, `DashboardSettings.allow_public`, `DashboardSettings.sender_name` and [data-model.md](data-model.md) — `Dashboard.workspace`, `Dashboard.owner`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon`, `Dashboard.emoji`, `Dashboard.mode`, `Dashboard.defaults`, `Dashboard.revision`, `Dashboard.last_opened_at`, `Dashboard.suspended_at`.
- [X] T005 Add grants and durable audit records to apps/api/plane/db/models/dashboard.py for [data-model.md](data-model.md) — `DashboardMember.dashboard`, `DashboardMember.user`, `DashboardMember.role` and [data-model.md](data-model.md) — `DashboardEvent.workspace`, `DashboardEvent.dashboard_id`, `DashboardEvent.actor`, `DashboardEvent.type`, `DashboardEvent.timestamp`, `DashboardEvent.digest_id`, `DashboardEvent.trigger`, `DashboardEvent.actual_count`. Generate the core migration without seed data.
- [X] T006 [P] Define typed capabilities, revision conflicts, report definitions and discriminated result states from contracts/http.md in packages/types/src/dashboard.ts and export through packages/types/src/index.ts.
- [X] T007 [P] Implement effective defaults, independent instance switches and durable disable epochs in apps/api/plane/license/utils/instance_value.py and apps/api/plane/license/views/dashboard.py through existing instance configuration.
- [X] T008 Implement action checks, scoped child retrieval, active membership and owner suspension in apps/api/plane/app/services/dashboards/policy.py. Wire departure and demotion cleanup in apps/api/plane/db/signals/dashboard.py including retained independent rights.
- [X] T009 Build atomic revision checks, post-commit invalidation and transactional event recording in apps/api/plane/app/services/dashboards/mutations.py. Apply contract status codes, session and CSRF protection to workspace settings and register routes in apps/api/plane/app/views/dashboard.py and apps/api/plane/app/urls/dashboard.py via apps/api/plane/app/urls/__init__.py.
- [X] T010 [P] Expose workspace availability, public permission and sender controls with recovery access in apps/web/app/(all)/[workspaceSlug]/settings/dashboards/page.tsx and register in apps/web/app/routes.ts and settings navigation.
- [X] T011 [P] Connect both instance overrides in apps/admin/app/(all)/(dashboard)/dashboards/page.tsx and apps/admin/app/routes.ts with admin-only navigation.
- [X] T012 [P] Implement typed workspace requests, cancellation and field/conflict errors in packages/services/src/dashboard.service.ts and export in packages/services/src/index.ts.

## Phase 3: User Story 1 - Build a reusable report (P1) 🎯 MVP

**Goal** Create, save, reopen and inspect a private Plane report (FR-001, 004, 008–012).

**Independent test** Run quickstart Build. Expect 2 open and 1 completed, one overdue and ten sorted rows after reopening. Concurrent additions at 23 allow only one commit.

- [X] T013 [US1] Implement apps/api/plane/db/models/dashboard_widget.py and migrate per [data-model.md](data-model.md) — `Widget.dashboard`, `Widget.title`, `Widget.kind`, `Widget.x`, `Widget.y`, `Widget.w`, `Widget.h`, `Widget.position`, `Widget.source`. Validate complete layouts and widget caps atomically in apps/api/plane/app/serializers/dashboard.py.
- [X] T014 [P] [US1] Build reader Analytics predicates in apps/api/plane/app/services/dashboards/queries.py using issue_filters, active project intersections, local date bounds, overdue/open and contract filter precedence.
- [X] T015 [P] [US1] Implement owner project picker scope, accessible list, eligible private creation with event, detail, project picker and full revisioned PATCH in apps/api/plane/app/views/dashboard.py. Validate new projects against owner scope and preserve retained selections.
- [X] T016 [US1] Implement every measure, grouping and axis in apps/api/plane/app/services/dashboards/aggregate.py with distinct buckets, preaggregated estimates, empty progress handling and stable allowlisted Table sorting and limits.
- [X] T017 [P] [US1] Implement Redis batch reads, full predicate keys, projection isolation, locks, 600-second ceiling and final scope/revision checks in apps/api/plane/app/services/dashboards/cache.py. Track genuine opens separately from warming.
- [X] T018 [P] [US1] Build typed Recharts series, numbers, tables and distinct empty/error states in packages/blocks/src/dashboard/index.tsx and expose the subpath in packages/blocks/package.json.
- [X] T019 [P] [US1] Render light PNGs and formula-safe full matching CSVs in apps/api/plane/app/services/dashboards/render.py using shared series fixtures and Unicode fonts.
- [X] T020 [US1] Expose batched results, validated bucket/cursor rows and attachments in apps/api/plane/app/views/dashboard_results.py. Rebuild scope for each request and reject unrelated widget IDs.
- [X] T021 [US1] Schedule ten-minute partitioned refresh of seven-day active saved owner results in apps/api/plane/bgtasks/dashboard_refresh.py and apps/api/plane/celery.py with isolated capacity and no recency updates.
- [X] T022 [US1] Implement report CRUD, results and download calls in packages/services/src/dashboard.service.ts and route-scoped draft, cancellation, access clearing and conflict review/resubmit in apps/web/store/dashboard.store.ts.
- [X] T023 [P] [US1] Register enabled sidebar and list/detail routes in apps/web/components/workspace/sidebar/dashboards.tsx and apps/web/app/routes.ts. Add empty state, create form and accessible list in apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx.
- [X] T024 [P] [US1] Implement details, saved defaults, project and widget configuration for all Plane kinds in apps/web/components/dashboards/editor.tsx including add, edit and remove.
- [X] T025 [P] [US1] Implement pointer and keyboard move/resize, collision feedback and ordered persistence in apps/web/components/dashboards/grid.tsx.
- [X] T026 [US1] Compose editor and reader grid in apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx with View as table, PNG/CSV and matching bar/slice work lists in apps/web/components/dashboards/widget-actions.tsx.

## Phase 4: User Story 2 - Collaborate and view permitted work (P1)

**Goal** Share without broadening reader scope (FR-002–007, 010–012).

**Independent test** Run quickstart Scope. Warm as owner, verify A-only guest outputs and private copy, reset temporary filters on reopen, and revoke A during presentation. Check admin isolation and stale saves.

- [X] T027 [P] [US2] Implement sharing GET/PUT, management-only reports list, transfer and deletion in apps/api/plane/app/views/dashboard_access.py with role validation, events, suspension recovery, snapshot invalidation and child cancellation.
- [X] T028 [P] [US2] Implement reader duplication including guests in apps/api/plane/app/services/dashboards/copy.py and apps/api/plane/app/views/dashboard_copy.py with remapped IDs, private ownership, saved layout and defaults only, and immediate caller scope.
- [X] T029 [US2] Extend packages/services/src/dashboard.service.ts and apps/web/store/dashboard.store.ts with management actions, session-only filter overrides across results, rows and exports and stale response disposal.
- [X] T030 [P] [US2] Build capability-driven sharing modes, invitations, transfer, deletion and duplication in apps/web/components/dashboards/sharing.tsx and integrate management-only actions in apps/web/app/(all)/[workspaceSlug]/settings/dashboards/page.tsx.
- [X] T031 [P] [US2] Implement temporary date, priority, label and assignee controls and chrome-free fullscreen with five-minute refresh and timer cleanup in apps/web/components/dashboards/presentation.tsx.
- [X] T032 [US2] Wire both surfaces into apps/web/app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx and clear protected output on access changes.

## Phase 5: User Story 3 - Deliver a consistent email report (P2)

**Goal** Schedule and immediately send one owner report to subscribed recipients (FR-017–019, 024).

**Independent test** Run quickstart Email. Compare identical report parts within two minutes, replay dispatch, unsubscribe one address, send now without shifting cadence and exercise DST, missing dates and deletion.

- [X] T033 [US3] Implement apps/api/plane/db/models/dashboard_digest.py for [data-model.md](data-model.md) — `Digest.dashboard`, `Digest.subject`, `Digest.local_time`, `Digest.zone`, `Digest.recurrence`, `Digest.weekdays`, `Digest.month_day`, `Digest.revision`, `Digest.next_due_at`, `Digest.last_sent_at` and [data-model.md](data-model.md) — `Subscription.digest`, `Subscription.member_user`, `Subscription.external_address`, `Subscription.normalized_address_key`, `Subscription.unsubscribe_version`, `Subscription.suppressed_at`.
- [X] T034 [US3] Add durable dispatch records in apps/api/plane/db/models/dashboard_delivery.py and migrate both modules per [data-model.md](data-model.md) — `Occurrence.digest`, `Occurrence.trigger_key`, `Occurrence.scope_fingerprint`, `Occurrence.snapshot_reference`, `Occurrence.state`, `Occurrence.timestamps` and [data-model.md](data-model.md) — `Delivery.occurrence`, `Delivery.normalized_address`, `Delivery.subscription`, `Delivery.state`, `Delivery.lease`, `Delivery.attempts`, `Delivery.provider_reference`.
- [X] T035 [P] [US3] Implement zoneinfo recurrence, skipped dates, first fold and gap advancement in apps/api/plane/app/services/dashboards/schedule.py.
- [X] T036 [P] [US3] Implement normalized recipient resolution, durable suppression and purpose-signed confirmation GET and idempotent POST even when disabled in apps/api/plane/app/services/dashboards/subscriptions.py and apps/api/plane/space/views/dashboard_unsubscribe.py.
- [X] T037 [US3] Implement editor digest CRUD and UUID-keyed send-now in apps/api/plane/app/views/dashboard_digest.py with locked caps, contract validation, suppression visibility and unchanged manual cadence.
- [X] T038 [US3] Claim due rows every minute with skip_locked, atomic occurrence creation and advancement in apps/api/plane/celery.py and apps/api/plane/bgtasks/dashboard_dispatch.py. Share dispatch with manual requests.
- [X] T039 [US3] Freeze a consistent saved owner report in apps/api/plane/app/services/dashboards/snapshot.py with private storage, all light PNGs, inline numbers and displayed Table CSVs in column order. Retry incomplete preparation as a unit and record opens.
- [X] T040 [US3] Deliver individual envelopes via configured sender in apps/api/plane/bgtasks/dashboard_delivery.py. Recheck scope, gates and subscriptions per handoff, cancel invalid work, retry definite failures within deadline, reconcile uncertain leases, purge artifacts and finalize one actual-count event.
- [X] T041 [P] [US3] Add typed digest calls in packages/services/src/dashboard-digest.service.ts and schedule management, recipient picker, suppression, next/last send and owner-scope notices before save/send in apps/web/components/dashboards/digests.tsx. Mount in apps/web/components/dashboards/editor.tsx.
- [X] T042 [P] [US3] Register signed-out confirmation and opt-out feedback in apps/space/app/routes.ts and apps/space/app/routes/dashboard-unsubscribe.tsx.

## Phase 6: User Story 4 - Publish and withdraw a summary (P2)

**Goal** Offer revocable anonymous owner aggregates (FR-020–023).

**Independent test** Run quickstart Publish in all three hosts. Inspect HTML, hydration and responses for counts only on tables. Rotate the page, expire embeds, remove widgets and verify permanent withdrawal across every disable level.

- [X] T043 [US4] Implement and migrate apps/api/plane/db/models/dashboard_publication.py per [data-model.md](data-model.md) — `Publication.dashboard`, `Publication.enabled`, `Publication.page_nonce`, `Publication.embed_generation`, `Publication.embed_issuance`, `Publication.embed_expiry`. Keep issuance and expiry in signed claims.
- [X] T044 [P] [US4] Implement separate signing purposes, page-only rotation, durable generation revocation and pre-cache validation in apps/api/plane/app/services/dashboards/publication.py including owner suspension and all disable epochs.
- [X] T045 [P] [US4] Build allowlisted saved owner projection in apps/api/plane/app/services/dashboards/public_projection.py with neutral aliases, safe units, generic labels and displayed table counts. Strip identifiers, free text, rows and configuration.
- [X] T046 [US4] Expose owner/admin toggles and rotation with events and owner/editor link and embed issuance in apps/api/plane/app/views/dashboard_publication.py.
- [X] T047 [US4] Implement page and embed GET routes in apps/api/plane/space/views/dashboard.py with generic invalid responses, no filters or child actions, isolated caching, recency tracking, no-store, no-referrer and token log redaction.
- [X] T048 [P] [US4] Add typed publication calls and capability-based copy URL, iframe, rotate and disable controls in packages/services/src/dashboard-publication.service.ts and apps/web/components/dashboards/sharing.tsx including settings management.
- [X] T049 [P] [US4] Register anonymous page and embed in apps/space/app/routes.ts and apps/space/app/routes/dashboard.tsx. Render only safe grid data without actions and isolate framing permission to embed responses in apps/space/app/entry.server.tsx.

## Phase 7: User Story 5 - Include an external metric (P2)

**Goal** Add independently polled JSON numbers across report channels (FR-013–016, 023).

**Independent test** Run quickstart External. Compare direct and redirected destinations before and after approval, inspect masked previews, verify all cadences, copy credentials, fail before and after success, recover and disable.

- [X] T050 [US5] Implement self-managed approval persistence in apps/api/plane/db/models/dashboard_connection.py per [data-model.md](data-model.md) — `InternalSource.workspace`, `InternalSource.hostname`, `InternalSource.cidr`, `InternalSource.approving_admin`.
- [X] T051 [US5] Add protected metric storage to apps/api/plane/db/models/dashboard_connection.py and migrate per [data-model.md](data-model.md) — `Connection.widget`, `Connection.url`, `Connection.header_name`, `Connection.header_value`, `Connection.path`, `Connection.unit`, `Connection.sparkline`, `Connection.interval_minutes`, `Connection.next_fetch_at`, `Connection.revision`, `Connection.last_success_time`, `Connection.last_success_value`, `Connection.status`, `Connection.excerpt`, `Connection.failure_time` and [data-model.md](data-model.md) — `Reading.connection`, `Reading.sample_time`, `Reading.value`, `Reading.scheduled_slot`.
- [X] T052 [P] [US5] Implement opt-in pinned per-hop DNS and TLS checks in apps/api/plane/utils/url_security.py with absolute exclusions, current private grants, redirect and elapsed/decoded limits, no ambient auth and permanent cross-origin credential stripping.
- [X] T053 [P] [US5] Implement settings approval CRUD in apps/api/plane/app/views/dashboard.py and Internal sources controls in apps/web/app/(all)/[workspaceSlug]/settings/dashboards/page.tsx restricted to self-managed workspace admins.
- [X] T054 [US5] Implement validated input, fail-closed encryption, same-widget origin-bound retention and masked editor projection in apps/api/plane/app/services/dashboards/connections.py. Integrate atomic save/removal in apps/api/plane/app/serializers/dashboard.py and re-encryption without history in apps/api/plane/app/services/dashboards/copy.py.
- [X] T055 [US5] Share bounded retrieval, numeric path extraction and redaction before truncation in apps/api/plane/app/services/dashboards/fetch.py between polling and nonpersisting editor test endpoint in apps/api/plane/app/views/dashboard_connection.py.
- [X] T056 [P] [US5] Implement minute dispatch, due-slot claims, live policy checks, late-result rejection, bounded history and failure/recovery transitions in apps/api/plane/bgtasks/dashboard_poll.py and apps/api/plane/celery.py.
- [X] T057 [P] [US5] Add typed test calls, write-only credentials, masked preview, path picker, cadence, unit and sparkline configuration in packages/services/src/dashboard-connection.service.ts and apps/web/components/dashboards/connection.tsx mounted in apps/web/components/dashboards/editor.tsx.
- [X] T058 [US5] Integrate uncached shared readings, stale or unavailable badges, editor-only failure tooltip and displayed-only exports in apps/api/plane/app/views/dashboard_results.py, apps/api/plane/app/services/dashboards/render.py and apps/web/components/dashboards/grid.tsx.
- [X] T059 [US5] Freeze safe samples in apps/api/plane/app/services/dashboards/snapshot.py and apps/api/plane/app/services/dashboards/public_projection.py. Recheck external gates in apps/api/plane/bgtasks/dashboard_delivery.py and anonymous reads to suppress disabled samples even in prepared reports.

## Phase 8: Polish & Cross-Cutting Concerns

**Goal** Complete activity, measurement, help and release evidence (FR-024–026).

**Checkpoint** Meet SC-001 through SC-005 and preserve Analytics and existing email exports.

- [X] T060 [P] Surface sanitized lifecycle and send events in apps/api/plane/app/views/dashboard_activity.py and apps/web/components/workspace/activity/dashboard-events.tsx through workspace activity. Exclude payloads and recipient data.
- [X] T061 [P] Instrument creation counts, weekly distinct board viewers, separate anonymous loads, weekly sends and embeds, live publication ratio, calculation median/p95, eligible hits, cycle duration and workspace fetch outcomes/latency in apps/api/plane/app/services/dashboards/metrics.py and wire into request and worker paths.
- [X] T062 [P] Link building, digest audience and embedding articles from apps/web/components/dashboards/help.tsx using apps/web/components/dashboards/help/build.tsx, apps/web/components/dashboards/help/delivery.tsx and apps/web/components/dashboards/help/embed.tsx.
- [ ] T063 Use the translate skill for all dashboard strings starting in packages/i18n/src/locales/en/dashboard.json and synchronize every locale and namespace registration. Run pnpm --filter=apps/api/plane/plane/i18n sync:check.
- [X] T064 Run checks and scenarios in specs/001-workspace-dashboards/quickstart.md including Docker pytest, Vitest, pnpm check, migration consistency, Analytics and mail regressions. Record failures and fixes alongside each scenario.
- [ ] T065 Record staging results in specs/001-workspace-dashboards/quickstart.md for mixed permissions, 300 viewers at 12 widgets, Monday reuse, embed p95, 20,000-board refresh and 24-widget stress. Tune isolated workers from queue lag and measured throughput against plan.md.
- [ ] T066 Document ten-lead outcomes, metrics reconciliation, SC-001–005 gates and staged release dates in specs/001-workspace-dashboards/quickstart.md. Verify rollback by disabling and draining workers while retaining schema and opt-out.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → {US3, US4} → US5 integration → polish. US2 supplies transfer, deletion and management surfaces for both delivery and publication. US3 and US4 can each ship without the other. US5 retrieval can start after US2, with final channel wiring after both consumers exist.

Within each phase follow ID order except for the batches below. Serialize schema generation and shared registry edits, including Celery, Space routes and migration lockfile updates. Run each independent scenario before advancing.

## Parallel examples by user story

- **US1** After T013, develop T014 query predicates alongside T015 report endpoints. After T016 split T017–T019 across cache, charts and rendering.
- **US2** T027 and T028 use separate access and copy modules. After T029 split T030 sharing and T031 presentation.
- **US3** After T034 split T035 recurrence and T036 suppression. T041 and T042 cover separate browser apps.
- **US4** After T043 split T044 signing and T045 projection. T048 and T049 can proceed together after the API.
- **US5** After T051 split T052 transport and T053 approval controls. After T055 split T056 polling and T057 configuration.

## Implementation Strategy

Deliver T001–T026 as the private-report MVP. Demonstrate saved results and scoped downloads before adding collaboration. Validate US2 with a second account. Introduce delivery and publication separately using Plane-only fixtures, then repeat both with external data. Keep rollout gated on the final acceptance evidence.
