# Tasks: Report dashboards

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

## Format and path conventions

IDs indicate execution order. [P] marks independent work within a ready batch. Story labels map to spec.md. Source paths are relative to `plugins/discourse-data-explorer/`. Design paths are relative to this file. Use repository skills before editing applicable files. Apply the interface status codes, scoped IDs, strong parameters, CSRF and localized errors to every endpoint. Add English strings in `config/locales/client.en.yml` and `config/locales/server.en.yml` alongside each feature. Serialize shared registration and locale edits.

## Phase 1: Setup

Prepare the existing engine without new runtime dependencies.

- [X] T001 [P] Define both enablement checks and the three planned settings with defaults and client exposure in config/settings.yml and config/locales/server.en.yml.
- [X] T002 [P] Trace existing report routes, execution and automation in plugin.rb, config/routes.rb and lib/discourse_data_explorer/data_explorer.rb against quickstart.md step 1 to establish the disabled baseline.

## Phase 2: Foundational prerequisites

Complete these shared boundaries before starting any story.

- [X] T003 [P] Create site-local prefixed tables, keys, indexes and timestamps in db/migrate/20261225000100_create_dashboard_layouts.rb per data-model.md Dashboard.group_id, Dashboard.lock_version, Manager.group_id, Manager.user_id, Manager.designated_by_id and Manager.created_at.
- [X] T004 [P] Implement safe actor/system GroupHistory entries for all FR-20 actions in app/services/discourse_data_explorer/record_dashboard_change.rb with localized subjects and opaque recipient IDs.
- [X] T005 Implement persistent layout, virtual empty state and live delegation associations in app/models/discourse_data_explorer/dashboard.rb and app/models/discourse_data_explorer/manager.rb per data-model.md Dashboard.group_id and Manager.user_id.
- [X] T006 Register group-scoped Guardian checks in plugin.rb and lib/discourse_data_explorer/dashboard_guardian.rb for both settings, Query.for_group eligibility, read, management, designation and explicit destination grants even for admins.
- [X] T007 Provide transactional withdrawal hooks and live rechecks for role, membership, grant and definition changes including bulk replacements and destruction in plugin.rb and app/services/discourse_data_explorer/dashboard_access_changed.rb. Remove departed delegates and preserve configuration during disablement.

## Phase 3: User Story 1 - Build and read a team dashboard (P1, MVP)

**Goal** Give managers a durable layout and members fast saved results. **Independent test** Delegate Support, save three reports and reopen as a member. Verify order, read-only values, ages, List access and immediate denial after grant removal.

### Acceptance tests

- [X] T008 [P] [US1] Cover group base, picker, delegation, tile CRUD, layout, CSV and refresh contracts including role matrix, invalid inputs, limits and version conflicts in spec/requests/dashboards_spec.rb.
- [X] T009 [P] [US1] Exercise concurrent claims, 201 stale tiles, shared throttle, late results, failure and authority changes with frozen time and separate connections in spec/jobs/dashboard_refresh_spec.rb.
- [X] T010 [P] [US1] Cover empty, pending, incompatible, failed and successful presentations and keyboard moves in test/javascripts/integration/components/dashboard-test.gjs.
- [X] T011 [P] [US1] Exercise quickstart.md steps 1–3 including drag, reload, restricted cards, adoption and zero executions on open in spec/system/dashboard_spec.rb.

### Implementation

- [X] T012 [US1] Create tile storage and ordered uniqueness in db/migrate/20261225000200_create_dashboard_tiles.rb and app/models/discourse_data_explorer/tile.rb per data-model.md Tile.dashboard_id, Tile.query_id, Tile.creator_id, Tile.title, Tile.parameters, Tile.visualization, Tile.position, Tile.width, Tile.height, Tile.revision, Tile.suspended_at, Tile.last_manual_at, Tile.attempted_at, Tile.retry_at, Tile.lease ID/expiry and Tile.last attempt error code.
- [X] T013 [US1] Separate previews from full payloads in db/migrate/20261225000300_create_dashboard_snapshots.rb and app/models/discourse_data_explorer/snapshot.rb per data-model.md Snapshot.tile_id, Snapshot.effective definition, Snapshot.canonical bound-value digest including creator, Snapshot.revision, Snapshot.success_at, Snapshot.columns, Snapshot.types, Snapshot.row_count, Snapshot.preview and Snapshot.full result payload.
- [X] T014 [P] [US1] Resolve built-ins via QueryFinder, check declarations before casting, reject internal inputs and bind creator values in app/services/discourse_data_explorer/validate_dashboard_tile.rb per data-model.md Tile.query_id and Tile.parameters.
- [X] T015 [P] [US1] Implement designation and grouped accessible report choices with missing-grant reasons in app/services/discourse_data_explorer/manage_dashboard_members.rb and app/services/discourse_data_explorer/dashboard_reports.rb.
- [X] T016 [US1] Lock and version all mutations, validate complete layout permutations, handle first-write races, edit responsibility, adoption, invalidation, removal, audit and after-commit refresh in app/services/discourse_data_explorer/change_dashboard_layout.rb per data-model.md Dashboard.lock_version, Tile.position and Tile.revision.
- [X] T017 [US1] Extend app/services/discourse_data_explorer/dashboard_access_changed.rb to suspend affected tiles until adoption and invalidate obsolete results transactionally. Implement batched audience and digest checks, live built-in comparison, filtered related cards and matching failure fallback in app/services/discourse_data_explorer/read_dashboard.rb.
- [X] T018 [P] [US1] Implement site cycle claims, missing-first oldest selection, tie breaks, cap and backoff in app/jobs/scheduled/refresh_dashboard_tiles.rb and app/services/discourse_data_explorer/request_dashboard_refresh.rb including atomic manual cooldown and coalescing across triggers.
- [X] T019 [P] [US1] Build stored-row CSV and preview-only serialization with capabilities, ages and manager guidance in lib/discourse_data_explorer/dashboard_csv.rb and app/serializers/discourse_data_explorer/dashboard_serializer.rb.
- [X] T020 [US1] Execute DataExplorer.run_query outside locks under creator rights in app/jobs/regular/refresh_dashboard_tile.rb. Check lease, revision, definition and authorization before publishing, retain safe failure state and release expired claims per data-model.md Tile.retry_at and Snapshot.success_at.
- [X] T021 [US1] Expose US1 endpoints before dynamic IDs in config/routes.rb and app/controllers/discourse_data_explorer/dashboards_controller.rb including Retry-After and guarded full downloads.
- [X] T022 [P] [US1] Implement default Dashboard, List fallback, existing detail navigation and manager designation in assets/javascripts/discourse/group-reports-route-map.js, assets/javascripts/discourse/routes/group/reports/index.js and assets/javascripts/discourse/templates/group/reports/index.gjs.
- [X] T023 [P] [US1] Build localized FormKit picker and tile editor with field feedback, sizes and explicit adoption in assets/javascripts/discourse/components/dashboard-tile-editor.gjs.
- [X] T024 [P] [US1] Render escaped tables, filtered cards, Number and core-loader charts with live ages and distinct result states in assets/javascripts/discourse/components/dashboard-result.gjs per data-model.md Tile.visualization.
- [X] T025 [US1] Wire components, refresh, CSV, removal, drag and keyboard persistence, conflict reload and responsive packing in assets/javascripts/discourse/components/dashboard.gjs and assets/stylesheets/dashboard.scss per data-model.md Tile.position, Tile.width and Tile.height. Register styles in plugin.rb.

## Phase 4: User Story 2 - Receive a scheduled report (P2)

**Goal** Deliver individual packs with private controls. **Independent test** Schedule a Madrid weekday tile and monthly dashboard for five outsiders over two due dates. Change one recipient and check isolated effects and one copy per eligible occurrence.

### Acceptance tests

- [X] T026 [P] [US2] Test schedule CRUD and signed-out management contracts, inert rewritten links, proof isolation, alias checks and concurrent additions in spec/requests/dashboard_subscriptions_spec.rb.
- [X] T027 [P] [US2] Test quickstart.md steps 4–5 with duplicate polls, DST, all cadences, stale packs, format boundaries, private downloads, uncertain sends and withdrawals in spec/jobs/dashboard_delivery_spec.rb.

### Implementation

- [X] T028 [US2] Create subscription storage and associations in db/migrate/20261225000400_create_dashboard_subscriptions.rb and app/models/discourse_data_explorer/subscription.rb per data-model.md Subscription.dashboard_id, Subscription.tile_id, Subscription.creator_id, Subscription.origin, Subscription.cadence, Subscription.weekday, Subscription.local time, Subscription.IANA zone, Subscription.format, Subscription.skip_empty and Subscription.ended_at.
- [X] T029 [US2] Implement recipient indexes and credential lifecycle in db/migrate/20261225000500_create_dashboard_recipients.rb and app/models/discourse_data_explorer/recipient.rb per data-model.md Recipient.subscription_id, Recipient.user_id, Recipient.normalized outside email, Recipient.added_by, Recipient.state, Recipient.format/time/zone overrides, Recipient.next_due_at, Recipient.personal token digest and Recipient.encrypted recoverable token.
- [X] T030 [US2] Persist delivery claims and private attachment records in db/migrate/20261225000600_create_dashboard_occurrences.rb and app/models/discourse_data_explorer/occurrence.rb per data-model.md Occurrence.recipient, Occurrence.scheduled local date, Occurrence.due_at, Occurrence.state, Occurrence.lease, Occurrence.attempts, Occurrence.Papp/models/discourse_data_explorer/email reference and Occurrence.timestamps.
- [X] T031 [P] [US2] Implement TZInfo calendar rules and preference recalculation in app/services/discourse_data_explorer/dashboard_due_time.rb per data-model.md Recipient.next_due_at and Subscription.weekday.
- [X] T032 [P] [US2] Implement locked self/team creation, deduplication, cap, UserEmail checks, colleague additions, terminal cleanup and history in app/services/discourse_data_explorer/manage_dashboard_subscription.rb. Connect departure, issuer loss and tile removal to app/services/discourse_data_explorer/dashboard_access_changed.rb and app/services/discourse_data_explorer/change_dashboard_layout.rb.
- [X] T033 [US2] Claim and advance due rows atomically every five minutes in app/jobs/scheduled/dashboard_deliveries.rb. Resume after disablement without backlog and recover expired leases per data-model.md Occurrence.state.
- [X] T034 [US2] Rebuild ordered eligible packs, request missing or stale refreshes, withhold failures and apply empty rules in app/services/discourse_data_explorer/build_dashboard_pack.rb.
- [X] T035 [US2] Render contract subjects, limited tables, ages, full CSVs, reason and stable final links via app/mailers/dashboard_mailer.rb and app/services/discourse_data_explorer/send_dashboard_pack.rb. Revalidate layout, grants, account aliases and recipient before PostCreator or Email::Sender handoff, persist PM identity atomically and reconcile ambiguous retries.
- [X] T036 [US2] Expose subscription routes and recipient-only reauthorized PM CSV downloads in config/routes.rb and app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb.
- [X] T037 [P] [US2] Implement proof-only GET and CSRF-protected personal actions with isolated no-store pages in app/controllers/discourse_data_explorer/dashboard_preferences_controller.rb and app/views/dashboard_preferences/show.html.erb. Register management paths in config/routes.rb.
- [X] T038 [P] [US2] Wire member and manager scheduling, listing and cancellation with FormKit in assets/javascripts/discourse/components/dashboard-subscriptions.gjs and assets/javascripts/discourse/components/dashboard.gjs.

## Phase 5: User Story 3 - Publish one tile outside the forum (P2)

**Goal** Support independent links and host-approved frames. **Independent test** Open both signed out, rename and move the tile, then revoke each separately and verify issuer demotion permanently ends access.

### Acceptance tests

- [X] T039 [P] [US3] Cover Sharing, issuance, expiry, counts, CSV, revocation and embed contracts in spec/requests/dashboard_sharing_spec.rb.
- [X] T040 [P] [US3] Exercise quickstart.md step 6 in spec/system/dashboard_embed_spec.rb including cookie-free schemes, frame headers, direct access, restricted paths and host removal.

### Implementation

- [X] T041 [US3] Create publication tables and models in db/migrate/20261225000700_create_dashboard_publications.rb, app/models/discourse_data_explorer/share.rb and app/models/discourse_data_explorer/embed_permission.rb per data-model.md Share.tile, Share.issuer, Share.token digest, Share.expires_at, Share.revoked_at, Share.view_count, Embed permission.tile_id, Embed permission.issuer_id, Embed permission.enabled_at and Embed permission.disabled_at.
- [X] T042 [US3] Implement management, expiry choices, one-time URL return, independent revocation, snippet generation and audit in app/services/discourse_data_explorer/manage_dashboard_sharing.rb. Wire permanent issuer and tile cleanup in app/services/discourse_data_explorer/dashboard_access_changed.rb and app/services/discourse_data_explorer/change_dashboard_layout.rb.
- [X] T043 [US3] Expose manager and public routes in config/routes.rb and app/controllers/discourse_data_explorer/dashboard_sharing_controller.rb. Recheck issuer and anonymous output rights on HTML and CSV, count successful share HTML only and suppress unavailable metadata.
- [X] T044 [US3] Enforce iframe destination, HTTPS EmbeddableHost path evidence, origin-specific CSP and scoped frame exception in app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb. Render isolated light/dark saved results, share download and member-only forum navigation in app/views/dashboard_sharing/tile.html.erb.
- [X] T045 [US3] Connect Sharing controls, counts, expiry, copyable snippet with required referrer policy and creator-value disclosure in assets/javascripts/discourse/components/dashboard-sharing.gjs and assets/javascripts/discourse/components/dashboard.gjs.

## Phase 6: User Story 4 - Move a dashboard between sites (P3)

**Goal** Replace layouts safely across sites. **Independent test** Preview and confirm one exact reuse and one approved creation. Repeat with invalid values and verify indexed errors and unchanged state.

### Acceptance tests

- [X] T046 [P] [US4] Cover export allowlist, admin approvals, preview, cancellation and bound confirmation contracts in spec/requests/dashboard_transfer_spec.rb.
- [X] T047 [P] [US4] Race repeated imports and revoked approvals, force rollback and verify schedule preservation and tile cleanup per quickstart.md step 7 in spec/services/import_dashboard_spec.rb.

### Implementation

- [X] T048 [US4] Create approval storage and exact comparison in db/migrate/20261225000800_create_dashboard_approvals.rb and app/models/discourse_data_explorer/approval.rb per data-model.md Approval.group_id, Approval.approving admin, Approval.name, Approval.description, Approval.SQL, Approval.canonical declarations, Approval.definition digest and Approval.revoked_at.
- [X] T049 [P] [US4] Implement admin-only approval and withdrawal routes with exact destination and definition review in config/routes.rb, app/controllers/discourse_data_explorer/dashboard_approvals_controller.rb and assets/javascripts/discourse/components/dashboard-approvals.gjs. Mount in existing Data Explorer admin navigation via plugin.rb.
- [X] T050 [P] [US4] Serialize authorized v1 downloads with exact SQL and contract filename in app/services/discourse_data_explorer/export_dashboard.rb.
- [X] T051 [US4] Implement one preview/confirm validator for version, references, order, dimensions, limits, parsed declarations, values, exact granted reuse and approved creation in app/services/discourse_data_explorer/validate_dashboard_import.rb. Return indexed errors, impacts and short-lived signed proof bound to all contract inputs.
- [X] T052 [US4] Serialize imports per site, lock in stable order, revalidate proof and decisions, create missing importer-owned reports with approved grants and QueryTag.sync!, replace tiles and audit atomically in app/services/discourse_data_explorer/import_dashboard.rb. Preserve dashboard schedules, retire old dependencies and refresh after commit.
- [X] T053 [US4] Wire scoped transfer actions in config/routes.rb and app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb and integrate download, upload, full preview, cancel and explicit confirmation in assets/javascripts/discourse/components/dashboard-transfer.gjs and assets/javascripts/discourse/components/dashboard.gjs.

## Phase 7: Polish and cross-cutting concerns

Gate rollout on privacy, regression checks and measured outcomes.

- [X] T054 [P] Filter capability paths from Rails, analytics and errors via plugin.rb and document proxy redaction in quickstart.md. Check isolated pages for no-store, no-referrer, no third-party assets and uniform denial.
- [X] T055 [P] Implement weekly indexes and counters in db/migrate/20261225000900_create_dashboard_metrics.rb and app/services/discourse_data_explorer/record_dashboard_metrics.rb per data-model.md Weekly viewer.group, Weekly viewer.site week, Weekly viewer.user, displayed tile counts.group/report/channel/week and manual executions.group/report/week.
- [X] T056 Instrument successful dashboard, List and detail opens, tile displays and manual runs in plugin.rb, app/controllers/discourse_data_explorer/queries_controller.rb and app/controllers/discourse_data_explorer/dashboards_controller.rb. Deduplicate report totals across groups and exclude jobs, proofs and results.
- [ ] T057 Run migrations, plugin RSpec, QUnit, browser withdrawal matrix and disable/re-enable regression checks from quickstart.md. Run bin/lint --fix on changed source files and verify fixes.
- [ ] T058 Record SQL counts, payload, cold and warm 12-tile paint p95 and execution counts in quickstart.md. Follow step 8 for pre-enable baseline, four-week comparison, zero denominators and four partner ratings against SC-01–06 in spec.md.

## Dependencies and execution order

Setup → Foundation → US1 → (US2 and US3) → US4 → Polish.

US2 and US3 each need only US1. Merge shared routes, lifecycle hooks and dashboard component edits sequentially. US4 validation can start after US1, but replacement needs both distribution cleanup paths. Within each story, establish failing acceptance coverage first, then storage, services, endpoints and UI. Run that story’s checks before proceeding.

## Parallel examples

- US1 runs T008–T011 together, then T022–T024 together once endpoints exist.
- US2 runs T026 and T027 together, then T031 and T032 after storage.
- US3 runs T039 and T040 together against the two publication surfaces.
- US4 runs T046 and T047 together, then T049 and T050 after approval storage.

## Implementation strategy

Deliver T001–T025 as the MVP on a disposable site. Validate saved member reads and manual report compatibility before expanding distribution. Split scheduling and publication across teams, merge their withdrawal handling, then exercise replacement against both. Complete privacy checks and capture baseline metrics before partner enablement. Keep the setting off for rollback and collect post-adoption evidence separately.
