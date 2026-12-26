# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` (Spec Kit identifier, detached Git checkout) | **Date**: 2026-12-26 | **Spec**: [Channel Feeds](spec.md)

**Input**: `specs/001-channel-feeds/spec.md`

## Summary

Build realm-owned incoming subscriptions and personal and public reader links
in Zulip. Share validation between preview and delivery, commit delivery
history with Feed Bot messages, and evaluate reader visibility before every
response. Ship both directions together in beta and add OPML transfer at GA.

## Technical Context

- **Language/Version** — Python 3.10+, Django 5.2, TypeScript 6, Handlebars and CSS.
- **Primary dependencies** — Requests, Smokescreen, defusedxml, cryptography,
  Django signing, Zulip message actions, narrow queries and event framework.
- **Storage** — PostgreSQL for durable state, RabbitMQ for work, existing
  Django cache for bounded serialized responses. No new datastore.
- **Testing** — Zulip Django tests, Node tests, Puppeteer and manual web checks.
- **Target platform** — Zulip Cloud Standard and Plus by default, all
  self-hosted plans by default, existing web client and external readers.
- **Project type** — Integrated Zulip server and web application.
- **Performance goals** — At least 95% of healthy deliveries within one minute
  beyond interval, less than 5% conversation-open p95 regression, over 90%
  prepared reader result reuse by GA plus 90 days.
- **Constraints** — Zero duplicate posts, secret disclosures or unauthorized
  delivery. Edits and deletions reflected within five minutes. Operator disable
  overrides plan eligibility at every entry point and before queued delivery.
- **Scale/scope** — 300 feeds and 300 readers refreshing each minute. Size
  dedicated worker concurrency from measured service times and synchronized
  due bursts. Monitor queue lag separately from upstream latency.

## Constitution Check

**Before research — pass.** `.specify/memory/constitution.md` is an unratified
placeholder with no concrete gates. Apply repository guidance on existing
patterns, compatible migrations, tests, documentation and review.

**After design — pass.** Additive schema, shared authorization, isolated
network enforcement and transaction boundaries are specified below and in
the linked artifacts. Require security, migration and performance review
before deployment. These are planned checks, not completed runtime tests.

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
zerver/
  models/ migrations/ actions/ views/ lib/ tests/
  management/commands/ worker/ openapi/zulip.yaml
zproject/urls.py
puppet/zulip/manifests/app_frontend_base.pp
web/
  src/ templates/ styles/ tests/
api_docs/
starlight_help/src/content/docs/
```

**Structure decision.** Add channel_feeds and feed_links modules in the
existing layers. Keep request validation in views, state changes in actions,
fetching, parsing, policy and serialization in lib. Register API routes and
cookie-independent reader routes separately. Use the existing deployment
and development process definitions for scheduler and worker supervision.

## Phase 0 — Research

[Research decisions](research.md) cover network enforcement, secret storage,
delivery atomicity, topic continuity, cache isolation and migration assumptions.
No open clarification blocks design.

## Phase 1 — Design and release boundaries

Use the [data model](data-model.md), [interface contract](contracts/channel-feeds.md)
and [validation guide](quickstart.md) together.

1. **Foundation (FR-10–16, 24, 26).** Introduce additive tables, realm group
   settings, entitlement checks, installation keys and operator proxy policy.
   Centralize permissions across API, events, workers and imports. Deploy
   with the server switch off until both beta flows pass. Disabling preserves
   subscriptions and revocation state. Recheck eligibility before cache hits.
2. **Incoming (FR-01–16).** Build the bounded preview pipeline first. Reuse
   it in a supervised minute dispatcher and dedicated queue worker. Use
   `internal_prep_stream_message` and `do_send_messages` within the ledger
   transaction. Exercise failure notice editing through Zulip message actions.
   Integrate Add a feed in `stream_popover.ts`, Feeds in stream settings and
   a channel-filtered Organization settings → Channel feeds panel with Add feed.
   Share localized forms, status, replacement and pause controls.
3. **Readers (FR-17–21).** Share Copy feed link across stream, topic, DM,
   sidebar and search view menus, including guests. Offer unsigned mode only
   for web-public channels and topics. Add Personal settings → Feeds → Reset
   my feed links. Resolve bindings before calling `fetch_messages` with
   the current principal. Cache by realm, format, audience (user and generation
   or spectator), resolved narrow and fingerprint of ordered visible IDs,
   edits, sender/avatar, permalink and rendering inputs. On cache failure
   serialize fresh. Never cache authorization decisions.
4. **Launch (FR-22–27).** Review partner workflows January 26, 2027. Include
   the RSS help replacement flow, audit events and counters in the joint Cloud
   and Server 12.0-beta1 target March 29. Add admin OPML review and import/export
   by June 7 GA. Defer native mobile menus and other exclusions in the spec.
   Document operators' key rotation, egress and rollback procedures, reader
   bearer-link privacy and manual retirement of external RSS scheduling.
5. **Compatibility.** Pair each backend change with tests, OpenAPI schemas,
   event documentation and matching `tools/create-api-changelog` fragment
   references. Keep UI, Node tests and help articles together. Follow
   `docs/documentation/helpcenter.md` and verify localized accessible layouts.
   Roll back via the server switch before stopping workers or reverting code.
   Keep additive tables and keys for recovery.

## Complexity Tracking

No constitution exceptions required.
