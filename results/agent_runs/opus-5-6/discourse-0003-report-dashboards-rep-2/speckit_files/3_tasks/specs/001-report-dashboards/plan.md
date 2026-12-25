# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

## Summary

Each group gets one dashboard of Data Explorer reports. Members read stored results. Managers can also send them on a schedule, share a tile by link, embed it, and move a dashboard between sites.

The work is in the bundled Data Explorer plugin, behind `data_explorer_dashboards_enabled`. Four design choices carry most of the weight:

1. **Access is checked live, in one place** (`GroupDashboards::Access`), on every read, download and send. Withdrawal then works everywhere without tracking down each copy ([R2](./research.md#r2-one-place-decides-who-can-see-what)).
2. **Stored results contain raw values only.** Cards are looked up for each viewer ([R4](./research.md#r4-stored-results), [R5](./research.md#r5-cards-depend-on-the-viewer)).
3. **Public pages are plain server-rendered HTML with no JavaScript**, their own strict headers, and one identical failure response ([R11](./research.md#r11-public-pages)).
4. **SQL from an imported file sits in a separate table** that no query code can run ([R14](./research.md#r14-import-and-approval)).

## Technical Context

**Language/Version**: Ruby on Rails 8.1 (repository-pinned Ruby); JavaScript (`.js`/`.gjs`) on Ember/Glimmer; Node 22.22+ or 24.13+

**Primary Dependencies**: Existing only: `Service::Base`, Sidekiq with mini_scheduler, MessageBus, FormKit, ui-kit, Chart.js through `load-chart-js`. No new gems or npm packages.

**Storage**: PostgreSQL, 12 new tables ([data-model.md](./data-model.md)). Redis only for locks, rate limits and MessageBus.

**Testing**: RSpec (service, request, job, model and system specs); QUnit

**Target Platform**: Discourse server, including multisite and subfolder installs; browsers and email clients Discourse supports

**Project Type**: Web application: a plugin with Rails backend and Ember frontend

**Performance Goals**: 12-tile dashboard loaded in under 0.4 s for 95% of visits (server under 250 ms); 95% of tiles under 30 minutes old; 95% of deliveries within 10 minutes

**Constraints**: Viewing never runs a report. Reports stay read-only with a 10 s timeout and the existing row limit. At most 200 scheduled refreshes per site per 15 minutes. Deliveries at most once.

**Scale/Scope**: 24 tiles per dashboard and 10 outside addresses per subscription by default; 8 user stories, 66 functional requirements

No NEEDS CLARIFICATION items remain. Items to agree with others are listed in [research.md](./research.md#needs-confirmation).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the blank template, so it sets no rules. The gates below come from the repository's `CLAUDE.md` instead.

| Gate | Before research | After design |
|---|---|---|
| JSON:API Kit not changed without its owner | Pass | Pass: plain controllers, `QueryResource` untouched (R16) |
| Business logic in services; authorization in Guardian | Pass | Pass: Guardian methods call `Access` |
| UI from ui-kit, forms with FormKit, BEM, translatable sentence-case text | Pass | Pass (R17) |
| Safe migrations, no foreign keys | Pass | Pass: new tables only, `structure.sql` regenerated |
| No N+1 queries, suitable indexes | Pass | Pass: relations loaded once for all tiles |
| XSS, CSRF and authorization rules | Pass | Pass: escaped output, no scripts on public pages. The manage form uses its secret instead of a CSRF token (R11) |
| Core never names plugin features | Pass | Pass: both core changes are generic |
| 204, 201 and 200 used as documented | Pass | Pass |
| Model types follow serializers | Pass | Pass: neither changed model is typed for these fields |

**Result**: no violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── forum-api.md
│   ├── public-pages.md
│   ├── deliveries.md
│   └── dashboard-file.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                                    # settings, Guardian methods, events, log actions
├── config/{routes.rb,settings.yml}
├── config/locales/{client,server}.en.yml
├── db/migrate/                                  # one migration per table group
├── app/
│   ├── controllers/discourse_data_explorer/
│   │   ├── group_dashboards/                    # dashboard, tiles, managers, sharing,
│   │   │                                        #   subscriptions, transfers
│   │   ├── admin/pending_queries_controller.rb
│   │   └── public_reports/                      # base, tiles, embeds, deliveries
│   ├── models/discourse_data_explorer/          # the 12 models
│   ├── serializers/discourse_data_explorer/group_dashboards/
│   ├── services/discourse_data_explorer/group_dashboards/
│   ├── jobs/{regular,scheduled}/data_explorer/  # refresh, deliveries, reconcile, clean-up
│   ├── mailers/discourse_data_explorer/delivery_mailer.rb
│   └── views/{layouts,discourse_data_explorer/public_reports}/
├── lib/discourse_data_explorer/
│   ├── data_explorer.rb                         # split add_extra_data; sensitive columns
│   ├── queries.rb                               # append the weekly viewers report
│   └── group_dashboards/
│       ├── access.rb                            # every access decision
│       ├── tile_refresher.rb, stored_result.rb, relation_loader.rb
│       ├── visualization.rb, chart_svg.rb, result_table.rb, tile_csv.rb
│       ├── delivery_schedule.rb, delivery_builder.rb, recipient_reconciler.rb
│       └── dashboard_file.rb, secret_token.rb
├── assets/
│   ├── javascripts/discourse/
│   │   ├── components/group-dashboard/          # grid, tile, tile editor, sharing,
│   │   │                                        #   subscriptions, managers, import, export
│   │   ├── routes/group/reports/{index,dashboard,list}.js
│   │   ├── templates/group/reports/{dashboard,list}.gjs
│   │   └── group-reports-route-map.js
│   └── stylesheets/{group-dashboard,public-report}.scss
├── admin/assets/javascripts/admin/              # pending reports page; notice on query edit
├── spec/ and test/javascripts/                  # mirror the structure above

# Core
app/models/group_history.rb                      # include registered actions
lib/discourse_plugin_registry.rb, lib/plugin/instance.rb
config/nginx.sample.conf                         # redact token= values
db/structure.sql                                 # regenerated
```

**Structure Decision**: Extend the existing plugin and keep the new code in `GroupDashboards` namespaces, next to but separate from the admin-dashboard code. Public pages have their own base controller, so the rules in [public-pages.md](./contracts/public-pages.md) are applied once.

## Design by Area

### Access

`Access` takes a set of tiles, loads their reports and group shares in one query, and answers for a member, an outside viewer or a delivery recipient. Controllers, serializers, the mailer and jobs may not check report access any other way.

Every public or scheduled path also checks the feature setting at the time it runs, including jobs already queued.

### Reading a dashboard

Load dashboard, tiles, results and access; drop everything but id, size and state for tiles the viewer cannot open; collect the related ids of the remaining rows; load relations once with the viewer's guardian. Removing hidden tiles *before* collecting ids matters: otherwise relations could reveal what a hidden tile contains.

### Refreshing

`TileRefresher` is the only code that runs a tile's report. The scheduled job, **Refresh now**, the first refresh after saving, and deliveries all use it. It checks access, takes the tile's lock, skips if already fresh, runs, and saves only if `config_revision` is unchanged.

### Outside access

Share links, embeds and email recipients each record a responsible person, and `Access` checks that person live. The dashboard shows managers what has stopped. Replacing a link or embed always creates a new secret; taking over email recipients requires sending back the list that was reviewed.

### Deliveries

The every-minute job claims due recipients, one job per subscription refreshes stale tiles, then one job per recipient builds and sends. The builder is shared by PM and email. See [R8](./research.md#r8-schedules-and-sending-once) for failure handling.

### Import

Parse and validate the whole file, match reports, then replace tiles in one transaction under the dashboard lock. Files are never stored, only the definitions waiting for approval.

## Delivery Order

Each step can be tested alone and stays behind the setting.

| Step | Content | Stories |
|---|---|---|
| 1 | Settings, core registry, tables for dashboards, tiles, results and managers; `Access`; refactored relation loading; `TileRefresher` | base |
| 2 | Dashboard page, tile editor, managers, refresh jobs, activity log | US1 |
| 3 | Withdrawal test matrix for the dashboard. **Each later step adds its channel to the matrix.** | US2 |
| 4 | Subscriptions, PMs, manage page and the public page base | US3 |
| 5 | Team subscriptions, email recipients, colleagues, reconcile and take over | US4, US2 |
| 6 | Share links; notice to admins editing a report | US5, US2 |
| 7 | Embeds | US6, US2 |
| 8 | Export, import and admin review | US7 |
| 9 | Borrowed-report picker, messages and take over | US8 |
| 10 | Visit report, clean-up jobs, performance and security checks | all |

US2 is P1 and is spread across steps 3 to 7, because it can only be proved for channels that exist. Rules for borrowed tiles are in `Access` from step 1; step 9 adds only the interface.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-012 | `Access`; [forum-api](./contracts/forum-api.md); R2, R3, R5, R17 |
| FR-013 to FR-018 | `TileRefresher`, scheduled job; R4, R7 |
| FR-019 to FR-024 | `Access`, `RecipientReconciler`; R2, R3, R9 |
| FR-025 to FR-033 | subscription services, [deliveries](./contracts/deliveries.md); R8 |
| FR-034 to FR-040 | manage page in [public-pages](./contracts/public-pages.md); R10 |
| FR-041 to FR-046 | sharing services, share page; R10 |
| FR-047 to FR-052 | embed page; R11 |
| FR-053 to FR-055 | public page base, table, CSV and chart output; R6, R11, R19 |
| FR-056 to FR-064 | [dashboard-file](./contracts/dashboard-file.md), import services, admin review; R14 |
| FR-065, FR-066 | activity log actions, secrets kept out of logs; R12, R13 |

SC-001 to SC-011 are checked through [quickstart.md](./quickstart.md), except SC-002 to SC-004, SC-010 and the adoption part of SC-011, which need the beta sites.

## Risks

| Risk | Response |
|---|---|
| A new channel or shortcut skips `Access` | withdrawal matrix covers every channel; review rule above |
| Secrets in proxy logs outside our sample configuration | document the redaction rule for self-hosted sites |
| Manage links are inside stored PMs, so webhooks that send PM content include them | document; the exposure is one delivery's settings, and adding colleagues where allowed |
| Large intranets reach site-wide per-IP limits | document; embeds have no extra per-IP limit beyond R19 |
| Splitting `add_extra_data` changes existing reports | keep its signature and current specs; make the split before other work |
| A crash loses an email | accepted, required by "at most once"; visible as `unconfirmed` |

## Complexity Tracking

No gate violations, so nothing needs justifying.
