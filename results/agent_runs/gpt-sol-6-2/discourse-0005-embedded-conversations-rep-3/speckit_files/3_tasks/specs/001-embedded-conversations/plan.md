# Implementation Plan — Embedded Conversations

**Branch** `001-embedded-conversations` (Spec Kit feature identifier, checkout at detached HEAD)  
**Date** 2026-12-09  
**Specification** [Embedded Conversations](spec.md)

## Summary

Extend Core's article embed with publisher-authenticated Markdown replies, scoped forum continuation, host team management and moderation, scheduled imports, and participation reports. Gate the interactive paths on `embed_conversations_enabled` and commenting on each host's opt-in. Keep the anonymous render independent of reader state.

## Technical Context

| Area | Decision |
| --- | --- |
| Language | Ruby 4.0 per Gemfile, Rails, JavaScript and Ember 7.3 Glimmer, ERB for the existing lightweight iframe |
| Dependencies | Active Record, bundled JWT, Nokogiri, FinalDestination, existing Discourse post and review stack, MiniScheduler and Sidekiq |
| Storage | PostgreSQL for durable ownership, identities, imports and metrics. Redis for expiring grants, cache and concurrency controls |
| Testing | RSpec request, model, job and system specs. QUnit for frontend behavior. Browser tests across distinct origins with third-party cookies blocked |
| Target | Core Discourse server and publisher browsers. Private retrieval available to approved self-hosted deployments |
| Performance | At 40,000 article views per minute, p95 below 300 ms and at most one full anonymous render per unchanged article per minute in steady state |
| Constraints | Existing embed options and flag-off behavior, current Guardian checks, bounded network and parsing, no private profile data in delegated surfaces |

## Constitution Check

**Before research** — The constitution file is an unfilled template. Apply AGENTS.md and existing Discourse conventions as the repository's concrete gates.

**After design** — Pass. The design uses existing Core Rails and Ember boundaries, Guardian, standard post and moderation services, and ordinary staff audit history. It requires no JSON:API Kit framework change. Scoped retrieval, grants and persistence have explicit boundaries and regression coverage in [Quickstart](quickstart.md). Apply migration, settings, service, frontend and test authoring guidance during implementation.

## Project Structure

- `app/controllers/embed_controller.rb`, `app/views/embed/`, `app/views/layouts/embed.html.erb`, and `public/javascripts/embed.js` own the lightweight publisher-facing flow.
- `app/models/embeddable_host.rb`, `app/models/topic_embed.rb` and `app/models/topic_embed_alias.rb` own configuration and article identity. Add Rails models, service objects, migrations and jobs in their existing Core directories.
- `app/controllers/admin/embedding_controller.rb` and the existing admin embedding and embeddable-host routes handle admin controls. Add a signed-in scoped host surface under `frontend/discourse/app/` with the profile menu entry. Use Glimmer, UI Kit and FormKit. Update admin model fields and type tests alongside payload changes.
- `lib/guardian/`, `app/controllers/reviewables_controller.rb`, reviewable models and `app/services/staff_action_logger.rb` support scoped review and audit.
- `lib/final_destination/`, `app/jobs/scheduled/`, and the existing topic retrieval and image processing paths support feed import.
- `config/site_settings.yml` and `config/locales/` hold admin settings and translated UI strings. Specs live under `spec/` and `frontend/discourse/tests/`. Publisher documentation belongs in the repository's developer guides.

## Design and sequencing

1. **Reader and article foundation (FR-001–008).** Add scoped host ownership, token signing and reader links. Implement the cacheable shell, session exchange, viewer-specific list and comment actions, and continuation. For replies, validate host, article, account, access, flag, trust and open state before the narrow Guardian exception. Use ordinary post validation, rate limiting, cooking and spam behavior. Refresh through the same scoped reader list. Link and update avatars through verified-account and bounded public-image pipelines.
2. **Management and moderation (FR-009–011, FR-017).** Add group delegation, admin-only provisioning and assignment, host settings and atomic rotation. Scope review list, counts, detail, actions and topic tools by article ownership. Compose independent staff rights with live membership and read checks. Reuse staff action logs, including actor, host, changed field names and export period, and retain moderation attribution in review history. Generic reader notices say “the moderators.”
3. **Scheduled import (FR-012–014).** Dispatch due hosts with bounded retries, overlap protection and per-host diagnostics. Reuse import and opener-update behavior, keeping original article ownership and destination. Give the scheduled and visit-triggered paths the same identity and concurrency rules. Make diagnostics structured, escaped and bounded. Apply host-scoped retrieval policy to any asynchronous fetch as well as the initial request.
4. **Reporting and release (FR-015–019).** Add scoped, indexed metrics and CSV queries, permission checks at download, and admin notice for sites with hosts. Document Node, PHP and Python, including blocked-cookie behavior. Plan beta for 15 February 2027 with four partners including Northwind and weekly calls. Target GA for Discourse 3.7 on 29 March 2027. Coordinate the optional WordPress companion with its maintainers. Collect SC-001 and SC-002 using the beta cohort and support windows in the spec.

## Design artifacts

- [Research](research.md)
- [Data model](data-model.md)
- [Reader and publisher contract](contracts/reader.md)
- [Host operations contract](contracts/host-operations.md)
- [Quickstart validation](quickstart.md)
