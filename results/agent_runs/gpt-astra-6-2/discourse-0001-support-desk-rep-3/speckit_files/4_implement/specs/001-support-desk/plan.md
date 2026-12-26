# Implementation Plan: Support Desk

**Feature** `001-support-desk` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Ship an opt-in bundled plugin that adds ticket metadata to an existing group private message. Keep posts, bookmarks, review and search on the original topic. Route agent UI, verified mail, scoped API and timed rules through the same desk-authorized commands. Give customers a separate membership-scoped portal backed by a public correspondence projection.

## Technical Context

| Area | Choice |
| --- | --- |
| Runtime | This checkout's Ruby 4.0, Rails 8.1, Ember 7.3, Glimmer JavaScript, SCSS and pnpm workspace |
| Persistence | PostgreSQL constraints, row locks and indexes. Use Discourse jobs and Redis-backed Sidekiq for delivery, transfer and timed work. Keep durable operation state in PostgreSQL. |
| Platform | Existing multisite Discourse server, browser, mobile mail clients, configured group inbound and outbound mail, local or object upload storage |
| Quality | Plugin RSpec model, service, request, mail, job and system coverage, QUnit component and acceptance coverage, production-like load rehearsal |
| Performance | 1,400 solved notices and 5,200 portal views in 20 minutes, list and data p95 below 300 ms. Page by 30 with indexed membership and creation time, preload summaries and batch recipient work. Stream transfers up to 250 MB off the request thread. |
| Scope | Business and Enterprise hosted availability is a deployment entitlement. Preserve self-hosted plugin conventions. Beta Northwind, Kestrel, Tallis and Fernhill on 1 February 2027, target GA 16 March 2027 in release 3.7 per specification. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contains only an unratified template and sets no substantive gates. Repository instructions apply. After design, the selected layout uses existing group PMs, Guardian policies, FormKit, service objects and the repository test entry points. No JSON:API Kit framework changes are required. No outstanding gate violations.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `plugins/discourse-support-desk/plugin.rb`, `config/`, `lib/` | Register isolated engine, default-off setting, routes, translations, API scopes, mail and event integrations |
| Plugin `app/models/`, `db/migrate/`, `app/services/` | Desk-owned state, indexed relationships and transactional commands |
| Plugin `app/controllers/`, `app/serializers/`, `app/views/` | Staff and integration endpoints, dedicated portal shell, customer-safe representations |
| Plugin `app/jobs/`, `lib/` | Receipt reconciliation, timed scans, transcript generation, notifications and file retrieval |
| Plugin `assets/javascripts/discourse/`, `assets/stylesheets/` | Admin provisioning, desk settings, inbox columns and search, ticket sidebar, composer, macros and reporting using localized UI kit and FormKit controls |
| Plugin `spec/`, `test/javascripts/` | Backend, browser and frontend regression coverage |
| `specs/001-support-desk/` | [Research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md) |

## Delivery sequence and integration boundaries

1. Provision one desk per incoming group. Gate plugin behavior at registration and runtime. Separate admin staff-group management from lead configuration, log edits, enforce prefix allocation and implement restartable selected-topic conversion. Do not backfill on enablement.
2. Route supported group mail before ordinary unknown-sender rejection and core automatic CC enrollment. Resolve identity, classify delivery notices, establish authority, then match and mutate atomically. Add ticket reference search under existing PM visibility. Ensure desk group substitutions, reassignment and removal invalidate access across core and plugin paths.
3. Implement shared post, note, assignment, participant and lifecycle commands. Use one customer correspondence selector in mail, portal, downloads and PDF. Integrate staff-only whispers at both read and write boundaries, including core PM streams, notifications and attachment serving. Verify unaffected inbox behavior with the plugin both enabled and disabled.
4. Implement portal login, membership queries, reply, solve and feedback. Queue recipient-specific delivery from committed events. Keep a separate, authorized staff PDF export. Deliver the three P1 stories end to end before enabling optional automation.
5. Add shared macros, timed rules, integration scopes and internal workflow events. Add trusted file ingestion, then reporting and staged rollout. Use dashboards and pilot measurements in the quickstart to decide readiness.

## Complexity Tracking

No constitutional exceptions. Durable mail operations, separate portal sessions and recipient-specific transcript access are needed for replay safety, forum isolation and confidentiality respectively.
