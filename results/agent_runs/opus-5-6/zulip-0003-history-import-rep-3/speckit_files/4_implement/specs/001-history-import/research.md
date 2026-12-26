# Research: History Import

Findings come from reading this checkout (API feature level 526, "Zulip 14.0" changelog heading). Symbols are named so they can be grepped. Items marked **Confirm** are decisions made without the product team.

## R1. Showing old and new messages in sent-time order (FR-034, SC-010)

**Finding.** Zulip orders by `Message.id` everywhere, not only in `fetch_messages`:

- Server: `limit_query_to_range`, `post_process_limited_query`, `find_first_unread_anchor`, `find_date_anchor`, `generate_topic_history_from_db_rows`, `_get_recent_conversations_via_direct_message_group`, `update_messages_for_topic_edit` (`change_later`), `get_latest_message_for_user_in_topic`, `check_update_first_message_id`, `get_context_for_message` and `update_first_visible_message_id`.
- Web: `MessageListData` (sort and binary search), `fetch_status`, `message_events`, `stream_topic_history`, `recent_view_data`, `pm_conversations`, `recent_senders`, and "from here" actions in `stream_popover` and `message_edit`.
- Imported rows necessarily get IDs above every existing message, so without a change they all appear as the newest messages.

**Decision.** Keep IDs as identity only. In organizations that have imported history, order by `(date_sent, id)`.

- A new `Realm.message_history_version` (integer, default 0) selects the behavior. `0` means today's ID ordering, with unchanged queries and plans. It becomes nonzero just before the first imported message is written, and is incremented again on completion so web clients reload stale lists.
- API clients opt in per request with `message_order=sent_time`. The default stays `message_id`, because API clients page with "last ID + 1", and changing that silently would make them skip or loop.
- An ID anchor is resolved to its `(date_sent, id)` key once, then the range is bounded on the key. An unknown or inaccessible anchor ID must not reveal its date; see the message-order contract.
- API `timestamp` has one-second resolution, too coarse to match server order across page boundaries. Messages gain `timestamp_us` (integer microseconds, safely below 2^53).
- The web app replaces scattered `a.id - b.id` comparisons with one module, `web/src/message_order.ts`.

**Alternatives considered**

| Alternative | Why rejected |
|---|---|
| Renumber existing messages into a new ID block, interleaved with imported ones | Works for every client unmodified, but rewrites the primary key of live messages and of `UserMessage`, `Reaction`, attachments and archives; breaks permalinks held in emails, trackers and bots; races with edits, flags and push notifications; cannot be done safely while members use the organization (FR-046) |
| Give imported messages unused lower or negative IDs | IDs are a server-wide sequence with no gaps to use; negative IDs break anchor parsing; neither can interleave with existing messages |
| Sort only in the web app | Pagination fetches the wrong page, so older messages would be missing rather than misplaced |
| Order every organization by `date_sent` | Puts query-plan risk on every organization for no benefit |

**Known limit (Confirm).** The mobile and terminal apps live in other repositories. Until they send `message_order=sent_time` and sort by the new key, they show imported messages after existing ones. This repository can only deliver the API and web app. FR-034 is therefore **not fully met until a mobile release ships**, which must be scheduled before the Cloud launch.

**Performance.** Existing indexes `(realm, date_sent)` and `(realm, recipient, date_sent)` cover the combined feed, channel and direct-message views. Topic views need one new index, `(realm, recipient, upper(subject), date_sent DESC, id DESC)`, added with `AddIndexConcurrently`. Views joining `UserMessage` lose the `(user, message_id)` bound, so users with few messages in a large organization are the worst case. Work package A has a benchmark gate for this.

**Benchmark results (T016).** `./tools/benchmark-message-order --samples 60`, with 3M imported messages interleaved with 0.3M existing ones; PostgreSQL 16 with 128 MB of `shared_buffers`. Times are the 95th percentile in milliseconds, fetching 50 messages before and 50 after an anchor.

| View | Request, message ID | Sent time | Ratio | Query, message ID | Sent time | Ratio |
|---|---|---|---|---|---|---|
| Channel, large | 32.6 | 35.2 | 1.08 | 9.8 | 12.1 | 1.23 |
| Topic, large | 21.4 | 25.0 | 1.17 | 10.1 | 12.3 | 1.22 |
| Channel, small | 32.0 | 34.3 | 1.07 | 10.0 | 12.1 | 1.21 |
| Topic, small | 15.2 | 17.2 | 1.14 | 11.5 | 13.6 | 1.18 |
| Direct messages, one conversation | 606.2 | 37.4 | 0.06 | 567.4 | 23.1 | 0.04 |
| Direct messages, all | 58.0 | 23.5 | 0.40 | 50.7 | 14.6 | 0.29 |
| Combined feed, every message | 29.7 | 31.6 | 1.06 | 6.3 | 9.7 | 1.53 |
| Combined feed, 2% of messages | 28.6 | 36.7 | 1.28 | 6.2 | 14.2 | 2.31 |
| Combined feed, 0.02% of messages | 28.7 | 33.0 | 1.15 | 9.2 | 17.1 | 1.87 |
| Combined feed, only old messages | 17.7 | 25.3 | 1.43 | 7.1 | 10.5 | 1.48 |

- The gate is measured on the whole `GET /messages` request, which is what clients wait for. **Every view is within 1.5×.** The query columns only cover finding which messages to return, and show the difference more clearly: people with few messages pay about 5-8 ms more, so their ratios are above 1.5 there.
- Two changes came from this benchmark. Resolving an anchor the user received now takes one query rather than a full access check, and queries in sent-time order do not use parallel workers. The latter made the 2% view 5 times slower, because each worker reads far more messages than needed.
- Merge joins are disabled for both orders while measuring. This database has few users, for which PostgreSQL picks a plan that takes over 0.5 seconds in message ID order, making any other result look good. The slow message ID results for direct messages also come from existing queries, which this feature does not change.
- `EXPLAIN` for organizations that have not imported history is unchanged, since they run the same queries; `test_queries_unchanged_without_imported_history` checks this.
- The `UserMessage` date option from plan.md is thus not needed.

## R2. Side effects of imported IDs being high

Each of these is a real defect if ignored:

| Code | Problem | Resolution |
|---|---|---|
| `add_missing_messages` (soft deactivation) | Imported IDs exceed `last_active_message_id`, so returning users would get imported messages as **unread** | Partition by provenance: imported rows are inserted with the `read` flag; imported messages in protected-history channels are never backfilled |
| `update_first_visible_message_id` | On plans with a history limit, imported messages count as newest and **hide real recent messages** | Compute by `(date_sent, id)` in affected organizations; store the boundary date in a new `Realm.first_visible_message_date_sent` |
| `_get_recent_conversations_via_direct_message_group` | The 1,000 "latest" direct messages would all be imported ones | Order by sent time |
| `get_raw_unread_data` | Uses `message_id >= first_visible_message_id` | Use the shared visibility filter |
| `Stream.first_message_id` | Points at the oldest native message | Set to the earliest message by sent time after writing |
| `move_messages_to_archive` | Uses raw SQL deletes; a database foreign key from provenance would block deletion | Provenance stores a plain integer message ID with no constraint, so it also survives deletion |
| Analytics counts | Past hours are already aggregated, so imported messages are not counted as sent | Accepted, documented; operators get import metrics separately |

## R3. Reusing the converters

**Finding.** `do_convert_directory` (Slack, Teams) and `do_convert_data` (Mattermost) write a full realm dump. `do_import_realm` always creates a realm and relies on module-level `ID_MAP`, so it cannot target an existing one.

**Decision.** Keep the converters as the source of message conversion. Add an optional `ConversionOptions` argument, whose default leaves today's output byte-for-byte unchanged, and write a new merge stage in `zerver/lib/history_import/`. Helpers that are already independent of realm creation (bulk insert, upload destinations, rendering) are extracted from `import_realm.py` in no-behavior-change commits.

Converter gaps that the options must close:

| Gap | Needed |
|---|---|
| Output has generated IDs only | Sidecar files mapping users, channels and messages to stable source keys, needed for resuming and for applying the plan. Extra keys cannot go in the dump, because `bulk_import_model` passes every key to the model |
| Roles differ from FR-026: Mattermost `team_admin` and Teams Global Administrator become **owner**; Mattermost `system_admin` is ignored | Converter roles are ignored; roles come only from the approved plan, built by `roles.py` |
| `validate_user_emails_for_import` aborts on one bad email; `get_user_email` raises when missing | Report as placeholders |
| Mentions are emitted as `@**Full Name**` | A matched person may have another Zulip name, or share a name with someone else. Emit `@**Name\|user_id**` from the person mapping, and channel links from the channel mapping |
| `mentioned` flags are set on `UserMessage` | Cleared (FR-035) |
| Failed downloads leave a broken `/user_uploads/` link | Resolve files before rendering, and restore the original link on failure (FR-043) |
| Mattermost converts one realm per team, and drops direct messages with several teams | Use the existing `combine_into_one_realm=True` |
| Mattermost reads the whole export into memory | Stream the file for previews; measure run memory at 3.1M messages |
| Mattermost and Teams do not turn replies into topics | Apply Slack's `get_zulip_thread_topic_name` rule to reply chains |
| `do_convert_zipfile` rejects any archive with a non-JSON entry | The new reader ignores and reports unrecognized entries, but still requires the source's mandatory files |

**Limits inherited from the converters**, shown in the preview and help article: Teams direct messages and private Teams channels are not converted today, and Mattermost exports have no avatars. FR-033 is met for Teams only when its converter gains support.

**Topic for non-thread Teams messages (Confirm).** A Zulip channel corresponds to a *team*, so its Teams channels share one Zulip channel. We keep the existing rule of using the Teams channel's name as the topic instead of `imported from Microsoft Teams`, since FR-032's literal reading would lose which channel a message was in.

## R4. Reading archives by link (FR-007 to FR-011, SC-005)

**Decision.** `RemoteArchiveFile`, a seekable read-only file over HTTP `Range` requests, is given to Python's `zipfile`. A ZIP's central directory is at the end, so names, sizes and checksums of a 100+ GB archive need only a few requests. Uploaded archives go through the same code using the upload backend.

- A server that ignores `Range` (returns 200) fails setup with an explanation. The response body is not read.
- Every response must have the `Content-Length` and `ETag`/`Last-Modified` seen first; otherwise reading stops as "changed".
- Redirects are followed manually, at most 5. Each hop must be `https` and goes through the outgoing proxy.
- Only entries the source adapter recognizes are read. Names are never used as filesystem paths: extracted files get generated names inside a private directory. Entries that are absolute, contain `..`, or are symlinks, encrypted or duplicated reject the archive.
- Limits are enforced on **bytes actually decompressed**, not on declared sizes, which an attacker controls: per entry, in total, by ratio, and by number of entries.

**Archive identity.** Two SHA-256 values:

- `contents_digest`: sorted `(name, size, CRC-32)` for every entry.
- `metadata_digest`: canonical people, roles, channels, memberships and conversation metadata from the archive.

CRC-32 also detects accidental file changes, but it is not collision resistant. People, roles and access are covered by SHA-256 over their real content.

**Preview speed.** Slack and Teams metadata are small separate files, and message counts are estimated from uncompressed sizes plus a sample. Mattermost keeps everything in one `import.jsonl`, with direct channels after posts, so the whole text entry must be streamed. Very large Mattermost exports may miss the 2-minute target; SC-005 allows 10%.

**Alternatives.** Copying the archive first violates FR-008. A new remote-ZIP dependency is unnecessary, as `zipfile` accepts any seekable file.

## R5. Slack and Teams roles are not in the archive

**Finding.** Slack's people list comes from `users.list`, and Teams roles from Microsoft Graph, at conversion time. Hashing the archive alone would let roles change after approval.

**Decision.** The preview stores a **roster snapshot** (source ID, email, name, role, active, type), covered by the plan digest. The run uses the snapshot, not fresh data. It re-reads the live roster only to grant *less*: someone deactivated or demoted since approval gets the lower result. People added since get inactive placeholders and are reported. A change in the live roster alone does not withdraw approval, since busy workspaces change daily.

The Slack token's workspace (`team.info`) must match the `team_id` in the archive's `users.json`, so one workspace's roster cannot be applied to another's export.

## R6. Preventing requests to internal addresses (FR-041)

**Finding.** `OutgoingSession` sends traffic through Smokescreen, which resolves names itself and denies non-public addresses, including after DNS tricks. `allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf` already give server administrators the exception FR-041 wants. But `get_slack_api_data`, `check_slack_token_access` and `get_microsoft_graph_api_data` call `requests.get` directly, and administrators can turn the proxy off with an empty `host`.

**Decision.**

- All history import traffic uses one `OutgoingSession` subclass; the direct `requests.get` calls are converted to `OutgoingSession` as a separate preparatory fix.
- In production, if no outgoing proxy is configured, links and file downloads **fail closed** with an operator-facing explanation.
- No application-level IP check is added: checking and then connecting separately can be defeated by DNS changes, and it would duplicate the proxy.
- Administrators who point Zulip at their own proxy are responsible for its rules; the documentation says so.

## R7. Credentials (FR-042, FR-050, FR-051)

**Finding.** The existing Slack import logs its token (`import_slack_data` logs `event["slack_access_token"]`) and puts it in the queue event. `request_file_stream` logs response bodies. Slack exports also embed tokens in file URLs as `?t=xoxe-…`.

**Decision.**

- Credentials and links are encrypted with Fernet (`cryptography` is already a dependency), using a key derived by HKDF from `SECRET_KEY` with a feature-specific label. If `SECRET_KEY` is rotated, decryption fails and the import waits for them to be re-entered.
- Queue payloads and command arguments carry only the import ID.
- `credentials_for_url` attaches a credential only for `https` and an exact vendor match: `slack.com` or a subdomain for Slack, `graph.microsoft.com` for Teams. It is evaluated again on every redirect and on Graph's `@odata.nextLink`.
- `strip_url_secrets` removes embedded tokens, signatures and user info before a URL is stored, logged, shown or left in a message. Tokens embedded in URLs for non-vendor hosts are removed **before requesting**.
- The existing flow's token logging is a separate, independently mergeable fix.

**Alternatives.** Plaintext columns fail "stored protected". A new secret in `zulip-secrets.conf` adds an operator step across multi-host deployments for little gain.

## R8. Where the work runs (FR-020, FR-046, FR-047, SC-006)

**Finding.** `deferred_work_high_latency` has one consumer, is optional, and is shared with exports. A 48-hour import would block it, and RabbitMQ redelivers the whole job on a restart.

**Decision.** PostgreSQL is the source of truth, processed by a new supervised command `process_history_imports`, modeled on `deliver_scheduled_messages`.

- `--mode=run` with two processes, and `--mode=prepare` with one, so previews are not blocked by long runs.
- Claiming is done in a short transaction under a transaction-level advisory lock. It checks server-wide running count < 2 and none running in the organization, then records a lease that the worker renews. Session-level advisory locks are avoided because PgBouncer transaction pooling breaks them.
- An expired lease means interruption; another worker resumes. Each write batch re-checks the lease token inside its transaction, so a stalled worker cannot write after being replaced.
- SIGTERM finishes the current batch and releases the lease, so deploys do not fail imports.

**Measurements (T111).** Generated archives, on a development machine with one `run` process and a database on the same machine. The archives are synthetic, and responses from other servers are simulated, so these do not replace the rehearsal at a customer's size.

| Check | Target | Result |
|---|---|---|
| Preview of a 100 GB linked Slack-style archive with 270,000 entries (simulated 50 ms latency, 100 Mbit/s) | 2 minutes, 1% transferred | 12 seconds, 0.07% transferred in 46 requests, 640 MB peak memory |
| Slack import, 20,000 messages, 1,000 new accounts | | 196 seconds, 335 MB peak memory |
| Slack import, 60,000 messages, 6,000 files, 1,000 new accounts | | 330 seconds, of which 22 for files; 380 MB |
| Slack import, 200,000 messages, 1,000 new accounts | | 763 seconds, 368 MB, 211 MB of working files |
| 1M-message run | 4 hours | About 1 hour, extrapolated |
| 3.1M messages, 410,000 files | 48 hours | About 3 hours plus the time to transfer the files, extrapolated |

- About 3 minutes of each run are for creating the 1,000 accounts, mostly generating their avatars. Messages then take 3 ms each.
- Peak memory grows by about 0.2 MB for each 1,000 messages, from the mapping of source messages, so 3.1M messages need about 1 GB. Mattermost posts are already read line by line.

## R9. Writing exactly once (FR-047, SC-009)

**Decision.** Every imported object has a stable source key, recorded with its Zulip ID **in the same transaction** as the object.

- Messages: Slack channel ID + `ts`; Teams team/channel/message ID; Mattermost has no post ID, so channel + author + `create_at` + content hash + occurrence number.
- Each batch (1,000 messages) commits messages, `UserMessage` rows, reactions, attachment links and provenance together. On resume, recorded keys are skipped.
- Files have a ledger row before download, with a fixed `path_id`, so a retry overwrites rather than duplicates.
- Resuming on another host repeats conversion from the archive; the ledger, not the working directory, prevents duplicates.
- Accounting: `source messages = written + skipped (by reason) + excluded`. A mismatch at the end fails the run.

## R10. Which `UserMessage` rows to create

Creating a row for every member and message could reach hundreds of millions.

| Case | Rows |
|---|---|
| Direct messages | All participants, including deactivated ones |
| Private channels with protected history | All current source members, since access requires the row |
| Other channels | Current source members who are not long-term idle; idle members are backfilled as read on return (R2) |

All rows have `read` set, and no mention or alert-word flags. New accounts that `long_term_idle_helper` classes as idle start soft-deactivated. People who left a source channel get no rows. Existing Zulip subscribers who were not source members get none either; in shared-history channels they can still read the messages in channel and topic views.

## R11. Access rules for channels (FR-029, FR-030)

**Audience order:** web-public > public > private with shared history > private with protected history. A source private channel ranks as private with shared history. A merge needs target rank ≤ source rank **and** the manager's ability to add subscribers, using the existing content-access and `get_streams_to_which_user_cannot_add_subscribers` checks. The latter's comment requires callers to check access first, since administrators otherwise pass for private channels they cannot access.

**Existing private channel members (Confirm).** Merging private history into a private Zulip channel shows it to members who were not in the source channel. The spec does not list this. The plan names them for the approver. If anyone else could read the target at run time, the run falls back to a separate channel (FR-021).

**Creating channels.** `create_stream_if_needed(acting_user=creator)` would make the creator a channel administrator through the `channel_creator` default, which is access nobody approved. Channels are created with no creator, so that group is Nobody; organization administrators can still manage them.

**Names.** Separate channels are named `<name> (imported from Slack)`, with a number if needed, truncated to `Stream.MAX_NAME_LENGTH`.

## R12. Creating accounts (FR-025)

**Finding.** `do_create_user` sends signup notifications and welcome messages, joins default channels and marks history. Accounts with `is_mirror_dummy=True` are activated when someone signs up with that email.

**Decision.** A new `bulk_create_imported_users` action creates accounts, system group memberships, audit rows, client events and license updates without those side effects. New accounts join **only** source channels. Placeholders get generated, non-routable addresses so they cannot be claimed by signing up. People who were deactivated in the source keep their real address, with `is_active=False` and `is_mirror_dummy=False`, so only an administrator can activate them. `is_imported_stub=True` is used as in existing imports.

## R13. Approval and attribution

- A plan is immutable and identified by a digest. Approve and submit send the digest they were shown; a mismatch returns an error and the new plan.
- For audit rows, `acting_user` is the **approver**, whose authority permitted the change, and `extra_data` holds the import, creator and approver IDs.
- **Creator loses permission (Confirm).** FR-020 would leave such an import stuck forever. A re-approving owner becomes its `manager`: channel permission checks then use the owner, the plan is rebuilt first, and the audit log records it. `creator` never changes.

## R14. Availability settings (FR-005)

`HISTORY_IMPORT_ENABLED: bool | None = None`, where `None` means "on if `CORPORATE_ENABLED`" (Zulip Cloud), plus `HISTORY_IMPORT_ENABLED_SUBDOMAINS: list[str]` for gradual rollout. A per-realm database flag was rejected as unnecessary state for a temporary need. `MAX_WEB_DATA_IMPORT_SIZE_MB = 0` (the self-hosted default) disables only the upload option.

**Version.** The spec targets Zulip 13.0, but this checkout's API changelog is already at 14.0. Changes notes must use the heading in `api_docs/changelog.md` at implementation time; whether to backport is a release decision.

## R15. API exposure

Endpoints are ordinary `rest_path` routes, documented in `zulip.yaml`. Events carry only ID, status and revision, and clients fetch details, which are filtered by permission (FR-003). This avoids putting private channel names in event queues.

## R16. Test approach

Existing patterns are reused: `ZulipTestCase`, `responses` for HTTP, and Slack, Mattermost and Teams fixtures. New needs are a small range-capable fake for archives, a two-connection test for claim and cancel races (`ZulipTransactionTestCase`), and fault injection after each batch commit.
