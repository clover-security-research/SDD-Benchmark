# Implementation Plan: Team Accounts

**Feature** `001-team-accounts` · **Date** 2026-12-23 · **Checkout** detached HEAD · [Specification](spec.md)

## Summary

Keep the established Discourse user as author and use one existing or newly created group to delegate access. Carry the verified individual alongside the effective user through posting, review and device sessions. This preserves public history, shared limits and team privileges while making individual attribution subject to the group's roster visibility.

## Technical context

| Area | Design |
| --- | --- |
| Runtime | Discourse core web application, Ruby 4.0, Rails, PostgreSQL, Redis, Sidekiq, MessageBus and Ember 7.3 with Glimmer. Use repository-locked dependencies and pnpm. |
| Target | Site-scoped Rails and desktop/mobile web UI plus authenticated DiscourseHub client requests. Native client acceptance requires a compatible Hub build. |
| Scale | Ten active conversions by default, ordinary group capacity including a 140-person partner group. Page recent posts and notifications, preload writer/avatar data, and aggregate unread counts by indexed recipient IDs. Query count per page must stay bounded as membership grows. |
| Verification | Request, service, model and serializer RSpec, QUnit integration and system scenarios, web and Hub device checks, partner acceptance and weekly reports. |

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no operative principles. Repository AGENTS.md rules apply. After design, the proposed boundaries use Guardian for authorization, Rails services for transactions, FormKit and UI kit for controls, translated strings and existing test runners. Additive schema work follows the repository migration skill during implementation. Use established Rails JSON endpoints. No change to the JSON:API Kit or exception to a project gate is required.

## Project structure

| Repository location | Responsibility |
| --- | --- |
| config/routes.rb, config/site_settings.yml, config/locales/ | HTTP contracts, availability and capacity, translated labels and audit events |
| app/models/, app/services/, db/migrate/ | Pairing, provenance, lifecycle transactions, device bindings and membership invalidation |
| lib/auth/default_current_user_provider.rb, app/controllers/session_controller.rb, app/controllers/user_api_keys_controller.rb | Resolve operator/effective identity, guard direct authentication, renew and revoke device access |
| lib/guardian.rb, app/controllers/posts_controller.rb, lib/new_post_manager.rb, lib/post_creator.rb, lib/post_revisor.rb | Apply live delegation before permission and rate checks, preserve post and revision semantics |
| app/models/reviewable_queued_post.rb, app/controllers/reviewables_controller.rb | Pending item discovery, restricted actions and transactional publication |
| app/serializers/, app/jobs/, app/services/notification_emailer.rb, app/models/concerns/reports/ | Audience-aware attribution, notifications and weekly aggregates |
| frontend/discourse/, config/locales/ | Admin user detail, group Team route, composer, post history, user menu and application banner. Update affected model Fields and type tests with serializer changes. |
| spec/, frontend/discourse/tests/ | Server policy and concurrency, client rendering and end-to-end regression coverage |

## Implementation sequence

1. **Account continuity (FR-001–007, 024–025).** Introduce schema and settings first. Implement admin conversion/reversion, authorization and identity invalidation before exposing the admin form. Gate password, reset, passkey, email link/code, external login and DiscourseConnect before issuing credentials or changing linked accounts. Guard key-based and background inbound posting paths against unidentifiable direct team actions. Block direct sign-in even during suspension.
2. **Posting and review (FR-008–015, 021, 023).** Implement verified actor context for HTTP and switched writes before exposing composer or editor controls. Route both new topics and replies through shared team slow mode and rate checks. Queue writer submissions even when the team has staff privileges. Charge submissions against shared limits without charging twice on approval. Separate team editorial review from ordinary site moderation. Validate publish-once behavior before beta.
3. **Manager shifts (FR-016–018).** Bind switching to a personal session or scoped mobile credential. Preserve credential scope and ordinary renewal/remember-me behavior. Recheck the originator's eligibility on each request. Present the active team and Sessions attribution. Confirm private correspondence, staff actions and mobile push registration on physical devices.
4. **Coordination (FR-019–023, 025–026).** Implement shared read mutations, delivery-time routing and viewer-scoped team activity. Use member-targeted count invalidations with fresh authorized fetches. Extend StaffActionLogger and existing admin reports. Weekly UTC buckets count published team posts, including switched contributions. For each team-week count distinct writers, then divide posts in each writer-count bucket by all team posts that week. Snapshot the percentage of active teams requiring review weekly. Compute median decision minus submission time for approvals in that week. Empty denominators or empty latency samples yield no value.
5. **Release.** Ship disabled for partner beta targeted 2027-02-22. Verify the four partner workflows and continuity/no-premature-publication criteria before the planned 2027.4 default change on 2027-04-05. Preserve explicit overrides and test suspension/reactivation. Track June tickets (at most seven) and July 1 survey (at least three of four sites retired shared passwords).

## Design artifacts

[Research decisions](research.md) · [Data model and transitions](data-model.md) · [HTTP and UI contracts](contracts/team-accounts.md) · [Validation guide](quickstart.md)
