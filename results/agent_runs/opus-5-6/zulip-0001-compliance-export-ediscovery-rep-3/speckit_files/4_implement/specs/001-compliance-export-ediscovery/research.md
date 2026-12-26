# Research: Compliance Export & eDiscovery

Phase 0 output for [plan.md](./plan.md). Each entry records a decision, why, and what was rejected. Claims about current behavior were checked against the code at the plan's base commit; symbol names are given so they can be re-checked.

## Findings about the existing code that shape the design

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | Deleted and expired messages go to `Archived*` tables, then `clean_archived_data` deletes whole `ArchiveTransaction` rows after `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` (30). One transaction can mix held and unheld messages. | `zerver/lib/retention.py` | Preservation must act per message, not per transaction (R3). |
| F2 | On re-archiving a restored message, `ON CONFLICT (id) DO UPDATE` refreshes only `archive_transaction_id`, not the content. | `run_archiving` callers | An edit made after a restore is missing from the archive copy. Fix as an independent prep commit (R3). |
| F3 | `remove_attachment` deletes the stored file immediately. There is no recovery window. | `zerver/lib/attachments.py` | Needs a hook before deletion (R4). |
| F4 | Editing a message to drop a file link removes the attachment relation. The file becomes "unclaimed" and is deleted after 5 weeks. | `check_attachment_reference_change`, `do_delete_old_unclaimed_attachments` | Needs a hook, plus a sweep when a hold is placed (R4). |
| F5 | `delete_old_unclaimed_attachments --clean-up-storage` deletes stored files with no `Attachment`/`ArchivedAttachment` row. | management command | Must also recognize preserved files (R4). |
| F6 | Removing a reaction deletes the row with no history. | `do_remove_reaction` | Needs a hook (R4). |
| F7 | `do_delete_user_core` deletes the user's `UserMessage` and channel `Subscription` rows, overwrites the profile, and scrubs name/email audit log data. DM-group subscriptions and subscription audit events survive. | `zerver/actions/users.py` | Snapshot identity, flags, and subscriptions first (R4, R5). |
| F8 | Moving a message to another channel deletes `UserMessage` rows of users not subscribed there. `merge_streams` moves messages with no edit history entry. | `do_update_message`, `merge_streams` | "Who received it" can be lost without deleting a message (R2, R4). |
| F9 | Soft-deactivated users get no `UserMessage` rows for most channel messages. Subscription history in `RealmAuditLog` is the source of truth. | `add_missing_messages`, `filter_by_subscription_history` | `UserMessage` alone cannot define "received" (R2). |
| F10 | Every authenticated request records the view name in `UserActivity`, which ordinary organization exports include. | `process_client`, `zerver_useractivity` export config | A normal view called `create_legal_hold` would disclose a hold to any owner who runs an export (R7). |
| F11 | Ordinary export tarballs are given week-long presigned URLs or unauthenticated avatar-directory URLs. | `get_export_tarball_url` | Not reusable for bundles (R10). |
| F12 | uWSGI kills any request after 55 seconds (`harakiri`). nginx already uses the `slice` module for S3 uploads. | `uwsgi.ini.template.erb`, `uploads-internal.conf` | Shapes how large encrypted bundles are streamed (R10). |
| F13 | boto3 is deliberately configured to bypass the Smokescreen proxy. | comment in `zerver/lib/upload/s3.py` | Plain boto3 for customer buckets would have no SSRF protection (R12). |
| F14 | The importer needs at least one user with the owner role, needs every referenced user ID (including edit history editors) to exist, and sends welcome messages only when `import_source` is not `"zulip"`. | `do_import_realm`, `fix_message_edit_history` | Bundle must satisfy these (R9). |
| F15 | Group settings can be changed by whoever administers the group, and deactivated users stay in groups and regain them on reactivation, which administrators can do. | `user_groups.py`, `do_deactivate_user` | Role must be named users only, and removed on deactivation (R1). |
| F16 | `Reaction` has no timestamp, and row IDs can commit out of order. | `AbstractReaction` | Time or ID watermarks cannot give gap-free increments (R14). |

---

## R1. The compliance permission

**Decision**: Add `Realm.can_manage_compliance_group` to `REALM_PERMISSION_GROUP_SETTINGS`, defaulting to the "Nobody" system group. Extend `GroupPermissionSetting` with `require_direct_members: bool = False`. When true, the only accepted values are the Nobody group, or an anonymous group whose `direct_subgroups` is empty and whose `direct_members` are all active, human, non-guest users in the organization. `update_realm` requires an owner, and refuses if compliance is not enabled for the organization.

`UserProfile.can_manage_compliance()` checks, on every call: server switch, organization switch, active account, organization not deactivated, human, not guest, and `has_permission`. It re-reads the realm row rather than trusting cached relations.

`do_deactivate_user` and `do_change_user_role` (to guest) remove the user from the setting. Otherwise an administrator, who may reactivate accounts, could restore a role only owners may grant (F15). The removal revokes tokens, writes audit entries and sends notices like any other revocation.

**Rationale**: Reuses the permission framework, the API and the settings UI, and matches the PRD's fixed name, while meeting FR-002 and FR-003.

**Alternatives considered**: a separate `ComplianceOperator` table (cleaner, but discards the PRD-fixed name and existing UI/API); accepting named groups and checking who can edit them at grant time (the group's settings can change later); leaving deactivated members in place (F15).

**Visibility**: Like all realm permission settings, the value is sent to every member. The spec protects holds and exports, not role membership. Recorded here so reviewers can object.

## R2. What counts as responsive

**Decision**: One module, `zerver/lib/compliance/responsive.py`, is the only definition of FR-009/FR-020 responsiveness. Holds, exports and tests all call it. For a set of custodians, a message is responsive if any of these is true:

1. Its sender is a custodian.
2. It is a direct message and a custodian is a member of the DM group (`Subscription` rows for DM groups are never deleted).
3. It is a channel message whose ID falls within an interval in which a custodian was subscribed to the channel it was **sent to**. Intervals come from `SUBSCRIPTION_CREATED/ACTIVATED/DEACTIVATED` audit log rows, ordered by `(event_last_message_id, id)`, as in `filter_by_subscription_history`. The original channel is the earliest `prev_stream` in `edit_history`, or the current channel if never moved.
4. A custodian has a `UserMessage`, `ArchivedUserMessage` or `PreservedUserMessage` row for it without the `historical` flag.

Two entry points: `filter_responsive_message_ids(realm, custodian_ids, candidate_ids)` for batches at destruction points, and `iterate_responsive_message_ids(realm, custodian_ids, scope)` for exports. Both read live and archived messages.

**Rationale**: Rule 3 handles soft-deactivated custodians (F9) without creating `UserMessage` rows for them. Rule 4 covers messages moved into a channel for its members, and memberships older than reliable audit data. The `historical` flag marks messages a user did not receive when sent, which the spec excludes.

**Alternatives considered**: soft-reactivating custodians when a hold is placed (changes `long_term_idle`, visible in ordinary exports); recording responsiveness for every message as it is sent (cost on the hottest path in Zulip, and cannot cover earlier messages).

**Known limit**: Where neither subscription history nor any `UserMessage` row survives from before the hold, receipt cannot be determined. This applies to messages moved by `merge_streams` before the hold for a then-idle custodian. The manifest's methodology section states it.

## R3. Preserving deleted and expired messages

**Decision**: Leave deletion and retention unchanged, and decide at permanent destruction. `clean_archived_data` processes each old `ArchiveTransaction` in batches: it deletes archived messages that no effective hold covers. If any remain, it keeps the transaction and sets `legal_hold_retained=True` and `hold_evaluated_at`. Retained transactions are re-examined only after some hold in the organization stops being effective.

A hold is **effective** while `released_at IS NULL` or `released_at > now - ARCHIVED_DATA_VACUUMING_DELAY_DAYS`. That one rule implements the post-release recovery period (FR-016).

All `restore_*` functions exclude `legal_hold_retained` transactions. Otherwise a routine restore would bring back messages that, without the hold, would no longer exist. `ArchiveTransaction.acting_user` (nullable, `SET_NULL`) records who deleted, for FR-022. Rows from before the migration report "unknown".

Prep commit: make re-archiving refresh all message columns and related rows (F2).

**Rationale**: User-visible deletion follows exactly the same path with or without a hold (FR-012). Messages already in the recovery window are covered as soon as the hold row commits (FR-010). Unheld messages keep their normal timetable.

**Alternatives considered**: copying content to separate tables on deletion (duplicates a well-tested mechanism, and misses content deleted before the hold); the existing `protect_from_deletion` flag (whole-transaction, would keep unheld messages, F1).

## R4. Preserving what the archive does not cover

**Decision**: Small `Preserved*` tables, written in the same database transaction as the destructive action:

| Destructive action | Hook |
|---|---|
| File deleted by its owner (F3) | Create `PreservedAttachment` and message links, delete the `Attachment` row as usual, skip storage deletion |
| File link removed by an edit (F4) | Same, keeping the `Attachment` row's normal behavior |
| Unclaimed file cleanup (F4, F5) | Skip storage deletion for preserved paths |
| Reaction removed (F6) | Insert `PreservedReaction` |
| `UserMessage` rows deleted on channel move, `merge_streams`, or account deletion (F7, F8) | `INSERT ... SELECT` into `PreservedUserMessage`. For `merge_streams`, also rows derived by rule 3 for idle custodians |
| Profile changed or deleted (F7) | R5 |

`delete_message_attachment(s)` in `zerver/lib/upload/__init__.py`, the single path to storage deletion, also refuses preserved paths, so a missed or future caller fails safe.

**Files detached before the hold**: placing a hold pins every currently unclaimed attachment in the organization as `PreservedAttachment(pending_review=True)` in the same transaction. A background task keeps those referenced by the edit history of responsive messages and unpins the rest. Pinning first makes the hold effective at confirmation without a slow scan inside the request.

Message edits need nothing new: `edit_history` always stores previous content, whatever `message_edit_history_visibility_policy` says. `transfer_uploads_to_s3` must also move preserved files.

**Alternatives considered**: keeping `Attachment` rows with a hidden flag (every query, quota calculation and permission check would have to know the flag, and one miss reveals the hold).

## R5. Custodian identity

**Decision**: `CustodianSnapshot` stores name, email, profile fields, settings, subscriptions, group memberships and name/email history as JSON, built from the same field allowlist as exports (R8). One is taken when a hold is placed, and again before any rename, email change, avatar change, custom profile field change, or deletion of a held custodian. Uploaded avatars are copied to compliance storage.

When any other user who corresponded with a custodian is deleted, a reduced snapshot (name and email only) is kept under the same release rule.

**Rationale**: FR-011 only requires custodians. Without counterparties, however, half of each held conversation would be attributed to "Deleted User 123", which FR-022's sender requirement would not tolerate.

**Alternatives considered**: blocking account deletion (reveals the hold); relying on `RealmAuditLog` (scrubbed on deletion, F7).

## R6. Races between holds and destruction

**Decision**: PostgreSQL advisory transaction locks keyed by organization. Every hook in R3 and R4 takes the lock in shared mode before checking for effective holds. Placing a hold takes it exclusively, with a 30-second `lock_timeout` that returns a retryable error. `do_delete_old_unclaimed_attachments`, now one transaction across all organizations, is split into one per organization so the lock is held briefly.

**Rationale**: Under `READ COMMITTED`, a statement run after getting the shared lock sees any committed hold. So destruction either finishes before the hold is confirmed or honors it. Shared locks do not block each other, so ordinary deletions are not serialized.

**Alternatives considered**: `SELECT ... FOR UPDATE` on the realm row (would serialize every reaction removal in an organization, and conflict with settings changes); no lock (leaves a gap at the one moment the spec calls out).

Zulip has no advisory locks today. The convention must be documented in `docs/subsystems/database-concurrency.md`.

## R7. Authentication and dispatch

**Decision**: A dedicated dispatcher, `compliance_path`, in `zerver/lib/compliance/dispatch.py`:

- `/json/compliance/...` accepts only a logged-in browser session with CSRF protection.
- `/api/v1/compliance/exports...` accepts only `Authorization: Bearer zcx_...` compliance tokens. Basic authentication (personal and bot API keys) is refused and recorded.
- It applies normal rate limits and subdomain checks, but does **not** write `UserActivity` (F10).
- It checks permission, runs the handler in a transaction, and writes audit entries (R15).

Tokens contain 256 random bits. The database stores only a SHA-256 hash, which is sufficient for high-entropy secrets. Every request checks expiry, revocation, and that the creator can still manage compliance.

**Identity re-confirmation (FR-043)**: if password login is enabled, the password is required, as in `json_fetch_api_key`. Otherwise the session must have started within the last 10 minutes. `do_login` will store the sign-in time in the session for this.

**Rationale**: `rest_dispatch` accepts API keys and records activity. Adding exceptions there would complicate code shared by every endpoint, and a mistake would fail open.

**Consequence to raise with the PM**: the spec refuses personal API keys and also rules out new operator screens. So people act on holds, destinations, schedules and tokens through session-authenticated requests. The documentation will give a tested command-line recipe for password sign-in, and one that reuses a browser session for SSO. That is workable for a pilot, but a small operator UI is the obvious follow-up, and SC-007's timings depend on this recipe being good.

**Alternatives considered**: allowing API keys for operators (contradicts FR-046); a broader token for holds (contradicts FR-044).

## R8. Export engine: separate from the organization export

**Decision**: A new exporter in `zerver/lib/compliance/export.py` that writes the format `do_import_realm` reads. It shares low-level helpers (`make_raw`, `floatify_datetime_fields`, `export_migration_status`) but not `get_realm_config` or `do_export_realm`.

An explicit allowlist, `COMPLIANCE_EXPORT_FIELDS`, classifies every field of every exported table as `include`, `withhold(category)` or `reset(value)`. A test fails if a model gains an unclassified field, or if a table in `ALL_ZULIP_TABLES` is in neither the include nor the withheld list. At runtime, unclassified means withheld.

**Rationale**: The existing exporter covers the whole organization, builds in consent logic, and works by exclusion: new data is exported unless someone remembers to exclude it. FR-021 and FR-024 require the reverse. It also exports `Service` tokens, `BotConfigData` and `ExternalAuthID`, all of which must be withheld here.

**Alternatives considered**: a new `RealmExport.type` (would show compliance jobs in the administrators' export list and add scope conditions throughout consent-sensitive code); post-filtering an ordinary export (the complete private data of every member would exist on disk first).

## R9. Bundle contents and safe import

**Decision**: The bundle is a `.tar.gz` that `manage.py import` accepts directly, plus a `compliance/` directory the importer ignores. See [contracts/bundle-format.md](./contracts/bundle-format.md).

- Every account is written inactive with no credentials, and not as a mirror dummy, because those can be claimed by signing up. Roles are recorded in the sidecar and flattened to Member.
- One synthetic inactive owner is added because the importer needs one (F14). The review administrator creates a real login with `manage.py create_user` and `change_user_role`.
- `import_source` is `"zulip"`, so no welcome messages are sent. Services, bot configuration, scheduled messages, push devices, linkifiers and invitations are omitted. Signups require an invitation, digests and welcome email are off, and message retention is unlimited so the review copy does not expire.
- Participants include senders, DM members, reactors, editors named in edit history, poll voters and file owners (F14). Non-custodians carry name, email and account type only.
- User groups are omitted, which the importer supports. Custodians' group memberships go in the sidecar.
- Deleted messages are written as ordinary messages so reviewers can read them. Deletion time and actor, preserved reactions and preserved file links are in the sidecar.

The ordinary importer also changes: it always resets `compliance_export_enabled` to false and `can_manage_compliance_group` to Nobody, since only the receiving server's operator and owners may grant these.

## R10. Bundle storage, encryption and download

**Decision**: Bundles are encrypted by Zulip before they reach storage, in both backends, using XChaCha20-Poly1305 (PyNaCl, already a dependency). Each bundle has its own random key, wrapped by a server key derived from a new `compliance_encryption_key` in `zulip-secrets.conf`. Content is split into fixed 4 MiB chunks. The bundle ID, chunk number and final-chunk flag are authenticated, so chunks cannot be reordered, swapped or truncated.

Storage is separate from all ordinary files: `COMPLIANCE_EXPORT_DIR` (outside `LOCAL_UPLOADS_DIR`) or `S3_COMPLIANCE_EXPORT_BUCKET`. Neither falls back to another bucket. Enabling compliance fails if storage or key is missing.

The exporter streams `tar → gzip → encrypt → storage` without writing the bundle to disk in the clear. Individual attachments are spooled through unlinked temporary files in a mode-0700 directory, since tar needs a verified size first.

**Download**: an authorized request returns a signed link valid for 5 minutes, naming the bundle, the issuing operator and the token if any. Opening it re-checks expiry, bundle state, operator permission and token. Django then uses `X-Accel-Redirect` to an internal nginx location that uses `slice 4m` to fetch the bundle from Django in short range requests, each decrypting one chunk. The internal view re-checks access on each slice. `proxy_cache`, uwsgi caching and response buffering to disk are off for this location.

**Rationale**: S3 presigned URLs cannot be revoked, which FR-006 and SC-011 require. nginx cannot decrypt, and one long Django response would be killed at 55 seconds (F12). Slicing gives resumable downloads of any size, and revocation takes effect mid-download.

**Alternatives considered**: relying on S3 server-side encryption (no equivalent for local storage, and leaves presigned URLs); streaming from Tornado (puts bulk work in the real-time event server); raising `harakiri` (one download would tie up a worker for hours).

`ngx_http_slice_module` works with `uwsgi_pass` through a `uwsgi_param HTTP_RANGE $slice_range`. The repository only uses it with `proxy_pass` today, so this gets an early spike. The fallback is a dedicated uWSGI pool with a longer limit.

**Spike result (T003)**: The approach works; the fallback is not needed. Tested with nginx 1.30.9 and uWSGI, with an application that returned `X-Accel-Redirect` to an `internal` location containing `slice 4m`, `uwsgi_param HTTP_RANGE $slice_range` and `uwsgi_pass`:

- A 3 GiB download returned `200` with the correct `Content-Length`, using 769 separate 4 MiB requests, each a `206` with `Content-Range` and a constant `ETag` (the slice module requires both).
- Client `Range` requests returned `206` with exactly the requested bytes, and nginx fetched only the slices that were needed.
- When the application began answering `403` in mid-download, nginx closed the connection. The client received an incomplete transfer (curl exit code 18), not a short file that looked complete.
- `PATH_INFO` is the internal path and `REQUEST_URI` the original one. Response headers from the first Django response are kept. The query string of `X-Accel-Redirect` is passed on.

## R11. Background work

**Decision**: The database is the queue. Two supervised daemons follow the `deliver_scheduled_messages` pattern: `process_compliance_exports` runs exports, and `process_compliance_tasks` runs deliveries, schedules, expiry, hold follow-up work and released-hold cleanup. They claim rows with `SELECT ... FOR UPDATE SKIP LOCKED`, hold a renewable lease, and run under `nice -n15`.

An expired lease means the worker died. The partial bundle is removed and the job restarts from the beginning, up to 3 attempts, then fails visibly. A bundle becomes available only in the transaction that records its verified completion. The per-organization limit (`COMPLIANCE_EXPORT_MAX_CONCURRENT_PER_REALM`, default 2) is enforced when claiming.

Permission and server switches are re-checked when claiming and at each lease renewal. If the responsible operator has lost the role, the job pauses.

Expiry of bundles and cleanup after releases run even when compliance is disabled.

**Rationale**: Exports may run for hours, deliveries retry for a day, and schedules recur for months. These are durable states, not queue messages. A long export in `deferred_work` would block unrelated work, and the existing export handler treats redelivery as failure.

**Alternatives considered**: RabbitMQ with `deferred_work` or a dedicated queue (still needs a table, lease and poller for everything above).

## R12. Outgoing connections and SSRF

**Decision**: One module, `zerver/lib/compliance/outbound.py`, makes every delivery connection. On each connection it:

1. Requires `https` and rejects user info, fragments and IP literals in URLs unless approved.
2. Resolves the host and checks **every** returned address. IPv4-mapped, NAT64 (`64:ff9b::/96`) and 6to4 addresses are unwrapped first. Anything not globally routable, or multicast, is refused. Python's `is_global` alone is not enough: it accepts `64:ff9b::a9fe:a9fe`, which is the metadata address, and multicast.
3. Connects to the checked address, not the name, while verifying TLS and SNI against the hostname, so DNS cannot change in between.
4. Goes through the configured outgoing proxy, so Smokescreen's rules apply as a second layer.
5. Does not follow redirects, applies timeouts and response size limits, and uses only the credentials passed in.

`COMPLIANCE_EXPORT_ALLOWED_PRIVATE_ADDRESSES` lists exact IP addresses. It is ignored when `CORPORATE_ENABLED` (Zulip Cloud). Loopback, link-local and known metadata addresses are refused even if listed. The operator must also add the address to Smokescreen's `allow_addresses`. `COMPLIANCE_EXPORT_CA_BUNDLE` adds a private certificate authority.

For S3, a boto3 client is built with explicit credentials and a `before-send` event handler that sends each signed request through this module. botocore uses the handler's response instead of making its own connection, so boto3 handles signing and parsing but never opens a socket. This was checked with `PutObject` and `HeadObject` against an unresolvable host; the same was then confirmed for multipart uploads (T088), where boto3 wraps the body in a file object. The transport refuses any host other than the configured endpoint, which also stops botocore's automatic region redirects.

**Rationale**: `OutgoingSession` relies wholly on Smokescreen, which operators can reconfigure or replace, and whose allowlist applies to every integration. boto3 bypasses it altogether (F13).

**Alternatives considered**: Smokescreen only (cannot separate compliance approvals from other integrations, no protection without it); checking the name when saved (DNS rebinding); hand-written S3 requests (more code to get wrong).

**Limit**: The Zulip server must be able to resolve destination names itself. Networks where only the proxy can do so get a clear error, and this is documented.

## R13. Delivery

**Decision**: One `ComplianceDelivery` row per bundle and destination. S3 uploads use multipart with per-part checksums, and the object appears at its final key only on `CompleteMultipartUpload`. Object size is then confirmed with `HeadObject`. Failed attempts abort the upload, and retries start again with the same key. A `.sha256` object is written last as the completion marker.

Retries wait 1, 5, 15, 30 and 60 minutes, then every 2 hours, with jitter, until 24 hours have passed and at least 12 attempts were made. Then the delivery fails and operators are notified.

Webhooks carry an HMAC-SHA256 signature over timestamp and body, with a stable delivery ID for detecting replays. See [contracts/webhook.md](./contracts/webhook.md).

Remote errors map to a fixed set of codes such as `tls_certificate_invalid`, `access_denied` and `bucket_not_found`. Response bodies, resolved addresses and exception text are never stored or shown.

Multipart limits (10,000 parts) are met by choosing part size from the known bundle size.

## R14. Incremental exports without gaps

**Decision**: Compare content, not timestamps. For each schedule, `ComplianceScheduleCoverage` stores a digest per in-scope message covering content, edit history, channel and topic, reactions, poll data, attachments and deletion state. An incremental run computes current digests across the full scope and exports messages whose digest is new or different. Messages that were covered but no longer exist, because they were not under hold and were permanently deleted, are listed in the manifest.

New digests travel with the job and become the schedule's coverage only when that run **succeeds**: the export completed and, if the schedule has destinations, every one received it. Until then the next run compares with older coverage. Runs may overlap but cannot leave gaps. Items recorded as exceptions are not marked covered, so the next run retries them.

**Rationale**: Reactions have no timestamps, and database IDs can commit out of order (F16), so any "changed since" marker can miss changes. This costs a full scan of the scope per run, which fits the 250,000 messages in 4 hours target, and one small row per message.

Read and other per-user flags are exported but do not count as changes. FR-048 lists edits, deletions, moves and reactions; including flags would re-export messages whenever a custodian read them.

**Alternatives considered**: `last_edit_time` plus archive timestamps plus reaction ID watermarks (gaps as above); a change log written on every message change (cost on hot paths).

## R15. Audit trail

**Decision**: A separate append-only table, `ComplianceAuditEntry`, in which only the realm is a foreign key. Actors, custodians, channels, tokens, jobs and holds are stored as IDs plus their names at the time, so nothing cascades or gets anonymized (FR-054).

Entries for successful actions are written in the same transaction as the action, so if the entry fails, the action rolls back (FR-053). External effects (delivery, download) write an "attempted" entry before starting. Refusals are written after the failed action has rolled back. Permission changes and token events are also written to `RealmAuditLog`, as for other settings. Holds and exports are not.

No product code updates or deletes entries. A test asserts that the only references are inserts and reads.

**Tamper evidence**: an exported trail is JSON Lines. Each line has a hash chained to the previous line, and the final line is signed with Ed25519 using a key derived from `compliance_encryption_key`. The public key is available at an unauthenticated server endpoint and in `manage.py` output, so an auditor can check a file without trusting whoever sent it. The endpoint is server-wide and reveals nothing about any organization.

**Alternatives considered**: `RealmAuditLog` (cascades, is scrubbed on deletion, and is part of ordinary exports); chaining rows in the database (serializes all writes per organization, and server operators are trusted anyway); hash without signature (anyone altering the file could recompute it).

## R16. Confidentiality of notices

**Decision**: Notices about holds, exports, deliveries and schedules go to operators by **email only**. They contain a job, delivery or schedule number and a status, never a matter, custodian or channel. Role changes, which are not confidential, go to owners and operators as Notification Bot direct messages.

**Rationale**: A direct message about an export would be stored in the message table and appear in any full organization export an owner runs, disclosing it.

New tables are added to `NON_EXPORTED_TABLES`. A test runs each ordinary export type with and without a hold and compares the output.

## R17. Erasing an organization

**Decision**: `do_scrub_realm` and `do_delete_realm` raise `ActiveLegalHoldError` when active holds exist, unless called with `override_legal_holds=True`, exposed only as `--override-legal-holds` on `scrub_realm` and `delete_realm`. An override writes a `ComplianceErasureOverride` row, which has no foreign keys, and a line in `/var/log/zulip/compliance.log`. The scheduled cleanup skips the organization and logs an error for the server operator. The owner who scheduled deletion is told nothing, since that would reveal the hold.

## R18. Enablement and settings

**Decision**: `COMPLIANCE_EXPORT_ENABLED` (default `False`) is the server switch. `Realm.compliance_export_enabled` is set only by `manage.py set_compliance_export --enable|--disable`, modeled on `set_owner_full_content_access`. Preservation hooks never consult either switch (FR-018).

| Setting | Default |
|---|---|
| `COMPLIANCE_EXPORT_ENABLED` | `False` |
| `COMPLIANCE_EXPORT_DIR` / `S3_COMPLIANCE_EXPORT_BUCKET` | unset |
| `COMPLIANCE_EXPORT_RETENTION_DAYS` | 30 |
| `COMPLIANCE_EXPORT_MAX_CONCURRENT_PER_REALM` | 2 |
| `COMPLIANCE_EXPORT_ALLOWED_PRIVATE_ADDRESSES` | `[]` |
| `COMPLIANCE_EXPORT_CA_BUNDLE` | unset |

`compliance_encryption_key` is added to `AUTOGENERATED_SETTINGS`, which runs on install and on every upgrade.

## R19. Cutoff and changes during an export

**Decision**: Record the cutoff time and highest message ID at the start, then compute and store the in-scope ID list. Each message is read from the live tables, then from the archive if it has since been deleted. Edits made after the cutoff appear with their timestamped history, and the manifest says so. A message destroyed between listing and reading, which can only happen if not on hold, is an exception.

Deleted messages still in the recovery window are included even for custodians not on hold. They are responsive and available, and omitting them silently is what the spec calls "worse than useless".

**Alternatives considered**: one `REPEATABLE READ` transaction (would hold back vacuum for hours on a busy server).

**Verification (FR-026)**: after upload, the bundle is read back from storage, decrypted and unpacked as a stream. File checksums are compared with the manifest, and message, reaction and attachment IDs with the stored list. Any unexplained difference fails the job.

## Open risks for reviewers

1. nginx `slice` with `uwsgi_pass` needs a spike (R10).
2. Human operators have no UI (R7).
3. Keeping deleted counterparties' names under a hold (R5) goes beyond FR-011 and should be confirmed by the legal advisor.
4. Losing `compliance_encryption_key` makes undelivered bundles unreadable and requires destination credentials to be entered again. Holds and preserved content are not encrypted with it and are unaffected.
