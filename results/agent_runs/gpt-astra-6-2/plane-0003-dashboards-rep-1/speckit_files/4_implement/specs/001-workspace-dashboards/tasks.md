---
description: "Implementation tasks for workspace dashboards, scheduled digests and sharing"
---

# Tasks: Workspace dashboards, scheduled digests and sharing

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/dashboards.md) and [quickstart](quickstart.md).

Paths are repository-relative. New source files require the repository copyright header. Register each new route, model, worker, store and package export at its normal entry point. For each schema increment use the required uv version and Django makemigrations, commit the generated migration and generated apps/api/migrations_lockfile.txt together, and verify migration-check. Apply the contract's authentication, status codes and atomic rejection semantics throughout. Write each story's tests before implementing the behavior.

## Phase 1: Setup

- [X] T001 [P] Pin Pillow as a direct runtime dependency in `apps/api/pyproject.toml` and regenerate `apps/api/uv.lock` with the repository-required uv version.

- [X] T002 [P] Create reusable East/West workspace fixtures, including eight high-priority items, a restricted editor and a guest, in `apps/api/plane/tests/contract/app/dashboard_fixtures.py`.

## Phase 2: Foundational prerequisites

- [X] T003 Define and register the workspace report, grant, widget and settings models in `apps/api/plane/db/models/workspace_dashboard.py`; add their indexes, workspace integrity and additive migration without seeding reports. Implement `Dashboard.Workspace`, `Dashboard.owner`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon/emoji`, `Dashboard.audience`, `Dashboard.default filters`, `Dashboard.revision`, `Dashboard.last opened` per [data-model.md](data-model.md). Implement `Dashboard grant.Dashboard`, `Dashboard grant.workspace member`, `Dashboard grant.editor/viewer` per [data-model.md](data-model.md). Implement `Widget.Dashboard`, `Widget.kind`, `Widget.title`, `Widget.x/y/w/h`, `Widget.selected projects`, `Widget.measure`, `Widget.grouping`, `Widget.filters`, `Widget.table columns/order or external configuration`, `Widget.revision` per [data-model.md](data-model.md). Implement `Workspace dashboard settings.Workspace`, `Workspace dashboard settings.local publication switch and generation`, `Workspace dashboard settings.internal host/CIDR permissions`, `Workspace dashboard settings.digest display name` per [data-model.md](data-model.md).

- [X] T004 Implement server-side rollout, instance switches and policy generations in `apps/api/plane/license/api/views/configuration.py` and workspace admin settings GET/PATCH in `apps/api/plane/app/views/workspace/dashboard_settings.py`. Expose effective rollout to clients and wire instance switches into `apps/admin/app/(all)/(dashboard)/general/form.tsx`.

- [X] T005 Implement a common visibility predicate, current principal/project resolver and separate read, edit, management and publication capabilities in `apps/api/plane/app/permissions/dashboard.py`. Check workspace gate and live memberships before child lookups or reusable results.

- [X] T006 Define separate interactive, delivery and public DTOs, operation payloads and capability types from contracts/dashboards.md in `packages/types/src/workspace-dashboard.ts`; export from the package entry point.

## Phase 3: US1 — Build and read a regional report (P1, MVP)

**Goal**: Save and present a shared report with viewer-scoped results.

**Independent test**: Reopen the saved grid as Lena (eight) and guest (three) in both cache orders. Check drill and exports, remove membership, then verify immediate filtering. Guest filters leave Lena’s five-minute presentation at saved defaults.

- [X] T007 [P] [US1] Cover list/create/detail/update/delete, workspace audience, picker/preview, widget CRUD, bulk layout, results and table/drill/CSV/PNG routes with access, revision and concurrent limit cases in `apps/api/plane/tests/contract/app/test_dashboard_report.py`.

- [X] T008 [P] [US1] Test scoped measures, multi-valued joins, empty results, filter intersections, presentation defaults, cache eligibility and renderer output including Unicode in `apps/api/plane/tests/unit/test_dashboard_results.py`.

- [X] T009 [US1] Implement create/list/detail/update/delete and owner workspace-sharing flow in `apps/api/plane/app/views/workspace/dashboard.py`; lock revision-checked writes, audit creation/sharing/deletion and invalidate children atomically. Register workspace dashboard URLs in `apps/api/plane/app/urls/__init__.py`.

- [X] T010 [US1] Validate discriminated widget configuration, owner project options and whole-grid geometry in `apps/api/plane/app/serializers/dashboard_widget.py`; implement revision-checked widget CRUD and atomic layout writes under dashboard lock in `apps/api/plane/app/views/workspace/dashboard_widget.py`.

- [X] T011 [US1] Build the shared Analytics-scoped relation and Number, Bar, Line, Pie/Donut and Table evaluators in `apps/api/plane/app/services/dashboard_query.py`. Support all specified measures, dimensions, date axes, filters, selected columns, oldest-open ordering and 50-row display cap.

- [X] T012 [US1] Implement authorization-first, audience/filter/scope/revision-keyed Redis reuse and coalesced misses in `apps/api/plane/app/services/dashboard_cache.py`; enforce the 600-second ceiling. Serve picker, viewer preview and ordered bulk results and record opens in `apps/api/plane/app/views/workspace/dashboard_results.py`.

- [X] T013 [US1] Implement table actions, cursor-based bar/slice drill, spreadsheet-safe underlying-item CSV and PNG routes in `apps/api/plane/app/views/workspace/dashboard_exports.py`; reuse the authorized query context and build the shared light-mode Pillow renderer in `apps/api/plane/app/services/dashboard_png.py`.

- [X] T014 [US1] Implement typed API calls in `packages/services/src/workspace-dashboard.service.ts`; register the workspace MobX store in `apps/web/store/root.store.ts` with persisted defaults and per-tab overrides separated in `apps/web/store/workspace-dashboard.store.ts`.

- [X] T015 [US1] Register list, detail and presentation routes in `apps/web/app/routes/core.ts` and the gated accessible list entry in `apps/web/components/workspace/sidebar/workspace-menu.tsx`; implement empty, create, edit, share-to-workspace and delete flows in `apps/web/components/dashboards/report.tsx`.

- [X] T016 [US1] Build measure/project/filter pickers, visualizations, accessible drag/keyboard resize, atomic layout save and conflict feedback in `apps/web/components/dashboards/builder.tsx`. Wire table, drill and download actions and a chrome-free presentation that starts with defaults, polls every five minutes and cancels on exit.

- [X] T017 [US1] Track last opens and implement batched, deduplicated owner/default warming for the indexed seven-day activity window in `apps/api/plane/bgtasks/dashboard_refresh.py`; register ten-minute dispatch and isolated capacity in `apps/api/plane/celery.py`. Recheck gates and current owner access on execution.

## Phase 4: US2 — Maintain and reuse a shared layout (P1)

**Goal**: Collaborate on a report and create an independently owned copy.

**Independent test**: Use a private report with an editor and named viewer. Verify owner options and editor-limited preview, private guest clone isolation, and immediate denial after removing the viewer.

- [X] T018 [P] [US2] Test sharing, metadata-only management, transfer, duplicate and grant removal against warm reads in `apps/api/plane/tests/contract/app/test_dashboard_sharing.py`.

- [X] T019 [P] [US2] Test role transitions, guest ownership and transactional deep copies with no inherited grants, schedules or publication in `apps/api/plane/tests/unit/test_dashboard_copy.py`.

- [X] T020 [US2] Implement sharing/grant replacement, metadata-only admin listing and transfer in `apps/api/plane/app/views/workspace/dashboard_sharing.py`; validate roles, preserve selections, update owner/revision atomically and audit sharing changes.

- [X] T021 [US2] Implement viewer duplication in `apps/api/plane/app/services/dashboard_copy.py` and expose duplicate POST in `apps/api/plane/app/views/workspace/dashboard.py`. Copy defaults and widget configuration into new private identities and handle guest ownership.

- [X] T022 [US2] Connect people/audience controls, transfer, administrative management and duplicate entry points to typed service methods in `packages/services/src/workspace-dashboard.service.ts` and `apps/web/components/dashboards/sharing.tsx`; apply returned capabilities on the report and list.

## Phase 5: US3 — Track an external metric (P2)

**Goal**: Configure, test and retain an external reading alongside Plane results.

**Independent test**: With an approved internal fixture, test and save a credentialed number, duplicate it, then fail the next fetch. Verify masked settings, independent readings, retained value and warning, and unavailable on first failure.

- [X] T023 [P] [US3] Test source policy/settings, saved-secret retention, external test/diagnostic authorization and numeric exports in `apps/api/plane/tests/contract/app/test_dashboard_external.py`.

- [X] T024 [P] [US3] Test redirect policy, origin-bound credentials, deadlines, size bounds, finite selectors, obsolete writes and independent clone sampling in `apps/api/plane/tests/unit/test_dashboard_external.py`.

- [X] T025 [US3] Add connection and history models, indexes and generated migration in `apps/api/plane/db/models/dashboard_external.py`. Implement `External connection.One external widget`, `External connection.approved URL`, `External connection.optional header name`, `External connection.sealed value and destination binding`, `External connection.JSON selector`, `External connection.unit`, `External connection.interval`, `External connection.due time`, `External connection.revision` per [data-model.md](data-model.md). Implement `External attempt/sample.Connection revision`, `External attempt/sample.attempted time`, `External attempt/sample.status`, `External attempt/sample.redacted excerpt`, `External attempt/sample.error category`, `External attempt/sample.last good number/time`, `External attempt/sample.numeric sample history` per [data-model.md](data-model.md).

- [X] T026 [US3] Implement the shared bounded reader in `apps/api/plane/app/services/dashboard_external.py` using existing pinned transport, workspace-specific destination checks at save and each hop, unconditional loopback rejection, TLS verification, redirect cap, total deadline and capped/redacted responses per research.md. Seal header values with the existing encryption utility and implement retain/replace/remove.

- [X] T027 [US3] Integrate external configuration, editor test and private diagnostic endpoints in `apps/api/plane/app/views/workspace/dashboard_external.py`; extend `apps/api/plane/app/services/dashboard_copy.py` for independent sealed connections, and results/table/CSV/PNG paths for samples, units and warnings.

- [X] T028 [US3] Claim due reads on their own queue in `apps/api/plane/bgtasks/dashboard_external.py` and register dispatch in `apps/api/plane/celery.py`. Recheck effective settings, persist revision-matched attempts and preserve last good samples on failure.

- [X] T029 [US3] Wire external settings, source editor, retained-secret indicator, test preview and numeric/sparkline widget into `apps/web/components/dashboards/external-metric.tsx` and `apps/web/components/dashboards/settings.tsx` using the workspace service.

## Phase 6: US4 — Deliver the Monday digest (P2)

**Goal**: Send the same owner-scoped report separately to each subscriber.

**Independent test**: Schedule Monday 08:00 Europe/Warsaw for a member and external inbox. Compare sender, inline numbers, PNGs and table CSV bytes. Unsubscribe the external address, send now and retry; verify one remaining delivery.

- [X] T030 [P] [US4] Cover digest CRUD, limits under concurrent edits, manual send idempotency, unsubscribe and separate SMTP envelopes in `apps/api/plane/tests/contract/app/test_dashboard_digest.py`.

- [X] T031 [P] [US4] Test calendar gaps/folds, absent month days, immutable owner snapshots, opt-outs and retry/reconciliation states in `apps/api/plane/tests/unit/test_dashboard_delivery.py`.

- [X] T032 [US4] Add schedule, subscription, run and individual delivery persistence with generated migration and due/unique indexes in `apps/api/plane/db/models/dashboard_digest.py`. Implement `Digest.Dashboard`, `Digest.subject`, `Digest.local time`, `Digest.IANA timezone`, `Digest.frequency`, `Digest.weekdays or month day`, `Digest.next due UTC`, `Digest.last send` per [data-model.md](data-model.md). Implement `Subscription.Digest`, `Subscription.member reference or normalized external address`, `Subscription.subscription state`, `Subscription.token digest` per [data-model.md](data-model.md). Implement `Digest run and delivery.Digest`, `Digest run and delivery.trigger`, `Digest run and delivery.occurrence/manual request key`, `Digest run and delivery.owner/scope/definition at render`, `Digest run and delivery.private snapshot reference`, `Digest run and delivery.timestamps`, `Digest run and delivery.recipient count`, `Digest run and delivery.run`, `Digest run and delivery.destination`, `Digest run and delivery.status` per [data-model.md](data-model.md).

- [X] T033 [US4] Implement recurrence calculation in `apps/api/plane/app/services/dashboard_schedule.py`; add owner/editor CRUD, locked capacity checks, idempotent Send now and recipient-bound signed-out unsubscribe confirmation/POST in `apps/api/plane/app/views/workspace/dashboard_digest.py`. Register authenticated and signed-out routes separately.

- [X] T034 [US4] Register at-least-once-per-minute due dispatch with dedicated capacity in `apps/api/plane/celery.py`; atomically claim/advance schedules and enqueue the same durable run pipeline for scheduled and manual triggers in `apps/api/plane/bgtasks/dashboard_digest.py`.

- [X] T035 [US4] Render one private, immutable current-owner/default snapshot per run and send individual HTML/text messages using the configured sender, inline values, widget PNGs and reported table CSVs in `apps/api/plane/app/services/dashboard_delivery.py`. Normalize recipients, recheck gate/dashboard/subscription before submission, reconcile ambiguous SMTP, release artifacts and audit submitted count and trigger once.

- [X] T036 [US4] Add digest schedule/recipient editing, status and Send now controls in `apps/web/components/dashboards/digests.tsx` and sender-name setting in `apps/web/components/dashboards/settings.tsx`; connect typed service calls.

## Phase 7: US5 — Publish a reversible wiki report (P2)

**Goal**: Publish and embed a revocable aggregate-only report.

**Independent test**: Open both URLs signed out. Inspect a ten-row table across HTML, JSON, tabular views and downloads. Verify count only and immediate denial on all warm resources after rotation, disablement or deletion, including after settings are re-enabled.

- [X] T037 [P] [US5] Test publish/rotate/disable, link and embed issuance, settings generations, expiry, transfer and warm widget/export revocation in `apps/api/plane/tests/contract/app/test_dashboard_publication.py`.

- [X] T038 [P] [US5] Test allowlisted public schemas, anonymized contact-derived labels, ten-row count-only assets and zero definition reads on warm hits in `apps/api/plane/tests/unit/test_dashboard_public.py`.

- [X] T039 [US5] Create the indexed guard model and generated migration in `apps/api/plane/db/models/dashboard_publication.py`; bind embed audience, dashboard, epoch and expiration, and synchronize guard with definition edits, transfer, deletion and setting transitions. Implement `Publication guard.Dashboard`, `Publication guard.workspace`, `Publication guard.current owner`, `Publication guard.definition revision`, `Publication guard.active anchor`, `Publication guard.publication epoch`, `Publication guard.issued setting epochs`, `Publication guard.enabled` per [data-model.md](data-model.md).

- [X] T040 [US5] Implement owner/admin publish, rotate and disable plus authorized owner/editor link and fresh embed issuance in `apps/api/plane/app/views/workspace/dashboard_publication.py`; enforce both policy levels, revoke predecessor codes and audit transitions.

- [X] T041 [US5] Implement anonymous report, widget, aggregate table, CSV and PNG reads in `apps/api/plane/space/views/dashboard.py` and register in `apps/api/plane/space/urls/__init__.py`. Check live gate, guard, expiry, widget binding and owner scope before cache access. Project only approved aggregates before serialization/rendering, record opens and apply no-store to every response.

- [X] T042 [US5] Implement signed-out SSR page and embed loaders/rendering in `apps/space/app/dashboard.tsx` and `apps/space/app/routes.ts` with safe aggregate actions and ordinary download links. Route both root paths through `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`, preserve browser URLs, restrict framing to intended embed hosts and verify effective response headers.

- [X] T043 [US5] Connect publication lifecycle, copy link, copy iframe and local policy controls in `apps/web/components/dashboards/publication.tsx` and `apps/web/components/dashboards/settings.tsx`; apply capabilities, status and effective settings to every action.

## Phase 8: Polish and cross-cutting concerns

- [X] T044 [P] Instrument creations per workspace, distinct weekly viewers per dashboard, sends, embed loads, published fraction, median/p95 compute time, eligible reuse, refresh duration and per-workspace fetch success/latency in `apps/api/plane/app/services/dashboard_metrics.py`. Emit events at successful operations with bounded metric dimensions.

- [X] T045 [P] Add linked building, digest and embedding help articles in `apps/web/components/dashboards/help.tsx` and expose them from the report UI and `apps/web/components/workspace/sidebar/help-section/root.tsx`. Localize feature strings from `packages/i18n/src/locales/en/workspace.json` across every locale and run sync:check.

- [X] T046 Configure the server rollout in `apps/api/plane/app/permissions/dashboard.py` for Cloud design partners on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed 1.13 in April. Verify disabling eligibility suspends all surfaces and workers while preserving configuration.

- [ ] T047 Run the isolated unit/contract suites, migration check, pnpm checks and all regional browser, SMTP, concurrency and both-proxy scenarios in `specs/001-workspace-dashboards/quickstart.md`, including partner completion of the review without rebuilding charts.
  - Automated checks and regional review results are recorded in [quickstart.md](quickstart.md#implementation-verification-24-december-2026). The independent partner trial remains open because no participant was available.

- [X] T048 Execute the capacity runs in `specs/001-workspace-dashboards/quickstart.md`; record cold/warm latency, eligible reuse, definition queries, refresh throughput and due-to-submit delay against SC-001–004 while checking scope and revocation under traffic.

## Dependencies and execution order

Setup → foundation → US1. US2 builds on US1 authoring; US3 completes the external-connection branch of US2 duplication. US4 and US5 each use the US1 query/renderer and US2 ownership lifecycle. Both can be tested with Plane-only fixtures. Include US3 external widgets in final integrated runs. All stories → polish and capacity acceptance.

Within each phase complete the tests first, then persistence, services, routes and client integration in listed order. Serialize edits to shared URL registries, service exports, worker registration and migration lockfile.

## Parallel execution examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T007 contract cases and T008 query/renderer unit cases |
| US2 | T018 sharing contracts and T019 copy/role unit cases |
| US3 | T023 external API contracts and T024 reader unit cases |
| US4 | T030 mail contracts and T031 calendar/delivery unit cases |
| US5 | T037 publication contracts and T038 anonymous projection unit cases |

## Implementation strategy

Deliver phases 1–3 as the MVP. Demonstrate the eight-versus-three report through the normal workspace entry point before adding collaborative maintenance. Validate each later story at its independent test checkpoint. Run the integrated regional review and capacity gates before widening rollout.
