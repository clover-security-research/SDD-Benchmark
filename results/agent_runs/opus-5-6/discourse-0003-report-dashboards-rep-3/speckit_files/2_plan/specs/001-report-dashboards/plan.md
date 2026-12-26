# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

## Summary

Each group with Data Explorer reports gets a dashboard of tiles that shows stored results. Report managers arrange it, subscribe people, share or embed single tiles, and move the dashboard between sites.

Technical approach, all in the bundled Data Explorer plugin:

- **Stored results.** Background jobs run the queries and keep the raw rows in PostgreSQL. Viewing never runs a query. Topic titles, users and other related objects are looked up at view time with the viewer's own access.
- **One access object.** The dashboard, deliveries, links and embeds all ask `Dashboards::Access`. Links, embeds and recipients are tied to the id of the exact sharing or membership row that justified them, so access that is removed and later restored cannot revive them.
- **Credentials that a report cannot read.** Data Explorer can query every table, so the database holds only digests and nonces, never usable links.
- **Script-free public pages.** Pages for outsiders are plain server-rendered HTML with a strict content policy.

Research: [research.md](research.md). Data: [data-model.md](data-model.md). Interfaces: [contracts/](contracts/). Validation: [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Ruby and Rails at the repository's versions; JavaScript (Ember/Glimmer `.gjs`) for the interface; ERB for public pages

**Primary Dependencies**: Existing only. `Service::Base`, Sidekiq and Mini Scheduler, `RateLimiter`, `DistributedMutex`, `Email::Sender`, FormKit, ui-kit (`DReorderableList`, `DModal`, `DTabs`), the plugin's Chart.js component. No new gems or npm packages

**Storage**: PostgreSQL: ten new plugin tables and one new column. Redis only for rate limits, locks and queues

**Testing**: RSpec (service, model, job, request, system) and QUnit

**Target Platform**: Discourse server, including multisite and subfolder installs, and sites with `login_required`

**Project Type**: Web application; a bundled plugin with four small core changes

**Performance Goals**: 95% of 12-tile dashboards load in under 400 ms (SC-001); up to 200 background refreshes per 15 minutes per site; 99% of deliveries within 10 minutes (SC-006)

**Constraints**: Visits never run a report. Withdrawal applies from the next request or send. No usable credential in logs, tables or job arguments. Zero-downtime migrations

**Scale/Scope**: By default up to 24 tiles per dashboard, 1,000 rows per result and 10 outside addresses per subscription. One group screen with modals, one admin screen, four public pages

Nothing is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below come from the repository's `CLAUDE.md`, which is binding for this work.

| Gate | Before research | After design |
|---|---|---|
| JSON:API Kit is not changed without its owner's approval | Pass | Pass: not used or changed |
| Business logic in `Service::Base` services, thin controllers, rate limits in controllers | Pass | Pass: one service per state change |
| Authorization through Guardian, `user.guardian` shorthand | Pass | Pass: `Access` is reached through guardian methods |
| State changes by POST, PUT or DELETE with CSRF protection | Pass | Pass, with one justified exception (see Complexity Tracking) |
| No XSS: no unescaped output, no `trustHTML` on result text | Pass | Pass: existing `html` and `url` cells are not reused in tiles |
| ui-kit, FormKit, BEM, translatable sentence-case strings | Pass | Pass |
| Migrations from generators, reversible, no application code, no seeded rows | Pass | Pass: additive only |
| No N+1 queries, batches for large sets | Pass | Pass: grants, results and relations are loaded once per dashboard |
| Core code and comments do not name plugin features | Pass | Pass: the core additions are generic |
| No weakened TLS, no unvalidated outbound requests | Pass | Pass: no outbound HTTP |

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── group-dashboard-api.md
│   ├── public-pages.md
│   ├── dashboard-file.md
│   └── deliveries-and-events.md
├── checklists/requirements.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                                  # guardian methods, handlers, log actions
├── config/{routes.rb,settings.yml}            # new routes go before /reports/:id
├── config/locales/{client,server}.en.yml
├── db/migrate/                                # generated, additive
├── app/
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards/                        # JSON, signed in: base, dashboards, tiles,
│   │   │                                      # sharing, subscriptions, managers, transfers
│   │   ├── public_dashboards/                 # HTML: base, shared_tiles, embeds, deliveries
│   │   └── report_requests_controller.rb      # admin
│   ├── models/discourse_data_explorer/        # dashboard, dashboard_tile, tile_result,
│   │                                          # tile_share_link, dashboard_subscription,
│   │                                          # subscription_recipient, dashboard_delivery,
│   │                                          # report_manager, report_request, dashboard_view
│   ├── services/discourse_data_explorer/dashboards/   # one class per change
│   ├── serializers/discourse_data_explorer/dashboards/
│   ├── jobs/{regular,scheduled}/
│   ├── mailers/discourse_data_explorer/dashboard_delivery_mailer.rb
│   └── views/discourse_data_explorer/public_dashboards/
├── lib/discourse_data_explorer/
│   ├── dashboards/
│   │   ├── access.rb                          # who may see, manage, receive
│   │   ├── end_access.rb                      # the durable side of withdrawal
│   │   ├── link_token.rb                      # create, derive, digest, look up
│   │   ├── definition_digest.rb  param_values.rb  stored_result.rb
│   │   ├── viewer_relations.rb  tile_refresher.rb  schedule.rb
│   │   ├── delivery_content.rb  result_table.rb  safe_csv.rb  chart_svg.rb
│   │   └── file_format.rb
│   └── queries.rb                             # default query for SC-010
├── assets/
│   ├── javascripts/discourse/
│   │   ├── group-reports-route-map.js         # dashboard and list before /:query_id
│   │   ├── routes/group/reports/{index,dashboard,list}.js
│   │   ├── templates/group/reports/{dashboard,list}.gjs
│   │   ├── components/report-dashboard/       # grid, tile, tile form, sharing panel,
│   │   │                                      # subscription form, managers, import, arrange
│   │   └── lib/report-dashboard.js
│   └── stylesheets/{report-dashboard,report-dashboard-public}.scss
├── admin/assets/javascripts/admin/            # report requests page, counts on the query page
├── spec/{lib,models,services,jobs,requests,system}/
└── test/javascripts/

# Core
lib/group_owner_manager.rb                     # event on owner removal
app/models/group_history.rb                    # accepts registered actions
lib/plugin/instance.rb                         # register_group_history_action
lib/email/sender.rb                            # attachments: argument
config/nginx.sample.conf                       # redact token= in the access log
```

Existing plugin files that also change:

- `query.rb`: a callback when `hidden` changes, which covers `DestroyQuery` and `QueryDestroyer`.
- `RemoveQueryGroups`, `ReplaceQueryGroups`, `UpdateQuery` and `QueryUpdater`: call `EndAccess` after commit.
- `QueryDetailsSerializer`: `definition_exportable` for admins only, with the matching front-end type and schema.

**Structure Decision**: Extend the bundled plugin in its existing layout. Logic without side effects goes in `lib/…/dashboards`, state changes in `app/services/…/dashboards`. Signed-in JSON and public HTML have separate base controllers, so the exemption from sign-in cannot spread to the signed-in endpoints.

## Design Rules

These apply to every task. Each protects a requirement that an ordinary implementation could easily miss.

1. **Ask `Access`.** No controller, job, serializer or mailer checks membership, sharing or manager status itself. A missing or unknown fact means "no".
2. **Check late.** Deliveries check access again after any refresh, right before sending.
3. **Store row ids, not only user and group ids.** Bindings are set in the same transaction as the record, with the query row locked for share.
4. **Do not gate the withdrawal handlers** on the plugin being enabled. Everything else is gated.
5. **Render with the recipient's or viewer's access**, never the creator's or the runner's. Public pages and email to outside addresses use an anonymous guardian, even if the browser is signed in.
6. **Never name a tile where someone without access could read it**: activity log, manager notices, import preview, placeholder.
7. **Never put a token in** a path, post, log line, job argument, export, exception message or table.
8. **Never pass result text to** `trustHTML`, `raw`, Markdown or an unguarded CSV.
9. **`GET` changes nothing** except view counters.
10. **Look up child records through the group in the URL.**

## Delivery Phases

Each phase can be released behind the setting. Withdrawal (User Story 2) is built first and extended with each channel.

| Phase | Content | Stories |
|---|---|---|
| 0. Foundation | Settings, migrations, `Access`, `EndAccess`, `LinkToken`, handlers, reconcile job, core changes, log actions, public base controller and layout | US2 |
| 1. Dashboard | Tiles, managers, refresh, viewer relations, share requests with the admin page, tabs, arranging | US1, US2 |
| 2. Subscriptions | Schedule, deliveries, personal messages, CSV, manage page | US3, US2 |
| 3. Outside recipients | Email, limits, colleagues, confirmation, pause and confirm | US4, US2 |
| 4. Share links | SVG charts, share page, Sharing panel, admin counts | US5, US2 |
| 5. Embeds | Host rules, snippet, schemes, reset | US6, US2 |
| 6. Export and import | File format, preview, imported requests, exportable flag | US7 |
| 7. Release | Full matrices, accessibility, load test, documentation, usage query | all |

Phase 3 needs phase 2, and phase 5 reuses the tile rendering and Sharing panel from phase 4. Phases 2, 4 and 6 depend only on phases 0 and 1 and can run in parallel.

The beta on 25 January 2027 is one month after the date of this plan. If time is short, phases 5 and 6 (both P3) are the ones to move to the period before general availability.

## Testing Strategy

- **Withdrawal matrix (SC-007).** One shared example group covers every channel: dashboard, dashboard CSV, personal message, email, share page, share CSV and embed. It runs against every cause:
  - report removed, by each of the four code paths, or deleted
  - member leaves, or is dropped from an automatic group by SQL
  - owner demoted, manager unmarked, admin demoted
  - tile removed

  Each case checks that no data is returned at once, and that nothing revives when access is restored. It is repeated with access withdrawn while the plugin is disabled, and with the handlers stubbed out to prove that the live check holds alone.
- **Viewer matrix (SC-008).** Each related object type against member, manager, admin, outside viewer and email recipient; also with `login_required` on, and with an admin opening the share page.
- **Credentials.** After exercising every flow, search the database's text columns, job arguments, Rails logs and Logster for the tokens used.
- **Hostile results.** HTML, Markdown, mentions, BBCode, `javascript:` addresses and formulas through every output.
- **Concurrency.** Tenth address, layout save, scheduler running twice, crash between `sending` and `sent`, a request approved twice.
- **Schedule.** Table-driven tests for both daylight-saving changes, month ends, weekday rules, timezone changes on delivery day, and outages.
- **Front end.** QUnit for tile states, forms and escaping; system specs for each user story's main path and for arranging by keyboard.

## Decisions for Product Review

The spec's own list of differences from the PRD still needs sign-off. Planning added these:

1. **Import replaces the group's tiles** rather than adding to them (R18).
2. **A share link's address is shown once.** Managers who lose it create another (R9).
3. **In a personal message, the manage link asks for sign-in.** The copy in the notification email's HTML does not. Otherwise any report could read the links (R11).
4. **Tables show the first 100 rows** on dashboards and public pages; the CSV has all stored rows (R19).
5. **`html$` columns appear as text in tiles**, although report pages render them (R15).
6. **Email CSVs ignore `email_total_attachment_size_limit_kb`**, whose default of 0 would block them on most sites. A fixed 10 MB cap applies (R15).
7. **The activity log identifies tiles by number, not title**, because owners can read it without having access to every report (R3).
8. **Arranging sets order and size**, not free positions (R19).
9. **A dashboard subscription follows the dashboard.** If a report is shared with the group again, outside recipients of the whole dashboard get that tile again (FR-025). Links, embeds and subscriptions to the tile itself stay ended.

## Risks

| Risk | Response |
|---|---|
| Self-hosted sites with their own nginx file still log tokens | The setting description and release notes give the rule to copy. Other proxies are outside our control |
| Owner or admin status removed and restored between checks by code that emits no signal | The new core event covers the owner path found in research, and a model callback covers admins; the 10-minute sweep covers the rest. Losing the status always takes effect at once |
| Many deliveries at the same hour | Tiles are refreshed ahead and shared, deliveries are independent jobs, and the schedule-to-send time is recorded |
| Large results slow the dashboard | Row limits in the response, results in their own table, load test in phase 7 |
| `GroupHistory` numbers clash with another plugin | Registration raises on duplicates |
| The server's secret key changes | Links already sent work until the next delivery replaces them. Embedded pages keep working, but showing the snippet again needs a reset. Documented for operators (R9) |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Public `POST` endpoints skip the CSRF token | Recipients have no session, and pages set no cookies | The unguessable token in the body already proves intent; a CSRF token would need a session cookie |
| Four core changes for a plugin feature | Owner removal has no signal, the log's action list is closed, the sender cannot attach files, nginx logs full addresses | Patching core from the plugin is fragile, and a plugin cannot change nginx's configuration |
| Server-side SVG charts beside Chart.js | Public pages run no scripts | Chart.js would need scripts on pages that hold a credential in their address |
| Ten new tables | Results, links, recipients and deliveries have different lifetimes and unique indexes | Plugin store or JSON columns cannot enforce at-most-once delivery or unique active recipients |
