# Implementation Plan: History import into an existing organization

**Feature** `001-history-import` · **Date** 2026-12-26 · **Input** [Feature specification](spec.md). Spec Kit resolves this feature in a detached checkout.

## Summary

Add an owner-authorized merge into a live realm. A manager previews an authenticated source export, reviews proposed identity and access changes, and submits a specific revision. A background worker streams and verifies the approved revision, converts it into resumable batches and appends ordinary Zulip history. Preserve destination identifiers so existing links, replies, subscriptions and active sessions survive the migration.

## Technical Context

| Area | Design basis |
| --- | --- |
| Runtime | Existing Linux Zulip server and desktop/mobile web app. Python ≥3.10, Django 5.2 from `uv.lock`, TypeScript, Handlebars and CSS. |
| Persistence | PostgreSQL for approval, identity maps, native history, progress and transactional checkpoints. Private deployment storage for staged data and uploads. RabbitMQ wakes workers. PostgreSQL remains authoritative across redelivery. |
| Testing | Django backend and converter tests, OpenAPI tests, Node web tests and browser trials. Exercise local and object upload backends. |
| Load | Median representative preview within two minutes, median one million messages under four hours. Validate 118 GB, 3.1 million messages, 2,300 people and 410,000 files alongside live traffic. Budget temporary disk and object storage per admitted job before download. |
| Capacity | Two executing runs server-wide across processes and realms, eight concurrent file transfers per run, bounded conversion batches. Schedule and approval waits excluded from duration. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contains an unratified template with no project-specific principles. Apply the supplied Zulip contribution rules, including compatibility, migration review, tests, API changelog and help documentation. After design, the plan retains existing converter entry points, requires expand-first schema and index deployment, and requires permission, retry, client ordering and throughput tests before rollout. Both planning gates pass. Runtime acceptance remains an implementation deliverable.

## Project Structure

### Documentation for this feature

- [Research and decisions](research.md)
- [Data model and lifecycle](data-model.md)
- [Interface contracts](contracts/)
- [Quickstart and acceptance trials](quickstart.md)

### Source code in the repository

| Existing location | Implementation responsibility |
| --- | --- |
| `zerver/models/`, `zerver/migrations/`, `zproject/` | Realm permission and availability, run records and constraints, migration-safe indexes, routes and settings. |
| `zerver/views/`, `zerver/actions/`, `zerver/lib/` | Realm-scoped views, validated transitions, audit and bot messages, selective archive I/O, native merge operations and upload authorization. Use realm export views/actions and tusd hooks as patterns. |
| `zerver/data_import/`, `zerver/worker/`, `zerver/management/commands/` | Reusable source conversion, dedicated long-running job consumption, due-run and interrupted-job dispatch. Keep the new-realm path in `zerver/lib/import_realm.py` independently testable. |
| `zerver/lib/narrow.py`, `web/src/message_list_data.ts`, `web/src/recent_view_data.ts` | Chronological fetching, window management and recent-conversation selection. |
| `web/src/settings_exports.ts`, `web/templates/settings/`, `web/styles/` | Follow organization export settings for list, progress, preview, banners and navigable approval page. |
| `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/`, `docs/production/` | Document REST permissions, events, compatibility and feature level using the double-entry API changelog. Add operator and manager guides. |
| `analytics/`, `zerver/tests/`, `web/tests/` | Weekly aggregation, regression fixtures, access-control and ordering tests. |

## Delivery design

1. **Establish scope and trust (FR-001–004).** Gate views, actions and uploads in the destination realm. Resolve the creator's current permission on each action. Bind upload receipts and credentials to one run. Read linked archive metadata by bounded range requests. Verify source authority independently of user-supplied email, role and membership claims. Store a versioned review of the archive, resolved target IDs, effective access changes, exclusions and counts. Show role elevations, deactivations and subscriptions into private channels explicitly.
2. **Authorize and claim (FR-005–006).** Use one row-locked transition service for API requests, decisions and the scheduler. Write the audit record and durable notification intent alongside the transition. An owner submitting their own run approves that revision. Dispatch due, approved jobs through the same service. Allocate one of two database-backed execution slots atomically. Fence each committing worker with its claim generation and release capacity on exit. Reclaim abandoned claims only after fencing stale workers.
3. **Merge into live data (FR-007–011).** Share source parsing and topic conversion with the three converters. Build source-to-native maps in dependency order. Use native actions or focused batch equivalents with equivalent permission, system-group, subscription, recipient, cache and search effects. Suppress invitation and message-delivery side effects. Revalidate approved deltas under the same transaction/locks as each access-changing write. Pause on drift and carry committed checkpoints into a revised review. Prevent a second run in the same realm from racing a conflicting merge using per-realm execution serialization.
4. **Expose time order.** Existing code compares IDs to paginate and to select recent messages. Add an opt-in sent-time retrieval order using exact database time and immutable ID as tie-breaker, resolve numeric anchors inside the authorized narrow, and use that tuple for windows in both directions. Include a lossless key for clients where displayed timestamps lose precision. Use this mode for channel, topic, DM, search and recent-conversation web views. Update binary searches, cache boundaries, local echo reconciliation and latest-message selection together. Keep existing API ID ordering available. Deploy concurrent composite indexes after measuring plans for selective and broad narrows. Refresh stale windows after committed history becomes visible without generating a new-message notification per imported row.
5. **Files and progress (FR-012–014).** Stream files with eight bounded workers, one initial attempt and three retries with backoff, 120-second request timeout per attempt. Track outcomes by source identity and ownership. Stage durable objects before claiming the message links. Reconcile objects left by aborted transactions. Attach shared objects only to authorized messages and never broaden access via excluded messages. Preserve original links on exhaustion and expose safe failure details. Publish phase counters from committed work. Use ordinary Notification Bot messages for milestones and leave the welcome announcement to the manager.
6. **Operate and release (FR-015–016).** Emit audit transitions, phase timings, warnings, failure reasons and safe location/status summaries. Deduplicate completion notices to creator and current owners, including when reports need multiple pages. Destroy stored credentials and renewable link secrets on terminal transitions, sweep abandoned staging, and retain redacted audit and completion summaries. Cloud partner allowlist begins 2027-02-01, Cloud default begins 2027-03-16. Self-hosted 13.0 defaults off with administrator opt-in via `HISTORY_IMPORT_ENABLED`; set the 13.1 default in its release configuration. Document and test the effective availability matrix and a switch to stop new admissions. Link the workflow from Slack, Mattermost, Microsoft Teams and Rocket.Chat help articles, identifying Rocket.Chat as new-organization only.

## Verification and rollout

Deploy schema and compatible read paths before enabling any writers. Run the [quickstart](quickstart.md) at each release gate. A failed correctness, authority, file privacy or capacity trial blocks enablement. Disable new starts during incident response and retain committed history and checkpoints for operator diagnosis. A completed merge has no single rollback operation.

Aggregate weekly starts, completions, failure reasons, volumes and runtime from run transitions. For SC-001 compare existing-organization support ticket rates across equal 60-day windows around launch. For SC-003 count distinct Cloud realms completing in the first 30 days after GA (target ≥20). For SC-004 divide terminal failures by approved starts in a closed cohort (target <5%). Use the source-by-source and large-workspace trials for SC-002, SC-005 and SC-006.
