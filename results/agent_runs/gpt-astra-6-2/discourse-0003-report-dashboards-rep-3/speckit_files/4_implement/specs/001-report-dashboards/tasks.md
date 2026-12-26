---
description: "Implementation tasks for Report dashboards"
---

# Tasks: Report dashboards

**Input.** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths in checklist items are relative to `plugins/discourse-data-explorer/` unless explicitly marked repository-relative. Use the pinned dependencies. For each story, write the listed regression checks first and run them against the completed increment. Apply the contract’s status codes, scoping and CSRF rules to every endpoint and localize all user-facing controls and errors.

## Phase 1 — Setup

- [X] T001 Register the default-off dashboard switch and tile and external-recipient limits with the specified defaults in `config/settings.yml` and `config/locales/server.en.yml`. Preserve the existing plugin switch.

## Phase 2 — Shared foundation

- [X] T002 [P] Create the dashboard table in `db/migrate/20261225000100_create_data_explorer_dashboards.rb` and lazy race-safe first-write lookup in `app/models/discourse_data_explorer/dashboard.rb`. Read an unsaved empty layout for an eligible group. Implement the definitions in [data-model.md](data-model.md) for `Dashboard.Primary key`, `Dashboard.group FK`, `Dashboard.layout revision`, `Dashboard.timestamps`.
- [X] T003 [P] Create scoped delegation storage and its uniqueness index in `db/migrate/20261225000200_create_data_explorer_manager_designations.rb` and `app/models/discourse_data_explorer/manager_designation.rb`. Implement the definitions in [data-model.md](data-model.md) for `Manager designation.Group FK`, `Manager designation.user FK`, `Manager designation.grantor`, `Manager designation.timestamp`.
- [X] T004 Register group-scoped read, manage, delegate and publish checks in `plugin.rb` and `lib/discourse_data_explorer/dashboard_guardian.rb`. Check both switches, live shares, membership, ownership and admin rights. Track withdrawal generations and clear departed delegations, including on demotion or regrant, so derived authorizations cannot revive.
- [X] T005 Centralize transactional GroupHistory recording and translated actions in `lib/discourse_data_explorer/dashboard_activity.rb` and `config/locales/server.en.yml`. Record group, actor and recipient provenance where applicable, using the system actor for email-only actions. Omit credentials, addresses and results.

## Phase 3 — US1 · Read and arrange a team dashboard (P1, MVP)

Deliver the editable group layout, authorized stored results and background refresh.

**Independent check.** Have an owner configure three reports, delegate an edit and have a member reopen the dashboard. Check order, sizes, values, age, read-only controls and zero query runs. Remove the last share and repeat the read.

- [X] T006 [P] [US1] Cover dashboard, picker, layout, delegation and refresh endpoint contracts including disabled/legacy routes and stale revisions in `spec/requests/dashboard_spec.rb`.
- [X] T007 [P] [US1] Cover group navigation, keyboard layout changes, saved parameters, visualization fallback and member controls in `test/javascripts/acceptance/group-dashboard-test.js`.
- [X] T008 [P] [US1] Cover the 200-selection interval budget across overlapping ticks, retry fairness, concurrent definition edits, demotion, typed reference visibility and failure freshness in `spec/jobs/dashboard_refresh_spec.rb`.
- [X] T009 [US1] Create indexed ordered tiles in `db/migrate/20261225000300_create_data_explorer_dashboard_tiles.rb` and `app/models/discourse_data_explorer/dashboard_tile.rb`. Implement the definitions in [data-model.md](data-model.md) for `Tile.Dashboard FK`, `Tile.shared query ID`, `Tile.last editor/creator FK`, `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.ordered position`, `Tile.canonical parameters`, `Tile.execution revision`, `Tile.timestamps`.
- [X] T010 [US1] Persist bounded typed results and indexed refresh state separately from layout in `db/migrate/20261225000400_create_data_explorer_tile_snapshots.rb` and `app/models/discourse_data_explorer/tile_snapshot.rb`; cascade removal with the parent tile. Implement the definitions in [data-model.md](data-model.md) for `Tile snapshot.Unique tile FK`, `Tile snapshot.execution revision`, `Tile snapshot.resolved definition fingerprint`, `Tile snapshot.effective parameters including internal editor context`, `Tile snapshot.creator ID`, `Tile snapshot.typed columns and rows`, `Tile snapshot.truncation flag`, `Tile snapshot.last success`, `Tile snapshot.last attempt`, `Tile snapshot.safe failure category`, `Tile snapshot.next eligible attempt`, `Tile snapshot.claim/lease`.
- [X] T011 [US1] Resolve bundled and stored reports, canonical defaults, types and admin-approved list choices in `lib/discourse_data_explorer/dashboard_definition.rb`. Reject unknown, internal and invalid inputs, fingerprint effective definitions, and distinguish other-membership discovery from destination publication.
- [X] T012 [US1] Implement tile CRUD, complete layout permutations with optimistic revision checks, capacity locking, actor transfer and manager designation changes in `app/services/discourse_data_explorer/update_dashboard.rb`. Audit tile creation/removal atomically and queue changed inputs after commit.
- [X] T013 [US1] Claim due work every 15 minutes in `app/jobs/scheduled/select_dashboard_tiles.rb` and execute in `app/jobs/regular/refresh_dashboard_tile.rb`. Select unfilled or stale oldest first with attempt ordering, ID tie-breaks, failure backoff and a site-wide interval budget. Stagger overflow and coalesce jobs. Invoke typed read-only QueryRunner outside layout locks with the editor and existing ten-second timeout. Recheck grants, definition and revision before publication.
- [X] T014 [US1] Build batched Guardian projection in `app/services/discourse_data_explorer/project_dashboard_result.rb` and `app/serializers/discourse_data_explorer/dashboard_serializer.rb`. Preload ordered tiles and related objects, redact invisible reference cells across formats, preserve authorized cards and distinguish waiting, empty, fresh, stale, failed and unavailable using last successful refresh.
- [X] T015 [US1] Wire the member and manager contracts in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboards_controller.rb`. Include options, delegation, tile mutations, revisioned layout, and 202/429 background refresh with per-tile minute throttling. Keep GET free of execution/enqueue and preserve Reports index JSON.
- [X] T016 [US1] Register static Dashboard/List before dynamic report IDs in `assets/javascripts/discourse/group-reports-route-map.js`. Integrate the eligible default dashboard and legacy list fallback with `assets/javascripts/discourse/components/group-dashboard.gjs`, including links to existing report detail/manual execution.
- [X] T017 [US1] Build manager picker, delegated-manager controls, FormKit editor and accessible resize/reorder actions in `assets/javascripts/discourse/components/dashboard-tile-editor.gjs`. Render table, number and series charts with keyboard controls, bounded table previews, permitted cards, refresh ages and accessible table alternatives in `assets/javascripts/discourse/components/dashboard-tile.gjs`. Wire into the dashboard and localize in `config/locales/client.en.yml`.

## Phase 4 — US2 · Receive the morning report (P2)

Deliver personal and sponsored tile or dashboard schedules.

**Independent check.** Check an 08:30 Madrid weekday PM and monthly five-address email pack, replay a tick, open a rewritten manage URL after another send, and withdraw membership before delivery.

- [X] T018 [P] [US2] Cover subscription and token management routes, scope, concurrency at the cap, previews and withdrawal in `spec/requests/dashboard_subscriptions_spec.rb`.
- [X] T019 [P] [US2] Cover DST gaps/overlaps, monthly clamping, retries, stale packs, truncation, attachment privacy, recipient eligibility and delivery logs in `spec/jobs/dashboard_delivery_spec.rb`.
- [X] T020 [US2] Create subscription storage in `db/migrate/20261225000500_create_data_explorer_subscriptions.rb` and `app/models/discourse_data_explorer/dashboard_subscription.rb`. Keep dashboard subscriptions across tile removal. Implement the definitions in [data-model.md](data-model.md) for `Subscription.Dashboard FK`, `Subscription.nullable tile FK`, `Subscription.creator`, `Subscription.scope`, `Subscription.base recurrence`, `Subscription.weekday/day-of-month`, `Subscription.local time`, `Subscription.IANA zone`, `Subscription.format`, `Subscription.skip-empty`, `Subscription.active state`.
- [X] T021 [US2] Create indexed recipient storage and cascade tile subscription cleanup in `db/migrate/20261225000600_create_data_explorer_recipients.rb` and `app/models/discourse_data_explorer/dashboard_recipient.rb`. Implement the definitions in [data-model.md](data-model.md) for `Recipient.Subscription FK`, `Recipient.account ID or normalized email identity`, `Recipient.added-by user/recipient`, `Recipient.status`, `Recipient.personal time/format overrides`, `Recipient.next due`, `Recipient.management version`.
- [X] T022 [US2] Persist recoverable occurrence claims in `db/migrate/20261225000700_create_data_explorer_delivery_occurrences.rb` and `app/models/discourse_data_explorer/delivery_occurrence.rb`. Implement the definitions in [data-model.md](data-model.md) for `Delivery occurrence.Recipient FK`, `Delivery occurrence.scheduled local date and slot`, `Delivery occurrence.immutable unique occurrence key`, `Delivery occurrence.due time`, `Delivery occurrence.claim lease`, `Delivery occurrence.state`, `Delivery occurrence.PM/email reference`, `Delivery occurrence.attempt outcome`.
- [X] T023 [US2] Implement personal and sponsored create/delete plus add-colleague policy in `app/services/discourse_data_explorer/manage_dashboard_subscription.rb`. Resolve all account aliases, lock and deduplicate before cap checks, retain sponsor generation, audit creation/removal and recheck account membership at send.
- [X] T024 [US2] Compute daily, weekdays, weekly and monthly local slots with personal overrides in `lib/discourse_data_explorer/dashboard_schedule.rb`. In `app/jobs/scheduled/select_dashboard_deliveries.rb` claim due occurrences every five minutes, recover expired leases and isolate recipient failures.
- [X] T025 [US2] Build each pack in `app/services/discourse_data_explorer/dispatch_dashboard_delivery.rb` using live order and recipient-specific projections. Refresh stale results asynchronously and recheck eligibility immediately before send. Hold unavailable packs, suppress zero tiles or all-empty when selected. Emit the specified dated subject, tile ages, 100-row tables, full authorized CSVs, footer and stable recipient link. Use system PMs with protected attachments and individually logged Email::Sender mail. Advance once on send/skip and reconcile ambiguous handoffs before retry.
- [X] T026 [US2] Expose subscription endpoints and purpose-bound versioned manage URLs in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb`. Render read-only GET/HEAD, require CSRF-protected POST for personal changes and colleague addition. Keep pause/resume links stable, revoke on unsubscribe and reject ID-only or withdrawn authority.
- [X] T027 [US2] Add tile/dashboard scheduling and recipient controls in `assets/javascripts/discourse/components/dashboard-subscription-form.gjs` and signed-out schedule, time, format, pause/resume, unsubscribe and colleague controls in `app/views/discourse_data_explorer/dashboard_subscriptions/manage.html.erb`. Connect group controls and translate both surfaces.

## Phase 5 — US3 · Share a tile with the board (P2)

Publish one stable revocable URL per link.

**Independent check.** Open a signed-out page and CSV after renaming its tile and editing its SQL. Verify fresh authorized values, then check both resources after expiry, revocation and issuer demotion.

- [X] T028 [P] [US3] Cover issue/inspect/revoke and signed-out page/CSV contracts, cache headers, view counts and regrant behavior in `spec/requests/dashboard_share_links_spec.rb`.
- [X] T029 [P] [US3] Cover Sharing panel expiry choices, copy and revoke actions in `test/javascripts/integration/components/dashboard-sharing-test.gjs`.
- [X] T030 [US3] Create link storage with tile cascade in `db/migrate/20261225000800_create_data_explorer_share_links.rb` and `app/models/discourse_data_explorer/dashboard_share_link.rb`. Implement the definitions in [data-model.md](data-model.md) for `Share link.Tile FK`, `Share link.issuer`, `Share link.unique opaque grant identity`, `Share link.expiry or null`, `Share link.revoked time`, `Share link.views`.
- [X] T031 [US3] Implement issue, inspect and revoke with activity records and public HTML/CSV routes in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_share_links_controller.rb`. Check purpose, issuer generation and current anonymous projection on both representations. Return uniform unavailability, private no-store and no-referrer headers, redact token paths from logs and count successful page views atomically.
- [X] T032 [US3] Expose contract expiry choices and manager grant controls in `assets/javascripts/discourse/components/dashboard-sharing.gjs`, connected to each editable tile. Render current title, age, result and CSV download in `app/views/discourse_data_explorer/dashboard_share_links/show.html.erb`.

## Phase 6 — US4 · Read a tile on the intranet (P2)

Render authorized tiles on approved embedding pages without forum cookies.

**Independent check.** Paste the snippet on approved and unapproved HTTPS origins with cookies blocked. Check both schemes and direct navigation, then disable the grant or remove the host and reload.

- [X] T033 [P] [US4] Cover toggle, shell, challenge, assertion and redemption contracts including issuer withdrawal, host/path removal and reuse in `spec/requests/dashboard_embeds_spec.rb`.
- [X] T034 [P] [US4] Exercise the parent/frame exchange on two separate origins, direct access, color schemes and member navigation in `spec/system/dashboard_embed_spec.rb`.
- [X] T035 [US4] Implement independent, tile-scoped revocable embeds and cascade in `db/migrate/20261225000900_create_data_explorer_embed_grants.rb` and `app/models/discourse_data_explorer/dashboard_embed_grant.rb`. Implement the definitions in [data-model.md](data-model.md) for `Embed grant.Unique tile FK`, `Embed grant.issuer`, `Embed grant.enabled state`, `Embed grant.grant generation`.
- [X] T036 [US4] Implement revocable server-side host credential provisioning in `admin/assets/javascripts/discourse/components/dashboard-embed-hosts.gjs` with admin-only endpoints in `app/controllers/discourse_data_explorer/dashboard_embed_hosts_controller.rb`. Supply a deployable host helper and parent listener in `examples/dashboard_embed/host_helper.rb` and `examples/dashboard_embed/parent.js` with intranet session authentication, current page/path checks and authenticated server assertion requests. Document partner setup in `examples/dashboard_embed/README.md`.
- [X] T037 [US4] Implement manager toggle/audit, data-free shell, current frame-ancestors policy and assertion endpoints in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb`. Bind expiring site-local challenges to tile, generation, exact host origin/path. Recheck host, issuer, creator and feature on issuance and atomic single-use redemption before anonymous projection. Disable shared caching.
- [X] T038 [US4] Wire origin- and window-checked messaging and POST redemption into `assets/javascripts/dashboard-embed.js`. Render light/dark and Open in Discourse. Extend `assets/javascripts/discourse/components/dashboard-sharing.gjs` to toggle and copy the credential-free 600×400 iframe independently of share links.

## Phase 7 — US5 · Move a dashboard between sites (P3)

Preview and atomically replace a layout under destination authority.

**Independent check.** Export and import with one shared match and one approved missing definition. Cancel, confirm, then repeat with invalid parameters or withdrawn approval. Check identities, shares, actor and zero partial writes.

- [X] T039 [P] [US5] Cover admin approvals, export shape, preview and confirm contracts, stale revision, invalid graphs, concurrent imports and rollback in `spec/requests/dashboard_imports_spec.rb`.
- [X] T040 [P] [US5] Cover preview, tile-level errors, cancellation and confirmation in `test/javascripts/acceptance/dashboard-import-test.js`.
- [X] T041 [US5] Create indexed standing approvals in `db/migrate/20261225001000_create_data_explorer_import_approvals.rb` and `app/models/discourse_data_explorer/dashboard_import_approval.rb`. Implement the definitions in [data-model.md](data-model.md) for `Import approval.Destination group FK`, `Import approval.exact canonical definition payload and digest`, `Import approval.approving admin`, `Import approval.revocation time`.
- [X] T042 [US5] Implement destination-admin create/list/revoke endpoints and UI in `app/controllers/discourse_data_explorer/dashboard_import_approvals_controller.rb` and `admin/assets/javascripts/discourse/components/dashboard-import-approvals.gjs`. Bind exact SQL, name, description, declarations and allowed values to the destination group.
- [X] T043 [US5] Export the contracted version 1 attachment in `app/services/discourse_data_explorer/export_dashboard.rb`. Use file-local references for ordered layout, dimensions, tiles, values and definitions. Exclude results, recipients, approvals and public credentials.
- [X] T044 [US5] Implement side-effect-free validation and replacement preview in `app/services/discourse_data_explorer/preview_dashboard_import.rb`. Bound bytes before parsing, check version, refs, contiguous positions, dimensions, capacity, declarations and values. Resolve exact shared matches, reject ambiguity or missing authority, return tile errors, revision and digest.
- [X] T045 [US5] Implement confirmation in `app/services/discourse_data_explorer/confirm_dashboard_import.rb`. Verify identical preview identity/file and revalidate under destination and definition locks. Commit approved report creation, importer ownership, imported-dashboard tag, approved share, fresh tile IDs, layout and activity together. Cascade old tile grants and queue refresh only after commit.
- [X] T046 [US5] Expose group-scoped export, preview, confirm and admin approval routes in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_imports_controller.rb`. Integrate download, upload, ordered replacement preview, cancel and confirm controls into `assets/javascripts/discourse/components/dashboard-portability.gjs` and the group dashboard.

## Phase 8 — Polish and cross-cutting verification

- [X] T047 Instrument distinct weekly group dashboard viewers and comparable group/report manual runs in `lib/discourse_data_explorer/dashboard_metrics.rb`, wired to the authorized dashboard read and existing manual-run entry points. Exclude background execution and validate counts against matched weeks.
- [ ] T048 Execute repository-relative `specs/001-report-dashboards/quickstart.md`: run plugin RSpec/QUnit, disabled-mode regressions, cross-surface withdrawal matrix and 100 warmed 12-tile navigations. Record p95, payload, rows, environment, zero runs on open and overlapping-tick capacity. Run repository-relative `bin/lint --fix` on changed implementation files.
- [ ] T049 Use repository-relative `specs/001-report-dashboards/quickstart.md` to record four partner workflows with preauthorized definitions/hosts, zero post-withdrawal disclosures and matched baseline dates/denominators for the 50% manual-run and 80% admin-hour reductions. Capture beta and GA readiness against the plan dates.

## Dependencies and parallel execution

Setup → foundation → US1. US1 supplies tile identity, projection and refresh to US2, US3, US4 and US5. US4 integrates its toggle into the Sharing panel introduced by US3. US2 and US5 have no delivery or public-link dependency on one another. All five stories feed final verification.

Within each phase, complete prerequisite tasks in order. The following pairs or groups can run concurrently at the start of their phase, with separate files. Serialize edits to shared routes, locale files and dashboard controls when integrating stories.

- Foundation — T002 + T003.
- US1 — T006 + T007 + T008.
- US2 — T018 + T019.
- US3 — T028 + T029.
- US4 — T033 + T034.
- US5 — T039 + T040.

## Implementation strategy

Deliver phases 1–3 as the MVP. Verify the Support dashboard with an ordinary member before adding delivery channels. Validate US2 with independent recipient schedules, then US3 and US4 with signed-out audiences. Validate US5 on a separate destination site. Run the cross-story checks before enabling the feature for partners.

## Outstanding rollout evidence

T048 passed locally, including all automated suites, the withdrawal matrix, capacity checks and 100 warmed browser navigations. Verification on the beta-sized deployment remains open. T049 requires participating teams, matched manual-run data and admin-hour baselines. See the [validation record](quickstart.md#local-validation-record-2026-12-25) for measurements and missing evidence.
