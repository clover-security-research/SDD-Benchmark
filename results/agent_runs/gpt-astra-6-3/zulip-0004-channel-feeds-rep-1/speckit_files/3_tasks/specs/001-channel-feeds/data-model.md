# Channel Feeds data model

Use Django models and PostgreSQL constraints. All lookups start from the request realm or the worker's verified realm. Reject cross-realm references in actions, including moves and imports.

## Organization and authority

- Realm.can_create_feeds_group references a protected realm group. Default Members, allow Nobody, disallow Everyone. Add nullable, populate existing realms in batches, enforce non-null and initialize new realms.
- Provision one realm-local service bot under a unique realm binding on first use. Lock creation, reserve identity, restrict interactive use and ensure private membership in the destination transaction. Remove unused managed memberships after moves or deletion. Never grant channel access to a maintainer through the bot.
- UserProfile.feed_link_generation defaults to zero. Increment atomically on reset and deactivation, including bulk paths. Reactivation retains the increment.

## ChannelFeed

- Primary key, realm, destination Stream, immutable creator UserProfile retained on deactivation, created time, name, topic template, interval constrained to 5/15/30/60, configuration revision. Validate lengths against channel message limits after expansion. Only expand literal {feed} and {author}. Missing author uses name. Missing title defaults to host.
- Store safe display host, public export eligibility, auth enum, setup requirements and company approval bound to the approved destination. Encrypt address, Basic pair or header pair and response validators with fresh nonce per write, key ID and authenticated realm/feed/field context. Provision keys outside PostgreSQL, back up separately, rotate by re-encryption before retiring old keys. Missing keys fail closed. Never expose ciphertext through serializers or generic realm exports.
- Store initialized flag, pause reason (manual, setup, approval, failure or null), next_due, lease token/expiry, last attempt/result/success, consecutive failures, first failure time and nullable notice Message reference. Index due time for unpaused rows and realm/stream for listing. Archival is a separate Stream condition.
- Save active → due immediately. Paused → no claim. Resume after prerequisites → due immediately. Restoration re-enables eligible checks. Mutations invalidate outstanding leases by revision. Source or auth changes clear validators and obsolete health state while retaining initialization and history. Disablement freezes work, including queued jobs. Delete cascades local history and destroys credentials, preserving messages.
- Failed attempt → retain validators and history, increment streak, set first failure once. At three send one notice to the template topic with name fallback. At seven elapsed days of continuous failure edit that notice and pause. If deleted, do not recreate it. Success including 304 clears streak and notice pointer. Manual resume after failure starts a new streak.

## SeenItem

Unique (feed, keyed digest of opaque GUID/ID or fallback link), first_seen and nullable delivered Message with SET_NULL. Use a stable digest key separate from rotating encryption keys. Keep rows for subscription lifetime, including older and summarized items. Deletion of a message never reopens delivery.

## ViewLink

Random unique ID, realm, personal owner or public scope, generation at issuance, protected original path and parsed terms, mutable stream IDs and topic target. Index realm/target stream/topic for moves. Validate owner and scope consistency. Store DM participants by IDs. Use stable IDs for resolved channel and user operands, preserving all other filter semantics. Apply move tracking to explicit topic targets. Serialize full moves and link issuance with consistent destination locking. Retain original signature input through chained moves. Public links retain their original public scope and never follow a move into private history. Format is selected per request.

## Transfer and telemetry

TransferOutline is transient, with outline index, display fields, optional public address, auth mode, missing fields and resolved channel. Discard uploaded data after processing. RealmAuditLog stores actor, subject ID, timestamp, operation and changed field names only. Keep daily realm counts for individual deliveries, failures by bounded cause, reader requests and result hits, plus active and total subscription snapshots. Exclude addresses, paths, terms and message data from labels.
