# Implementation Plan: Embedded Conversations

**Feature** `001-embedded-conversations` · **Checkout** detached HEAD · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Extend core article embedding so an authenticated publisher reader can read and post under their forum identity with third-party cookies blocked. Make the persisted article-to-host association the common boundary for sign-in, moderation, reporting and feed imports. Roll out behind a default-off site setting and explicit team assignment. Keep public article reads fast by sharing the reader-neutral render and checking access before returning replies.

## Technical Context

| Area | Choice or constraint |
| --- | --- |
| Runtime | Core Ruby 4.0.7, Rails components 8.1.4.1, PostgreSQL, Redis and Sidekiq 7.3.10. Use the locked JWT dependency and existing XML/HTML processing. |
| Browser | Existing vanilla JS publisher loader, Rails embed layout/ERB, embedded application JS and SCSS. Ember/Glimmer, FormKit, ui-kit and translated labels for admin and team pages. Use the repository's pnpm toolchain. |
| Platform and scale | Self-hosted and hosted forums, public and explicitly approved intranet publishers, four beta partners. Support blocked third-party storage. 40,000 article views/minute, p95 under 300 ms and at most one shared page render/minute for a repeated public article. |
| Verification | Request, model, job, service and system RSpec, QUnit for UI and bridge behavior, real cross-site browser trials and a staging load test. |
| Operational limits | Default assertion age 24 hours (max 168), previous key grace one hour, default poll 15 minutes (min 5), feed max 5 MB and 100 new entries/check. Default comment trust threshold 0. |

## Constitution Check

**Before research:** Pass. `.specify/memory/constitution.md` contains an unratified template with no operative principles. Apply the repository's AGENTS.md gates for core structure, authorization, input validation, migrations, UI and tests.

**After design:** Pass. The design keeps Rails/Ember entry points, uses dedicated scoped Guardian checks, service boundaries, verified outbound connections and additive database changes. It requires no JSON:API Kit framework change. Implementation must load the appropriate migration, service, frontend, settings and testing guidance when editing those files. No constitutional exceptions.

## Project Structure

| Repository location | Planned work |
| --- | --- |
| `config/routes.rb`, `config/site_settings.yml`, `config/locales/` | Reader and host routes, settings, server/client translations, GA notice. |
| `app/models/embeddable_host.rb`, `app/models/topic_embed.rb`, `db/migrate/`, `db/post_migrate/` | Add configuration and durable ownership, constrained links, analytics and feed state; batch legacy reconciliation. |
| `app/controllers/embed_controller.rb`, `app/controllers/admin/embeddable_hosts_controller.rb`, `app/services/`, `lib/guardian/` | Preserve legacy routes; add separate scoped reader and team controllers with explicit authentication, authorization and field projections. |
| `lib/new_post_manager.rb`, `lib/post_creator.rb`, `app/models/reviewable_flagged_post.rb`, `app/services/staff_action_logger.rb` | Thread reply policy through moderation and creation, scope queue and actions, log the actual actor. |
| `app/jobs/scheduled/`, `app/jobs/regular/`, `lib/topic_retriever.rb`, `lib/final_destination/` | Due-host dispatch, bounded retrieval, shared import coordination, image handling and retry. |
| `public/javascripts/embed.js`, `frontend/discourse/scripts/js/embed-application.js`, `app/views/embed/`, `app/assets/stylesheets/embed.scss` | Origin-checked identity exchange, accessible Markdown composer, teaser, ordered updates and explicit top-level handoff. |
| `frontend/discourse/admin/`, `frontend/discourse/app/`, `spec/`, `frontend/discourse/tests/` | Extend admin Embedding, add the team-facing route and menu, review UI and regression coverage. Update frontend Fields/type tests alongside changed model serializers. |

The design artifacts here are [research.md](research.md), [data-model.md](data-model.md), the [reader](contracts/reader.md), [management](contracts/management.md) and [feed](contracts/feed.md) contracts, and [quickstart.md](quickstart.md).

## Implementation sequence and release gates

1. **Establish ownership and opt-in (FR-008, 018).** Ship additive nullable fields and constrained records before enabling readers or jobs. Backfill unique host matches in batches; require reconciliation for ambiguous legacy URLs. Set `embed_conversations_enabled=false`, `embed_reader_token_max_age_hours=24`, `embed_feed_poll_minutes=15`, `embed_comment_box_min_trust_level=0`. Keep old URLs, read-only hosts and styling functional on mixed-version deploys.
2. **Deliver both P1 reader stories (FR-001–007, 010).** Build the host-scoped identity exchange, one-time continuation, proof for unapproved email issuers and rotation. Implement view/teaser and narrow create-reply permission, followed by edit/delete and author refresh. Test the two-reader restricted case before enabling caching. Keep scoped signing keys encrypted, redact credentials from routine observability and restrict avatar fetches to authorized destinations.
3. **Delegate by article (FR-008–011, 015–017).** Add admin assignment followed by host settings, user-menu discovery and team controls. Start recording successful views, continuations and embedded postings before beta. Implement queue filtering and action execution from the same ownership relation. Deliver scoped reporting/export with audit records.
4. **Import before first view (FR-012–014).** Provision operator network grants, then enable the dispatcher, parsers, persistent backlog and diagnostics. Share article locking and ownership checks with on-demand imports. First successful import chooses the destination. Later checks revise the opener.
5. **Partner rollout (FR-019, SC-001–006).** Publish Node and Python examples and a common interoperability fixture; coordinate the PHP example and WordPress checkbox in WP Discourse. Exercise the validation guide with Meridian Press, Northwind Robotics, Fieldnote Learning and Larkspur Studios. Review conversion weekly from 15 February 2027 through planned GA on 29 March 2027 (3.7), targeting 8% unique signed-in viewers posting per host. Show 3.1% historical click-through-to-post separately. Compare embedding support ticket totals for two full quarters after GA against the two before beta, targeting a 50% reduction. Record partner consent/readiness and performance measurements before GA notice activation. Turning off the site flag stops the new flows and new poll work without undoing forum posts or accounts.

## Complexity Tracking

No exceptions requiring justification.
