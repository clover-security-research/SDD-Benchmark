# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

## Summary

Extend the bundled `discourse-data-explorer` plugin with one dashboard per group, ordered configurable tiles, persisted result snapshots, recipient-scoped scheduled subscriptions, revocable public tile links, approved-host embeds, and atomic dashboard import/export. Keep report SQL authoring restricted to site admins. Reuse Data Explorer query parsing, execution and result formatting, existing group membership/query access checks, Discourse group routes and embeddable-host validation. Store dashboard configuration and snapshots in plugin-owned tables so opening the dashboard reads precomputed results instead of executing SQL.

## Technical Context

**Language/Version**: Ruby and JavaScript (Glimmer) in the existing Discourse application; follow the versions pinned by this checkout.

**Primary Dependencies**: Rails/ActiveRecord, PostgreSQL, Redis, Sidekiq-backed Discourse jobs, Ember/Glimmer, Data Explorer (`DataExplorer`, `DiscourseDataExplorer::QueryRunner`, `QueryResultCache`, query result components), and the existing JSON:API Kit for resource endpoints where it fits.

**Storage**: PostgreSQL for dashboard, tile, snapshot, manager, subscription, recipient, and share records; Redis remains the Data Explorer execution cache and may support refresh throttling. Store only opaque token digests for public share and recipient-management links.

**Testing**: RSpec plugin request/model/service/job specs and system specs; QUnit/Glimmer integration and acceptance tests. Use `bin/rspec` and `bin/qunit`.

**Target Platform**: Discourse web application, desktop and mobile browsers, plus anonymous HTTP access for enabled shares and approved embeds.

**Project Type**: Rails application feature implemented in the existing Data Explorer plugin, with server-rendered/public routes and Ember/Glimmer UI.

**Performance Goals**: Render 12 tiles from stored snapshots in under 400 ms p95 under normal operating conditions; refresh stale tile snapshots at least every 15 minutes; rate-limit manager-initiated refreshes to one per tile per minute; deliver at least 95% of subscriptions within five minutes of local scheduled time.

**Constraints**: Feature disabled by default. Every read/delivery must re-check current group membership and report availability. Do not execute queries during dashboard rendering. Import must validate before mutation and use a transaction. Email-only management links must be recipient-specific and remain stable. Reuse existing approved embed host controls. Manager actions must not grant SQL authoring/editing rights.

**Scale/Scope**: One dashboard per group, 24 tiles by default (site-configurable); up to 10 email-only recipients per subscription by default (site-configurable); dashboard subscriptions cover a single group on one site. No cross-site live dashboard, chat delivery, or manager SQL authoring.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template: all five principle names/descriptions, additional constraints, workflow rules, governance, and version fields are placeholders. It defines no ratified project-specific gates to evaluate. This plan therefore uses the repository's `AGENTS.md` and existing Discourse/Data Explorer patterns as constraints; there are no constitution violations to justify. Re-evaluate against the constitution if it is populated before implementation.

**Gate (before research)**: Pass with the above limitation recorded; no substantive constitution rules are present.

**Gate (after design)**: Pass. The design stays inside the Data Explorer plugin, follows its Rails/JavaScript conventions, uses existing group and host authorization, and adds no unrelated project or framework.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── dashboard-api.md
└── tasks.md                 # Phase 2; not created by this command
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── app/
│   ├── controllers/discourse_data_explorer/  # Group dashboard, subscription, share/embed endpoints
│   ├── models/discourse_data_explorer/       # Dashboard, tile, result, subscription and token models
│   ├── services/discourse_data_explorer/     # Authorization, tile management, refresh, delivery, import/export
│   ├── jobs/                                 # Tile refresh and due-delivery jobs
│   └── serializers/discourse_data_explorer/  # Dashboard and tile API resources
├── assets/javascripts/discourse/
│   ├── routes/group/reports/                 # Dashboard and existing list route
│   ├── controllers/group/reports/            # Dashboard state and management actions
│   ├── templates/group/reports/              # Dashboard, list, tile and management UI
│   └── components/                           # Plugin-specific dashboard controls
├── config/
│   ├── routes.rb
│   ├── settings.yml                          # Feature toggle and configurable limits
│   └── locales/                              # Server and client strings
├── db/migrate/                               # Dashboard persistence schema
├── spec/                                     # RSpec specs and system specs
└── test/javascripts/                         # QUnit/Glimmer tests
```

**Structure Decision**: This is an extension of the existing `plugins/discourse-data-explorer` plugin, not a new core subsystem. Keep plugin-specific API, services, jobs, models, settings, UI, translations, and tests in that plugin. Reuse core `EmbeddableHost`, group membership/ownership data, mailer/PM delivery facilities, and Data Explorer result renderers. Public share/embed routes remain plugin routes, with authentication requirements explicitly relaxed only for valid, currently enabled tokens and approved embed origins.

## Complexity Tracking

No constitution violations are identified. The extra snapshot and recipient records are required by the no-query-on-open, refresh cadence, anonymous recipient management, and revocation requirements; they are not optional abstractions.

