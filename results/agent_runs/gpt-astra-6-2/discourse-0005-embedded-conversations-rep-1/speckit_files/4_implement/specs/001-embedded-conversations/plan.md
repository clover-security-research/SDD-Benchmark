# Implementation Plan: Embedded Conversations

**Feature identifier** `001-embedded-conversations` · **Checkout** detached HEAD · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Extend the core article embed with a cookie-independent reader session, article-bound comment actions and a first-party continuation flow. Attribute each discussion to its publisher host so desk configuration, moderation, feed discovery and reporting can follow the article throughout its lifetime.

## Technical Context

| Area | Design |
| --- | --- |
| Application | Core Discourse web application. Ruby 4.0.7, Rails 8.1, Active Record, PostgreSQL, Redis and Sidekiq from the checkout. |
| Clients | Keep the lightweight ERB/JavaScript iframe and publisher loader. Use Ember/Glimmer, FormKit, translated strings and existing admin UI primitives for forum management. Support current browsers with third-party cookies blocked. |
| Dependencies | Existing JWT library, Guardian, TopicView, post pipeline, TopicEmbed, FinalDestination, existing XML parsing and job infrastructure. No new application service. |
| Validation | RSpec request/model/job and system specs, QUnit, pnpm and bin/lint. Browser, load and partner checks in [quickstart.md](quickstart.md). |
| Scale | Four beta partners, including a 14-desk publisher. At 40,000 article views/minute target p95 below 300 ms and at most one shared list render per unchanged public article per minute. |
| Limits | Flat Markdown replies, 5 MB feeds, at most 100 new entries/check. Operator-approved destinations only for private network imports. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained an unratified template with no operative principles. The applicable repository gates are core conventions in AGENTS.md, scoped Guardian authorization, validated outbound HTTP and compatibility with existing embeds. The work fits the existing application and requires no JSON:API Kit changes.

After design, all four gates pass at the planning stage. Reader and desk operations resolve the persisted host before authorization, each network consumer has a defined policy, and legacy hosts default to read-only. The validation guide covers the runtime gates for release.

## Project Structure

The feature directory contains this plan, [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md). Task generation is a separate step.

| Repository location | Planned responsibility |
| --- | --- |
| config/routes.rb, config/site_settings.yml, config/locales/ | Routes, Embedding settings and localized controls, errors and notices |
| app/models/, db/migrate/, db/post_migrate/ | Host policy, attribution, identity links, feed state and activity. Add nullable references before batched attribution. |
| app/controllers/, app/services/, app/serializers/, lib/guardian/ | Dedicated reader and desk controllers, Service::Base operations, narrow projections and authorization |
| app/views/embed/, public/javascripts/embed.js, frontend/discourse/scripts/js/embed-application.js, app/assets/stylesheets/embed.scss | Existing iframe shell, handshake, ordered list and composer |
| frontend/discourse/admin/, frontend/discourse/app/ | Extend Embedding admin assignment, share host controls with the authenticated team route, add user-menu entry |
| app/jobs/scheduled/, app/jobs/regular/, app/models/topic_embed.rb, lib/final_destination/ | Due-host dispatch, safe acquisition, resumable imports and existing opening-post revision path |
| spec/, frontend/discourse/tests/, docs/developer-guides/ | Regression coverage and server-side Node, PHP and Python publisher examples |

## Delivery sequence

1. **Compatibility and attribution (FR-08, FR-17).** Introduce the master switch (off), token maximum age (24 hours, max 168), feed poll interval (15 minutes, min 5) and minimum composer trust level (0) under the exact setting names in the spec. Add per-host commenting default off. Stamp new topic embeds at creation and backfill unambiguous historical matches. Check both settings for mutations and enablement-specific UI.
2. **Identity and access (FR-01–04, FR-07).** Deliver origin-bound exchange, existing-account proof, safe avatar jobs and a single-use first-party continuation. Separate identity-free public list rendering from personalized state. Exercise linked, new and anonymous reader paths before enabling writes.
3. **Participation (FR-05–06).** Route Markdown through normal creation, editing and deletion services with an explicit embedded reply context. Narrowly replace the category reply/create prerequisite after verifying current read access and ownership of the article. Preserve account, topic, content and moderation checks. Refresh from ordered visible posts on acceptance.
4. **Desk operations (FR-08–10, FR-15–16).** Add membership-scoped host configuration and reporting, admin-only assignment and a host-specific branch in queue and action authorization. Restrict response fields at serialization and log successful actions.
5. **Discovery and measurement (FR-11–15).** Enable bounded fetches and durable work tracking before scheduling polls. Record host readership and successful continuations for conversion denominators. Validate reports against visible comments and cross-host fixtures.
6. **Release (FR-18, SC-01–05).** Document publisher options and signing examples. Target Meridian, Northwind, Fieldnote and Larkspur for 15 February 2027 with weekly partner calls. Coordinate the WordPress checkbox externally. Target 3.7 GA on 29 March 2027 with an admin notice for sites having embeddable hosts, linking to team assignment. Roll back activation using the master switch while preserving article associations, posts and legacy reading.

## Rollout evidence

| Milestone | Evidence required | Status on 23 December 2026 |
| --- | --- | --- |
| Meridian, Northwind, Fieldnote and Larkspur beta, 15 February 2027 | Each partner demonstrates cookie-blocked posting and same-account continuation, host configuration and flag resolution. | All four demonstrations pending. |
| Weekly beta calls | Date, participating desks, feedback and follow-up for each call. | No partner call records available. |
| WordPress integration | External maintainer confirms the publisher checkbox and compatible server-side assertion. | External coordination pending. |
| 3.7 GA, 29 March 2027 | Admin notice links sites with embeddable hosts to team assignment. | Launch-date and assignment behavior verified against the application with a controlled clock. Deployment pending. |
| First full 30 days | Distinct eligible signed-in viewers who submitted divided by distinct eligible signed-in viewers, plus same-site ticket totals for the preceding and following 30 days. | No production observation period or ticket data yet. Report historical 3.1% click-through separately. |
