# Implementation Plan: Team Accounts

**Branch**: Spec Kit feature 001-team-accounts, checkout detached at b69b9c02e63  
**Date**: 2026-12-23  
**Spec**: [Team Accounts](spec.md)

## Summary

Convert an existing user in place and make its group the source of delegated rights. Keep the authenticated person separate from the effective account throughout posting, review, session handling and delivery. Store private contribution history separately from public authorship. See [research](research.md), [data model](data-model.md), [HTTP and client contracts](contracts/http.md) and [validation](quickstart.md).

## Technical Context

| Area | Choice |
|---|---|
| Language and platform | Ruby 4.0, Rails 8.1, JavaScript/Glimmer on Ember 7.3, TypeScript model contracts, SCSS. Discourse web, mobile web, API and coordinated DiscourseHub client. |
| Dependencies | Core Guardian, Service::Base, Active Record, Rails serializers, Sidekiq, MessageBus, UI Kit and FormKit. No new framework. |
| Storage | Per-site PostgreSQL for durable state. Redis for existing jobs, invalidations and rate limits. |
| Testing | RSpec request, service, job, concurrency and system specs, QUnit acceptance and component tests, model type checks, partner Hub trials. |
| Performance | Batch roster checks and contributor preloads per page. Keep query count independent of post and member count. Page notifications and activity. Compare query counts and EXPLAIN plans at pilot scale. |
| Constraints and scale | Ten active teams by default, no writer cap, 140-member pilot. Immediate authorization checks, shared limits, no historical author rewrite. Exclude chat, custom roles and changes to anonymous mode or impersonation. |

## Constitution Check

Before research, pass. The constitution contains unratified placeholders only. Apply AGENTS.md conventions to the design. After design, pass. Core services, Guardian, scoped serializers and existing frontend primitives fit those conventions. No JSON:API Kit changes, new dependencies or governance exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/http.md
└── quickstart.md
```

### Source Code (repository root)

```text
config/                     routes, site settings, locales and event registration
db/migrate/                 additive schema and indexes
app/models/                 conversion, contribution, proposal, session and report records
app/services/team_accounts/ validated lifecycle, publication and decision operations
app/controllers/            admin, group, post, switch and notification endpoints
app/serializers/             filtered post, revision, session and group output
app/jobs/regular/            mail, push and webhook delivery
lib/guardian/                actor, roster and resource policies
lib/auth/                    credential and switched request resolution
lib/                         post pipeline and staff logging
frontend/discourse/app/      composer, group routes, menu, session banner and model fields
frontend/discourse/tests/    QUnit and model contract coverage
spec/                        server and browser verification
```

**Structure decision.** Implement in core because authentication, post creation and recipient filtering must enforce the same context across entry points. Keep controllers thin. Use localized sentence case, accessible UI Kit controls, FormKit forms and BEM styling. Update affected Fields interfaces and type tests with serializer changes.

## Delivery sequence

1. **Conversion and authority (FR-001–007, 020).** Add team_accounts_enabled and max_team_accounts. Install additive tables and authentication guards before exposing conversion. Admin account page shows preserved identity, sign-in consequences, group selector or suggested username-team, category selector and confirmation. Warn about open enrollment, team staff privileges, roster exposure and PM previews. Retain group staffing controls. Block credential restoration and independent access even while disabled. Follow lifecycle locks and audit rules in the data model.
2. **Publishing (FR-008–013).** Resolve role before computing team Guardian permissions. Permit topic/reply affordances when a configured team can post where the person cannot. Do not expand personal read access. Show Me and eligible avatars, store choice per site/person/topic locally and revalidate on load. New topics start personal. Categories constrain discovery only. Restrict delegated payload to forum creation and team-owned edits. Preserve team locks, rate limits, slow mode and grace. Route writer creations through review when enabled. Managers bypass team review. Keep ordinary site rules. Expose pending decisions to managers and staff through group Team tab.
3. **Switching and delivery (FR-014–017).** Resolve live switch before constructing current user and Guardian. Keep normal lifetime and renewal. Allow full team privileges including PMs, staff tools and preferences while preserving credential restrictions. Show “You are working as @Support — Switch back” globally with actual username. Refresh live subscriptions on identity and role changes. Personal Team menu combines unread totals, labels sources and shares reads. PM links require independent access or explicit manager switch. Recheck delivery eligibility in queued jobs and on changes to group addresses.
4. **Attribution and reporting (FR-018–021).** Persist actors before events across interactive, switched, integration and delayed creation. Render “written by @alice” and avatar only under contract rules. Group Team tab separates owners and other writers, shows settings and filters activity before pagination. Add admin reports using Monday UTC publication weeks. Count published forum contributions excluding deleted posts, bucket each team by distinct original writers that week and divide bucket volume by all team volume that week. Show denominator and empty state for zero volume. Report current review-enabled percentage among active conversions and median approved decision time minus submission time for approvals in range. Exclude rejections and cancellations. No per-manager breakdown.

## Rollout and fallback

Deploy schema and compatible workers first. Keep beta off by default for 2027-02-22. Validate all four partner sites and native client parity before changing the default to on for 2027-04-05, preserving explicit overrides. Disable delegated use on regressions, retain authentication blocks and admin reversion, and drain old workers before deployment. Never roll back to code unaware of active conversions. Track July outcomes in [quickstart](quickstart.md).
