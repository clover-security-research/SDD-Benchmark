# Implementation Plan: Channel Feeds

**Branch** `001-channel-feeds` (Spec Kit identifier, detached checkout)  
**Date** 2026-12-25 · **Input** [Feature specification](spec.md)

## Summary

Add organization-owned feed delivery and sessionless exports of Zulip message views. Keep network work in dedicated queue workers, delivery state in PostgreSQL and access decisions in Zulip's existing permission and narrow code. Ship OPML separately at GA.

## Technical Context

| Area | Choice |
| --- | --- |
| Language/version | Python ≥3.10, Django 5.2, TypeScript 6, Handlebars and CSS |
| Primary dependencies | RabbitMQ, requests/Smokescreen, defusedxml, markdownify, cryptography, Django signing |
| Storage | PostgreSQL for durable state, existing Django cache for prepared representations |
| Testing | Zulip Django tests, Node tests, Puppeteer, OpenAPI checks and tools/lint |
| Platform and type | Zulip Cloud and Linux self-hosted server, REST API, browser client and external Atom/JSON readers |
| Performance and scale | 300 subscriptions and 300 minute-polling readers, p95 start delay ≤60 seconds, ordinary p95 send regression <5%, reader hits >90% |
| Constraints | 10 seconds total, 2 MB, five redirects, no secret disclosure, unauthorized results or duplicate delivery |

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains only placeholders. Apply AGENTS.md and Zulip's documented migration, API, testing and UI conventions. Planning changes only feature documents.

**After design — pass.** Existing language stack and permission paths retained. [Research](research.md) resolves design choices. [Data model](data-model.md), [contract](contracts/channel-feeds.md) and [validation](quickstart.md) cover migration, privacy, concurrency and rollout. Include security, schema and API review before deployment. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/channel-feeds.md
└── quickstart.md
```

### Source Code (repository root)

```text
zproject/                       settings and URL routing
zerver/
├── models/ and migrations/     feed, realm, user and audit state
├── actions/ and views/         mutations, move hooks and HTTP handlers
├── lib/channel_feeds/          proposed fetch, normalization, export and OPML modules
├── management/commands/        minute dispatcher
├── worker/                     isolated fetch and delivery queue
├── openapi/zulip.yaml          operations, registration and events
└── tests/                      permissions, transactions, formats and API tests
web/src/ and web/templates/     settings, menus, dialogs and event handling
web/styles/ and web/tests/      responsive styling and client tests
api_docs/ and starlight_help/   API examples, changelog and user guidance
```

**Structure decision** — Extend the Django monolith and existing web app. Keep portable parsing and formatting separate from authenticated actions. No external bot deployment.

## Implementation sequence

1. **Availability and ownership (FR-001–005, 012, 019).** Add schema and installation secrets before enabling routes. Centralize eligibility in one predicate used by registration, APIs, dispatcher, worker and reader. Server disablement preserves rows and blocks queued sends and cached reads. Integrate group settings, audit and private Feed Bot subscriptions on save/move. Recheck internal audience on channel privacy changes and suspend pending approval.
2. **Preview and delivery (FR-003–013).** Use the same bounded fetch pipeline for immediate preview and periodic delivery. Remember approved 301/308 destinations only, scope validators to the effective resource and send conditional headers on refresh. Normalize RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1. Render bold linked title or bold text, italic author and UTC date when available, then ≤1,000 characters of safe Markdown. Disable link previews. Apply the data model's ordering, overflow, failure and recovery rules. Dispatch every minute with staggered due times, bounded parallelism and queue lag monitoring.
3. **Readers (FR-014–017).** Map web/src/hash_parser.ts and hash_util.ts view paths to validated server narrows. Use stable bindings and current visibility as in research.md. Batch-load message and sender data, reuse only equivalent output and revalidate before conditional responses. Keep signing independent of the source credential key.
4. **Client and documentation (FR-002, 013–020).** Extend stream_popover.ts, stream_settings_ui.ts and settings panels with translated, keyboard-accessible controls per contract. Pair each backend change with tests, OpenAPI examples and tools/create-api-changelog entries plus matching feature-level annotations. Follow docs/documentation/helpcenter.md. Add an RSS integration help entry that opens setup in one click for realms with an active legacy RSS bot, using bot identity and recorded RSS client activity. Do not assume access to its external configuration.
5. **Transfer and rollout (FR-018–020).** Add OPML dry run and commit using the same validation and creation actions. Collect realm feed counts, daily item posts, reader requests/hits and categorized failures via existing analytics and monitoring. Avoid raw URL labels. Target partner review January 26, 2027, incoming and reader release March 29 on Cloud and Server 12.0-beta1, transfer June 7 at GA. Roll back via the server switch before reverting workers or web processes, retaining data and keys.

## Complexity Tracking

No gate violations. Dedicated workers isolate slow sources, and durable bindings support revocation and moves without retaining message copies.
