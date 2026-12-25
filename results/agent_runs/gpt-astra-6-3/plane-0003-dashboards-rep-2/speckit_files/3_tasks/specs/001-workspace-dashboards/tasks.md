---
description: "Implementation tasks for INS-2140"
---

# Tasks: Workspace Dashboards, Scheduled Digests & Sharing

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths start at repository root. Apply COPYRIGHT.txt to new Python and TS/TSX files. Use strict types, Propel, workspace:* and catalog: conventions. Include localized strings with each UI change using the translate skill across packages/i18n/src/locales/. Tests follow the plan and quickstart. Write each story’s tests first and confirm they expose missing behavior. [P] indicates independent work within the indicated wave.

## Phase 1: Setup

- [ ] T001 [P] Pin Pillow with uv 0.12.21 in apps/api/pyproject.toml and regenerate apps/api/uv.lock.
- [ ] T002 [P] Document dedicated encryption key provisioning, disposable SMTP and HTTP fixtures and isolated worker queues in apps/api/.env.example without real secrets.

## Phase 2: Foundational prerequisites

Implement the complete additive schema together for the planned single migration. Field references use the record names and descriptive fields in data-model.md.

- [ ] T003 [P] Define scoped BaseModel records, live constraints and indexes in apps/api/plane/db/models/workspace_dashboard.py per data-model.md — WorkspaceDashboard.workspace, WorkspaceDashboard.owner, WorkspaceDashboard.name, WorkspaceDashboard.description, WorkspaceDashboard.icon/emoji, WorkspaceDashboard.mode, WorkspaceDashboard.defaults, WorkspaceDashboard.revision, WorkspaceDashboard.last_opened_at, Grant.board, Grant.user, Grant.role, Widget.board, Widget.author, Widget.title, Widget.kind, Widget.revision, Widget.x, Widget.y, Widget.w, Widget.h, Widget.settings, Widget.project links, WidgetProject.widget, WidgetProject.project.
- [ ] T004 [P] Define protected source and history storage with separate last good value in apps/api/plane/db/models/dashboard_source.py per data-model.md — Source.widget, Source.URL, Source.header, Source.header name, Source.path, Source.unit, Source.sparkline, Source.interval minutes, Source.next_due, Source.last status, Source.sanitized excerpt, Source.last success, Reading.source, Reading.configuration version, Reading.observed timestamp, Reading.finite decimal.
- [ ] T005 [P] Define schedule and suppression records in apps/api/plane/db/models/dashboard_digest.py per data-model.md — Digest.board, Digest.creator, Digest.subject, Digest.zone, Digest.local time, Digest.frequency, Digest.weekday set, Digest.day, Digest.next_due, Digest.last_sent, Digest.revision, Recipient.digest, Recipient.member, Recipient.external email, Recipient.normalized address, Recipient.unsubscribe timestamp.
- [ ] T006 [P] Implement durable unique claims in apps/api/plane/db/models/dashboard_delivery.py per data-model.md — Dispatch.digest, Dispatch.occurrence, Dispatch.manual request ID, Dispatch.trigger, Dispatch.owner, Dispatch.board revision, Dispatch.snapshot reference, Dispatch.recipient count, Dispatch.state, Delivery.dispatch, Delivery.address, Delivery.status.
- [ ] T007 [P] Implement generation and embed storage in apps/api/plane/db/models/dashboard_publication.py per data-model.md — Publication.board, Publication.generation, Publication.page token digest, Publication.protected recoverable link, Publication.issued, Publication.retired, Embed grants.generation, Embed grants.token digest, Embed grants.expiry.
- [ ] T008 [P] Implement settings and independent event and weekly usage records in apps/api/plane/db/models/dashboard_settings.py per data-model.md — Settings.workspace, Settings.enabled, Settings.public_allowed, Settings.sender name, Settings.approved host/CIDR entries, Activity and usage.workspace, Activity and usage.actor, Activity and usage.event, Activity and usage.board ID, Activity and usage.timestamp, Activity and usage.minimal changed fields, Activity and usage.digest ID, Activity and usage.trigger, Activity and usage.distinct sent count, Activity and usage.week, Activity and usage.user.
- [ ] T009 [P] Export typed board, capabilities, chart, filter, result and error contracts from packages/types/src/dashboard.ts via packages/types/src/index.ts following contracts/interfaces.md.
- [ ] T010 Register models in apps/api/plane/db/models/__init__.py and run uv run python manage.py makemigrations db -n workspace_dashboards from apps/api. Verify apps/api/plane/db/migrations/ and generated apps/api/migrations_lockfile.txt on empty and existing databases without seeding boards.
- [ ] T011 Implement default-off rollout, active membership, owner suspension, capability checks, row locking and revision conflicts in apps/api/plane/utils/dashboard_policy.py. Wire authenticated routes through apps/api/plane/app/urls/dashboard.py and apps/api/plane/app/urls/__init__.py with contract status codes.
- [ ] T012 Expose independent instance switches through apps/api/plane/license/ and apps/admin/app/routes.ts per data-model.md — Instance.public_allowed, Instance.external_allowed. Implement admin settings GET/PATCH in apps/api/plane/app/views/dashboard_settings.py and register workspace controls in apps/web/app/routes/core.ts including sender, public gate and self-managed approvals.
- [ ] T013 Implement minimal activity writes and durable usage counters in apps/api/plane/utils/dashboard_activity.py with workspace activity integration and secret-free event payloads.

**Checkpoint** — Verify gates deny direct requests before enabling a disposable workspace.

## Phase 3: User Story 1 - Build a reusable regional report (P1, MVP)

**Goal** — Build, arrange and save a private report. **Independent test** — Reopen EMEA Ops from quickstart step 1 and compare both totals of 20, ten oldest rows, layout and saved range.

### Tests

- [ ] T014 [P] [US1] Cover settings, disabled access, list/create/read/options/PATCH/results contracts, invalid grids, stale edits and atomic limits in apps/api/plane/tests/contract/app/test_dashboard_board.py.
- [ ] T015 [P] [US1] Cover research.md date boundaries, multi-label deduplication, estimates, empty cycle progress and cache isolation in apps/api/plane/tests/unit/test_dashboard_results.py.
- [ ] T016 [P] [US1] Test chart descriptor fixtures, empty states and table ordering in packages/blocks/src/dashboard/render.test.tsx.

### Implementation

- [ ] T017 [US1] Validate metadata, defaults, owner projects, complete grid, widget count, compatible measures and dimensions, line and cycle requirements, table columns, sorting and limits in apps/api/plane/app/serializers/dashboard.py using data-model.md Widget.settings and WidgetProject.project.
- [ ] T018 [US1] Implement accessible list, private create, detail, options and atomic nested edits in apps/api/plane/app/views/dashboard.py. Register routes in apps/api/plane/app/urls/dashboard.py, record creation and openings, advance revisions and sanitize descriptors.
- [ ] T019 [US1] Implement batched Analytics-compatible membership and item visibility queries in apps/api/plane/utils/dashboard_queries.py. Apply research.md filter precedence, all FR-009 dimensions and measures, stable table ties, relation prefetch and empty scope handling.
- [ ] T020 [US1] Implement Redis multi-get, leases, full scope keys, expiry and stale-write rejection in apps/api/plane/utils/dashboard_cache.py per data-model.md Computed results.computed_at and Computed results.expiry. Advance visibility revisions transactionally on relevant work and membership writes in apps/api/plane/db/models/.
- [ ] T021 [US1] Expose scoped results POST in apps/api/plane/app/views/dashboard_results.py via apps/api/plane/app/urls/dashboard.py. Reauthorize before reuse, report freshness and instrument timings and eligible hits.
- [ ] T022 [P] [US1] Schedule indexed active-board fanout in apps/api/plane/celery.py and apps/api/plane/bgtasks/dashboard_refresh.py every ten minutes for real openings within seven days. Refresh saved owner keys without extending openings or evicting valid values early. Measure sweep duration.
- [ ] T023 [P] [US1] Export read-only Number, Bar, Line, Pie/Donut and Table renderers with Recharts via packages/blocks/src/dashboard/index.tsx and packages/blocks/package.json.
- [ ] T024 [P] [US1] Implement typed requests in apps/web/services/dashboard.service.ts and observable drafts, save conflicts, late response rejection and identity resets in apps/web/store/dashboard.store.ts registered in apps/web/store/root.store.ts.
- [ ] T025 [US1] Register gated list and detail in apps/web/app/routes/core.ts and apps/web/components/workspace/sidebar/workspace-menu.tsx including guests. Build guided empty state, creation and metadata editing in apps/web/components/dashboards/list.tsx alongside unchanged Analytics.
- [ ] T026 [US1] Build project, measure, axis, table, widget filter and saved default controls in apps/web/components/dashboards/editor.tsx. Connect add/edit/remove and pointer and keyboard move/resize to atomic save and shared rendering in apps/web/components/dashboards/grid.tsx.

## Phase 4: User Story 2 - Collaborate and view work within project boundaries (P1)

**Goal** — Share safely and explore personal results. **Independent test** — Warm in both orders and verify owner 20 versus guest 12 across all outputs, then revoke access and expect empty results. Verify independent copy and five-minute presentation refresh.

### Tests

- [ ] T027 [P] [US2] Exercise access, management, transfer, delete, duplicate, detail and export contracts for all roles in apps/api/plane/tests/contract/app/test_dashboard_access.py including private admins and guest owners.
- [ ] T028 [P] [US2] Test warm-cache revocation, departure/rejoin, transfer, concurrent edits and Analytics regression in apps/api/plane/tests/integration/test_dashboard_scope.py.

### Implementation

- [ ] T029 [US2] Implement mode and grant replacement, metadata-only management, transfer and soft deletion in apps/api/plane/app/views/dashboard_access.py via apps/api/plane/app/urls/dashboard.py. Audit changes, retire publication, invalidate pending work and recompute project eligibility on transfer.
- [ ] T030 [US2] Handle departures in apps/api/plane/utils/dashboard_policy.py and apps/api/plane/db/models/workspace.py. Remove grants, retain inactive project choices, suspend owner jobs until transfer and preserve eligible viewer reads.
- [ ] T031 [US2] Implement transactional viewer duplication in apps/api/plane/utils/dashboard_copy.py and expose duplicate in apps/api/plane/app/views/dashboard_access.py. Apply data-model.md copy exclusions, fresh ownership and scope, including guest copies.
- [ ] T032 [US2] Implement cursor detail, bucket filtering and reauthorized PNG and formula-safe CSV downloads in apps/api/plane/app/views/dashboard_results.py and apps/api/plane/app/urls/dashboard.py. Render typed descriptors in apps/api/plane/utils/dashboard_render.py with Pillow and export all matching FR-011 fields.
- [ ] T033 [P] [US2] Build role-aware sharing, management, transfer, deletion and named duplication in apps/web/components/dashboards/access.tsx with typed actions in apps/web/services/dashboard-access.service.ts.
- [ ] T034 [P] [US2] Implement isolated personal overrides and presentation polling with cleanup in apps/web/store/dashboard.store.ts and apps/web/components/dashboards/presentation.tsx.
- [ ] T035 [P] [US2] Connect table view, bar/slice drill-ins and file actions to current filters in apps/web/components/dashboards/widget-menu.tsx and integrate menus into apps/web/components/dashboards/grid.tsx.

## Phase 5: User Story 3 - Email a consistent status report (P2)

**Goal** — Deliver one owner snapshot to each subscriber. **Independent test** — Schedule Monday 08:00 Europe/Warsaw for mixed inboxes, compare attachments, unsubscribe one and verify manual and scheduled delivery plus self-only preview.

### Tests

- [ ] T036 [P] [US3] Cover digest CRUD, audience validation, limits, send keys and signed unsubscribe GET/POST in apps/api/plane/tests/contract/app/test_dashboard_digest.py.
- [ ] T037 [P] [US3] Simulate DST folds/gaps, absent dates, concurrent claims, SMTP ambiguity, suppression, transfer and deletion in apps/api/plane/tests/integration/test_dashboard_delivery.py.

### Implementation

- [ ] T038 [US3] Implement local recurrence and UTC next occurrence calculation per data-model.md transitions in apps/api/plane/utils/dashboard_schedule.py.
- [ ] T039 [US3] Register digest routes in apps/api/plane/app/urls/dashboard.py and implement owner/editor CRUD, locked limits, normalized audience resolution, persistent suppression and idempotent Send now without recurrence changes in apps/api/plane/app/views/dashboard_digest.py.
- [ ] T040 [US3] Implement signed personal confirmation and idempotent suppression in apps/api/plane/app/views/dashboard_unsubscribe.py and mount the public path in apps/api/plane/urls.py.
- [ ] T041 [US3] Add minute Beat claims in apps/api/plane/celery.py and apps/api/plane/bgtasks/dashboard_dispatch.py. Atomically advance due rows and queue unique scheduled or manual dispatches on isolated workers.
- [ ] T042 [US3] Implement expiring immutable saved-owner snapshots, inline values, light PNGs and displayed Table CSVs in apps/api/plane/utils/dashboard_mail.py. Send separately with configured sender and personal links in apps/api/plane/bgtasks/dashboard_delivery.py. Recheck owner, gates and subscriptions, reconcile ambiguous sends, retry confirmed failures only and record actual counts and last_sent.
- [ ] T043 [US3] Build schedule management, audience and scope confirmation, preview and Send now in apps/web/components/dashboards/digests.tsx via apps/web/services/dashboard-digest.service.ts and mount on the board.

## Phase 6: User Story 4 - Publish and withdraw a summary (P2)

**Goal** — Share revocable anonymous aggregates. **Independent test** — Inspect signed-out pages, frames and downloads, rotate only the page, then verify expiry, both switches and permanent withdrawal after re-enable.

### Tests

- [ ] T044 [P] [US4] Test publication management, token kinds, rotation and embed issuance permissions in apps/api/plane/tests/contract/app/test_dashboard_publication.py.
- [ ] T045 [P] [US4] Check anonymous page, iframe, table, CSV and PNG contracts for sensitive fields, expiry and warm withdrawal in apps/api/plane/tests/contract/space/test_public_dashboard.py.

### Implementation

- [ ] T046 [US4] Implement gated enable, retrieve, rotate, retire and iframe issuance with protected links and activity in apps/api/plane/app/views/dashboard_publication.py and apps/api/plane/app/urls/dashboard.py per data-model.md Publication.generation and Embed grants.expiry.
- [ ] T047 [US4] Implement allowlisted saved-owner projection with generated titles, anonymous buckets and displayed table counts in apps/api/plane/utils/dashboard_public.py. Derive every public file exclusively from this projection.
- [ ] T048 [US4] Mount both public GET families and widget actions in apps/api/plane/urls.py and apps/api/plane/space/views/dashboard.py. Recheck all contract gates per response, return generic 404, count openings and embeds, redact logged tokens, bypass caches and enforce no-referrer and embed-only frame policy in the API and Space route headers in apps/space/app/routes.ts.
- [ ] T049 [P] [US4] Build owner/admin controls and authorized link and iframe copy actions in apps/web/components/dashboards/publication.tsx via apps/web/services/dashboard-publication.service.ts and mount on the board.
- [ ] T050 [P] [US4] Register anonymous page and embed routes in apps/space/app/routes.ts and render shared read-only charts and public actions in apps/space/app/dashboard.tsx without filters, editing or drill-ins.

## Phase 7: User Story 5 - Include an external operating metric (P2)

**Goal** — Show a protected numeric source and trend. **Independent test** — Deny then approve a private fixture, inspect masked test output and verify unavailable, successful, stale and recovered states with role-specific warnings.

### Tests

- [ ] T051 [P] [US5] Test settings, source test and save contracts, credential reuse, copies and role redaction in apps/api/plane/tests/contract/app/test_dashboard_source.py.
- [ ] T052 [P] [US5] Cover pinned destinations, redirects, deadlines, decoded size limits, JSON paths and masking in apps/api/plane/tests/unit/test_dashboard_transport.py.
- [ ] T053 [P] [US5] Exercise all intervals, policy changes mid-fetch, history expiry and disabled readings across channels in apps/api/plane/tests/integration/test_dashboard_source.py.

### Implementation

- [ ] T054 [US5] Implement shared save/test/refresh destination policy in apps/api/plane/utils/dashboard_transport.py using apps/api/plane/utils/url_security.py pinned single hops. Apply contracts/interfaces.md address, TLS, redirect, header, time and decoded body rules without changing existing callers.
- [ ] T055 [US5] Implement encrypted origin-bound credentials, destination replacement, safe numeric extraction and masked diagnostics in apps/api/plane/utils/dashboard_source.py. Integrate protected copies in apps/api/plane/utils/dashboard_copy.py and validated source edits and series resets in apps/api/plane/app/serializers/dashboard.py.
- [ ] T056 [US5] Route authorized single test GET via apps/api/plane/app/urls/dashboard.py and apps/api/plane/app/views/dashboard_source.py with write-only secrets, has_header and bounded sanitized previews.
- [ ] T057 [US5] Register independent due polling and retention in apps/api/plane/celery.py and apps/api/plane/bgtasks/dashboard_source.py. Recheck policy and version before commit, retain last good separately, expire history per data-model.md Reading.observed timestamp and measure outcomes and latency.
- [ ] T058 [US5] Integrate typed readings, detail, files, stale warnings and restricted diagnostics in apps/api/plane/app/views/dashboard_results.py. Apply live external gates to cached results, apps/api/plane/utils/dashboard_mail.py and apps/api/plane/utils/dashboard_public.py including queued output.
- [ ] T059 [US5] Build external form, test preview and role-aware tooltip in apps/web/components/dashboards/source.tsx and connect to apps/web/components/dashboards/editor.tsx. Add shared unit and sparkline display in packages/blocks/src/dashboard/index.tsx and server equivalent in apps/api/plane/utils/dashboard_render.py.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T060 [P] Link localized building, scheduling and embedding articles from apps/web/components/dashboards/help.tsx and register routes in apps/web/app/routes/core.ts. Verify locale parity in packages/i18n/src/locales/.
- [ ] T061 [P] Complete FR-025 weekly rollups, distinct viewers, active public fraction, durations, percentiles and rates by workspace in apps/api/plane/utils/dashboard_activity.py and apps/api/plane/bgtasks/dashboard_metrics.py. Reconcile counts against quickstart actions.
- [ ] T062 [P] Add renderer parity and accessible interaction coverage in packages/blocks/src/dashboard/render.test.tsx against shared fixtures in apps/api/plane/tests/fixtures/dashboard_charts.json and apps/api/plane/tests/unit/test_dashboard_render.py.
- [ ] T063 Run specs/001-workspace-dashboards/quickstart.md steps 1–5 and all listed checks including Docker suites, blocks, locale and pnpm checks. Verify supported iframe hosts, concurrent limits and unchanged Analytics, then tear down isolated services.
- [ ] T064 Execute specs/001-workspace-dashboards/quickstart.md step 6 against spec.md SC-001–SC-005. Record staging timings, throughput, reuse, delivery and five lead outcomes in release evidence. Size workers and rehearse schema-first rollout and gate rollback per specs/001-workspace-dashboards/plan.md.

## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3 ─┐
                              ├→ US4 ─┼→ T058–T059 → Polish
                              └→ US5 through T057 ─┘
```

Complete T003–T009 before migration and policy integration. Use lazy model references across parallel files. Within each story finish contract tests first, then services, routes and UI, and run its independent test before promotion. US3 and US4 use US2 rendering and lifecycle checks. US5 can develop transport independently after US2. T058 requires T042 and T047 for channel integration. Serialize shared router, board mount and Celery registration edits across branches.

## Parallel examples by story

| Story | Independent work |
|---|---|
| US1 | After T021 run T022 refresh, T023 charts and T024 client state together. |
| US2 | After T032 split T033 access controls, T034 presentation and T035 menus. |
| US3 | Start T036 API and T037 delivery tests together. |
| US4 | After T048 split T049 web controls and T050 Space rendering. |
| US5 | Start T051 contracts, T052 transport and T053 worker tests together. |

## Implementation Strategy

Demonstrate private report creation and reopening at T026 as the MVP. Complete both P1 stories before collaborative rollout. Validate email and anonymous publication separately with Plane-only fixtures, then repeat with external readings after T059. Finish T060–T062 in parallel before release validation. Keep rollout disabled until acceptance evidence meets the plan.
