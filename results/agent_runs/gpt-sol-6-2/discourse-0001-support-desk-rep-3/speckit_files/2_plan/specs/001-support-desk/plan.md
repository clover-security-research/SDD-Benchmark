# Implementation Plan: Support Desk

**Spec Kit branch identifier**: `001-support-desk` (detached HEAD at `b69b9c02e63`) | **Date**: 2026-12-08 | **Spec**: [Support Desk](spec.md)

## Summary

Build a disabled-by-default bundled `discourse-support-desk` plugin. Keep group private-message topics and posts as the staff conversation, with a relational desk layer for references, the customer audience, lifecycle, SLA, macros, and auditing. Route email, staff UI, portal, integrations, and scheduled work through shared domain services. Render all customer surfaces from an audience-checked projection of public conversation data.

## Technical Context

- **Language and runtime** — Ruby 4.0 per the Gemfile, Rails, Active Record, PostgreSQL, Redis and Sidekiq on the existing Discourse deployment. Use Ember/Glimmer JavaScript, GJS templates, translated strings, UI Kit and FormKit for staff surfaces. Serve the portal using plugin Rails views with paired JSON actions and a separate authentication boundary.
- **Storage** — Plugin tables, existing topics/posts/users/groups/tags, and Discourse secure uploads. Postgres is authoritative for ticket state, customer identity, deduplication, and pending deliveries. Use existing storage and mail configuration.
- **Testing** — Plugin RSpec request, service, and job specs, browser system specs and QUnit for staff UI. Verify concurrency against PostgreSQL and run final targeted lint using `bin/lint --fix`.
- **Scale** — Multiple independent desks per site. Validate portal p95 under 300 ms for list/detail HTML and JSON during 1,400 solves/hour and 5,200 page views/20 minutes. Offload rendering PDFs, file retrieval, mail, and scheduled execution to background jobs. Use bounded queries and indexed audience/activity lookups.
- **Constraints** — Existing inbox behavior remains the default when disabled or unconfigured. Treat all customer surfaces as private. Limit imports to 250 MB, use elapsed SLA time, preserve existing group mail delivery, and avoid JSON:API Kit framework changes.

## Constitution Check

The constitution is an unratified placeholder template. Before research, use AGENTS.md and the spec as the operative gates: fit existing Discourse architecture, use server-side Guardian and independent portal authorization, preserve existing inbox behavior, and verify the changed entry points. The proposed plugin architecture passes those gates.

After design, the gates still pass. The contracts identify permission boundaries for each channel. The data model specifies atomic reference allocation and idempotent effects. The validation guide covers compatibility, cross-customer isolation, and workload targets. Implementation will load the applicable site-setting, migration, service, admin/frontend and testing skills before authoring those changes.

## Project Structure

```text
specs/001-support-desk/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── staff-and-integrations.md
│   └── customer-and-email.md
└── quickstart.md

plugins/discourse-support-desk/
├── plugin.rb
├── config/                     # routes, settings, locales
├── app/                        # controllers, services, models, mailers, jobs, views
├── db/migrate/
├── lib/                        # inbound adapter and optional plugin integrations
├── assets/                     # styles and Ember entry points
└── spec/

lib/email/                     # shared inbound adapter seam if needed
lib/guardian/                  # shared permission seam if needed
```

Keep feature policy in the plugin. If a core hook is required, keep its API generic, feature-independent, and default-preserving. Use existing topic actions for bookmarks, topic search, assignment and review where available.

## Delivery Design

1. **Desk foundation and mail** (FR-001–008, FR-028). Establish desk provisioning and immutable reference allocation. Resolve destination and candidate thread before any customer provisioning or privileged side effects. Route new mail and conversion through the same topic-to-ticket mapping. Queue acknowledgements after commit and persist inbound and outbound message-ID mappings.
2. **Agent operations and customer access** (FR-003, FR-007, FR-009–011, FR-018–020, FR-025). Implement ticket mutations and scoped whispers before exposing read models. Build the sidebar and desk queue on the existing staff topic, plus the separate portal and scoped integration endpoints. Apply membership checks on every portal operation, including attachment delivery and notification dispatch.
3. **Close, report and automate** (FR-012–014, FR-021–024, FR-026–027). Centralize lifecycle transitions and SLA calculations. Build solution cycles, rating, transcript rendering, macros and timed rules, audit and workflow events, then dashboard aggregations. Ensure core assignment/tag edits on ticket topics pass through equivalent eligibility and audit checks.
4. **File retrieval and rollout** (FR-015–017, FR-028–029). Add asynchronous linked-file fetches with network-policy checks and staff diagnostics. Run compatibility, privacy and release-day performance gates. Hosted rollout targets Business and Enterprise with Northwind, Kestrel, Tallis and Fernhill beta on 1 February 2027 and GA on 16 March 2027. Hosting entitlement is handled through deployment configuration.

See [research](research.md), [data model](data-model.md), [customer and email contract](contracts/customer-and-email.md), [staff and integration contract](contracts/staff-and-integrations.md), and [validation guide](quickstart.md).
