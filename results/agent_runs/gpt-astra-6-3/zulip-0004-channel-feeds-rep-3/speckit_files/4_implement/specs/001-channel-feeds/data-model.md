# Channel Feeds data model

Proposed Django models in `zerver/models/`. Use additive migrations compatible
with the previous deployment per `docs/subsystems/schema-migrations.md`.
Backfill the realm group setting in batches before enforcing required values.
Use separate new tables for sparse reader state. No rewrite of Message.

## Realm and subscription

- Realm gains `can_add_feeds_group`, default system Members, excluding Everyone.
  Resolve group membership server-side. Associate one system-managed Feed Bot
  per realm, provisioned idempotently under lock. Keep operator network policy
  and installation keys outside realm-editable data.
- ChannelFeed has an immutable ID, realm, creator UserProfile and created time,
  Stream destination, name, topic pattern, interval in minutes (5, 15, 30,
  60), display host, public URL or encrypted address, auth kind and encrypted
  auth fields. Require realm consistency for all references. Deactivation
  preserves attribution. Validate expanded topics and message lengths against
  Zulip limits. Store explicit missing-field flags for incomplete imports.
- Keep network request state (public, pending, approved), exact approved
  target, approving admin and policy revision. Bind approval to the normalized
  target including path and query via a keyed digest. Invalidate approval on
  target change. Never inherit credentials across origins (scheme, host, port).
- Runtime fields include revision, pause reason, initialized flag, next due,
  lease token and expiry, last attempt, safe status, validators scoped to URL,
  consecutive failures, first failure time and nullable notice message ID.
  Index realm/stream for listings and next due for active rows. Reset validators
  on source or auth changes. Protect sensitive validators as secrets.
- SeenFeedItem belongs to one feed with unique (feed ID, digest of GUID/ID
  or fallback link), first observed time and optional posted message ID.
  Preserve rows when messages disappear. Cascade on feed deletion only,
  leaving all Zulip messages intact. Bulk insert all valid unique identities,
  including skipped backlog and overflow, in the delivery transaction.

## State transitions

1. Preview is transient. Save schedules an immediate check unless paused,
   incomplete or pending approval. Archive suspends work without changing
   manual pause. Restore or resume schedules eligible work. Edits increment
   revision and invalidate outstanding claims without clearing seen history.
2. Claim only eligible rows. On return lock and verify token, revision, realm
   entitlement, network approval and live destination. Discard stale work.
   Recheck bot membership and posting permissions. Abort on failed preparation.
   Commit messages, ledger, initialization, validators and schedule together.
   Empty initial success counts as initialized. Schedule from the due slot,
   skipping missed intervals. No catch-up bursts.
3. Count each failed check once. Start the clock at the first failure.
   On failure three send a single notice. At seven continuous days of failed
   checks pause and edit that notice, replacing it only if deleted. On moves
   keep old notices free of new destination details. A success including 304
   clears the streak and notice pointer. Explicit recovery from automatic
   pause begins a fresh trial. Deletion invalidates queued IDs.
4. Write RealmAuditLog events transactionally with actor, feed ID and changed
   field names only, including network changes and automatic pause. Aggregate
   counts separately from secret-bearing state.

## Personal reader state

FeedReaderState is unique per UserProfile with a monotonically increasing
generation. Increment on reset and deactivation in the account transaction.
PersonalFeedBinding stores issuance ID, realm, owner, generation, immutable
path digest, normalized narrow with stable user and stream IDs, and indexed
current stream/topic for conversation operands. Protect private search terms
at rest and omit them from telemetry. Reuse equivalent current bindings.
Retire stale generations asynchronously. Serialize issuance with topic moves
and generation changes. Preserve other search terms on moves. Public links
have no owner or stored grant.

## Transfer entry

Transient OPML outlines carry portable metadata and missing-value flags as
defined in [the contract](contracts/channel-feeds.md). Validate each outline
before persisting. A paused incomplete row may lack a URL or credentials,
but cannot activate until all requirements and approvals are satisfied.
