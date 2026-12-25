# Research: API Tokens & Connected Apps

Decisions that resolve every unknown in the plan's Technical Context. All statements about current behavior were checked against this checkout. Nobody was available for questions; decisions a reviewer may want to overturn are marked **[review]** and collected at the end.

## Current behavior that shapes the design

| Finding | Where | Consequence |
|---|---|---|
| Every API-key login goes through `validate_api_key` → `access_user_by_api_key`. Callers: `authenticated_rest_api_view`, `authenticated_uploads_api_view`, `webhook_view` (all in `zerver/decorator.py`) and `authenticate_user` in `zerver/views/tusd.py` | — | One place to recognize tokens; four places to enforce scope |
| Beanstalk, Freshdesk and Zendesk webhooks use `authenticated_rest_api_view(webhook_client_name=…)` instead of `webhook_view` | `zerver/webhooks/*/view.py` | They need the same `messages:send` rule |
| The tusd hook falls back to session auth when the API key is rejected | `authenticate_user` | A rejected token must not fall through |
| `rest_dispatch` picks the view after applying the `method=` override | `get_target_view_function_or_response` | A rule attached to the chosen view covers overrides |
| `authenticated_rest_api_view` turns every login failure into `UnauthorizedError(e.msg)`, so a wrong key over HTTP Basic gives `401` + `UNAUTHORIZED`; only URL-key routes give `INVALID_API_KEY` | `zerver/decorator.py` | See R3 |
| `GET /events` without a `queue_id` can create a queue with caller-chosen parameters | `get_events_backend` | Tokens must be stopped from using it to skip `/register` |
| Event queues are checked only by user ID | `access_client_descriptor` | Queues must be bound to a credential |
| `reaction`, `submessage` and most `update_message_flags` events carry message IDs but no channel | `zerver/lib/event_types.py` | See R6 |
| `realm_bot` events and `realm_bots` state contain API keys | `get_owned_bot_dicts` | Never delivered to tokens |
| `GET /users/me` and `/register` return `max_message_id`, taken from all the user's messages including DMs | `get_profile_backend`, `fetch_initial_state_data` | Recomputed for channel-limited tokens |
| Edit history and message dicts include `prev_stream` | `zerver/views/message_edit.py` | Redacted for channel-limited tokens |
| `receiver_is_off_zulip` treats any message-receiving queue as "the user is online" | `zerver/tornado/event_queue.py` | See R7 |
| A send with a forged `sender` checks the forged user, not the caller | `send_message_backend`, `check_message` | The channel check must use the caller |
| `check_send_webhook_message` swallows `StreamDoesNotExistError` and returns success | `zerver/lib/webhooks/common.py` | A channel refusal needs a different exception |
| nginx logs the full request line, including `?api_key=…` | `puppet/zulip/templates/nginx.conf.template.erb` | Must redact `zt_` secrets |
| `X-Frame-Options: DENY` is already sent for all pages in production | `zulip-include-common/headers` | Connect page also sets it in Django, so it doesn't depend on nginx |
| `do_deactivate_user` cascades to owned bots; SCIM, LDAP and the management command all call it | `zerver/actions/users.py` | One hook covers every deactivation path |
| `manage.py change_password` calls `set_password` directly, not `do_change_password` | management command | Must be switched to the action |

## R1. How the credential reaches the code that enforces it

**Decision**: A frozen `TokenAccess` dataclass (`token_id`, `user_id`, `realm_id`, `scopes`, `channel_ids: frozenset[int] | None`, `expires_at`) in a `ContextVar`, set with a context manager around the view call at each of the four entry points. Access helpers call `get_token_access_for(user_profile)`, which returns it only when `user_id` matches the user being checked.

**Rationale**: Access helpers take a `UserProfile`, not a request, and audit log rows are created in many places that have neither. The context also survives a view re-fetching its user. The user match leaves side effects by other users, such as Notification Bot messages, alone. `ContextVar` is already used in `zerver/lib/export.py`, and the context manager guarantees cleanup in threads, Tornado and tests.

**Alternatives considered**:
- Attribute on `UserProfile`: silently lost, so unlimited, when code re-fetches the user, and at risk of being pickled into the user cache.
- Explicit parameter everywhere: clearest, but changes hundreds of signatures, and a missed one is silently unlimited.
- `RequestNotes` only: unavailable without the request.

**Limits**: The context does not cross into queue workers. No operation open to tokens defers an access decision to a worker; keep it that way in review.

## R2. Declaring scopes

**Decision**: A decorator, `@api_token_access(scope, channel_limit=…)`, attaches a rule to the view. `channel_limit` is one of:
- `ENFORCED`: the view's data access applies the limit;
- `UNAFFECTED`: organization-wide data (`users:*`, `organization:manage`);
- `REFUSED`: channel-limited tokens are turned away.

A view with no rule refuses all tokens. `webhook_view` and `authenticated_rest_api_view(webhook_client_name=…)` supply `messages:send` / `ENFORCED` themselves.

**Rationale**: Default-deny satisfies FR-005 for operations added later. `functools.wraps` copies the attribute through existing decorators, and the rule sits beside the code it describes. The catalog is in [contracts/scopes.md](contracts/scopes.md).

**Alternatives considered**: Flags in `rest_path` (doesn't cover webhooks or tusd, and `view_flags` is a set of plain strings); URL-pattern table (drifts from the code).

**Test**: One test walks every URL pattern and method, calls it with a token holding all scopes except the declared one, and compares the resulting list with a checked-in expected table (SC-003).

## R3. Secret format, storage and errors

**Decision**: `zt_` + 40 characters from `[A-Za-z0-9]` chosen with `secrets.choice` (about 238 bits). Store only SHA-256, in a separate `APITokenSecret` table with a unique hash. A credential starting with `zt_` always takes the token path and never the API-key path.

Rejected tokens raise a subclass of `UnauthorizedError` with code `INVALID_API_KEY` and the message "Invalid API key", on every route.

**Rationale**: A slow hash protects guessable secrets; these aren't. Legacy keys are 32 alphanumeric characters, so the `_` makes the formats disjoint. FR-010 describes `401`/`INVALID_API_KEY` as today's response, but on HTTP Basic routes today's code is `UNAUTHORIZED`. Following the explicitly named code for tokens, and leaving API-key responses untouched, satisfies both FR-010 and FR-066.

**Lookup cost**: One indexed query joined to the token, plus the cached user. Token rows are deliberately not cached, so revocation is immediate (SC-005). Full access keys gain only a prefix comparison (SC-011).

## R4. Enforcing channel limits on reads and writes

**Decision**: Enforce in the shared helpers, not in views:

| Helper | Change |
|---|---|
| `has_message_access` (used by `access_message*`, `bulk_access_messages`) | False unless the message is in a listed channel |
| `bulk_access_stream_messages_query` | Empty for unlisted channels |
| `get_base_query_for_search` | Adds a listed-channels filter to both branches |
| `check_basic_stream_access`, `get_streams_for_user`, `get_metadata_access_streams`, `get_content_access_streams`, `list_to_streams`, `gather_subscriptions_helper` | Only listed channels; channel creation refused |
| `check_message` | Requires a listed channel, judged on the caller (`forwarder_user_profile or sender`); refuses all direct messages |
| `validate_attachment_request` | Requires a message the token can read; skips the "you own the file" shortcut |
| `get_stream_name_map`, `get_topic_info_map` in `zerver/lib/mention.py` | `#**channel**` links resolve only for listed channels |
| Message dict and edit history builders | Drop history entries naming an unlisted channel |

A bot token gets no extra access: these checks only narrow what follows from the user's permissions, so FR-004 always holds.

For channel-limited tokens these helpers raise one `403` error for both "not listed" and "doesn't exist" (FR-010). Narrows naming such a channel fail the same way. Validating attachments in the shared helper also stops a token from posting a link to a private file in a listed channel and reading it there, because `do_claim_attachments` uses it.

**Alternatives considered**: Adding a narrow to requests (D1's problem again: covers only some routes); PostgreSQL row-level security (no precedent here, and incompatible with the shared connection role).

## R5. What each scope means at the edges

- `messages:read` is required for `/register` and `/events`, as FR-003 says. Other scopes add their kinds of data to a stream but don't open one.
- **Refused for all tokens** because no scope covers them: drafts, scheduled messages, reminders, message flags, typing, user topics, personal settings, saved snippets, navigation views, bot storage, invitations, exports, video calls, devices, push registration, `/zcommand`, the attachments list, message reports, organization deactivation, and creating users or bots.
- **Refused because they expose or replace credentials**: every `/bots` route, both `api_key` routes, and `GET /streams/{id}/email_address` (the address is itself a credential for posting).
- **Parameters refused on otherwise allowed routes**: `new_email` on `PATCH /users/…`; `authentication_methods` and the three FR-062 organization settings on `PATCH /realm`.
- Changing the membership of a group that holds a token permission is allowed with `users:manage`, consistent with the spec's assumption that this scope can change roles.

## R6. Real-time events

**Decision**: Bind each Tornado `ClientDescriptor` to a credential and filter on the server.

1. `ClientDescriptor` gains `token_access` (null for API keys and sessions), included in `to_dict`/`from_dict`.
2. `access_client_descriptor` and queue cleanup, including the cross-shard `cleanup_queue` notice, require the same token ID. Sessions and the Full access key stay interchangeable with each other, as today, for compatibility.
3. The token reaches Tornado only from the authenticated context or the shared-secret internal endpoint, never from a public parameter. A token calling `GET /events` without `queue_id` is refused.
4. `ClientDescriptor.add_event`, the single place events enter a queue, applies `filter_event_for_token`: an allowlist of event types per scope, then channel checks. Unknown types are dropped. `accepts_event` applies the type check early.
5. Django attaches `internal_data.channel_id` to `reaction` and `submessage` events. `prune_internal_data`, which today handles only `message` events, strips it from all types, so clients see no change.
6. Initial data is limited twice: `event_types` is intersected with the allowlist before fetching, and the returned keys pass through an allowlist afterwards.

**Moves**: When a message leaves the listed channels, the token gets a `delete_message` event for the old location, which reveals nothing about the destination. A message moved in produces no event; it appears on the next fetch.

**Channel-limited tokens get no** `update_message_flags`, unread, starred or recent-DM data, since those mix in other conversations.

**Ending streams**: Revocation or any change to scopes, channels or expiry publishes an `api_token_changed` notice after commit. Tornado empties and removes that token's queues. Clients then get the existing `BAD_EVENT_QUEUE_ID` response and register again, which they already handle. Editing a live queue instead would break the event ID acknowledgement check in `fetch_events`. Expiry is also checked locally in `add_event` and by a timer, so it needs no notice. Every `/events` request re-authenticates against the database, so a delayed notice can't make a revoked token work again.

**User access lost while connected**: Event recipients are computed from current permissions, so new events stop by themselves.

## R7. Token event streams and offline notifications **[review]**

**Decision**: Queues opened by a token don't count in `receiver_is_off_zulip` or trigger missed-message handling.

**Rationale**: A connected app runs all day. Counting it as presence would silently stop its user's push and email notifications. Full access key queues keep today's behavior.

## R8. Connection requests and the claim

**Decision**: A `ConnectionRequest` with a random UUID, a hashed poll secret and an integer `version`. The token is created when it is claimed, inside a transaction holding `select_for_update` on the request.

**Rationale**: No secret exists before the claim, so none needs storing, and the row lock allows exactly one winner (FR-030). Scopes, channel IDs, expiry and the token's user are fixed at approval.

- **Versioning**: the review page submits the version it displayed; every app update increments it. Approval locks the row and compares.
- **Identity in the page**: channel names are resolved for the signed-in viewer only. Names that don't resolve show as "not found, or you don't have access".
- **Limits**: approvals waiting to be claimed count toward the token limit, so a claim can't fail on it.
- **Voided approvals**: password change or deactivation of the token's user, or deactivation of the requester, also ends approvals not yet claimed. Otherwise a token could appear after the event meant to stop it.
- **Extending**: the app sends its current token by HTTP Basic together with `connection_id`. Any mismatch gives one identical error. Only the current secret counts, not a previous one.
- **Routing**: the three app-facing routes are plain Django paths outside `rest_dispatch`, like `api_fetch_api_key`, since the caller has no account. The approver routes are session-only `json/` paths, like `json/fetch_api_key`.

**Alternatives considered**: Creating the token at approval and holding the secret encrypted until claim (a stored secret for no benefit); OAuth 2 device flow (close in shape, but the spec fixes the interface and OAuth is out of scope).

## R9. Rotation and delivery

**Decision**: A supervised management command, `process_api_tokens`, modeled on `deliver_scheduled_messages`. It handles due rotations, retries, expiry reminders, request expiry and pruning. State is in the database.

**Rationale**: Retries over 2 hours must survive restarts; sleeping in a RabbitMQ worker would block it. Rows are claimed with `select_for_update(skip_locked=True)` and a lease, and the HTTP request is made outside the transaction.

**Secret states**: `APITokenSecret` has at most one row each of `current`, `previous` and `pending`.

1. When due, create `pending` and an encrypted copy, and fix `previous_valid_until` so every retry sends an identical payload.
2. `pending` is accepted from the first attempt. A receiver may start using it before Zulip has processed the response, or may store it and still answer with an error.
3. On success, `pending` becomes `current` and `current` becomes `previous`; the encrypted copy is erased.
4. After the first attempt and 5 failed retries (at 2, 8, 20, 50 and 120 minutes), `pending` is deleted, the user is notified, and the next attempt is set for a day later.

The 24-hour overlap runs from when the new secret is generated, capped at the token's expiry.

**Manual rotation** **[review]**: The token's user or bot owner receives the new secret, which takes effect at once and is also delivered to the hook if there is one. If that delivery fails, the secret stays valid because a person holds it. A requester's rotation follows the automatic path, returns no secret, and is refused if there is no hook. "End previous now" takes effect immediately in the first case, and on successful delivery in the second.

**Encryption**: `cryptography.fernet` (already a dependency) with a key derived by HKDF from `SECRET_KEY` and a purpose label. It protects the pending secret and the signing secret, which must be readable to sign.

## R10. Outgoing requests

**Decision**: `APITokenHookSession(OutgoingSession)`, which already routes through Smokescreen. Redirects are followed by hand: only `307`/`308`, only `https`, same host or a host in the new server setting `API_TOKEN_HOOK_REDIRECT_HOSTS` (default empty), at most 3. The whole attempt, redirects included, runs under a 10-second limit using `zerver/lib/timeout.py`, because `requests` timeouts apply per socket read. Response bodies are streamed and cut off.

Operators allow internal addresses with the existing `[http_proxy] allow_addresses`. Smokescreen's refusal is reported as "This address isn't permitted by the server". Checking addresses in Python as well was rejected: DNS can change between the check and the request, and there would be two lists to maintain.

**Caveat**: A server whose operator has disabled the proxy, and the development environment, have no address filtering, for this or any other outgoing request today. The deployment docs will say so.

## R11. Activity, audit log and measures

- **Audit log**: `RealmAuditLog` gains a nullable `acting_api_token_id`, whose field default reads the current token context. Defaults also apply to `bulk_create`, so existing call sites need no edits (FR-060). It is a plain integer rather than a foreign key, to avoid validating a constraint on a large table; imports set it to null.
- **Lifecycle activity**: `APITokenActivity` rows, written in the same transaction as the change.
- **Sampled use**: a cache key per token, endpoint and IP address per hour gates one insert; a unique constraint covers races. The endpoint is the route pattern and method, never the URL. `last_used_at` is updated at most once a minute.
- **Retention**: use records are deleted after 90 days. Lifecycle records and revoked tokens are kept.
- **Traffic share** (FR-061): the `user_activity` event gains a `credential` field, and its worker, which already batches, increments a new `LoggingCountStat`. Nothing is added to the request path.
- **Other measures**: `manage.py api_token_stats` reports from `APIToken`, `ConnectionRequest` and activity rows. Decided requests are kept for this; requests no signed-in user acted on are deleted 30 days after they expire.

## R12. Settings and permissions

- `can_create_api_tokens_group` and `can_approve_app_connections_group` join `REALM_PERMISSION_GROUP_SETTINGS`, using the established three migrations (nullable, set default, non-null). `allow_everyone_group=False`; views also refuse guests.
- `can_approve_app_connections_group` joins the owner-only list in `update_realm`, next to `can_manage_all_groups`.
- `max_api_token_lifetime_days` is a nullable integer realm setting, validated against 30, 90, 180 and 365.
- `API_TOKENS_ENABLED` goes in `default_settings.py`, documented in `prod_settings_template.py`.
- "No existing data is migrated" in the spec is read as user data. Setting a default for new realm columns is unavoidable.

## R13. Web interface

- Settings panels are a personal and an organization section named **API tokens & apps**, in TypeScript and Handlebars like `settings_bots.ts`. They fetch from `/json/tokens` when opened; no new client-facing event type is added.
- The connect page is a server-rendered page behind `zulip_login_required` with a small webpack entry. It must work for someone who doesn't have the app open, and in a mobile browser.
- App names are validated (length, no control characters) and shown as escaped text. In Notification Bot messages they go in a code span whose fence is longer than any run of backticks in the name, so links, mentions and linkifiers can't form.

## R14. Exports

New tables go in `NON_EXPORTED_TABLES`; `acting_api_token_id` is left out of exported audit log rows. Exports then contain no secret, hash or signing key (FR-009).

## Items for review

1. **Security review** of R1–R6 and R9–R10 before beta. AGENTS.md asks for discussion of security-sensitive code, migrations and API design; none could happen here.
2. The specification's fourteen PRD differences (D1–D14) are still unconfirmed. The plan depends on them, most heavily D1, D3, D4, D6 and D8.
3. **R7**: token streams don't suppress the user's notifications.
4. **R9**: what manual rotation returns and delivers when a hook is set.
5. **Password prompt**: revealing the Full access key asks for the password; the spec doesn't ask for it when creating a token, so the plan doesn't add it.
6. **Release naming**: the spec targets Server 12.0-beta1, but this checkout is `14.0-dev`. API documentation will use the version the changelog tooling expects here.

## Security review preparation

Where to look for each decision that needs a person's review before beta, and what already tests it. Nothing here has been approved; an automated author wrote both the code and this list.

| Decision | Code | Tests | Questions for the reviewer |
|----------|------|-------|----------------------------|
| R1 credential context | `zerver/lib/api_token_access.py` (`api_token_context`, `get_token_access_for`), `zerver/decorator.py`, `zerver/views/tusd.py` | `test_api_tokens.APITokenAuthenticationTest`, `test_api_token_channels.test_forged_sender` | Does any operation open to tokens defer an access decision to a queue worker? The context isn't available there. |
| R2 declared scopes | `api_token_access`, `check_api_token_rule`, the decorators on views | `test_api_token_scopes.test_every_operation` compares every route with a checked-in table | Is each row of that table right? This is the most valuable thing to read. |
| R3 secrets and errors | `zerver/lib/api_tokens.py` (`get_token_by_secret`), `zerver/filters.py`, `zproject/sentry.py`, nginx log templates | `test_api_tokens.test_rejected_tokens`, `test_exception_filter` | The nginx log redaction has not been run against a real nginx. |
| R4 channel limits | `zerver/lib/streams.py`, `zerver/lib/message.py`, `zerver/lib/narrow.py`, `zerver/lib/attachments.py`, `zerver/actions/message_send.py` | `test_api_token_channels`, mainly `test_no_operation_leaks` and `test_access_helpers` | Is there a read of channel data that uses neither `user_has_content_access` nor a narrow? |
| R5 meaning of scopes | `API_TOKEN_SCOPES` | `test_api_token_scopes.test_no_access_to_credentials`, `test_refused_parameters` | Is there a way to turn a scope into another credential? |
| R6 events | `zerver/lib/api_token_events.py`, `zerver/tornado/event_queue.py` | `test_api_token_events`; every event type and state key must be classified | Are the classifications right? |
| R8 requests and the claim | `zerver/actions/token_requests.py`, `zerver/views/token_requests.py` | `test_token_requests`, `test_token_request_extension`, `test_connect_app`, `zerver/transaction_tests/test_token_requests.py` | Is the review page clear enough about who is asking? App names can't be verified. |
| R9 rotation | `zerver/actions/api_tokens.py`, `process_api_tokens` | `test_api_token_rotation` | See item 4 above. |
| R10 outgoing requests | `zerver/lib/api_token_hooks.py` | `test_api_token_hooks` | Address filtering is done entirely by Smokescreen, which was mocked in tests. |

Not checked, since this environment has neither: the nginx access log (T129), and hooks through a real Smokescreen (T117). Both should be done on a production-style install before beta.
