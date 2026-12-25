# Tasks: Change Events

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [HTTP and provisioning contract](contracts/http.md), [quickstart](quickstart.md).

## Format and path conventions

Paths start at the repository root. New filenames are proposed. [P] identifies independent work within a ready group. Story labels follow spec.md. Model citations use the record and descriptive field names from the model table. Use the contract for wire values and errors. Each independent check below is a story completion gate.

## Phase 1: Setup

- [X] T001 [P] Register the preview-off changeEvents toggle in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [X] T002 [P] Add validated retention, enrichment, provider origin/network bindings and both limits with FR-18 defaults in conf/defaults.ini and pkg/setting/change_events.go.
- [X] T003 [P] Review contribute/backend/instrumentation.md and define bounded outcome categories and secret-free audit interfaces in pkg/services/changeevents/observability.go.

## Phase 2: Foundational prerequisites

- [X] T004 Register additive tables, unique keys and due-work/search indexes for all nine data-model.md records in pkg/services/sqlstore/migrations/change_events.go and pkg/services/sqlstore/migrations/migrations.go.
- [X] T005 [P] Implement org-scoped transaction helpers, database time, opaque IDs and UTC millisecond/JSON codecs in pkg/services/changeevents/store.go.
- [X] T006 [P] Define fixed reader and inclusive writer roles, Org Admin defaults and separate annotation visibility checks in pkg/services/changeevents/access.go.
- [X] T007 [P] Define server capability and client gating with absent capability treated as disabled in pkg/api/frontendsettings.go and public/app/features/changeEvents/capabilities.ts.
- [X] T008 Wire the service, gated routes and worker lifecycle with cleanup available during disablement in pkg/server/wire.go, pkg/api/api.go and pkg/registry/backgroundsvcs/background_services.go. Run make gen-go.

**Checkpoint** Verify startup with the toggle off and migrations applied twice on each supported SQL dialect before enabling stories.

## Phase 3: User Story 1 - Connect and control a source (P1, MVP)

**Goal** Connect multiple tools to one revocable owner source and publish durable annotations.

**Independent test** Create payments-ci, send the signed sample, a GitHub default-branch push and Argo running notification to one URL. Verify actual formats, shared defaults and distinct markers. Disable and expect 410 with no new work.

### Tests

- [X] T009 [P] [US1] Write management and delivery contract cases in pkg/api/change_events_test.go for roles, invisible orgs, token omission/clear, conflicts, credential redaction, all hook outcomes and rollback on failed commit.
- [X] T010 [P] [US1] Table-test every supported event, conflicting discriminators, ignored states, malformed payloads, exact bytes and timestamp boundaries in pkg/services/changeevents/parser_test.go.
- [X] T011 [P] [US1] Cover concurrent quotas, disable races, lease takeover, uncertain saves, restarts and annotation cleanup with TestIntegration cases in pkg/services/changeevents/store_test.go. Use synctest for rotation cutoffs.
- [X] T012 [P] [US1] Cover role-dependent controls, sample delivery and credential isolation with RTL/MSW in public/app/features/changeEvents/Sources.test.tsx.

### Implementation

- [X] T013 [US1] Implement owner management through create/read/versioned update, link checks, serialized quota and immediate disable/re-enable in pkg/services/changeevents/source.go per [data-model.md](data-model.md) `Source.UID`, `Source.owner org`, `Source.name`, `Source.type`, `Source.labels`, `Source.dashboard UIDs`, `Source.folder UIDs`, `Source.enabled`, `Source.quiet flag`, `Source.duration`, `Source.version`, `Source.deletedAt`, `Source.purgeAt`.
- [X] T014 [US1] Implement secrets-service encryption, independent URL regeneration, explicit reveal, rotation and token replacement in pkg/services/changeevents/credentials.go per [data-model.md](data-model.md) `Credentials.Source UID`, `Credentials.address key`, `Credentials.digest`, `Credentials.current signing key`, `Credentials.previous signing key`, `Credentials.previousUntil`, `Credentials.repository token`, `Credentials.trusted binding`, `Credentials.token version`.
- [X] T015 [P] [US1] Implement ordered detection, constant-time native and Generic verification, Argo address authentication and normalization for all contract formats in pkg/services/changeevents/parser.go per [data-model.md](data-model.md) `Envelope.Event UID`, `Envelope.source UID`, `Envelope.name snapshot`, `Envelope.format`, `Envelope.kind`, `Envelope.message`, `Envelope.occurredAt`, `Envelope.receivedAt`, `Envelope.source sequence`, `Envelope.deployment ID`, `Envelope.effective string labels`, `Envelope.titled links`, `Envelope.ordered references`, `Envelope.original JSON bytes`, `Envelope.safe routing header values`.
- [X] T016 [P] [US1] Expose owner settings, reveal, rotate and regenerate-address operations with no-store responses and lifecycle audit calls in pkg/api/change_sources.go.
- [X] T017 [US1] Merge defaults, serialize admission against edits, enforce rate limits with Retry-After and atomically persist envelope and owner work in pkg/services/changeevents/admission.go per [data-model.md](data-model.md) `Rate bucket.Source`, `Rate bucket.UTC minute`, `Rate bucket.accepted request count` and [data-model.md](data-model.md) `Destination job.event`, `Destination job.org`, `Destination job.grant revision`, `Destination job.quiet policy snapshot`, `Destination job.phase`, `Destination job.attempts`, `Destination job.lease owner`, `Destination job.fencing version`, `Destination job.lease expiry`, `Destination job.next attempt`, `Destination job.sanitized failure`.
- [X] T018 [US1] Mount the session-independent hook in pkg/api/change_hooks.go, redact private paths before logging/tracing in pkg/middleware/logger.go and report one sanitized outcome per request. Return event IDs only after commit and ignore unsupported authenticated events without work.
- [X] T019 [US1] Implement individual transactional annotation saves with copy reservation and uncertain-write reconciliation in pkg/services/annotations/annotationsimpl/xorm_store.go and pkg/services/changeevents/annotations.go. Apply FR-08 tags and trusted pointer per [data-model.md](data-model.md) `Event copy.org`, `Event copy.event`, `Event copy.annotation ID`, `Event copy.service`, `Event copy.env`, `Event copy.kind`, `Event copy.occurrence`, `Event copy.searchable message`, `Event copy.source name`, `Event copy.enrichment status`.
- [ ] T020 [US1] Implement conditional claims, fencing, ordered processing, retry/backoff and permanent failure reporting in pkg/services/changeevents/worker.go. Sweep expired buckets and orphan evidence without recreating retained-out markers in pkg/services/changeevents/cleanup.go.
- [X] T021 [US1] Add gated Administration navigation and role-aware list/editor for owner settings, write-only token, links, tool guidance, raw visibility warning and credential actions in public/app/routes/routes.tsx and public/app/features/changeEvents/Sources.tsx. Keep secrets outside shared caches and analytics.
- [X] T022 [US1] Sign a Generic sample locally and send it to the real URL without session credentials in public/app/features/changeEvents/delivery.ts. Connect copy and test actions in public/app/features/changeEvents/Sources.tsx.

## Phase 4: User Story 2 - Investigate an incident (P1)

**Goal** Find and inspect authorized changes across investigation surfaces.

**Independent test** Seed two services, staging and prod, and a shared change. Narrow payments/prod time as viewer, compare markers and drawer, inspect hover and lossless raw values, then verify Explore and six-hour rule results during provider failure. Compare viewer denial with owner writer replay.

### Tests

- [ ] T023 [P] [US2] Exercise events, raw, links and detail contracts including pagination beyond 100, forged tags, deleted annotations and cross-org denial in pkg/api/change_events_query_test.go.
- [ ] T024 [P] [US2] Test provider order, partial success, timeout, network restrictions, cache isolation and sanitized UTF-8 errors with fake transports in pkg/services/changeevents/enrichment_test.go.
- [ ] T025 [P] [US2] Test scene round trips, explicit overrides, folder moves and duplicate prevention in public/app/features/dashboard-scene/serialization/annotations.test.ts.
- [ ] T026 [P] [US2] Test accessible drawer interactions, stale requests, multi-select, large integers and replay gating with RTL/MSW in public/app/features/changeEvents/Timeline.test.tsx.

### Implementation

- [X] T027 [P] [US2] Implement live authorized joins, inclusive ranges, shared service semantics, exact env, repeated filters, literal text and descending stable cursors in pkg/services/changeevents/query.go.
- [X] T028 [P] [US2] Implement hosted and configured provider clients using Grafana HTTP infrastructure in pkg/services/changeevents/providers.go. Enforce exact origins, ports, HTTP opt-in, connect-time network checks, no redirects and repository-bound credentials.
- [X] T029 [US2] Run bounded independent retries for the first 20 references with provider preference/fallback under one ten-second lookup deadline in pkg/services/changeevents/enrichment.go. Preserve partial results, suppress unsafe bodies, redact before 2048-byte truncation and invalidate private cache on credential changes per [data-model.md](data-model.md) `Context.Event copy`, `Context.reference ordinal`, `Context.provider`, `Context.host`, `Context.repo`, `Context.revision`, `Context.title`, `Context.author`, `Context.additions`, `Context.deletions`, `Context.review number`, `Context.review title`, `Context.safe error`, `Context.destination`, `Context.canonical origin`, `Context.access scope`.
- [X] T030 [US2] Expose events, details, original bytes and readable dashboard/folder applicability in pkg/api/change_events_query.go without leaking management data.
- [X] T031 [US2] Implement RTK Query pagination, cancellation and shared time, text, kind, service and environment mapping including All in public/app/features/changeEvents/api.ts and public/app/features/changeEvents/Timeline.tsx.
- [X] T032 [P] [US2] Render escaped hover metadata, labels, receipt, source, HTTP(S) links, errors and lossless formatted JSON in public/app/features/changeEvents/Details.tsx. Require owner writer reveal and clipboard warning for locally re-signed shell-safe curl replay from original bytes and safe headers.
- [X] T033 [P] [US2] Add editable Changes layer, new service dashboard defaults, runtime links and override persistence in public/app/features/dashboard-scene/scene/DashboardAnnotationsDataLayer.ts, public/app/features/dashboard-scene/serialization/annotations.ts and public/app/features/dashboard-scene/serialization/dataLayersToAnnotations.ts. Reuse timeline filters without restricting evidence by links.
- [X] T034 [US2] Mount the shared drawer beside both pickers independently of layer state in public/app/features/dashboard-scene/scene/DashboardControls.tsx and public/app/features/explore/ExploreToolbar.tsx. Follow active pane and connect marker hover/details.
- [X] T035 [P] [US2] Support change tag searches and opt-in Explore graph markers in public/app/plugins/datasource/grafana/datasource.ts.
- [X] T036 [P] [US2] Follow public/app/features/alerting/unified/AGENTS.md and mount six hours of changes for the rule service in public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx.

## Phase 5: User Story 3 - Keep rollout noise quiet (P2)

**Goal** Bound suppression to the intended deployment and matching alerts.

**Independent test** Check default off, repeat a start, verify one extended silence and unrelated paging, then check success, failure and natural expiry separately.

### Tests

- [X] T037 [P] [US3] Cover quiet settings validation and approval denial in pkg/api/change_quiet_test.go.
- [X] T038 [P] [US3] Use synctest and fake silence responses for simultaneous waves, missing IDs/matchers, elapsed starts, changed terminal labels, isolated keys and ambiguous retries in pkg/services/changeevents/windows_test.go.

### Implementation

- [X] T039 [US3] Enable validated quiet settings and admission snapshots in pkg/services/changeevents/source.go and pkg/services/changeevents/admission.go per data-model.md Source.quiet flag and Source.duration.
- [X] T040 [US3] Implement ordered start, extension, terminal and deadline transitions with exact usable noninternal matchers in pkg/services/changeevents/windows.go per [data-model.md](data-model.md) `Window.org`, `Window.source UID`, `Window.deployment ID`, `Window.initiating event`, `Window.last sequence`, `Window.exact matchers`, `Window.silence ID`, `Window.desired state`, `Window.deadline`, `Window.reconciliation state`.
- [X] T041 [US3] Integrate destination-scoped service identity with pkg/services/ngalert/notifier/silence_svc.go in pkg/services/changeevents/silences.go. Set finite EndsAt and exact FR-15 comment, persist returned IDs, reconcile uncertain writes by identity/comment/matchers/times and quarantine ambiguity.
- [X] T042 [US3] Connect post-annotation reconciliation and independent closing retries across disablement or purge in pkg/services/changeevents/worker.go. Expose authorized silence-to-event lookup in pkg/api/change_events_query.go.
- [X] T043 [P] [US3] Add opt-in duration controls and validation feedback in public/app/features/changeEvents/Sources.tsx.
- [X] T044 [P] [US3] Render authorized event links from stored associations on Silences in public/app/features/alerting/unified/components/silences/ChangeEventLink.tsx and integrate in public/app/features/alerting/unified/components/silences/SilencesTable.tsx.

## Phase 6: User Story 4 - Share and recover a source (P2)

**Goal** Preserve approved distribution and recover accidental deletions.

**Independent test** Approve two destinations, exclude a third, remove creator membership and delete while active. Verify identical labels and separate windows during retention, restore original credentials and history, then revoke one destination and repeat deletion while disabled.

### Tests

- [X] T045 [P] [US4] Test memberships, posting versus quiet approval, escalation, revocation and recovery status codes in pkg/api/change_grants_test.go.
- [X] T046 [P] [US4] Add TestIntegration cases for duplicate destinations, partial outage, creator departure and purge with pending jobs in pkg/services/changeevents/sharing_test.go. Use synctest for exact retention boundaries.
- [X] T047 [P] [US4] Cover repeated apply, omitted entries, secure substitution and explicit restore in pkg/services/provisioning/change-events/config_test.go.
- [X] T048 [P] [US4] Cover membership selection, approval errors, deletion warning and Recently deleted restoration in public/app/features/changeEvents/Sharing.test.tsx.

### Implementation

- [X] T049 [US4] Implement selection-time membership and verified destination authority for independent posting and quiet consent in pkg/services/changeevents/grants.go per [data-model.md](data-model.md) `Grant.source`, `Grant.destination org`, `Grant.posting approval`, `Grant.quiet approval`, `Grant.approving actor`, `Grant.revision`, `Grant.revocation time`.
- [X] T050 [US4] Recheck grants at admission, deduplicate owner and approved destinations and isolate retries without fallback in pkg/services/changeevents/admission.go and pkg/services/changeevents/worker.go. Preserve accepted policy and outstanding closes after revocation.
- [X] T051 [US4] Implement retained-name/quota handling, cutoff enforcement, prior-state restore and independent configuration purge in pkg/services/changeevents/source.go and pkg/services/changeevents/cleanup.go per data-model.md Source.deletedAt and Source.purgeAt.
- [X] T052 [US4] Expose membership, destination grant/revoke, deleted listing, delete and restore with actor audit in pkg/api/change_sources.go.
- [X] T053 [P] [US4] Reconcile versioned YAML by org and stable key through shared commands with server-admin grants and explicit desired state in pkg/services/provisioning/change-events/config.go and pkg/services/provisioning/provisioning.go.
- [X] T054 [P] [US4] Add Also post to, destination approvals, disable-first warning, Recently deleted and restore to public/app/features/changeEvents/Sources.tsx and public/app/features/changeEvents/Sharing.tsx.
- [ ] T055 [P] [US4] Publish downstream Terraform resource and grant mapping with protected state in specs/001-change-events/contracts/http.md and validate repeated apply, drift, import, restore and destroy against a disposable server with the separately released provider.

## Phase 7: Polish and cross-cutting concerns

- [ ] T056 [P] Register FR-19 metrics once with fixed labels and single-reporter window gauge in pkg/services/changeevents/observability.go. Include backlog/retry age, validate Enterprise actor hooks and aggregate org/type usage without org metric labels.
- [X] T057 [P] Instrument eligible dashboard adoption and drawer opens using permitted incident context in public/app/features/changeEvents/analytics.ts and public/app/features/changeEvents/Timeline.tsx. Exclude payloads and credentials.
- [X] T058 [P] Follow docs/AGENTS.md and publish CI migration, tag mapping, signed hooks, proxy redaction, sandbox comparison, duplicate prevention and rollback in docs/sources/administration/change-events/index.md.
- [X] T059 [P] Automate the four independent checks and flag-off manual annotation regression in e2e-playwright/change-events/change-events.spec.ts.
- [ ] T060 Run specs/001-change-events/quickstart.md including Go, SQLite/PostgreSQL/MySQL, affected Jest and Playwright suites. Repeat generation and verify backend-first compatibility, flag-off cleanup and rollback.
- [ ] T061 Execute SC-01 and SC-03 in specs/001-change-events/quickstart.md with delayed providers, restart and outage. Record ten-minute 50/s/instance p99 below 150 ms, visibility within five seconds and 14-destination copy and silence results against accepted IDs.
- [ ] T062 Track SC-02, SC-04 and SC-05 against specs/001-change-events/plan.md during partner trials and rollout. Verify four of five unaided connections, adoption and incident ratios and the defined ticket baseline before switching pkg/services/featuremgmt/registry.go to default on for 14.0 and regenerating toggles.

## Dependencies & execution order

Setup → foundation → US1 → US2 and US3 → US4 → polish. US3 can develop window logic alongside US2 once US1 publishes markers. Its event link requires US2 details. US4 needs US3 for independent destination windows. Use seeded copies for investigation tests and a fake notifier for window tests. Complete each phase's tests before implementation and run them again at its checkpoint. Serialize edits to shared source, worker and UI files.

## Parallel examples by story

- US1 runs T009–T012 together, then T015 alongside T016 after credential support.
- US2 runs T027 alongside T028, then T032 alongside T033 once shared filters exist.
- US3 runs T037 alongside T038 and T043 alongside T044 after T042.
- US4 runs T045–T048 together and T053–T055 after T052 with a running contract-compatible server for provider validation.

## Implementation strategy

Deliver T001–T022 first behind the preview flag. Verify the sample in existing organization annotations. Keep later controls hidden until their backend operations exist. Ship separate backend and frontend changes for each increment, backend first. Add investigation, then quieting and sharing, repeating prior checks at each milestone. Track external provider, Enterprise and GA evidence separately from local test results.
