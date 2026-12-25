# Research: Compliance Export & eDiscovery API

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Findings come from reading this checkout (Zulip 14.0 development, feature level 526).
Nothing here has been executed yet; items marked **Verify first** need a failing test
before the code that relies on them is written.

## R1. Where content is actually destroyed

**Decision**: Preserve content at the points where it is *permanently destroyed*, not where users delete it.
Ordinary deletion keeps using `move_messages_to_archive` unchanged.

| Path in the code | What it destroys today | Required change |
|---|---|---|
| `clean_archived_data` (`zerver/lib/retention.py`) | `ArchiveTransaction` rows older than `ARCHIVED_DATA_VACUUMING_DELAY_DAYS`, cascading to archived messages, reactions, submessages and user messages | Split out held rows first (R3) |
| `do_delete_old_unclaimed_attachments`, `get_old_unclaimed_attachments` | Files and rows for uploads that no message references after 5 weeks, including files detached by editing a message | Preserve, then remove the visible row (R4) |
| `delete_old_unclaimed_attachments --clean-up-storage` | Any stored file with no `Attachment` or `ArchivedAttachment` row | Also check `PreservedAttachment` |
| `remove_attachment` (`zerver/lib/attachments.py`) | File and row immediately, when a user deletes an upload | Preserve, then remove the visible row |
| `do_delete_user_core` (`zerver/actions/users.py`) | All the user's `UserMessage` and channel `Subscription` rows, name, email and settings. It does this *before* deleting their messages | Snapshot identity and receipt evidence first (R2) |
| Cross-channel moves in `zerver/actions/message_edit.py` | `UserMessage` rows of users losing access | Record receipt evidence first |
| `merge_streams` (`zerver/actions/streams.py`) | Changes `recipient` in bulk, without edit history | Record receipt evidence first |
| `do_remove_reaction` | The `Reaction` row, with no archive | Copy to `PreservedReaction` |
| `do_scrub_realm`, `do_delete_realm` | Attachment files immediately; whole organization | Refuse while holds are effective (R6) |

These need no change: retention archiving and all message deletion (they only move rows to the archive);
content edits (`edit_history` keeps `prev_content`); submessages (never deleted by users).

**Rationale**: The archive already gives users ordinary deletion, so FR-013 costs nothing. There are far fewer
destruction points than deletion points, and each can be guarded and tested.

**Alternatives considered**:

- *A flag on the custodian or message*: several holds can cover one message, and flags on received messages
  would mean writing millions of rows when a hold is placed.
- *Refusing deletion*: reveals the hold.
- *`ArchiveTransaction.protect_from_deletion`*: protects whole transactions, which mix held and unheld
  messages (violates FR-017), and administrators already use the flag for their own purposes.

## R2. Deciding what is custodian content

**Decision**: One module, `zerver/lib/compliance/entitlement.py`, defines custodian content for both holds and
exports. A message, live or archived, belongs to a custodian when any of these is true:

1. The custodian sent it.
2. It is in a direct message conversation whose `DirectMessageGroup` includes the custodian (membership is fixed).
3. The custodian has a `UserMessage` or `ArchivedUserMessage` row for it.
4. It is in a channel, inside an ID range the custodian was entitled to read. Ranges come from the
   `SUBSCRIPTION_CREATED/ACTIVATED/DEACTIVATED` entries in `RealmAuditLog`, ordered by
   `(event_last_message_id, id)`, as `add_missing_messages` already does.
   - Protected history: only the subscribed ranges.
   - History shared with subscribers: everything up to the last unsubscription, or open-ended while subscribed.
   - Changes to `history_public_to_subscribers` are audited as `CHANNEL_PROPERTY_CHANGED`. If the channel was
     ever shared while the custodian was subscribed, messages up to that change stay included.
5. A `PreservedMessageAccess` row records that the custodian had access before evidence was removed.

**Rationale**: `UserMessage` alone is incomplete. Soft-deactivated users (`long_term_idle`) have no rows for many
channel messages, and messages sent before joining a shared-history channel never get one. An export using only
`UserMessage` would silently miss content for exactly the inactive custodians who matter in litigation. Audit log
subscription entries survive user deletion, unlike `Subscription` rows.

`PreservedMessageAccess` is written only while a hold is effective, before user deletion, cross-channel moves and
`merge_streams`. It keeps entitlement that would otherwise vanish.

**Limits, stated in every manifest**: public channel messages the custodian could have opened but never
subscribed to or received are not custodian content. If a subscription has no usable audit history, a currently
active subscription is treated as open-ended (over-inclusive), and an inactive one is listed as a completeness
exception.

**Alternatives considered**: calling `add_missing_messages` for custodians first (changes product state, and does
not work for deleted users); using current access checks only (loses content from channels the custodian left).

## R3. Keeping held rows out of archive cleanup

**Decision**: Before `clean_archived_data` deletes an expiring transaction in an organization with effective holds,
move its held `ArchivedMessage` rows to a new `ArchiveTransaction` that copies `timestamp`, `type`, `realm`,
`restored` and `restored_timestamp`, and sets a new nullable field `legal_hold_evaluated_at`. Everything left in
the original is deleted normally. Transactions with `legal_hold_evaluated_at` set are skipped nightly.

**Releasing a hold**: a hold is *effective* while active **and for `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` after
release**. All destruction points test for effective holds. This delivers FR-014's recovery period without
separate bookkeeping, and overlapping holds work naturally. A preserved transaction is evaluated again only when a
hold in its organization has stopped being effective since `legal_hold_evaluated_at`. Rows no longer covered are
then deleted.

**Rationale**: Copying the timestamp retains when and how a message was removed, which FR-021 needs. Skipping
evaluated transactions stops the nightly job growing with years of preserved data. Organizations without effective
holds take the existing path after one indexed query.

## R4. Preserving attachments

**Decision**: Add `PreservedAttachment`, holding the attachment's metadata. When a held file would be destroyed,
write that row, then remove the ordinary `Attachment` row as usual but leave the stored file.

A file is held if its owner is a custodian, if a linked live or archived message is custodian content, or if its
`path_id` appears in the `edit_history` of a custodian-content message. The last test covers files detached
before the hold was placed.

**Rationale**: Leaving an old unclaimed `Attachment` row in place would keep it visible in the user's upload list
beyond the normal five weeks, revealing the hold. Access checks require an `Attachment` row, so preserved files
cannot be downloaded in the product, and storage quotas still drop.

## R5. Placing holds safely while deletions run

**Decision**: Use a PostgreSQL transaction-level advisory lock per organization. Placing a hold takes it
exclusively; each destruction point takes it in shared mode, then checks for effective holds. Lock acquisition for
hold creation has a 10-second `lock_timeout`; on timeout, nothing is created and the caller gets a retryable error.

**Rationale**: Under `READ COMMITTED`, a destruction step running alongside hold creation could otherwise miss the
new hold. With the lock, destruction either finished before the hold took effect or sees it (FR-012). Shared locks
do not block each other, so reactions and moves are not serialized. Creating a hold writes no per-message rows, so
it is quick for any custodian.

**Consequence**: `do_delete_old_unclaimed_attachments` is one transaction for the whole server today. It must be
split per organization, in a preparatory commit, or it would hold every lock for its full duration.

**Alternatives considered**: locking the `Realm` row (Django offers no shared row lock, and this contends with
unrelated settings updates); `SERIALIZABLE` transactions (would add retries to ordinary messaging).

## R6. Organization deletion

**Decision**: `do_scrub_realm` and `do_delete_realm` check for effective holds before doing anything, including
billing changes, and raise `RealmHasLegalHoldsError`. Commands and the support page show only "Compliance holds
prevent this deletion". `clean_deactivated_realm_data` logs the same and continues with other organizations.

**Rationale**: `do_scrub_realm` deletes files immediately, so there is no archive stage to protect. Using
*effective* rather than *active* holds is slightly stricter than FR-016, but needed for FR-014's recovery period.

## R7. Existing defect: re-archived messages keep stale content

**Finding (verify first)**: `restore_data_from_archive` leaves the archived rows behind. If a restored message is
edited and deleted again, the archive insert hits `ON CONFLICT (id) DO UPDATE SET archive_transaction_id = ...`,
which updates only the transaction. The archived copy keeps the old text while the live row is deleted, so the edit
is lost.

**Decision**: Fix it by updating all copied columns on conflict, in the three message-archiving queries. The bug
exists without this feature, so it belongs in its own pull request, but holds depend on it.
When a message exists both live and archived, exports use the live row.

## R8. Permission and who can change it

**Decision**: Add `can_manage_compliance_group` to `Realm.REALM_PERMISSION_GROUP_SETTINGS`: default
`role:nobody`, `allow_everyone_group=False`, `allowed_system_groups=[NOBODY, OWNERS]`. Changing it requires an owner,
like `can_manage_billing_group` in `zerver/views/realm.py`.

A holder is an active, non-guest human in the group's recursive membership. Checks query the database at the time of use.

**Closing indirect routes**: Administrators and others can change ordinary groups, so checking only the setting is
not enough. A group *conveys* the permission if it is the setting's group or any recursive subgroup.

| Route | Rule |
|---|---|
| Setting value contains, directly or nested, a role group other than Nobody or Owners | Refused, since role changes would silently grant access |
| Adding or removing members or subgroups; creating a group inside a conveying group; reactivating a conveying group | Acting user must be an owner. This includes self-service join and leave |
| Invitations that add users to a conveying group | Refused at creation unless by an owner; checked again on acceptance, because the group may have become conveying since |
| Reactivating a user, or promoting a guest, when that makes them a holder | Acting user must be an owner |
| SCIM, SAML and LDAP group sync (`acting_user=None`) | Conveying groups are skipped and a warning is logged |
| Deactivating a user | Allowed for administrators, since it only removes access. Recorded in the compliance trail |

The check lives in the shared actions `bulk_add_members_to_user_groups`, `bulk_remove_members_from_user_groups`,
`add_subgroups_to_user_group`, `remove_subgroups_from_user_group`, `create_user_group_in_database` and
`do_reactivate_user_group`, so a new view cannot bypass it. Views check first to give a clear error.

**Availability**: operations need `COMPLIANCE_EXPORT_ENABLED` and `realm.owner_full_content_access`, the existing
flag set by `manage.py set_owner_full_content_access`. Preservation and bundle expiry ignore both, so disabling the
feature never releases a hold or strands a bundle.

## R9. Automation tokens

**Decision**: A `ComplianceToken` model storing only the SHA-256 of a 256-bit random secret, sent as
`Authorization: Bearer zcmp_...`. `rest_dispatch` gains a view flag, `allow_compliance_token`. Bearer requests reach
only flagged views. The remaining compliance routes carry a second flag, `audit_compliance_token_refusal`: the token
is identified only so that the refusal can be recorded (FR-052), and the view never runs. All other routes keep
requiring HTTP basic authentication and reject the request without looking at the token.

**Rationale**: Ordinary API keys act as the whole user. Keeping compliance tokens in a separate table, accepted
through a separate opt-in path, means a missed flag refuses access. A plain hash is sufficient because the secret is
random, not chosen by a person. The creator's permission is checked on every request, so revocation, deactivation
and role loss take effect immediately.

**Rate limits**: new domains `compliance_api_by_token` and `compliance_token_auth_by_ip` (failed attempts).

## R10. Audit trail

**Decision**: A separate append-only `ComplianceAuditLog`, written in the same transaction as the action. Actions
with outside effects, such as deliveries, first commit a "started" entry and then record the outcome. The model
rejects updates and deletes, and stores names and emails as they were at the time.

Token polling and repeated refusals go in `ComplianceAccessSummary`: one row per actor, action and hour, with count,
first and last time, and addresses. The first refusal in each hour also gets an individual audit entry. Refusals are
written outside the refused request's transaction so a rollback cannot remove them.

**Alternatives considered**: `RealmAuditLog`, the usual choice. It is included in ordinary organization exports,
partly cleared on user deletion, and read by general tooling, so using it would disclose holds and break FR-054.
Changes to the permission setting still also produce the normal `RealmAuditLog` entry.

## R11. Building an export

**Decision**: A new builder, not a mode of `do_export_realm`. It writes the existing export file format, so the
import code can be reused, but takes rows only from an explicit field allowlist.

- **Consistent time**: rows are read in one `REPEATABLE READ` transaction, so a message being deleted appears
  exactly once, live or archived. Rows are streamed to disk in batches of 1,000 IDs. Files are copied after the
  transaction ends, to avoid holding a snapshot during slow transfers; files missing by then become exceptions.
- **Allowlist**: `COMPLIANCE_EXPORT_FIELDS` classifies every field of every exported model as included or withheld.
  Unlisted fields are omitted. A test fails when a new model field is unclassified.
- **Recoverable deleted content** is included and marked even if no hold exists.
- **Attachments**: each is fetched by known `path_id`. The existing S3 export lists the whole bucket and skips
  missing objects silently, and the local version fails outright; neither meets FR-024.
- **Cancellation and access** are checked between batches.

**Alternatives considered**: extending `do_export_realm` (it excludes the archive, starts from whole tables and
removes known-sensitive fields, so new fields leak by default); one transaction including file copies (long
snapshots prevent vacuum from cleaning up across the database).

## R12. Workers

**Decision**: Two new queues, `compliance_exports` and `compliance_deliveries`, run only when
`[application_server] compliance_export_workers = true` in `zulip.conf`, following the `dedicated_*_queue` pattern.
If `COMPLIANCE_EXPORT_ENABLED` is set without the workers, a Django system check warns and creation is refused.

The database row is authoritative. A worker claims a job with `SELECT ... FOR UPDATE SKIP LOCKED` and updates
`heartbeat_at`. A job with no heartbeat for 15 minutes restarts from scratch once, then fails visibly.

`manage.py process_compliance_tasks` runs every five minutes to start schedules, requeue due deliveries, detect
stalled jobs and expire bundles. The daily `archive_messages` command also removes expired bundles, even when the
feature is disabled.

**Limits**: 2 running and 20 queued exports per organization. Beyond that, requests are refused with a clear error.

**Rationale**: `deferred_work` also reactivates users and marks messages read. A multi-hour export there would slow
ordinary use (SC-011), and builds sharing a queue with deliveries would delay retries.

## R13. Bundle storage and downloads

**Decision**: Split the archive into parts of at most 512 MiB.

- **S3 uploads backend**: store in `S3_EXPORT_BUCKET` under `compliance/`, with server-side encryption requested
  and confirmed on the stored object. If `S3_EXPORT_BUCKET` is unset, the feature is unavailable, because the existing
  fallback is the world-readable avatar bucket.
- **Local backend**: store in a new `compliance` directory beside `files` and `avatars`, encrypted by Zulip in
  authenticated chunks (AES-256-GCM) with a random key per bundle, itself encrypted by the server key.

Download links point at Zulip and use a random, hashed `ComplianceDownloadGrant` valid for 15 minutes. Each use
checks the bundle, the operator's permission and any token again. Zulip then redirects to a 60-second S3 URL, or
streams the decrypted part.

**Rationale**: A direct 15-minute S3 link would keep working after the operator lost the role, contradicting
SC-006's one-minute limit. uwsgi kills requests after 55 seconds (`harakiri`), so whole-bundle streaming would fail.
Nginx buffers up to 1 GiB per response by default, so a 512 MiB part finishes in Django at disk speed. **Verify
first** with a full-size part through production nginx. Nginx may briefly hold the decrypted part in its own
temporary storage.

**Alternatives considered**: assuming the disk is encrypted (cannot be checked by Zulip); the existing
`store_export_tarball` (public avatar storage, week-long or permanent links).

## R14. Encryption of credentials

**Decision**: Encrypt destination credentials and bundle keys with `MultiFernet` from the existing `cryptography`
dependency, using a new `compliance_encryption_keys` entry in `zulip-secrets.conf`. The first key encrypts; all
listed keys decrypt, which permits rotation. `generate_secrets.py` creates it, and that script already runs on
install and upgrade.

**Rationale**: Reusing `SECRET_KEY` would make rotating it destroy stored credentials. The documentation must say
that losing this key makes local bundles and saved credentials unreadable; held source content is unaffected.

## R15. Contacting customer destinations

**Decision**: A `ComplianceDeliverySession` built on `requests`. For every attempt it:

1. Accepts only `https`, without credentials in the URL.
2. Resolves the host and rejects the attempt if **any** address is not globally routable, unless approved.
   IPv4-mapped, 6to4 and NAT64 IPv6 forms are unwrapped before checking.
3. Connects to the checked address itself, verifying TLS against the original hostname. A later DNS change
   therefore has no effect.
4. Ignores redirects, `.netrc` and proxy environment variables, applies timeouts, and never stores response bodies.

Public destinations go through the configured outgoing proxy, using the checked address. Approved private
destinations connect directly.

**Approval** is a server setting listing organization, host, port and permitted address ranges. The organization is
included so that approval for one customer on a shared server does not open the route to another. The host is tied to
address ranges so its DNS cannot be redirected to some other internal system.

**Rationale**: Smokescreen alone is insufficient. Its `allow_addresses` applies to every outgoing request on the
server, including ordinary webhooks, which contradicts FR-036. It may also be replaced by a customer's own proxy.
`zerver/apps.py` deliberately makes boto3 bypass the proxy, so using boto3 for delivery would have no protection.

## R16. S3 delivery without boto3 networking

**Decision**: Sign requests with botocore's `S3SigV4Auth` and send them through `ComplianceDeliverySession`.
Credentials are always passed explicitly. Large parts use multipart upload. XML responses are parsed with
`defusedxml`, already a dependency.

**Integrity**: every request carries a signed SHA-256 of its payload and an `x-amz-checksum-sha256` header. If the
store confirms the checksum, that is the proof. Otherwise Zulip reads the object back and compares hashes. If neither
is possible, delivery fails as unverified. The manifest is uploaded last, so its presence means the set is complete.

**Alternatives considered**: a boto3 client with a custom HTTP session (depends on private botocore attributes, and
falls back to the server's own credentials if none are supplied, violating FR-037).

## R17. Recurring exports without gaps

**Decision**: Each run covers changes from the last successful `covered_through` up to its due time `T`. It takes its
snapshot at least five minutes after `T`. A run includes in-scope messages when any of these falls in the window:

- it was sent, edited or moved (`date_sent`, `last_edit_time`);
- it was deleted (`ArchiveTransaction.timestamp`), or a reaction was removed (`PreservedReaction.removed_at`);
- it gained reactions or poll activity, using the highest row IDs sampled at `T`;
- the custodian newly gained access, for example by joining a channel with shared history.

`covered_through` moves forward only on success. Failed runs therefore widen the next window. Bulk changes that leave
no timestamp (`merge_streams`, `restore_messages`) set `full_run_required`, making the next run complete.

**Rationale**: Web requests are killed after 55 seconds, so the delay lets transactions that began before `T`
commit; otherwise a late commit could carry an earlier timestamp and be skipped forever. Overlap is harmless because
messages are matched by ID. A partial index on `(realm_id, last_edit_time)` keeps edit lookups fast.

**Limitation**: when a custodian is not under hold, removed reactions leave no trace and cannot be reported.

## R18. Importing a bundle for review

**Decision**: `manage.py import` recognizes a compliance manifest and switches to review mode, which requires
`--reviewer-email`. In review mode:

- every person in the bundle is imported deactivated, with an unusable password and new API key;
- the reviewer is the only account that can log in, and is subscribed to every imported channel;
- direct message conversations become private channels named after their participants, because Zulip has no way for
  anyone but participants to read direct messages;
- deleted messages show a notice with the deletion time in the *rendered* message only. The raw text is untouched;
- welcome messages, notifications, emails and push registrations are all suppressed.

The bundle always retains original conversation types, so the conversion never alters evidence.

**Alternatives considered**: enabling custodians' accounts (violates FR-027); leaving direct messages in place
(reviewers could not read them, failing User Story 3, scenario 6).

## R19. Exporting the audit trail

**Decision**: Audit trail exports use the same job model with `kind = audit_trail`, producing JSON Lines and CSV
files with a manifest. They can be downloaded but not delivered to destinations or requested with tokens.

**Rationale**: This gives large trails background processing, integrity values, expiry and audited downloads
without building a second mechanism.

## R20. Notifying operators

**Decision**: Notification Bot tells operators when a schedule pauses or a delivery finally fails. Messages give only
the job or schedule ID and state. They never name a matter, custodian or destination. No live events are sent.

**Rationale**: Notification messages are ordinary Zulip messages, and could later appear in another export or be
seen on a shared screen.

## Spec tensions resolved

| Tension | Resolution |
|---|---|
| Links last up to 15 minutes (FR-030), but access must stop within a minute (SC-006) | Links are checked by Zulip on each use (R13) |
| Deletion blocked for "active" holds (FR-016), but released content has a recovery period (FR-014) | Blocked while holds are *effective* (R3, R6) |
| Moved messages use their current channel, but holds must not lose access evidence | Current channel governs scope limits; recorded access governs whether content is held (R2) |
| "Reactions" are custodian content, but removed reactions vanish today | Preserved under hold; stated as a limitation otherwise (R1, R17) |

## Needs confirmation before release

No open item blocks task generation. These choices should be confirmed by the owners named:

1. The five PRD departures in the spec (product, legal, security).
2. Direct messages converted to channels in review imports (legal, design partners).
3. Nginx's brief unencrypted buffering of local downloads (security).
4. Administrators being unable to reactivate a compliance operator (product).
5. Identity snapshots of *other* deleted participants in held conversations, set against privacy erasure requests (legal).
