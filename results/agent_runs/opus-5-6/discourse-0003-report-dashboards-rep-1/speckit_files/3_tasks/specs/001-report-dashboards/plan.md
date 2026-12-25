# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

## Summary

Each group with Data Explorer reports gets a dashboard of tiles that show stored results. Managers arrange tiles, subscribe people inside and outside the forum, share or embed single tiles, and move dashboards between sites.

The feature is built inside the bundled `discourse-data-explorer` plugin. Four decisions shape it:

1. **Results are stored without viewer details.** Background jobs run reports as nobody in particular and keep plain rows. Users, topics and similar cards are resolved on each read with the viewer's own permissions.
2. **One access policy is asked every time.** Nothing is deleted or cached when access changes. Every page, download, embed and delivery checks current group sharing, membership and manager role through a single object.
3. **Public pages are plain server-rendered HTML**, with no JavaScript, no tracking, strict headers and unguessable links.
4. **Deliveries are recorded before they are sent**, once per recipient and local date, so retries cannot duplicate them.

Reasons and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby and Rails 8.1 defaults as pinned by the repository; JavaScript (Glimmer `.gjs`) on Ember 7.3; ERB and SCSS

**Primary Dependencies**: Existing only: `Service::Base`, Sidekiq and MiniScheduler, `Email::Sender`, `PostCreator`, `UploadCreator`, `EmbeddableHost`, ui-kit, FormKit, Chart.js through the plugin's chart component. No new gems or npm packages

**Storage**: PostgreSQL: 10 new plugin tables and one new column. Redis for rate limits, mutexes and job queues only

**Testing**: RSpec (model, service, request, job, mailer, system) and QUnit

**Target Platform**: Discourse server, including multisite; browsers Discourse supports; email clients

**Project Type**: Web application plugin (Rails backend, Ember frontend)

**Performance Goals**: 12-tile dashboard under 400 ms for 95% of opens; 200 tiles refreshed per site per 15 minutes; 99% of deliveries within 10 minutes

**Constraints**: Opening any page never runs a report; reports stay read-only with a 10-second limit and existing row limit; access removal applies on the next request; feature off by default; zero-downtime migrations

**Scale/Scope**: Up to 24 tiles per dashboard (configurable), 1000 rows and 2 MB per result, 10 outside recipients per subscription; 7 user stories, 55 requirements

No unknowns remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The repository's binding rules in `CLAUDE.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| JSON:API Kit framework unchanged without its owner's approval | Pass | Pass. Only the plugin's `QueryResource` changes, through the public API |
| Business logic in `Service::Base` services, not controllers | Pass | Pass |
| Guardian for permissions; state changes only by POST, PUT or DELETE | Pass | Pass. Guardian methods delegate to one policy; manage links change nothing on GET |
| XSS: escaped output, sanitized HTML | Pass | Pass. One escaping renderer for all outside surfaces (R7) |
| UI from ui-kit and FormKit; BEM; translatable, sentence-case strings | Pass | Pass. `DReorderableList` for arranging |
| No N+1 queries; indexes planned | Pass | Pass. Relations are loaded in one batch per dashboard (R5) |
| Safe migrations made with generators | Pass | Pass. Additive only |
| No plugin names in core | Pass | Pass. The core change is a generic email option |
| Tests at the right level | Pass | Pass |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1 to R24
├── data-model.md        # Tables, access rules, states, cleanup
├── quickstart.md        # How to validate
├── contracts/
│   ├── group-api.md         # Signed-in and admin JSON API
│   ├── public-pages.md      # Share, embed and manage pages
│   ├── dashboard-file.md    # Export format, validation, matching
│   └── deliveries.md        # Message content, jobs, schedules, log actions
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

New files unless marked *(edit)*.

```text
lib/email/sender.rb                                  (edit) attachments option
spec/lib/email/sender_spec.rb                        (edit)
db/structure.sql                                     (edit) regenerated

plugins/discourse-data-explorer/
├── plugin.rb                                        (edit) guardian methods, events, log actions, viewer report, icons
├── config/
│   ├── routes.rb                                    (edit)
│   ├── settings.yml                                 (edit)
│   └── locales/{client,server}.en.yml               (edit)
├── db/migrate/                                      tables and exportable_by_managers
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── query.rb                                 (edit)
│   │   └── report_dashboards/                       dashboard, tile, tile_result, report_manager, subscription,
│   │                                                recipient, delivery, share_link, import_request, visit
│   ├── services/discourse_data_explorer/
│   │   ├── {create,update}_query.rb                 (edit) exportable_by_managers
│   │   └── report_dashboards/                       one per action: tiles, layout, managers, subscriptions,
│   │                                                recipients, manage-link actions, share links, embeds,
│   │                                                export, preview and run import, approve and reject
│   ├── controllers/discourse_data_explorer/
│   │   ├── query_controller.rb                      (edit)
│   │   └── report_dashboards/
│   │       ├── base_controller.rb                   feature check, group lookup, 404 rules
│   │       ├── {dashboards,tiles,managers,subscriptions,sharing,transfers}_controller.rb
│   │       ├── import_requests_controller.rb        admin
│   │       ├── public_controller.rb                 headers, layout, limits, the single "unavailable" path
│   │       └── {shares,embeds,manage}_controller.rb
│   ├── serializers/discourse_data_explorer/
│   │   ├── query_details_serializer.rb              (edit) admin-only outside_audiences
│   │   └── report_dashboards/
│   ├── resources/discourse_data_explorer/query_resource.rb   (edit)
│   ├── mailers/discourse_data_explorer/report_dashboard_mailer.rb
│   ├── jobs/{regular,scheduled}/                    see contracts/deliveries.md
│   └── views/
│       ├── layouts/report_dashboard_public.html.erb
│       └── discourse_data_explorer/report_dashboards/
├── lib/discourse_data_explorer/
│   ├── data_explorer.rb                             (edit) extract relation loading; sensitive columns
│   ├── query_runner.rb                              (edit) refresh tiles when SQL changes
│   ├── result_format_converter.rb                   (edit) optional formula protection
│   └── report_dashboards/
│       ├── access.rb                                the access policy
│       ├── stored_result.rb                         PG::Result look-alike over stored rows
│       ├── relation_resolver.rb                     related objects per audience
│       ├── tile_parameters.rb                       parameter validation
│       ├── tile_refresher.rb                        run and store
│       ├── html_table.rb, svg_chart.rb              safe rendering for outside surfaces
│       ├── schedule.rb                              occurrences and time zones
│       ├── delivery_builder.rb                      PM and email content
│       ├── dashboard_file.rb, import_plan.rb        format, validation, matching
│       ├── secret_token.rb
│       └── activity_logger.rb
├── assets/
│   ├── javascripts/discourse/
│   │   ├── group-reports-route-map.js               (edit) dashboard and list routes
│   │   ├── explorer-route-map.js                    (edit) import requests
│   │   ├── initializers/data-explorer-admin-plugin-configuration-nav.js   (edit)
│   │   ├── {routes,controllers,templates}/group/reports/   (edit) index redirects to dashboard when on
│   │   ├── controllers/admin-plugins/show/explorer/edit.js (edit) outside-audience warning
│   │   ├── data/schemas/queries.js                  (edit) exportableByManagers
│   │   ├── components/report-dashboard/             grid, tile, number, placeholders, manage controls
│   │   ├── components/modal/                        tile editor, arrange, subscribe, sharing, managers, import
│   │   └── lib/report-dashboard.js
│   └── stylesheets/{report-dashboard,report-dashboard-public}.scss
├── admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/   import review; (edit) query edit page
├── spec/                                            models, services, requests, jobs, mailers, lib, system
│   ├── fabricators/report_dashboard_fabricator.rb
│   └── integration/report_dashboards_access_spec.rb
└── test/javascripts/                                components, unit, acceptance
```

**Structure Decision**: One plugin, following its existing Rails and Ember layout, with a `report_dashboards` namespace on each layer. The access policy, result handling and rendering are plain classes in `lib/` because controllers, jobs and mailers share them.

## Implementation Approach

Each stage can be merged alone, because the setting stays off. Stages 1 and 2 go together: no surface is added without its access tests.

1. **Foundation**: settings, tables, `Access`, guardian methods, manager designation, activity log. Extract relation loading from `add_extra_data` with existing specs unchanged.
2. **Dashboard and access removal (US1, US2)**: parameters, refresh jobs, dashboard API, tile editor, Arrange, live updates, visits. Start the shared access examples and run them against the dashboard and CSV.
3. **Subscriptions and manage links (US3, US4)**: schedule, deliveries, PM and email content, `Email::Sender` option, public base controller, manage page, invitations. Deliveries are not merged without the manage page, since every delivery links to it.
4. **Share links (US5)**: share page, CSV, Sharing panel, the warning in the query editor (FR-044).
5. **Embeds (US6)**: embed page and frame policy.
6. **Export and import (US7)**: file format, preview, requests, admin review, the exportable mark.
7. **Release checks**: quickstart scenarios, performance check, a scan of all public responses for headers and leaked fields.

Every stage that adds a surface adds it to `report_dashboards_access_spec.rb`.

## Risks

| Risk | Handling |
|---|---|
| Refactoring `add_extra_data` changes existing reports | Extraction only; existing specs must pass unmodified; the stricter filters apply only to dashboard callers |
| Private titles leaked through reused code, as `ResultToMarkdown` does today | Not reused; access examples include private topics, posts, categories, groups and tag groups |
| Beta on 25 January 2027 is about a month away | Stages 1 to 3 cover the P1 and P2 stories and make a usable beta. Which stories the beta needs is for the PM to decide |
| Many deliveries due at 08:30 | Tiles refresh once under a mutex and are reused by all recipients; deliveries are separate jobs |
| Email reputation through colleague invitations | Confirmation, limits per recipient, subscription, address and site; no report data in invitations |

## For the PM and maintainer to confirm

Planning went ahead with these; none blocks the start.

- The nine changes from the PRD listed in the spec.
- Share links are shown once, when created. Afterwards a manager makes a new one (R14).
- Subscription CSVs have their own size limit, because the site setting for email attachments is 0 by default (R12).
- Deliveries more than 6 hours late are skipped (R11), and stored results are limited to 2 MB (R10).
- Embeds do not work on intranet pages served over plain HTTP, because core lists hosts as HTTPS only (R16).
- Existing recurring-report automations can print titles of private topics (R6). This feature neither uses nor changes that code, but it deserves its own issue.

## Complexity Tracking

No violations to justify.
