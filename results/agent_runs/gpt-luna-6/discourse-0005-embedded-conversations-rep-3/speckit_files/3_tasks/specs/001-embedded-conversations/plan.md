# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

## Summary

Extend Discourse's existing article embed so a host can authenticate readers, let them comment under their forum identity, and manage its article conversations. Reuse `EmbeddableHost`, `EmbedController`, `TopicEmbed`, normal post creation/revision, category visibility checks, and existing moderation/history mechanisms. Add host-scoped reader identity and short-lived embed sessions, team-scoped host management and moderation, bounded feed polling/import, privacy-safe reporting, and default-off site settings. Feed and article retrieval continue through validated outbound HTTP; private-network retrieval is an explicitly scoped host capability.

## Technical Context

**Language/Version**: Ruby and JavaScript/Ember as pinned by this Discourse checkout; TypeScript for platform-level frontend APIs where appropriate.

**Primary Dependencies**: Rails application stack, Active Record, PostgreSQL, Redis, Sidekiq scheduled/background jobs, Discourse Guardian/PostCreator/TopicEmbed, existing admin UI and UI-kit.

**Storage**: PostgreSQL for host configuration, host-reader links, and latest feed-check diagnostics; Redis for existing queues/caches. No new external datastore is required.

**Testing**: RSpec via `bin/rspec`; QUnit via `bin/qunit`; browser/system coverage using the repository's existing helpers. Cover credential verification/linking, access filtering, host-scoped moderation, feed parsing/import, reporting privacy, and embed flows.

**Target Platform**: Self-hosted and hosted Discourse web application, including browsers that block third-party cookies.

**Project Type**: Existing full-stack Rails/Ember web application.

**Performance Goals**: Preserve the spec goals: comment page p95 below 300 ms at 40,000 views/minute for a front-page article; successful comments visible to their author within 2 seconds; eligible feed content available within 15 minutes. Cache only responses whose authorization context is safe; restricted content must not leak across readers.

**Constraints**: Feature default-off; current embeds remain compatible. Category read permissions remain authoritative. No email/IP disclosure in host team views or exports. Reader credentials are host-bound, signed, expiry-checked, and capped at the configured lifetime. Feed body limit 5 MB and 100 new entries per check. Host-private network access must be explicitly opted into and validated per destination/redirect/asset. Preserve normal post validation, rate limiting, spam and watched-word protections.

**Scale/Scope**: Extends core embed endpoints and admin host management, adds host/team/reader identity and feed-check data, a scheduled import path, scoped moderation/reporting, and host integration guidance. The external WordPress plugin is not present in this checkout; its integration uses the documented host credential and embed contract.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the uncustomized template placeholders, so it defines no ratified principles, constraints, or governance gates. There are no constitution-derived violations to waive. The design follows the active repository instructions: use existing Discourse layers and conventions, preserve Guardian authorization and standard post protections, use `FinalDestination` for outbound requests, avoid exposing sensitive identity data, and keep plugin integration behind a stable core contract.

**Gate status**: PASS — no project-specific constitution gates are defined; the repository security and architecture constraints above are reflected in the design.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── embedded-conversations.md
```

### Source Code (repository root)

```text
app/
├── controllers/                 # embed, host management, reporting/session endpoints
├── jobs/scheduled/              # host feed polling
├── models/                      # EmbeddableHost extensions and host-reader mapping
├── serializers/                 # host and feed status response shaping
└── services/                    # credential exchange, host policy, feed import/reporting
config/
├── routes.rb                    # embed and host management/report routes
└── site_settings.yml            # default-off and administrator limits
db/migrate/                      # host settings, host-reader identity, feed diagnostics
frontend/discourse/admin/        # host team management and reporting UI
frontend/discourse/app/          # embedded reader identity/comment experience
lib/guardian/                    # topic-scoped host-team moderation authorization
spec/                            # model, request, service, job, and system coverage
```

**Structure Decision**: This is a core Discourse feature, not a standalone service or plugin. Extend existing `EmbeddableHost`, `EmbedController`, and `TopicEmbed` flows. Put credential, feed, and reporting rules in focused service objects; keep persistence in Active Record models and asynchronous polling in scheduled jobs. Add host-team access at the existing Guardian/reviewable authorization seams so it applies only to topics associated with that host.

## Implementation Design

1. **Host configuration and identity**: Extend the existing host record with optional team group, sign-in URL, commenting switch, feed configuration, intranet opt-in, and key rotation metadata. Generate an asymmetric signing keypair, reveal the private key once, and persist only public verification keys. Add a nullable host FK to `TopicEmbed` for stable ownership/reporting, and a unique host-reader mapping `(host_id, external_reader_id) -> user_id`; use a distributed lock for concurrent first credential exchanges, verified-email matching, and account creation. Do not persist host email in this mapping.
2. **Embedded authentication and comments**: Verify host-bound signed assertions and issue a short-lived Discourse-signed embed session token independently of the host key. Transfer credentials to the iframe with a validated `postMessage` origin and exchange them server-side; send the resulting token with embed requests instead of relying on third-party cookies. Resolve the token to the mapped forum user for each request, then apply category visibility through Guardian. Submit comments through the standard post creation path with a narrowly scoped host authorization for eligible article topics; retain all remaining post validations and safety controls. Render flat ordered posts and an immediate author response; preserve normal edit/delete windows.
3. **Full discussion continuation**: Provide a deliberate top-level continuation exchange that turns the embed session into the ordinary forum session for the same user, then opens the mapped topic. Do not turn embedded sessions into general forum credentials for unrelated routes.
4. **Host team administration and moderation**: Permit administrators to create hosts and assign one existing group. Permit team members/administrators to manage assigned hosts through a new authorization policy and existing admin conventions. Validate team ability to create topics in selected categories. Add topic-scoped moderation checks for host-owned conversations in the host's current destination category and include those topics in applicable flag/reviewable scopes. Revoke derived authority when the team or category assignment changes; a group assigned to another host in the same category retains authority over that other host's conversations. Do not grant global category moderator rights or staff status.
5. **Article feed ingestion**: Add a scheduled poller that checks configured RSS, Atom, or last-modified sitemap sources at the global interval. Fetch through `FinalDestination`, enforce response size, timeout, entry cap, URL host eligibility, and redirect validation, then dispatch eligible entries to a host-aware import service. Reuse `TopicEmbed` URL identity and `PostCreator`/revision paths so updates preserve discussion identity. Store only the latest bounded check status/count/excerpt on the host.
6. **Intranet handling**: Keep normal hosts on the existing destination safety policy. For explicitly marked intranet hosts, scope private-network allowances to that host's configured feed and eligible article/asset URLs, validating every URL and redirect hop and retaining payload/time limits. This boundary needs dedicated security review.
7. **Reporting and audit**: Aggregate per-article comments and 30-day active commenters from existing post/topic data; count host-reader mappings as sign-ins and record the first full-discussion continuation timestamp per mapping for continuation rate. Stream a period-filtered CSV with public profile fields, host reader ID, count, and latest time only. Record host configuration/key changes and exports with `StaffActionLogger`/UserHistory; preserve existing moderation history for moderation actions.
8. **Frontend and integration guidance**: Extend the embed UI with authenticated identity, comment/edit/delete states, restricted-category notice/count, sign-in handoff, and full-discussion action. Add host-team setup and management/report screens with translated strings and accessible UI-kit controls. Publish the signed credential claims, origin handoff, and API contract for host integrators and the separate WordPress plugin.

## Constitution Check (Post-Design)

The design remains within the repository's existing Rails/Ember architecture and uses current data, auth, post, embed, moderation, background-job, and history seams. Host-scoped permissions and the explicit intranet retrieval boundary are necessary to meet the feature requirements; neither grants broad category access or a general SSRF bypass. No project-specific constitution violations are identifiable because the constitution remains an uncustomized template.

**Post-design gate status**: PASS, subject to the focused security review of credential exchange, host-scoped moderation, and intranet fetch validation described in the design.

## Complexity Tracking

No constitution violations require justification. The new host-reader mapping, scoped session exchange, and feed-check state are the minimum separations needed to preserve host namespace, key-rotation semantics, and bounded operational status without overloading the global SSO record or general embed cache.
