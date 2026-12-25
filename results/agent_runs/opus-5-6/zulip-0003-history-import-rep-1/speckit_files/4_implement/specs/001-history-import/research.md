# Research: History Import into an Existing Organization

Phase 0 output for [plan.md](plan.md). Every unknown from the Technical Context is resolved here. Statements about current behavior come from reading this checkout; the function or file is named so they can be rechecked.

## R1. Message order (FR-053) — the decision the rest depends on

**Facts**

- Message ID *is* the sort order in Zulip. `limit_query_to_range`, `post_process_limited_query` and `find_first_unread_anchor` (`zerver/lib/narrow.py`), topic history (`zerver/lib/topic.py`), recent DMs (`zerver/lib/message.py`) and `web/src/message_list_data.ts` all compare IDs. So do the mobile and terminal apps, which are in other repositories.
- IDs come from one server-wide sequence. There are no free IDs between existing messages, so imported messages can only receive IDs above everything already stored. Unchanged, `#design` would end with its oldest imported messages, after today's conversation.
- `anchor=date` does not help: `find_date_anchor` turns the date into an ID and then pages by ID.

**Decision**: In organizations that have imported history, order by **`(date_sent, id)`** on the server and in the web app. `Message.id` remains an opaque, permanent identity.

- `GET /messages` gets an opt-in parameter `message_order=sent_time`; the default `id` keeps today's contract for existing clients. Anchors remain message IDs, which the server converts to a `(date_sent, id)` position. See [contracts/message-order-api.md](contracts/message-order-api.md).
- Clients compare `(date_sent_us, id)`. The existing `timestamp` field has one-second precision, so it cannot reproduce the server's order; hence a new microsecond field.
- `realm_has_imported_history` selects the behavior. Organizations without an import keep the current queries, indexes and client comparisons, so they have no performance or correctness exposure.
- The web app reloads once (`web_reload_client`) when the flag first turns on, because loaded message lists were built in the other order.

**Every place that treats ID as time must be handled**, not only the message list:

| Site | Problem with imported messages | Change |
|---|---|---|
| `fetch_messages`, `limit_query_to_range`, `post_process_limited_query` | wrong order and page boundaries | keyset pagination on `(date_sent, id)` |
| `find_first_unread_anchor`, `find_date_anchor` | wrong anchor | order by `(date_sent, id)` |
| `get_topic_history_for_stream`, `get_topic_history_for_public_stream` | old imported topics listed as most recent | rank by latest `(date_sent, id)`; return that message's ID as `max_id`, in recency order |
| `get_recent_private_conversations` | old DMs jump to the top | rank the same way |
| `get_latest_message_for_user_in_topic` (`with:` narrows) | selects an imported message as latest | order the same way |
| `change_later` moves, `check_time_limit_for_change_all_propagate_mode` and "last message" checks in `zerver/actions/message_edit.py` | "this and later" selects the wrong messages | compare sent-time position |
| `Stream.first_message_id`: `check_update_first_message_id`, sending, importing | points to the wrong first message | earliest by sent time |
| `update_first_visible_message_id` and its three consumers | on message-limited plans, imported messages consume the visible window and **hide existing newer messages** | see R2 |
| `add_missing_messages` (soft reactivation) | see R3 | see R3 |
| Web: `message_list_data`, `fetch_status`, `stream_topic_history`, `pm_conversations`, `recent_view_data`, `recent_view_ui`, `inbox_ui`, `message_edit`, `unread_ops`, `echo_state`, `message_util` | client-side ID comparisons | one shared comparator module |

**Query plans**

- Channel and DM views use the existing `(realm, recipient, date_sent)` index; combined feed walks `(realm, date_sent)` backwards and probes `UserMessage`; starred and other flag views start from their partial indexes and sort. Search already sorts its matches.
- Topic views have no date index. Add `(realm_id, recipient_id, upper(subject), date_sent DESC, id DESC)` where `is_channel_message`, using `AddIndexConcurrently`. `imported from Slack` topics can hold hundreds of thousands of messages, which are too many to sort per page. The index is large on Zulip Cloud, so it is benchmarked first (gate G1 in the plan).

**Benchmark (T023)**

Setup: PostgreSQL 16 with default settings on a shared development machine, in a scratch database that was dropped afterwards. One organization with 1,000,000 generated messages: 750,000 live ones over two years in ID order and 250,000 with higher IDs and older dates that partly overlap them. The channel had about 350,000 messages, of which about 210,000 were in one topic, and the DM about 100,000. Up to 40 random anchors per view, 50 messages on each side, warm cache. Times are for `fetch_messages`, without rendering, in milliseconds.

| View | ID, newest p50 / p95 | Sent time, newest p50 / p95 | ID, anchor p50 / p95 | Sent time, anchor p50 / p95 | Sent-time plan |
|---|---|---|---|---|---|
| Channel | 3.1 / 6.6 | 3.5 / 5.2 | 4.1 / 6.0 | 10.0 / 12.5 | `realm_recipient_date_sent`, incremental sort |
| Topic, 210,000 messages | 2.5 / 5.4 | 4.1 / 6.2 | 4.3 / 5.8 | 11.7 / 15.3 | new index, no sort |
| Topic, small | 2.5 / 4.3 | 4.9 / 5.7 | 4.9 / 6.2 | 9.7 / 11.7 | new index, no sort |
| DM | 5.5 / 6.7 | 6.5 / 8.8 | 194 / 218 | 18.1 / 22.4 | `realm_recipient_date_sent`, incremental sort |
| Combined feed | 4.5 / 5.3 | 7.5 / 10.0 | 216 / 276 | 16.9 / 20.8 | `realm_date_sent`, incremental sort |
| Search (PGroonga) | 5.8 / 10.4 | 8.0 / 8.9 | 8.3 / 11.6 | 18.1 / 20.4 | search index, sort |
| Starred | 12.1 / 16.9 | 60.5 / 77.2 | 246 / 339 | 174 / 225 | `realm_date_sent`, probing the starred index |

Without the new index, in sent-time order:

| View | Newest p50 / p95 | Anchor p50 / p95 | Plan |
|---|---|---|---|
| Topic, 210,000 messages | 4.5 / 5.8 | 159 / 326 | sorts the topic, or filters the channel by topic |
| Topic, small | 138 / 178 | 128 / 200 | filters the channel by topic |

- **Index size**: 78 MB per million messages, compared to 58 MB for the similar index that ends with the ID.
- **Topic list** of the channel, with about 2,000 topics: p50 48 ms by ID and 83 ms by sent time. A first version with `DISTINCT ON` took 530 ms, so the query aggregates instead. With protected history: 165 ms and 217 ms. **Recent DMs**: 5 ms and 11 ms.
- **Conclusion**: the index is needed. Without it, small topics in large channels are more than ten times slower, so it is kept (T025).
- **Limits**: the data is synthetic, only one user had `UserMessage` rows, everything was cached, and other work was running on the machine. Only one user having rows favors plans that walk primary keys, which probably explains the slow ID-order anchors of DM, combined and starred views; those are the existing queries and are not evidence that sent-time order is faster in production. Zulip Cloud needs its own measurement, including the time to build the index.
- **G1 is still pending**: maintainers have not reviewed these results or agreed to the approach, which must happen before 3A merges.

**Alternatives considered**

- *Renumber existing messages so IDs match dates.* It needs no client changes, so it was considered seriously. Rejected: it rewrites the primary key and every reference (`UserMessage`, reactions, attachments, archive tables, audit log, notification queues) for potentially every message in a live organization. It breaks permalinks and IDs stored by bots, invalidates all client state, and cannot be reversed. It conflicts with "nothing that existed before was altered".
- *Negative or fractional IDs.* The anchor API clamps negatives to zero and the column is an integer; neither can interleave with existing messages.
- *Sort only within the page returned.* Pages would still be selected by ID.
- *A separate `sort_key` column.* It needs a backfill of the largest table and duplicates `date_sent`.

**Consequence that needs an owner**: mobile and terminal apps show imported messages *after* existing ones until they adopt `message_order=sent_time`. That does not meet FR-053 on those clients. The API work therefore ships first, and general availability is gated on a mobile release (gate G4).

## R2. Message-limited plans

**Decision**: Add nullable `Realm.first_visible_message_date_sent`. When imported history is present, `update_first_visible_message_id` computes the newest N messages by `(date_sent, id)`, stores both parts, and all consumers compare the pair.

**Rationale**: The current cutoff is `id >= first_visible_message_id`. An import of 100,000 old messages would push recent conversation out of view on a limited plan, which is data loss from the user's perspective.

**Alternative**: Refuse imports on limited plans. Rejected; the spec does not exclude them.

## R3. Soft-deactivated accounts

**Facts**: `add_missing_messages` creates rows for all channel messages with `id > last_active_message_id`, with `flags=0`. After an import, a returning idle member would get years of **unread** messages (violating FR-054). In a protected-history channel, they would gain access to imported messages they should not see (violating FR-049).

**Decision**

- For channels with public-to-subscribers history, skip rows for idle accounts as existing converters do. Soft reactivation then creates rows for imported messages with the `read` flag.
- For protected-history channels, the import writes rows for exactly the people entitled, idle or not. Soft reactivation never creates rows for imported messages in these channels.
- Imported messages are identified through `HistoryImportMessage`.
- Subscriptions are written before messages, so `event_last_message_id` remains consistent with the backfill algorithm.

## R4. Reuse of the converters and importer

**Facts**

- `do_import_realm` always creates an organization, uses process-global `ID_MAP`, sends welcome messages, and on failure its caller *deletes the realm*. None of this may run against an existing organization.
- Converters write a Zulip-format directory, which is a good boundary.
- Gaps between current converters and the spec:

| Converter | Gap | Change (opt-in; existing CLI and new-organization behavior unchanged) |
|---|---|---|
| All | made-up addresses (`ImportedBotEmail`, placeholders) look like real emails | mark each person `email_is_real`; only real ones may match (FR-035) |
| All | source IDs are lost after conversion | emit a `source_map` with source person, channel and message keys |
| All | invalid or missing emails abort (`InvalidEmailsInImportError`, `AssertionError`) | create a placeholder instead |
| All | mention flags are set | clear `mentioned` and wildcard flags (FR-054) |
| Slack | `process_message_files` downloads only from `files.slack.com`; failed downloads leave a broken `/user_uploads/` link; export URLs carry a `t=` token | see R8 |
| Mattermost | team admin becomes owner; system admin is ignored | role map from FR-042 |
| Mattermost | whole JSONL is held in memory | stream posts in batches |
| Mattermost | posts have no exported ID | derive a key (R6) |
| Teams | global administrator becomes owner | Administrator |
| Teams | **DMs are skipped** (`TODO` in `process_messages`) | implement (below) |
| Teams | private channels inside a team are skipped | implement (below) |
| Teams | zip input is unsupported; the token is a short-lived access token | shared archive reader; client credentials (R7) |

**Decision**: Keep converters and add an options object. Replace only the final stage with a new writer, `zerver/lib/history_import/apply.py`, which reuses these stateless helpers from `import_realm.py`: content fixing and rendering, upload destinations, image attachments. Extract shared helpers in preparatory no-op commits. Never call `do_import_realm`.

**Teams DMs**: The export stores messages per user under `users/<id>/messages_<id>.json`, and one chat appears in each participant's file. Group by `ChatId`, deduplicate by `(ChatId, Id)`, and take participants from the files containing the chat, the two IDs embedded in one-to-one chat IDs, and senders. Fixtures in `TeamsData_ZulipChat` already contain examples. Participants known only by ID become placeholders.

**Teams private channels**: Import each as its own private channel named `<Team> - <Channel>`, never into the team's channel, which has a wider audience. Members come from Microsoft Graph. If Graph does not permit reading them, the channel is reported as not imported.

**Alternatives**: Import into a temporary organization and merge the two: it doubles writes, still needs all merge logic, and briefly creates a second organization with real accounts. Rewrite converters: much larger, and duplicates tested logic.

## R5. Running imports

**Decision**: A supervised daemon, `manage.py process_history_imports`, uses the database as its queue. One process slot handles previews and cleanup; two handle runs. It is modeled on `deliver_scheduled_messages`.

- A run is claimed with a *lease* on the row: token, expiry five minutes ahead, renewed every 30 seconds. Claims are serialized by a PostgreSQL advisory transaction lock, which enforces two runs per server even with several hosts. A partial unique constraint enforces one per organization.
- Every write batch confirms, inside its transaction, that it still holds the lease. A stalled worker cannot write after another has taken over.

**Rationale**: Runs may take 48 hours, must start on schedule, wait for capacity, and survive restarts. In `deferred_work` they would block exports and other jobs behind one consumer, and a RabbitMQ redelivery restarts a job without knowing its state.

**Alternatives**: `deferred_work_high_latency` queue (blocks exports; no scheduling); cron (weak supervision and concurrency); session-level advisory locks (lost on reconnect).

**Load (FR-067, SC-010)**: `nice`d process, batches of 1,000 messages in short transactions, and a pause proportional to batch time. The worker also backs off when the `fts_update_log` backlog grows, because each insert triggers search indexing.

**Capacity check**: SC-002 needs about 70 messages/s. Rendering in one process at 10–20 ms per message gives 50–100/s, which is marginal, so rendering uses a pool (default 4). SC-006 needs about 18 messages/s and 2.4 files/s. Both estimates are to be measured at gate G3.

## R6. Resuming and duplicates

**Decision**: `HistoryImportMessage` has one row per imported message, holding a 16-byte hash of its source key, and is inserted **in the same transaction** as the message, its `UserMessage` rows, reactions and attachments. A unique constraint on `(realm, source_key)` makes a batch safe to repeat. The same table answers "was this imported, and by which import?" (FR-057).

- Source key: SHA-256 of source type, workspace ID, conversation ID and message ID, truncated to 128 bits. Slack: channel and `ts`, plus sender. Teams: conversation and `Id`. Mattermost: team, channel or member set, author, `create_at`, content hash and an occurrence number.
- `message_id` is a plain integer, not a foreign key. The record then outlives deletion or retention, and importing again does not bring back deleted messages.
- People and channels resume through their mapping rows, which record the Zulip ID when created; files resume through `HistoryImportFile.path_id`.
- The working directory is a cache. If it is lost, it is rebuilt from the archive.

**Alternative**: Store ID ranges per import. Compact, but cannot detect duplicates.

## R7. Secrets

**Decision**: Encrypt archive links and credentials with PyNaCl `SecretBox` (already a dependency, used in `push_notifications.py`), in a separate `HistoryImportSecret` table. The key is a new `history_import_encryption_key`, created by `generate_secrets.py`, which installs and upgrades already run.

- The associated import ID is included in the encrypted payload and checked on decryption, so a ciphertext cannot be moved to another import.
- API responses contain only booleans and the link's host. The table is excluded from exports.
- The existing Slack import logs `event["slack_access_token"]`. That pattern must not be copied. Fixing it is an independent bug fix and belongs in its own PR.
- Teams uses tenant ID, client ID and client secret. Access tokens last about an hour, so a pasted token cannot serve a scheduled or multi-hour run.

**Alternative**: Database-level or disk encryption only. It does not protect backups or exports.

## R8. Outbound connections

**Facts**

- Smokescreen, the default outgoing proxy, checks the address actually connected to and denies non-public addresses. `[http_proxy] allow_addresses` / `allow_ranges` in `zulip.conf` are controlled by the server administrator only. This meets FR-012 and FR-013 without a new allowlist.
- An administrator can disable the proxy, and `DEVELOPMENT` does not use one.
- `request_file_stream` logs the response body on errors and follows redirects automatically. Teams code follows any `@odata.nextLink` with the token attached.

**Decision**: One module, `zerver/lib/history_import/http.py`, makes all connections for this feature, always through `OutgoingSession`.

- User-supplied addresses are refused in production if no proxy is configured (fail closed). The error tells the administrator why.
- Redirects are followed manually, at most five, rechecking scheme and credential rules at each hop. Archive links must be `https` at every hop. Files may use `http`, without credentials.
- Credentials attach only for `https` and an exact host match: Slack token to `slack.com` and `files.slack.com`; Graph token to `graph.microsoft.com`; client secret to `login.microsoftonline.com`. `HISTORY_IMPORT_TEAMS_CREDENTIAL_HOSTS` can add hosts on self-hosted servers. A Django system check rejects a non-empty value when `CORPORATE_ENABLED`.
- Slack's `t=` URL token is a credential: removed when parsing, never sent to other hosts, never stored or displayed. The bot token goes in a header for `files.slack.com`. If the bot token lacks file access, the `t=` token from the export may be used, for `files.slack.com` only.
- Errors shown to users come from a fixed list. Response bodies are neither logged nor shown.

**Side effect to document**: allowing an internal address in Smokescreen allows it for *all* outgoing requests, including outgoing webhooks, not only imports. The help article and `docs/production/deployment.md` must say so and recommend single addresses rather than ranges. The proxy already receives an `X-Smokescreen-Role` header, which could support per-role rules later.

## R9. Reading large archives without copying them

**Decision**: `zerver/lib/history_import/archive.py` provides a seekable file over HTTP `Range` requests (4 MiB blocks, small LRU cache) and passes it to `zipfile.ZipFile`. Setup requires `206 Partial Content` with a consistent `Content-Range`; otherwise it fails with the FR-008 explanation.

| Source | Read for preview | Message estimate |
|---|---|---|
| Slack | `channels`, `groups`, `mpims`, `dms`, `users` JSON, plus Slack API for emails, roles and emoji | uncompressed size of day files ÷ average size from a sample |
| Mattermost | start of `import.jsonl`, streamed until the first post | remaining size ÷ sampled line size |
| Teams | `usersList`, `teamsList`, `teamsSettings`, members and channel files, plus Graph roles | size of message files ÷ sampled message size |

- Validation applies to both uploads and links, before any extraction: no absolute paths, `..`, symlinks, encrypted entries or duplicate names; limits on entry count, total size and expansion ratio. Sizes are enforced while decompressing, because declared sizes can be false.
- Entries are streamed from the archive, not extracted with `extractall`. Before the run changes anything, it requires free space for the archive plus converted data plus a margin.

## R10. Recognizing "the same archive" (FR-009, FR-029)

**Decision**: An identity with two parts.

1. Computed at preview: SHA-256 over the total size, the full list of entries (name, sizes, CRC-32, order) and the complete content of **every metadata entry** used to determine people, roles, channels, privacy and membership. It also covers 64 entries chosen at random, whose selection is stored on the server and never shown.
2. The full-file SHA-256: computed for uploads immediately, and for links during the first full download. It is recorded in the audit log and must match on resume.

Replacement links and the run itself must reproduce part 1.

**Limit, stated plainly**: FR-008 forbids reading the whole archive before approval, so nothing can prove that every message byte is what the preview was built from. CRC-32 is easy to forge. Someone could deliberately alter message *text* in unsampled entries after approval. They cannot alter roles, membership, privacy or accounts, since that data is fully hashed and effects are capped by the approved preview. The owner never sees message text in the preview either (FR-022), and the record of who supplied the archive remains.

**Alternatives**: `ETag` or `Last-Modified` (controlled by the host, differ between hosts); full hash before approval (contradicts FR-008 and SC-005).

## R11. Approval and the effect ceiling

**Decision**: The preview is stored as rows: one `HistoryImportPerson` per source person and one `HistoryImportChannel` per source channel, with the *approved* outcome. A `preview_digest` covers those rows, the archive identity and exclusions. Submit and approve must send the digest the person was shown; a mismatch returns an error and nothing changes.

- At run time, effects are recomputed from current data and the **less permissive** of approved and recomputed applies (FR-032, FR-033). Anything reduced is recorded with a reason.
- Slack and Teams roles come from an API at run time, so they can legitimately differ from the preview. The ceiling handles this without trusting the source.
- Private-channel merge confirmations are stored separately from the digest, with who confirmed. FR-046 says an owner's confirmation needs no new preview. The preview shows both outcomes. The confirmer's permission, checked with `filter_stream_authorization_for_adding_subscribers`, is rechecked at run time.

## R12. Accounts, channels and access

- **Matching**: `delivery_email__iexact`, same organization, `is_bot=False`, never cross-realm system bots.
- **Creation**: bulk creation without `do_create_user`'s side effects (signup messages, welcome DMs). Audit entries use `USER_CREATED`, so billing and active-user counts stay right. `email_allowed_for_realm` decides whether an account may be active. An account that appears between approval and run is matched, without a role increase.
- **Role changes**: `do_change_user_role(..., notify=False)`, with import attribution. It already updates system groups and licenses.
- **New private channels**: `history_public_to_subscribers=False`, as in existing imports. All group settings that grant content access (`can_administer_channel_group`, `can_add_subscribers_group`, `can_subscribe_group`) are set to nobody. Otherwise the import manager could gain access through the default "channel creator" setting.
- **Merging into web-public channels**: FR-044 permits this for a *public* source channel, which makes internal history readable by anyone on the internet. It is implemented as specified, with a prominent preview warning. The import manager can exclude the channel.
- **Attachments**: `is_realm_public` and `is_web_public` are left `None` so that they are computed from the message's channel. Converters set `is_realm_public=True`, which would be wrong for DMs and private channels.
- **DMs**: all are `DirectMessageGroup` in this version. Recipients are found with `get_or_create_direct_message_group` using *mapped* account IDs, because several source people may map to one account.

## R13. Server and organization controls

**Decision**

- `HISTORY_IMPORT_ENABLED: bool | None = None`; `None` resolves in `computed_settings.py` to `CORPORATE_ENABLED`. This gives on for Zulip Cloud and off for self-hosted servers.
- `HISTORY_IMPORT_REALM_ALLOWLIST: list[str] | None = None` limits it to listed subdomains during the rollout, then is removed. A setting avoids a permanent database column for a temporary need.
- `MAX_WEB_DATA_IMPORT_SIZE_MB` applies to uploads as today: `0` disables uploads, not links.
- When off, the daemon does not claim runs. A run already in progress stops at the next batch and can be resumed.

**Version note**: the spec says "off until 13.1", but this checkout is `14.0-dev`. Work targets `main`. Shipping in 13.1 would need a backport including migrations; see `docs/subsystems/schema-migrations.md`, "Release branches".

## R14. Permission

**Decision**: Add realm setting `can_import_history_group`, following `can_manage_billing_group`: default administrators, `allow_everyone_group=False`, `allow_nobody_group=True`, owner-only changes in `update_realm`. `UserProfile.can_import_history()` returns true for owners, and otherwise requires the group *and* not being a guest. A single helper loads an import for a user and every view and tus hook uses it.

## R15. Testing

**Decision**: Django tests with `responses` and small generated archives; node tests for the comparator and affected data modules; Puppeteer for the settings flow. Concurrency (claims, simultaneous approvals) uses `TransactionTestCase`. Outbound protections are tested at two levels: unit tests for credential and redirect rules, and a manual test against real Smokescreen ([quickstart.md](quickstart.md)), since `responses` cannot prove what the proxy blocks.
