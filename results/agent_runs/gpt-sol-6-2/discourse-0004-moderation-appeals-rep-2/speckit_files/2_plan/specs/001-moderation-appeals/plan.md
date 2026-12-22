# Implementation Plan: Moderation Appeals

**Feature branch** `001-moderation-appeals` (Spec Kit identifier, detached checkout at `b69b9c02e63`)  
**Date** 2026-12-08  
**Specification** [Moderation Appeals](spec.md)

## Summary

Extend core Discourse statements of reasons with stable references and independent appeal cases. Provide member, suspended-member and verified-email access to a shared conversation. Add a scoped Review queue, apply remedies against the original moderation action, and derive public and admin reporting from one allowlisted projection.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and runtime | Repository-pinned Ruby 4.0, Rails/Active Record, Ember/Glimmer JavaScript and SCSS |
| Dependencies | Discourse Guardian, Service::Base, reviewables, authentication and notice verification, PrettyText, Upload, notifications, Action Mailer and Sidekiq |
| Storage | PostgreSQL for decisions, cases and events, Redis for rate limiting and worker coordination, configured private upload storage |
| Testing | RSpec request/service/job tests, browser system specs and QUnit; use bin/rspec, bin/qunit and bin/lint |
| Platform | Core Discourse web app, workers and browser UI, including multisite isolation |
| Performance | Indexed, paginated queues and register; batched backfill; aggregate reporting in SQL; preloaded case thread and evidence; asynchronous delivery and remedy application |
| Constraints | Effective setting requires DSA reporting; existing sessions and moderation behavior must work across rollout; deadlines and application writes must be concurrency-safe |
| Scope | Six supported decision types, member and guest filing, case review and remedy, case export, public register and admin reporting |

## Constitution Check

**Before research** The constitution is an unfilled template and supplies no ratified project-specific gates. Apply AGENTS.md as the repository engineering guidance. Use core services and Guardian, existing UI primitives and FormKit, translated strings, safe migrations and existing test runners.

**After design** The design stays in core, uses application controllers and serializers, and requires no JSON:API Kit changes. Authorization is enforced server-side for every case surface, moderation writes preserve action provenance, and public reporting has a dedicated allowlist. Implementation must load the applicable migration, service, site settings, frontend and test skills before editing those surfaces.

## Project Structure

| Location | Planned change |
| --- | --- |
| `app/models/dsa_statement_of_record.rb`, `app/models/dsa/`, `db/migrate/`, `db/post_migrate/` | Decision metadata, appeal persistence, indexes and staged data backfill |
| `app/models/reviewable.rb`, `app/services/`, `lib/post_destroyer.rb`, `lib/reviewable_moderation_actions.rb`, `lib/dsa/` | Capture action provenance, wire invitations and reuse moderation operations |
| `app/controllers/`, `app/serializers/`, `lib/guardian/`, `lib/auth/`, `config/routes.rb` | Case, reviewer and register APIs and restricted identity handling |
| `app/jobs/`, `app/mailers/`, `app/views/` | Remedy application, notification delivery, email verification and shared export |
| `frontend/discourse/app/`, `frontend/discourse/admin/`, `app/assets/stylesheets/`, `config/locales/` | Appeals shell, case composer, Review tab, register, admin metrics and localized copy |
| `config/site_settings.yml` | Admin-only rollout, routing, window, register and dispute-settlement settings |
| `spec/`, `frontend/discourse/tests/` | Integration, concurrency, access-control and browser coverage |

## Implementation sequence

1. Add compatible schema and reference allocation, backfill existing statements and capture new decision context at the moderation boundary. Wire notice No action and existing invitation messages after commit.
2. Build case authorization, separate restricted identity and email verification, then add member and guest case views, drafts, evidence, shared export and notifications.
3. Add routed Review queue and independent decision services. Persist decisions and scheduled application work together, then apply the supported outcomes and record their status.
4. Add register and reporting, gate availability, and prepare the hosted beta and GA admin notice. Use the [validation guide](quickstart.md) before activation.

## Requirement coverage

| Requirements | Design |
| --- | --- |
| FR-001–004, FR-008, FR-018–019 | [Recording, access and rollout decisions](research.md), [data model](data-model.md) and [entry contract](contracts/appeals.md) |
| FR-005–007, FR-011, FR-014–015 | [Shared and reviewer projections](contracts/appeals.md), with case-scoped evidence and delivery |
| FR-009–013 | [Reviewer and remedy design](research.md), [state transitions](data-model.md) and [review contract](contracts/appeals.md) |
| FR-016–017 | [Register and reporting contract](contracts/appeals.md) |
| SC-001–005 | [Acceptance and rollout measurements](quickstart.md) |
