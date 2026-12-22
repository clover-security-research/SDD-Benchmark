# Implementation plan for Moderation Appeals

**Feature identifier** `001-moderation-appeals` · **Checkout** detached at `b69b9c02e63` · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Implement a core decision registry and a private appeal workflow. Capture decision provenance at moderation time, permit scoped access for suspended and accountless parties, route filed appeals to independent reviewers, and apply final outcomes through retryable jobs. Serve the public register and admin CSV from a shared reporting projection.

## Technical context

| Area | Repository choice |
| --- | --- |
| Languages and runtime | Ruby 4.0 and Rails, Ember 7.3 with JavaScript and Glimmer templates, existing TypeScript field contracts where applicable |
| Dependencies | Active Record, Service::Base, Guardian, existing Rails controllers and serializers, Sidekiq, Action Mailer, Discourse notifications, UI kit and FormKit |
| Storage | PostgreSQL for decisions and workflow, Redis for verification challenges and rate limits, existing file-store backends with case-private delivery |
| Testing | RSpec service, request, job and system suites, QUnit where client behavior warrants it, targeted `bin/lint --fix` before implementation handoff |
| Platform | Core Discourse web application, hosted and self-hosted, including multisite isolation |
| Performance | Scoped and indexed queue/list queries, batched backfill, preloaded timelines, paged register, SQL metrics, asynchronous outcome and notification delivery |
| Constraints | Feature disabled by default and dependent on reporting, fixed per-decision deadline ≥180 days at creation, 30-day verified browser access, private evidence, 24-hour application retries, 14-day review target |

## Constitution check

**Before research.** The constitution file is an unfilled template. The applicable project gates are the repository's AGENTS.md and core conventions. The design uses existing Rails and Ember structures, server-enforced Guardian policies, service objects and repository test tools.

**After design.** The data model and contracts preserve feature gating, access scoping, durable side effects and public field allowlisting. Implementation should follow the applicable Discourse migration, site settings, service, frontend and testing skills. Update model field declarations and type tests wherever existing server payloads change. The design requires no JSON:API Kit framework changes.

## Project structure

| Repository area | Work |
| --- | --- |
| `app/models/dsa/`, `db/migrate/`, `db/post_migrate/` | Appeal records, indexes and phased backfill |
| `app/models/reviewable.rb`, `app/models/dsa_statement_of_record.rb`, `app/services/dsa/` | Decision capture, no-action closure, verification, filing and outcome orchestration |
| `app/controllers/`, `app/serializers/`, `lib/guardian/`, `config/routes.rb` | Browser and JSON interfaces, distinct projections and operation-level authorization |
| `lib/auth/`, `app/controllers/session_controller.rb`, `config/initializers/004-message_bus.rb` | Restricted browser authentication and delivery boundaries |
| `app/jobs/regular/`, `app/jobs/scheduled/`, `app/mailers/`, `lib/dsa/` | Durable application, reconciliation, delivery and legacy fallback |
| `frontend/discourse/app/`, `frontend/discourse/admin/`, `app/assets/stylesheets/`, `config/locales/`, `config/site_settings.yml` | Case shell, review and admin pages, register, accessibility, translations and settings |
| `spec/`, `frontend/discourse/tests/` | Workflow and regression coverage |

## Implementation approach

1. **Decision capture and rollout foundation (FR-001–005, FR-024).** Add settings with moderator-group and register defaults and administrator-managed Article 21 links. Capture supported reviewable decisions transactionally with source provenance and immutable deadlines. Add explicit No action closure in the staff notice conversation. Backfill statements in stable order, drain concurrent recordings at cutover and then enable live counter allocation and appeal links. Enqueue messages after commit so linked decisions exist before delivery. Preserve email fallback for chat and disabled sites.
2. **Party access and submissions (FR-006–016, FR-026).** Add verification, representative redemption, private case shell and My appeals paths. Make suspended browser mode follow normal session lifetime with live eligibility checks and server-side operation gating. Provide case-scoped drafts, uploads and updates. Project shared content consistently into case view, evidence confirmation, HTML download and notifications. Localize signed-in views by user preference and accountless views by supported browser preference with site default fallback.
3. **Reviewer workflow and application (FR-017–021, FR-025).** Add scoped queue, filtered views, history and assignment controls. Use current category moderation memberships and original category, fall back to appeals group and leave cases pending when nobody qualifies. Exclude the original actor even for admins. Lock confirmation, persist outcome and application intent together and enqueue after commit. Reconcile pending intents through scheduled work, guard each effect by original action identity, and retain separate decision and application events and staff action logs.
4. **Reporting and enablement (FR-022–024, SC-001–006).** Ship a filterable register and yearly CSV with identical field projection, plus admin aggregates by decision type. Measure 14-day attainment using overdue unresolved appeals and measure legacy email change over equal periods. Validate with hosted design partners from 8 February 2027 with weekly calls. Target GA on 6 April 2027 with an enablement notice for admins on reporting-enabled sites with a configured legacy email.

## Design artifacts

- [Research and planning decisions](research.md)
- [Data model and transitions](data-model.md)
- [Browser and HTTP contracts](contracts/interfaces.md)
- [End-to-end validation guide](quickstart.md)
