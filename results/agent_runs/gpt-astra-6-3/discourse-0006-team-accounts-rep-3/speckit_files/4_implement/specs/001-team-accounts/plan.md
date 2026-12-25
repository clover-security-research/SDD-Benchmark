# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-23 | **Spec**: [Team Accounts](spec.md)

**Input**: `specs/001-team-accounts/spec.md`

## Summary

Keep the existing user as the public author. Resolve the individual from their login and obtain the current role from GroupUser. Separate delegated forum actions from manager-only account switching. Store individual credit privately at publication and authorize each disclosure.

## Technical Context

**Language/Version**: Ruby 4.0, Rails 8.1, JavaScript/Glimmer and TypeScript, Ember 7.3  
**Primary Dependencies**: Guardian, Service::Base, Reviewable, MessageBus, Sidekiq, FormKit and UI Kit  
**Storage**: PostgreSQL for durable state, existing Redis infrastructure for limits and invalidation  
**Testing**: RSpec request, service and system specs, QUnit acceptance and component tests, paired Hub trials  
**Target Platform**: Discourse web, scoped JSON clients and DiscourseHub  
**Project Type**: Core Rails and Ember application  
**Performance Goals**: Constant query count as posts per page grow through batched attribution and membership loading. Paginate alerts and recent posts. Verify indexed plans and compare query counts at 1 and 140 members.  
**Constraints**: Live authorization, transactional publication, existing staff and group rules, no shared login. Exclude chat, anonymous mode changes, impersonation changes and per-writer grants.  
**Scale/Scope**: Default 10 teams per site, multiple teams per person, no writer cap.

## Constitution Check

Before research, pass. The constitution contains only unratified placeholders. Apply AGENTS.md and the feature requirements. Stay within core, use existing authorization and testing infrastructure and leave JSON:API Kit unchanged.

After design, pass. The contracts separate actor, effective author and viewer. Data constraints protect concurrent changes. Validation covers browser, key and device paths. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

- [Research](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/team-accounts.md)
- [Validation guide](quickstart.md)

### Source Code (repository root)

```text
config/                         routes.rb, site_settings.yml, locales/
db/migrate/                     additive tables and indexes
app/models/                     TeamAccount, ReviewableTeamPost, concerns/reports/
app/services/team_accounts/     conversion, configuration, delegation and decisions
app/controllers/                admin, groups, posts, notifications and session endpoints
app/serializers/                post, revision, device, group and hook projections
lib/                            guardian/, auth/, new_post_manager.rb, post_creator.rb, post_revisor.rb
frontend/discourse/app/         admin, group routes, components, services and models
frontend/discourse/tests/       acceptance and integration
spec/                           requests, services, models, lib and system
```

**Structure Decision** — Core must enforce the same rules during authentication, posting, background delivery and rendering. Keep controllers thin and policies in Guardian. Use localized FormKit controls, UI Kit actions and accessible keyboard navigation. Update affected model Fields and type tests with serializer changes.

## Delivery sequence

1. **FR-001–005, 017**. Deploy additive storage and direct-login guards across all nodes before enabling conversion. Add team_accounts_enabled and team_accounts_max with beta defaults false and 10. Build admin preview, conversion and reversion services and staff logs. Preserve normal group history. Prevent deletion of a linked group until reversion.
2. **FR-006–009, 011, 015–016**. Implement role resolution and scoped endpoints before exposing group and composer controls. Batch-load team links for old posts as well as contributions. Resolve team editability independently of personal editability. Persist draft identity and invalidate stale choices. Apply disclosure checks to history, live updates and outgoing events.
3. **FR-010**. Integrate the dedicated queue with Reviewable.viewable_by, list_for and perform. Enable review controls only once the pending path, decisions and reversion cancellation are available. Preserve unrelated site moderation checks without creating a second approval of the same submission.
4. **FR-012–014**. Add manager switching, device list and push integration. Refresh application state and subscriptions on switch and return. Invalidate all affected device grants on ownership loss. Deliver shared notification counts through personal invalidation signals and authorized refetches.
5. **FR-018**. Add staff reports and run [acceptance checks](quickstart.md). Target beta 2027-02-22 and GA 2027-04-05. Change the default at GA while preserving explicit site overrides. For rollback disable delegation, revoke switches and keep login guards and admin reversion deployed. Revert active accounts before rolling back those guards.

## Complexity Tracking

No gate violations.
