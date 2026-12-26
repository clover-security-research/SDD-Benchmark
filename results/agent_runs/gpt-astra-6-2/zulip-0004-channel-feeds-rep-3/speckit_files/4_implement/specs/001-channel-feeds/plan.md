# Implementation Plan: Channel Feeds

**Feature identifier:** `001-channel-feeds` · **Checkout:** detached HEAD · **Date:** 2026-12-26 · **Input:** [Channel Feeds specification](spec.md)

## Summary

Ship organization-owned feed delivery and cookie-free reader links together at beta. A realm Feed Bot posts incoming entries to an authorized destination. A separate reader endpoint applies Zulip's existing narrow and visibility rules on every refresh. Both use the same instance and realm availability policy. Add administrator OPML transfer at GA.

## Technical Context

| Area | Implementation choice |
| --- | --- |
| Language and framework | Repository Python ≥3.10, Django 5.2, typed endpoints and Django ORM. TypeScript, Handlebars and existing settings/popover components for the web app. |
| Dependencies | Requests/Smokescreen for controlled outbound transport, defusedxml and standard JSON/XML tools for parsing and serialization, existing HTML-to-Markdown utilities and cryptography library. Django signing for reader tokens. |
| Storage and execution | PostgreSQL for feed configuration, leases, deduplication and reader bindings. Zulip queue/worker infrastructure for bounded poll concurrency and existing remote cache for reader representations. Keep network I/O outside database locks. |
| Platforms and availability | Zulip Cloud Standard (including sponsored Standard) and Plus, all self-hosted plans. A single server switch stops management, queued and scheduled work, previews and serving. Include the capability in initial state so web controls match the server. |
| Scale and constraints | Ten-second, 2 MB fetch ceiling across redirects. Five-minute maximum representation reuse with live authorization. Benchmark 300 subscriptions at 15 minutes plus 300 readers refreshing one channel each minute. Foreground message-view p95 must rise by at most 5%. |
| Testing | Zulip backend, event, OpenAPI and migration tests, Node frontend tests, browser verification and an enabled/disabled load comparison. See [validation guide](quickstart.md). |

## Constitution Check

**Before research:** Pass. The repository's Spec Kit constitution is an unratified template with no operative articles. Use the supplied Zulip contribution rules for compatibility, access control, reviewable changes, documentation and testing. No amendment is required.

**After design:** Pass for planning. The design uses existing application layers, additive migrations, allowlisted event payloads and scoped message queries. Before deployment, verify key provisioning, isolated egress, migration compatibility, privacy tests and SC-005 in a provisioned environment. These are implementation acceptance gates.

## Project Structure

| Repository location | Planned change |
| --- | --- |
| `zerver/models/`, `zerver/migrations/` | Add the records and constraints in the [data model](data-model.md), realm permission and audit event types. |
| `zerver/actions/`, `zerver/lib/` | Centralize authorized management, safe serialization, source acquisition, formatting and atomic delivery. Integrate reader tracking with message edits and account lifecycle. |
| `zerver/management/commands/`, `zerver/worker/`, `puppet/` | Supervise due-feed scheduling, queue consumers, routing, redacted logging and installer settings in development and production. |
| `zerver/views/`, `zproject/urls.py`, `zproject/default_settings.py` | Register management and cookie-free reader routes, OPML and availability checks. |
| `zerver/openapi/zulip.yaml`, `api_docs/` | Publish typed parameters, safe representations, errors, event/registration schema and authentication behavior. Run `tools/create-api-changelog` and pair the generated entry with matching **Changes** notes. |
| `web/src/`, `web/templates/`, `web/styles/` | Add channel and organization management, shared view menu action, reset control and accessible icon. |
| `zerver/views/documentation.py`, `zerver/lib/integrations.py`, `starlight_help/src/content/docs/`, `docs/` | Add conditional entry point for the Python RSS integration, help for both workflows and operator guidance for keys, routes, disablement and recovery. |
| `analytics/lib/counts.py`, `zerver/tests/`, `web/tests/` | Aggregate usage and cause counts, add regression coverage and verify the performance budget. |

Design outputs are [research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

## Implementation sequence

1. **Realm setup and management (FR-002–004, 010–016, 024–025).** Extend group-based permissions, initialize the bot, add write-only secret storage and feature capabilities. Reuse channel content access and send checks. Wire list/register/events to the same scoped serializer. Validate API and migrations with existing realms, older clients and feature disabled.
2. **Acquisition and delivery (FR-001–010, 013, 015, 024).** Exercise parser/formatter fixtures first. Route immediate preview and scheduled delivery through the same bounded transport. Expand topic tokens after normalizing feed and author; validate final topic on every post. Protect against replays, mixed old/new settings, concurrent pause/delete, clocked failure transitions and duplicate overflow. Provide explicit key installation, rotation and backup guidance. Hold the company-network option unavailable to fetch until the operator route is configured for that realm.
3. **Reader serving (FR-017–021).** Share narrow parsing, query and serialization with message fetch. Maintain tracked destinations and revocation state transactionally. Exercise public, private and guest paths with both formats, including conditional requests. Benchmark the visibility projection and rendered-result reuse before enabling reader traffic.
4. **Beta web and operations (FR-002–004, 011–019, 025–027).** Wire translated forms to the documented API. Detect an active legacy RSS bot from realm-local bot and verified legacy client activity; integration docs can prefill known settings only. Record realm audit events for create, delete, update (field names), approval changes and reset. Aggregate per-realm active and total subscriptions, daily posted items, failures by bounded cause, daily reader requests and cache hits. Limit metric dimensions to nonsecret identifiers and coarse enums.
5. **GA transfer (FR-022–024).** Reuse management validation for safe, transactional OPML import and export. Ship as an independently gated addition to beta. Test cross-realm name mapping, default values and paused incomplete entries.

## Release and measurement

At the 2027-01-26 partner check-in, exercise Northwind's routed Jenkins feed, Halden's public blog, Copperleaf's personal views and Ostara's spectator link without engineering assistance. Target 2027-03-29 for the specified Cloud and Server 12.0-beta1 beta and 2027-06-07 for GA. This checkout's API changelog already lists Zulip 14.0. Use its feature-level tooling here and validate a compatible release branch separately before claiming Server 12.0 availability.

At GA + 90 days, measure Standard/Plus realms with ≥1 unpaused feed successfully fetched in the preceding 30 days against all eligible realms (goal ≥25%). Compare monthly legacy RSS support ticket counts with the pre-launch 12-month monthly mean (goal ≥70% reduction). Divide reader requests served from validated reusable results by total reader requests (goal >90%); report errors separately and count each request once. Record paired p95 results for SC-005 before rollout. Disablement stops all feature entry points and queued work without deleting configuration or messages, allowing rollback and later resumption.
