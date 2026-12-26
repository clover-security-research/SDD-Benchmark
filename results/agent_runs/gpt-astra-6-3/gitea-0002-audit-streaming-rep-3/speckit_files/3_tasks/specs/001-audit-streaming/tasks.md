# Tasks: Audit Log & Compliance Streaming

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contracts](contracts/audit.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within a ready group. Story labels match spec.md. Model citations use the descriptive field names in data-model.md, with revision fields grouped under Revision. Apply the model's shared key, UUID, UTC and snapshot conventions throughout. Acceptance exercises implement the explicit SC-001–006 scenarios.

## Phase 1: Setup

- [ ] T001 [P] Run make help, check go.mod and the prerequisites in specs/001-audit-streaming/quickstart.md, then read the applicable development, backend, frontend, testing and refactoring guides listed in AGENTS.md.
- [ ] T002 [P] Map FR-002 actions in specs/001-audit-streaming/research.md to authoritative file and function, web/API/Git/SSH/CLI/job/runner callers, identity, denial, external effect and failure exercise. Flag any path lacking reversible staging.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Parse opt-in settings and operator witness mTLS references in modules/setting/audit.go and custom/conf/app.example.ini per contracts/audit.md. Validate raw days and output before legacy normalization while preserving never-enabled defaults.
- [ ] T004 [P] Register XORM ledger and evidence tables with model indexes and historical snapshots in models/audit/ledger.go per data-model.md `Ledger state.ever-enabled`, `Ledger state.active mode`, `Ledger state.policy version`, `Ledger state.committed sequence`, `Ledger state.epoch`, `Ledger state.last digest`, `Ledger state.cleanup generation`, `Event.ID`, `Event.sequence`, `Event.schema version`, `Event.timestamp`, `Event.action`, `Event.outcome`, `Event.origin`, `Event.trusted IP`, `Event.actor kind`, `Event.actor ID`, `Event.actor name`, `Event.service classification`, `Event.initiator`, `Event.impersonator`, `Event.credential reference`, `Event.target type`, `Event.target ID`, `Event.repository`, `Event.historical organization ID`, `Event.routine flag`, `Event.sanitized parameters`, `Event.changed fields`, `Event.before`, `Event.after`, `Event.reason code`, `Event.epoch`, `Event.previous digest` and `Event.current digest`.
- [ ] T005 [P] Register versioned policy, masking, account and daily metric storage in models/audit/policy.go and models/user/user.go per data-model.md `Policy.version`, `Policy.retention days`, `Policy.chain enabled`, `Policy.effective time`, `Mask rule.field name`, `Mask rule.activation version`, `User.service-account boolean`, `Daily counters.UTC day`, `Daily counters.scope`, `Daily counters.metric` and `Daily counters.count`.
- [ ] T006 [P] Register independent evidence references and operation IDs in models/audit/control.go per data-model.md `Control record.ID`, `Control record.attempt/decision/effect`, `Control record.actor`, `Control record.time`, `Control record.reason`, `Control record.proposal`, `Control record.policy version`, `Control record.sanitized changes`, `Control record.manifest reference`, `Coverage.epoch`, `Coverage.sequence bounds`, `Coverage.UTC interval`, `Coverage.enabled state`, `Coverage.witness receipts` and `Coverage.verification result`.
- [ ] T007 Add the T004–T006 schema and indexes in modelmigration/v29/v370.go and register in modelmigration/migrations.go. Preserve legacy rows and validate upgrade with populated accounts using modelmigration/v29/v370_test.go.
- [ ] T008 [P] Implement typed action allowlists, recursive mandatory and versioned custom masking, safe URLs, case references and reason codes in services/audit/sanitize.go. Drop uncertain text before any sink.
- [ ] T009 [P] Implement live site and organization checks, API token read/write permissions, immutable scope resolution, selector rejection and safe contract errors in services/audit/access.go and routers/api/v1/shared/audit.go.
- [ ] T010 [P] Implement conditional witness preparation, independent reads, ordinal/head checks, confirmation and crash reconciliation in services/audit/witness.go per contracts/audit.md. Block writes behind unresolved preparations and mark ambiguity unverified.
- [ ] T011 Build the outer transaction writer in services/audit/ledger.go with serialized sequence allocation, fresh conflict retries, deterministic chained hashes, witnessed positions and full sanitized controls, committed operation IDs, scoped volume increments and atomic delivery hook. Audit attempts and outcomes without recursion.
- [ ] T012 Wire coordinated activation in routers/init.go and services/audit/activation.go for all writers. Validate witness readiness, seed policy once under lock, reject mixed modes, record disable/resume boundaries and gaps, warn operators and suspend cleanup and dispatch.
- [ ] T013 Guard legacy deletion after first enablement in models/audit/audit_event.go and services/cron/tasks_extended.go. Isolate legacy readers and unverified history from compliance data in services/audit/scoped.go.

**Checkpoint** Verify upgrade, invalid activation, restart, witness failure and disablement using specs/001-audit-streaming/quickstart.md before story work.

## Phase 3: User Story 1 - Reconstruct a privileged change (P1, MVP)

**Goal** Capture attributable, sanitized outcomes across the action inventory.
**Independent test** Compare token visibility, human membership and runner secret changes against committed records. Simulate storage loss and confirm unchanged resources and no released effects.

- [ ] T014 [P] [US1] Exercise SC-001/002 in tests/integration/admin_audit_test.go as TestAuditCompliance with disposable roles, seeded secrets, witness faults and success, denial and rollback cases from T002.
- [ ] T015 [P] [US1] Derive trusted proxy, authentication, credential, delegation and non-network identity snapshots in routers/common/audit.go and services/audit/actor.go. Reject caller overrides.
- [ ] T016 [US1] Wrap mutations in services/audit/event.go with locked before/after capture, separate post-rollback denial/failure recording, safe alarms and commit-gated results. Persist external intents and reconcile outcomes idempotently. Suppress covered duplicates in services/audit/notifier.go.
- [ ] T017 [P] [US1] Gate session issuance and credential changes in services/auth/signin.go, services/auth/session.go, services/auth/auth_token.go and T002 authentication callers before returning credentials.
- [ ] T018 [P] [US1] Capture visibility, access, deletion and transfer in services/repository/repository.go, services/repository/collaboration.go, services/repository/delete.go and services/repository/transfer.go including T002 Git/SSH paths. Split transfer facts by locked owner with site-only correlation.
- [ ] T019 [P] [US1] Capture membership and role outcomes in services/org/user.go and services/org/team.go including automated and invitation paths identified in T002.
- [ ] T020 [P] [US1] Stage package publication and deletion in services/packages/packages.go and gate external visibility on durable results across T002 registry callers.
- [ ] T021 [P] [US1] Instrument secret and runner operations in services/secrets/secrets.go, services/actions/task.go and T002 runner handlers with protected field changes and trusted runner identity.
- [ ] T022 [P] [US1] Cover user and site administration including CLI and scheduled mutations from T002 in services/user/update.go and routers/web/admin/users.go. Gate notifications and external effects on recorded outcomes.
- [ ] T023 [US1] Implement site-only service classification and prospective mask additions/removals in services/audit/settings.go with version checks, mandatory protection, witnessed reasons and both transition values.
- [ ] T024 [US1] Expose service-account PATCH and masking policy GET/PATCH in routers/api/v1/admin/audit.go, routers/api/v1/api.go and modules/structs/audit.go. Reject unsupported policy changes pending US3.
- [ ] T025 [US1] Add CSRF-protected settings, disabled warning and pending coverage notices in routers/web/admin/audit.go, routers/web/web.go, templates/admin/audit/list.tmpl and options/locale/locale_en-US.json. Reconcile T014 against every T002 path before accepting MVP.

## Phase 4: User Story 2 - Investigate within an authorized scope (P1)

**Goal** Give both admin roles equivalent bounded searches and exports.
**Independent test** Compare two organizations and personal activity across pages, details, metrics and exports. Reject foreign cursors and stop on permission loss.

- [ ] T026 [P] [US2] Exercise SC-002/003 in tests/integration/audit_query_test.go with 100,000 known IDs, ties, transfers, deletion, conflicting scopes, role loss, expired cursors and interrupted streams.
- [ ] T027 [P] [US2] Implement scope-first detail, count, combined UTC filters, routine exclusion and descending timestamp/ID keyset queries in models/audit/query.go.
- [ ] T028 [US2] Implement contract limits, authenticated 15-minute cursor bindings, cleanup invalidation and live batch authorization in services/audit/query.go. Freeze sequence before recording access and increment query usage by requested scope.
- [ ] T029 [P] [US2] Stream bounded LF-delimited JSON pages and exports in services/audit/export.go with continuation headers, final status trailers and scoped server-side completion tracking.
- [ ] T030 [P] [US2] Aggregate scoped daily counters, effective retention and distinct expired and held totals including overlap in services/audit/metrics.go. Use empty hold results until US3 supplies selectors.
- [ ] T031 [US2] Register both contract bases for events, detail, export and metrics in routers/api/v1/api.go, routers/api/v1/shared/audit.go and modules/structs/audit.go with JSON and NDJSON negotiation.
- [ ] T032 [US2] Connect existing audit_logs routes in routers/web/admin/audit.go, routers/web/org/setting/audit.go and routers/web/shared/audit/audit.go to shared search, differences, pagination, metrics and export status. Render templates/shared/audit/list.tmpl and templates/org/settings/audit_logs.tmpl with options/locale/locale_en-US.json. Treat missing completion as incomplete.

## Phase 5: User Story 3 - Preserve and verify evidence (P1)

**Goal** Enforce holds, independent approval and verifiable cleanup.
**Independent test** Release overlapping holds separately across two cleanup cycles. Distinguish approved removal, altered rows, tail loss and unavailable evidence.

- [ ] T033 [P] [US3] Exercise SC-005/006 in tests/integration/audit_preservation_test.go using controlled time, concurrent holds, cutoff ties, indefinite retention, alternate credentials, stale approvals, witness outages and each quickstart history mutation.
- [ ] T034 [P] [US3] Implement selector matching and proposal storage in models/audit/governance.go per data-model.md `Hold.ID`, `Hold.organization ID`, `Hold.user ID`, `Hold.UTC range`, `Hold.reason`, `Hold.creator`, `Hold.effective time`, `Hold.expiry`, `Hold.release time`, `Hold.version`, `Proposal.ID`, `Proposal.change type`, `Proposal.resource/version`, `Proposal.old and proposed values`, `Proposal.reason`, `Proposal.requester account ID`, `Proposal.reviewer account ID`, `Proposal.times` and `Proposal.status`.
- [ ] T035 [US3] Register additive governance tables in modelmigration/v29/v371.go and modelmigration/migrations.go and connect the shared hold predicate to services/audit/metrics.go.
- [ ] T036 [US3] Serialize all policy and hold changes in services/audit/governance.go. Route every weakening through witnessed proposals, recheck both live roles, underlying identities and versions at commit, retain protection on denial or error and start new epochs without closing gaps.
- [ ] T037 [P] [US3] Schedule hourly bounded cleanup in services/cron/tasks_extended.go and services/audit/cleanup.go. Under the policy lock recheck age and every hold, witness before deletion, advance generation and confirm committed removals per data-model.md `Cleanup manifest.cutoff`, `Cleanup manifest.scope`, `Cleanup manifest.sequences`, `Cleanup manifest.IDs` and `Cleanup manifest.digests`.
- [ ] T038 [P] [US3] Implement on-demand verification jobs and interval results in services/audit/verify.go comparing canonical rows to independent positions and latest head. Bridge only confirmed exact removals and report discrepancies and unverified ranges per contracts/audit.md.
- [ ] T039 [US3] Complete site policy, holds, proposals, decisions and verification routes and response types in routers/api/v1/admin/audit.go, routers/api/v1/api.go and modules/structs/audit.go including pending IDs and stale conflicts.
- [ ] T040 [US3] Add site review forms, hold dates and reasons, pending decisions and verification intervals in routers/web/admin/audit.go, routers/web/web.go, templates/admin/audit/list.tmpl and options/locale/locale_en-US.json with CSRF and server-side authorization.

## Phase 6: User Story 4 - Forward events to compliance teams (P2)

**Goal** Deliver independently to site and historical organization owners.
**Independent test** Swap HTTPS and syslog receivers, interrupt one across restart and verify stable IDs, recovery, safe replacement and zero prohibited connections.

- [ ] T041 [P] [US4] Exercise SC-002/004 in tests/integration/audit_stream_test.go with controlled TLS receivers, connection logs, DNS changes, IPv6, redirects, framing, probe timing, restart, cleanup and replacement during backlog.
- [ ] T042 [P] [US4] Register revision storage and indexed durable obligations in models/audit/stream.go per data-model.md `Destination.owner kind`, `Destination.owner ID`, `Destination.current revision`, `Revision.protocol`, `Revision.safe endpoint`, `Revision.encrypted credential reference`, `Revision.state`, `Revision.last probe`, `Revision.last success`, `Revision.consecutive failures`, `Revision.safe error class`, `Outbox.revision/event pair`, `Outbox.sanitized payload`, `Outbox.sequence`, `Outbox.due time`, `Outbox.lease owner`, `Outbox.lease expiry`, `Outbox.attempts` and `Outbox.status`.
- [ ] T043 [P] [US4] Build shared save, test and dial guards in services/audit/transport.go using modules/egress audit policy, fresh address checks, verified TLS and contract bounds. Prevent redirects, proxy bypass, downgrade and stale reuse.
- [ ] T044 [US4] Register stream migration in modelmigration/v29/v372.go and modelmigration/migrations.go. Connect services/audit/ledger.go to atomic site and historical organization obligations independent of local cleanup and view filters.
- [ ] T045 [P] [US4] Implement authenticated HTTPS NDJSON batches, whole-batch confirmation and HEAD probes in services/audit/https.go per contracts/audit.md.
- [ ] T046 [P] [US4] Implement mutual TLS RFC 5424 JSON messages, escaped controls, RFC 6587 byte counts, full-write confirmation and handshake probes in services/audit/syslog.go.
- [ ] T047 [US4] Implement owner-authorized versioned replacement, in-flight drain, pause, original-endpoint resume and witnessed retirement in services/audit/destination.go. Keep credentials write-only and release copies only after confirmation or reasoned retirement.
- [ ] T048 [US4] Wire post-commit ID queueing, startup replay, ten-second scans and four-minute probes in services/audit/dispatch.go, routers/init.go and services/cron/tasks_extended.go. Recover expired leases, isolate bounded batches fairly, retry with jittered exponential backoff capped at one minute and update owner health, backlog and daily attempt counters excluding probes.
- [ ] T049 [US4] Register stream GET/PUT, test, resume and retire for both scopes in routers/api/v1/api.go, routers/api/v1/shared/audit.go and modules/structs/audit.go with safe diagnostics and revision checks.
- [ ] T050 [US4] Add CSRF-protected stream controls and scoped health, failures, backlog and last success to routers/web/shared/audit/audit.go, routers/web/web.go, templates/shared/audit/list.tmpl and options/locale/locale_en-US.json.

## Phase 7: Polish and cross-cutting concerns

- [ ] T051 [P] Document coordinated upgrades, witness provisioning and recovery, gaps, approvals, delivery duplicates and receiver retention in custom/conf/app.example.ini and mirror configuration in the companion documentation per docs/development.md.
- [ ] T052 [P] Run the five-person browser exercise from specs/001-audit-streaming/quickstart.md and record whether four investigators finish correctly within five minutes. Reconcile all sinks and roles for zero leaks, extra frames or missing successes.
- [ ] T053 Run make fmt, make generate-swagger and applicable Go, template and frontend lint targets per AGENTS.md. Execute specs/001-audit-streaming/quickstart.md build, migration and integration checks across supported SQL engines. Verify bounded export memory and exact IDs, two cleanup cycles and SC-004 sustained load and recovery thresholds. Block release on uncovered inventory paths or failed criteria.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US4 → polish. US1 supplies evidence for all later stories. US3 completes US2 hold counts and US4 populates delivery metrics. Forwarding uses US1 capture independently of cleanup. Sequence shared migration registration, routes, templates and locale edits in phase order. Use the next free migration numbers if upstream advances.

Within each story prepare acceptance cases first, then storage, services, interfaces and integration. Run the independent test at each checkpoint. Parallel markers apply after preceding prerequisites are complete.

## Parallel examples

- US1 — After T016, split T017–T022 by subsystem and assign overlapping inventory callers once.
- US2 — After T028, build export T029 alongside metrics T030.
- US3 — After T036, build cleanup T037 alongside verification T038 against the witness contract.
- US4 — After T044, build HTTPS T045 alongside syslog T046.

## Implementation strategy

Validate T001–T025 as the recording MVP in a disposable instance. Add scoped investigation, then preservation, then both forwarding scopes. Repeat earlier acceptance exercises after each increment. Keep compliance opt-in and require all four stories and SC-001–006 for release.
