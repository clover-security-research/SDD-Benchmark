# Phase 1 data model

Use additive Django migrations following docs/subsystems/schema-migrations.md. Deploy nullable fields first, backfill existing organizations in batches, then enforce required relationships. Initialize new realms through the same defaults. Keep feature data through operator disablement.

| Entity | Fields and invariants |
| --- | --- |
| Realm | Add can_add_feeds_group following can_create_public_channel_group in zerver/models/realms.py. Default to Members, reject Everyone. Provision one organization-controlled Feed Bot per enabled realm on demand. |
| ChannelFeed | Primary key, realm, immutable creator ID and attribution snapshot, nullable Stream FK with SET_NULL, name, topic template, interval minutes (5/15/30/60), paused flag and reason, initialized flag, revision, creation time. Require same realm throughout. Index realm and stream for lists. |
| Source fields on ChannelFeed | Safe host, public URL if demonstrably safe, auth kind, encrypted protected URL/login/header material, internal flag and approval bound to endpoint, realm and destination audience. Keep conditional ETag and Last-Modified private and scoped to final URL. Clear validators on source or credential change. |
| Health fields on ChannelFeed | Indexed next_due for runnable rows, claim UUID and expiry, last attempt/success, safe status, skipped count, first failure time, consecutive count and nullable notice message ID. Index expired claims for recovery. |
| SeenItem | Feed FK with cascade, digest of case-sensitive GUID/ID or fallback link, first_seen, nullable resulting message ID. Unique (feed, digest). Deletion of a message never removes its identity. Retain suppressed entries for the feed lifetime. |
| PersonalFeedView | Opaque ID, realm, owner, immutable path digest, normalized narrow JSON with stable channel/user IDs, indexed channel and topic lookup for moves, revision. Reuse equivalent unchanged bindings per owner. Store revocation generation on UserProfile, initially zero. Public routes need no owner row. |
| TransferEntry | Transient outline position, name, safe URL or missing marker, auth kind, channel name, template, interval, internal review flag and validation result. Never import a creator, approval, secret, validator or seen set. |
| RealmAuditLog | Actor, realm, feed ID where applicable, action and changed field names only. Include internal designation and personal reset. |

## Transitions

1. Save validates the actor, destination, source and bot subscription. Enqueue active records on commit. Imported incomplete records stay paused until repaired and explicitly resumed. Archive suspends independently of manual pause. Restore schedules eligible rows. A null destination blocks work until reassignment.
2. Claim due rows with skip-locked batches. Fetch outside the transaction. Lock again and verify claim, revision, eligibility, approval, destination and bot rights before sending. Mutations invalidate claims. Deletion cancels work. Reclaim after expiry or enqueue failure.
3. Deduplicate within the response before subtracting history. Sort newest dated first with stable ties, then undated in source order. Skip and count missing identities. On first success select three, later ten plus one overflow count if needed. Commit all seen rows, messages, validators and health together. Roll back on send failure and record failure separately under the same revision check.
4. Success including 304 clears the streak and notice reference. Failure starts or advances the streak. At three send one notice, retry if posting was unavailable. At seven continuous days edit that notice and auto-pause. Never bypass posting restrictions. Resume starts a fresh streak while retaining history.
5. Update matching topic bindings transactionally on whole moves and renames. Keep IDs across archive and membership changes. Reset atomically increments generation. Recheck generation, binding revision and visibility before responding, including conditional reads.
