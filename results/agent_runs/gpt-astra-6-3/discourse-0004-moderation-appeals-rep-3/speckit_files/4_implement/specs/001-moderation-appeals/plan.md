# Implementation Plan: Moderation Appeals

**Branch** `001-moderation-appeals` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-23 · **Input** [Feature specification](spec.md)

## Summary

Extend core DSA reporting with a stable decision record, a single private appeal conversation per decision and independent review. Separate confirmation from automatic application so a temporary failure cannot erase or repeat the outcome. Reuse the same audience-specific projections for the case, correspondence and HTML file, and a narrower projection for transparency.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and versions | Ruby 4.0.7, Rails 8.1.4.1, JavaScript/Glimmer on Ember 7.3, SCSS, pnpm 12.11.2 |
| Dependencies | ActiveRecord, Guardian, Service::Base, Sidekiq jobs, Action Mailer, PrettyText, FormKit and UI kit. No new runtime dependencies |
| Storage | PostgreSQL per site, Redis verification and throttling, private local or object storage for file bytes |
| Tests | RSpec model, service, request, job, mail and system specs plus QUnit component and acceptance coverage |
| Target | Existing Discourse web application on desktop and mobile, including accountless browsers and suspended members |
| Scale | All historical statements, multiple decisions per review, unlimited replies, ten evidence items per submission. Batch backfill, preload paginated records, stream exports and inspect query plans on multi-year data |
| Performance and reliability | Attempt remedies immediately, retry for 24 hours, digest at most hourly. Measure partner median below five days and 90% within 14 days without automatic closure |
| Constraints | Admin opt-in, live suspension enforcement, independent review, confidential staff attribution, no account restoration, chat remedies, automated triage or external settlement processing |

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains an unratified template with no enforceable principles. Apply AGENTS.md and the feature specification. Core extension points support the work without framework changes.

**After design — pass.** Guardian and scoped queries enforce access, services own transitions and contracts, writes use CSRF protection, and translated UI uses existing primitives. The design keeps server model field types and type tests aligned where existing serializers change. No JSON:API Kit changes or exceptions. The representative disclosure in [research](research.md) remains a launch risk explicitly accepted by the specification.

## Project Structure

### Documentation

- [Research and decisions](research.md)
- [Data model and invariants](data-model.md)
- [HTTP and presentation contracts](contracts/appeals.md)
- [Validation guide](quickstart.md)

### Source code

| Repository path | Responsibility |
| --- | --- |
| config/site_settings.yml, config/routes.rb, config/locales/ | Admin settings, localized copy, routes and mail strings |
| app/models/dsa/, app/models/dsa_statement_of_record.rb, app/models/reviewable.rb, db/migrate/ | Decision capture, appeal records, constraints and indexes |
| app/services/dsa/, lib/dsa/, lib/guardian/ | Contracts, policies, routing, projections and remedy adapters |
| app/controllers/, app/serializers/, lib/auth/ | Restricted bootstrap, session checks and scoped endpoints |
| app/jobs/regular/, app/jobs/scheduled/, app/mailers/, app/mailers/user_notifications.rb | Backfill, retry sweep, digests and decision delivery |
| frontend/discourse/app/, frontend/discourse/admin/, app/assets/stylesheets/common/ | Routes, FormKit, review queue, admin reporting and responsive navigation |
| spec/, frontend/discourse/tests/, frontend/discourse/type-tests/ | Regression, integration, browser and type coverage |

**Structure decision.** Keep these changes in core alongside the notice and review features. Extend existing Rails endpoints and Ember routes using dedicated case resources. Keep ordinary topic search, feeds, indexing, notifications and public uploads outside the conversation.

## Integration sequence

1. **Capture and rollout (FR-01–05).** Introduce additive schema and dual-write decision context for reporting sites before enabling UI. Require both dsa_reporting_enabled and dsa_appeals_enabled (default off) everywhere. Admin-only settings include dsa_appeal_window_days (minimum/default 180), dsa_appeals_group (moderators), dsa_appeals_category_moderators and dsa_appeals_register_enabled (both on), and a validated list of Article 21 links. Reconcile backfill before activation. Add No action to the notice PM. Pass the specific decision to Dsa::AppealInstructions through Post, PostDestroyer, UserSilencer, ReviewableModerationActions and UserNotifications. Include reference, deadline and “Appeal this decision” link in eligible messages and mail. Preserve existing fallback for chat and inactive sites.
2. **Party access (FR-06–11).** Implement affected ownership and verified grants, then case reads, drafts, submission, evidence and downloads. Use supported browser locale for guests with site fallback. Preserve submission language. Notify members on replies, batch guest replies by case and mailbox, and send final reasons immediately to all parties under the team name.
3. **Suspension (FR-12–13).** Admit a suspended member only with an in-window owned decision or unresolved appeal, including pending application. Recompute at sign-in and each request. Serve a minimal appeals header and sidebar, redirect ordinary HTML to My appeals, deny unrelated JSON and mutations. Allow only required assets, session/logout, CSRF, own list, scoped case helpers and appeal notifications. Suppress ordinary preload, subscriptions and background requests. On expiry or removal resume normal access. On eligibility loss while still suspended invalidate restricted access and restore normal suspension denial.
4. **Review (FR-14–19).** Use the source review category even for account measures. Prefer its moderation groups when configured, otherwise the appeals group. Select an independent available colleague on assignment, falling back to the appeals group if needed. Admins remain eligible subject to independence. Alert admins if nobody qualifies. Revalidate after membership changes. Execute the [outcome matrix](contracts/appeals.md) on confirmation, log through StaffActionLogger and retry transient failures with capped backoff until confirmation + 24 hours. Flag remaining failures for staff. Suppress duplicate default actor-bearing messages from remedy adapters.
5. **Reporting and release (FR-20–21).** Share filters and public fields across register and export. Keep dashboard admin-only. Target hosted beta 8 February 2027 and GA 6 April 2027. At GA suggest activation to admins with dsa_moderation_appeal_email configured. Monitor backlog, failed applications and partner measures in the validation guide. Disabling hides surfaces, stops new filings and restores email instructions. Retain records and finish already-confirmed effects through internal jobs.

## Complexity Tracking

No constitution exceptions required.
