# Implementation Plan: Report Dashboards

**Branch**: 001-report-dashboards | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from /specs/001-report-dashboards/spec.md

## Summary

Add group dashboards to the existing discourse-data-explorer plugin. Persist ordered report tiles and validated parameters, store each tile's latest successful result for fast reads, and use current Data Explorer group grants for authorization. Scheduled jobs refresh snapshots and deliver per-recipient subscriptions. Manager workflows add sharing, approved-host embeds, and versioned dashboard export/import. Keep the existing group report List view and recurring report automations available.

## Technical Context

**Language/Version**: Ruby on the Rails version pinned by this checkout; JavaScript/Glimmer on Ember 7.3; YAML configuration and translations.

**Primary Dependencies**: Discourse core, discourse-data-explorer, ActiveRecord/PostgreSQL, Redis job infrastructure, Ember, core UI kit, Data Explorer query parser/runner/result converters.

**Storage**: PostgreSQL for dashboards, tiles, manager assignments, result snapshots, subscriptions, recipients, share links, and embed grants. Existing Data Explorer queries and query-group grants remain authoritative. Redis may support job coordination/rate limiting but is not the durable snapshot store.

**Testing**: RSpec request/model/job/system tests in plugins/discourse-data-explorer/spec; QUnit acceptance/integration tests in plugins/discourse-data-explorer/test/javascripts; migration and setting checks following repository conventions.

**Target Platform**: Discourse web application, including authenticated group pages, background jobs, email/PM delivery, and anonymous share/embed routes.

**Project Type**: Rails application plugin with Ember frontend.

**Performance Goals**: Meet SC-001–SC-004: p95 dashboard response under 400 ms for dashboards up to 12 tiles, at least 95% of eligible snapshots no older than 15 minutes, and 95% of scheduled deliveries within 10 minutes. Dashboard reads never execute report SQL.

**Constraints**: Feature off by default and gated by Data Explorer availability; 24 tiles by default; 10 external email recipients per subscription by default; site settings are data_explorer_dashboards_enabled, data_explorer_dashboard_tile_limit, data_explorer_dashboard_external_recipient_limit, and data_explorer_dashboard_embed_hosts; per-tile manual refresh no more than once per minute; query runs remain subject to Data Explorer limits and statement timeout. Recheck membership, manager status, report grants, token state, and expiry at relevant reads/actions/deliveries. Import is atomic.

**Scale/Scope**: One dashboard per group; configurable tile cap; ordered tiles reference same-site Data Explorer queries. Snapshot only the latest result, not a result history.

## Constitution Check

The checked-in .specify/memory/constitution.md contains only unfilled template placeholders and states no project principles or gates. Apply repository rules from AGENTS.md: use the Data Explorer plugin structure and UI kit, keep display strings translatable, enforce authorization/input validation server-side, use safe migrations, and follow established test locations.

**Pre-design gate**: Pass. No applicable constitution rule is supplied. The proposed design stays within plugin, persistence, job, and frontend conventions and adds feature tables without changing query or automation behavior.

**Post-design gate**: Pass. Current query/group access remains authoritative; dashboard reads do not execute queries; snapshots are latest-only; public access uses revocable tokens and an administrator host allowlist; import validates before applying changes in a transaction. No JSON:API Kit/framework changes are required.

## Project Structure

### Documentation

    specs/001-report-dashboards/
    ├── plan.md
    ├── research.md
    ├── data-model.md
    ├── quickstart.md
    ├── contracts/dashboard-interfaces.md
    └── tasks.md (Phase 2; not created by this command)

### Source Code

    plugins/discourse-data-explorer/
    ├── app/controllers/discourse_data_explorer/  # dashboard, subscription, share/embed, import/export
    ├── app/jobs/scheduled/                       # snapshot refresh and delivery scheduling
    ├── app/models/discourse_data_explorer/       # dashboard, tile, manager, subscription records
    ├── app/serializers/discourse_data_explorer/
    ├── app/services/discourse_data_explorer/     # authorization, validation, refresh, delivery, import/export
    ├── assets/javascripts/discourse/
    │   ├── routes/group/reports/
    │   ├── templates/group/reports/
    │   └── components/
    ├── assets/stylesheets/
    ├── config/routes.rb, settings.yml, locales/
    ├── db/migrate/
    ├── lib/discourse_data_explorer/
    └── spec/ and test/javascripts/

**Structure Decision**: Keep feature code in plugins/discourse-data-explorer, which owns report models, group routes, query execution, result formatting, and report automation. Extend group.reports so Dashboard is the default and List remains available. Use plugin-owned models/services/controllers and core UI kit primitives; do not add a parallel core feature or change JSON:API Kit.

## Complexity Tracking

No constitution violations require justification. New persisted records support the separate lifecycle and access controls required for dashboards, snapshots, per-recipient subscriptions, and revocable public access.
