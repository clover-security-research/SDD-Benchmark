# Implementation Plan: Embedded Conversations

**Branch** `001-embedded-conversations` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-23 | **Spec** [spec.md](spec.md)

**Input** [Embedded Conversations requirements](spec.md)

## Summary

Extend core article embeds with publisher identity, scoped participation and group-operated desks. Keep article ownership independent of category. Share existing import, posting and review pipelines. Ship the three P1 journeys together before adding feed polling and reporting.

## Technical Context

- **Language/Version** Ruby 4.0, Rails 8.1, JavaScript, Ember 7.3, ERB and SCSS.
- **Primary dependencies** Guardian, Service::Base, jwt, Sidekiq, Nokogiri, FinalDestination, FormKit and UI kit.
- **Storage** PostgreSQL for durable ownership and activity, site-scoped Redis for ephemeral grants, locks and fragments.
- **Testing** RSpec request, service, job and system specs, QUnit and browser load measurements.
- **Target platform and project type** Existing Discourse web application, cross-origin article frames and first-party forum tabs.
- **Performance goals** 40,000 views/minute, p95 below 300 ms to displayed comments, at most one anonymous render per article per minute. Healthy in-limit imports within 15 minutes by default.
- **Constraints and scope** Four partner desks, blocked third-party cookies, immediate permission changes, zero private profile disclosure. Publisher verification, subscriber sync and approved network infrastructure are operator dependencies. WordPress delivery, historical crawling and extra interactions remain outside core scope.

## Constitution Check

Pre-research PASS. The checked-in constitution is an unratified placeholder with no operative gates. Apply AGENTS.md and the spec. Core extensions use existing frameworks, server authorization, protected writes, bounded retrieval and localized UI. No JSON:API Kit changes.

Post-design PASS. The contracts partition anonymous, reader, team and admin access. The model covers concurrent creation, revocation and audit. The validation guide maps to all seven outcomes. These are design checks. Runtime acceptance remains pending.

## Project Structure

### Documentation (this feature)

- [research.md](research.md) records Phase 0 decisions and alternatives.
- [data-model.md](data-model.md), [contracts/embedding.md](contracts/embedding.md) and [quickstart.md](quickstart.md) define Phase 1.

### Source Code (repository root)

| Area | Existing or proposed integration |
| --- | --- |
| Configuration | config/site_settings.yml, config/locales/, config/routes.rb, app/controllers/admin/embeddable_hosts_controller.rb and frontend/discourse/admin/components/admin-embedding-host-form.gjs |
| Data and policy | db/migrate/, app/models/, lib/guardian/, app/services/embedded_conversations/ |
| Frame | public/javascripts/embed.js, frontend/discourse/scripts/js/embed-application.js, app/views/embed/, app/controllers/embed_controller.rb and separate app/controllers/embedded_conversations/ |
| Desk | frontend/discourse/app/ routes, user menu and components, app/serializers/ |
| Import | app/jobs/scheduled/, app/jobs/regular/, app/models/topic_embed.rb |
| Coverage and guidance | spec/requests/, spec/services/, spec/jobs/, spec/system/, frontend/discourse/tests/ and docs/developer-guides/ |

**Structure decision** — Keep the lightweight frame and use Ember for first-party management. Use translated sentence-case strings, escaped status text, accessible focus and live errors, FormKit and UI kit for desk forms. Update corresponding model Fields and type tests with serializer changes.

## Delivery design

1. **Foundation and desks (FR-01–02, 09–11, 17).** Add nullable ownership and indexed tables additively. Batch-resolve existing links only where unambiguous. Keep legacy rendering for unassigned hosts. Add admin settings, assignment and notice, then reuse host services from a member route outside the admin namespace. Recheck membership and category grants inside saves.
2. **Reader journey (FR-03–08, 18).** Introduce neutral frame bootstrap, identity exchange, account confirmation and exact-topic continuation. Route reads, status polling, refreshed lists and writes through one article resolver. Render cooked posts in post order. Keep drafts on refusal. Publish tested Node, PHP and Python signing examples with the options in the contract.
3. **Moderation (FR-12, 17).** Scope review queries and action checks by persisted owner and current readability. Extend Reviewable actions_for, perform and target checks only for allowed decisions. Use existing post moderation and TopicStatusUpdater, retain staff paths, write staff and review history and attribute reader notices to “the moderators”.
4. **Feeds (FR-13–14).** Dispatch due hosts every minute with per-host exclusion. Budget one minute of the configured interval for dispatch and processing by scheduling ahead of the completion deadline. Recheck feature, assignment and configuration version before work and commit. Bound retries and preserve pending work. Monitor oldest due age and completion latency.
5. **Measurement (FR-15–17).** Aggregate scoped posts and distinct account events separately. Preload public fields, stream bounded CSV batches and log downloads through StaffActionLogger. Inspect query plans on representative data.

For SC-03, check current anonymous visibility before Redis lookup. Key by site, owner, article and visibility generation. Cache one locale-neutral public body for 60 seconds with a distributed single producer and a render timestamp. Coalesce misses. Invalidate unsafe fragments immediately on visibility, hiding or deletion changes and serve a fresh scoped data projection without regenerating the fragment until the window ends. Never cache personalized HTML, counts for excluded readers or authorization decisions at shared proxies.

Target beta 15 February 2027 and GA 29 March 2027 in 3.7. Gate rollout on [validation](quickstart.md). At GA notify admins with existing hosts once and link to assignment. Roll back via the master switch, invalidate grants, stop queued work and retain topics and read protections. Keep schema compatible with old workers during deployment.
