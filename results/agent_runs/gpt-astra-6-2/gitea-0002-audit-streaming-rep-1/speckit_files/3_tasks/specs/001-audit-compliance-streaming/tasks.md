---
description: "Implementation tasks for Gitea 1.29 compliance auditing"
---

# Tasks: Audit Log & Compliance Streaming

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [admin contract](contracts/admin.md), [receiver contract](contracts/streaming.md) and [quickstart](quickstart.md).

Paths are repository-relative unless linked. New filenames identify proposed implementation locations. Each [P] task can run alongside the work identified in the execution notes after its prerequisites land. Use the acceptance fixtures requested by the release criteria. Write each story's checks first and confirm they expose the missing behavior.

## Phase 1: Setup

- [ ] T001 Trace the privileged action inventory into a table-driven fixture in `tests/integration/audit_compliance_inventory_test.go`. Map each subsystem × entry point to its shared mutation or permission decision, actor, safe fields, outcome and named acceptance case. Include web, REST, auth callbacks, Git SSH/HTTP and private hooks, registry, runner RPC, CLI and scheduled jobs wherever applicable.
- [ ] T002 Build the shared TestAuditCompliance harness in `tests/integration/audit_compliance_test.go` with two organizations, scoped principals, a fixture clock, two workers and independently provisioned PostgreSQL writer/reviewer identities. Preserve the legacy baseline in the quickstart.

## Phase 2: Foundational recording boundary

- [ ] T003 [P] Parse opt-in compliance and operator-owned TLS witness settings in `modules/setting/audit.go` and document defaults in `custom/conf/app.example.ini`. Keep legacy settings independent.
- [ ] T004 [P] Define registered append-only event, association, coordination and receipt models and lookup indexes in `models/audit/compliance.go`. Apply the [data-model.md](data-model.md) definitions of Audit event.Stable event ID, Audit event.committed sequence, Audit event.schema version, Audit event.UTC occurrence time, Audit event.actor kind, Audit event.stable account ID, Audit event.service-account classification at occurrence, Audit event.credential kind and public identifier or runner ID, Audit event.source IP, Audit event.action, Audit event.outcome, Audit event.target kind/ID, Audit event.scope kind/ID, Audit event.bounded safe context including changed fields and before/after, Audit event.coverage epoch, Audit event.stored canonical bytes, Affected user.Event sequence, Affected user.affected user ID, Audit state.Single coordination row, Audit state.last committed sequence and chain head, Audit state.active epoch, Audit state.effective capture and verification flags, Audit state.policy version, Operation receipt.Unique random operation ID and Operation receipt.expected evidence digest.
- [ ] T005 [P] Provision the independent journal and role grants in `services/audit/witness/schema.sql` and implement its TLS client in `services/audit/witness/journal.go`. Implement the [data-model.md](data-model.md#independent-evidence) Independent evidence.installation and operation IDs, Independent evidence.record kind, Independent evidence.phase, Independent evidence.schema version and Independent evidence.UTC time, including idempotent byte-identical intents, a single terminal decision and separate investigator access.
- [ ] T006 Implement the shared append/control protocol in `services/audit/compliance_tx.go` using the caller's transaction, a serialized head, canonical length-delimited versioned SHA-256 chain and exact local receipts. Finalize independently, abort known rollbacks, reconcile matching receipts after restart and block dependent transitions on ambiguous outcomes. Include safe control details even outside chaining intervals.
- [ ] T007 Register the base schema, indexes and initial policy via `modelmigration/migrations.go` and `modelmigration/v29/audit_compliance.go`. Apply [data-model.md](data-model.md) Policy and classification.Positive retention age in days, Policy and classification.additional normalized sensitive field names and Policy and classification.designation keyed by existing user ID. Leave legacy rows and cleanup intact.
- [ ] T008 Wire startup and operation admission to durable coverage state in `services/audit/coverage.go`. Require a provisioned witness and upgraded writers before activation, protect start/end and verification boundaries, block conflicting node configurations and keep reads, verification and existing backlog available after disablement.

## Phase 3: US1 — Reconstruct a privileged change (P1, MVP)

**Independent test** — Compare human, token and runner actions with the site evidence. Rotate a nested secret, exercise a denial and fail a visibility-change insert. The secret is masked and the failed change rolls back.

- [ ] T009 [P] [US1] Exercise the inventory cases, session issuance failure, external-effect interruption and failed/denied outcomes in `tests/integration/audit_compliance_capture_test.go`. Reconcile exercised operations with committed event IDs.
- [ ] T010 [P] [US1] Add seeded projection and admin control contract cases in `services/audit/projection_test.go` and `tests/integration/audit_compliance_controls_test.go`. Check nested old/new aliases, URLs, legacy messages, safe diagnostics and protected control history.
- [ ] T011 [US1] Implement registered typed action schemas and deterministic sanitized projection in `services/audit/projection.go` and `models/audit/action.go`. Follow contracts/admin.md for v1 public fields and lossless identifiers. Mask mandatory and site fields recursively before rendering, omit unclassified input, and route overlapping legacy messages through sanitization in `services/audit/message.go`.
- [ ] T012 [US1] Resolve real principals, impersonators, token/task references, runner identity, trusted IP and background origin in `services/audit/actor.go` and the authentication contexts feeding it. Snapshot classification, affected users and ownership inside the operation.
- [ ] T013 [P] [US1] Instrument login, provider callbacks, denied checks, admin-only reads and site policy writes at T001 decision points including `services/auth/signin.go` and `routers/web/admin/admin.go`. Persist failures outside rolled-back work and gate session issuance on evidence.
- [ ] T014 [P] [US1] Instrument membership, collaboration, protection, visibility, transfer and Git effects identified by T001, starting with `services/org/user.go`, `services/repository/setting.go` and `services/repository/transfer.go`. Commit tenant-safe transfer sides with distinct IDs. Record intent before external effects and reconcile interrupted effects before reporting or retrying.
- [ ] T015 [P] [US1] Instrument registry and Actions operations across the inventoried service, runner and background paths including `services/packages/packages.go` and `services/actions/task.go`. Propagate audit failures and apply the intent/outcome protocol to nontransactional effects.
- [ ] T016 [US1] Connect remaining CLI, private hook and shared entry points from T001 to their decision owners, reconciling each named fixture in `tests/integration/audit_compliance_inventory_test.go`. Ensure exactly one outcome per decision and prevent recursive internal capture.
- [ ] T017 [US1] Implement site-admin inspection plus redaction and service-account forms/actions per contracts/admin.md in `routers/web/admin/audit.go`, `routers/web/web.go` and `templates/admin/audit/compliance.tmpl`. Include CSRF, controlled reasons, protected before/after updates and localized labels in `options/locale/locale_en-US.json`.

## Phase 4: US2 — Supply evidence within an authorized scope (P1)

**Independent test** — Seed two organizations and instance events. Compare authorized pages and export while inserting events, transferring a repository and revoking ownership. Check denied responses for leaked counts.

- [ ] T018 [P] [US2] Test the list/export contract, sub-URL, legacy isolation, cursor tampering, concurrent inserts and permission revocation in `tests/integration/audit_compliance_query_test.go`.
- [ ] T019 [P] [US2] Add the five-minute organization visibility investigation and filtered download workflow in `tests/e2e/audit-compliance.test.ts`.
- [ ] T020 [US2] Implement the indexed selection in `models/audit/compliance_query.go` with current area authority, immutable scope, combined contract filters, optional human view and descending keyset traversal bounded by a committed head. Persist query and daily event metrics using [data-model.md](data-model.md) Usage counters.UTC day, Usage counters.query kind, Usage counters.scope, Usage counters.count and Usage counters.daily event totals and delivery counters. Register new schema via `modelmigration/migrations.go`.
- [ ] T021 [US2] Implement authenticated continuation and export-from-start tokens in `services/audit/compliance_query.go`, binding filters, area, cutoff and position. Stream complete NDJSON lines in bounded batches, recheck permission before each batch and close on failure.
- [ ] T022 [US2] Wire site and owner-only organization search/export, navigation and filtered export links in `routers/web/web.go`, `routers/web/org/audit.go`, `routers/web/admin/audit.go` and `templates/shared/audit/compliance_search.tmpl`. Localize controls and reject unauthorized scope before counts or rows are loaded.

## Phase 5: US3 — Preserve and verify evidence (P1)

**Independent test** — With overlapping holds, release one and then the other across cleanup runs. Compare sparse expiry with a separate reviewer journal. Check altered copies, including one missing its latest segment.

- [ ] T023 [P] [US3] Exercise retention/hold controls, concurrent hold-before-delete, actor versus affected user, expiry and cutoff boundaries in `tests/integration/audit_compliance_retention_test.go`.
- [ ] T024 [P] [US3] Exercise the integrity contract in `tests/integration/audit_compliance_integrity_test.go` with authorized sparse purges, extra/missing/reordered/edited rows, indexed-field drift, latest suffix loss, toggles and unavailable or unresolved witness operations.
- [ ] T025 [US3] Implement indexed holds in `models/audit/hold.go` and register the migration in `modelmigration/migrations.go` per [data-model.md](data-model.md) Hold.Stable ID, Hold.kind, Hold.corresponding org/user ID or start and end, Hold.creation actor/time, Hold.reason code, Hold.optional expiry and Hold.release actor/time and reason code.
- [ ] T026 [P] [US3] Implement policy updates, hold transitions and daily bounded cleanup in `services/audit/retention.go` and `services/cron/tasks_audit.go`. Under the coordination lock reevaluate age and all active selectors at deletion, witness the exact purge manifest and atomically remove eligible events and associations while preserving pending deliveries.
- [ ] T027 [P] [US3] Implement on-demand verification in `services/audit/verify.go` from the independently known latest history. Compare canonical bytes, links, indexed fields and associations in both directions. Report ranges, committed exact purges, gaps in coverage, indeterminate operations and first unexplained difference.
- [ ] T028 [US3] Expose site-only retention, hold, release, integrity toggle and verify routes/forms per contracts/admin.md in `routers/web/web.go`, `routers/web/admin/audit.go` and `templates/admin/audit/policy.tmpl`. Show retained bounds and distinct active-held counts on the site metrics page alongside daily totals and usage.

## Phase 6: US4 — Deliver events to a SIEM (P2)

**Independent test** — Enroll site HTTPS and organization TLS syslog receivers. Compare stable IDs across an outage and restart, check the other receiver continues and verify a newly forbidden address receives zero connections.

- [ ] T029 [P] [US4] Exercise contracts/streaming.md with real TLS listeners, a controlled resolver, redirects, proxy policy, credentials, multiline and multibyte fields in `services/audit/transport_test.go`.
- [ ] T030 [P] [US4] Exercise the admin stream contract, tenant isolation, two workers, idle probes, outage/restart, pause, rotation and backlog after purge in `tests/integration/audit_compliance_stream_test.go`. Scan payloads, stored retries and health output for seeded secrets.
- [ ] T031 [US4] Model indexed subscriptions, obligations and health in `models/audit/destination.go` and register migrations in `modelmigration/migrations.go`. Implement [data-model.md](data-model.md) Destination and revision.Unique scope kind/ID, Destination and revision.revision, Destination and revision.transport, Destination and revision.sanitized endpoint, Destination and revision.encrypted authentication material, Destination and revision.enabled flag, Destination and revision.activation sequence, Delivery obligation.Unique destination revision/event ID pair, Delivery obligation.sequence, Delivery obligation.immutable sanitized payload, Delivery obligation.attempts, Delivery obligation.next attempt, Delivery obligation.lease owner and expiry, Delivery obligation.acknowledgment state, Destination health.Per destination, Destination health.last successful/failed delivery and probe times, Destination health.safe reason code, Destination health.success/failure counters and Destination health.last transport/ingestion status.
- [ ] T032 [P] [US4] Implement checked fresh direct TLS dials, HTTPS NDJSON and RFC 5424/5425 syslog framing in `services/audit/transport.go` using `modules/egress/policies.go`. Apply contract endpoint rules, peer verification, proxy/redirect refusal and safe errors to setup, retry, probe and delivery. Honor transport-specific success boundaries.
- [ ] T033 [P] [US4] Implement protected destination revisions and prospective enrollment in `services/audit/destination.go` and `services/audit/compliance_tx.go`. Atomically enqueue both eligible copies, encrypt operational credentials, preserve backlog through pause/rotation and prevent retargeting, deletion or tenant reassignment with pending work.
- [ ] T034 [US4] Register dispatch and five-minute idle probes in `services/cron/tasks_audit.go` and implement per-destination expiring leases, bounded concurrency, prompt partial-batch flush, capped jittered retries and transactional acknowledgment in `services/audit/dispatch.go`. Recover leases on restart and separate probe, transport and acknowledgment status.
- [ ] T035 [US4] Wire site/org stream management, test and health endpoints in `routers/web/web.go` and `templates/shared/audit/stream.tmpl` with scope checks, CSRF, controlled reasons, write-only replacement credentials and safe status. Add per-destination delivery counters to site metrics and localize labels in `options/locale/locale_en-US.json`.

## Phase 7: Polish and release validation

- [ ] T036 [P] Document activation, independent witness roles, draining old writers, recovery, authorized investigation, retention and receiver semantics alongside the settings in `custom/conf/app.example.ini` and the configuration cheat sheet referenced by `docs/development.md`.
- [ ] T037 [P] Run legacy upgrade and disabled/legacy-only/compliance-only/combined rollout scenarios in `tests/integration/audit_compliance_test.go` on SQLite, PostgreSQL, MySQL and MSSQL. Exercise mixed nodes, witness failures and disable/re-enable with backlog.
- [ ] T038 Run the [quickstart](quickstart.md) from `specs/001-audit-compliance-streaming/quickstart.md`, including the one-hour outage pilot, per-receiver 95% within one minute, timed investigation, disclosure scans, hold reconciliation and complete action inventory. Run make fmt, applicable Go/template/frontend lint, focused tests and legacy baselines before release.

## Dependencies and execution order

Setup → foundation → US1 (capture MVP). US2, US3 and US4 each consume the US1 recording boundary and can validate against their own seeded fixtures. Implement in listed priority order for incremental delivery. Concurrent story work must serialize edits to migration registration, shared routes, locale and metrics. Run polish and release gates after all four increments.

## Parallel execution examples

| Phase or story | Tasks that can proceed together |
| --- | --- |
| Foundation | T003–T005 after setup |
| US1 | T009 and T010 first. After T012, split T013–T015 by subsystem, assigning shared hooks to one owner in the inventory. |
| US2 | T018 and T019 cover the HTTP contract and browser workflow in separate files. |
| US3 | T023 and T024 cover cleanup and verification. After T025, T026 and T027 share the journal contract and use separate files. |
| US4 | T029 and T030 cover wire and administration contracts. After T031, T032 and T033 implement transport and enrollment independently. |

## Implementation strategy

Validate US1 with the site inspection page before expanding the investigation UI. Deliver scoped investigation next, then retention and independent verification, then receiver delivery. At each checkpoint run the story's independent test and retain the earlier acceptance cases for the final multi-engine release run.
