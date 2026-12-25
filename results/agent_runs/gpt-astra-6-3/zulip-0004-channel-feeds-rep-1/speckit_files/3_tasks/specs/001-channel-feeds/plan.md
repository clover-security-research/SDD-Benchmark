# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` (Spec Kit identifier, detached HEAD at `3ed5a54415`) | **Date**: 2026-12-24 | **Spec**: [Channel Feeds](spec.md)

**Input**: `specs/001-channel-feeds/spec.md`

## Summary

Deliver inbound subscriptions and outbound view links together at beta. Run scheduled checks as a realm service, reuse Zulip message visibility for readers and expose the same actions to web and API clients. Add OPML transfer at GA.

## Technical Context

- **Language/Version** Python >=3.10, Django 5.2.18 in uv.lock, TypeScript 6, Handlebars and CSS.
- **Primary dependencies** OutgoingSession, defusedxml, BeautifulSoup, cryptography, Django signing, RabbitMQ workers and Zulip events.
- **Storage** PostgreSQL for durable state and audit, existing shared cache for serialized results, operator secrets for encryption.
- **Testing** Django backend and API tests, Node, Puppeteer, visual review and comparative load tests.
- **Target platform and project type** Zulip Cloud and self-hosted Linux web service, web client, connected clients and external readers.
- **Performance goals and scale** 300 subscriptions plus 300 minute-refresh readers. At least 95% of healthy starts within 60 seconds, message viewing p95 regression at most 5%, over 90% result reuse across the GA measurement period.
- **Constraints** Ten seconds total, 2 MB and five redirects per fetch. Immediate revocation, five-minute maximum ordinary staleness, no saved secrets or unauthorized content in output and no repeat deliveries.

## Constitution Check

**Before research — pass.** The constitution is an unratified template with no operative gates. Apply AGENTS.md guidance on existing patterns, migration safety, security review, documentation and tests.

**After design — pass.** Additive staged schema, scoped events, shared access checks, isolated network policy and validation below cover those concerns. Schedule review of credential provisioning, egress, migrations and load results at the January 26, 2027 partner checkpoint. No unresolved planning decisions.

## Project Structure

### Documentation (this feature)

- [research.md](research.md) records alternatives and decisions.
- [data-model.md](data-model.md) defines constraints and transitions.
- [contracts/interfaces.md](contracts/interfaces.md) defines API, reader and OPML behavior.
- [quickstart.md](quickstart.md) gives validation scenarios.

### Source Code (repository root)

```text
zerver/
  models/channel_feeds.py, models/realms.py, models/users.py, migrations/
  actions/channel_feeds.py, actions/message_edit.py, actions/users.py
  lib/channel_feeds/                transport, parsing, formatting, readers, OPML
  views/channel_feeds.py, views/realm.py, lib/event_types.py
  management/commands/, worker/, tests/, openapi/zulip.yaml
zproject/                           settings and URL routing
puppet/, scripts/                   service supervision and key provisioning
web/src/, web/templates/, web/styles/, web/tests/, web/e2e-tests/
analytics/, api_docs/, starlight_help/src/content/docs/, templates/zerver/
```

**Structure decision** Keep authorization and writes in shared Django actions. Views validate inputs, workers consume IDs, and web modules render safe API data. Use existing deployment and test infrastructure.

## Implementation sequence

### Foundations and management (FR-10–16, FR-24–28)

Introduce the [schema](data-model.md), key provisioning and a common availability predicate. Enable Cloud Standard and Plus and every self-hosted plan by default. Check server override first in UI bootstrap, routes, scheduler, workers and before publishing. Hide unavailable controls and deny reads even on cache hits. Keep stored state intact during rollback. Install keys before enabling secret writes. Reject protected setup when keys are absent.

Implement the [contracts](contracts/interfaces.md) through shared group and maintenance checks. Lock and recheck membership on mutation. Audit creation, changed names of fields, company transitions, deletion and resets in the same transaction. Add OpenAPI schemas, examples, event registration and tests with each API change. Pair Changes notes with tools/create-api-changelog entries in api_docs/unmerged.d.

### Incoming checks (FR-01–09, FR-13, FR-15, FR-24)

Share the preview and worker pipeline. Validate HTTP(S), apply [transport policy](research.md), and send conditional validators only to their matching source. Revalidate redirects before contact, stop for renewed company approval, strip origin-bound headers and persist permitted 301/308 changes with updated secret state. Temporary redirects never replace the configured URL. Withhold sensitive diagnostics, reflected values and uncertain links across all source fields.

Normalize RSS 0.9x/2.0, Atom 1.0 and JSON Feed 1.0/1.1. Skip and count unidentifiable entries. Collapse duplicates before limits. Escape mention syntax in all source text, preserve safe links and render bold linked title or plain fallback, italic author and UTC date where present, then at most 1,000 Markdown summary characters without breaking links. Expand topic per item. Preview up to three without persistence. Fetch title defaults on save through the same guarded path, deferring initial delivery while paused.

Scan due rows every 15 seconds with skip-locked batches. Publish feed ID, revision and lease token after commit. Recover expired leases and spread periodic starts. Fetch outside transactions. Lock again, verify lease, revision, availability and destination before sending. Bulk compare seen digests. On first success send newest three, later ten plus one “and N more” for overflow in the name-fallback topic. Record every valid item including omitted entries. Commit bot messages, seen rows, validators and schedule together. Roll back on send failure including a missing message ID. Record failure separately under the same lease guard. Follow the health transitions in the model with at most 500 safe notice characters.

### View links (FR-17–21)

Issue and resolve links per contract. Handle all web narrows including empty home, searches, flag filters and group DMs. Use the current owner or spectator in fetch_messages with the normal history and narrow checks. Resolve targets and newest matches in a consistent snapshot. Update topic targets during full moves only. Check generation and availability again before responding.

Cache serialization for up to five minutes by realm, format, equivalent scope and presentation, effective view, ordered visible IDs and a digest of rendered fields including sender, avatar, timestamps and permalinks. Share only identical representations, excluding personal metadata. Compute current selection before reuse or 304. Keep this work off ordinary message reads. Measure serialization hits separately from HTTP 304s.

### Web and rollout (FR-02–04, FR-14–19, FR-25–28)

Use stream_popover.ts and stream_settings_ui.ts for channel summaries and Feeds management. Add Organization settings → Channel feeds with accessible channel filter, group control and shared Add feed form. Show building icon with accessible company label, health, creator and permitted controls. Keep saved secrets blank with explicit replace/clear. Offer administrator company retry after failure. Use message_view_header.ts for Copy feed link, scope choice and confidentiality warning. Add Personal settings → Feeds reset with all-links warning. Localize strings and update help. Add a one-click prefilled setup entry in the RSS guide wrapper for active zulip_rss bots, flag missing fields and explain stopping the old script before enabling delivery.

Target March 29, 2027 for beta. Add administrator OPML preview, fallback mapping and setup prompts for June 7 GA. Validate [release criteria](quickstart.md) before rollout. On regression disable centrally, drain workers and retain history and keys for recovery. Exclude mobile menus, digests, scraping and in-app reading.
