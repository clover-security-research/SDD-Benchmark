# Quickstart: Validating API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to check that the feature works once it is implemented. Endpoint details are in
[contracts/](./contracts/); model details are in [data-model.md](./data-model.md). The test module
names below are the planned ones.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`), with migrations applied.
- `./tools/run-dev` running; the development realm is at `http://zulip.zulipdev.com:9991` (older
  setups: `http://localhost:9991`). Sign in as Iago (administrator), Hamlet (member) and Polonius
  (guest) from the development login page.
- For the rotation scenario: something that accepts `https` POSTs and shows them. The development
  environment has no outgoing proxy and is the one place hook deliveries are sent directly
  (research R10), so a local receiver with a self-signed certificate will not validate; use a
  public request-inspection endpoint, or run the automated tests, which mock the delivery.

In the commands below, `$SITE` is the realm URL, `$EMAIL` the token's user's email and `$TOKEN` a
`zt_…` secret.

## Automated checks

Run in the background; each takes minutes.

```bash
./tools/test-backend zerver.tests.test_api_tokens            # models, lifecycle, limits, policy
./tools/test-backend zerver.tests.test_api_token_auth        # every entry point, scopes, errors
./tools/test-backend zerver.tests.test_api_token_channels    # channel limits across the API
./tools/test-backend zerver.tests.test_api_token_connections # connection requests and approval
./tools/test-backend zerver.tests.test_api_token_rotation    # rotation, hooks, retries
./tools/test-backend zerver.tests.test_event_system zerver.tests.test_events
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_openapi zerver.tests.test_urls
./tools/test-js-with-node
./tools/lint
```

Expected: all pass. Three of them are the feature's safety nets:

- the scope-map test in `test_api_token_auth` fails if any route's token access differs from the
  checked-in table ([contracts/scope-map.md](./contracts/scope-map.md));
- the sweep in `test_api_token_channels` calls every route flagged for channel-limited tokens and
  asserts nothing outside the list is returned or changed;
- the secret-leak assertions fail if a `zt_` value appears in logs, emails or Notification Bot
  messages.

## Scenario 1 — Scoped token (User Story 1)

1. As Hamlet: **Settings → Personal → API tokens & apps → New token**. Name it, tick
   `messages:read`, choose 7 days, create.
   - Expected: the secret is shown once with **Copy** and **Download zuliprc**; after closing, only
     its last four characters appear anywhere.
2. Read messages:

   ```bash
   curl -sS -u "$EMAIL:$TOKEN" -G "$SITE/api/v1/messages" \
     --data-urlencode 'anchor=newest' --data-urlencode 'num_before=3' --data-urlencode 'num_after=0'
   ```

   - Expected: `"result": "success"`.
3. Try to send, and to read a bot's key:

   ```bash
   curl -sS -u "$EMAIL:$TOKEN" "$SITE/api/v1/messages" \
     --data-urlencode 'type=stream' --data-urlencode 'to=Verona' \
     --data-urlencode 'topic=test' --data-urlencode 'content=hi'
   curl -sS -u "$EMAIL:$TOKEN" "$SITE/api/v1/bots"
   ```

   - Expected: HTTP 403 with code `API_TOKEN_INSUFFICIENT_ACCESS` both times; no message is sent.
4. `curl -sS -u "$EMAIL:$TOKEN" "$SITE/api/v1/api_tokens/self"` returns the token's own
   description.
5. Revoke the token in the panel and repeat step 2.
   - Expected: HTTP 401 with the same body a wrong API key gets. Hamlet's Full access key still
     works.
6. As Polonius (guest), open the panel. Expected: no **New token** button.

## Scenario 2 — Channel limit (User Story 2)

1. As Hamlet, create a token with `messages:read`, `messages:send` and `uploads:read`, limited to
   `Verona` and `Denmark`.
2. Fetch messages with no narrow. Expected: only messages from those two channels; no direct
   messages.
3. Fetch a known message id from another channel, and its `/history`. Expected: "Invalid
   message(s)", exactly as for a nonexistent id.
4. Send to `Scotland`, and send a direct message. Expected: both refused.
5. Register a queue without any narrow, then, as another user, post in `Verona`, post in
   `Scotland` and send Hamlet a direct message:

   ```bash
   curl -sS -u "$EMAIL:$TOKEN" "$SITE/api/v1/register"
   curl -sS -u "$EMAIL:$TOKEN" -G "$SITE/api/v1/events" \
     --data-urlencode "queue_id=$QUEUE_ID" --data-urlencode 'last_event_id=-1'
   ```

   - Expected: the registration response has no user directory, no bots, no unread summary; the
     queue delivers only the `Verona` message.
6. Read that queue with Hamlet's Full access key. Expected: `BAD_EVENT_QUEUE_ID`.
7. Remove `Denmark` from the token while a `GET /events` request is waiting. Expected: the waiting
   request ends, the queue is gone, and `Denmark` messages are unreachable on the next request.
8. Request an uploaded file that was shared only in a direct message. Expected: refused.

## Scenario 3 — Connect an app (User Story 3)

1. Start a request as the app (no credentials):

   ```bash
   curl -sS "$SITE/api/v1/api_tokens/connection_requests" \
     --data-urlencode 'app_name=Demo app' --data-urlencode 'scopes=["messages:read"]' \
     --data-urlencode 'channel_ids=[<id of Verona>]'
   ```

   - Expected: `request_id`, `poll_secret`, `connect_url`.
2. Claim. Expected: `{"status": "pending"}`.
3. Open `connect_url` as Hamlet. Expected: the app name marked as unverified, the scope in plain
   words, the channel, the expiry, and a **Connect** button. The response has
   `X-Frame-Options: DENY`.
4. Update the request as the app (add `messages:send`), then click **Connect** on the page that
   is still open. Expected: nothing is approved; the page shows the updated request.
5. Click **Connect** on the updated page, then claim twice.
   - Expected: first claim returns `approved` with a working secret; second returns `claimed`.
   - The connection is listed under **Connected apps**, and Hamlet gets a receipt email (visible
     at `/emails` in development) containing no secret.
6. Claim with a wrong `poll_secret`. Expected: "Invalid connection request", the same as for an
   unknown id.

## Scenario 4 — Ask an administrator (User Story 4)

1. Start a request naming a private channel Hamlet is not in but Iago is.
2. Open it as Hamlet. Expected: "1 channel you can't access" with no name, marked **Needs
   approval**, and the button reads **Ask an administrator**. Click it.
3. As Iago. Expected: a Notification Bot direct message with a link, and the request in
   **Organization settings → API tokens & apps → Requests**, showing the requester, the statement
   that the app will act as Iago, and the full channel list.
4. Approve. Claim as the app.
   - Expected: `email` in the claim response is Iago's; the token reads the private channel and
     cannot read any direct message; Hamlet gets a Notification Bot message; both see the
     connection, "approved by Iago".
5. As Hamlet, edit the connection: adding a channel or extending the expiry is refused; renaming,
   removing a channel and disconnecting work.
6. Repeat steps 1–3 with a scope of `organization:manage` and an approving group that contains a
   non-administrator. Expected: that approver cannot approve, and the missing scope is shown.

## Scenario 5 — Administrator visibility and lifecycle (User Story 5)

1. As Iago, open **Organization settings → API tokens & apps**. Expected: every token with owner,
   requester, approver, scopes, channels, expiry and last use; no secret.
2. Open a token's **Activity**. Expected: creation, approval and sampled operations with source
   addresses.
3. As Iago, try to rotate Hamlet's token through the API. Expected: refused. Revoke it instead:
   allowed, and its next request fails.
4. Deactivate Hamlet. Expected: Hamlet's tokens and the connection Hamlet requested in Scenario 4
   stop working at once; Iago is notified about the connection; Hamlet's profile lists the revoked
   tokens for administrators.
5. With a `users:manage` token of an administrator, deactivate a test user, then inspect the audit
   record:

   ```bash
   ./manage.py shell -c "from zerver.models import RealmAuditLog; print(RealmAuditLog.objects.order_by('-id').values('event_type', 'acting_user_id', 'acting_api_token_id')[:3])"
   ```

   - Expected: the deactivation row has `acting_api_token_id` set.

## Scenario 6 — Rotation (User Story 6)

1. On a token, turn on **Rotate automatically every 1 day** with a hook URL. Expected: a signing
   secret is shown once.
2. Save `http://example.com/hook`. Expected: refused (not `https`).
3. **Send test delivery**. Expected: the receiver gets the sample payload with the placeholder
   secret and a valid `X-Zulip-Signature`; the panel shows the status code and a short excerpt.
4. Rotate manually. Expected: a new secret shown once; old and new both work; the token's expiry is
   unchanged.
5. Automatic rotation, retries, the 24-hour cut-off, redirect handling and refusal of internal
   destinations are verified by `zerver.tests.test_api_token_rotation`, which controls time and the
   outgoing session. To run a due rotation by hand: `./manage.py deliver_api_token_rotations`.

## Scenario 7 — Expanding a connection (User Story 7)

1. With the secret from Scenario 3, `POST $SITE/api/v1/api_tokens/self/expansion_requests` with
   `scopes=["channels:read"]`.
2. Open the returned `connect_url` as Hamlet. Expected: existing access and "adds: channels:read"
   shown separately. Approve.
3. Claim. Expected: `approved` with **no secret**; the original secret now passes
   `GET /api/v1/streams`.
4. Open the same link as another member. Expected: cannot approve.

## Scenario 8 — Policy (User Story 8)

1. As Iago, set **Maximum token lifetime** to 30 days. Expected: existing tokens' expiries are at
   most 30 days away; creating a 90-day token is refused.
2. Restrict **Who can create API tokens** to a group without Hamlet. Expected: Hamlet cannot create
   tokens, connect apps or ask an administrator.
3. With an `organization:manage` token of an administrator, `PATCH /api/v1/realm` with
   `api_token_max_lifetime_days`. Expected: refused; changing the organization's name with the same
   token works.
4. Set `API_TOKENS_ENABLED = False` in `zproject/dev_settings.py` and restart. Expected: tokens fail
   like invalid keys, the panels are hidden, connection requests cannot be started, and Full
   access keys still work. Set it back: the tokens work again.

## Regression check (SC-011)

- `./tools/test-backend zerver.tests.test_decorators zerver.tests.test_auth_backends zerver.tests.test_webhooks_common zerver.tests.test_upload zerver.tests.test_tusd`
  pass without changes to existing assertions.
- A request with an existing 32-character API key behaves exactly as before on every entry point.
