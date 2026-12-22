# Implementation plan — Moderation appeals

**Spec Kit feature** — `001-moderation-appeals`  
**Checkout** — Detached HEAD at `b69b9c02e63`  
**Date** — 2026-12-08  
**Specification** — [Moderation appeals](spec.md)

## Summary

Extend core DSA decision recording with stable references, decision-time eligibility and a private appeal case for each eligible decision. Add a restricted entry point for suspended members, case verification for email parties, an independent review queue, durable outcome application and a public reporting projection.

## Technical context

- **Language and version** — Ruby 4.0.x per `Gemfile`, JavaScript and Glimmer templates in core Discourse.
- **Primary dependencies** — Rails, Active Record, Ember, Discourse Guardian, Service::Base, Sidekiq, existing mail, authentication, moderation and composer facilities. Use pnpm 12.11.2.
- **Storage** — PostgreSQL for decisions, cases, evidence and durable work. Redis for short-lived verification and rate limits. Use existing secure upload storage with case-bound delivery.
- **Testing** — RSpec requests, services, jobs and system tests, plus QUnit for restricted navigation and case UI behavior.
- **Target platform** — Existing self-hosted and hosted Discourse deployments and supported browsers.
- **Project type** — Core Rails and Ember web application.
- **Performance goals** — Index and paginate private and public lists. Batch historical work, preload list associations, stream CSV in bounded batches, and validate query plans against representative history. Measure median filing-to-decision below five days and 90% within 14 days at partner sites.
- **Constraints** — Preserve later moderation actions, hide moderator identities and restricted data from party surfaces, and make retries safe. Chat, account restoration and settlement handling stay outside v1.
- **Scope** — Member and email-party filing and follow-up, staff Review → Appeals, settings and reporting, rollout and partner measurement.

## Constitution check

**Before research** — The constitution is an unratified template with no project-specific gates. Apply the explicit repository rules in `AGENTS.md`: use Guardian and scoped queries, use Service::Base for workflow logic, follow migration and frontend conventions, use translated strings, and use the existing application stack.

**After design** — Pass. The design uses core application services and controllers with explicit authorization and response projections. It requires no JSON:API Kit framework change. The staged database design preserves old statements and the verification guide exercises state transitions, visibility, and race conditions. Apply the relevant Discourse skills when writing migrations, services, settings, UI and tests.

## Project structure

```text
specs/001-moderation-appeals/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── interfaces.md
```

```text
app/controllers/                  # Case, review and reporting HTTP actions
app/models/                       # DSA records and appeal associations
app/services/                     # Filing, verification, routing and outcome application
app/jobs/                         # Application retries and notification delivery
app/mailers/                      # Decision, verification and reply emails
app/serializers/                  # Audience-specific projections
lib/guardian/                     # Authorization policies
config/                           # Routes, site settings and translations
db/migrate/                       # Additive schema changes
db/post_migrate/                  # Deployment-safe follow-up where needed
frontend/discourse/app/           # My appeals, restricted layout, case and Review UI
frontend/discourse/admin/               # Admin settings and reporting
spec/                             # Ruby coverage
frontend/discourse/tests/         # Frontend coverage
```

Keep the public register, party case and staff review inside the existing web application. Reuse rendering and input primitives with case-scoped persistence and authorization.

## Design sequence

1. Extend DSA recording and notice close-out, stage reference allocation and backfill, and capture eligibility, applicability markers, and decision messages. Historic references cover all existing statements and built-in access starts with qualifying enabled decisions. [Research](research.md)
2. Add Guardian rules, appeal-mode request gating and restricted boot payloads. Implement member and verified-email access, atomic filing, submissions and case-only drafts and uploads. [Data model](data-model.md)
3. Add routing, independent review, staff timeline, outcome adapters, durable retries, party notifications and the restricted HTML export. [Interfaces](contracts/interfaces.md)
4. Add admin settings, the public register, matching CSV and activity metrics. Schedule the hosted design-partner beta for 8 February 2027 with weekly calls, and GA for 6 April 2027 with an admin notice for sites with configured appeal email. Treat rollout dates and calls as release operations. [Validation and rollout](quickstart.md)
