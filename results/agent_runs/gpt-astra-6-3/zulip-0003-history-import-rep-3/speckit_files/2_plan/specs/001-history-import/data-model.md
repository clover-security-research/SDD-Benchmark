# Phase 1 data model

Add Django models under `zerver/models/`, export through its package and migrate additively. Use realm-scoped queries and verify foreign-key realm consistency in actions and workers.

| Record | Fields and invariants |
| --- | --- |
| Realm | Add can_import_history_group using the existing group permission machinery, backfill Administrators per realm, restrict edits to owners. Owners always pass. |
| HistoryImport | ID, realm, initiator, provider, status, revision, immutable submitted preview ID, submitter, decision actor/time, scheduled UTC instant and display zone, created/started/finished times, phase, actual counts, failure category. Index realm/created and status/scheduled time. |
| ImportSource | One per job. Exactly one private upload handle or encrypted URL, encrypted provider credentials, key version, object evidence and expiry. Use authenticated encryption with deployment-managed key and job/realm binding. Purge secrets, temporary objects and keys on every terminal transition with retryable cleanup. |
| ImportPreview | Unique job/revision, archive evidence, estimates and dates, exclusions, warnings and digest of reviewed effects. Store paged people/channel proposals by revision and source ID with destination ID or create intent, roles, activity, privacy and membership deltas. Freeze submitted versions. |
| ImportCheckpoint | Unique job/phase/partition, durable cursor, elapsed time and committed counters. Run slot has fixed ID 1 or 2, unique job, lease expiry and fencing generation. |
| ImportMapping | Unique job/kind/source key to destination ID, outcome and partition. Include messages, people, channels, reactions, memberships and files. Stable composite keys include conversation when IDs are local. File records track attempt, next retry, sanitized location, status and reason. |
| ImportEvent | Append-only job, revision, event, actor or system, time, phase duration, counts and sanitized warnings. Persist lifecycle audit references in RealmAuditLog. Unique notification intent per event/recipient/page with delivery receipt. |

## Transitions

- Setup → previewing → ready for submission. Invalid input returns actionable setup errors. Exclusion edits rebuild affected totals and effects under a new revision.
- Submission locks the row and freezes scope. An owner initiator still holding owner rights qualifies for immediate approval. Record both events. Other initiators enter awaiting approval even when an owner submits for them.
- Awaiting approval → approved or declined by the first valid owner decision. An owner may cancel any pre-run state. The initiator may cancel only before approval. Renewal and schedule edits preserve scope and decision. Reject stale revisions atomically.
- Approved → running only when due and claimed. Recheck realm, authority, archive evidence and effects before merging. Material drift invalidates consent and returns to previewing for fresh submission. An expired URL can be renewed before claim. Unverifiable input at start fails without merging.
- Running → completed or failed. Interrupted work stays running for fenced recovery. Reclaim only after lease loss and stopping prior transfers. Completed, failed, cancelled and declined are final. Exhausted individual files are reported on completion.
- Commit mappings, destination rows, progress and notification intents with their corresponding transitions. Derive totals from distinct committed outcomes. Retain reviewed summaries and audit counts after staging cleanup.

## Merge rules

Match case-insensitive real delivery email within realm, including hidden addresses. Block missing or ambiguous identities, conflicting source records and unknown participants. Apply FR-13's full table and highest rank across existing and source roles. Existing inactivity or source deletion wins. Lock affected users and serialize owner changes with ordinary owner-management actions. Validate the final active owner set before mutation. Preserve existing profile settings. Create new profiles with source name, avatar and zone, unusable password, normal SSO/reset eligibility and no invitations.

Match channels by case-insensitive name. Preserve existing settings wholesale. Create missing channels with source description and privacy. Add only current memberships. Include privacy differences, private grants, promotions and deactivations in the reviewed digest. Exclusions leave people, independent DMs and shared included files intact.

Resolve personal recipients using sender and peer, group recipients by exact sorted mapped participant IDs. Preserve original sender, timestamp, topic and supported reaction, pin/star and used emoji data. Existing emoji win. Associate files with mapped senders and authorized messages only. Keep provenance outside ordinary message presentation.
