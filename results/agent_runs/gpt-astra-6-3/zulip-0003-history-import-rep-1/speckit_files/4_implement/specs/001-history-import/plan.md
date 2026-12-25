# Implementation Plan: History import into an existing organization

**Branch**: `001-history-import` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-24 | **Spec**: [History import](spec.md)

**Input**: `specs/001-history-import/spec.md`

## Summary

Build a realm-scoped review and approval workflow around source adapters and a restartable merge worker. Verify the reviewed archive and access changes before writing. Keep the current new-organization import path intact. See [research](research.md) for archive and client compatibility decisions.

## Technical Context

- **Languages and dependencies** — Python ≥3.10 per pyproject.toml, repository-pinned Django, PostgreSQL, RabbitMQ, tusd, TypeScript, Zod, Handlebars and existing CSS and translation tooling.
- **Storage** — PostgreSQL for review, audit and checkpoints, private local or object storage for inputs and staging, normal Zulip storage for copied attachments.
- **Testing** — Zulip Django, Node, Puppeteer, API schema and migration checks plus isolated load trials.
- **Platform and scope** — Cloud and self-hosted Linux, desktop and mobile browsers. Slack, Mattermost and Microsoft Teams only. No sync, rollback or full preview conversion.
- **Performance** — Median preview below two minutes, immediate million-message median below four hours including setup and approval. Exercise 118 GB, 3.1 million messages and 410,000 files alongside live traffic. Bound memory by batch size, reserve staging capacity before download and measure database contention.

## Constitution Check

Before design, the constitution contains only template placeholders. No ratified gates or exceptions apply. Apply AGENTS.md review, tests, compatibility and documentation requirements. After design, the same check passes. Require migration, security, API and query-plan review before rollout. No implementation or runtime validation is claimed here.

## Project Structure

### Documentation (this feature)

`specs/001-history-import/` contains [spec](spec.md), this plan, [research](research.md), [data model](data-model.md), [contract](contracts/history-import.md) and [validation guide](quickstart.md).

### Source Code (repository root)

1. **Control and review (FR-001–010)**. Add history_import modules under zerver/models, actions, views and lib, migrations under zerver/migrations and queue consumers under zerver/worker. Wire group settings, initial realm state and permission updates. Extend zerver/views/tusd.py with distinct authenticated history uploads. Enforce MAX_WEB_DATA_IMPORT_SIZE_MB inclusively (zero disables uploads, None unlimited). Add adapters in zerver/data_import. Filter excluded channels before deriving membership, message and file work, retaining workspace people and independent DMs. Persist reviewed snapshots and use the locked transitions in the data model. Schedule a periodic management command to dispatch due work, including late approvals and expired leases. Recheck creator eligibility, owner decision authority, archive and destination impact before mutation.
2. **Merge (FR-011–017)**. Resolve real delivery emails case-insensitively within realm, rejecting missing or multiple matches. Use the exact FR-013 table and explicit rank, preserve higher roles and matched profiles. Create passwordless accounts without invitations using normal authentication policy and supplied profiles. Deactivate if either side inactive, locking owner changes and applying promotions first to preserve an active owner. Reuse account actions for session revocation and cache consistency. Match stream names case-insensitively, preserve all matched settings and subscriptions, create missing streams with source description and privacy. Add current members only. Revalidate locked targets against expected state including earlier batches. Apply destination history checks when creating read rows. Resolve DMs by exact mapped participant sets including sender, using normal personal and group recipient conventions. Reuse Slack and Mattermost thread helpers, preserve Teams grouping and use “imported from <source>” for unthreaded posts.
3. **Files (FR-020–022, 025)**. Resolve included references through a bounded downloader with eight transfers per run, 120 seconds per attempt and three retries after 1, 4 and 16 seconds. Validate HTTPS, resolved connection addresses and every redirect against operator network policy, allowing authorized customer stores. Bind Slack and Graph authorization to provider origins only and strip on cross-origin redirects. Redact signed parameters from exceptions, telemetry and reports. Use deterministic private staging keys and reconcile interrupted uploads before retry. Store under mapped sender, associate through normal message attachment permissions and rewrite links. On exhaustion retain the original message link and record safe failure details. Restrict avatars and emoji downloads similarly.
4. **Reading history (FR-018–019)**. Batch insert ordinary rendered messages with original sender/time, read UserMessage rows without mention or notification flags, supported stars, pins and reactions, mapping used custom emoji by name with destination precedence. Bypass send fanout, edit history and alert pipelines. Maintain search indexes and invalidate affected caches after commit. Refresh authorized windows through a content-free invalidation event. Apply research ordering to narrow, search, topic and DM recency, web list insertion, anchor lookup and pagination. Compare query plans and verify live sends during refresh.
5. **Management and release (FR-023–027)**. Implement the contract in web/src/settings_history_import.ts and web/templates/settings following settings_exports.ts. Document routes, ordering, events and settings in zerver/openapi/zulip.yaml and api_docs with feature-level and double-entry changelog updates. Add weekly aggregate reporting under analytics with counts, waits, phase durations, volumes and categorized failures. Gate setup and execution centrally in zproject settings and server checks, including worker boundaries. Pause active work safely when disabled. Cloud realm pilots begin 2027-02-01 and default availability 2027-03-16. Self-hosted 13.0 requires opt-in, 13.1 defaults on. Follow docs/documentation/helpcenter.md for “Import history into an existing organization” and link from all four import-from articles under starlight_help/src/content/docs, replacing deletion advice and marking Rocket.Chat new-organization-only.

## Complexity Tracking

Durable checkpoints address queue replay and the two-slot server limit. Chronological indexes address historical insertion without rewriting live IDs. Validate both costs against the load trial before enabling defaults.
