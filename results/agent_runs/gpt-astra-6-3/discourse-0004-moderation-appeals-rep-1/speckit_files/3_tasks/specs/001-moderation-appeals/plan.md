# Implementation Plan: Moderation appeals

**Branch** `001-moderation-appeals` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-23 | **Spec** [Moderation appeals](spec.md)

**Input** `specs/001-moderation-appeals/spec.md`

## Summary

Extend core DSA recording with a permanent decision index. Authorize a private conversation per decision through an account or verified case grant. Route filings to independent reviewers, commit reasoned outcomes and apply relief through retryable system operations. Derive public and admin reports from the same filtered rows.

## Technical Context

- **Language/version** — Ruby 4.0, Rails 8.1, JavaScript/Glimmer, Ember 7.3, SCSS, Node 22.22-compatible and pnpm.
- **Dependencies** — Active Record, Service::Base, Guardian, Jobs/Sidekiq, Action Mailer, PrettyText, FormKit and UI kit. No new framework.
- **Storage** — Per-site PostgreSQL for durable state, Redis for throttling and short-lived challenges, private local or object storage for evidence.
- **Testing** — RSpec request, service, job and system specs, QUnit acceptance and component tests.
- **Platform and type** — Core Discourse Rails/Ember web application, mobile and desktop, multisite workers.
- **Performance and scale** — All historical years, unlimited replies. Batch backfill and CSV, paginate lists and threads, preload associations and check EXPLAIN and query counts at increasing sizes. Initiate relief immediately, retry up to 24 hours. Measure median under five days and 90% within 14 days.
- **Constraints** — One case per statement, ten evidence items per message, 30-day visitor scope, staff anonymity and no general suspended access.

## Constitution Check

**Before research — Pass.** The constitution contains unfilled template examples and no ratified gates. Apply AGENTS.md conventions for core services, Guardian, translations, tests and safe input handling. No JSON:API Kit changes needed.

**After design — Pass.** Dedicated controllers delegate transactions and policies to services. Separate serializers, guarded files, localized UI and concurrency and privacy checks cover those constraints. No exceptions or unresolved design questions.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md
├── research.md
├── data-model.md
├── contracts/http.md
└── quickstart.md
```

### Source Code (repository root)

```text
app/models/                         reviewable, DSA statement, notice and appeal records
app/services/dsa/appeals/           recording, admission, filing, routing, resolution, reports
app/controllers/                    session, appeals, review and admin endpoints
app/serializers/                    explicit audience projections
app/jobs/regular/                   application, delivery and backfill
app/jobs/scheduled/                 reconcile pending work
app/mailers/                        verification, case updates and outcome
lib/guardian/                       case and reviewer permissions
lib/auth/                           restricted principal resolution
lib/dsa/                            instructions and verification
config/                             routes.rb, site_settings.yml and locales/
db/migrate/                         additive schema and indexes
frontend/discourse/app/             mapping-router.js, routes and components
frontend/discourse/admin/           account links and reports
app/assets/stylesheets/             responsive case layout
spec/                               models, services, requests, jobs and system
frontend/discourse/tests/           acceptance and integration
```

**Structure decision** — Keep the feature beside core DSA flows. Use conventional Rails JSON and dedicated Ember routes. Update Fields and type tests for changed existing model payloads.

## Delivery design

1. **FR-01–05** — Deploy additive storage and capture before backfill. Reserve historical ranges per year under allocator lock at a fixed cutoff, enumerate by created_at and UUID, resume idempotently and reconcile before activation. Require admin enablement and dsa_reporting_enabled on every surface. Default off. Preserve mailbox behavior for disabled and chat paths. Prompt mailbox-configured admins from 6 April 2027. Expose validated window, group, category routing, publication and Article 21 URL settings.
2. **FR-06–12** — Build case policies before exposing routes. Serve a minimal localized shell for restricted sessions with case-only notifications, drafts, formatting, quotes and uploads. Check the restricted marker before general dispatch including mounted apps, API and realtime paths. Allow only shell assets, session lifecycle and authorized appeal actions. Redirect unrelated HTML and deny data requests. Recheck suspension and eligibility every request, revoke on logout or lost eligibility and resume normal member access when suspension clears. Use supported browser language then site fallback for guests. Preserve authored language.
3. **FR-13–19** — Build Review → Appeals and staff timeline over the shared thread. Separate reviewer controls from party views. Route and record events transactionally, reconcile stale assignments on membership changes. Dispatch durable application and delivery work after commit. Continue already confirmed relief during disablement, suspend new participation and hide register without deleting history.
4. **FR-20–21** — Ship register, streamed CSV and dashboard after projection reconciliation. Verify [quickstart](quickstart.md) before hosted beta on 8 February 2027. Monitor backlog, failed relief and delivery lag per site without logging content or addresses. Roll back exposure via setting while retaining data and workers.

See [research](research.md), [state and invariants](data-model.md) and [interfaces](contracts/http.md).
