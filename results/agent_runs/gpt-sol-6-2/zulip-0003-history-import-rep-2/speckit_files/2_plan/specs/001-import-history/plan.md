# Implementation Plan for History Import

**Feature identifier** — `001-import-history`  
**Date** — 2026-12-08  
**Specification** — [History Import](spec.md)  
**Checkout** — Detached HEAD. Spec Kit resolves the feature through its local configuration.

## Summary

Add an organization-scoped workflow for previewing, approving and importing Slack, Mattermost and Teams history into a populated Zulip organization. Adapt source converters to produce stable, destination-independent records. Apply owner-approved effects through a resumable writer with live access checks. Use organization settings and a mobile-capable browser review page for setup, approval and progress.

## Technical Context

- **Language** — Python 3.10+ and Django 5.2, TypeScript, Handlebars, CSS and MDX.
- **Primary dependencies** — Existing Django ORM, PostgreSQL, Zulip queue processors, scheduled management commands and upload backends. Preserve the existing device and browser compatibility requirements.
- **Storage** — PostgreSQL for workflow state, checkpoints, destination rows and audit events. Private staging and standard local or object-backed uploads for archive and file content, with protected references for secrets.
- **Testing** — Zulip Django tests, offline source fixtures, Node tests, OpenAPI checks, and browser verification at desktop and mobile widths.
- **Target** — Linux-based Cloud and self-hosted Zulip deployments and authenticated desktop and mobile browsers.
- **Project type** — Existing Zulip server and web app.
- **Performance** — Median below four hours for million-message runs. A majority of representative previews under two minutes. Selective preview for representative 118 GB Slack and 64 GB Mattermost linked exports.
- **Constraints** — At most two executing imports per server, bounded workers, disk and batches, no live message notification fanout for historical data, and preserved realm access boundaries.
- **Scope** — Three sources, existing organizations, one-time runs, explicit owner authorization and recovery within a run.

## Constitution Check

**Before research** — The repository constitution is an unfilled template. Use the applicable Zulip guidance in `AGENTS.md` for repository conventions, API documentation, tests and review. Reuse existing infrastructure and require explicit checks for schema, access-control and background-processing changes.

**After design** — The design uses existing Zulip service boundaries and additive migrations following `docs/subsystems/schema-migrations.md`. It includes targeted tests for authorization, races, recovery, compatibility and UI. Document public API changes in `zerver/openapi/zulip.yaml` and the matching double-entry changelog. Review access-control invariants, migration deployment safety and production load before rollout. No constitution exception is required.

## Project Structure

```text
specs/001-import-history/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md

zerver/
├── data_import/           # Source adapters and normalized records
├── models/                # Import records, slots and checkpoints
├── migrations/            # Additive schema and permission defaults
├── actions/               # Lifecycle transitions and existing-realm writes
├── lib/                   # Preview, validation, retrieval and dispatch
├── views/                 # Typed endpoints and review page
├── worker/                # Background preview and execution
├── management/commands/   # Due-run recovery and dispatch
├── openapi/               # Documented endpoints and settings
└── tests/                 # Lifecycle, security, conversion and merge tests
zproject/                  # Routing and deployment settings
analytics/                 # Operational import measurements
web/{src,templates,styles,tests}/
templates/zerver/          # Browser review page
api_docs/                  # API changelog
starlight_help/            # Import article and source links
docs/production/           # Deployment and storage guidance
```

Reuse the Export organization UI and `zerver/views/realm_export.py` as workflow precedents. Use the scheduled message dispatcher as the periodic dispatch precedent. Use current realm group settings for serialization and client synchronization, with an owner-only setting edit. See [research](research.md) for source and worker decisions.

## Implementation Design

1. **Workflow foundation (FR-001–008, FR-019, FR-021–022).** Add realm-scoped records, availability and permissions, phase and audit serialization and transactional actions. Build the settings table and setup form, a browser review route, owner and creator Notification Bot DMs and banners. Keep the schedule separate from approval scope. Use a guarded claim when due, with periodic redispatch and committed transition publication. Deduplicate notification events by transition and recipient.
2. **Archive and preview (FR-003–007, FR-018).** Accept bounded staged uploads or approved HTTPS retrieval. Validate archive formats and required source metadata. Add selective linked reads and immutable identity proof. Normalize source principals, channel membership and access effects. Produce counts, conflict reasons and a versioned authorization scope. Exclusions recompute preview facts for channels, messages and files while preserving people and DMs. Revalidate identity and live effects before writes. Stale effects or owner invariants pause the run and require current authorization.
3. **Merge (FR-009–017).** Resolve matched users by real email and channels by case-insensitive name. Keep existing settings, choose the higher role, preserve deactivation, and ensure an active owner remains. Apply the exact approved membership effects and reuse exact DM recipients. Convert channel topics with source-specific rules plus the unthreaded fallback. Write in bounded replayable batches, retaining source timestamps and authors. Use native message, reaction, emoji, read/star and upload records where supported. Audit ID-based ordering assumptions in message fetch, topic views, search and recent conversations. Use time-aware history pagination ordered by (date_sent, id) for merged conversations, retaining message IDs as identity and live cursors. Keep legacy ID-based API fetch behavior and verify mixed old and new history across the client navigation paths. Update relevant search and client caches without emitting historical send events, unread/mention flags, notifications or edit history.
4. **Files, recovery and reporting (FR-008, FR-017–021).** Copy files through authorized retrieval and normal attachment authorization under the mapped sender. Reuse stored file results across retries; publish each copied reference with its message and checkpoint. Keep sanitized missing-file entries and original links after retries. Record counts from committed work, redact operational telemetry, clean up terminal secrets and stage data, and notify creator and owners. Offer manual announcement composition via the regular compose flow.
5. **Release and verification (FR-022, SC-001–006).** Per-realm Cloud design partners on 2027-02-01 and general Cloud access on 2027-03-16. Server 13.0 defaults off with deployment opt-in, and 13.1 defers the default flip to release configuration. Document source packaging, storage setup and existing-organization import in Help Center, link all four source articles and explain Rocket.Chat's new-organization scope. Establish prelaunch support baseline and track the specified post-launch tickets, adoption and failure windows. Exercise performance, migration compatibility and disconnected-source validation before rollout.

See the [data model](data-model.md), [interface contract](contracts/interfaces.md) and [validation guide](quickstart.md).
