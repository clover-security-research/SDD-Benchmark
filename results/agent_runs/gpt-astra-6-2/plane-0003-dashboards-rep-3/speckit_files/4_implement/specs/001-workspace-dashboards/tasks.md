---
description: "Implementation tasks for workspace dashboards, scheduled digests and sharing"
---

# Tasks: Workspace Dashboards, Scheduled Digests & Sharing

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and UI contracts](contracts/dashboard-api.md) and [quickstart](quickstart.md).

Paths are relative to the repository root. Follow the contract's verbs, response shapes, status codes and audience rules for each named route. Write each story's tests first and confirm they detect the missing behavior. Include the repository copyright header on new source files. For every schema change, register the models and generate the migration and matching `apps/api/migrations_lockfile.txt` together using the repository's manage.py command. Field references below use the entity and field descriptions in the data model.

## Phase 1 — Setup

- [X] T001 [P] Pin Pillow through uv in `apps/api/pyproject.toml` and `apps/api/uv.lock` and verify import in the API and worker images.

- [X] T002 [P] Prepare shared owner, editor, guest, outsider-admin and two-project 3/7 fixtures in `apps/api/plane/tests/contract/dashboard_fixtures.py` for the quickstart scenarios.

## Phase 2 — Foundation

- [X] T003 Define shared board, grant, widget, settings and event records, active-row uniqueness, indexes, revision checks and durable repair outbox in `apps/api/plane/db/models/dashboard.py`. Register in `apps/api/plane/db/models/__init__.py` and generate the foundation migration. Implement the definitions in [data-model.md](data-model.md) for `Dashboard.Workspace`, `Dashboard.owner User`, `Dashboard.name`, `Dashboard.description`, `Dashboard.icon/emoji`, `Dashboard.audience`, `Dashboard.typed saved filters`, `Dashboard.revision`, `Dashboard.last-opened timestamp`, `DashboardGrant.Board`, `DashboardGrant.user`, `DashboardGrant.editor/viewer`, `Widget.Board FK`, `Widget.type`, `Widget.title`, `Widget.source kind`, `Widget.typed configuration`, `Widget.x`, `Widget.y`, `Widget.w`, `Widget.h`, `Widget.revision`, `Widget.last editor`, `Settings.Instance capabilities for external/public`, `Settings.Per-workspace rollout gate`, `Settings.public permission`, `Settings.sender display name`, `Settings.reporting timezone`, `Settings.normalized host/CIDR entries`, `Activity and usage.actor`, `Activity and usage.board ID`, `Activity and usage.action`, `Activity and usage.timestamp`, `Activity and usage.minimal metadata`.

- [X] T004 Implement live workspace gating, read/edit/govern capabilities, list filtering, eligible owner/editor checks and same-workspace object validation in `apps/api/plane/utils/dashboard_policy.py`. Seed independent public/external switches via `apps/api/plane/license/management/commands/configure_instance.py` and resolve workspace defaults without backfill.

- [X] T005 Define typed board, capability, revision, widget, result and error DTOs in `packages/types/src/dashboard.ts` and export them via the package entry point.

## Phase 3 — US1 · Build a regional report together (P1, MVP)

**Goal** — Create, share and collaboratively edit a board with accurate results for each reader.

**Independent test** — Create EMEA Ops as the two-project owner, invite a one-project editor, resize and reopen. Compare scoped figures, detect a concurrent edit conflict and revoke a viewer before its next read.

- [X] T006 [P] [US1] Test collection, board, sharing, transfer, owner-project options, widget/layout and results routes, limits, concurrent saves, role changes and private-board admin governance in `apps/api/plane/tests/contract/test_dashboard_editor.py`.

- [X] T007 [P] [US1] Unit-test filter intersections, distinct contributions across joined groups, empty results, guest visibility and owner/reader cache separation in `apps/api/plane/tests/unit/test_dashboard_query.py`.

- [X] T008 [P] [US1] Exercise picker, keyboard move/resize, conflict recovery and persisted layout with Vitest in `apps/web/components/dashboards/editor.test.tsx`.

- [X] T009 [US1] Validate supported metrics, groups, axes, owner project choices, filters, deterministic displayed rows and grid geometry in `apps/api/plane/app/serializers/dashboard.py`. Implement the definitions in [data-model.md](data-model.md) for `Plane configuration.owner-project selection`, `Plane configuration.Metric`, `Plane configuration.grouping/axes`, `Plane configuration.filters`, `Plane configuration.table columns`, `Plane configuration.sort`, `Plane configuration.limit`.

- [X] T010 [US1] Build the shared Analytics issue queryset and scalar, bucket and ordered table computations in `apps/api/plane/utils/dashboard_query.py`. Resolve membership, guest item visibility, workspace timezone (UTC fallback), relative dates and effective filters before cache access. Compute estimates once per item/bucket and cycle progress per data model.

- [X] T011 [US1] Batch reads, pipeline writes and coalesce misses in `apps/api/plane/utils/dashboard_cache.py`. Key by principal or equivalent visibility, tenant, revisions, audience/shape, dates, timezone, and filters. Use ten-minute reuse and compare generations before writes.

- [X] T012 [US1] Wire authenticated routes in `apps/api/plane/app/urls/dashboard.py` and `apps/api/plane/app/urls/__init__.py`. Implement collection/detail CRUD, sharing, transfer, project options, widget CRUD, layout and batch results in `apps/api/plane/app/views/dashboard.py`. Lock the board for limits and revision conflicts, cascade logical deletion, invalidate affected results and record committed lifecycle/sharing events.

- [X] T013 [US1] Connect list/detail routes in `apps/web/app/routes/core.ts`, gated sidebar navigation in `apps/web/components/workspace/sidebar/workspace-menu.tsx`, typed HTTP calls in `apps/web/services/dashboard.service.ts` and per-board MobX state in `apps/web/store/dashboard.store.ts`.

- [X] T014 [US1] Implement list, creation, governance and editor screens in `apps/web/components/dashboards/editor.tsx`. Show permitted actions, owner project options, chart/measure/group selectors, widget and saved filters, Table columns/sort, accessible drag/resize and revision conflict recovery. Render all five result types using existing chart blocks.

## Phase 4 — US2 · Read, present and reuse a dashboard (P1)

**Goal** — Inspect, export, present or copy a board using current reader access.

**Independent test** — Warm the owner count of ten. Verify the guest sees three on cold, warm and presenter reads, including rows and CSV. Filter one tab, duplicate as guest and edit the private copy independently.

- [X] T015 [P] [US2] Cover duplicate, table/drill/CSV/PNG routes, warm-cache revocation, selected bucket scope, CSV cell safety and copy exclusions in `apps/api/plane/tests/contract/test_dashboard_actions.py`.

- [X] T016 [P] [US2] Test per-tab override isolation, logout cleanup, actions and five-minute polling with fake timers in `apps/web/components/dashboards/reader.test.tsx`.

- [X] T017 [US2] Implement typed Pillow rendering and safe CSV in `apps/api/plane/utils/dashboard_render.py`. Build authenticated table, validated drill, CSV and PNG actions in `apps/api/plane/app/views/dashboard_actions.py` over the same filtered IDs and bounds as results. Paginate drill rows and use the specified signed-in CSV columns.

- [X] T018 [US2] Implement the atomic duplicate route in `apps/api/plane/app/views/dashboard_duplicate.py` for every reader including guests. Copy saved configuration with fresh identities, excluding grants, scheduling, publication and history. Register duplicate and action routes in `apps/api/plane/app/urls/dashboard.py`.

- [X] T019 [US2] Integrate viewer controls in `apps/web/components/dashboards/reader.tsx` and `apps/web/store/dashboard.store.ts`. Scope overrides by tab/user/board, clear on logout, support bar/slice drill, exports and duplicate navigation, hide chrome in full screen and refetch authorized results on the presenter timer.

## Phase 5 — US3 · Show an external operating metric (P2)

**Goal** — Configure and refresh an approved metric with origin-bound credentials.

**Independent test** — Approve an internal fixture, test and read its value, duplicate with a masked credential, then interrupt refresh. Verify stale/unavailable states, editor-only diagnostics and immediate external-off behavior.

- [X] T020 [P] [US3] Test external/test, save, clone and internal-source settings permissions, redaction, history isolation and external actions in `apps/api/plane/tests/contract/test_dashboard_external.py`.

- [X] T021 [P] [US3] Unit-test destination and redirect checks, deadlines, decoded size limits, credential handling and stale worker completion with controlled fixtures in `apps/api/plane/tests/unit/test_dashboard_source.py`.

- [X] T022 [US3] Persist protected settings, due state and bounded readings in `apps/api/plane/db/models/dashboard_external.py` and generate migration. Reset history on series change. Extend the duplicate transaction to re-protect same-origin credentials. Implement the definitions in [data-model.md](data-model.md) for `ExternalSource.external widget`, `ExternalSource.URL`, `ExternalSource.normalized origin`, `ExternalSource.header name`, `ExternalSource.encrypted value`, `ExternalSource.numeric field path`, `ExternalSource.unit`, `ExternalSource.sparkline`, `ExternalSource.interval`, `ExternalSource.settings revision`, `ExternalSource.next due`, `ExternalSource.last attempt`, `ExternalSource.status`, `ExternalSource.redacted excerpt`, `ExternalSource.last success`, `ExternalSource.timestamp`, `ExternalSource.value`, `ExternalSource.source revision`, `ExternalSource.history`.

- [X] T023 [US3] Implement save-time validation and bounded GETs in `apps/api/plane/utils/dashboard_source.py` reusing pinned transport and protected-value helpers. Enforce FR-015–018 at every hop including DNS/TLS, unconditional prohibited destinations, self-managed exceptions, origin/header mutations and redaction before storage or preview.

- [X] T024 [US3] Implement editor connection test and workspace settings routes in `apps/api/plane/app/views/dashboard_external.py`. Dispatch indexed active sources at their own intervals in `apps/api/plane/bgtasks/dashboard_external.py` via `apps/api/plane/celery.py`. Recheck gates and revision before fetch and commit. Include reading revision in results/actions and suppress disabled readings including cache hits.

- [X] T025 [US3] Wire source editor, masked header actions, value/unit/sparkline, test preview and role-specific failure display in `apps/web/components/dashboards/external.tsx`. Expose internal approvals in `apps/web/components/settings/dashboard-settings.tsx` and independent instance switches in `apps/admin/components/dashboard-settings.tsx` through existing settings screens/APIs.

## Phase 6 — US4 · Send the Monday report (P2)

**Goal** — Deliver a consistent owner-visible snapshot to each subscribed address.

**Independent test** — Schedule Warsaw Monday 08:00 for two inboxes including one external. Compare images, figures and Table attachments, unsubscribe one address and verify only the other receives Send now.

- [X] T026 [P] [US4] Test digest CRUD/send and anonymous unsubscribe contracts, limits, suppression after edits, MIME contents, owner visibility changes and idempotency in `apps/api/plane/tests/contract/test_dashboard_digest.py`.

- [X] T027 [P] [US4] Unit-test monthly skips, repeated/skipped local minutes, retry, partial delivery and ambiguous acceptance in `apps/api/plane/tests/unit/test_dashboard_delivery.py`.

- [X] T028 [US4] Create indexed scheduling, recipient suppression and idempotent run/delivery models in `apps/api/plane/db/models/dashboard_digest.py` and generate migration. Implement the definitions in [data-model.md](data-model.md) for `Digest.Board`, `Digest.creator`, `Digest.subject`, `Digest.IANA timezone`, `Digest.local time`, `Digest.recurrence`, `Digest.weekdays`, `Digest.day`, `Digest.next due UTC`, `Digest.last send`, `DigestRecipient.Digest`, `DigestRecipient.member reference`, `DigestRecipient.external address`, `DigestRecipient.canonical address`, `DigestRecipient.subscription status`, `DigestRecipient.unsubscribe handle`, `DigestRun.digest`, `DigestRun.intended local occurrence`, `DigestRun.request key`, `DigestRun.Owner`, `DigestRun.visibility/config version`, `DigestRun.snapshot reference`, `DigestRun.trigger`, `DigestRun.counts`, `DigestRun.timestamps`, `Delivery.run`, `Delivery.address`, `Delivery.status`.

- [X] T029 [US4] Implement digest CRUD and keyed Send now in `apps/api/plane/app/views/dashboard_digest.py`, wire workspace routes, and add anonymous confirmation GET/idempotent POST in `apps/api/plane/space/views/dashboard_unsubscribe.py` with reachable routing. Preserve deduplicated suppressions across edits and serialize board limits.

- [X] T030 [US4] Implement zoneinfo recurrence and minute skip-locked claims in `apps/api/plane/bgtasks/dashboard_digest.py`, register Beat in `apps/api/plane/celery.py` and reserve worker capacity. Build one saved-filter owner snapshot, one light PNG per widget, inline numbers and one displayed-column/row CSV per Table. Send individual multipart messages with sender setting and unique unsubscribe links. Recheck scope and suppression, stop stale runs, reconcile ambiguous sends, retry confirmed transient failures and expire snapshots.

- [X] T031 [US4] Connect schedule, recipients, Send now, self-addressed preview and last/next send controls in `apps/web/components/dashboards/digests.tsx` and sender-name editing in `apps/web/components/settings/dashboard-settings.tsx`.

## Phase 7 — US5 · Publish a reversible summary (P2)

**Goal** — Publish an owner-scoped summary with immediately revocable page, embed and action URLs.

**Independent test** — Inspect anonymous page, embed and each download on warm and cold reads. Confirm Table count only and safe labels. Rotate, expire and disable links, then verify retired resources return 404.

- [X] T032 [P] [US5] Test all management and anonymous routes for eligibility, expiry, rotation, transfer, deletion, restriction changes, gates and warm withdrawal in `apps/api/plane/tests/contract/test_dashboard_publication.py`.

- [X] T033 [P] [US5] Unit-test public projection, safe image labels, generation races, outage and rollback recovery in `apps/api/plane/tests/unit/test_dashboard_publication.py`.

- [X] T034 [US5] Implement publication state and generated migration in `apps/api/plane/db/models/dashboard_publication.py`. Use Django signing for embed claims. Implement the definitions in [data-model.md](data-model.md) for `Publication.Board`, `Publication.anchor`, `Publication.generation`, `Publication.enabled time`, `Publication.publication`, `Publication.issued time`, `Publication.expiry`.

- [X] T035 [US5] Implement synchronous restriction fences, durable repair and one-operation warm checks in `apps/api/plane/utils/dashboard_publication.py`. Integrate with board, membership, guest visibility, widget, source and settings mutations before commit. Reopen from authoritative state under lock after commit/rollback, deny during outages, reconcile pending fences and reject stale writers.

- [X] T036 [US5] Implement governance, rotation and editor copy/fresh embed issuance in `apps/api/plane/app/views/dashboard_publication.py` and register workspace routes. Enforce live instance/workspace gates and all contract lifetime rules.

- [X] T037 [US5] Implement cookie-independent public page/embed and table/CSV/PNG actions in `apps/api/plane/space/views/dashboard_publication.py` and `apps/api/templates/dashboard_public.html`. Use one aggregate allowlist projection for every format, generated safe labels, count-only Tables, no-store responses and current inclusion checks. Reject filters/drill. Register root paths ahead of SPA fallback in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce` with HTTPS framing confined to embeds.

- [X] T038 [US5] Integrate publish, withdraw, rotate, copy link and fresh iframe controls in `apps/web/components/dashboards/publication.tsx` and workspace public permission in `apps/web/components/settings/dashboard-settings.tsx`.

## Phase 8 — Polish and cross-cutting verification

- [X] T039 Coalesce activity from app, public page and embed opens. Implement indexed sharded ten-minute refresh of seven-day active boards in `apps/api/plane/bgtasks/dashboard_refresh.py` and register in `apps/api/plane/celery.py`. Warm only equivalent saved-filter owner results and discard obsolete queued work.

- [X] T040 Instrument FR-034 adoption, weekly usage, digest triggers/counts, compute percentiles, reuse, refresh duration and workspace fetch outcomes/latency in `apps/api/plane/utils/dashboard_metrics.py`. Verify durable events after transitions and exclude addresses, credentials and response bodies.

- [X] T041 Translate dashboard UI and settings starting in `packages/i18n/src/locales/en/workspace.json`, sync all locale keys and run the i18n sync check.

- [X] T042 Link help for board building, digests and embedding from the respective screens to `docs/dashboards/build.md`, `docs/dashboards/digests.md` and `docs/dashboards/embeds.md`.

- [ ] T043 Execute `specs/001-workspace-dashboards/quickstart.md` including Docker unit/contract suites, focused Vitest, pnpm checks, captured SMTP, real wiki embeds and SC-001–006 staging runs. Record build, fixtures, worker capacity, latency distributions, reuse, warm SQL traces, refresh throughput and post-withdrawal results against plan budgets.

- [X] T044 Document the gated rollout and rollback in `docs/dashboards/rollout.md` against the dates and acceptance gates in `specs/001-workspace-dashboards/plan.md`. Validate empty existing workspaces, no backfill and preserved configuration when gates close.

## Dependencies and execution order

Setup → foundation → US1 → US2. US3 extends the US2 copy and export paths. US4 and US5 both consume the scoped results and renderer from US1–US2. Their core implementations can use Plane-only boards independently. Integrate external-widget variants after US3 and serialize shared URL, settings, translation and migration edits. Complete all five stories before final acceptance.

## Parallel execution examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T006–T008 cover the HTTP contract, query units and grid interactions in separate files. |
| US2 | T015 and T016 cover server actions and per-tab behavior independently. |
| US3 | T020 and T021 cover API audiences and fetch policy independently. |
| US4 | T026 and T027 cover HTTP/mail contracts and clock/worker units independently. |
| US5 | T032 and T033 cover public requests and publication state transitions independently. |

## Implementation strategy

Deliver phases 1–3 as the MVP. Demonstrate the two-account editing and access-revocation scenario before adding viewer actions. Validate each subsequent story at its independent test checkpoint, then run the integrated privacy, delivery and performance scenarios before enabling each rollout cohort.
