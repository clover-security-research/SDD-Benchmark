# Phase 0 research

## Existing organization writes

**Decision** — Extract pure source parsing and topic helpers from `zerver/data_import/{slack,mattermost,microsoft_teams}.py` behind iterable adapters. Stage normalized records on private disk with indexed source keys. Use realm-scoped Django actions for account and subscription changes and a dedicated silent bulk message writer.

**Rationale** — `zerver/actions/data_import.py` uses preregistration and `zerver/lib/import_realm.py` builds a realm. Their ID remapping and initialization assumptions do not hold in a live pilot. Ordinary sending also triggers delivery effects.

**Alternatives considered** — Restoring a realm or replaying the send API risks overwrites or alerts. Keep existing converter entry points and regression fixtures intact.

## Selective preview

**Decision** — Support seekable ZIP including ZIP64 via bounded HTTP 206 reads with validated Content-Range, length and stable provider object version or scoped strong ETag. Bind the canonical resource, validator, length and directory digest to review. Require conditional reads throughout. Accept renewed signatures only for the same proven object. Reject full responses before consuming bodies.

**Rationale** — Slack dated JSON entries support size estimates calibrated against fixture message counts. Read conversation manifests and paginated Slack users.list. Teams separates usersList, teamsList, teamMembers and channels from messages. Mattermost import.jsonl or export.json can interleave posts and metadata. Read a bounded ordered metadata prefix where sufficient. Count unique referenced files per selected scope and derive date extrema from dated entries or metadata. For missing per-conversation statistics or inseparable metadata, support a history-index.json member generated locally by a streaming management command using the same adapters. Validate against conversion before writes. Uploaded archives can be scanned locally.

**Alternatives considered** — A directory alone cannot always attribute files to channels. Reject insufficient linked layouts with upload or indexing instructions. Never infer zero or silently scan the remote archive. Benchmark native and indexed layouts separately.

## Authorization and execution

**Decision** — Follow group settings in `zerver/models/realms.py`, export views and `web/src/settings_exports.ts`. Reuse tusd size checks in `zerver/views/tusd.py` with authenticated realm-bound upload claims. Follow the periodic command pattern of deliver_scheduled_messages and dispatch dedicated queue workers with database leases.

**Rationale** — Browser timers cannot guarantee scheduled execution. PostgreSQL transactions can serialize owner decisions and enforce shared capacity across processes.

**Alternatives considered** — Per-process semaphores overbook capacity. Long transactions block live use. Keep network work outside write transactions.

## Chronology

**Decision** — Add opt-in sent-time ordering with a stable ID tie break. Preserve legacy API ordering for existing clients.

**Rationale** — `zerver/lib/narrow.py` pages by ID and `web/src/message_list_data.ts` sorts by ID. New imports receive higher IDs even when older.

**Alternatives considered** — Client-only sorting misses page boundaries. Renumbering breaks links and cursors. Older clients require separate adoption for chronological display.
