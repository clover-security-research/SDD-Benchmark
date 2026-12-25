---
description: "Dependency-ordered implementation tasks for Change Events"
---

# Tasks: Change Events

**Inputs** are [the specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [intake contract](contracts/intake.md), [management and query contract](contracts/management-and-queries.md) and [quickstart](quickstart.md). Paths below are relative to the Grafana repository root. New files are proposed implementation locations. Within each phase, complete prerequisites before starting its parallel tasks. Write the specified acceptance tests first and confirm they detect the missing behavior.

## Phase 1 — Setup

- [X] T001 [P] Register the preview changeEvents flag disabled by default in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [X] T002 [P] Add the four FR-015 settings and their defaults in conf/defaults.ini, parse and validate them in pkg/setting/change_events.go and cover boundary values in pkg/setting/change_events_test.go.

## Phase 2 — Foundation

- [X] T003 [P] Register additive migrations in pkg/services/sqlstore/migrations/migrations.go and implement the keys, types, uniqueness and scoped lookup/claim/deadline indexes for all eight entities from data-model.md in pkg/services/sqlstore/migrations/change_events.go. Verify upgrade and constraints on the SQL matrix in pkg/services/changeevents/schema_test.go.
- [X] T004 [P] Register owner-scoped changesources:read and changesources:write and the fixed reader/writer roles with Org Admin defaults in pkg/services/accesscontrol/changeevents.go. Cover delegation, mutation and cross-org denial in pkg/services/accesscontrol/changeevents_test.go.
- [X] T005 Define the SQL-backed service and its clock, Secrets Manager, annotation and notifier dependencies in pkg/services/changeevents/service.go, register it in pkg/server/wire.go and regenerate with make gen-go. Gate entry points and worker startup on the feature toggle.

## Phase 3 — US1 Connect a service and control its source (P1, MVP)

**Independent test.** Create payments-ci, submit a real test and all four formats to one URL, and inspect owner annotations for format and source. Rotate twice, check the exact overlap boundary, disable, delete and restore. Rejected deliveries must leave event and work counts unchanged.

- [X] T006 [P] [US1] Exercise management contract status codes, role checks, concurrent quota/version conflicts, lifecycle and credential boundaries in pkg/api/change_events_sources_test.go using clock-controlled tests.
- [X] T007 [P] [US1] Cover every row and outcome of contracts/intake.md in pkg/api/change_events_intake_test.go, including ambiguous selectors, exact body bytes, URL replacement, admission racing deletion and storage failure.
- [X] T008 [P] [US1] Exercise owner publication, worker crash after uncertain write, lease takeover and annotation retention across supported storage modes in pkg/services/changeevents/publication_test.go.
- [X] T009 [US1] Implement transactional source CRUD, quota on create/restore, optimistic edits, soft deletion, name reservation and timed purge in pkg/services/changeevents/sources.go. Implement data-model.md fields Source.uid, Source.ownerOrg, Source.name, Source.Type, Source.enabled, Source.version, Source.label map, Source.linked dashboard/folder UIDs, Source.approved provider installations and credential references, Source.quiet flag and duration and Source.created/updated/deleted times.
- [X] T010 [US1] Implement protected bootstrap, rotation, overlap expiry, URL replacement and cleanup in pkg/services/changeevents/credentials.go following data-model.md fields Source credential set.uid, Source credential set.Current and immediately preceding signing-secret references, Source credential set.overlap deadline and Source credential set.separate confidential URL capability.
- [X] T011 [US1] Implement bounded reads, ordered detection, native verification and all provider/Generic mappings in pkg/services/changeevents/intake.go per contracts/intake.md. Validate labels, types, links and kinds, acknowledge authenticated unsupported events and suppress credential-bearing paths in request logs, traces and errors.
- [X] T012 [US1] Atomically admit supported events, enforce shared rate limits, snapshot owner work, labels and historical service coverage including folder links, and encrypt replay material in pkg/services/changeevents/admission.go. Implement data-model.md fields Delivery.eventId, Delivery.Source UID/name, Delivery.owner, Delivery.detected format, Delivery.event/receipt time, Delivery.monotonic intake sequence, Delivery.kind, Delivery.deployment ID, Delivery.message, Delivery.merged labels, Delivery.service coverage, Delivery.safe links, Delivery.repository/revision references, Delivery.Protected original bytes, Delivery.content type and Delivery.safe replay metadata.
- [X] T013 [US1] Implement fenced leasing, retry/backoff, per-effect progress and restart recovery in pkg/services/changeevents/worker.go per data-model.md fields Destination work.receivingOrg, Destination work.eventId, Destination work.Grant generation, Destination work.phase, Destination work.lease with expiry/fencing token, Destination work.attempts, Destination work.retry time, Destination work.annotation identity, Destination work.desired silence effect and Destination work.last error category.
- [X] T014 [US1] Publish safe owner annotations with stable create-or-read identities through pkg/services/annotations/annotationsapi/migration_repository.go and handler.go in the same directory, atomically mapping legacy inserts. Implement data-model.md fields Event projection.receivingOrg, Event projection.annotation identity, Event projection.Local visible annotation, Event projection.eventId, Event projection.time, Event projection.kind, Event projection.source UID, Event projection.safe summary and Event projection.Tags. Reconcile deletion/orphans and release protected bytes after the last copy and pending work expire.
- [X] T015 [US1] Register the gated ingest and source lifecycle/setup/test routes in pkg/api/api.go and implement the two contracts in pkg/api/change_events.go, including no-store credential responses, protected retrieval and signed test submission through real intake.
- [X] T016 [P] [US1] Reconcile explicit YAML lifecycle and secret references by org and UID in pkg/services/provisioning/changeevents/changeevents.go via pkg/services/provisioning/provisioning.go. Provide conf/provisioning/change-events/sample.yaml and test server-admin owner selection, safe bootstrap, omission, repeated apply, drift and restore in pkg/services/provisioning/changeevents/changeevents_test.go.
- [X] T017 [P] [US1] Implement Administration → Change events, Recently deleted, lifecycle controls, settings, type-specific guides, copy controls and real test feedback in public/app/features/change-events/SourceAdmin.tsx, with gated route and navigation registration in public/app/routes/routes.tsx and pkg/services/navtree/navtreeimpl/admin.go. Cover role-specific flows and one-time credentials in public/app/features/change-events/SourceAdmin.test.tsx.
- [ ] T018 [P] [US1] Deliver the downstream Terraform resource against specs/001-change-events/contracts/management-and-queries.md in the companion provider release. Verify import by owner/UID, sensitive outputs, repeat apply, drift, disable/destroy/restore and explicit rotation/replacement against the API. Document the resource and protected state usage in docs/sources/as-code/terraform/change-events.md.

## Phase 4 — US2 Find the change behind a marker (P1)

**Independent test.** Seed two services and environments with enriched, failed and service-less events. A Viewer finds the same authorized revision, PR and diff on dashboard, Explore and rule detail. Check raw/export boundaries as Viewer and replay original bytes as owner source reader with current credentials.

- [X] T019 [P] [US2] Test paged list/detail, raw/replay and annotation exports against contracts/management-and-queries.md in pkg/api/change_events_query_test.go, including cross-org copies, deleted backing annotations, tied timestamps and owner-access denial.
- [X] T020 [P] [US2] Test timeouts, credential isolation, redirects, multi-installation ports, cache boundaries and redacted errors in pkg/services/changeevents/enrichment_test.go.
- [X] T021 [P] [US2] Cover filtering, hover, details, diagnostics and protected controls in public/app/features/change-events/ChangeEventsDrawer.test.tsx with RTL/MSW, and dashboard opt-in, overrides, folder moves and both schema round trips in public/app/features/dashboard-scene/scene/ChangesLayer.test.ts.
- [X] T022 [US2] Implement receiving-org annotation-authorized queries and raw/replay handlers in pkg/api/change_events_query.go. Apply all filters, coverage intersection, cursor and sort rules. Require additional owning-source read for protected bytes. Supply pretty JSON and shell-safe byte-preserving replay using local current credentials and fresh Generic signing.
- [X] T023 [US2] Implement asynchronous bounded provider lookup in pkg/services/changeevents/enrichment.go using the plan’s commit cap, provider order, request deadlines and approved origin/redirect/address rules. Implement data-model.md fields Enrichment entry.authority scope, Enrichment entry.provider installation, Enrichment entry.repository, Enrichment entry.revision, Enrichment entry.Provider title, Enrichment entry.author, Enrichment entry.validated links, Enrichment entry.PR/MR title and number, Enrichment entry.additions/deletions, Enrichment entry.fetched time and Enrichment entry.24-hour expiry. Invalidate changed authority, sanitize and byte-limit diagnostics, and retain visible markers on failure or disabled enrichment.
- [X] T024 [US2] Implement shared RTK Query, filtered timeline, safe hover/detail, raw view and replay controls in public/app/features/change-events/ChangeEventsDrawer.tsx and public/app/features/change-events/api.ts. Render provider text safely and validate link schemes.
- [X] T025 [P] [US2] Integrate the drawer beside the dashboard time picker via public/app/features/dashboard-scene/scene/DashboardControls.tsx and implement Changes layer selection, deduplication, direct/current-folder defaults, new service-variable dashboard defaults, editor persistence across both schemas and preservation of manual annotations in public/app/features/dashboard-scene/scene/ChangesLayer.ts.
- [X] T026 [P] [US2] Integrate Explore time-picker drawer, change-tag searches and opt-in graph markers via public/app/features/explore/ExploreToolbar.tsx and public/app/plugins/datasource/grafana/datasource.ts.
- [X] T027 [P] [US2] Integrate the shared detail and six-hour service-filtered history into alert rule detail via public/app/features/alerting/unified/components/RuleChangeHistory.tsx.

## Phase 5 — US3 Keep pages quiet through a rollout (P2)

**Independent test.** Start two deployments, repeat one, then fail it. Check native notification routing for matching and nonmatching alerts, the other deadline, the event backlink and automatic expiry during worker downtime.

- [X] T028 [P] [US3] Exercise ordered transitions, retries after ambiguous writes, missing IDs, unsafe/empty matchers, stale starts and independent deployments with synctest in pkg/services/changeevents/windows_test.go.
- [X] T029 [P] [US3] Test native silence limits, idempotent concurrent creation, exact multi-label routing and resumed notifications after expiry in pkg/services/ngalert/notifier/change_events_silence_test.go.
- [X] T030 [US3] Persist desired transitions after annotation publication and serialize by intake sequence in pkg/services/changeevents/windows.go per data-model.md fields Deploy window.receivingOrg, Deploy window.uid, Deploy window.deploymentId, Deploy window.Stable correlation ID, Deploy window.last applied intake sequence, Deploy window.linked event, Deploy window.native silence ID, Deploy window.exact label matchers, Deploy window.state and Deploy window.deadline. Apply duration from receipt, extend only on fresh starts, fence late work and expire matching windows on failure/finish.
- [X] T031 [US3] Reconcile desired state through org-authorized native silence writes in pkg/services/ngalert/notifier/silence_svc.go with stable correlation and fencing through creation, absolute expiry and the specified creator comment plus safe event link.
- [X] T032 [US3] Wire quiet opt-in and duration controls in public/app/features/change-events/SourceAdmin.tsx and render the creator comment and event link on the Silences page via public/app/features/alerting/unified/components/ChangeSourceSilence.tsx.

## Phase 6 — US4 Publish platform changes across organizations (P2)

**Independent test.** Configure fourteen approved destinations, remove creator membership and deliver start/finish. Verify exactly one marker per event and one window per deployment per approved org including owner, zero elsewhere, and independent recovery and revocation.

- [X] T033 [P] [US4] Test picker, grant/revoke authority and lifecycle through API and YAML against contracts/management-and-queries.md in pkg/api/change_events_grants_test.go.
- [X] T034 [P] [US4] Exercise owner plus fourteen destinations, creator departure, partial outage, retries, revoke/re-grant races and org isolation for markers and native silences in pkg/services/changeevents/fanout_test.go.
- [X] T035 [US4] Implement org-owned grants and management routes in pkg/services/changeevents/grants.go and pkg/api/change_events_grants.go per data-model.md fields Destination grant.uid, Destination grant.receivingOrg, Destination grant.Durable org-owned authorization for event publish and optional silence creation, Destination grant.grant generation, Destination grant.revoked time and Destination grant.granting actor for audit. Check membership for picker, effective destination rights for grants/quiet enablement and independent destination-admin revocation.
- [X] T036 [US4] Extend pkg/services/changeevents/admission.go and pkg/services/changeevents/worker.go to snapshot distinct approved destinations including owner once, authorize each effect by current generation under a revocation fence, cancel stale work and retry only incomplete effects. Use org authority for marker and silence writes with identical effective labels.
- [ ] T037 [US4] Wire Also post to in public/app/features/change-events/SourceAdmin.tsx and grant reconciliation in pkg/services/provisioning/changeevents/changeevents.go. Validate destination selection, grant changes and lost rights through UI, YAML and companion Terraform acceptance against specs/001-change-events/contracts/management-and-queries.md.

## Phase 7 — Polish and cross-cutting concerns

- [X] T038 [P] Implement bounded delivery, lag, provider and active-window metrics in pkg/services/changeevents/metrics.go using injected registration and replica-safe gauge semantics per contribute/backend/instrumentation.md. Add one credential-free admission log per request and actor-attributed enterprise lifecycle/rotation audit events in pkg/services/changeevents/audit.go. Verify cardinality, redaction and event counts.
- [X] T039 [P] Add per-org source counts by type in pkg/infra/usagestats/change_events.go and telemetry-aware dashboard adoption and drawer-open interactions in public/app/features/change-events/analytics.ts, wired to their actual entry points.
- [X] T040 [P] Publish operator setup and migration instructions in docs/sources/administration/change-events/index.md covering limits, confidential path suppression at ingress, provider configuration, Generic field mapping, test marker, cutover and rollback with history retained.
- [ ] T041 Run specs/001-change-events/quickstart.md end to end, including focused Go, SQL matrix, non-watch Jest and Playwright journeys. Implement the paced ten-minute capacity check in pkg/services/changeevents/load_test.go and verify SC-001 through the last authorized copy, with slow enrichment, quota saturation and destination recovery runs.
- [ ] T042 Apply the staged 2027 rollout gates in specs/001-change-events/plan.md, including downstream Terraform compatibility before enabling 14.0 GA in pkg/services/featuremgmt/registry.go and regenerating toggles. Evaluate SC-004 using reporting instances, comparable ticket periods and distinct tracked IRM incidents with drawer opens.

## Dependencies and parallel execution

Setup → foundation → US1 owner-source MVP → US2 investigation and US3 owner quieting. US3 → US4 cross-org quieting. US4's grant tests can begin against the US1 API while US3 progresses. Polish and release validation require all four stories.

| Story | Parallel example |
|---|---|
| US1 | T006–T008 cover different contracts and failure boundaries. After T015, provisioning, administration and downstream Terraform can proceed independently. |
| US2 | T019–T021 define the read, provider and UI acceptance cases. After T024 the dashboard, Explore and rule integrations touch separate surfaces. |
| US3 | T028 and T029 cover the worker and native notification boundaries independently. |
| US4 | T033 covers control-plane authority while T034 exercises data-plane recovery. |

## Implementation strategy

Deliver phases 1–3 first and demonstrate a retained owner marker through existing annotation reads. Ship additive backend contracts before their frontend consumers, in separate PRs. Validate US2 with seeded annotations, US3 with owner-only deliveries and US4 with the multi-org fixture. Run the final quickstart against the integrated increments before applying the plan's preview and GA gates.

## Implementation verification

The preview is disabled by default. The feature tests cover SQL migrations and publication on SQLite, PostgreSQL and MySQL, retry fencing, the four intake formats, protected replay, provisioning, dashboard serialization, and native Alertmanager matching and expiry. The live browser journeys cover source creation, test delivery, raw access, deletion and restore, safe annotation export to another organization, and independent destination revocation. A live deployment start and finish created and expired a native silence in each of fifteen organizations. Restarting an OSS server with YAML provisioning verified protected bootstrap, idempotent credentials, drift reconciliation, destination additions and removals, deletion and restoration. In a separate fault-injection run, a database trigger temporarily rejected annotations in one destination. The healthy organizations published immediately, recovery produced all six expected copies exactly once, and a saturated source returned 429 with Retry-After.

T018 and the Terraform acceptance portion of T037 depend on the companion provider repository and release. The server contract, provisioning implementation, destination controls and protected-state guidance are present here. T042 requires the 2027 rollout, a compatible provider, and production adoption, ticket and incident data. These release gates remain open.

T041 remains open on SC-001. The final PostgreSQL run dispatched 30,000 signed deliveries in ten minutes at 50 per second with slow enrichment enabled. All 450,000 expected copies became visible through the receiving organizations' event APIs. The longest observed receipt-to-visibility interval was 1.219 seconds. There were zero rejections, throttles, transport errors, and missing copies. Client acknowledgment p99 was 2.905 seconds against a target below 150 ms. An earlier baseline without a slow provider also exceeded the acknowledgment target (1.041 seconds). Neither run qualifies for performance sign-off.
