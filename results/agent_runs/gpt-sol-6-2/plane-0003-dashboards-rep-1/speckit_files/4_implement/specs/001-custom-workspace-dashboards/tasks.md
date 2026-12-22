---
description: "Implementation tasks for Custom Workspace Dashboards"
---

# Tasks: Custom Workspace Dashboards

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

**Conventions** Paths are repository-relative. New filenames identify planned destinations. [P] identifies work that can run alongside the listed companion tasks once their prerequisites are available. Data model citations use the field names from the entity inventory.

## Phase 1: Setup

- [X] T001 Verify the pinned uv, Node and pnpm environments and local API, Redis, worker, mail capture and browser setup using `apps/api/pyproject.toml`, `docker-compose-local.yml`, `docker-compose-test.yml` and `specs/001-custom-workspace-dashboards/quickstart.md`.

## Phase 2: Foundational prerequisites

- [X] T002 [P] Define workspace dashboard availability and settings resolution in `apps/api/plane/app/views/dashboard_settings.py`, implementing `Workspace and instance settings.Workspace flag`, `Workspace and instance settings.public sharing control`, `Workspace and instance settings.sender name`, `Workspace and instance settings.approved hosts and CIDRs` and `Workspace and instance settings.Instance public and external controls and self-managed policy` from `data-model.md`. Reuse authenticated settings and feature flag infrastructure.
- [X] T003 [P] Extract the active project eligibility predicate to `apps/api/plane/app/permissions/analytics_scope.py`, preserve its use in `apps/api/plane/app/views/analytic/base.py` and verify existing Analytics scope coverage under `apps/api/plane/tests/`.
- [X] T004 [P] Define shared dashboard revisions, capabilities, filters, discriminated widget configuration and render/action payloads in `packages/types/src/dashboard.ts` and expose them through `packages/types/src/index.ts`.

## Phase 3: US1 — Build and co-edit an operations dashboard (P1, MVP)

**Goal** Create and maintain a private operations dashboard with a co-editor.

**Independent test** Create a private board, grant a narrower-scope editor access, compare owner project picker choices and editor results, then verify a rejected 25th widget leaves the persisted layout intact. Verify an ungranted admin can manage the board without reading its results.

- [X] T005 [P] [US1] Add lifecycle, revision conflict, grants, owner picker, result scope and widget/layout API contract coverage in `apps/api/plane/tests/contract/test_dashboard_authoring.py`.
- [X] T006 [P] [US1] Add unit coverage for grid and widget configuration validation in `apps/api/plane/tests/unit/test_dashboard_authoring.py` and editor capability and layout handling in `apps/web/components/dashboards/editor.test.tsx`.
- [X] T007 [US1] Implement base dashboard, grant and widget persistence in `apps/api/plane/db/models/dashboard.py` and register models in `apps/api/plane/db/models/__init__.py`. Implement `Dashboard.Workspace`, `Dashboard.owner user`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon or emoji`, `Dashboard.visibility`, `Dashboard.saved filter JSON`, `Dashboard.revision`, `Dashboard.last opened`, `Dashboard.deletion timestamp`, `Dashboard grant.Dashboard`, `Dashboard grant.workspace user`, `Dashboard grant.editor or viewer role`, `Widget.Dashboard`, `Widget.type`, `Widget.title`, `Widget.grid x/y/width/height`, `Widget.typed configuration JSON` and `Widget.optional approved source reference` from `data-model.md`. Add the source relation in US5. Generate the base migration and lockfile with makemigrations in `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt`.
- [X] T008 [US1] Centralize current actor, workspace membership, visibility and action policy in `apps/api/plane/app/permissions/dashboard.py`. Cover owner, editor, viewer, guest and administrative management without data access. Resolve the current owner's eligible picker projects with T003.
- [X] T009 [US1] Validate authored filters, scoped relations, widget types, measures, axes and table columns in `apps/api/plane/app/serializers/dashboard.py`. Enforce `Widget.grid x/y/width/height`, `Widget.typed configuration JSON`, `Dashboard.saved filter JSON` and `Dashboard.revision` from `data-model.md` with transactional dashboard locking in `apps/api/plane/app/views/dashboard_mutations.py`. Preserve state on rejected writes, preserve project selections across owner transfer and provide deletion cleanup for subsequent integrations.
- [X] T010 [US1] Implement feature-gated list/create, detail/update/delete, transfer, grants, owner picker, layout and widget CRUD from `contracts/interfaces.md` in `apps/api/plane/app/views/dashboard.py`, `apps/api/plane/app/urls/dashboard.py` and `apps/api/plane/app/urls/__init__.py`. Include management-only metadata and 409 for stale authored revisions.
- [X] T011 [US1] Implement combined saved/widget filters and viewer-scoped Number, Bar, Line, Pie/Donut and Table results in `apps/api/plane/app/views/dashboard_results.py`. Apply T003 before any query, use research measure and bucket semantics and enforce `Widget.typed configuration JSON` table projection and display bounds from `data-model.md`. Register the single results read with per-widget error states in `apps/api/plane/app/urls/dashboard.py`.
- [X] T012 [P] [US1] Build the 12-column edit/readonly grid, widget config forms, owner picker states and result renderers with Propel and Recharts in `apps/web/components/dashboards/editor.tsx`, `apps/web/components/dashboards/grid.tsx` and `apps/web/components/dashboards/widget.tsx` against T004 and the interface contract.
- [X] T013 [P] [US1] Implement workspace dashboard API calls, revision handling, refresh and editor state in `apps/web/services/dashboard.service.ts` and `apps/web/store/dashboard.store.ts` against the interface contract.
- [X] T014 [US1] Wire flagged sidebar navigation, list and management controls, grants, transfer and dashboard editing into `apps/web/app/routes.ts` and `apps/web/components/dashboards/workspace.tsx`. Add English labels in `packages/i18n/src/locales/en/navigation.json` and `packages/i18n/src/locales/en/workspace.json` and sync translations.

## Phase 4: US2 — View, investigate and reuse a shared dashboard (P1)

**Goal** Let each viewer investigate their own data scope, make a private copy and present the dashboard.

**Independent test** Warm results as owner and compare counts, exports and drill-in as a narrower-scope guest and a viewer with no projects. Change personal filters and revoke access, verify the next request, duplicate and edit the private copy, then observe a five-minute fullscreen refresh.

- [X] T015 [P] [US2] Add results, actions and duplication API contracts for warm/cold scope, current grant and membership removal, personal overrides, bucket checks, exports and guest copies in `apps/api/plane/tests/contract/test_dashboard_viewing.py`.
- [X] T016 [P] [US2] Add unit coverage for cache keys, coalescing and expiry in `apps/api/plane/tests/unit/test_dashboard_preparation.py` and personal filters and fullscreen refresh in `apps/web/components/dashboards/viewer.test.tsx`.
- [X] T017 [US2] Add personal override precedence, current-scope action handling, validated bucket drill-in, view-as-table, PNG and source CSV to `apps/api/plane/app/views/dashboard_results.py`, `apps/api/plane/app/views/dashboard_actions.py` and `apps/api/plane/app/urls/dashboard.py`. Recheck authorization on generated asset retrieval and sanitize names and CSV cells.
- [X] T018 [US2] Implement transactional private duplication in `apps/api/plane/app/views/dashboard_mutations.py` and `apps/api/plane/app/urls/dashboard.py`. Implement the copy rules for `Dashboard.owner user`, `Dashboard.visibility`, `Dashboard.saved filter JSON` and `Widget.typed configuration JSON` from `data-model.md`, fresh sharing/digest state and limited guest capabilities from `apps/api/plane/app/permissions/dashboard.py`.
- [X] T019 [US2] Implement Redis lookup, coalesced misses and recently active contexts in `apps/api/plane/app/views/dashboard_preparation.py` and connect T011/T017. Authorize and resolve current scope before lookup. Key by workspace, dashboard revision, exact eligible projects, projection, widget and canonical filters with resolved relative windows. Bypass preparation for personal overrides and enforce the expiry and activity rules for `Dashboard.revision` and `Dashboard.last opened` in `data-model.md`.
- [X] T020 [US2] Schedule batched saved-filter preparation every ten minutes with `apps/api/plane/bgtasks/dashboard_preparation.py` and `apps/api/plane/settings/common.py`. Refresh equivalent active scopes together, revalidate current scope and revision and keep owner and viewer projections separate.
- [X] T021 [P] [US2] Build personal filter, drill-in, actions, private copy and navigation-free presentation UI in `apps/web/components/dashboards/viewer.tsx` and `apps/web/components/dashboards/presentation.tsx`, using the existing service/store contracts and refreshing every five minutes.
- [X] T022 [US2] Integrate readonly actions and presentation with `apps/web/components/dashboards/workspace.tsx`, `apps/web/services/dashboard.service.ts` and `apps/web/store/dashboard.store.ts`. Add and sync viewer strings via `packages/i18n/src/locales/en/workspace.json`.

## Phase 5: US3 — Send a scheduled report to stakeholders (P2)

**Goal** Deliver one owner-scoped snapshot per run to current subscribers.

**Independent test** Schedule a Monday 08:00 Europe/Warsaw digest for a member and an external recipient, send manually, unsubscribe one and verify later runs reach the remaining address. Replay the occurrence and verify one handoff per subscriber.

- [X] T023 [P] [US3] Add digest CRUD, Send now and unsubscribe contracts in `apps/api/plane/tests/contract/test_dashboard_digests.py`, including limits and permissions.
- [X] T024 [P] [US3] Add recurrence, scope recheck, delivery deduplication, suppression and ambiguous handoff unit tests in `apps/api/plane/tests/unit/test_dashboard_digests.py` and owner-scope disclosure and Send now UI unit coverage in `apps/web/components/dashboards/digests.test.tsx`.
- [X] T025 [US3] Implement digest storage in `apps/api/plane/db/models/dashboard_digest.py` and register it in `apps/api/plane/db/models/__init__.py`. Implement `Digest.Dashboard`, `Digest.schedule kind`, `Digest.weekday set or month day`, `Digest.local time`, `Digest.IANA timezone`, `Digest.next due UTC`, `Digest.subject`, `Digest.enabled state`, `Subscription.Digest`, `Subscription.member user or normalized external email`, `Subscription.token digest`, `Subscription.unsubscribed timestamp`, `Digest run and delivery.scheduled occurrence`, `Digest run and delivery.manual request key`, `Digest run and delivery.trigger`, `Digest run and delivery.captured owner/scope`, `Digest run and delivery.snapshot reference`, `Digest run and delivery.status`, `Digest run and delivery.run` and `Digest run and delivery.normalized recipient` in `data-model.md`. Generate migrations and `apps/api/migrations_lockfile.txt`.
- [X] T026 [US3] Implement transactional recurrence and configuration in `apps/api/plane/app/views/dashboard_digests.py` and endpoint registrations in `apps/api/plane/app/urls/dashboard.py`. Enforce the `Digest.schedule kind` and `Subscription.member user or normalized external email` rules in `data-model.md`, DST gap/overlap and short-month semantics, suppression across edits and idempotent manual enqueue.
- [X] T027 [P] [US3] Build owner-scoped immutable snapshot rendering with T011 and T017 in `apps/api/plane/bgtasks/dashboard_digest_render.py` and `apps/api/templates/emails/dashboard_digest.html`. Validate a compatible server PNG renderer against browser output and include light-theme widget PNGs, inline numbers, table CSVs and private expiring assets as specified by `Digest run and delivery.snapshot reference` in `data-model.md`.
- [X] T028 [US3] Dispatch due occurrences via Beat in `apps/api/plane/bgtasks/dashboard_digests.py` and `apps/api/plane/settings/common.py`. Share the pipeline with manual runs, deduplicate normalized recipients, recheck subscription and current owner/scope at handoff, and enforce `Digest run and delivery.scheduled occurrence`, `Digest run and delivery.manual request key`, `Digest run and delivery.status` and `Digest run and delivery.normalized recipient` from `data-model.md`. Record uncertain handoffs for reconciliation and abort remaining work if the snapshot no longer qualifies.
- [X] T029 [US3] Implement token-based unsubscribe confirmation and idempotent suppression in `apps/api/plane/space/views/dashboard_unsubscribe.py`, `apps/api/plane/space/urls/__init__.py` and `apps/space/components/dashboards/unsubscribe.tsx`, with routing in `apps/space/app/routes.ts`. Apply `Subscription.token digest` and `Subscription.unsubscribed timestamp` from `data-model.md` to both delivery paths.
- [X] T030 [P] [US3] Build digest schedule and recipient management with pre-save owner scope and table attachment disclosure and Send now in `apps/web/components/dashboards/digests.tsx` against the interface contract.
- [X] T031 [US3] Wire digest capability, API calls, sender name settings and locale sync through `apps/web/components/dashboards/workspace.tsx`, `apps/web/services/dashboard.service.ts`, `apps/web/components/dashboards/settings.tsx` and `packages/i18n/src/locales/en/workspace-settings.json`.

## Phase 6: US4 — Publish and embed a dashboard (P2)

**Goal** Publish aggregate reporting and revoke public pages, embeds and actions on their next request.

**Independent test** Load page and iframe anonymously, compare owner-scoped aggregates and table row counts through display and export, then rotate and disable publication and retry prior tokens and direct actions.

- [X] T032 [P] [US4] Add management, anonymous read and widget action contracts covering expiry, rotation, deletion, scope changes and policy controls against warm results in `apps/api/plane/tests/contract/test_dashboard_publication.py`.
- [X] T033 [P] [US4] Add unit coverage for generation transitions and aggregate label redaction in `apps/api/plane/tests/unit/test_dashboard_publication.py` and denied-request UI in `apps/space/components/dashboards/public-dashboard.test.tsx`.
- [X] T034 [US4] Implement persistence in `apps/api/plane/db/models/dashboard_publication.py` and register it in `apps/api/plane/db/models/__init__.py`. Apply `Publication and embed.Dashboard`, `Publication and embed.current generation`, `Publication and embed.active state`, `Publication and embed.public token digest`, `Publication and embed.issue/revoke timestamps`, `Publication and embed.generation`, `Publication and embed.token digest` and `Publication and embed.expiry` from `data-model.md`. Generate migrations and `apps/api/migrations_lockfile.txt`.
- [X] T035 [US4] Implement publication management, atomic rotation/revocation and generation of fresh embed URLs in `apps/api/plane/app/views/dashboard_publication.py` and `apps/api/plane/app/urls/dashboard.py`. Apply current permission and `Publication and embed.current generation` and `Publication and embed.expiry` from `data-model.md`. Revoke on deletion and enforce both default-on public policy layers.
- [X] T036 [US4] Implement the anonymous aggregate projection and Space reads/actions in `apps/api/plane/space/views/dashboard_publication.py`, `apps/api/plane/space/urls/__init__.py` and `apps/api/plane/urls.py`. Check token, active owner and policy at each read/export before prepared lookup, register public and embed activity for preparation, redact contact-bearing labels and restrict table output to counts. Protect token-bearing responses from shared caching.
- [X] T037 [P] [US4] Build readonly public and iframe views with safe actions and unavailable state in `apps/space/components/dashboards/public-dashboard.tsx` and `apps/space/app/routes.ts` against the anonymous contract. Configure the dedicated embed framing exception in `apps/api/plane/settings/production.py` and verify deployed response headers.
- [X] T038 [P] [US4] Build sharing controls and iframe code generation UI in `apps/web/components/dashboards/publication.tsx` against the management contract.
- [X] T039 [US4] Connect owner/editor/admin sharing capabilities and workspace and instance public controls through `apps/web/components/dashboards/workspace.tsx`, `apps/web/components/dashboards/settings.tsx`, `apps/admin/app/routes.ts`, `apps/admin/components/dashboards/settings.tsx` and `apps/api/plane/license/urls.py`. Add and sync strings in `packages/i18n/src/locales/en/workspace-settings.json`.

## Phase 7: US5 — Add an external metric (P3)

**Goal** Show an approved numeric JSON metric with a warning when its reading becomes stale.

**Independent test** Test and save a controlled numeric source, then fail a refresh and compare editor and viewer output. Verify an approved self-managed internal source works, policy rejects unapproved destinations, and disabling external metrics stops queued fetches.

- [X] T040 [P] [US5] Add save/test/result/export and policy API contracts in `apps/api/plane/tests/contract/test_dashboard_external_metrics.py`, including redacted previews, credential presence, duplication, stale and unavailable states.
- [X] T041 [P] [US5] Add unit coverage using controlled destinations and a fake transport in `apps/api/plane/tests/unit/test_dashboard_external_metrics.py` for destination policy decisions, origin binding, resource limits, numeric validation and refresh outcomes. Cover editor/viewer display in `apps/web/components/dashboards/external-metric.test.tsx`.
- [X] T042 [US5] Implement immutable source authorization and revisioned readings in `apps/api/plane/db/models/dashboard_external_metric.py`, `apps/api/plane/db/models/dashboard.py` and `apps/api/plane/db/models/__init__.py`. Implement `Metric source authorization.Workspace`, `Metric source authorization.URL`, `Metric source authorization.approved origin`, `Metric source authorization.optional header name and encrypted value`, `Metric source authorization.authorizing actor`, `Metric source authorization.revoked timestamp`, `Metric state and samples.Widget`, `Metric state and samples.configuration revision`, `Metric state and samples.next attempt`, `Metric state and samples.recent numeric values with timestamps`, `Metric state and samples.last attempt status and sanitized diagnostic` and `Widget.optional approved source reference` from `data-model.md`. Generate migrations and `apps/api/migrations_lockfile.txt`.
- [X] T043 [US5] Implement the shared destination-policy client and sanitizer in `apps/api/plane/app/views/dashboard_external_client.py` for save, connection test and polling. Enforce current instance and workspace policy, connection-time destination approval including redirects, approved-origin credentials and the specification’s 1 MB response limit and 10-second timeout. Implement `Metric source authorization.approved origin` and `Workspace and instance settings.approved hosts and CIDRs` from `data-model.md`.
- [X] T044 [US5] Wire configuration, connection preview and same-workspace copy by approved reference in `apps/api/plane/app/views/dashboard_external_metrics.py`, `apps/api/plane/app/views/dashboard_mutations.py`, `apps/api/plane/app/serializers/dashboard.py` and `apps/api/plane/app/urls/dashboard.py`. Follow `Widget.optional approved source reference` and `Metric source authorization.optional header name and encrypted value` in `data-model.md`, including fresh authorization when connection settings change, owner/editor sanitized preview bounded to the first 4 KB and readonly guest configuration.
- [X] T045 [US5] Poll independently of dashboard preparation using `apps/api/plane/bgtasks/dashboard_external_metrics.py` and `apps/api/plane/settings/common.py`. Check current policy before queued attempts, isolate the workload, reject superseded results and honor `Metric state and samples.configuration revision`, `Metric state and samples.next attempt` and `Metric state and samples.recent numeric values with timestamps` from `data-model.md`.
- [X] T046 [US5] Integrate latest value, unit, optional sparkline, stale indicators and editor diagnostics in `apps/api/plane/app/views/dashboard_results.py`, `apps/api/plane/app/views/dashboard_actions.py`, `apps/api/plane/bgtasks/dashboard_digest_render.py` and `apps/api/plane/space/views/dashboard_publication.py`. Export displayed samples and project `Metric state and samples.last attempt status and sanitized diagnostic` from `data-model.md` according to current capabilities.
- [X] T047 [P] [US5] Build connection testing, field selection, cadence, credential presence, confirmation of changed authorization and stale/unavailable UI in `apps/web/components/dashboards/external-metric.tsx` against the interface contract.
- [X] T048 [US5] Connect the widget and capability-gated settings in `apps/web/components/dashboards/editor.tsx`, `apps/web/components/dashboards/settings.tsx`, `apps/admin/components/dashboards/settings.tsx` and `apps/api/plane/license/urls.py`. Sync translations from `packages/i18n/src/locales/en/workspace-settings.json`.

## Phase 8: Polish and cross-cutting validation

- [X] T049 [P] Add lifecycle and sharing activity, creation counts, deduplicated UTC-week viewer counts, publication share and embed loads in `apps/api/plane/app/views/dashboard.py`, `apps/api/plane/app/views/dashboard_publication.py` and `apps/api/plane/space/views/dashboard_publication.py`.
- [X] T050 [P] Record computation p50/p95, peak reuse, preparation duration, weekly successful digest runs, digest ID/trigger/recipient count and external fetch success and latency by workspace in `apps/api/plane/app/views/dashboard_preparation.py` and the `apps/api/plane/bgtasks/dashboard_preparation.py`, `apps/api/plane/bgtasks/dashboard_digests.py` and `apps/api/plane/bgtasks/dashboard_external_metrics.py` workers. Exclude secrets, token values, recipients, source bodies and issue contents.
- [X] T051 [P] Document dashboard building, scheduling and embedding in `docs/custom-workspace-dashboards.md`. Record feature-flag rollout cohorts and dates from FR-034 and verify migrations begin with empty dashboard tables using `specs/001-custom-workspace-dashboards/quickstart.md`.
- [ ] T052 Run the backend contracts and unit tests, frontend unit tests and checks, migration and translation checks, browser acceptance, moderated usability and representative load validation in `specs/001-custom-workspace-dashboards/quickstart.md`. Record evidence for SC-001–006, including access changes with prepared data and both Cloud and self-managed external policy.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 → US4 → US5 → release validation
```

US2 extends the base dashboard and result contract. US3 and US4 build on US2 projections and can test with their own dashboard fixtures. Their integrations both edit shared routing, migration and web entry points, so land those sequentially. US5 integrates results into the earlier projections and delivery paths. Generate migrations serially and regenerate the lockfile through makemigrations.

## Parallel execution examples

| Story | Independent work |
|---|---|
| US1 | T005 contracts and T006 unit tests. T012 grid and T013 client state can proceed together once the foundational contracts are available. |
| US2 | T015 contracts and T016 unit tests. T021 viewer components can proceed alongside T017–T020 backend work using the agreed interfaces. |
| US3 | T023 contracts and T024 unit tests. T027 renderer and T030 editor can proceed alongside T026 scheduling after persistence is ready. |
| US4 | T032 contracts and T033 unit tests. T037 Space UI and T038 web sharing UI can proceed alongside T035–T036 integration. |
| US5 | T040 contracts and T041 unit tests. T047 widget UI can proceed alongside T043–T046 backend work. |

## Implementation strategy

1. Complete setup, foundation and US1. Validate private dashboard authoring, co-editing, owner picker behavior and viewer-scoped widget results as the MVP checkpoint.
2. Deliver US2 next for guest-safe shared reporting, investigation, duplication and presentation. Use the US2 checkpoint before enabling shared reports for design partners.
3. Add digests, public sharing and external metrics as separately verifiable increments in story order. Complete rollout and release evidence after all five.

Unit tests follow the repository development guide. API contract coverage follows the plan. Author tests against the design contracts before implementing the corresponding behavior.
