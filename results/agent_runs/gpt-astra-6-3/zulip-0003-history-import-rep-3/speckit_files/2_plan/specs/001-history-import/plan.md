# Implementation Plan: History import into an existing organization

**Branch** `001-history-import` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-26 · **Input** [Feature specification](spec.md)

## Summary

Build a realm-scoped asynchronous import alongside the new-organization importer. Separate metadata preview and owner consent from a resumable merge into ordinary Zulip conversations. Keep live chat available and make chronological retrieval work across old and new messages.

## Technical Context

- **Language/version and dependencies** — Repository Python ≥3.10, Django ORM, PostgreSQL, RabbitMQ queue processors, tusd, local or S3 upload storage, TypeScript, Handlebars and CSS using the pinned toolchain.
- **Platform and project type** — Zulip Linux server and Cloud web application, including mobile browser review. No new standalone service or native app UI.
- **Testing** — Django backend suites with PostgreSQL, Node tests, browser checks, controlled storage and provider fixtures, production-scale rehearsal.
- **Performance goals** — Median preview under two minutes and million-message run under four hours excluding approval and schedule waits. Demonstrate 118 GB, 2,300 people, 3.1 million messages and 410,000 files during live traffic.
- **Constraints** — Two runs per installation, eight file transfers per run, bounded memory, no global maintenance window, no message alerts, no completed-run rollback or ongoing sync.

## Constitution Check

Before research, `.specify/memory/constitution.md` contains only unratified placeholders. No constitutional rules or exceptions apply. Repository guidance requires reviewable changes, documented API evolution, migration safety, tests and visual verification. Treat permissions, network policy, migrations and cross-client ordering as explicit implementation review points.

After design, pass with no constitutional violations. Existing subsystems own storage, access checks and delivery. The design includes additive migrations, compatibility tests, operational limits and release gates. Verification of runtime behavior remains implementation work.

## Project Structure

### Documentation (this feature)

[Research](research.md) records Phase 0 decisions. Phase 1 defines [data and transitions](data-model.md), [interfaces](contracts/history-import.md) and [validation](quickstart.md). Task generation is separate.

### Source Code (repository root)

| Area | Planned integration |
| --- | --- |
| Persistence | `zerver/models/`, `zerver/migrations/`, realm group settings and audit events |
| API | New history_import modules in `zerver/views/` and `zerver/actions/`, `zerver/views/tusd.py`, `zproject/urls.py`, `zerver/openapi/zulip.yaml`, API feature level and both changelog entries |
| Execution | `zerver/data_import/` adapters, `zerver/lib/history_import/` orchestration, `zerver/worker/` processors, periodic management command and deployment configuration |
| Retrieval | `zerver/lib/narrow.py`, `zerver/lib/topic.py`, `zerver/views/message_fetch.py`, `web/src/message_list_data.ts`, `web/src/recent_view*_data.ts` |
| Settings | Sibling of `web/src/settings_exports.ts`, `web/templates/`, `web/styles/`, realm permission controls, navigation and hash routing |
| Verification and docs | `zerver/tests/`, `web/tests/`, `starlight_help/src/content/docs/`, `docs/production/export-and-import.md` |

## Integration sequence

1. Establish permission, rollout, schema and state actions (FR-29–33). Add nullable fields, batch backfills and validated constraints in separate deployable migrations. Build large message indexes concurrently. Follow realm export views for request validation and propagate group permission changes through realm events.
2. Implement setup, preview and review (FR-01–10). Normalize source metadata into the same proposed mappings used by execution. Persist preview before notifying. Scope all effects to the frozen revision. Implement the settings and mobile review flows against the contract.
3. Run a periodic due scan ordered by eligibility then ID. Lock free slot and approved row with skip-locked semantics, serialize imports per realm and enqueue on commit. Recheck due time and approval under lock. Heartbeat leases and check fencing generation on every batch. Recover lost dispatches by scan. Stream linked data anew to private staging. Validate the complete archive and compare proposed effects before destination writes. Lock and revalidate relevant identities and channels at application, handling concurrent creates as drift. Stop on later conflicts without silently broadening access or undoing committed work.
4. Apply FR-11–26 using the data model. Reuse account, group, subscription and deactivation actions with invitation and announcement side effects suppressed. Stage normalized records by stable key, resolve participant and thread references before file work, then bulk-write bounded batches of messages, attachment relations, reactions and read UserMessage rows for eligible recipients. Omit mention flags, edit history and live delivery. Preserve existing flags. Use ordinary search indexing and invalidate affected topic and recent caches after commit. Refresh open clients via a scoped refetch signal without sending historical message events.
5. Introduce chronological fetch before exposing imports. Resolve visible ID anchors to (date_sent, id), apply strict tuple bounds on either side with inclusion handled once, preserve oldest/newest and first-unread semantics. Index by realm or recipient plus date and ID after checking query plans. Use the same ordering for topic maxima, search, recent views and client insertion, with full timestamp precision available to clients. Separate ID lookup, read markers and synchronization from display order. Document API ordering and capability negotiation, test older clients and gate rollout on compatibility.
6. Finish reporting and release (FR-27–34). Aggregate weekly starts, completions, durations, message volume and failure categories by job, separating file failures. Publish **Import history into an existing organization** and replace deletion advice in the Slack, Microsoft Teams, Mattermost and Rocket.Chat import articles with links. State Rocket.Chat supports new organizations only. Document operator settings, storage, key management, capacity and recovery. Enable selected Cloud partners 2027-02-01, Cloud default 2027-03-16 and Server 13.0 opt-in, default on from 13.1. Use one server-side gate across entry points. Disable new intake if acceptance fails.
