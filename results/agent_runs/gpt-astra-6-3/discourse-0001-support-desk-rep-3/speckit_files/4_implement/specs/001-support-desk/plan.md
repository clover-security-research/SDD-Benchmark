# Implementation Plan: Support Desk

**Branch**: `001-support-desk` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [Support Desk](spec.md)

**Input**: specs/001-support-desk/spec.md

## Summary

Build a disabled bundled plugin around group private messages. Keep Topic and Post authoritative for conversation content. Put ticket state, audience, audit and delivery guarantees in plugin tables. Route all channels through shared operations and keep customer authentication independent of the forum.

## Technical Context

- **Language/Version** — Ruby 4.0, Rails 8.1, JavaScript/Glimmer with Ember 7.3, SCSS and server-rendered ERB.
- **Primary Dependencies** — Discourse Guardian, Service::Base, Email::Receiver, PostCreator, Action Mailer, Sidekiq, UploadCreator, Prawn, optional Assign and Workflows.
- **Storage** — PostgreSQL per site, Redis for jobs and throttles, private local or object storage.
- **Testing** — RSpec, QUnit, system specs, captured MIME, PDF text extraction and traffic replay.
- **Target Platform** — Hosted Business and Enterprise and self-hosted Discourse, mobile and desktop browsers and email clients.
- **Project Type** — Bundled Rails engine with Ember staff UI and standalone customer pages.
- **Performance Goals** — Portal p95 below 300 ms during 5,200 views and 1,400 notices in 20 minutes with zero disclosures. Index membership and page ordering, preload 30 rows, avoid per-ticket queries and isolate PDF/download workers from web requests.
- **Constraints** — No forum login side effects, global whisper changes, automatic conversion or outbound requests beyond linked files. Ten-minute checks and streamed files through 250 MB.
- **Scale/Scope** — Four design partners on 1 February 2027, 3.7 general release targeted for 16 March 2027.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md for plugin conventions, authorization, tests and core ownership.

After design, pass. Generic core extensions default to existing behavior, no JSON:API Kit changes, localized UI Kit and FormKit staff controls, BEM styles, Guardian checks and CSRF protection. Use repository migration, service, settings, frontend, workflow and test skills during implementation. Update affected model Fields and type tests alongside serializer changes.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── interfaces.md
│   └── mail.md
└── quickstart.md
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb
├── app/{controllers,models,services,serializers,jobs,mailers,views}/
├── lib/discourse_support_desk/
├── assets/{javascripts/discourse,stylesheets}/
├── config/{routes.rb,settings.yml,locales}/
├── db/migrate/
├── spec/
└── test/javascripts/
config/official_plugins.json
lib/email/receiver.rb
lib/final_destination/
```

**Structure Decision** — Keep domain decisions inside the engine. Add narrowly scoped core hooks only where existing extension points cannot enforce pre-delivery routing, access or connection restrictions. Cover each with non-ticket regression tests.

## Integration sequence

1. **Desk and inbox (FR-001–007)** — Establish role checks, numbering and conversion before enabling routing. Batch-preload reference metadata into topic lists, search results and PM headers. Preserve bookmarks, review and search. Use the [mail contract](contracts/mail.md) for all entry paths.
2. **Staff and participation (FR-008–012, 027)** — Add a responsive topic panel, composer mode and staff review queue. Enforce ticket audience in Guardian, topic visibility SQL, search indexing/results, direct post and upload reads, revisions, quotes, excerpts, live updates and notification jobs. Never broadcast private payloads on shared channels. Reconcile PM grants on membership changes and check live authority even before reconciliation. Keep privacy guards active for stored tickets when disabled.
3. **Portal and resolution (FR-021–026)** — Build the [interfaces](contracts/interfaces.md) over the [data model](data-model.md). Serialize competing replies and closure under the same lock. Generate audience-specific transcripts after commit and verify recipients at dispatch.
4. **Shared actions and reporting (FR-013–017, 028)** — Use the same validated action executor for confirmed composer submissions, mail, scoped requests and rules. Publish committed changes to Workflows. Aggregate events by desk with server-side breakdown restrictions.
5. **Linked files (FR-018–020)** — Queue after commit. Check exact normalized initial host, HTTP(S) scheme, no credentials, bounded redirects, timeouts and TLS. Validate each URI with FinalDestination and enforce resolved addresses at connect time. Permit public redirect targets, require both approvals for private destinations and reject special infrastructure addresses. Stream to temporary storage, enforce decoded byte count even without length, clean up on every exit and publish only complete sender-owned uploads. Send attachment updates through normal mail with protected links for oversized files.

## Release validation

Follow [quickstart](quickstart.md) and [research decisions](research.md). Monitor queue delay, duplicate routing, private holds, download failures and portal latency without logging credentials or message bodies. Roll back by pausing ingress to a durable queue, disabling new desk actions and draining or suspending workers. Retain references, membership restrictions and audit records. Resume with delivery keys intact.
