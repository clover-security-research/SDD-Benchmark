# Phase 0 Research: API Tokens & Connected Apps

All unknowns from the plan's Technical Context are resolved here. Findings were read from the code at `3ed5a54415`; symbols are named rather than line numbers. Items marked **verify first** rest on library behavior that was not executed during planning and must be proven by a test before code depends on them.

## What the existing code implies

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | API keys are accepted at four places, not one: `authenticated_rest_api_view`, `webhook_view`, `authenticated_uploads_api_view`, and tusd's `authenticate_user`. All call `validate_api_key`. | `zerver/decorator.py`, `zerver/views/tusd.py` | Recognize tokens in `validate_api_key`; authorize in one helper that all four call (R2, R3). |
| F2 | With HTTP basic auth, *every* `JsonableError` raised while authenticating is re-raised as `UnauthorizedError`, so a wrong key there returns 401 with code `UNAUTHORIZED`, not `INVALID_API_KEY`. | `authenticated_rest_api_view` | Scope errors must be raised outside that `try`; see R4 for the code. |
| F3 | tusd authentication swallows a failed `Authorization` header and falls back to the session cookie. | `authenticate_user` | A request presenting a `zt_` secret must never fall back. |
| F4 | `rest_dispatch` lets a `method` form parameter override the HTTP verb. | `get_target_view_function_or_response` | Policy must be read from the resolved view, never from the verb or path. |
| F5 | One view may do several things: `update_user_by_id_api` changes role, name and **email**; `update_realm` will change this feature's own settings; `add_subscriptions_backend` can create channels. | `zerver/views/` | Some views need parameter-level checks (R3). |
| F6 | An event queue is authorized only by user ID (`access_client_descriptor`). `narrow` filters only `message` events. | `zerver/tornado/event_queue.py` | Bind queues to a credential and filter every event type (R6). |
| F7 | `reaction`, `submessage` and `update_message_flags` (op `add`) events carry message IDs but no channel. | `zerver/lib/event_types.py` | Senders must add internal channel information (R6). |
| F8 | `receiver_is_off_zulip` treats any message-receiving queue as the user being online. | `zerver/tornado/event_queue.py` | A dashboard's token would silently suppress its user's notifications; token queues must not count (R6). |
| F9 | A file's owner can always access it, and sending a message that links to a file the sender can access attaches it to that message. | `validate_attachment_request`, `do_claim_attachments` | Without a check, a channel-limited token could post a link to a private file in its listed channel and then download it (R5). |
| F10 | nginx's access log records `$request`, including `?api_key=` on webhook and upload URLs. Sentry receives query strings. | `nginx.conf.template.erb`, `zproject/sentry.py` | Redaction is needed in both, not only in Django (R11). |
| F11 | `RealmAuditLog` rows are created at many call sites, individually and with `bulk_create`. | `zerver/actions/` | Attribute them from request context, not by editing each site (R10). |
| F12 | `manage.py change_password` calls `set_password` directly, bypassing `do_change_password`. | `zerver/management/commands/change_password.py` | Route it through `do_change_password` so that tokens are revoked. |
| F13 | Smokescreen blocks internal addresses, but operators can replace or disable the proxy, and development has none. It would also block an allowed internal secret store. | `zerver/lib/outgoing_http.py` | Destination rules need their own enforcement (R8). |

## R1. Storing and looking up secrets

- **Decision**: Generate `zt_` + 40 characters with `secrets.choice` over `[A-Za-z0-9]`. Store only a SHA-256 digest, in an `APITokenSecret` table with a unique index, plus the last four characters. Look the digest up in the database on every token request, with no memcached entry. Load the user through the existing cached `get_user_profile_by_id`.
- **Rationale**: 40 random characters are about 238 bits, so a slow password hash adds latency and no security. One indexed query makes revocation and narrowing take effect on the next request (FR-016, SC-004) without cache-invalidation races. The user object keeps the freshness API keys have today.
- **Alternatives considered**: Memcached like `get_user_profile_by_api_key` (a stale refill can race a revocation). Argon2 (cost on every request, cannot be looked up by index). Plaintext, like today's keys (violates FR-038). Hash columns on the token row (three nullable unique columns and awkward swaps).

## R2. Carrying the token's access through a request

- **Decision**: `validate_api_key` puts an immutable `APITokenAccess` (token ID, user ID, scopes, `channel_ids` as a frozenset or `None` for unlimited, expiry, requester ID) on `RequestNotes`. The shared authorization helper runs the view inside a `ContextVar` scope that is reset in `finally`. Access functions call `get_api_token_access(user_profile)`, which returns `None` unless the context's token belongs to *that* user.
- **Rationale**: The access functions already take `user_profile` and have dozens of callers; a new parameter could be forgotten silently, whereas a context cannot. The user match matters because one request also evaluates access for other recipients and sends as Notification Bot, which must not be limited. `ContextVar` is already used in this codebase.
- **Alternatives considered**: Threading a parameter everywhere (fails open when omitted). An attribute on `UserProfile` (lost on refetch). Checking responses in middleware (cannot stop writes).
- **Limits**: Queue workers and Tornado have no context. Tornado receives access explicitly (R6). No operation offered to tokens may defer an *authorization decision* to a worker.

## R3. Declaring scopes, failing closed

- **Decision**: A decorator beside each view, `@api_token_policy(scope=..., channel_limit=...)`, stores a policy as a function attribute, which `functools.wraps` preserves. Views without a policy refuse tokens. `channel_limit` is `ENFORCED`, `UNAFFECTED` or `REFUSED`, and defaults to `REFUSED`, so a channel-limited token can reach only endpoints someone has declared safe. `webhook_view` applies `messages:send` itself. Views that do several things also call `check_api_token_parameters`, which refuses any supplied parameter not on that view's token allowlist.
- **Rationale**: Keeps the rule next to the code it governs, is greppable, and denies by default (FR-006). A parameter allowlist also means a parameter added later is refused until reviewed.
- **Test**: One test walks the URL resolver and compares every (route, method) to a checked-in table matching [contracts/scope-map.md](contracts/scope-map.md); any new endpoint fails until classified.
- **Alternatives considered**: String flags in `urls.py` (cannot express channel handling or parameters). A central path table (diverges from F4). Deriving scopes from OpenAPI (documentation would become a security control).

### Classifications the specification leaves open

| Operation | Decision | Reason |
|---|---|---|
| Marking read, starring | `messages:manage` | "Read-only" should not change state. |
| Drafts, scheduled messages, reminders | Read: `messages:read`; write: `messages:send` | Follows the content. |
| Typing notifications, rendering | `messages:send` | Part of composing. |
| Creating or inviting users; names; profile fields | Refused | Not in the `users:manage` description; accounts are credentials. |
| Own settings, own status, muting, devices, exports, bots, channel email address | Refused | No scope describes them. Several expose or create credentials. |
| Realm settings | `organization:manage`, except the three settings this feature adds | FR-007. |

**Accepted residual risk**: `users:manage` can change roles and groups, so a token whose user is an administrator can put someone in the approver group. That is what the scope says it does; it is stated on the approval screen and attributed in the audit log.

## R4. Errors

- **Decision**: Any failure involving a `zt_` secret that is unknown, expired, revoked, rotated out or used while the feature is off returns the same 401 with code `INVALID_API_KEY` and message "Invalid API key" on every path, including basic auth. Responses for 32-character keys do not change. A missing scope returns 403 `API_TOKEN_MISSING_SCOPE` with `missing_scope`; an operation closed to tokens returns 403 `API_TOKEN_NOT_ALLOWED`. For channel-limited tokens, *every* failed channel lookup (missing, inaccessible or unlisted) returns the same 403 `API_TOKEN_CHANNEL_NOT_ALLOWED`; inaccessible messages keep the existing "Invalid message(s)".
- **Rationale**: FR-012 names `INVALID_API_KEY`, but F2 shows basic auth does not return that today. Changing it for existing keys would break FR-060, so only the new secrets get it.
- **Guests**: A token whose user is currently a guest gets 403 `API_TOKEN_NOT_ALLOWED`: it is suspended, not invalid.

## R5. Enforcing channel limits in Django

- **Decision**: Enforce at the existing access choke points, and have each `ENFORCED` view tested against an uncooperative client:

  | Choke point | Rule for a channel-limited token |
  |---|---|
  | `has_message_access`, `bulk_access_stream_messages_query` | Listed channel messages only; never direct messages |
  | `get_base_query_for_search` (**both** branches), date and first-unread anchors | Restrict `recipient` to listed channels |
  | `user_has_content_access`, `user_has_metadata_access`, `access_stream_*`, `get_streams_for_user`, `get_metadata_access_streams`, subscription gathering | Listed channels only |
  | Sending: `check_message`, scheduled messages, drafts, reminders, typing | Listed channel destination; no direct messages |
  | Editing: `check_update_message` | Source *and* destination listed |
  | `do_update_message_flags`, narrow flag updates, mark-all-read | Listed channels only; mark-all-read refused |
  | Unread, recent conversation, starred and topic queries | Filtered |
  | `validate_attachment_request`, attachment lists | Needs a message in a listed channel; ownership and direct messages give nothing |
  | Mention and channel-link rendering | Unlisted private channels render as plain text, so rendering cannot probe for them |

- The rule is always *intersection* with what the user may do now (FR-015), so it is added to these checks and never replaces them.
- **Files (F9)**: `do_claim_attachments` uses the same rule, except that a token may claim a not-yet-shared file that it uploaded itself. This needs a nullable `api_token` on `Attachment`.
- **Edit history**: previous-channel IDs that are not listed are omitted from history entries.
- **Alternatives considered**: Rewriting the request's `narrow` (covers only fetches). Creating a shadow user per token (changes sender identity, breaks FR-005).

## R6. Real-time events

- **Decision**:
  1. Each queue stores the ID of the token that opened it, or `None`. Every use, including `DELETE /events` and Django's internal fetch during registration, must match; a session, Full access key or other token cannot use a token's queue, nor the reverse. The token's ID survives rotation, so FR-018 holds.
  2. Default deny by event type: only types in [contracts/events.md](contracts/events.md) reach a token queue, given its scopes.
  3. For channel-limited tokens each type has an extractor returning its channel IDs. No extractor, or no channel, means no delivery.
  4. Senders of `reaction`, `submessage`, `update_message_flags` and `attachment` events add an internal field with channel IDs, removed before delivery exactly as `internal_data` is for messages.
  5. On commit of any change to a token, an internal `api_token_changed` event goes to the user's Tornado shard, following the `cleanup_queue` pattern. Tornado replaces the access, re-filters *undelivered* events, and on revocation drops the queue and ends the waiting request.
  6. Every `GET /events` re-authenticates and refreshes access before returning anything. Expiry is checked against the clock when events are added, so it needs no notification.
  7. Token queues are ignored by `receiver_is_off_zulip` and the missed-message hook (F8).
- **Rationale**: 5 stops delivery promptly, while 6 guarantees correctness even if the notification is lost.
- **Moves**: A move from a listed to an unlisted channel becomes `delete_message` for a limited token. A move in the other direction is not delivered, because the event would name the unlisted channel; clients see the message on their next fetch. This is documented.
- **Registration**: `/register` requires `messages:read`. Requested types are intersected with allowed ones before `fetch_initial_state_data`, and state that mixes channels is filtered there. Fields that always come back (version, queue ID) are harmless.
- **Upgrade**: new `ClientDescriptor` fields default to `None` in `from_dict`, so persisted queues load.

## R7. Connection requests

- **Decision**: A database-backed device-style flow. Apps get a UUID, a polling secret (stored as a digest), a link and an 8-character verification code. Every update increments `version` under a row lock. **The token is generated during the claim, not at approval**, so no usable secret exists while a request waits, and none has to be stored.
- **Approval binding**: The decision carries `version` *and* the channel IDs the reviewer saw. Apps have no account, so they may name channels; a rename between review and click could otherwise point a name at another channel. Mismatch returns 409 with the current request, and the page highlights the differences from what it had displayed.
- **"Holds the access"**: `users:manage` and `organization:manage` need an administrator; other scopes need a non-guest; each channel needs current content access. Missing, inaccessible and ambiguous channels are shown identically as the text the app supplied.
- **Claim**: Under the lock, recheck the user, requester, group membership (for approvers), access, limits and maximum lifetime. A failure ends the request as `expired` with a reason and notifies the requester. If the response to a successful claim is lost, the app must start again; the token is shown exactly once.
- **Secrets in requests**: The polling secret travels in the POST body only, never in a URL.
- **Alternatives considered**: OAuth 2.0 device grant via a library (its model has no approver acting for a requester, updates or version binding; being an OAuth provider is out of scope). Redis storage (loses 7-day requests and history).

## R8. Rotation delivery and destination rules

- **Decision**: A `RotationDeliverySession` beside `OutgoingSession`. For each hop it requires `https`; resolves the host once; rejects it if **any** address is not globally routable (loopback, private, link-local, multicast, reserved, and IPv6 forms embedding such IPv4 addresses); then connects to that checked address, verifying the certificate and SNI against the hostname. Environment proxies are ignored. Public destinations use the configured proxy, asking it for the checked address, so Smokescreen remains a second barrier. Allowed internal destinations connect directly. **Verify first**: that `requests`/`urllib3` honor `server_hostname` and `assert_hostname` through a `CONNECT` proxy to an IP address.
- **Redirects**: Not followed automatically. Up to three 307/308 responses are followed, to the same host and port or to an operator-allowed destination, each through the same checks. 301, 302 and 303 count as failures because they would turn the POST into a GET.
- **Operator setting**: `API_TOKEN_ROTATION_ALLOWED_INTERNAL_DESTINATIONS`, a list of `host`, `host:port` or CIDR entries, default empty. It applies only to rotation deliveries. Zulip Cloud (`CORPORATE_ENABLED`) ignores it, and a Django system check reports an error if it is set there.
- **Consequence**: A server that can resolve public names only through its proxy cannot deliver; it fails closed with an explanation. This is documented.
- **Signature**: `X-Zulip-Signature: sha256=<hex>` over the exact body. The body has a delivery ID and timestamp so receivers can reject replays.
- **Alternatives considered**: Checking the URL and then calling `requests` (DNS rebinding). Relying on Smokescreen alone (F13).

## R9. Rotation state and scheduling

- **Decision**: A supervisor-managed command, `process_api_token_jobs`, modeled on `deliver_scheduled_messages`, wakes each minute to start due rotations, expire requests, send reminders and delete old usage samples. HTTP deliveries run in a new `api_token_deliveries` queue worker, so a slow receiver delays nothing else. State lives in the database; the queue only carries IDs, and lost messages are picked up again.
- **Ambiguous delivery**: If the receiver stored the new secret but its reply was lost, treating that as failure would break the integration. So a pending secret is accepted for authentication while its delivery is in progress, and **first use counts as proof of delivery**. Retries carry the same secret and delivery ID.
- **At most two secrets**: A scheduled rotation waits for an earlier overlap to end. A manual one first retires the previous secret and cancels any pending delivery.
- **Retries**: After the first attempt, at 1, 5, 15, 45 and 120 minutes. Then the pending secret is deleted, Notification Bot tells the user, and the next attempt is a day later.
- **No lock during HTTP**: Claim the delivery with a lease, commit, send, then re-lock and confirm it was not cancelled. Immediately before sending, recheck the token and address.
- **Encryption**: Pending secrets and signing secrets are encrypted with Fernet (`cryptography` is already a dependency) under a key derived with HKDF from `SECRET_KEY`. Changing `SECRET_KEY` makes them unreadable: rotation is then turned off for those tokens and their users told, while tokens keep working.
- **Address supplied by an app**: The interval defaults to 30 days, is part of the reviewed request, and the signing secret is returned at claim.
- **Bot ownership**: When a bot changes owner, automatic rotation is turned off, because the address belongs to the previous owner.

## R10. History, activity and audit

- **Decision**: Token rows are never deleted on revocation; `ended_at` and a reason are set and their secrets deleted. Lifecycle events go to an append-only `APITokenActivity`. Usage goes to `APITokenUsage`, unique per (token, operation, hour), written by a batching `api_token_usage` queue worker that also updates `last_used_at`.
- **Audit log**: `RealmAuditLog.api_token` is a nullable foreign key whose Python-level default reads the request context (R2), covering `create` and `bulk_create` at every site. The requester is reached through the token. Lifecycle events are not written to `RealmAuditLog`.
- **Rationale**: A separate queue keeps the very busy `user_activity` path unchanged. Operations are recorded as `METHOD /route-template`, which contains no parameters.
- **Exports**: All new tables are registered in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES`; the `api_token` columns are dropped from exported audit logs and attachments.

## R11. Keeping secrets out of logs

- **Decision**: An nginx `map` redacts `zt_…` in the logged request and referrer. A `before_send` / `before_send_transaction` scrubber does so for Sentry. New parameter names join `ZulipExceptionReporterFilter`. A `logging` filter redacts the pattern as a last resort. Responses containing a secret are never cached. SC-005 is tested by exercising each flow and searching all captured output.

## R12. Who can manage tokens, and how

- **Decision**: Everything that creates, returns, widens or approves a credential requires a **web session** (`/json`), not a Full access key. Listing and revoking also work with a Full access key.
- **Rationale**: The specification requires a session only for approvals. Extending it is a deliberate tightening: otherwise someone with a leaked Full access key could mint tokens that survive regenerating it, defeating the usual response to a leak.
- **Bots**: Only the bot's owner manages its tokens. Administrators can see and revoke them.

## R13. Interface

- **Decision**: One server-rendered page, `/connect/app/<request_id>`, serves both the requester and approvers. It uses `zulip_login_required`, which preserves the destination through login, and nginx already sends `X-Frame-Options: DENY`. Lists live in the settings overlay in new personal and organization sections. The web app is told to refetch by content-free `api_tokens_changed` and `app_connection_requests_changed` events, following `invites_changed`.
- **Rationale**: Notification links and app links work alike without loading the web app, and there is one implementation of the most sensitive screen.
- **Non-administrator approvers** see only the Requests tab of the organization section.

## R14. Schema changes

- New tables, plus nullable `api_token` columns on `RealmAuditLog`, `Attachment` and `ArchivedAttachment`, are safe with the previous release running. No backfill.
- `RealmAuditLog` and `Attachment` are large, so their foreign keys follow "Foreign key columns" in `docs/subsystems/schema-migrations.md`: add the column without its constraint, add the constraint as `NOT VALID`, then validate it separately. A plain `AddField` would lock the table.
- Those foreign keys use `db_index=False`. The one index needed on the audit log is added with the `add_index` helper from `zerver.lib.migrate`, with `atomic` set as that document requires.
- The two realm group settings follow the established three-step pattern: nullable field, backfill, then non-null.
