# Implementation Plan: History import into an existing organization

**Feature** `001-history-import` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Let an authorized manager preview Slack, Mattermost or Teams history, obtain owner authorization for specific account and audience changes, and merge it into the active organization. Separate source conversion from destination writes. Use a durable job, immutable review revision and workspace-scoped source mappings to preserve native conversations and recover interrupted work.

## Technical Context

| Area | Implementation choice |
| --- | --- |
| Language and framework | Repository Python (project minimum 3.10), locked Django 5.2, PostgreSQL ORM and SQLAlchemy narrow queries. TypeScript, Handlebars, existing Zulip settings components and Starlight MDX help. |
| Runtime and storage | Linux Cloud and self-hosted Zulip. RabbitMQ queue processors for asynchronous work, PostgreSQL for durable decisions/checkpoints, existing local or S3 upload backend for files, restricted worker scratch space for verified execution input. |
| Integration | Realm group permissions, tusd, OutgoingSession/Smokescreen, provider directories, Notification Bot, realm audit log, native message search and authorization. No separate web application or external workflow service. |
| Tests | Django `ZulipTestCase`, existing importer fixtures, OpenAPI tests, Node and Puppeteer suites, staged load trials. |
| Performance | Two runs per installation, eight in-flight file transfers per run across all workers. Target median preview under two minutes and median elapsed processing under four hours for one million messages. Exercise a 118 GB linked Slack ZIP with 2,300 people, 3.1 million messages and 410,000 files while the pilot is active. |

## Constitution Check

**Before research.** The repository constitution contains only unfilled template fields and defines no ratified gates. Apply the supplied Zulip contribution rules. Review the readers as well as the writer, keep the new-realm path covered, use feature gates, document API changes and test authorization, retries and live traffic.

**After design.** Planning gates pass. The design identifies the required schema, API, security and performance reviews. Before rollout, validate migrations on production-sized tables, authorization at every entry point, and end-to-end performance against the targets. These are implementation and release checks.

## Project Structure

| Repository area | Responsibility |
| --- | --- |
| `zerver/models/`, `zerver/migrations/`, `zerver/actions/` | Job lifecycle, permission group, source mappings, atomic merges, audit and notifications. |
| `zerver/views/`, `zproject/urls.py`, `zerver/openapi/`, `api_docs/` | Authenticated management and upload endpoints, chronological fetch mode, feature-level and changelog entries. |
| `zerver/data_import/`, `zerver/lib/`, `zerver/worker/`, `zerver/management/commands/` | Shared converter helpers, archive preview and execution, protected transfer, scheduling, reconciliation and query changes. |
| `web/src/`, `web/templates/settings/`, `web/styles/` | Organization permissions, import list, wizard, approval detail, phase banners and chronological reading. |
| `zproject/default_settings.py`, `puppet/`, `analytics/` | Availability, worker and scheduler deployment, storage/egress configuration and reporting. |
| `zerver/tests/`, `web/tests/`, `web/e2e-tests/`, `starlight_help/src/content/docs/` | Integration, browser and regression coverage, user-facing documentation. |

The planning artifacts are [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/history-import.md) and [validation guide](quickstart.md).

## Implementation sequence and release gates

1. **Establish storage and authority (FR-001–005, 027, 029–032).** Add tables and scoped uniqueness/indexes, populate the default group for existing realms and initialize new realms through normal realm creation. Introduce availability and effective-capability fields for settings. Use additive migrations and build large message-table indexes concurrently in separate migrations. Make gated APIs and background claims share authorization logic. Keep links independent of the upload size setting.
2. **Produce the reviewable snapshot (FR-003–010).** Validate upload capability or remote identity; run source-specific metadata adapters. Cache per-channel contributions so exclusions update included messages, account/access changes and deduplicated file counts. Show dates, estimates, destination visibility and role changes on the submitted revision. For privacy, bind review to effective access policy and principals gaining access, including broader destination audiences. Authenticate the manager's directory access and verify provider workspace identity. Send owner DMs after durable submission. Use an atomic scheduler claim for due approvals, including late approvals.
3. **Apply verified mappings and historical content (FR-011–026).** Preflight immutable bytes and compare access-sensitive facts before writing. Build the normalized source records in bounded batches on disk. Plan parent topics before their replies; use stable conversation keys for DMs. Realize account, channel and subscription changes, then files, messages and dependent metadata with checkpointed writes. Use at most eight transfer permits, bounded timeouts and three retries after the initial transient failure. A permanent or exhausted file failure falls back to the original link and enters the final report. Render successful local links on initial insertion to avoid creating edit history. Exercise sender ownership and per-conversation attachment access, including private DMs. Do not fetch excluded-only files.
4. **Deliver chronology through normal reading paths (FR-019–022).** Extend anchor resolution, before/after predicates and indexes for the (date_sent, id) order. Inspect topic lists, recent conversations, DM summaries, web selection, binary searches and live-event insertion for max-ID assumptions. Keep IDs stable for links, receipts and event replay. Refresh affected clients after committed batches or completion without generating message alerts. Verify no stale search results, skipped pages, badges or new Mentions entries while new messages arrive.
5. **Complete the settings and operator surfaces (FR-027–032).** Show all four progress phases and separate estimates from final counts. Deliver completion totals and safe failed-file detail to current owners and creator. Record elapsed phase times, redacted warning/error codes and per-file response status. Aggregate weekly starts, completions, message counts, run duration and categorized failures from durable records; count each started run once. Measure ticket deflection against the comparable prelaunch rate (70% in 60 days), distinct completing Cloud realms (20 in 30 days from GA), and failed/started runs (under 5%). Record preview and active processing distributions separately from approval/schedule waits.
6. **Roll out after acceptance.** Gate both UI and API for selected Cloud partners on 2027-02-01 and default on for Cloud on 2027-03-16. Server 13.0 requires explicit operator opt-in; switch the default in 13.1 and preserve explicit overrides. Validate provisioning, private-store configuration, scratch capacity, cleanup and worker recovery before enablement. Publish **Import history into an existing organization**, link from all four source guides, and identify Rocket.Chat as supporting only new organizations. Preserve existing new-organization commands and help paths. Keep the welcome announcement optional.

## Complexity Tracking

No constitution exceptions. Review chronology, scoped import permissions and the live merge separately so each can be validated before enabling the feature.
