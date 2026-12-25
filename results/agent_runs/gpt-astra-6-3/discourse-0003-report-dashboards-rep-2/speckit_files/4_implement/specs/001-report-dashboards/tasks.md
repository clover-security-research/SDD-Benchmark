# Tasks: Report dashboards

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/dashboard.md) and [validation](quickstart.md).

## Format and paths

Paths are relative to `plugins/discourse-data-explorer/` unless identified as repository paths. [P] indicates independent work in the same batch after preceding prerequisites. Follow the contract for verbs, payloads, status codes and errors. Use the repository skills for each implementation area. Include translated sentence-case strings in `config/locales/client.en.yml` and `config/locales/server.en.yml` with each surface. Use escaped output, FormKit, UI kit and responsive BEM styles throughout.

For prose fields in [data-model.md](data-model.md), citations use snake_case for the corresponding phrase. Snapshot.row_chunks denotes the separate ordered chunks, Recipient.email the normalized address, Recipient.time, Recipient.zone and Recipient.format the overrides, and Recipient.encrypted_token the recoverable control token. Each migration includes the common site-local prefix and timestamps.

## Phase 1: Setup

- [X] T001 Add all three FR-01/03/10 settings and descriptions in config/settings.yml and config/locales/server.en.yml with specified defaults and minimal client exposure.
- [X] T002 Establish group JSON routing outside the report ID segment in config/routes.rb and a session-required base in app/controllers/discourse_data_explorer/dashboard_base_controller.rb with scoped group lookup, CSRF, strong input handling and localized contract errors.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Create site-local timestamped configuration tables, indexes and models in db/migrate/20261225000100_create_dashboard_configuration.rb and app/models/discourse_data_explorer/{dashboard,designation,tile}.rb following data-model.md Dashboard.group_id, Dashboard.lock_version, Designation.group_id, Designation.user_id, Designation.granted_by_id, Designation.granted_at, Tile.dashboard, Tile.creator, Tile.query_id, Tile.source_group_id, Tile.query_group_id, Tile.title, Tile.visualization, Tile.values, Tile.x, Tile.y, Tile.width, Tile.height, Tile.revision, Tile.last_manual_at and Tile.retired_at. Preserve original grant identity across deletion.
- [X] T004 [P] Create durable indexed snapshot, lease and row storage in db/migrate/20261225000200_create_dashboard_snapshots.rb and app/models/discourse_data_explorer/{snapshot,row_chunk}.rb per data-model.md Snapshot.tile, Snapshot.revision, Snapshot.query_definition_digest, Snapshot.attempt_generation, Snapshot.state, Snapshot.last_success_at, Snapshot.column_types, Snapshot.row_count, Snapshot.preview and Snapshot.row_chunks (Snapshot.row_chunks.tile, Snapshot.row_chunks.generation, Snapshot.row_chunks.ordinal). Keep full runner output separate from bounded previews.
- [X] T005 [P] Implement localized GroupHistory change_group_setting writes with safe actor references and system fallback in lib/discourse_data_explorer/dashboard_history.rb. Create indexed measurement storage in db/migrate/20261225000300_create_dashboard_events.rb and app/models/discourse_data_explorer/dashboard_event.rb per data-model.md Events.group, Events.tile_id, Events.query_id, Events.viewer_id, Events.kind, Events.elapsed_milliseconds and Events.timestamp. Exclude sensitive payloads throughout.
- [X] T006 Register Guardian helpers in plugin.rb and implement batched live site, destination, role union, membership, creator and exact QueryGroup checks in lib/discourse_data_explorer/dashboard_access.rb. Require eligible Query.for_group results even for admin source selection. Deny retired or stale results on every channel.
- [X] T007 Implement shared viewer and anonymous preview, paged row and formula-safe CSV projection in lib/discourse_data_explorer/dashboard_projection.rb. Batch all five card types under current Guardian, stripping restricted values before serialization and keeping enrichment out of storage.

**Checkpoint** — All stories use the same live authorization and projection rules.

## Phase 3: US1 — Build and read a team dashboard (P1, MVP)

**Independent test** — Appoint Maya, publish three Support and Leads tiles, rearrange and reopen as a member. Verify fixed results, unchanged List permissions, no executions on open and one accepted concurrent manual refresh.

### Acceptance coverage

- [X] T008 [P] [US1] Cover group reads, rows, sources, designations, tile writes, layout and refresh contracts in spec/requests/dashboard_spec.rb including role denials, empty GET without writes, invalid values, stale versions and throttling.
- [X] T009 [P] [US1] Exercise failure, retry, duplicate workers, edit races, site isolation and 201-candidate ordering in spec/jobs/dashboard_refresh_spec.rb.
- [X] T010 [P] [US1] Cover tab fallback, bookmarks, keyboard layout, visualizations and pending, failed and empty states in test/javascripts/acceptance/dashboard-test.js and test/javascripts/integration/dashboard-tile-test.gjs.

### Implementation

- [X] T011 [P] [US1] Implement owner/admin designation changes and two-section eligible sources with parameter schemas in app/services/discourse_data_explorer/dashboard_management.rb and app/controllers/discourse_data_explorer/dashboard_managers_controller.rb. Wire managers and sources in config/routes.rb.
- [X] T012 [P] [US1] Validate raw declared parameters before casting, choices and complete two-column rectangle maps per contract in lib/discourse_data_explorer/dashboard_validation.rb. Return tile and field errors for editor and import.
- [X] T013 [US1] Implement Service::Base mutations in app/services/discourse_data_explorer/update_dashboard.rb with first-write creation, dashboard locking, version conflicts, audience confirmation, limit changes, retirement and history. Apply data-model.md Tile.creator and Tile.revision transitions for content versus layout changes and queue pending content after commit.
- [X] T014 [US1] Implement expiring claims and creator QueryRunner execution outside locks in app/services/discourse_data_explorer/refresh_tile.rb and app/jobs/regular/refresh_dashboard_tile.rb. Recheck live authority, digest, declarations, generation and revision before atomic publication. Preserve valid periodic previews and expose only prior age on failure.
- [X] T015 [US1] Implement site-scoped priority, staggering, overflow and failure backoff per data-model.md in app/jobs/scheduled/refresh_dashboards.rb and atomic server-time manual reservation with Retry-After in app/services/discourse_data_explorer/request_tile_refresh.rb.
- [X] T016 [US1] Connect dashboard, rows, tile CRUD, layout and refresh routes in config/routes.rb and app/controllers/discourse_data_explorer/dashboards_controller.rb. Batch projected previews, capabilities, derived title and ordered states in app/serializers/discourse_data_explorer/dashboard_serializer.rb. Keep reads execution-free.
- [X] T017 [US1] Integrate default Dashboard and ?tab=list with eligibility fallback in assets/javascripts/discourse/routes/group/reports/index.js, assets/javascripts/discourse/controllers/group/reports/index.js and assets/javascripts/discourse/templates/group/reports/index.gjs. Preserve direct reports and refresh pending displays from stored reads.
- [X] T018 [P] [US1] Build role controls, source and audience confirmation, schema-driven fields, display choices, removal and manual refresh feedback in assets/javascripts/discourse/components/dashboard-editor.gjs.
- [X] T019 [P] [US1] Render paged tables, standard cards, first numeric value, bar and line series via existing chart loader, accessible fallback, ages and distinct result states in assets/javascripts/discourse/components/dashboard-tile.gjs.
- [X] T020 [US1] Compose editor and tiles with drag, resize, keyboard alternatives, conflict recovery and ordered mobile layout in assets/javascripts/discourse/components/dashboard-grid.gjs and assets/stylesheets/dashboard.scss. Mount on assets/javascripts/discourse/templates/group/reports/index.gjs and register styles in plugin.rb.
- [X] T021 [US1] Record scoped visible tiles and open-to-render time via POST views in config/routes.rb, app/controllers/discourse_data_explorer/dashboard_views_controller.rb and assets/javascripts/discourse/components/dashboard-grid.gjs. Count interactive runs separately in app/controllers/discourse_data_explorer/queries_controller.rb and app/controllers/discourse_data_explorer/query_controller.rb.

## Phase 4: US2 — Withdraw access everywhere (P1)

**Independent test** — Pause a worker, remove its grant, restore a different grant and resume. Check reads and publication stay blocked until authorized editing. Repeat for demotion and removal. Run the full active-channel scenario again in Phase 8.

- [X] T022 [P] [US2] Specify withdrawal at claim, completion, read and file handoff with simulated consumers in spec/services/dashboard_withdrawal_spec.rb including bulk paths, overlapping roles, rejoin and suspension.
- [X] T023 [P] [US2] Cover membership loss, continuing member rights after demotion, alternative grant denial and explicit reauthorization in spec/requests/dashboard_withdrawal_spec.rb.
- [X] T024 [US2] Implement persistent tile invalidation, lease cancellation, delegation cleanup and transactional retirement notifications in app/services/discourse_data_explorer/withdraw_dashboard_access.rb. Distinguish reversible site or destination suspension from permanent actor or source loss.
- [X] T025 [US2] Wire individual and bulk membership, owner, admin, designation, query and grant changes in plugin.rb, app/services/discourse_data_explorer/dashboard_management.rb and app/services/discourse_data_explorer/update_dashboard.rb. Invalidate changed definitions immediately, revalidate and enqueue eligible work after commit. Handle callback-bypassing deletes.
- [X] T026 [US2] Centralize final version and authority checks for reads, workers and downstream handoffs in lib/discourse_data_explorer/dashboard_access.rb, lib/discourse_data_explorer/dashboard_projection.rb and app/services/discourse_data_explorer/refresh_tile.rb. Reject obsolete completions and require explicit eligible edits after permanent loss.

## Phase 5: US3 — Receive and manage scheduled reports (P2)

**Independent test** — Verify one Madrid weekday PM, five separate monthly emails, 100 displayed rows and complete CSV. Follow a redirected link signed out and change only one recipient. Race two additions with nine addresses.

- [X] T027 [P] [US3] Cover subscription CRUD, recipient token controls, colleague races, private files, lowered limits and withdrawal in spec/requests/dashboard_subscriptions_spec.rb.
- [X] T028 [P] [US3] Cover DST, month end, retries, duplicate ticks, account conversion, empty versus failed packs, order, formatting and channel receipts in spec/jobs/dashboard_deliveries_spec.rb.
- [X] T029 [US3] Create indexed delivery tables and models in db/migrate/20261225000400_create_dashboard_deliveries.rb and app/models/discourse_data_explorer/{subscription,recipient,occurrence}.rb per data-model.md Subscription.dashboard_id, Subscription.tile_id, Subscription.creator_id, Subscription.kind, Subscription.cadence, Subscription.weekday, Subscription.day_of_month, Subscription.local_time, Subscription.zone, Subscription.format, Subscription.skip_empty, Subscription.ended_at, Recipient.subscription_id, Recipient.user_id, Recipient.email, Recipient.added_by, Recipient.time, Recipient.zone, Recipient.format, Recipient.token_digest, Recipient.encrypted_token, Recipient.state, Recipient.next_due_at, Occurrence.recipient_id, Occurrence.scheduled_local_date, Occurrence.intended_utc_instant, Occurrence.status, Occurrence.channel, Occurrence.receipt_id and Occurrence.timestamps.
- [X] T030 [P] [US3] Calculate inherited and overridden future slots with TZInfo for all four cadences and clock transitions in lib/discourse_data_explorer/delivery_schedule.rb.
- [X] T031 [P] [US3] Implement isolated opaque token handling, filtered logs, no-store, no-referrer, uniform denials, first-party assets and rate limiting for public surfaces in app/controllers/discourse_data_explorer/dashboard_public_controller.rb and plugin.rb.
- [X] T032 [US3] Implement personal and team lifecycle, locked identity and cap checks, UserEmail resolution, colleague provenance, preferences, stable controls and history in app/services/discourse_data_explorer/manage_subscription.rb. Connect US2 to end affected subscriptions and recipients permanently on retirement or authority loss.
- [X] T033 [US3] Claim due occurrences every five minutes in app/jobs/scheduled/dashboard_deliveries.rb and app/services/discourse_data_explorer/dispatch_dashboard.rb. Resolve current ordered scope, wait and retry stale or incomplete packs, apply skip-empty and recheck versions, membership, address identity and authority at handoff.
- [X] T034 [US3] Build individual PostCreator PMs and MIME email per contract in app/services/discourse_data_explorer/send_dashboard_delivery.rb and app/mailers/discourse_data_explorer/dashboard_mailer.rb. Include local subject, projected tables, private full CSV, reason and stable footer. Persist private files, receipts and terminal outcomes, holding uncertain sends for reconciliation.
- [X] T035 [US3] Wire subscription management, signed-out read-only GET, CSRF-protected preference and colleague actions and reauthorized original-account downloads in config/routes.rb and app/controllers/discourse_data_explorer/{dashboard_subscriptions,recipient_controls,delivery_files}_controller.rb.
- [X] T036 [US3] Mount scoped scheduling and team removal forms in assets/javascripts/discourse/components/dashboard-grid.gjs and assets/javascripts/discourse/components/dashboard-subscriptions.gjs. Render isolated signed-out schedule and controls in app/views/discourse_data_explorer/recipient_controls/show.html.erb.

## Phase 6: US4 — Publish a tile outside the forum (P2)

**Independent test** — Follow a signed-out link across edits and revoke it. Compare approved and unapproved iframe parents with cookies blocked, then remove approval and retry.

- [X] T037 [P] [US4] Cover sharing management, HTML-only counts, CSV parity, expiry, edit stability, withdrawal and independent revocation in spec/requests/dashboard_sharing_spec.rb.
- [X] T038 [P] [US4] Verify HTTPS parent paths and ports, blocked cookies, direct navigation, CSP, schemes and live host removal in spec/system/dashboard_embed_spec.rb.
- [X] T039 [US4] Create publication tables and models in db/migrate/20261225000500_create_dashboard_publications.rb and app/models/discourse_data_explorer/{share,embed_permission}.rb per data-model.md Share.tile_id, Share.creator_id, Share.token_digest, Share.expires_at, Share.revoked_at, Share.view_count, Embed permission.tile, Embed permission.enabling_user and Embed permission.enabled_at.
- [X] T040 [US4] Implement independent grants, contract expiry choices, creation-only secrets, snippet generation and history in app/services/discourse_data_explorer/manage_publication.rb. Connect permanent revocation to US2 actor loss and tile retirement.
- [X] T041 [US4] Wire sharing status, share CRUD and embed toggles in config/routes.rb and app/controllers/discourse_data_explorer/dashboard_sharing_controller.rb. Register public HTML, CSV and iframe routes using T031 protections.
- [X] T042 [P] [US4] Serve minimal anonymous HTML and CSV with atomic successful page counts in app/controllers/discourse_data_explorer/dashboard_shares_controller.rb and app/views/discourse_data_explorer/dashboard_shares/show.html.erb.
- [X] T043 [P] [US4] Require iframe metadata and full HTTPS EmbeddableHost.record_for_url approval on every request in app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb. Scope frame headers to matched origin and render anonymous light/dark results with eligible-member navigation in app/views/discourse_data_explorer/dashboard_embeds/show.html.erb.
- [X] T044 [US4] Mount Sharing in assets/javascripts/discourse/components/dashboard-tile.gjs and assets/javascripts/discourse/components/dashboard-sharing.gjs with expiry, counts, copy and revoke controls, embed toggle, scheme, snippet and browser enforcement limitation.

## Phase 7: US5 — Move a dashboard between sites (P3)

**Independent test** — Preview and cancel, confirm twice with one exact match and one approved missing report, then try invalid parameters and altered SQL. Compare counts, grants, history and layout after each attempt.

- [X] T045 [P] [US5] Cover v1 export exclusions, admin approval/revocation, preview, destination authorization and tile errors in spec/requests/dashboard_transfer_spec.rb.
- [X] T046 [P] [US5] Verify ambiguity, inaccessible matches, concurrent imports, changed decisions, rollback, retired dependencies and post-commit refresh in spec/services/import_dashboard_spec.rb.
- [X] T047 [US5] Persist destination approvals in db/migrate/20261225000600_create_dashboard_approvals.rb and app/models/discourse_data_explorer/approval.rb per data-model.md Approval.destination_group, Approval.admin, Approval.canonical_definition, Approval.digest and Approval.revoked_at.
- [X] T048 [US5] Implement exact definition and intended grant review and revocation in config/routes.rb and app/controllers/discourse_data_explorer/dashboard_approvals_controller.rb under the admin engine. Provide admin controls in assets/javascripts/discourse/components/dashboard-approvals.gjs mounted from the admin plugin UI.
- [X] T049 [US5] Implement contract filename, allowlisted v1 export and strict duplicate-key, version, reference, geometry, declaration and parameter validation in lib/discourse_data_explorer/dashboard_file.rb using T012.
- [X] T050 [US5] Implement write-free ordered preview with destination preference, explicit source selection, inaccessible match rejection, exact local approval, version and digest in app/services/discourse_data_explorer/preview_dashboard.rb.
- [X] T051 [US5] Lock group and approvals, serialize identical definitions and revalidate file and choices in app/services/discourse_data_explorer/import_dashboard.rb. Atomically reuse or create importer-owned tagged reports with approved grants, preserve admin-only SQL rights, retire old tiles, retain dashboard subscriptions, replace layout and record history. Queue new snapshots after commit.
- [X] T052 [US5] Connect scoped export, preview and confirmation in config/routes.rb and app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb. Mount file, selection, destination, error, cancel and replacement controls in assets/javascripts/discourse/components/dashboard-transfer.gjs and assets/javascripts/discourse/components/dashboard-grid.gjs.

## Phase 8: Polish and cross-cutting concerns

- [ ] T053 [P] Aggregate weekly group viewers, impressions, interactive runs and latency percentiles in lib/discourse_data_explorer/dashboard_metrics.rb. Verify SC-01 with repository specs/001-report-dashboards/quickstart.md step 6 and capture the SC-02 baseline before beta.
- [X] T054 [P] Run the complete US2 matrix in spec/system/dashboard_withdrawal_spec.rb against active shares, embeds, recipient controls, PM files, pending deliveries and running refreshes. Reconcile SC-05 receipts and verify List and automation behavior with dashboards disabled.
- [ ] T055 Run migrations, plugin RSpec, QUnit and browser workflows from repository specs/001-report-dashboards/quickstart.md. Check mobile, keyboard, translations and both schemes. Run repository bin/lint --fix on changed implementation files and verify fixes.
- [ ] T056 Record rollout evidence alongside repository specs/001-report-dashboards/quickstart.md for SC-02–04 using the specified comparison windows, normalized runs, admin hours and four independent partner sign-offs. Track pending and uncertain occurrences and verify flag suspension before rollout.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → (US3 and US4) → US5 → Polish.
US4 can start alongside US3. Complete T029–T031 before T041. US5 validation and approval work can begin after US2, with replacement integration following both distribution stories. Serialize shared route, locale, registration and grid edits. Within stories establish acceptance coverage first, then persistence, services, endpoints and UI. Run each independent check before moving on.

## Parallel examples

| Story | Independent work |
| --- | --- |
| US1 | T011 and T012, then T018 and T019 after T017 |
| US2 | T022 and T023 |
| US3 | T030 and T031 after T029 |
| US4 | T042 and T043 after T041 |
| US5 | T045 and T046 |

## Implementation strategy

Demo US1 first behind the disabled-by-default flag. Complete both P1 stories before enabling a pilot. Add scheduling and external publication independently, rerunning withdrawal checks for each. Introduce transfer last and validate rollback before partner trials. Treat T056 as a longitudinal release check after implementation.
