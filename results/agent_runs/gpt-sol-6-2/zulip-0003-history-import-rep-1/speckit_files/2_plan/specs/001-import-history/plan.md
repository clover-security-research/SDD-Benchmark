# Implementation Plan: History Import into an Existing Zulip Organization

**Feature** `001-import-history` · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add a realm-scoped import workflow to Organization settings, backed by authenticated API endpoints, background preview and execution workers, and durable review and run records. Adapt existing source converters to emit normalized records and apply those records through a live-realm writer. Preserve current conversations and read state while making historical messages visible through ordinary Zulip access checks.

## Technical Context

| Area | Design |
| --- | --- |
| Languages | Python ≥3.10, Django 5.2, TypeScript, Handlebars and MDX |
| Dependencies | Zulip's Django ORM and actions, RabbitMQ workers, PostgreSQL, existing upload backends, provider clients and archive parsers |
| Storage | PostgreSQL for lifecycle and checkpoints, protected upload storage for uploaded archives, bounded worker staging for execution, local or S3 upload backend for copied files |
| Tests | Targeted Django backend tests, Node tests, browser checks including mobile review, and instrumented large-archive runs |
| Deployment | Existing Linux Cloud and self-hosted Zulip deployments |
| Performance | Median under four hours for about one million messages; at least half of typical previews ready within two minutes |
| Constraints | Two executing imports per server, eight file transfers per import, 120 seconds per file attempt and at most four attempts; support linked archives of 118 GB and 64 GB |
| Scope | Slack, Mattermost and Teams imports into existing realms; web and API parity |

## Constitution Check

**Before research** — The constitution file is an unfilled template and supplies no ratified gates. Apply the repository's conventions for API changes, migrations, testing and review.

**After design** — The design stays within the existing Django and web application. Additive migrations cover lifecycle, permissions and message ordering state. API documentation requires the OpenAPI entry, feature level and API changelog. Validate visibility, approval races, old message anchors and retry behavior before rollout. No constitution exceptions identified.

## Project Structure

```text
specs/001-import-history/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── history-import.md
└── quickstart.md

zerver/
├── actions/ and views/           # Lifecycle and API
├── data_import/                  # Source adapters and live-realm writer
├── lib/ and worker/              # Scheduling, queue and query integration
├── models/ and migrations/       # Import records, permission and indexes
├── openapi/ and tests/           # API schema and backend tests
web/src/, web/templates/, web/tests/
starlight_help/src/content/docs/
analytics/
```

## Design sequence

1. Add the realm enablement and group setting, lifecycle tables, permission checks and export-style settings panel. Expose durable progress through authorized status reads and targeted event invalidation. Wire browser approval links through the authenticated web flow.
2. Build source adapters with separate preview and execution passes. Persist immutable review revisions with normalized identity and channel impacts. Make exclusions recalculate source scope. Validate permissions and review revisions in every action that changes state.
3. Schedule via a periodic due-job scan and durable queue handoff. Atomically claim due jobs, enforce server and realm capacity, and fetch and verify the archive before mutating the live realm. Revalidate reviewed effects at the write boundary. Checkpoint each committed batch and reconcile storage copies on recovery.
4. Apply users, channels and subscriptions with existing action invariants. Materialize silent history in batches with ordinary message and attachment rows. Add chronology-aware fetch, narrow and recent-conversation behavior with access filtering and stable anchors. Cross-check the web client cache, unread handling and event initialization.
5. Add completion notices, audit records, analytics and documentation. Roll out to Cloud design partners on 2027-02-01 via a per-realm override, switch Cloud defaults on 2027-03-16, and provide a self-hosted opt-in in 13.0 with default enablement in 13.1. Publish a dedicated help article linked from the Slack, Mattermost, Microsoft Teams and Rocket.Chat guides. Keep the Rocket.Chat guide directed to new-organization imports. Validate the existing new-organization import paths throughout.

See [research](research.md), [data model](data-model.md), [interface contract](contracts/history-import.md) and [validation guide](quickstart.md).
