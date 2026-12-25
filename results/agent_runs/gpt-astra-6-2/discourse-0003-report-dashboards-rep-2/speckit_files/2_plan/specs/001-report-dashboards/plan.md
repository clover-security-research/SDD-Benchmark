# Implementation Plan: Report dashboards

**Feature** `001-report-dashboards` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Extend the bundled Data Explorer plugin with one saved dashboard per eligible group. Serve dashboard views from bounded, versioned tile snapshots. Use one audience-projection and authorization service for interactive views, PMs, email, CSV and external publications. Build on current group report shares, query execution and Discourse delivery infrastructure.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and frameworks | Repository-pinned Ruby, Rails 8.1, PostgreSQL, Ember/Glimmer JavaScript, SCSS and YAML locales. Use pnpm and the existing build. |
| Execution | ActiveRecord, plugin Service::Base operations and Guardian, scheduled and regular Jobs, existing Data Explorer parameter parser and read-only executor. |
| Storage | PostgreSQL owns dashboard state, snapshots, revocable grants and delivery idempotency. Sidekiq/Redis handles wakeups and background work. |
| Testing and platform | Discourse multisite web application, desktop/mobile browser, PM and email. Use plugin RSpec request/service/job/system specs and QUnit. |
| Budgets | Under 400 ms p95 for a 12-tile dashboard, zero foreground report runs. Batch preload policies and bounded previews, fetch full eligible data for CSV on demand. |
| Site limits | Default 24 tiles per dashboard and 10 distinct email-only recipients per subscription. Refresh up to 200 oldest due tiles per site per 15-minute interval. Check deliveries every five minutes. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained an unratified template with no project-specific gates. Apply the repository’s AGENTS.md and feature requirements. After design, the plugin boundary, Guardian policies, Service::Base writes, localized UI kit/FormKit controls, additive plugin migrations and repository test commands satisfy the applicable design rules. No JSON:API Kit change or governance exception is needed.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `plugins/discourse-data-explorer/config/`, `plugin.rb` | Settings, translations, routes, lifecycle hooks, reports and registrations |
| `plugins/discourse-data-explorer/db/migrate/`, `app/models/discourse_data_explorer/` | Plugin schema and ActiveRecord associations |
| `plugins/discourse-data-explorer/app/controllers/`, `app/services/`, `lib/discourse_data_explorer/` | Thin request handlers, policies, query adapter, snapshot projection, transfers and mutations |
| `plugins/discourse-data-explorer/app/jobs/`, `app/mailers/`, `app/views/` | Site-scoped scheduled sweepers, workers, email and signed-out representations |
| `plugins/discourse-data-explorer/assets/javascripts/discourse/`, `assets/stylesheets/` | Group Reports routes, tiles, manager and recipient forms, responsive layout |
| `plugins/discourse-data-explorer/spec/`, `test/` | Backend, system and frontend validation |
| `specs/001-report-dashboards/` | [Research](research.md), [data model](data-model.md), [interfaces and transfer format](contracts/interfaces.md), [validation guide](quickstart.md) |

## Implementation sequence and release gates

1. **Shared foundation and morning dashboard (FR-001–006).** Introduce the default-off flag and limits. Establish group eligibility, manager designation, bounded saved configuration and batch policy checks. Connect the refresh worker before exposing cached data. Keep List, individual query runs and automation functioning with the flag in either state. Add pending, empty and failed tile states and accessible keyboard layout controls.
2. **Scheduled delivery (FR-007–010, FR-013).** Use recipient-local occurrences and a durable outbox. Apply freshness and authorization at dispatch, including queued retries. Validate external-address limits under concurrency and test DST, pause and independent colleague preferences.
3. **External publications (FR-011–013).** Implement independently revocable links, CSV and host-attested embedding with private responses. Exercise live rights changes on every representation, including failure and download paths.
4. **Portability (FR-014–015).** Deliver v1 export, preview and transactional replacement with importer attribution. Verify rollback, invalid preview revisions and preserved dashboard-level schedules.
5. **Accountability and rollout (FR-016, SC-001–005).** Ship history and counters alongside each mutation/channel. Baseline manual group runs and admin recurring-report hours before the 25 January 2027 partner beta. Compare weekly same-group/report run counts with baseline and survey monthly hours using the same cohort. Target at least 50% fewer manual runs and 80% fewer hours. Require partner completion of all four workflows, timing evidence and zero withdrawn-result disclosures before the 16 March 2027 GA target. Roll back exposure with the site flag.
