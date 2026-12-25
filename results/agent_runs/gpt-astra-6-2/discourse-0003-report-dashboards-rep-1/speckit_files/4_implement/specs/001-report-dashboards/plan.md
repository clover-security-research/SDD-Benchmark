# Implementation Plan: Report Dashboards

**Feature** `001-report-dashboards` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Build one shared dashboard per eligible group inside the bundled Data Explorer plugin. Save tile definitions separately from background query results so that a morning visit can render twelve tiles without running SQL reports. Every channel resolves current authority and projects the same snapshot for its audience.

## Technical Context

| Area | Design |
| --- | --- |
| Runtime | Repository Ruby and Rails 8.1, ActiveRecord/PostgreSQL, Sidekiq 7 scheduled and regular jobs, Ember 7.3 JavaScript/Glimmer, SCSS, pnpm. Existing Discourse web and worker processes handle each tenant in its site context. |
| Integration | Plugin Rails routes, Guardian extensions, Service::Base mutations, Data Explorer parameter casting and read-only runner, GroupHistory, PostCreator, Action Mailer and Email::Sender, EmbeddableHost. Use ordinary plugin controllers and serializers. |
| Capacity | Default 24 tiles per dashboard and 10 unique external addresses per subscription. Batched reads, metadata separate from result bodies, bounded previews and lazy full-result downloads. Target a 12-tile load below 400 ms p95. |
| Testing | Plugin RSpec model, request, service, job and system specs, Ember QUnit acceptance and rendering tests, query-count instrumentation and timed browser loads. |

## Constitution Check

Before research, the repository constitution contained only unratified template placeholders and imposed no substantive gates. The repository guide applies. After design, the plugin boundary, server-side Guardian checks, FormKit and UI-kit controls, localized strings, tenant-scoped jobs and plugin-owned tables satisfy the applicable project conventions. No JSON:API Kit changes or constitution exceptions are required.

## Project Structure

The specification and [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md) live in `specs/001-report-dashboards/`.

All application changes belong under `plugins/discourse-data-explorer/`:

| Location | Responsibility |
| --- | --- |
| `plugin.rb`, `config/settings.yml`, `config/routes.rb`, `config/locales/` | Registration, settings, plugin-owned endpoints and translations |
| `db/migrate/`, `app/models/discourse_data_explorer/` | Tables, uniqueness, scope and lifecycle |
| `app/services/discourse_data_explorer/`, `lib/discourse_data_explorer/` | Authorization, refresh/projection, publication, scheduling and transfer |
| `app/controllers/discourse_data_explorer/`, `app/serializers/discourse_data_explorer/`, `app/jobs/{scheduled,regular}/` | Read and mutation boundaries, workers and serialization |
| `assets/javascripts/discourse/`, `assets/stylesheets/` | Reports routes, components, management forms, accessible responsive layout |
| `spec/`, `test/javascripts/` | Backend, browser and frontend verification |

## Implementation sequence

1. Introduce plugin tables, settings and Guardian predicates. Gate all new entry points on both plugin enablement and the default-off dashboard switch. Keep group list, manual runs and recurring automations independently routable. Add dashboard/list navigation and member-visible lightweight previews. Use FormKit for edits and keyboard-operable ordering and sizing.
2. Implement tile mutations and durable invalidation first. Use optimistic dashboard revisions for competing layout edits. Enforce permissions and limits in the transaction. Run the refresh dispatcher every 15 minutes across eligible tiles per site, pending first then oldest successful result, using last-attempt ordering/backoff to avoid starvation. Claim up to 200 atomically, stagger within the interval and leave overflow for subsequent cycles. Coalesce manual and delivery refresh requests per tile revision. Recheck eligibility at execution and conditional publication.
3. Add recipient preferences, the five-minute due scan, freshness barrier, PM/email delivery and recipient-scoped management. Add links and embeds using the same eligibility and rendering paths. Emit actor and group history events alongside successful mutations.
4. Add export, destination admin approval and preview/confirm replacement. Finish revocation, regression, capacity and partner acceptance trials before beta (25 January 2027). Track the four-week adoption and effort outcomes toward general availability (16 March 2027).

## Observability and acceptance

Record distinct member views by site/group/user/week and tile impressions by report, separately from successful manual group runs, refresh executions, failures and backlog age. Measure browser dashboard navigation to populated render and server latency separately. Compare like reports/groups in equal four-week windows and use an admin time diary for recurring-request hours. Follow the [quickstart](quickstart.md) for release thresholds and authorization trials.

Configure `data_explorer_dashboards_enabled` (false), `data_explorer_dashboard_max_tiles` (24) and `data_explorer_subscription_max_external_recipients` (10) in the plugin settings. Instrument the existing group manual-run action ahead of partner adoption to obtain a group-specific baseline. Existing QueryStat totals lack group and execution source.
