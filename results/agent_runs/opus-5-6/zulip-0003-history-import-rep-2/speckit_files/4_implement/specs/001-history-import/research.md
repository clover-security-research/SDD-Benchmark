# Research: History Import into an Existing Organization

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Decisions were made without a stakeholder available. Those needing confirmation are collected in [Decisions to confirm](#decisions-to-confirm). "Verified" means checked in this checkout or by experiment; anything else is marked as an assumption.

## R1. Showing imported messages in sent-time order (FR-041)

**Problem (verified).** `Message.id` is the display order throughout Zulip: `limit_query_to_range` and `post_process_limited_query` in `zerver/lib/narrow.py`, topic history in `zerver/lib/topic.py`, `change_later` topic moves, `first_visible_message_id`, soft deactivation, and about 15 web modules that compare `message.id`. Imported messages get new, higher IDs, so they would appear after all existing messages. IDs are a dense 32-bit sequence shared by all organizations on the server, so there are no free IDs between or before existing ones.

**Decision.** Leave existing messages untouched, and give each import one **contiguous block of message IDs, assigned in sent-time order**.

1. When writing starts, reserve a block of exactly *N* IDs, where *N* is the number of converted messages. Record it in `MessageIdBlock(realm, history_import, first_id, last_id)`.
2. The organization's messages then form a few **segments**: each import block, plus the ranges of native messages between blocks. Within a segment, ID order is sent-time order. (For native messages this is the invariant Zulip relies on today.)
3. For organizations with at least one block, the server reads each segment through the existing ID indexes, up to the page size, and merges the results by `(date_sent, id)`. Organizations without a block keep today's code path and queries.
4. An anchor remains a message ID. The server converts it to a sent time, then to an ID bound in each segment, using the technique already in `find_date_anchor`.
5. The API exposes the order. Message objects gain `timestamp_us` (`date_sent` in microseconds; about 1.8e15, safely below 2^53) and the organization gains `realm_message_ordering`: `"id"` or `"sent_time"`. Clients compare `(timestamp_us, id)` in `sent_time` organizations.

**Reserving the block.** `allocate_ids` calls `nextval` once per row, so concurrent sends interleave with it and the result is not contiguous. Instead, in one short transaction:

```sql
ALTER SEQUENCE zerver_message_id_seq INCREMENT BY <N>;
SELECT nextval('zerver_message_id_seq');   -- the last ID in the block
ALTER SEQUENCE zerver_message_id_seq INCREMENT BY 1;
```

**Experiments** (temporary PostgreSQL 16 cluster, since deleted):

- Three blocks of 100,000 were reserved while 8 clients inserted at about 100,000 rows/s: 0 foreign IDs in any block, 0 duplicates, 0 failed transactions, and under 50 ms per reservation including `psql` startup. Rolling back restored the sequence.
- A three-segment page query over 3.25 million rows used an index scan on `(realm, recipient, id)` for every segment and ran in 0.7 ms.
- Not tested: PostgreSQL versions other than 16, joins to `zerver_usermessage`, and production-sized data. The benchmark in [quickstart.md](./quickstart.md#scale-checks) covers the last two and gates release.

**Benchmark (G1).** `manage.py benchmark_history_import`, on an organization with 1,000,000 messages, half of them in 5 imports that overlap the rest in time. PostgreSQL 16.16 on a shared 192-core development machine (load average 80 to 150 during the run, so absolute times are pessimistic). Each load is 100 messages on both sides of an anchor, including building the message objects; 24 loads per view.

| View | Today, median / p95 | With 5 imports, median / p95 | p95 ratio |
|---|---|---|---|
| Channel | 9.1 / 15.8 ms | 18.5 / 23.7 ms | 1.50 |
| Topic | 8.9 / 13.6 ms | 17.4 / 26.0 ms | 1.91 |
| Direct messages | 276.6 / 374.0 ms | 34.9 / 67.3 ms | 0.18 |
| Combined feed | 266.7 / 326.5 ms | 27.1 / 39.3 ms | 0.12 |
| Mentions | 272.6 / 364.3 ms | 91.8 / 140.1 ms | 0.38 |
| Search | 82.5 / 376.8 ms | 79.4 / 438.5 ms | 1.16 |

Reserving a block took 5.2 ms (median) and at most 6.3 ms. All views meet the target of twice today's 95th percentile. Three changes came out of the benchmark: ranges are joined to the page query with `LATERAL` rather than combined with `UNION`, because planning ten copies of a query took up to ten times as long as running it; search orders matches by date in one pass rather than scanning the text index once per range; and the window for send races is 16 messages. Topic and channel views have little margin, so G1 should still be confirmed on production-like hardware.

**Benchmark of whole imports.** `manage.py benchmark_history_import --archive-messages N` generates a Mattermost export with 50 channels, imports it with the real `run_history_import` process, and sends a message every 0.2 seconds meanwhile. Same machine, in a development configuration, without files on other hosts.

| Messages | People (subscribers of each channel) | Files | Preview | Run | Sending meanwhile, median / maximum |
|---|---|---|---|---|---|
| 20,000 | 300 (30) | 500 | 3.9 s | 60 s | 16 / 212 ms |
| 100,000 | 300 (30) | 500 | 3.9 s | 170 s | 17 / 224 ms |
| 150,000 | 300 (30) | 200 | 3.0 s | 268 s | 13 / 113 ms |
| 1,000,000 | 300 (30) | 2,000 | 4.2 s | About 28 minutes | Not reported, see below |

- 1 million messages take far less than the target of 4 hours (SC-002). Its process was killed after 399,000 messages, and the import continued to the end in a new one (982 s for the other 601,000). All messages were there once, in order.
- With 2,300 people, 230 in each channel, the rate was 233 messages per second, so 1 million would take about 70 minutes. This run was stopped after 199,000 messages, because of the disk space it would use for `UserMessage` rows. At that rate 3.1 million messages take about 4 hours, plus the time to download files.
- `process_history_imports` was tested with an import of 20,000 messages whose process was killed with `SIGKILL` during conversion and during writing. It continued each time after the lease of 5 minutes expired, with the same result.
- The largest process used 279 MiB for 20,000 messages and 404 MiB for 150,000. The growth is from the Mattermost converter, which reads all messages into memory, as when importing into a new organization. Writing does not use more memory for larger imports.

**Why this design.** Besides ordering, the block provides:

| Need | How the block provides it |
|---|---|
| Resume without loss or duplicates (FR-053) | Message *k* always has ID `first_id + k`, so a retry cannot create a second copy |
| Tracing a message to its import (FR-044) | A range lookup; no row per message |
| Excluding imports from digests and soft reactivation (FR-042) | A range condition |
| No new index on `zerver_message` | All segment scans use existing indexes |

**Anchor rules.**

- *Existing message*: its own segment is bounded by its ID, and other segments by its `date_sent`. Each segment is split at one ID, so paging cannot skip or repeat a message even where native IDs and times differ by milliseconds.
- *Nonexistent ID* (bots commonly page with `last_id + 1`): treated as the position just after the organization's message with the greatest ID below it.
- `oldest`, `newest`, `first_unread` and `date` keep their meaning, evaluated in sent-time order.

**Other server code that assumes ID order** and must become segment-aware:

| Code | Consequence if missed |
|---|---|
| `fetch_messages`, `find_first_unread_anchor`, `find_date_anchor`, `limit_query_to_range`, `post_process_limited_query` | Wrong order; missing pages |
| `update_message_flags_for_narrow` | Marks the wrong messages as read (it uses `fetch_messages`, so it is fixed with it) |
| `messages_for_topic` callers and `change_later` in `zerver/lib/topic.py` | "Move this and later messages" moves the wrong ones |
| Topic history `max_id`; `get_recent_private_conversations` | Old imported topics and DMs shown as the most recent |
| `update_first_visible_message_id` and its readers | On plans with a message limit, imported history displaces recent messages |
| `add_missing_messages` in `zerver/lib/soft_deactivation.py` | **Privacy**: see R9 |
| `get_min_recent_message_id` and topic selection in `zerver/lib/digest.py` | Imported messages trigger or distort digest emails |
| `Stream.first_message_id`, `get_context_for_message`, message summaries, `export_search` | Wrong "first" or "previous" messages |

**Older clients.** The server applies the ordering to every client, with no request parameter. Clients that display pages as returned will be mostly correct; clients that re-sort by ID will show imported messages after existing ones once both are loaded. The mobile and terminal apps are in other repositories and their behavior was **not verified**. FR-041 says "everywhere messages are read", so mobile support is a launch gate in plan.md.

**Capacity.** Before reserving, refuse if the block would take the sequence past 90% of `Message.MAX_POSSIBLE_MESSAGE_ID`.

**Alternatives considered.**

- *Renumber existing messages and redirect old IDs.* No client changes, but it rewrites the primary key and every reference for data the spec says must not change, breaks IDs held by bots and offline clients, and needs a long exclusive cutover.
- *Order everything by `date_sent`.* Needs a new index on `zerver_message`, and has no efficient path for per-user views, since `zerver_usermessage` has no date column.
- *One tracking row per imported message.* Adds millions of rows per import for what a range provides.
- *Import only messages older than the organization's first message.* Fails for the main case, a pilot that overlaps the old tool.

## R2. Running the work

**Decision.** The database is the queue. A new supervised command, `manage.py process_history_imports`, polls for due work and starts one child process, `manage.py run_history_import <id> --phase=preview|run`, per job.

- Runs are limited to one per organization and two per server, enforced while claiming under a PostgreSQL advisory lock. Previews have a separate limit of two, so long runs do not delay them (SC-005).
- A claim is a lease (`lease_expires_at`, renewed every 30 seconds, 5-minute expiry). If a process or host dies, another claims the work and resumes.
- Scheduling is the same query with `scheduled_for <= now()`.
- The command follows `deliver_scheduled_messages`, but is installed on all app servers: the lease prevents duplicates. On `SIGTERM` the child finishes its current batch and exits.

**Rationale.** Runs can last 48 hours and must survive deployments. `deferred_work` runs jobs one at a time, so an import would block exports and other work. Converters keep state in module globals (`NEXT_ID`, `ID_MAP`, Slack thread maps), and queue workers can share a process as threads, so a child process per job is needed for isolation.

**Alternatives considered.** *A new RabbitMQ queue*: holds a message unacknowledged for days, and still needs database state for scheduling, limits and resuming.

## R3. Reusing the converters

**Decision.** Keep `zerver/data_import/*` as the parsers and the existing converted format (`realm.json`, `messages-*.json`, `attachment.json`) as the intermediate form. Add `zerver/lib/history_import/`, which merges that output into an existing organization. Do not extend `do_import_realm`, which assumes it owns the whole organization (it creates the `Realm`, groups and settings).

Preparatory changes to the converters, each a separate commit with no change for current callers:

1. Accept an attachment handler. Today they download into the output directory; History Import records a file list and downloads later (R7).
2. Emit a sidecar mapping converted IDs to source IDs for people, channels and conversations.
3. Accept a mapping from source person to Zulip name and ID, used for mentions. Matched members keep their Zulip names, so mentions built from source names would point to nobody or to the wrong person. New accounts' IDs are reserved before conversion. The same applies to channel links.
4. Accept excluded channel IDs, so excluded content is never converted.
5. Keep source emails and roles as data, so History Import can apply its own role table (it differs from the new-organization importers).
6. Send Slack and Microsoft Graph API calls through `OutgoingSession`. **Verified**: `check_slack_token_access`, `get_slack_api_data` and `get_microsoft_graph_api_data` call `requests.get` directly, with no timeout.

**Existing behavior not to carry over (verified).** `import_slack_data` logs the Slack token and puts it in the queue event; `request_file_stream` and `get_slack_api_data` log response bodies; the Teams converter logs message content on conversion failure. History Import must avoid or redact all of these (FR-056). Fixing them for the existing flow is worthwhile on its own and should be a separate PR, as AGENTS.md asks.

## R4. Reading archives and checking identity (FR-008, FR-010, FR-011)

**Decision.** `ArchiveReader` opens a `.zip` with the standard `zipfile` module over a seekable file object: a local file, an uploaded object, or an `https` URL read with `Range` requests.

- **Preview**: read the central directory and only the members needed. Slack: `users.json` and the channel lists. Mattermost: the start of `import.jsonl`, up to the first post. Teams: `usersList.json`, `teamsList.json` and channel lists. Message counts are estimated from member sizes; date ranges come from Slack file names or a sample.
- **Range support**: the host must answer `206` with a correct `Content-Range`; otherwise explain that the link cannot be used.
- **Run**: download the archive to `IMPORT_TMPFILE_DIRECTORY` with resumable range requests, then read members directly from the zip. Nothing is extracted to paths taken from the archive.
- **Validation**: reject encrypted members, absolute or `..` paths, symlinks, duplicate names, too many entries, and total or per-member expansion beyond limits. Limits are enforced on bytes actually produced, not declared sizes. Members outside the expected layout are ignored and never read.
- **Disk check**: require free space for the archive, estimated converted output and a margin before starting.

**Archive identity.** For uploads: SHA-256 of the file. For links, a full hash would mean reading everything, which FR-008 and SC-005 rule out at preview time, so identity is the SHA-256 of:

1. the total size;
2. the raw central directory, which holds every member's name, size and CRC-32;
3. the content of every metadata member the preview read (people, channels, memberships).

A mismatch, or failure to compute it, withdraws approval. The run also records the full SHA-256 as it downloads, and a resumed run must match it.

**Known limit.** CRC-32 is not collision-resistant. Someone who controls the storage could craft a *message* file with the same size and checksum. They could not change people, roles, channels or memberships unnoticed, and the run is limited to approved effects regardless (R6). The preview never shows message text, so this does not alter anything the approver reviewed. Uploads do not have this limit.

**Alternatives considered.** *`ETag`*: not a content hash in general, and controlled by the storage host. *Supporting `.tar.gz`*: needs a full read to list contents. The older GitLab-bundled Mattermost instructions produce one, so the help article tells those users to re-pack as `.zip`.

## R5. Outbound requests (FR-045 to FR-050)

**Decision.** All requests go through one module, `zerver/lib/history_import/outbound.py`, built on `OutgoingSession`, so Zulip's outgoing proxy (Smokescreen) enforces the address rules.

- **Allowing internal hosts** uses the existing `[http_proxy] allow_addresses` and `allow_ranges` settings in `zulip.conf`. Only the server operator can edit them. They take IP addresses, so `files.northwind.internal` is allowed by its address; they also apply to the server's other outgoing requests. Both points must be documented.
- **Fail closed**: if a production server has no outgoing proxy (`http_proxy.host` is empty), History Import is unavailable and a system check says why. Without the proxy nothing would block internal addresses.
- **Redirects** are followed manually, at most five, applying every rule again at each hop. Archive links and any request with credentials must stay on `https`.
- **Credentials** are attached by exact host match, never by caller choice:

| Source | Hosts that may receive credentials |
|---|---|
| Slack | `slack.com`, `files.slack.com` |
| Teams | `graph.microsoft.com`, `login.microsoftonline.com` |
| Mattermost | none |

- **Teams files in SharePoint or OneDrive** are fetched through Graph's `/shares/{id}/driveItem/content`, which redirects to a short-lived URL that is followed without credentials. The customer's SharePoint host therefore never needs the token, so no tenant verification step is needed. *(From Graph documentation knowledge; confirm in a trial.)*
- **Limits**: connect and read timeouts, a total time per file, the existing retry policy, and the organization's file size and storage limits, enforced while streaming.
- **Sign-in pages**: an HTML response for a file not expected to be HTML is a failure.
- **Errors** shown to users are a fixed set of codes. A refused address is always "This address is not allowed by the server", whatever was there. Proxy and response text are never shown.
- **Retained links** drop user info and credential parameters (all query parameters for Slack hosts; known token and signature parameters elsewhere). Logs contain only the host.

**Slack files on other hosts.** Today's converter downloads only from `files.slack.com` and keeps other links as links. FR-045 requires fetching these too, so History Import treats every entry in a message's `files` list as a file. Links in message text are never fetched.

**Teams credentials.** Today's importer takes a Graph access token, which typically expires within about an hour, too soon for a scheduled run. History Import takes a tenant ID, client ID and client secret and requests tokens as needed. The tenant ID must match a strict pattern, since it is used in a URL path.

**Alternatives considered.** *Checking addresses in Python*: duplicates Smokescreen and is prone to DNS rebinding. *A separate allowlist for imports*: attractive for isolation, but Smokescreen does not currently distinguish callers by role (per the comment in `OutgoingSession`).

## R6. Preview, approval and staying within it (FR-012 to FR-028)

**Decision.** The preview is stored as structured rows, and approval is bound to a `plan_hash`.

- `plan_hash` is the SHA-256 of canonical JSON covering archive identity, exclusions, merge decisions and proposed effects (role increases, merges, new accounts and their status). It excludes the schedule and the link.
- Submit and approve requests must send the `plan_hash` that was displayed. If it is out of date the request fails with a conflict and the page reloads. This prevents approving something different from what was shown.
- Changing the archive, exclusions or decisions recomputes the hash and withdraws approval.

**At run start**, in order: check the feature is enabled and the organization is active; the creator is active and still permitted; the approver is still an active owner; archive identity; licenses; disk space. Then recompute the plan. For each effect, the run does the *lesser* of what was approved and what now applies:

| Change since approval | Result |
|---|---|
| Role increase not approved, or now larger than approved | Not applied; listed |
| Approved merge target was archived, or changed privacy | Import to a separate channel; listed |
| A new channel now has the source channel's name | Import to a separate channel; listed |
| Person deciding a private merge can no longer add subscribers there | Import to a separate channel; listed |
| Matched account was deactivated | No role or subscription changes; listed |
| An unmatched person now has an account | Match it; no role increase; listed |

**Who may decide a private-target merge (FR-036).** The acting user must be able to add subscribers to that channel, checked with the same helper as the subscription API when deciding and again when the run starts. Being an owner is not sufficient in itself.

**Disclosure (FR-019).**

- If the viewer cannot see a matching private channel, the preview says only that the source channel will be imported under a different name.
- Matching by email would let an import manager test which member owns an address. If the viewer cannot see a matched account's email, the preview shows the *source* name and "existing account" with the current role, not the Zulip account.

**Owner approval in the interface.** The direct message links to the review page. Only `POST` requests change state, and they carry CSRF protection through the usual `/json` routes. Bots are refused even if they have the owner role.

## R7. Order of the run and resuming (FR-053)

**Decision.** Phases run in this order, so nothing in the organization changes until the riskiest work is done:

1. **Download** the archive and check identity.
2. **Convert** to the intermediate form; count messages.
3. **Files**: download to Zulip's upload storage under paths reserved per file. No `Attachment` rows yet.
4. **Write**, in batched transactions: people, channels, direct message groups, emoji, message block, messages, then subscriptions, then role increases.
5. **Finish**: summary, notifications, cleanup.

Each batch commits its domain rows together with its progress record, so resuming needs no repair:

| Data | Guard against duplicates |
|---|---|
| Accounts | Unique `(history_import, source_id)`, with the reserved account ID |
| Channels | Unique `(history_import, source_id)` |
| Files | Unique `(history_import, source_key)`, with a fixed storage path |
| Messages, reactions, attachments, `UserMessage` | `last_written_id` on the block, updated in the same transaction |
| Subscriptions | Existing `Subscription` uniqueness |

If the link or credentials stop working, or disk space runs out, mid-run, the import stays `running` with a `paused_reason`, releases its server slot, and resumes after **Update link** or once space is available. If the organization reaches its own upload limit, the run continues and lists the remaining files as not downloaded. A paused run cannot be cancelled and fails after 30 days without action. If converted data was lost with its host, conversion runs again and must produce the same message count and digest before writing continues.

Subscriptions come after messages so nobody sees a half-filled new channel, and roles come last so a failed run does not leave raised roles.

## R8. People (FR-029 to FR-033)

**Decision.**

- Match with `delivery_email__iexact`, humans only, in one query. If two source people share an address, or have none, create a deactivated placeholder for each and match neither.
- Create accounts with a new `do_create_imported_users` in `zerver/actions/create_user.py`. `do_create_user` is unsuitable: `process_new_human_user` sends emails, welcome messages and announcements, and subscribes to default channels.
- New accounts have an unusable password and are marked `is_imported_stub`, as today's imports do. Role, status and restrictions follow the spec.
- Deactivated accounts, including placeholders, are created with `is_mirror_dummy=False`. **This matters**: `do_activate_mirror_dummy_user` lets a mirror-dummy account be reclaimed through ordinary sign-up, which would let an offboarded person back in. Some existing converters set it.
- Placeholders use `get_fake_email_domain`, so no mail is ever sent to them.
- New accounts are not added to default channels, since that effect is not in the preview.
- License checks use `check_spare_licenses_available`. Where licenses adjust automatically, the preview states how many will be added, since approving will change the bill.
- Role changes use `do_change_user_role(notify=False)`, with the approving owner as acting user.

## R9. Channels and access (FR-034 to FR-038)

**Decision and pitfalls found:**

- **Channel administration.** The default for `can_administer_channel_group` on a new channel is its creator. Creating an imported private channel with the import manager as creator would give them control over a channel they may not belong to. Imported channels are created with no creator and explicit groups: nobody for private channels, administrators for public ones. The audit log still records who was responsible.
- **Private channels** are created with history hidden from new subscribers, as `build_stream` does today.
- **Previously removed people.** `bulk_add_subscriptions` reactivates inactive subscriptions, so anyone with an inactive `Subscription` to an existing channel must be filtered out first.
- **Soft-deactivated members (privacy).** `add_missing_messages` creates `UserMessage` rows for every message in a member's channels with an ID above their last active one. After a merge into a channel with hidden history, that would give long-idle Zulip members access to imported messages they should not see, and mark them unread. It must skip import blocks.
- **`UserMessage` rows** are created for everyone who will be subscribed and for participants in direct messages. They make history appear in search and combined views, and in hidden-history channels they *are* the access rule. All are marked read, with no mention or alert-word flags. Existing Zulip members of a merged hidden-history channel who were not in the source channel get none (FR-037).
- **Separate channel names**: `<name> (<source>)`, then `<name> (<source> 2)`, truncated to fit and checked against all channels, including archived and private ones.
- **Mattermost exports with several teams** import all channels; excluded ones are left out. Clashing names get the team name.

## R10. Messages (FR-039 to FR-043)

**Decision.**

- Write with bulk inserts that bypass `do_send_messages`, so notifications, webhooks, bots and link previews are never triggered. Rendering reuses the logic in `fix_message_content_attributes`, in worker processes.
- Direct messages go to `get_or_create_direct_message_group` with the exact set of accounts, which joins an existing conversation.
- Clients do not get an event per message. When the block is created, a `realm` event sets `message_ordering` to `sent_time` and the web app reloads its message data. A final event does the same when the run completes.
- A new channel's `first_message_id` is its earliest imported message. For merged channels it becomes the earliest by sent time.

**Teams.** Today a team becomes a channel and a Teams channel becomes a topic. FR-039 names only Slack and Mattermost, so this is kept for standard Teams channels, giving a more useful result than one large topic. Two additions are needed:

- *Private Teams channels* have different members from their team, so each becomes a separate private channel named `<team> / <channel>`. Members come from Graph.
- *Direct messages* **(verified in the fixture)** are in `users/<id>/messages_<id>.json`, with `ChannelIdentity` null and a `ChatId`. In the examples, a one-to-one `ChatId` contains both participants' IDs. Group chats need Graph for their members. The same message can appear in several users' files, so deduplicate on `(ChatId, Id)`. If members cannot be determined, skip the chat and list it; never guess who can read it.

This needs more Graph permissions than today (chat and channel members, and files). The exact list must be confirmed in a trial tenant.

## R11. Secrets (FR-055, FR-056)

**Decision.** Store credentials and the archive link in a separate table, `HistoryImportSecret`, encrypted with PyNaCl's `SecretBox` (already a dependency). The key is derived from Django's `SECRET_KEY` with BLAKE2b and a purpose string.

- A separate table means ordinary queries never load secrets, and deletion is a row delete.
- If `SECRET_KEY` is rotated, stored secrets cannot be read. That is treated as expired credentials: the import manager enters them again.
- API responses contain only booleans such as `has_credentials`. Child processes receive the import ID, never a secret.
- A logging filter on the import logger redacts Slack token patterns, bearer values and URL queries, as a second line of defense.
- Rows and uploaded archives are deleted on every final state and by a periodic sweep.

**Alternative considered.** *A new key in `zulip-secrets.conf`*: cleaner to rotate, but adds a setup step for secrets that live for days.

## R12. Permission, availability and API (FR-001 to FR-007)

**Decision.**

- `Realm.can_import_history_group` is added to `REALM_PERMISSION_GROUP_SETTINGS` (default Administrators, no "everyone" option). `update_realm` already has a list of owner-only group settings to extend. Owners can always import, whatever its value.
- `HISTORY_IMPORT_ENABLED` defaults to `False`; Zulip Cloud sets it to `True`. `HISTORY_IMPORT_REALMS` (default `None`, meaning all) limits it to listed organizations during rollout.
- Uploads reuse tusd with a `history_import_id` in the metadata, stored under `import/history/<id>/<random>/`. No `Attachment` is created, so the file cannot be fetched through `/user_uploads`. The size limit is the existing `MAX_WEB_DATA_IMPORT_SIZE_MB`. Its self-hosted default of 0 disables uploads, so links are the only option there until it is raised; the page and docs must say so.
- Endpoints follow `export/realm` conventions. See [contracts/rest-api.md](./contracts/rest-api.md).

## R13. Audit and measurement (FR-057, FR-058)

**Decision.**

- New `AuditLogEventType` values cover the import lifecycle.
- Changes made by a run use the normal event types, with `history_import_id` in `extra_data`. This needs a small optional parameter on `do_change_user_role`, `bulk_add_subscriptions` and channel creation. The acting user is the approving owner for role changes and the creator otherwise.
- Metrics come from timestamps, counts and `failure_reason` codes on `HistoryImport`, which is kept after secrets are deleted. No separate analytics pipeline.

## R14. Version (spec targets Server 13.0)

**Finding (verified).** This checkout is `14.0-dev`, and 13.0 to 13.3 have been released, the latest on 2026-11-19. New work here ships in 14.0, and API documentation must say 14.0. The spec's "off by default until 13.1" becomes 14.1. The Zulip Cloud date is unaffected, as Cloud deploys from `main`.

## Decisions to confirm

| # | Decision | Who | Why it matters |
|---|---|---|---|
| 1 | Ships in 14.0, not 13.0 (R14) | Product | Changes a published commitment to self-hosted partners |
| 2 | Mobile support required before launch (R1) | Mobile, product | External dependency for 2027-03-16 |
| 3 | Link identity is not a full content hash (R4) | Security | Accepted limit for archives by link |
| 4 | Allowed internal addresses apply server-wide (R5) | Security | Also affects webhooks and link previews |
| 5 | Feature needs an outgoing proxy (R5) | Self-hosting | Unavailable where the proxy was disabled |
| 6 | Teams uses app credentials, with more permissions (R5, R10) | Partners | Kestrel must grant them |
| 7 | New accounts skip default channels (R8) | Product | New members may miss `#general` |
| 8 | Teams channels become topics, as today (R10) | Product | FR-039 does not cover Teams explicitly |

## Security review preparation (gate G3)

The code was compared with R4 to R6, R9 and R11 after it was complete. This prepares for the review; it does not replace it.

| Area | What was checked | Result |
|---|---|---|
| Outbound requests (R5) | `git grep` for `requests`, `urlopen` and `OutgoingSession` in `zerver/lib/history_import/` | Only `outbound.py` makes requests. The converters are given data and hooks, and do not use their own sessions when called for a history import |
| Redirects and credentials (R5) | Followed manually, at most 5; each hop is checked again; credentials only for exact hosts, on `https` and port 443, and never again after a redirect from another host; user info in addresses is dropped; `.netrc` is not used | As designed. Covered by `test_history_import_outbound.py` and `test_history_import_files.py` |
| Archives (R4) | Nothing is extracted to a path from the archive; unsafe names, links, duplicates, encryption, directory size, entry count and expansion are refused | As designed. Covered by `test_history_import_archive.py` and `test_history_import_sources.py` |
| Working directory (R4) | Its name is predictable, and the default parent is the shared temporary directory | **Fixed**: a directory that is a symbolic link or belongs to another user is now refused. It is created with mode 0700 |
| Approval (R6) | Conditions are checked again in the transaction that starts the run; effects are reduced to the lesser of what was approved and what applies; people found only in the content get no active account or higher role | As designed. Covered by `test_history_import_approval.py` and `test_history_import_people.py` |
| Access (R9) | Every combination of source and Zulip privacy, by fetching, search and topic history | No disclosure outside approved merges (`test_history_import_access.py`) |
| Secrets (R11) | Imports run to each final state with recognizable tokens, links and text, then searches of logs, audit entries, API responses, storage and the working directory | Nothing found (`test_history_import_secrets.py`). While a run is active, the working directory has links with tokens, as documented in `workspace.py` |

**Open points for the reviewers:**

1. `decisions_needed`, in the preview counts and the event, includes channels that match a private channel the viewer cannot see. Their `final_name` already shows that the name is taken, as in the contract, so this adds only that a decision exists.
2. An owner who approves a role increase for a person who has no account yet sees the name in the source, but no email address, as the contract says. Two people with the same name cannot be told apart by name.
3. The outgoing proxy is what blocks internal addresses. Automated tests simulate its refusals; nothing here was tested against a running Smokescreen.
4. The identity of an archive given by link is not a hash of its full content (decision 3 below R14).

**To confirm with a real Microsoft 365 tenant**, since the code follows documentation only: that `/shares/{id}/driveItem/content` redirects to an address that needs no credentials; that `visibleHistoryStartDateTime` is present for members of chats and channels; what Graph returns for deleted chats and for members who left; and the least permissions needed (the help center lists `ChatMember.Read.All` and `Files.Read.All`). Real Slack credentials were not used either.

## Checks that were run and not run

| Check | Result |
|---|---|
| Whole backend suite, linters, mypy, TypeScript and all node tests | Pass |
| Coverage of the new backend modules | 100%, as enforced by `test-backend --coverage` |
| `tools/test-api` (every documented example) | Pass |
| Help center and developer documentation builds | Pass |
| Web interface: a Mattermost import, all states, light and dark, 480 to 1400 px, 1.5 times text size, keyboard order | Checked in a browser. Not checked: right-to-left languages, widths over 1400 px, an import by link, real Slack or Teams credentials |
| Interruption after each batch and step (SC-012) | Automated, in the test process, and by killing the process of a real import during conversion and writing |
| A production-like server with an outgoing proxy (scenario 6 of the quickstart) | **Not run** |
| Preview of a 118 GB archive by link (SC-005); 3.1 million messages with 410,000 files (SC-006) | **Not run**: no such archive or host was available |
| Zulip's mobile apps | **Not run**: they need changes of their own (decision 2) |
