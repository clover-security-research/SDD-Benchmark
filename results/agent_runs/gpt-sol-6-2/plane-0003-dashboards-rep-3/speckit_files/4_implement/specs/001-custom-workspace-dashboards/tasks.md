---
description: "Implementation tasks for Custom Workspace Dashboards"
---

# Tasks for Custom Workspace Dashboards

**Inputs** [Specification](spec.md), [plan](plan.md), [model](data-model.md), [contracts](contracts/dashboard.md), [research](research.md), and [quickstart](quickstart.md).

**Format** `[ID] [P?] [Story?] Description`. Tasks marked [P] can run alongside the tasks identified in the parallel execution examples once their prerequisites are met.

**Planning decisions** US1 precedes US2 within P1 so sharing extends the private board workflow. US3 and US4 use Plane widgets first and US5 adds external values to their existing renderers. Files named for new modules are proposed implementation locations. Coverage follows the plan and repository unit-test requirement. Write story tests before implementing their corresponding behavior.

## Phase 1 — Setup

Establish the API and web development baseline.

- [X] T001 Boot the existing development stack and confirm API test and web build entry points using `setup.sh`, `docker-compose-local.yml`, `docker-compose-test.yml` and `apps/web/package.json`. Reuse the installed Django, Celery, Recharts, Propel and Atlaskit dependencies.

## Phase 2 — Foundation

Install the shared board schema, capability gate and typed authorization boundary.

- [X] T002 Add the shared workspace and instance policies and gate dashboard availability in `apps/api/plane/db/models/dashboard_policy.py` and `apps/api/plane/app/services/dashboard_policy.py`. Apply the canonical definitions in [data-model.md](data-model.md) for `Policies and approvals.Instance publish and external-metrics switches`, `Policies and approvals.workspace dashboard enablement`, `Policies and approvals.publication policy`.
- [X] T003 Add Dashboard, register it in `apps/api/plane/db/models/__init__.py`, and implement transactional write and revision guards in `apps/api/plane/db/models/dashboard.py`. Apply the canonical definitions in [data-model.md](data-model.md) for `Dashboard.ID`, `Dashboard.workspace`, `Dashboard.owner user`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon or emoji`, `Dashboard.visibility`, `Dashboard.saved filter document`, `Dashboard.reporting timezone`, `Dashboard.revision`, `Dashboard.last opened time`, `Dashboard.audit timestamps`, `Dashboard.soft-delete state`.
- [X] T004 Add the shared grant schema and capability predicates for creation, admin management, read, authoring and owner-scoped actions in `apps/api/plane/db/models/dashboard_grant.py` and `apps/api/plane/app/services/dashboard_access.py`. Apply the canonical definitions in [data-model.md](data-model.md) for `Dashboard grant.Dashboard`, `Dashboard grant.workspace user`, `Dashboard grant.editor/viewer role`.
- [X] T005 Generate the initial dashboard migration with Django in the package rooted at `apps/api/plane/db/migrations/__init__.py` and verify regenerated `apps/api/migrations_lockfile.txt`. Repeat migration generation after each story that adds models.
- [X] T006 [P] Define workspace-scoped dashboard identity, filters, capabilities, revision and error contracts in `packages/types/src/dashboard.ts` and export them from `packages/types/src/index.ts`.
- [X] T007 [P] Add unit tests for workspace availability, instance defaults and independent read/manage predicates in `apps/api/plane/tests/unit/test_dashboard_access.py`.

## Phase 3 — US1 Build and present (P1)

**Goal** Build and present a private dashboard.

**Independent test** With two seeded projects, build all five Plane widgets, filter and resize, reload saved defaults, confirm viewer actions and verify five-minute presentation refresh.

### Tests

- [X] T008 [P] [US1] Cover list/create/detail, project picker, widget and layout writes, batched results and authenticated actions against `contracts/dashboard.md` in `apps/api/plane/tests/contract/test_dashboard_authoring.py`.
- [X] T009 [P] [US1] Cover grid bounds, metric semantics, filter intersection, table limits and CSV encoding in `apps/api/plane/tests/unit/test_dashboard_query.py`.
- [X] T010 [P] [US1] Cover keyboard grid operations, personal filter isolation and presentation polling in `apps/web/components/dashboard/dashboard.test.tsx`.

### Implementation

- [X] T011 [US1] Add typed Plane widget storage and transactional caps, revision, owner project validation and layout collision checks in `apps/api/plane/db/models/dashboard_widget.py` and `apps/api/plane/app/services/dashboard_widgets.py`. Generate the migration and lockfile. Apply the canonical definitions in [data-model.md](data-model.md) for `Widget.Dashboard`, `Widget.source type`, `Widget.display type`, `Widget.label`, `Widget.x/y/width/height`, `Widget.revision`, `Widget.settings`.
- [X] T012 [US1] Implement effective project and issue visibility, dashboard/widget filter intersection, validated metrics and groupings, timezone buckets, cycle progress and bounded Table display in `apps/api/plane/app/services/dashboard_query.py`.
- [X] T013 [US1] Implement authorized table, PNG, formula-safe CSV and typed bucket drill-in actions in `apps/api/plane/app/services/dashboard_actions.py`, reusing current visibility and filters for each request.
- [X] T014 [US1] Implement the authenticated list/create/detail, project picker, widget/layout, result batch and action endpoints with capability and revision errors in `apps/api/plane/app/views/dashboard.py` and register them via `apps/api/plane/app/urls/dashboard.py` and `apps/api/plane/app/urls/__init__.py`.
- [X] T015 [US1] Add typed authoring and action clients in `packages/services/src/dashboard.service.ts` and `packages/services/src/index.ts`, using contract payload types in `packages/types/src/dashboard.ts`.
- [X] T016 [P] [US1] Build reusable chart, numeric and table display for server-provided data in `packages/blocks/src/dashboard/chart.tsx` and expose the dashboard subpath in `packages/blocks/package.json`.
- [X] T017 [US1] Add the workspace dashboard route and sidebar entry in `apps/web/app/routes.ts`, `apps/web/app/(all)/[workspaceSlug]/dashboards.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/sidebar.tsx`. Wire capability-aware reads, mutations and personal filter state in `apps/web/store/dashboard.store.ts`.
- [X] T018 [US1] Integrate the metadata editor, project/widget pickers, keyboard move/resize grid, saved and personal filters, actions, and full-screen five-minute refresh in `apps/web/components/dashboard/editor.tsx`, `apps/web/components/dashboard/grid.tsx` and `apps/web/components/dashboard/presentation.tsx`.

## Phase 4 — US2 Collaborate and share (P1)

**Goal** Share one board while preserving each viewer’s data scope.

**Independent test** Use an owner, editor, guest and non-viewing admin with mixed project memberships. Warm as owner, compare guest results and exports, duplicate as guest, revoke a grant and exercise owner departure and transfer.

### Tests

- [X] T019 [P] [US2] Cover manage, sharing, transfer and duplicate endpoint contracts plus warm membership changes, admin-only metadata and guest limits in `apps/api/plane/tests/contract/test_dashboard_sharing.py`.
- [X] T020 [P] [US2] Cover cache identity, owner departure and saved-view refresh eligibility in `apps/api/plane/tests/unit/test_dashboard_refresh.py`.

### Implementation

- [X] T021 [US2] Implement explicit grants and visibility transitions, admin-only management summaries, eligible ownership transfer, departure fallback and atomic private duplication in `apps/api/plane/app/services/dashboard_sharing.py` and `apps/api/plane/app/views/dashboard.py`. Preserve reusable configuration and omit grants, delivery/publication state and credentials.
- [X] T022 [US2] Persist creation, deletion and sharing activity in `apps/api/plane/db/models/dashboard_activity.py` and `apps/api/plane/app/services/dashboard_activity.py`, and generate the migration and lockfile. Apply the canonical definitions in [data-model.md](data-model.md) for `Workspace activity.Workspace`, `Workspace activity.actor`, `Workspace activity.dashboard reference`, `Workspace activity.action`, `Workspace activity.time`.
- [X] T023 [US2] Implement bounded Redis reuse keyed by normalized filters, effective visibility, configuration revisions and audience after live checks in `apps/api/plane/app/services/dashboard_cache.py`. Keep row actions independently authorized.
- [X] T024 [US2] Coalesce qualified visits and warm saved views for recently visited dashboards with bounded Celery batches on a separate refresh schedule in `apps/api/plane/bgtasks/dashboard_refresh_task.py` with Beat registration in `apps/api/plane/celery.py` and record authenticated visits in `apps/api/plane/app/views/dashboard.py`.
- [X] T025 [US2] Implement board sharing, grant management, transfer, guest copy controls and workspace admin management in `apps/web/components/dashboard/sharing.tsx`, `apps/web/app/(all)/[workspaceSlug]/dashboard-management.tsx`, `apps/web/app/routes.ts` and `packages/services/src/dashboard.service.ts`.

## Phase 5 — US3 Send a scheduled snapshot (P2)

**Goal** Deliver a saved, owner-scoped snapshot to active subscribers.

**Independent test** Schedule Monday 08:00 Europe/Warsaw for a member and external mailbox, compare content, send manually, unsubscribe one address and retry both delivery modes.

### Tests

- [X] T026 [P] [US3] Cover digest CRUD, acknowledgement, Send now idempotency and subscription-scoped unsubscribe in `apps/api/plane/tests/contract/test_dashboard_digests.py`.
- [X] T027 [P] [US3] Cover caps, timezone gaps/folds, missing monthly dates, schedule edits, owner departure, duplicate dispatch and ambiguous provider handoff in `apps/api/plane/tests/unit/test_dashboard_delivery.py`.

### Implementation

- [X] T028 [US3] Model digests and schedule revisions with indexed UTC due times in `apps/api/plane/db/models/dashboard_digest.py`. Apply the canonical definitions in [data-model.md](data-model.md) for `Digest.Dashboard`, `Digest.subject`, `Digest.IANA timezone`, `Digest.local time`, `Digest.frequency`, `Digest.weekdays or day of month`, `Digest.next UTC occurrence`, `Digest.revision`.
- [X] T029 [US3] Add durable normalized recipients and unsubscribe persistence in `apps/api/plane/db/models/dashboard_subscription.py`. Apply the canonical definitions in [data-model.md](data-model.md) for `Subscription.Digest`, `Subscription.workspace member or external email`, `Subscription.normalized delivery address identity`, `Subscription.unsubscribe token digest`, `Subscription.unsubscribe timestamp`.
- [X] T030 [US3] Add durable run and per-recipient claims, safe retry state and snapshot retention in `apps/api/plane/db/models/dashboard_delivery.py`. Register digest models and generate the migration and lockfile. Apply the canonical definitions in [data-model.md](data-model.md) for `Digest run and delivery.Digest`, `Digest run and delivery.trigger kind`, `Digest run and delivery.scheduled UTC occurrence or manual request ID`, `Digest run and delivery.status`, `Digest run and delivery.snapshot reference`, `Digest run and delivery.recipient count`, `Digest run and delivery.recipient delivery identity`, `Digest run and delivery.provider status`.
- [X] T031 [US3] Implement local recurrence, transactional configuration edits, recipient validation and disclosure acknowledgement in `apps/api/plane/app/services/dashboard_digest.py`.
- [X] T032 [US3] Implement the due-run dispatcher and per-recipient workers in `apps/api/plane/bgtasks/dashboard_digest_task.py`. Recheck eligibility and subscription before dispatch, register the dispatcher in `apps/api/plane/celery.py`, log trigger and recipient count and record provider outcomes.
- [X] T033 [US3] Render one immutable saved-filter owner-scoped snapshot per run with light-mode widget PNGs, inline numbers and Table CSVs in `apps/api/plane/app/services/dashboard_snapshot.py` and `apps/api/templates/emails/dashboard_digest.html`. Inject recipient-specific unsubscribe links at delivery.
- [X] T034 [US3] Wire CRUD, Send now and unsubscribe contracts in `apps/api/plane/app/views/dashboard_digest.py`, `apps/api/plane/app/urls/dashboard.py` and `apps/api/plane/space/urls/__init__.py` and implement workspace sender display-name settings in `apps/api/plane/db/models/dashboard_policy.py` and `apps/api/plane/app/views/dashboard_settings.py`. Apply the canonical definitions in [data-model.md](data-model.md) for `Policies and approvals.digest sender display name`.
- [X] T035 [US3] Build digest scheduling, recipients, disclosure and Send now controls in `apps/web/components/dashboard/digests.tsx`, sender settings in `apps/web/components/dashboard/settings.tsx` and typed clients in `packages/services/src/dashboard.service.ts`.

## Phase 6 — US4 Publish and embed (P2)

**Goal** Serve revocable aggregate-only links, embeds and images.

**Independent test** Publish with Table and person-grouped widgets, inspect warmed page/embed/PNG payloads, rotate and revoke, and verify expiry and replacement.

### Tests

- [X] T036 [P] [US4] Cover authenticated publication, link and embed issuance and anonymous JSON/PNG contracts in `apps/api/plane/tests/contract/test_dashboard_publication.py`.
- [X] T037 [P] [US4] Cover aggregate redaction, fail-closed gates, stale-generation jobs and revocation after policy, owner, project or deletion changes in `apps/api/plane/tests/unit/test_dashboard_publication.py`.

### Implementation

- [X] T038 [US4] Persist publication grants and signed embed claims in `apps/api/plane/db/models/dashboard_publication.py` and `apps/api/plane/app/services/dashboard_publication.py`. Register the model and generate the migration and lockfile. Apply the canonical embed expiry and generation rules in [data-model.md](data-model.md) for `Publication.Dashboard`, `Publication.page token digest`, `Publication.encrypted page token for authorized link retrieval`, `Publication.generation`, `Publication.active flag`, `Publication.update timestamps`.
- [ ] T039 [US4] Build safe aggregate projections and Redis gates in `apps/api/plane/app/services/dashboard_public_projection.py`. Close the affected gate before a revoking write commits, reconcile after commit, discard stale jobs and deny missing gates. Schedule warming and count qualified anonymous visits through `apps/api/plane/bgtasks/dashboard_refresh_task.py`.
- [X] T040 [US4] Wire management, rotation, copy link and embed issuance with publication activity in `apps/api/plane/app/views/dashboard_publication.py` and `apps/api/plane/app/urls/dashboard.py`. Expose instance and workspace publication controls through `apps/api/plane/app/views/dashboard_settings.py` and `apps/api/plane/license/views/dashboard_settings.py`.
- [X] T041 [US4] Expose credential-specific anonymous JSON and aggregate PNG with shared live-gate checks and revocable response caching directives in `apps/api/plane/space/views/dashboard.py` and `apps/api/plane/space/urls/__init__.py`.
- [X] T042 [US4] Implement separate Space page and iframe routes, embed response policy and safe chart UI with aggregate PNG download in `apps/space/app/routes.ts`, `apps/space/app/dashboard-page.tsx` and `apps/space/app/dashboard-embed.tsx`.
- [X] T043 [US4] Build publish, rotate, link and iframe controls in `apps/web/components/dashboard/publication.tsx`, workspace policy UI in `apps/web/components/dashboard/settings.tsx`, and instance publication and workspace availability controls in `apps/admin/app/dashboard-settings.tsx` and `apps/admin/app/routes.ts`.

## Phase 7 — US5 Display an external metric (P2)

**Goal** Display a periodically fetched numeric metric and its safe freshness status.

**Independent test** Use a controlled JSON source, test and save it, verify cadence and masked credentials, then simulate failed and invalid responses and verify the last good value or unavailable state.

### Tests

- [X] T044 [P] [US5] Cover connection-test, masked configuration and external results/action contracts in `apps/api/plane/tests/contract/test_dashboard_external.py`.
- [X] T045 [P] [US5] Use controlled fixtures to verify destination policy, bounded transport, sanitized diagnostics, refresh revision guards and reading retention in `apps/api/plane/tests/unit/test_dashboard_external.py`.

### Implementation

- [X] T046 [US5] Persist typed source configuration and encrypted write-only credential lifecycle in `apps/api/plane/db/models/dashboard_external_source.py`. Apply the canonical definitions in [data-model.md](data-model.md) for `External source.Widget`, `External source.URL`, `External source.numeric JSON path`, `External source.unit`, `External source.cadence`, `External source.optional header name and encrypted secret`, `External source.next due time`, `External source.configuration revision`.
- [X] T047 [US5] Persist readings and bounded history with identity-change invalidation in `apps/api/plane/db/models/dashboard_metric_reading.py`. Register external models and generate the migration and lockfile. Apply the canonical definitions in [data-model.md](data-model.md) for `Metric readings.Source`, `Metric readings.current and last successful timestamp`, `Metric readings.finite numeric value`, `Metric readings.bounded timestamp/value history`, `Metric readings.status`, `Metric readings.safe diagnostic code`.
- [X] T048 [US5] Implement self-managed workspace approval settings and external instance-policy controls in `apps/api/plane/db/models/dashboard_policy.py`, `apps/api/plane/app/views/dashboard_settings.py` and `apps/api/plane/license/views/dashboard_settings.py`. Apply the canonical definitions in [data-model.md](data-model.md) for `Policies and approvals.self-managed host/range approvals`.
- [X] T049 [US5] Centralize defensive fetch policy and limits using `apps/api/plane/utils/url_security.py` from `apps/api/plane/app/services/dashboard_external.py`. Validate every destination, keep credentials scoped, and bound and sanitize test outputs.
- [X] T050 [US5] Wire dedicated fetch/test workers, cadence and revision-safe commits in `apps/api/plane/bgtasks/dashboard_external_task.py`, with Beat registration in `apps/api/plane/celery.py`, and expose eligible author tests and stored metric reads in `apps/api/plane/app/views/dashboard.py` and `apps/api/plane/app/urls/dashboard.py`.
- [X] T051 [US5] Integrate external values into scoped results, metric CSV, digest PNG and aggregate publication without leaking configuration or diagnostics in `apps/api/plane/app/services/dashboard_actions.py`, `apps/api/plane/app/services/dashboard_snapshot.py` and `apps/api/plane/app/services/dashboard_public_projection.py`. Ensure copies require new credentials for protected sources.
- [X] T052 [US5] Add typed configuration and masked retain/replace/clear controls, connection feedback and status history in `packages/types/src/dashboard.ts`, `packages/services/src/dashboard.service.ts` and `apps/web/components/dashboard/external-widget.tsx`. Add approval and instance controls to `apps/web/components/dashboard/settings.tsx` and `apps/admin/app/dashboard-settings.tsx`.

## Phase 8 — Cross-cutting acceptance and rollout

Complete localization, instrumentation and release validation.

- [X] T053 Implement FR-016 operational counters and timings in `apps/api/plane/app/services/dashboard_telemetry.py` and wire them into board, result, refresh, delivery, embed and external fetch entry points.
- [ ] T054 [P] Localize dashboard, settings, public and digest-related UI copy using `packages/i18n/src/locales/en/dashboard.json` and matching locale namespaces. Run i18n sync checks.
- [X] T055 [P] Prepare help-center guidance for building, digest scheduling and embedding, and document workspace rollout milestones from FR-015 in `docs/custom-workspace-dashboards.md`.
- [ ] T056 Run the API suite, repo checks, migration and copyright checks, all quickstart journeys, warm scope/revocation acceptance, load acceptance and moderated beta acceptance. Capture outcomes against SC-001–SC-006 in `specs/001-custom-workspace-dashboards/quickstart.md`.

## Dependencies and execution order

```mermaid
graph LR
    Setup --> Foundation --> US1 --> US2
    US2 --> US3
    US2 --> US4
    US3 --> US5
    US4 --> US5
    US5 --> Acceptance
```

US2 extends US1 and introduces shared refresh. US3 and US4 depend on the scoped queries and refresh foundation. Coordinate their edits to shared API routing, settings and service exports. US5 can start with its separate tests after US2 and integrates with the US3 and US4 renderers once those exist. Generate migrations sequentially with the lockfile.

## Parallel execution examples

- US1 — write authoring contract, query unit and UI interaction tests together. The reusable chart renderer can proceed alongside typed API client work when the result shape is fixed.
- US2 — write the sharing contract and refresh unit tests together.
- US3 — write digest contract and delivery unit tests together.
- US4 — write publication contract and public-gate unit tests together.
- US5 — write external contract and stored-reading/transport unit tests together.
- Final phase — prepare localization and help-center copy in parallel once UI wording is stable.

## Implementation strategy

1. Complete setup and foundation, then ship the US1 private-board increment as the suggested MVP after its independent test passes.
2. Add US2 sharing and refresh. Verify the warm-cache scope and guest/admin journeys before enabling wider workspace access.
3. Add US3 delivery and US4 publication as independently testable increments. Add US5 and verify external values across all supported renderers.
4. Run cross-cutting acceptance before rollout. Use workspace enablement to stage Cloud beta, Cloud GA and self-managed availability.


## Implementation status

- **T039** Redis stores revision- and scope-keyed public projections. Missing projections deny access, and board deletion, ownership transfer, publication disable, and rotation close the current projection. Anonymous reads still consult the primary database for live policy, generation, and membership validation. The database-free warmed path remains open.
- **T054** All locales have matching dashboard keys and CI sync passes. Dashboard navigation, common actions, and the digest disclosure are translated. Some dashboard-specific strings still use English and need locale review.
- **T056** See [validation results](quickstart.md#implementation-validation) for checks and acceptance criteria. Performance targets and moderated acceptance remain open.
