# Implementation Plan: Import history into an existing Zulip organization

**Feature** `001-history-import` · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add a previewed, owner-authorized merge into a live realm alongside the existing new-organization import. Separate source interpretation, approval of destination effects, and restartable writes. Historical and native messages share stable IDs, normal search and access checks, and a sent-time display order. The control plane and ingestion workers live in Zulip's existing Django application.

## Technical context

| Area | Design |
| --- | --- |
| Languages and platform | Repository-supported Python 3.10+, Django on Linux, PostgreSQL, RabbitMQ workers, TypeScript, Handlebars and CSS. Web settings on desktop and mobile browsers, authenticated REST API, Cloud and self-hosted. |
| Persistence | PostgreSQL for workflow, mappings, delivery and checkpoints. Configured local or object upload storage for restricted staging and ordinary final attachments. Deployment-managed keys protect temporary credentials. |
| Budget | At most two running imports per installation, eight concurrent file transfers per run. Median execution under four hours per million messages (at least 69.5 messages/second end to end). Majority of previews within two minutes. Exercise ZIP64 with the 118 GB, 2,300-person, 3.1-million-message, 410,000-file Slack case. |
| Validation | Django tests, OpenAPI checks, Node tests, Puppeteer desktop/mobile, migration tests, EXPLAIN ANALYZE and timed production-shaped workloads with concurrent sends. |

## Constitution check

Before research, the repository constitution contains only template fields and examples. It imposes no ratified gates. Apply AGENTS.md review, testing, accessibility, API compatibility and commit discipline. After design, the merge has explicit permission and visibility boundaries, additive migrations, a compatible read API and independent regression coverage for new-realm imports. No constitution exception is required. Schedule schema, security, query performance and cross-client review before enabling the rollout.

## Project structure

| Location | Responsibility |
| --- | --- |
| specs/001-history-import/ | [Decisions](research.md), [data model](data-model.md), [contracts](contracts/history-import.md), [validation](quickstart.md). |
| zerver/models/, zerver/migrations/, zerver/actions/, zerver/views/, zproject/urls.py | Realm permission, run persistence, audit and bot delivery, upload claims, lifecycle API. Follow realm export patterns. |
| zerver/data_import/, zerver/lib/, zerver/worker/, zerver/management/commands/, puppet/ | Source adapters, bounded archive inspection, durable merge and dedicated ingestion workers, scheduled dispatch and service configuration. |
| zerver/lib/narrow.py, zerver/lib/topic.py, zerver/lib/message.py, web/src/ | Chronological history, search, latest topics/DMs, pagination and list caches. |
| web/src/settings_exports.ts, web/templates/settings/, web/styles/ | Model the import list on the exports panel and add a separate import detail/review view. |
| zerver/openapi/zulip.yaml, api_docs/, starlight_help/src/content/docs/, docs/production/ | Endpoint, feature-level and operational documentation, source coverage and migration guidance. |
| zerver/tests/, web/tests/, web/e2e-tests/ | Source fixtures, backend authorization/concurrency tests, client and mobile workflow coverage. |

## Integration sequence

1. **Persist and authorize (FR-01–04, FR-20–21).** Add nullable/backfilled realm permission using the system Administrators group and owner-only setting mutation. Introduce run, slot, mapping and audit records. Gate by deployment switch and per-realm rollout. Keep upload-size enforcement independent of HTTPS intake.
2. **Preview (FR-03–08).** Implement realm-bound uploads and trusted remote access. Build per-conversation summaries and mapping deltas from the archive and current realm. Persist the preview before sending the ready notification. Use conditional requests for archive stability. Reject a scoped preview that would remove the last active owner. Revalidate membership, visibility and role effects before execution. Serialize submissions, approvals, cancellations and scheduling.
3. **Execute (FR-09–19).** Stream the approved archive into bounded, restartable staging; validate identity/index before writes. Resolve users, channels, recipient sets and current memberships, then prepare referenced emoji and attachments. Transfer files using at most eight concurrent requests and a 120-second wall-clock deadline per attempt. Allow three retries after the first transient failure with persisted exponential backoff. Use unique object keys and publish an attachment only with valid destination ownership and message claims. On exhaustion retain the original link and record the failure. Commit messages in bounded batches with read flags, supported reactions/stars/pins, rendered content, normal search indexing and associated file claims. Reuse Zulip's account/group/cache maintenance on changes while suppressing invitation and historical delivery side effects. Report committed counts for archive download, conversion, file download and writing. Keep separate native traffic and worker capacity.
4. **Integrate history reads (FR-13–15).** Implement the ordering contract end to end, including live insertion and refetch after backfill. Add concurrent database indexes for chronological realm/recipient scans where query plans justify them. Exercise private subscription history boundaries and DM participant sets on fetch, search, recent views and file access. Benchmark deep anchors before release.
5. **Ship controls and documentation (FR-01–08, FR-19–22).** Implement responsive review, decision, progress and announcement paths. Publish *Import history into an existing organization*, link the Slack, Mattermost, Microsoft Teams and Rocket.Chat guides; identify Rocket.Chat's new-organization-only workflow. Document source coverage, preparing indexed links, credential cleanup, authorized private storage and partial failures. Add OpenAPI operations and matching unmerged changelog entry via tools/create-api-changelog.
6. **Roll out and measure.** Enable design-partner Cloud realms February 1, 2027, target general Cloud availability March 16, 2027, and ship Server 13.0 opt-in with default enablement in 13.1. Monitor weekly starts, completions, distinct realms, execution durations, phase breakdowns, message volume and failure reasons. Log sanitized source warnings and HTTP status without query strings, headers or credentials. Compare first 30 days to the 20-Cloud-realm adoption target, failed/started runs to 5%, and comparable 60-day support rates to the 70% deflection target. Exclude scheduling and approval waits. Suspend new starts with the switch during an incident. Preserve committed content and expose partial counts.

## Verification gates

Release depends on the scenarios in quickstart.md, unchanged new-realm converter tests, reviewed migrations, desktop/mobile settings checks, and measured preview/run budgets. Record throughput, peak temporary storage/memory, API latency during writes and pagination query plans on representative infrastructure. Benchmark results belong to implementation verification.
