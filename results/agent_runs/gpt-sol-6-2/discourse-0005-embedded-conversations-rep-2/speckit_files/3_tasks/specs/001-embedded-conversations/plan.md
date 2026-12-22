# Implementation Plan for Embedded Conversations

**Feature** `001-embedded-conversations` · **Checkout** detached at `b69b9c02e63` · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Extend the existing core article iframe with host-scoped publisher sign-in, replies, and a first-party forum handoff. Persist each article's originating host so team administration, moderation, importing, and reports share the same authorization boundary. Keep forum topics, posts, reviewables, and users as the systems of record.

## Technical Context

- **Language and runtime** Ruby 4.0, Rails 8, JavaScript, Ember/Glimmer, ERB, SCSS. Use the Node and pnpm versions declared in `package.json`.
- **Primary dependencies** ActiveRecord, PostgreSQL, Redis, Sidekiq, existing forum authentication, Guardian, PostCreator, TopicView, PrettyText, reviewables and FinalDestination.
- **Storage** PostgreSQL for durable ownership, identity, feed state and participation. Redis for short-lived continuation, replay protection, coordination and anonymous render caching.
- **Testing** `bin/rspec` for models, jobs, requests and browser system tests, `bin/qunit` for Ember behavior and `bin/lint --fix` on changed implementation files before handoff.
- **Platform and scope** Core Discourse Rails/Ember web application, publisher pages using the existing iframe loader, and self-hosted deployments with administrator-approved private feeds.
- **Performance** 40,000 public views/minute at under 300 ms p95, at most one fresh public render per article per minute in steady state. Measure authenticated rendering against the same latency target. Default feed interval 15 minutes, minimum 5 minutes, 5 MB input and 100 entries per check.

## Constitution Check

The constitution is an unfilled template. Applicable gates come from the repository's agent guide and feature specification.

| Gate | Before research | After design |
| --- | --- | --- |
| Core conventions and API ownership | Use existing Rails and Ember entry points | Preserve the current embed interfaces and use core services and presenters. No JSON:API Kit changes required. |
| Authorization and privacy | Require current forum access and host scope | Recheck Guardian and host assignment at each protected action. Cache only anonymous output and publish a field-level report allowlist. |
| Network safety | Preserve destination and transport controls | Validate destinations through the fetch chain and align private allowances with administrator-approved scope. |
| Compatibility and validation | Preserve default read-only behavior | Use opt-in settings, additive schema, deterministic legacy attribution, and the validation matrix in the quickstart. |

## Project Structure

```text
specs/001-embedded-conversations/
  plan.md
  research.md
  data-model.md
  quickstart.md
  contracts/
    embedding.md
app/controllers/                 # iframe, reader operations, team and admin actions
app/models/                      # EmbeddableHost, TopicEmbed and new persisted records
app/services/                    # identity, publication, policy and reporting orchestration
app/jobs/{regular,scheduled}/    # article retrieval and due feed polling
app/views/embed/                 # server-rendered iframe shells and comments
app/assets/stylesheets/embed.scss
lib/                             # Guardian and outbound-fetch integration
public/javascripts/embed.js
frontend/discourse/scripts/js/embed-application.js
frontend/discourse/{app,admin}/  # team area and existing Admin Embedding UI
config/{routes.rb,site_settings.yml,locales/}
db/{migrate,post_migrate}/
spec/{requests,models,services,jobs,system}/
frontend/discourse/tests/
docs/developer-guides/           # publisher integration documentation
```

Use the existing server-rendered comments iframe for the new reader experience and the existing Admin Embedding area for staff settings and host assignment. Build the team area with core UI Kit and FormKit under authenticated forum routes. Use translatable sentence-case strings in the iframe and team UI. Apply the repository's migration, settings, services, frontend and test guidance during implementation.

## Design and delivery order

1. Add the disabled global setting in Admin Embedding, with admin settings for minimum reply trust level (default 0), assertion lifetime ceiling (default 24 hours, maximum 168), and feed interval (default 15 minutes, minimum 5). Add host, article and identity storage. Use safe legacy attribution and make the feature rollback path disabling the setting while retaining durable records. Introduce keys, reader resolution and session/continuation services behind the flag.
2. Implement the reader path, with separate anonymous and authenticated representations, current visibility checks, scoped reply/edit/delete and existing flag/review behavior. Deliver existing embed option compatibility and browser-level cookie-blocking verification.
3. Add staff assignment and team host management. Route embedded article moderation through native actions with a fresh host/read policy and explicit permitted actions. Introduce host-scoped reports and staff audit events.
4. Add due polling and bounded fetch/parse/import jobs, diagnostics and administrator-owned intranet permissions. Use a common import path for first visits and feeds.
5. Document publisher integration with Node, PHP and Python examples. Target four partners on 2027-02-15 with weekly calls and Discourse 3.7 GA on 2027-03-29 with an admin notice for sites with existing hosts. Coordinate the WordPress integration separately.

The [research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/embedding.md) and [validation guide](quickstart.md) define the Phase 1 design. Use the quickstart to track conversion, support volume, feed timeliness and performance against all five success criteria.
