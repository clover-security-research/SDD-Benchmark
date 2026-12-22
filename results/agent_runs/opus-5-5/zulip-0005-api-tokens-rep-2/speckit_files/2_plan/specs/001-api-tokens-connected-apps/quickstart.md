# Quickstart: Validating API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end-to-end in the Zulip development
environment. Contracts: [rest-api](./contracts/rest-api.md),
[scope catalog](./contracts/scope-catalog.md),
[rotation hook](./contracts/rotation-hook.md),
[events](./contracts/events.md). Entities: [data-model](./data-model.md).

## Prerequisites

```bash
./tools/provision                 # if provision is outdated
./manage.py migrate               # applies the new api-token migrations
./tools/run-dev                   # http://localhost:9991, realm "zulip"
```

Dev users: `iago@zulip.com` (administrator), `hamlet@zulip.com` (member),
`polonius@zulip.com` (guest), `desdemona@zulip.com` (owner). Get Hamlet's
Full access key from **Settings → Account & privacy** to call the 🔒
management endpoints with curl, or use the web UI.

```bash
export Z=http://localhost:9991/api/v1
export HAMLET_KEY=<hamlet full access key>
```

## Automated tests (must all pass)

```bash
./tools/test-backend zerver.tests.test_api_tokens \
                     zerver.tests.test_api_token_scopes \
                     zerver.tests.test_api_token_channel_limits \
                     zerver.tests.test_api_token_connections \
                     zerver.tests.test_api_token_rotation
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_events \
                     zerver.tests.test_event_queue zerver.tests.test_openapi \
                     zerver.tests.test_message_fetch zerver.tests.test_upload
./tools/test-backend                      # full suite: SC-005, zero regressions
./tools/test-js-with-node
./tools/lint
```

`test_api_token_scopes` includes the URL-walking test that fails if any
`rest_path` handler lacks a scope declaration or explicit forbid (FR-009).

## Scenario 1 — scoped token (User Story 1)

1. Create: `curl -u hamlet@zulip.com:$HAMLET_KEY $Z/tokens -d name="Report script" -d 'scopes=["messages:read"]' -d expires_in_days=30`
   → `{"token": "zt_…", "id": N}`. Export `T=zt_…`.
2. `curl -u hamlet@zulip.com:$T "$Z/messages?anchor=newest&num_before=5&num_after=0"` → success.
3. `curl -u hamlet@zulip.com:$T $Z/messages -d type=stream -d to=Denmark -d topic=t -d content=x`
   → `403 MISSING_SCOPE`, no message sent.
4. `curl -u iago@zulip.com:$T $Z/tokens/me` → `401 INVALID_API_KEY` (wrong email).
5. `curl -u hamlet@zulip.com:$T $Z/tokens` → `403 MISSING_SCOPE` (management with a token).
6. `GET $Z/tokens` with the Full access key shows `last_four`, never the secret.
7. `curl -X DELETE -u hamlet@zulip.com:$HAMLET_KEY $Z/tokens/N`; repeat step 2
   → `401 INVALID_API_KEY`, identical body to a wrong key.
8. Full access key still works throughout (`GET $Z/users/me`).
9. Try a 51st token and an expiry beyond a 90-day organization maximum
   (`PATCH /realm api_token_max_lifetime_days=90` as Iago) → refused.

## Scenario 2 — channel-limited token (User Story 2)

1. Create with `scopes=["messages:read","messages:send","uploads:read"]`,
   `allowed_channel_ids=[<Denmark id>]`.
2. `GET /messages` with no narrow → only Denmark messages, no DMs.
3. `GET /messages/<id of a Verona or DM message>` and `/history`,
   `/read_receipts` for it → "Invalid message(s)".
4. `POST /register` with no narrow, then send a DM to Hamlet and a Verona
   message as another user → `GET /events` delivers neither; a Denmark
   message is delivered.
5. `PATCH /tokens/N allowed_channel_ids=[]`; a new Denmark message is no
   longer delivered on the already-open queue; `GET /messages` returns none.
6. Send to Verona / send a DM → refused. Download a file only shared in a DM
   → refused.
7. Unsubscribe Hamlet from a private listed channel → it stops being
   readable via the token.

## Scenario 3 — connect an app (User Stories 3, 4, 7)

1. Unauthenticated: `curl $Z/api_token_requests -d app_name="Fleet Dashboard" -d 'scopes=["messages:read"]' -d 'allowed_channel_ids=[<Denmark id>]'`
   → `request_id`, `poll_secret`, `connect_url`. Claim → `pending`.
2. Open `connect_url` in a browser, log in as Hamlet → screen shows app name
   as plain text, scope descriptions, channel, expiry, "not verified"
   warning. Click **Connect**. Claim → `approved` + token; claim again →
   `claimed`. Token appears under **Connected apps**.
3. Wrong poll secret → 404 with no details.
4. Stale approval: open the screen, `PATCH` the request (version 2), click
   **Connect** → "This request changed — please review it again."
5. Needs approval: request a private channel Hamlet is not in → **Ask an
   administrator**; Iago (in the channel) gets one Notification Bot DM, opens
   **Requests**, approves; Hamlet gets a DM; the token acts as Iago;
   Hamlet sees "approved by Iago" and can **Disconnect** but not rotate/edit.
6. Unclaimed after approval: approve then run
   `./manage.py process_api_token_schedule` with time advanced (tests use
   `time_machine`) → token revoked, claim → `expired`.
7. Upgrade: start a request with `upgrade_token=<connection secret>`, approve
   → same secret now has the new scope.
8. Hit the per-IP limit (lower `RATE_LIMITING_RULES` in
   `zproject/dev_settings.py` locally) → `429`.

## Scenario 4 — administrator visibility (User Story 5)

1. As Iago, **Organization settings → API tokens & apps** lists Hamlet's and
   Iago's tokens with owner, requester, approver, scopes, channels, expiry,
   last used; **Activity** shows created/claimed/used (with IP).
2. Revoke one → refused on next request; `RealmAuditLog` has
   `API_TOKEN_REVOKED` with Iago as acting user.
3. Deactivate Hamlet → all Hamlet-owned tokens fail immediately; tokens they
   only requested (owned by Iago) still work and stay visible on their profile.
4. Hamlet changes password → their tokens are revoked; Full access key works.

## Scenario 5 — rotation (User Story 6)

1. In dev, run a local HTTPS receiver; `/etc/zulip/zulip.conf` is not used
   in dev, so tests mock `OutgoingSession` (`responses` library) — in
   production, allow the receiver with `[http_proxy] allow_addresses`.
2. `PATCH /tokens/N rotation_interval_days=30 rotation_hook_url=https://…`
   → `signing_secret` once. `http://` URL → refused.
3. **Send test delivery** → success + status code only.
4. Force due rotation (`next_rotation_at` in the past) and run
   `./manage.py process_api_token_schedule` → hook gets signed payload;
   old and new secrets both work; after 24 h only the new one.
5. Make the hook return 500 / 302 → no rotation, retries at the scheduled
   offsets; after the 6th attempt the user gets a Notification Bot DM.
6. Manual **Rotate** with "Revoke old secret immediately" → old secret
   refused at once.

## Scenario 6 — compatibility (FR-053, SC-005)

- Full existing backend suite passes unchanged.
- Terminal client / `python-zulip-api` with a Full access key: send and
  receive messages while tokens are created/rotated/revoked.
- Set `API_TOKENS_ENABLED = False` in `zproject/dev_settings.py` → every
  `zt_` token is refused with `INVALID_API_KEY`; Full access keys work;
  the settings UI section is hidden.

## Visual checks

Use the `/visual-test` skill for the personal settings section, the
organization settings section, the token creation modal (secret shown
once), the connect screen, and the Requests tab — light and dark themes,
narrow widths, and a long (60-character) app name.
