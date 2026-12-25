# Implementation Plan: History Import

**Branch** `001-history-import` (detached checkout) | **Date** 2026-12-25 | **Spec** [History Import](spec.md)

**Input** [Feature specification](spec.md)

## Summary

Add a realm-scoped workflow for merging Slack, Mattermost and Microsoft Teams history into a live organization. Separate review and approval from asynchronous conversion and resumable writes. Preserve ordinary access checks and keep new-organization imports independent.

## Technical Context

- **Language/version** Python ≥3.10 per pyproject.toml, repository TypeScript and Handlebars.
- **Primary dependencies** Django, PostgreSQL, RabbitMQ queue workers, tusd, existing upload backends and Zulip web settings infrastructure.
- **Storage** Durable job metadata and receipts in PostgreSQL, private uploads and bounded worker scratch space for conversion.
- **Testing** Zulip Django, OpenAPI, Node and browser suites plus controlled load trials.
- **Target platform and type** Cloud and self-hosted Linux web application with responsive browser settings.
- **Performance goals** Median preview below two minutes and one million messages below four hours from actual start, including file transfer.
- **Constraints and scale** Two runs per server, eight concurrent transfers each, 5,000-message commits, live traffic, 64 and 118 GB archives up to 3.1 million messages and 410,000 files.

## Constitution Check

**Before research — Pass.** The constitution contains unratified template placeholders only. Apply AGENTS.md, existing repository tooling, tenant isolation and the feature acceptance criteria. No additional constitutional gates apply.

**After design — Pass.** The design identifies additive migrations, API compatibility, access checks, operational limits, regression tests and documentation. Require review of migrations, outbound networking, account changes and chronological query plans before rollout. Performance targets remain validation criteria.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [Data model](data-model.md) · [Interface contract](contracts/history-import.md) · [Validation guide](quickstart.md)

### Source code (repository root)

| Area | Existing and proposed integration points |
| --- | --- |
| Persistence and permissions | zerver/models/realms.py, zerver/models/history_import.py, zerver/migrations/, zerver/lib/events.py |
| HTTP and actions | zproject/urls.py, zerver/views/tusd.py, zerver/views/history_import.py, zerver/actions/history_import.py |
| Conversion and execution | zerver/data_import/, zerver/worker/, zerver/management/commands/, zproject/default_settings.py |
| Reading history | zerver/lib/narrow.py, web/src/message_list_data.ts, web/src/pm_conversations.ts, web/src/stream_topic_history.ts |
| Settings | web/src/settings_exports.ts as reference, web/src/settings_history_import.ts, web/src/group_permission_settings.ts, web/templates/settings/, web/styles/ |
| Verification and docs | zerver/tests/, web/tests/, zerver/openapi/zulip.yaml, api_docs/, starlight_help/src/content/docs/ |

## Implementation design

### Review and authorization (FR-001–010)

Centralize availability in server policy. Enable selected Cloud realms from 2027-02-01 UTC and all Cloud realms from 2027-03-16. Default Server 13.0 off with operator opt-in and 13.1 on. Recheck at submission and claim. Keep authorized inspection and cancellation available when disabled. Implement the [contract](contracts/history-import.md) and [state machine](data-model.md) together. Notify creator on preview readiness and all owners on delegated submission with scope, risks and a review link. Recompute selected conversation totals including shared file references, retaining all people and independent DMs.

### Execution and trust boundaries (FR-019–024)

A supervised periodic command scans due approvals and expired leases. Lock a free slot and eligible job in one transaction, record start and enqueue on commit. Heartbeat leases and fence every commit by generation. Requeue abandoned work, release slots on exit and prevent overlapping runs in one realm. Deploy queue configuration and scheduler on Cloud and self-hosted systems.

Use [selective reads](research.md) for preview. At execution stream the current archive to private scratch with disk admission checks, safe paths, entry and expansion limits. Reject symlinks, duplicate paths and malformed archives. Validate HTTPS, resolved and connected addresses and each redirect against outbound policy. Permit private stores only by explicit operator rules. Strip authorization on redirects and attach Slack or Graph credentials only for approved source origins. Redact request bodies, query strings, sensitive paths and message content from logs, errors and bot messages.

Convert included data before destination changes. Run eight file transfers per job with 120 seconds per attempt and retries after 1, 2 and 4 seconds. Stage successful bytes privately under deterministic keys, then claim sender-owned uploads through Zulip attachment handling when writing messages. Preserve original links on exhausted failures. Track bytes for archive download and record counts for conversion, files and writes.

### Live merge and reads (FR-011–018, FR-021)

Resolve [mappings](data-model.md) against current realm data. Preserve matched profiles. Create new accounts with source name, avatar and time zone where available, unusable passwords and no invitation. Keep standard authentication and recovery. Use existing role and deactivation actions with historical notifications suppressed. Preserve matched channel settings and subscriptions. Create missing channels with source description and privacy, adding current members only. Resolve exact DM recipients through existing recipient helpers. Reuse Slack thread, Mattermost reply and supported Teams grouping, defaulting unthreaded topics to `imported from <source>`.

Sort staged messages by original time and stable source key. Commit each 5,000 and final remainder with receipts, sender, date, rendered content, attachment associations, read UserMessage rows for eligible recipients, supported reactions, pins and stars. Import only used custom emoji and prefer existing names. Suppress historical mention flags, edit entries, delivery queues and live message events. Preserve search indexing and cache invalidation. Commit prerequisite entities with receipts too. Reconstruct lost staging from verified input and skip committed work. Never overwrite live messages or clear existing unread state.

Index realm/recipient and (date_sent, id) as appropriate using concurrent index migrations verified with EXPLAIN. Implement bidirectional keyset paging, including search, topic and DM narrows. Use the same precise key for web merges, binary searches and recent conversation summaries. Keep ID-based event and unread cursors separate. Refresh affected ranges and summaries via access-filtered invalidation after commits, including partial failure. Verify concurrent sends and equal times.

### Results and release (FR-022–025)

Deliver reconciled summaries to creator and current owners once each, splitting sanitized failure lists into numbered bot messages within size limits. Keep announcements separate. Aggregate audit data weekly by source and outcome with starts, completions, durations, message totals and failure reasons. Track the [acceptance measures](quickstart.md).

Document endpoints, registration and event changes with tools/create-api-changelog, matching api_docs/unmerged.d and OpenAPI feature notes. Publish **Import history into an existing organization** and link from import-from-slack.mdx, import-from-mattermost.mdx, import-from-microsoft-teams.mdx and import-from-rocketchat.mdx. Replace supported-source deletion guidance and retain Rocket.Chat new-organization limits. Document indexing, rollout, key management, storage, queue operation and recovery for operators.

## Complexity Tracking

No constitutional exceptions. Keep converter extraction independently testable before adding live merge behavior.
