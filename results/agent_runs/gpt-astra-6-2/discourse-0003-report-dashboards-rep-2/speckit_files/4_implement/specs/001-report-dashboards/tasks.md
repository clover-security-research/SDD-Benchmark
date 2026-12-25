---
description: "Implementation tasks for Report dashboards"
---

# Tasks: Report dashboards

Use [spec.md](spec.md) for acceptance, [plan.md](plan.md) and [research.md](research.md) for architecture, [data-model.md](data-model.md) for invariants, [contracts/interfaces.md](contracts/interfaces.md) for routes and [quickstart.md](quickstart.md) for validation. Implementation paths below are relative to `plugins/discourse-data-explorer/` unless marked repository-relative. New filenames identify proposed plugin files. A [P] marks work that can proceed alongside the named peer after its prerequisites.

## Phase 1 — Setup

- [X] T001 Register the default-off dashboard switch and both configurable limits from FR-001/004/007 in `config/settings.yml`, with descriptions in `config/locales/server.en.yml`. Verify existing plugin enablement remains a prerequisite.

## Phase 2 — Shared foundation

- [X] T002 [P] Create additive plugin migrations starting at `db/migrate/20261225000001_create_data_explorer_dashboards.rb` and ActiveRecord models starting at `app/models/discourse_data_explorer/dashboard.rb`. Implement the core keys, associations, constraints, indexes and UTC storage from data-model.md: `Dashboard.id`, `Dashboard.group_id`, `Dashboard.layout revision`, `Manager designation.group_id`, `Manager designation.member_id`, `Manager designation.granted_by_id`, `Manager designation.granted_at`, `Tile.dashboard_id`, `Tile.query_id`, `Tile.title`, `Tile.typed parameters JSONB`, `Tile.visualization`, `Tile.x`, `Tile.y`, `Tile.width`, `Tile.height`, `Tile.display order`, `Tile.editor_id`, `Tile.configuration revision`, `Tile.next_refresh_at`. Support shipped query IDs.
- [X] T003 [P] Implement reusable site, eligible group, member, owner/admin, designated manager and explicit group-query-share checks in `lib/discourse_data_explorer/dashboard_guardian.rb`. Batch checks for reads and expose capabilities. Require the destination share even for admin-authored tiles.
- [X] T004 Wire synchronous authority invalidation into `plugin.rb` and `app/services/discourse_data_explorer/invalidate_dashboard_authority.rb`. Cover membership, ownership, designation, admin status, query share and retirement paths, including bulk changes. Persist authority generations or retire grants so regrant cannot resurrect old authority. Provide a transaction-scoped history writer for data-model.md `Activity and metrics.GroupHistory actor/group/action` with localized subjects and safe IDs.

## Phase 3 — US1 · Read the team's morning dashboard (P1, MVP)

**Independent test.** Save a 14-day bar chart alongside a number and table, then open the board as a member. Check period, layout, age and List. Withdraw a share and verify the next read withholds its output.

- [X] T005 [P] [US1] Implement lazy dashboard creation, empty-board reads, owner/admin designation, manager CRUD, retirement, and atomic revision-checked layout in `app/services/discourse_data_explorer/update_dashboard.rb`. Lock the dashboard, validate all placements, limits and typed parameters against current effective declarations, record tile create/remove history and invalidate dependent work on retirement.
- [X] T006 [P] [US1] Create snapshot storage in `db/migrate/20261225000002_create_data_explorer_tile_snapshots.rb` and `app/models/discourse_data_explorer/tile_snapshot.rb` following data-model.md: `Tile snapshot.tile_id`, `Tile snapshot.definition/configuration fingerprint`, `Tile snapshot.audience projection`, `Tile snapshot.columns`, `Tile snapshot.typed rows`, `Tile snapshot.object references`, `Tile snapshot.succeeded_at`, `Tile snapshot.attempt_at`, `Tile snapshot.failure category`, `Tile snapshot.refresh lease`.
- [X] T007 [US1] Implement the shared snapshot projection in `app/services/discourse_data_explorer/project_dashboard_result.rb`. Resolve current definitions including shipped queries, fingerprint effective SQL/declarations/values/editor, admit only verifiably safe or exact-definition admin-classified output per research.md, batch-filter rows and linked resources for group, reader or anonymous external audience and build authorized cards and CSV from the same projection. Withhold uncertain content.
- [X] T008 [US1] Implement site-local quarter-hour oldest-first claims and shared 200-tile interval budget in `app/jobs/scheduled/refresh_dashboard_tiles.rb` and leased execution in `app/jobs/regular/refresh_dashboard_tile.rb`. Coalesce requests, stagger overflow, cast saved parameters and execute with current editor and existing limits. Recheck version, authority and retirement before storing bounded output. Distinguish empty success, pending and failed attempts with eligible matching prior success.
- [X] T009 [US1] Mount the Group Reports read, report-picker, manager, tile, layout and refresh interfaces in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboards_controller.rb` per contract. Preload bounded previews, return both picker groups with safe discovery metadata, enforce status codes and throttle manual enqueue per tile. Keep Group Reports JSON, numeric detail/run and recurring automation compatible.
- [X] T010 [US1] Add Dashboard-first and List routing in `assets/javascripts/discourse/group-reports-route-map.js` and implement the group board and manager forms in `assets/javascripts/discourse/components/report-dashboard.gjs`. Support all tile edits, designations, picker share guidance, keyboard layout changes and focus restoration, age/status, shape validation, accessible table alternatives and mobile layout. Localize controls in `config/locales/client.en.yml` and style in `assets/stylesheets/report-dashboard.scss`. Restore legacy navigation when disabled.
- [X] T011 [US1] Instrument member reads and existing group manual runs in `plugin.rb` and `app/services/discourse_data_explorer/record_dashboard_usage.rb`; add indexed counters in `db/migrate/20261225000003_create_data_explorer_dashboard_metrics.rb`. Implement data-model.md `Activity and metrics.group/week/user visit` and `Activity and metrics.group/query/week manual runs and tile views`; register the weekly group viewer report and exclude background runs.

## Phase 4 — US2 · Receive a scheduled report (P2)

**Independent test.** Schedule a weekday Madrid tile PM and monthly dashboard emails. Change one recipient's time and format, add a colleague and pause. Check the next eligible occurrence for each recipient and verify that other schedules retain their preferences.

- [X] T012 [P] [US2] Implement subscription, recipient and outbox models and indexes in `db/migrate/20261225000004_create_data_explorer_dashboard_subscriptions.rb` and models starting at `app/models/discourse_data_explorer/dashboard_subscription.rb`. Apply data-model.md: `Subscription.dashboard_id`, `Subscription.tile_id`, `Subscription.creator_id`, `Subscription.enrollment authority`, `Subscription.title`, `Subscription.default recurrence/weekday/month-day`, `Subscription.timezone`, `Subscription.local time`, `Subscription.format`, `Subscription.skip_empty`, `Recipient.subscription_id`, `Recipient.account_id`, `Recipient.normalized email`, `Recipient.private credential digest`, `Recipient.enrollment source/authorizer`, `Recipient.parent enrollment`, `Recipient.recurrence settings and overrides`, `Recipient.state`, `Recipient.next_due_at`, `Delivery occurrence.recipient_id`, `Delivery occurrence.scheduled local occurrence key`, `Delivery occurrence.due_at`, `Delivery occurrence.state`, `Delivery occurrence.attempt/lease`, `Delivery occurrence.PM or email reference`.
- [X] T013 [P] [US2] Implement local occurrence calculation in `lib/discourse_data_explorer/dashboard_recurrence.rb` for daily, weekdays, weekly and monthly schedules, including DST gaps/folds and short months per spec.md.
- [X] T014 [US2] Implement create/remove, enrollment and recipient preference operations in `app/services/discourse_data_explorer/manage_dashboard_subscription.rb`. Enforce self/delegated permissions, resolve all account aliases, normalize external addresses, lock around deduplication and limit checks, issue separate stable private credentials, retain colleague authority lineage and record subscription history.
- [X] T015 [US2] Expose group subscription routes and scanner-safe recipient management in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb`. Implement private token GET and authentic POST actions with live authority and recipient isolation, including unsubscribe invalidation and independent colleague enrollment.
- [X] T016 [US2] Build localized scheduling and recipient controls in `assets/javascripts/discourse/components/dashboard-subscription-form.gjs` and `app/views/discourse_data_explorer/dashboard_subscriptions/manage.html.erb`. Wire tile/board selection from the board, all schedule/format/empty options and private sign-in-free preference actions.
- [X] T017 [US2] Implement five-minute due sweeps in `app/jobs/scheduled/enqueue_dashboard_deliveries.rb` and durable claims in `app/jobs/regular/deliver_dashboard_occurrence.rb`. Resolve current addresses, lineage, membership and ordered eligible tiles at dispatch; defer pending, failed or stale snapshots for refresh, preserve partial-pack headings and honor skip-empty. Cancel revoked work, resume at next valid occurrence after re-enable and keep retries on the original claim.
- [X] T018 [US2] Produce system PMs and individual multipart email in `app/services/discourse_data_explorer/send_dashboard_delivery.rb` and `app/mailers/discourse_data_explorer/dashboard_mailer.rb`. Follow the contract for subjects, ages, inline limits, chart tables, CSV escaping/attachments and private footer. Add recipient-authorized PM download in `config/routes.rb`; recheck eligibility at release. Commit PM and receipt together; correlate EmailLog and stable message ID, reconcile uncertain SMTP handoff and withhold automatic retries until outcome is definitive.

## Phase 5 — US3 · Publish one tile (P2)

**Independent test.** Open a link and CSV signed out after renaming its tile. Load an admitted intranet frame with cookies blocked. Repeat after revocation or publisher demotion and verify all three representations withhold the result.

- [X] T019 [P] [US3] Create publication, host credential and admission storage in `db/migrate/20261225000005_create_data_explorer_dashboard_publications.rb` with models starting at `app/models/discourse_data_explorer/dashboard_share_link.rb`. Apply data-model.md: `Share link.tile_id`, `Share link.publisher_id`, `Share link.credential digest`, `Share link.expires_at`, `Share link.revoked_at`, `Share link.successful_view_count`, `Embed permission.tile_id`, `Embed permission.publisher_id`, `Embed permission.enabled_at`, `Embed permission.revoked_at`, `Embed permission.generation`.
- [X] T020 [P] [US3] Build localized manager Sharing controls against the interface contract in `assets/javascripts/discourse/components/dashboard-sharing.gjs` for link lifetime, revocation, view counts and independent per-tile embed enablement with a copyable 600×400 snippet and scheme.
- [X] T021 [US3] Implement manager publication mutations, activity, Sharing metadata and signed-out token HTML/CSV in `app/controllers/discourse_data_explorer/dashboard_publications_controller.rb`, `app/services/discourse_data_explorer/manage_dashboard_publication.rb` and `config/routes.rb`. Enforce lifetime, publisher, live share, projection and generation at release; count successful HTML views only, use private/no-store and no-referrer responses and preserve valid URLs through edits.
- [X] T022 [US3] Implement admin host credential provisioning, rotation and revocation plus shell, backend admission and redemption routes in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb`. Validate EmbeddableHost host/path, credential, nonce, tile and generation, atomically redeem short-lived single-use tickets and repeat live authorization before returning projected data.
- [X] T023 [US3] Implement empty frame shell and exact-origin parent/frame exchange in `app/views/discourse_data_explorer/dashboard_embeds/show.html.erb` and `assets/javascripts/dashboard-embed.js`. Apply frame-ancestors policy, support approved backend viewer admission without third-party cookies, light/dark and member-only Open in Discourse. Connect Sharing to the board and document the parent backend integration in `specs/001-report-dashboards/quickstart.md` (repository-relative).

## Phase 6 — US4 · Move a dashboard between sites (P3)

**Independent test.** Export two tiles and import over an existing board. Compare ordered layout and parameters. Try a missing report as manager, verify no change, then explicitly approve creation and sharing as admin.

- [X] T024 [P] [US4] Implement the authorized version 1 download in `app/services/discourse_data_explorer/export_dashboard.rb` using the exact filename, local references, report declarations and exclusions in contracts/interfaces.md.
- [X] T025 [P] [US4] Implement read-only file parsing and preview in `app/services/discourse_data_explorer/preview_dashboard_import.rb`. Validate version, size, references, full layout, tile limit and typed values, resolve exact destination name/SQL including shipped definitions, detect ambiguity and declaration conflicts, return per-tile errors/admin actions plus digest and revision.
- [X] T026 [US4] Implement confirm in `app/services/discourse_data_explorer/import_dashboard.rb`. Under dashboard lock compare digest/revision, repeat validation and authorization, use admin-approved CreateQuery/AddQueryGroups and imported-dashboard tag, replace atomically, retire old tile dependents and preserve board subscriptions. Assign new identities and importer, disable publication, record activity and enqueue fresh results after commit.
- [X] T027 [US4] Expose export/preview/confirm in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb`. Connect localized download, file selection, preview errors, explicit admin approvals and confirmation in `assets/javascripts/discourse/components/dashboard-transfer.gjs` to group management.

## Phase 7 — Polish and cross-cutting validation

- [X] T028 Exercise the four independent tests and withdrawal matrix in `specs/001-report-dashboards/quickstart.md` (repository-relative), including queued work, regrant, disablement and legacy List/run/automation. Run the plugin RSpec and QUnit suites and repository `bin/lint --fix` on changed implementation files.
- [X] T029 Measure the 12-tile read and multisite refresh workloads in `specs/001-report-dashboards/quickstart.md` (repository-relative); record p95 below 400 ms, zero foreground executions, interval caps, oldest-first progress and any discrepancies.
- [ ] T030 Apply the partner release gates in `specs/001-report-dashboards/plan.md` (repository-relative). Capture pre-beta manual-run and admin-hour baselines, compare the same cohort against SC-002/003 and record partner workflow and withdrawal evidence for SC-004/005 before GA.

## Dependencies and parallel execution

Setup → foundation → US1 → {US2, US3, US4} → cross-cutting validation. US4 can exercise replacement on a seeded board; verify retirement of live subscriptions and publications again when US2 and US3 are integrated. Serialize edits to shared routes, board entry points, registrations and locale files.

| Phase | Parallel example | Join point |
| --- | --- | --- |
| Foundation | T002 schema and T003 Guardian | T004 authority lifecycle |
| US1 | T005 board mutations and T006 snapshot storage | Both precede worker and route integration |
| US2 | T012 persistence and T013 calendar arithmetic | Both feed occurrence scheduling |
| US3 | T019 storage and T020 Sharing component against the contract | Integrate at T021–T023 |
| US4 | T024 exporter and T025 read-only preview | Connect both after transactional confirm |

## Implementation strategy

Deliver the shared foundation and US1 as the MVP. Verify the three-tile member journey, cached reads and withdrawal behavior before enabling it for a pilot. Add US2 and US3 as separately verifiable P2 increments, then US4. Use the default-off flag for staged exposure and the quickstart measurements for release decisions.

Foundation implementation note: PostgreSQL triggers maintain authority generations and invalidate withdrawn shares synchronously, including bulk writes that bypass Rails callbacks. Query withdrawal preserves tile placement, invalidates cached output and ends tile-specific grants.
