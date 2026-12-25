# Implementation Plan: Moderation appeals

**Branch** Spec Kit identifier 001-moderation-appeals, detached HEAD b69b9c02e63  
**Date** 2026-12-23  
**Input** [Feature specification](spec.md)

## Summary

Build appeals in Discourse core around one immutable decision identity per DSA statement. Keep filing, review and remedy progress distinct. A private conversation serves members and verified mailboxes. Separate projections serve parties, reviewers and the public.

## Technical Context

- Ruby 4.0, Rails 8.1, Active Record, Guardian, Service::Base, Sidekiq and existing mail and notification infrastructure.
- Ember 7.3 JavaScript/Glimmer, FormKit, UI kit, SCSS and localized strings for desktop and mobile browsers. Update Fields interfaces and type tests for changed model payloads.
- PostgreSQL for durable state, Redis for verification and throttles, private upload storage for original files and captured assets.
- RSpec request, service, job and system coverage plus QUnit rendering and acceptance tests. See [validation guide](quickstart.md).
- Scope spans all historical statements and unlimited replies. Use indexed cursor pagination, preloaded associations, bounded backfill batches and streamed exports. Check query counts and EXPLAIN against multi-year fixtures. Attempt remedies immediately, bound retries to 24 hours and measure the five-day median and 14-day target separately.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md and the feature requirements. After design, pass. Core conventions, server permissions, private projections, test boundaries and incremental deployment are accounted for. No framework changes or constitutional exceptions required.

## Project Structure

### Documentation

Within specs/001-moderation-appeals/ use [research.md](research.md), [data-model.md](data-model.md), [contracts/http.md](contracts/http.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source code

| Location | Responsibility |
| --- | --- |
| config/site_settings.yml, config/routes.rb, config/locales/ | Admin configuration, routes and translations |
| db/migrate/, app/models/, app/services/dsa/, lib/dsa/ | Additive schema, decision capture, backfill and case commands |
| lib/guardian/, app/controllers/, app/serializers/, app/views/ | Scope access, expose distinct read models and render downloads |
| app/jobs/regular/, app/jobs/scheduled/, app/mailers/ | Applications, delivery and recovery |
| frontend/discourse/app/routes/, frontend/discourse/app/components/, frontend/discourse/admin/, app/assets/stylesheets/ | Case layout, notice action, review queue, admin and register |
| spec/, frontend/discourse/tests/ | Backend, system and frontend regression coverage |

## Integration sequence

### Availability and intake (FR-01–05)

Add admin-only settings for enabled (false, requires dsa_reporting_enabled), group (moderators), category routing and publication (both true), window (180 days minimum and default). Validate server-side and guard dependent settings. Restrict beta availability to hosted partners on 8 February 2027, expand on 6 April 2027 and prompt eligible admins with dsa_moderation_appeal_email configured while off. Never auto-enable. Complete reference reconciliation before exposure. On disable preserve records, finish committed remedies and revert messages to email.

Capture source context before Reviewable performs a destructive action. Link deferred suspension, silence, hidden, removed, deletion and notice deliveries to the committed decision and include reference, deadline and case link when eligible. Preserve fallback for chat and unsupported paths. Add No action to notice PMs as described in research. Never infer a decision from the latest action on a user.

### Participation and restricted sessions (FR-06–13)

Use the [HTTP contract](contracts/http.md) for entry, case views and commands. Provide a dedicated appeals layout with language negotiation for anonymous visitors and site fallback. Reuse composer formatting and quotes with case drafts. Cook and sanitize server-side. Resolve relative and canonical local post URLs including topic-first-post links against historical records including recoverable hidden and deleted content. Check original visibility for unrelated private topics and exclude PMs and staff notes. Store immutable cards and team-safe author labels. Use existing safe preview handling for external links with plain-link fallback. Strip identity-bearing metadata and use team attribution in messages, notifications, evidence, download and author details.

Share a live eligibility predicate across password, email code, passkey, social callback and current-user resolution. Preserve normal session lifetime. In ApplicationController allow only appeals shell, scoped case actions, own appeal notifications, necessary assets and logout for suspended sessions. Redirect other HTML to My appeals and deny other data requests. Suppress ordinary preload data, MessageBus subscriptions, API access and generic uploads or drafts. Never let mailbox grants expand a restricted account session. Reevaluate suspension and eligibility on every request, revoke restricted access when no window or pending appeal remains, and restore normal navigation immediately on expiry or lifting. Clear grants and session on logout.

### Review and execution (FR-14–19)

Resolve original category moderation groups including flagged-post sanctions. Fall back to configured group when disabled, absent or without an independent member. Reevaluate on membership changes and writes. Keep unstaffed cases pending for admin reassignment. Use Guardian scopes and transactional services for the [state transitions](data-model.md). Show all internal history only in Review → Appeals. Add admin profile links and StaffActionLogger entries for assignment changes, decisions and application with actor, reference, time and effect.

Uphold records a successful no-op. Use Post#unhide!, PostDestroyer#recover and optional Post#hide! for post remedies. Use UserSuspender.unsuspend and UserSilencer.unsilence or update the matching active end and reschedule expiry. Run as system with reviewer audit context. For deletion record reversal and send one registration invitation. For No action create a linked review item with a staff-only appeal link. Dispatch immediately after resolution commit with durable retry and admin failure visibility. Notify every party of reason and outcome independently of application retries. Send member reply notifications and hourly coalesced email to accountless parties.

### Reporting and release (FR-20–21)

Build the dashboard, CSV and public register from the same decision-left-join-appeal relation with explicit safe columns. Apply publication checks before public retrieval. Verify cohort math and partner metrics in quickstart. Roll back exposure via settings without dropping data or renumbering references. Monitor unresolved provenance, unassigned age, failed applications and delivery backlog without recording case text in operational logs.
