---
description: "Implementation tasks for workspace dashboards, scheduled digests and sharing"
---

# Tasks: Workspace Dashboards, Scheduled Digests & Sharing

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contracts](contracts/dashboards.md) and [validation guide](quickstart.md).

Paths are repository-relative. New Python and TypeScript files require the COPYRIGHT.txt header. For each schema increment, register the models, generate the additive migration with the pinned uv and manage.py makemigrations, and include the generated apps/api/migrations_lockfile.txt. Serialize migration generation across stories. Translate UI as it lands and maintain locale parity. In field references below, labels follow the prose in the data-model table.

Within each story, write the listed tests first and observe the relevant failure. [P] identifies work on separate files that can run together once its phase prerequisites are met.

## Phase 1 — Setup

Prepare the shared renderer and frontend test runner.

- [ ] T001 [P] Pin Pillow with the required uv version in `apps/api/pyproject.toml` and regenerate `apps/api/uv.lock` for deterministic server-side PNG rendering.

- [ ] T002 [P] Wire the workspace Vitest convention into `apps/web/package.json` and `apps/web/vitest.config.ts`; update the pnpm lockfile using catalog references.

## Phase 2 — Foundational prerequisites

Establish tenant boundaries, durable revisions and shared contracts before story work.

- [ ] T003 [P] Define audience-specific result, configuration, action and API error types in `packages/types/src/dashboard.ts` and export them from the package entry point using contracts/dashboards.md.

- [ ] T004 [P] Create board, grant and widget records and indexes in `apps/api/plane/db/models/dashboard.py`. Apply data-model.md definitions for Dashboard.Workspace, Dashboard.owner user, Dashboard.name, Dashboard.description, Dashboard.icon/emoji, Dashboard.access mode, Dashboard.saved date range/priority/labels/assignees, Dashboard.revision, Dashboard.last opened at, DashboardGrant.Board, DashboardGrant.user, DashboardGrant.editor/viewer, Widget.Board, Widget.type, Widget.title, Widget.x/y/w/h, Widget.revision, Widget.ordered project IDs, Widget.metric, Widget.axis/group, Widget.filters, Widget.selected Table columns and Widget.external settings reference.

- [ ] T005 Implement instance/workspace defaults and feature checks in `apps/api/plane/utils/dashboard_settings.py` and workspace persistence in `apps/api/plane/db/models/dashboard.py` per data-model.md Settings.Instance public/external booleans, Settings.Workspace feature gate, Settings.public boolean and Settings.sender display name. Check gates at HTTP and job entry points while retaining configuration.

- [ ] T006 Implement operation-specific authorization in `apps/api/plane/utils/dashboard_access.py`: scope all IDs to workspace and board, resolve current grant/role, separate by-ID admin management from report access, and suspend owner computations after owner departure.

- [ ] T007 Persist generation/outbox and activity rows in `apps/api/plane/db/models/dashboard.py` per data-model.md Revision/outbox and activity.Durable subject generations, Revision/outbox and activity.committed preparation events, Revision/outbox and activity.Workspace, Revision/outbox and activity.actor, Revision/outbox and activity.action, Revision/outbox and activity.board/digest identifiers, Revision/outbox and activity.trigger, Revision/outbox and activity.recipient count and Revision/outbox and activity.timestamp. Generate the foundation migration.

- [ ] T008 Implement and wire shared pre-commit fences and outbox reconciliation in `apps/api/plane/utils/dashboard_revisions.py` for membership/role, timezone, policy, ownership and report edits. Reject unfenced mutations, reopen committed generations by compare-and-set, and fail closed during Redis recovery per research.md.

## Phase 3 — Build and read a regional report (P1, MVP)

**Independent test** — Save the 3+5 fixture, reopen as owner and guest in either order, and verify counts of eight and three plus matching rows and exports. Change guest filters and verify another presentation retains saved defaults and refreshes after five minutes.

- [ ] T009 [P] [US1] Cover collection/detail, access mode, widget/layout, batched results, table, drill-in and download contracts in `apps/api/plane/tests/contract/app/test_dashboard_report.py`; include empty/revoked scope, warm cache, revision conflicts and concurrent limit writes.

- [ ] T010 [P] [US1] Cover query deduplication, cycle denominator, cache identity and CSV/PNG parity in `apps/api/plane/tests/unit/test_dashboard_results.py`.

- [ ] T011 [P] [US1] Cover grid move/resize, filter isolation, viewer actions and presentation timing in `apps/web/components/dashboards/report.test.tsx`.

- [ ] T012 [US1] Implement authenticated collection/detail, basic workspace sharing and widget CRUD/layout routes in `apps/api/plane/app/urls/dashboard.py` and `apps/api/plane/app/views/dashboard.py`; register URLconf, validate discriminated payloads, lock board, check revision and final geometry, and emit creation/deletion activity once. On deletion retire results and cancel pending work.

- [ ] T013 [US1] Implement the effective queryset and typed figures in `apps/api/plane/utils/dashboard_results.py` using existing Analytics managers and research.md measure semantics. Resolve session-over-saved filters and timezone boundaries once, intersect widget predicates and current viewer projects, and support every FR-008/009 measure, dimension and Table column.

- [ ] T014 [US1] Implement batched reads, scoped pagination/group drill-in and CSV/PNG routes in `apps/api/plane/app/views/dashboard_results.py`; authorize each read before ten-minute reuse keyed by the complete research.md scope. Share typed figure rendering and streaming contributor CSV in `apps/api/plane/utils/dashboard_exports.py`; export all contributors beyond displayed rows.

- [ ] T015 [US1] Connect typed management/results requests in `apps/web/services/dashboard.service.ts` to `apps/web/store/dashboard.store.ts`; register store, batch initial widgets, and isolate transient filters by session and board.

- [ ] T016 [US1] Register authenticated list/detail routes in `apps/web/app/routes.ts` and the gated entry in `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`; implement accessible listing, creation, identity edits, workspace visibility and delete controls in `apps/web/components/dashboards/boards.tsx`.

- [ ] T017 [US1] Implement persisted grid with pragmatic drag/resize and keyboard controls, widget add/remove, project/measure/dimension/column pickers and saved filter editing in `apps/web/components/dashboards/editor.tsx`; expose eligible owner project options via `apps/api/plane/app/views/dashboard.py`.

- [ ] T018 [US1] Render Number, Bar, Line, Pie/Donut and Table with Recharts and TanStack Table in `apps/web/components/dashboards/report.tsx`; wire session filters, scoped actions, bar/slice drill-in, empty states and navigation-free full-screen presentation with timed refresh.

## Phase 4 — Maintain and reuse a dashboard (P1)

**Independent test** — Give an editor and a guest distinct private/specific-people access. Verify the editor can select owner projects but reads personal results. Duplicate as guest, change the copy, and reopen both boards.

- [ ] T019 [P] [US2] Test access/transfer, project options and duplicate contracts in `apps/api/plane/tests/contract/app/test_dashboard_collaboration.py`, including unaffiliated admins, demotions, guest ownership and isolation from later edits.

- [ ] T020 [P] [US2] Test role-specific management and duplicate navigation in `apps/web/components/dashboards/sharing.test.tsx`.

- [ ] T021 [US2] Implement grant replacement and ownership transfer under lock in `apps/api/plane/app/views/dashboard_access.py`; register contract routes, enforce active role eligibility, refresh picker/snapshot scope on transfer, retain configured project IDs and record sharing changes.

- [ ] T022 [US2] Implement transactional viewer duplication in `apps/api/plane/utils/dashboard_duplicate.py` and expose its POST route. Create private independent board/widget IDs with copied configuration and defaults; omit grants, schedules, readings and publication.

- [ ] T023 [US2] Add editor/viewer assignment, access mode, transfer and duplicate controls in `apps/web/components/dashboards/sharing.tsx`; connect to board actions and allow by-ID administration without fetching private results.

## Phase 5 — Display a number from another system (P2)

**Independent test** — Approve a controlled self-managed source, inspect a masked test response and display its value and unit. Fail the next refresh and compare editor diagnostics with the viewer warning.

- [ ] T024 [P] [US3] Test external-test, settings, projections and duplicate credential handling in `apps/api/plane/tests/contract/app/test_dashboard_sources.py`.

- [ ] T025 [P] [US3] Test per-hop policy, bounds, reading transitions and stale-worker fencing in `apps/api/plane/tests/unit/test_dashboard_sources.py`; use controlled responses and DNS.

- [ ] T026 [P] [US3] Test retained/cleared/replaced header state and diagnostic visibility in `apps/web/components/dashboards/source-editor.test.tsx`.

- [ ] T027 [US3] Implement source, reading and approval storage and migration in `apps/api/plane/db/models/dashboard_source.py` per data-model.md ExternalSource.Widget, ExternalSource.URL, ExternalSource.optional header name/encrypted value, ExternalSource.bound destination, ExternalSource.JSON path, ExternalSource.unit, ExternalSource.cadence, ExternalSource.sparkline flag, ExternalSource.next due, ExternalSource.config version, ExternalReading.Source/version, ExternalReading.attempted at, ExternalReading.last success at/value, ExternalReading.timestamped numeric samples, ExternalReading.last status, ExternalReading.redacted excerpt and warning, and InternalSourceApproval.approved hostname/CIDR rows.

- [ ] T028 [US3] Implement the opt-in destination policy in `apps/api/plane/utils/url_security.py` and bounded shared client in `apps/api/plane/utils/dashboard_source.py`. Apply research.md pinning, TLS, redirect, secret binding, deadline, body and masked excerpt rules on save/test/refresh; parse only finite numeric readings.

- [ ] T029 [US3] Wire editor test/save and self-managed approval APIs in `apps/api/plane/app/views/dashboard_source.py`, instance external switch to the instance configuration API, and encrypted independent source copying in `apps/api/plane/utils/dashboard_duplicate.py`; enforce replacement on changed binding and never serialize the secret.

- [ ] T030 [US3] Register cadence-based reads in `apps/api/plane/bgtasks/dashboard_sources.py` and `apps/api/plane/celery.py`; fence writes by version, prune history, preserve last success on failure, reset changed measurements, and suspend jobs when disabled.

- [ ] T031 [US3] Integrate source editor, sparkline, unavailable/last-good states and numeric reading table/PNG/CSV into `apps/web/components/dashboards/source-editor.tsx` and `apps/api/plane/app/views/dashboard_results.py`. Wire workspace approvals and instance external toggle into `apps/web/components/settings/workspace/dashboard-sources.tsx` and `apps/admin/components/dashboard-settings.tsx`.

## Phase 6 — Email a weekly snapshot (P2)

**Independent test** — Schedule Monday 08:00 Europe/Warsaw to a member and external inbox. Compare separate emails’ owner-visible content. Unsubscribe one address, then Send now and verify a single delivery.

- [ ] T032 [P] [US4] Test digest CRUD, send-now, anonymous confirmation/suppression and editor-only data in `apps/api/plane/tests/contract/app/test_dashboard_digests.py`.

- [ ] T033 [P] [US4] Test recurrence/DST, caps under contention, deduplication, retry claims, suppression and byte-identical snapshot artifacts in `apps/api/plane/tests/unit/test_dashboard_delivery.py`.

- [ ] T034 [US4] Implement digest and recipient models in `apps/api/plane/db/models/dashboard_digest.py` per data-model.md Digest.Board, Digest.subject, Digest.zone, Digest.local time, Digest.frequency, Digest.weekday set or day-of-month, Digest.next due UTC, Digest.last send, DigestRecipient.Digest, DigestRecipient.normalized email, DigestRecipient.optional workspace member, DigestRecipient.origin, DigestRecipient.unsubscribed at and DigestRecipient.opaque unsubscribe token digest.

- [ ] T035 [US4] Implement claims and delivery persistence in `apps/api/plane/db/models/dashboard_digest.py` per data-model.md DigestRun.Run ID, DigestRun.digest, DigestRun.trigger, DigestRun.occurrence or manual request ID, DigestRun.snapshot version/time, DigestRun.private artifact refs, DigestRun.count, DigestRun.status, Delivery.Per-run normalized recipient, Delivery.message ID and Delivery.delivery state; generate one migration for these and the preceding digest models.

- [ ] T036 [US4] Implement editor schedule/recipient management, recurrence and immediate idempotent send-now in `apps/api/plane/app/views/dashboard_digest.py`; register routes, lock limit checks, preserve suppressions, recompute due time and return run ID on acceptance. Expose workspace-admin sender setting.

- [ ] T037 [US4] Implement minutely dispatch and separate delivery queue in `apps/api/plane/bgtasks/dashboard_digest.py` and `apps/api/plane/celery.py`; freeze current owner's saved report once, store private light-mode PNGs and Table CSVs, recheck subscription before SMTP, reconcile uncertain sends, expire artifacts and record one logical send with trigger/count.

- [ ] T038 [US4] Render sender-branded individual messages with inline figures, images, attachments and individual unsubscribe links in `apps/api/templates/emails/dashboard_digest.html`; register anonymous GET confirmation and idempotent POST suppression in `apps/api/plane/space/views/dashboard_unsubscribe.py`.

- [ ] T039 [US4] Add schedule editor, next/last send, recipients, Send now and self-only preview workflow in `apps/web/components/dashboards/digests.tsx`; connect sender control in `apps/web/components/settings/workspace/dashboard-settings.tsx`.

## Phase 7 — Publish and withdraw a steering report (P2)

**Independent test** — Publish a chart and ten-row Table, inspect signed-out page, frame and all downloads for aggregate-only data. Withdraw each policy independently and retry every warm URL immediately.

- [ ] T040 [P] [US5] Test management and all anonymous endpoints in `apps/api/plane/tests/contract/test_dashboard_publication.py`; cover rotation, expiry, reissue, policy toggles, removed widgets, warm hits, no SQL, delayed writers and Redis failure.

- [ ] T041 [P] [US5] Test public aggregate allowlists for hydration, chart labels, table and decoded PNG/CSV in `apps/api/plane/tests/unit/test_dashboard_projection.py`.

- [ ] T042 [US5] Implement publication and grant storage and migration in `apps/api/plane/db/models/dashboard_publication.py` per data-model.md Publication.Board, Publication.active generation, Publication.opaque anchor lookup, Publication.issued/withdrawn at, EmbedGrant.token lookup, EmbedGrant.generation and EmbedGrant.expiry.

- [ ] T043 [US5] Expose publication enable/read/rotate/withdraw and embed issuance in `apps/api/plane/app/views/dashboard_publication.py`; register routes, enforce management vs copy permissions, policy generations and fresh access after re-enable. Record policy activity.

- [ ] T044 [US5] Prepare allowlisted owner aggregates and artifacts in `apps/api/plane/utils/dashboard_projection.py`; use saved filters, safe labels, table counts and generic warnings for HTML, widget reads and every download.

- [ ] T045 [US5] Register public board, widget and table/CSV/PNG endpoints in `apps/api/plane/space/views/dashboard_public.py`. Apply research.md atomic primary Redis gate to every response, including artifact membership and expiry. Use private/no-store, uniform retired/unknown errors, private storage and fail-closed recovery.

- [ ] T046 [US5] Register anonymous page and frame in `apps/web/app/routes.ts`; use a public-only service and aggregate renderer in `apps/web/components/dashboards/public-report.tsx`. Add publish/rotate/copy controls and workspace/instance public settings to `apps/web/components/dashboards/sharing.tsx`, `apps/web/components/settings/workspace/dashboard-settings.tsx` and `apps/admin/components/dashboard-settings.tsx`.

- [ ] T047 [US5] Scope HTTPS frame permission to the embed document in `apps/web/caddy/Caddyfile`, `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`; verify deployed headers and signed-out cross-origin embedding.

## Phase 8 — Polish and cross-cutting validation

Complete operational behavior across all audiences and measure the rollout gates.

- [ ] T048 [P] Implement buffered last-open watermarks across app/public/embed and ten-minute partitioned owner refresh in `apps/api/plane/bgtasks/dashboard_refresh.py`; drain before seven-day scans, coalesce scoped widget work, register Beat and skip inactive, disabled or deleted boards.

- [ ] T049 [P] Expose workspace-scoped FR-033 adoption and runtime metrics in `apps/api/plane/utils/dashboard_metrics.py`; instrument opens with distinct weekly identities, creation/publication, sends, embeds, compute histograms, eligible reuse, batch duration and external attempts/success/latency. Exclude sensitive values. Integrate persisted FR-034 events in the workspace activity feed.

- [ ] T050 [P] Add localized build, schedule and embed help in `apps/web/components/workspace/sidebar/help-section/root.tsx`; verify every dashboard control and message against `packages/i18n/src/locales/en` and run locale sync checks.

- [ ] T051 Exercise every acceptance scenario and automated suite in `specs/001-workspace-dashboards/quickstart.md`, including empty workspaces, gate closure, race limits, design-partner independent completion, frontend Vitest, Docker unit/contract, pnpm check and locale parity.

- [ ] T052 Seed and measure production-shaped acceptance per `specs/001-workspace-dashboards/quickstart.md`; record cold/warm state, worker counts, SQL/queue bottlenecks, active vs inactive scan and observed SC-001–003 values under concurrent refresh and delivery. Tune batches/pools and rerun until thresholds pass before rollout.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. US3 extends US2’s duplication path. US4 and US5 can build against US1’s owner-scoped results and persisted fixtures independently of each other. Integrate US2 transfer and US3 external figures into both before final acceptance. All five stories feed Phase 8. Serialize edits to common routes, settings, Beat registration and migration graph.

| Story | Parallel example |
|---|---|
| US1 | T009–T011 cover HTTP, query and frontend behavior in separate suites. |
| US2 | T019 and T020 cover server authorization and client controls. |
| US3 | T024–T026 cover API, source client and form state. |
| US4 | T032 and T033 cover HTTP and worker semantics. |
| US5 | T040 and T041 cover credential lifecycle and output projection. |

## Implementation strategy

Deliver Phases 1–3 as the regional-report MVP and run its two-profile checkpoint before expanding scope. Add collaboration and verify private guest duplication. Introduce external readings, digest delivery and publication in separate increments, rerunning earlier checkpoints with each new widget type and audience. Use the final correctness, revocation and load measurements to evaluate the staged Cloud and self-managed rollout in plan.md.
