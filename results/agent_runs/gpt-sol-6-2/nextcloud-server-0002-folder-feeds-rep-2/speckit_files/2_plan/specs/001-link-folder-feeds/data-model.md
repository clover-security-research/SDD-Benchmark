<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Data model

Use Files app migrations and typed mappers. All times stored as UTC instants except local schedule fields and allowance date. Counts and byte quantities use 64-bit integers.

| Entity | Fields and relationships |
|---|---|
| Folder feed | ID, canonical destination storage and folder file ID, owner UID, creator UID, display name, configured filename, confidential source URL, source origin, auth mode and encrypted credentials, schedule kind/local day/time, next due time, pause reason, consecutive failures, revision, nullable managed file ID and committed digest, latest run summary, optional trigger token digest and encrypted original, encrypted signing key. Index by destination and due time. Enforce at most one feed per managed file and unique trigger digest. |
| Transfer attempt | ID, optional feed ID, initiator kind (import, initial, schedule, manual, trigger), nullable actor UID or trigger client IP, charged UID, import destination or feed revision, encrypted source/auth snapshot or override as needed, filename or override, due slot, state, claim and expiry, received bytes, timestamps and safe result code. Link import is an attempt with no feed and an authenticated requester. Index dispatchable states and deduplicate scheduled occurrences by feed and due slot. |
| Managed file | Existing Files node, versions and shares, referenced by stable file ID with storage context. Unique feed ownership begins only on first successful publication. |
| Daily allowance | Unique charged UID/local date, consumed and outstanding reserved bytes. Per-attempt reservations record admitted capacity and finalized consumption so settlement is idempotent. Purge records after seven days. |
| Trigger admission | Feed ID and admitted request time, indexed for atomic pruning and counting in a trailing 60-second window. |
| Instance policy | Files app config for master and feeds switches, normalized host rules, byte ceilings and minimum recurrence interval. Revision or equivalent synchronization invalidates stale publication decisions. |
| Usage aggregates | Local opt-in counters by day, schedule kind and run size bucket, plus expiring keyed repeat-upload observations. Export only aggregate metrics. |

Validate names against Files rules and verify canonical folder eligibility independently of user-visible paths. An edited origin requires replacement credentials or an explicit switch to no sign-in. Protect URLs and one-run payloads that may contain confidential components. Remove run secrets and overrides after terminal settlement. Retain only compact status and accounting details needed for reconciliation and supported reporting.

## State transitions

- Creation stores an active feed and an initial queued attempt together. A repairable dispatcher schedules jobs for committed attempts. A triggered feed has no next periodic slot.
- An attempt moves from queued to claimed, then to success, unchanged, failed or skipped. An expired claim loses publication authority. A committed publication can be reconciled by its attempt ID without repeating a write or version. A lost or indeterminate transfer settles conservatively and prior reserved bytes remain charged as applicable.
- Success and unchanged reset failure count. Failure increments it and the fifth consecutive failure pauses the feed. Skips leave the count alone. Pausing invalidates queued and current attempts. A creator eligibility pause requires an eligible member to recheck access and take over on resume. Resume resets failures.
- Folder rename or move keeps the feed bound to the same folder. Where a move produces new storage identifiers, rebind using the Files move result and revalidate eligibility before the next publication. Deleting the destination or managed node removes the feed and revokes the trigger. Deleting through feed controls leaves the file in Files.
- On first publication, allocate the managed node only after checking for a conflicting name. Later commits preserve identity and reject another node at the intended name. The first successful run after a filename override restores the configured name even for identical bytes. Renaming identical content leaves the version count unchanged.
