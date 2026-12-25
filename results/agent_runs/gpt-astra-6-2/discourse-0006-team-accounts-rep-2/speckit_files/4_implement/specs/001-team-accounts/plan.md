# Implementation Plan: Team Accounts

**Spec Kit feature** `001-team-accounts` · **Checkout** detached HEAD · **Date** 2026-12-23 · [Feature specification](spec.md)

## Summary

Convert a staffed identity in place and use its existing Discourse permissions, history and presentation. Authenticate the person first, then authorize each delegated operation against the live backing group. Writers get scoped publication, editing and notification operations. Owners can additionally enter a revocable team session. Retain the person responsible at publication, revision, review and switch boundaries.

## Technical context

Discourse core is a Rails 8.1 application on Ruby 4.0 with PostgreSQL, Redis, Sidekiq, MessageBus and an Ember 7.3 frontend using JavaScript/Glimmer and TypeScript. Use existing Rails JSON controllers, Guardian, Service::Base, serializers, Ember routes, FormKit and ui-kit. Keep model Fields and type tests synchronized with serializer changes. Validate through RSpec, QUnit, browser system tests and a DiscourseHub device acceptance run. The Hub integration surface in this repository is the server and mobile web UI.

The default maximum is ten active teams per site. Support the 140-member partner without a per-team roster limit. Keep post streams free of per-post credit queries, paginate team feeds and avoid per-member notification copies. Measure SQL query counts with varied roster and stream sizes. No numerical latency target is specified.

## Constitution check

**Before research:** Pass. The supplied constitution is an unratified template with no operative principles. AGENTS.md supplies the engineering gates: use existing core mechanisms, enforce server-side authorization, keep controllers thin, follow migration and frontend conventions, and validate changed paths.

**After design:** Pass. The contract assigns Guardian checks to each delegated read and write, uses existing group/review/session primitives and keeps migrations additive. No JSON:API Kit change or new dependency is required. Implementation must load the applicable migration, service, site-setting, UI and test authoring skills. No gate exceptions.

## Project structure

| Repository location | Planned responsibility |
|---|---|
| config/routes.rb, config/site_settings.yml, config/locales/ | Admin lifecycle, session and group routes, beta availability, cap, translated controls and errors |
| db/migrate/, app/models/, app/services/ | Link, credits and review state; conversion/reversion, role transitions and switch services |
| app/controllers/, app/serializers/, lib/guardian/, lib/auth/ | Credential resolution, restricted operations, scoped API projections and identity state |
| lib/new_post_manager.rb, lib/post_creator.rb, lib/post_revisor.rb | Effective author, queue decision, immutable original credit and revision credit |
| app/services/, app/jobs/, app/models/concerns/reports/ | Mail/push, invalidation, aggregate product reports |
| frontend/discourse/admin/, frontend/discourse/app/, frontend/discourse/type-tests/ | Admin user subpage, group Team tab, composer, user menu, switch indicator and types |
| spec/, frontend/discourse/tests/ | Request, service, model, system and QUnit coverage |

Planning documents under specs/001-team-accounts are [research.md](research.md), [data-model.md](data-model.md), [contracts/team-accounts.md](contracts/team-accounts.md) and [quickstart.md](quickstart.md).

## Integration sequence

1. **Lifecycle and authority (FR-001–005, FR-016).** Add team link and settings, then transactional admin services. Lock before checking site capacity. Preserve memberships, staff status and profile. Exclude system/anonymous identities and automatic staffing groups. Replace primary email, remove old login aliases, password, second factors and passkeys, invalidate tokens and revoke all existing sessions and connected grants on conversion. Block password, email, social, passkey and DiscourseConnect issuance before account mutation and at final sign-in. Block unbound API identity selection. Preserve enforcement even when rollout is disabled. Revert to a unique new email, leave password unset, deliver a single reset after commit and end delegation. Use existing group joining, domain admission and ownership machinery.
2. **Publishing and editing (FR-006–010, FR-014).** Add explicit team selection to composer and API. Resolve membership before API retry memoization and key that cache by person and link. Pass the team through the normal post creation and revision pipeline for counters, notifications, closed-topic checks, rate limits and slow mode. Limit supplied parameters to the delegated action. Persist credit before events. Route review-enabled writer submissions to restricted Reviewable records; the queue contains no published topic or post. Recheck team posting authority at approval and credit the original submitter even after staffing changes. Serialize terminal transitions; schedule events/jobs after successful commit. Keep existing site moderation checks applicable. Managers bypass the team review requirement. Published edits use normal team lock/window/grace rules.
3. **Switching (FR-011–012).** Keep delegation separate from impersonation and anonymous mode. Bind identity on browser token issuance/rotation and both Hub key authorization paths. Recheck manager ownership, link, credential and feature state on each authenticated request and at push delivery. Revoke affected grants on demotion/removal; close active subscriptions and clear account-scoped caches on switch/return. Keep ordinary expiry and remember-me semantics. Validate both the mobile web handoff and actual push receipt on Hub.
4. **Group, notification and credit surfaces (FR-004, FR-013–015).** Scope Team tab and recent posts to the viewing Guardian, retaining roster visibility independently of management controls. Include post visibility and group/member-list permissions before exposing contributor details in JSON, HTML or events. Reuse Notification.read with the team recipient, send refresh hints to eligible clients and fetch state under current membership. Resolve group incoming address at send time. A writer's PM excerpt confers no PM access.
5. **Reporting and rollout (FR-016–017, SC-001–004).** Log lifecycle and review-setting changes in staff history; retain existing group audit events. Report published credited posts per UTC week. Bucket teams by distinct original writers during the week and divide each bucket's post count by all credited posts that week. Report active review-enabled teams divided by active teams, and median approved_at minus submitted_at over approvals in the reporting interval. Show no data for empty denominators. Keep beta default off for February 22, 2027 partner enrollment. Change default to on at April 5 GA, preserving explicit overrides. By July 1 evaluate the four named beta partners' survey responses against 60% and compare June tickets with half the 2026 monthly average (the specification describes a monthly average of 186, giving a threshold of 93 tickets). Run the profile, Hub shift and review acceptance checks before rollout.
