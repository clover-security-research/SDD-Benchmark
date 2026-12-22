---
description: "Implementation tasks for Workspace Dashboards"
---

# Tasks for Workspace Dashboards

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [UI contract](contracts/ui.md), and [quickstart](quickstart.md).

**Conventions** — Paths are repository-relative. New filenames are proposed within the plan's package boundaries. Apply repository copyright headers, Propel primitives, Blocks subpath imports and locale parity. Include unit and contract coverage as required by the repository guide and implementation plan. Write the listed tests before implementing their behavior.

## Phase 1 — Setup

- [X] T001 Establish the dashboard test scaffold and reusable owner/editor/guest/viewer/manage-only-admin fixture across two projects in `apps/api/plane/tests/conftest.py`, following `specs/001-workspace-dashboards/quickstart.md`.

## Phase 2 — Foundational

- [X] T002 [P] Write workspace availability and policy unit tests in `apps/api/plane/tests/unit/test_dashboard_policy.py` and workspace/instance settings contract tests in `apps/api/plane/tests/contract/test_dashboard_settings.py`.
- [X] T003 [P] Define typed capabilities, filter documents, configuration revisions and result variants for the signed-in API in `packages/types/src/dashboard.ts`.
- [X] T004 Implement settings persistence and policy resolution in `apps/api/plane/db/models/dashboard_settings.py` and `apps/api/plane/app/views/dashboard_settings.py`. Implement `data-model.md` fields `Workspace dashboard settings.workspace availability`, `Workspace dashboard settings.publication policy`, `Workspace dashboard settings.approved destination rules` and `Workspace dashboard settings.digest sender display name`. Wire the workspace settings API and instance switches using existing registries, default instance switches to enabled, and make existing workspaces eligible without dashboard backfill.
- [X] T005 Add the shared signed-in dashboard route registry in `apps/api/plane/app/urls/dashboard.py` and register it in `apps/api/plane/app/urls/__init__.py`. Apply workspace, session and CSRF conventions and centralize policy and tenant checks.
- [X] T006 Add shared workspace and instance settings controls for availability, publishing, external metrics, sender name and self-managed destination approval in `apps/web/components/settings/workspace/dashboard-settings.tsx` and `apps/admin/components/dashboard-policy-settings.tsx`, mounting them in the existing settings surfaces.

## Phase 3 — US1 · Build and co-edit a dashboard (P1)

**Goal** — Create, configure and manage a private workspace dashboard with invited editors.

**Independent test** — Create a dashboard with representative widgets, invite an editor and reopen the layout. Check owner-based project choices, stale revision conflict recovery, grid limits and manage-only admin access.

- [X] T007 [P] [US1] Cover collection, detail, access, project picker and atomic widget write contracts, including tenant mismatch, role changes, ownership transfer and stale revisions, in `apps/api/plane/tests/contract/test_dashboard_builder.py`.
- [X] T008 [P] [US1] Cover role derivation, filter and widget validation, and concurrent layout limits in `apps/api/plane/tests/unit/test_dashboard_builder.py` and keyboard layout/conflict recovery in `apps/web/components/dashboards/dashboard-builder.test.tsx`.
- [X] T009 [US1] Implement workspace-scoped dashboard, membership and widget persistence in `apps/api/plane/db/models/dashboard.py`. Apply `data-model.md` fields `Dashboard.workspace`, `Dashboard.owner`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon`, `Dashboard.sharing mode`, `Dashboard.saved filter document`, `Dashboard.config revision`, `Dashboard.last-open time`, `DashboardMembership.dashboard`, `DashboardMembership.workspace user`, `DashboardMembership.editor/viewer role`, `Widget.dashboard`, `Widget.kind`, `Widget.title`, `Widget.grid x/y/width/height`, `Widget.structured config`, `Widget.revision` and `Widget.selected project relations`. Register models and generate the Django migration and `apps/api/migrations_lockfile.txt` via uv.
- [X] T010 [US1] Implement dynamic view/edit/manage capabilities, private creation, transactional grant and ownership changes, deletion and the current owner project picker in `apps/api/plane/app/views/dashboard.py`. Expose management-only metadata and record create/delete/share activity with the workspace activity feed.
- [X] T011 [US1] Implement revision-checked details and atomic grid/widget updates, per-kind measure/axis/column validation and saved/widget filter validation in `apps/api/plane/app/serializers/dashboard.py` and `apps/api/plane/app/views/dashboard.py`. Wire builder endpoints in `apps/api/plane/app/urls/dashboard.py`.
- [X] T012 [US1] Add typed builder request coverage in `packages/services/src/dashboard.service.test.ts`, then implement the client and MobX state in `packages/services/src/dashboard.service.ts` and `apps/web/store/dashboard.store.ts`.
- [X] T013 [US1] Mount the gated workspace route and sidebar item in `apps/web/app/routes/core.ts` and `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`. Implement list, capability-based administrative actions and the accessible CSS Grid editor with conflict recovery in `apps/web/components/dashboards/dashboard-builder.tsx`.

## Phase 4 — US2 · Read and reuse a dashboard (P1)

**Goal** — Read, present, export, drill into and duplicate dashboards using current viewer permissions.

**Independent test** — Open as owner and guest in both cache-warming orders, compare outputs before and after refresh, remove project access, and verify personal filters, five-minute presentation refresh and guest duplication.

- [X] T014 [P] [US2] Test results, table/PNG/CSV, drill-in and duplication contracts across roles, warm caches, membership changes and empty scope in `apps/api/plane/tests/contract/test_dashboard_results.py`.
- [X] T015 [P] [US2] Test filter intersection, distinct aggregation, UTC buckets, cache identity and refresh bounds in `apps/api/plane/tests/unit/test_dashboard_results.py`. Test visual equivalents and empty/stale/unavailable states in `packages/blocks/src/dashboard/widget-result.test.tsx`.
- [X] T016 [US2] Build a shared canonical selection pipeline in `apps/api/plane/analytics/dashboard_query.py` using active work-item conventions, live principal/project intersection and saved/personal/widget filters. Implement distinct counts, per-group estimates, cycle progress, configured dimensions and stable permitted table rows with the display cap.
- [X] T017 [US2] Implement Redis reuse in `apps/api/plane/analytics/dashboard_cache.py` with live entitlement checks, bounded TTL and fill leases. Key on tenant, dashboard/widget revisions, projection, effective scope, canonical filters, relative-time bucket and schema version. Keep personal variants demand-driven.
- [X] T018 [US2] Implement throttled opens and bounded owner/recent-scope refresh for seven-day active dashboards every ten minutes in `apps/api/plane/bgtasks/dashboard_refresh.py` and `apps/api/plane/celery.py`, fencing stale writes and recording latency, reuse and refresh duration.
- [X] T019 [US2] Expose results and widget actions in `apps/api/plane/app/views/dashboard_results.py` and `apps/api/plane/app/urls/dashboard.py`. Reuse canonical selection for screen, table, PNG, spreadsheet-safe CSV and paged drill-in, and preserve the current scope when interpreting group keys.
- [X] T020 [US2] Implement transactional private duplication in `apps/api/plane/app/views/dashboard_duplicate.py` and `apps/api/plane/app/urls/dashboard.py`. Assign fresh IDs to the caller's copy, retain only eligible projects, support empty copied Plane widgets and leave sharing, schedules and publication empty.
- [X] T021 [US2] Implement shared chart/table rendering, accessible equivalents and state messages in `packages/blocks/src/dashboard/widget-result.tsx`. Extend the client and store in `packages/services/src/dashboard.service.ts` and `apps/web/store/dashboard.store.ts` for results and duplication.
- [X] T022 [US2] Add viewer actions, session-only personal filters, in-app drill-in and fullscreen refresh with the current viewer scope in `apps/web/components/dashboards/dashboard-reader.tsx`. Track weekly viewers without changing layout revisions.

## Phase 5 — US3 · Deliver an email digest (P2)

**Goal** — Deliver one owner-scoped snapshot per occurrence to subscribed recipients.

**Independent test** — Schedule a fixture at 08:00 Europe/Warsaw, check DST and missing monthly days, compare recipient snapshots, and verify Send now, unsubscribe and retry behavior.

- [X] T023 [P] [US3] Test digest CRUD, Send now and anonymous unsubscribe contracts in `apps/api/plane/tests/contract/test_dashboard_digest.py`.
- [X] T024 [P] [US3] Test DST gaps/folds, missing monthly dates, snapshot reuse, competing claims, lost owner access, ambiguous handoff and retry behavior in `apps/api/plane/tests/unit/test_dashboard_digest.py`.
- [X] T025 [US3] Implement persistence in `apps/api/plane/db/models/dashboard_digest.py`. Apply `data-model.md` fields `Digest and Recipient.dashboard`, `Digest and Recipient.subject`, `Digest and Recipient.IANA zone`, `Digest and Recipient.local time`, `Digest and Recipient.frequency`, `Digest and Recipient.weekday set or month day`, `Digest and Recipient.next due UTC`, `Digest and Recipient.enabled state`, `Digest and Recipient.workspace user or normalized external address`, `Digest and Recipient.subscription state`, `Digest and Recipient.opaque unsubscribe identity`, `DigestOccurrence and Delivery.digest`, `DigestOccurrence and Delivery.scheduled UTC occurrence or manual request ID`, `DigestOccurrence and Delivery.trigger`, `DigestOccurrence and Delivery.owner/config revisions`, `DigestOccurrence and Delivery.snapshot reference`, and `DigestOccurrence and Delivery.recipient status and attempts`. Register models and generate migration and lockfile via uv.
- [X] T026 [US3] Compute UTC due times and materialize scheduled or manual occurrences in `apps/api/plane/bgtasks/dashboard_digest.py` and `apps/api/plane/celery.py`. Preserve scheduled recurrence on manual send and expire transient snapshots.
- [X] T027 [US3] Build immutable snapshots from saved filters and live owner scope in `apps/api/plane/analytics/dashboard_snapshot.py`, with light-mode PNGs, inline numeric values and Table CSVs. Add claim-and-dispatch handling in `apps/api/plane/bgtasks/dashboard_digest.py` using workspace sender name, stable message identity, subscription and owner rechecks, and trigger/ID/recipient-count logging.
- [X] T028 [US3] Implement digest CRUD and manual send in `apps/api/plane/app/views/dashboard_digest.py` and `apps/api/plane/app/urls/dashboard.py`. Implement anonymous confirmation GET and suppression POST in `apps/api/plane/space/views/dashboard_unsubscribe.py` and the Space URL registry, excluding token URLs from telemetry.
- [X] T029 [US3] Add recurrence, recipients, scope disclosure and optional editor inclusion on Send now in `apps/web/components/dashboards/dashboard-digest.tsx` and `packages/services/src/dashboard.service.ts`. Mount the unsubscribe confirmation UI in `apps/space/app/dashboard-unsubscribe.tsx`.

## Phase 6 — US4 · Publish and revoke a dashboard (P2)

**Goal** — Serve public aggregate pages and embeds with live revocation.

**Independent test** — Warm anonymous page, embed and downloads. Check aggregate-only output, then exercise old links and widget URLs after rotation, expiry, policy disable and publication disable.

- [X] T030 [P] [US4] Test publication management and all anonymous page, embed and widget action contracts in `apps/api/plane/tests/contract/test_dashboard_publication.py`, including warm-artifact revocation and no persisted dashboard-row lookup for warm embeds.
- [X] T031 [P] [US4] Test safe labels, curated metadata, aggregate actions, projection updates and generation-fenced writes in `apps/api/plane/tests/unit/test_dashboard_publication.py`.
- [X] T032 [US4] Implement indexed access projection and durable publication in `apps/api/plane/db/models/dashboard_publication.py`. Apply `data-model.md` fields `Publication and access projection.dashboard`, `Publication and access projection.token digest`, `Publication and access projection.generation`, `Publication and access projection.publish state`, `Publication and access projection.owner eligibility` and `Publication and access projection.current scope and policy versions`, including generation-bound embed expiry. Register models and generate migration and lockfile via uv.
- [X] T033 [US4] Implement policy-aware enable/rotate/disable, editor link/embed reads, activity events and transactional projection updates for ownership, configuration, permissions, policy and deletion in `apps/api/plane/app/views/dashboard_publication.py` and `apps/api/plane/app/urls/dashboard.py`. Connect the projection updates to existing workspace/project membership write paths.
- [X] T034 [US4] Build the owner-scoped allowlisted projection and matching aggregate table/PNG/CSV artifacts in `apps/api/plane/analytics/dashboard_publication.py`, using row counts and safe labels. Integrate ten-minute refresh and activity tracking in `apps/api/plane/bgtasks/dashboard_refresh.py`, with stale generation fencing.
- [X] T035 [US4] Gate anonymous reads and actions on live indexed access state and matching artifacts in `apps/api/plane/space/views/dashboard_publication.py` and `apps/api/plane/space/urls/dashboard.py`. Apply private/no-store responses, token-safe telemetry, dedicated embed framing and common unavailable handling.
- [X] T036 [US4] Add publication management and copy controls in `apps/web/components/dashboards/dashboard-publication.tsx` and `packages/services/src/dashboard.service.ts`. Mount aggregate page and embed routes in `apps/space/app/dashboard-publication.tsx`, with shared result rendering and allowed actions.

## Phase 7 — US5 · Show an external metric (P2)

**Goal** — Configure and refresh an approved JSON metric with a protected credential and audience-scoped status.

**Independent test** — Test and save an approved fixture, retain its credential on edit and copy, then force a failure after success. Check last-good rendering, workspace policy isolation and behavior when external metrics are disabled.

- [X] T037 [P] [US5] Test saved and unsaved source-test contracts, credential edit operations, role diagnostics, copy behavior and disabled policy across surfaces in `apps/api/plane/tests/contract/test_dashboard_external_metric.py`.
- [X] T038 [P] [US5] Test workspace policy and blocked destinations, redirect and connection validation, origin binding, response/deadline limits, sanitized previews and revision fencing in `apps/api/plane/tests/unit/test_dashboard_external_metric.py`.
- [X] T039 [US5] Implement protected source and history persistence in `apps/api/plane/db/models/dashboard_external_metric.py`. Apply `data-model.md` fields `ExternalMetricSource.external widget`, `ExternalMetricSource.endpoint`, `ExternalMetricSource.normalized origin`, `ExternalMetricSource.optional header name and encrypted value`, `ExternalMetricSource.path`, `ExternalMetricSource.unit`, `ExternalMetricSource.sparkline flag`, `ExternalMetricSource.interval`, `ExternalMetricSource.next due time`, `ExternalMetricSource.state revision`, `ExternalMetricSample and Status.source`, `ExternalMetricSample and Status.successful timestamp and numeric value`, and `ExternalMetricSample and Status.latest refresh time/status and sanitized diagnostic`. Register models and generate migration and lockfile via uv.
- [X] T040 [US5] Implement shared save/test/poll policy and bounded worker fetch in `apps/api/plane/analytics/dashboard_external_metric.py`. Reuse pinned connections and TLS verification from `apps/api/plane/utils/url_security.py`. Enforce per-hop and connection policy, origin-bound secrets, bounded parsing and sanitized previews.
- [X] T041 [US5] Implement interval-based due scanning, bounded history, fenced writes, last-good state and workspace latency/success metrics in `apps/api/plane/bgtasks/dashboard_external_metric.py` and `apps/api/plane/celery.py`.
- [X] T042 [US5] Wire edit-authorized source testing and credential operations in `apps/api/plane/app/views/dashboard_external_metric.py`, `apps/api/plane/app/urls/dashboard.py` and `apps/api/plane/app/serializers/dashboard.py`. Extend `apps/api/plane/app/views/dashboard_duplicate.py` to independently encrypt copied credentials.
- [X] T043 [US5] Integrate numeric/sparkline results, time/value table and CSV, audience-dependent diagnostics and live policy suppression in `apps/api/plane/app/views/dashboard_results.py`, `apps/api/plane/analytics/dashboard_snapshot.py` and `apps/api/plane/analytics/dashboard_publication.py`. Recheck policy at artifact delivery so prepared results and queued snapshots honor disablement.
- [X] T044 [US5] Add source controls, sanitized preview, credential retention/replacement/clearing and status rendering in `apps/web/components/dashboards/dashboard-external-metric.tsx`, `packages/services/src/dashboard.service.ts` and `packages/blocks/src/dashboard/widget-result.tsx`.

## Phase 8 — Polish and cross-cutting concerns

- [X] T045 [P] Localize dashboard, settings and anonymous UI strings in `packages/i18n/src/locales/en/dashboard.json` and counterpart locale files, register the namespace and run the repository locale parity check.
- [X] T046 [P] Write help for building dashboards, digests and embedding in `docs/dashboards.md` and link it from the dashboard UI. Document workspace-flag rollout checkpoints for Cloud design partners on 2027-02-15, Cloud GA on 2027-03-29 and self-managed 1.13 in April 2027.
- [X] T047 Complete operator instruments for per-workspace creation counts, weekly viewers/digests/embed loads, public sharing rate, widget p50/p95 and prepared reuse, refresh duration and external fetch latency/success in `apps/api/plane/analytics/dashboard_metrics.py`. Verify activity feed and digest logging using `specs/001-workspace-dashboards/quickstart.md`.
- [ ] T048 Execute the repository checks, dashboard acceptance and deployment load scenarios in `specs/001-workspace-dashboards/quickstart.md`. Record results against SC-001–005, including the 20,000-dashboard refresh and warm embed lookup constraint. Measure SC-006 during the design-partner rollout and record the outcome in `specs/001-workspace-dashboards/quickstart.md`.

T048 remains open for the 300-concurrent-viewer deployment run, production mail validation, and the future design-partner measurement. Local results are recorded in [quickstart.md](quickstart.md).

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 and US4 → US5 → Polish. US2 needs the US1 configuration and capability APIs. US3 and US4 each consume the US2 query/rendering pipeline and can be tested with seeded dashboards. US5 uses the builder and targets the delivered reader, digest and publication paths. US3 executes before US4 where they both change migration state, Celery, route registries or client service files.

### Parallel examples

- Foundation — Run T002 and T003 together.
- US1 — Run T007 and T008 together.
- US2 — Run T014 and T015 together.
- US3 — Run T023 and T024 together.
- US4 — Run T030 and T031 together. These can also run during US3 implementation.
- US5 — Run T037 and T038 together.
- Polish — Run T045 and T046 together.

Within each story, start with tests, then implement persistence, services, endpoints and UI integration in dependency order. Generate migrations and their lockfile sequentially.

## Implementation strategy

Complete Setup, Foundation and US1 for the first co-editing demo. Add US2 for the first end-to-end viewer-facing release, then validate the digest, publication and external-metric increments using the independent story checks. Use the workspace rollout flag for staged release and apply the quickstart acceptance checks before expanding availability.
