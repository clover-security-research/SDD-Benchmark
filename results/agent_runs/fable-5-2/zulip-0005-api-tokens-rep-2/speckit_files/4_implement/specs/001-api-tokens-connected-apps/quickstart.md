# Quickstart: Validating API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end once it is implemented. Endpoint
shapes are in [contracts/rest-api.md](./contracts/rest-api.md); the
scope-to-endpoint assignment is in
[contracts/scope-catalog.md](./contracts/scope-catalog.md); the hook payload
is in [contracts/rotation-hook.md](./contracts/rotation-hook.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`).
- Migrations applied: `./manage.py migrate`.
- Development server: `./tools/run-dev` (organization at
  `http://zulip.zulipdev.com:9991`, users Iago (administrator), Hamlet
  (member), Polonius (guest), and the standard channels).
- `curl` and `jq`.

## Automated checks

Run these first; they are the definition of done.

```bash
./tools/lint
./tools/test-backend zerver.tests.test_api_tokens \
    zerver.tests.test_api_token_scopes \
    zerver.tests.test_api_token_channel_limits \
    zerver.tests.test_app_connections \
    zerver.tests.test_api_token_rotation \
    zerver.tests.test_decorators zerver.tests.test_event_queue \
    zerver.tests.test_events zerver.tests.test_openapi \
    zerver.tests.test_audit_log zerver.tests.test_outgoing_http
./tools/test-migrations
./tools/test-js-with-node
./tools/test-js-with-puppeteer api-tokens
./tools/test-api
```

Expected: all pass, including

- the route-walking test: every REST route either declares a token scope or
  is in the reviewed never-available list;
- the leak matrix: for every channel-limit-aware route, a channel-limited
  token gets nothing from an unlisted channel or a direct message (SC-003);
- existing API-key tests unchanged and passing (SC-007).

## Scenario 1: scoped, expiring personal token (US1)

1. Sign in as Hamlet. Open **Settings → Personal → API tokens & apps →
   New token**. Name it `quickstart`, choose **Read messages**, 7 days.
2. Expect the secret shown once with **Copy** and **Download zuliprc**; after
   closing, the list shows name, scopes, expiry, last use and last four
   characters only.
3. With the secret in `$T`:

   ```bash
   BASE=http://zulip.zulipdev.com:9991/api/v1
   curl -su hamlet@zulip.com:$T "$BASE/messages?anchor=newest&num_before=1&num_after=0" | jq .result
   curl -su hamlet@zulip.com:$T "$BASE/messages" -d type=stream -d to=Verona -d topic=t -d content=hi | jq '.code'
   curl -su hamlet@zulip.com:$T "$BASE/users/me/api_key/regenerate" -X POST | jq '.code'
   curl -su hamlet@zulip.com:$T "$BASE/api_tokens" | jq '.code'
   curl -su hamlet@zulip.com:$T "$BASE/api_tokens/me" | jq '{name, scopes, allowed_channel_ids}'
   ```

   Expect: `"success"`; `"API_TOKEN_SCOPE_REQUIRED"` three times; then the
   token's own description.
4. Hamlet's Full access key still works on all of the above.
5. Revoke the token in the panel; repeat the first call and compare with a
   call using a made-up 32-character key: identical status and body.

## Scenario 2: channel-limited token (US2)

1. As Hamlet create a token with **Read messages** and **Send messages**
   limited to `#Verona`.
2. Expect, using that token:
   - `GET messages` with no narrow, with `channel:Denmark`, with `dm:…`, and
     with `search:` terms returns only `#Verona` messages;
   - `GET messages/{id}` for a `#Denmark` message and for a direct message
     returns exactly the body returned for id `999999999`;
   - sending to `#Verona` succeeds; to `#Denmark` or to a user fails with
     `API_TOKEN_CHANNEL_NOT_ALLOWED`;
   - `POST register` then `GET events` with no narrow: have Iago post in
     `#Denmark`, in `#Verona` and in a direct message to Hamlet; only the
     `#Verona` message arrives. The register response has no unread counts
     or recent direct-message conversations;
   - a webhook URL built with this token posts to `#Verona` and is refused
     for `#Denmark`.
3. Remove `#Verona` from the token while the event queue is open. Post in
   `#Verona`. Expect nothing delivered and `GET messages` to return no
   messages, within 5 seconds (SC-004).

## Scenario 3: connect an app (US3)

```bash
R=$(curl -s "$BASE/app_connections/requests" -d app_name='Quickstart app' \
      --data-urlencode 'scopes=["messages:read"]' --data-urlencode 'channel_ids=[<Verona id>]')
ID=$(jq -r .request_id <<<"$R"); PS=$(jq -r .poll_secret <<<"$R"); jq -r .connect_url <<<"$R"
curl -s "$BASE/app_connections/requests/$ID/poll" -d poll_secret=$PS | jq .status   # "pending"
```

1. Open the connect URL signed out: expect the sign-in page, then the
   connection screen with the app name marked as unverified.
2. Click **Connect** as Hamlet. Poll again: expect `"approved"` with a
   `secret`; poll once more: `"claimed"` and no secret.
3. Poll with a wrong secret and with a made-up id: identical responses.
4. Update the request after opening the screen (`PATCH` with a new scope),
   then click **Connect** on the stale screen: expect no token and the new
   version displayed.

## Scenario 4: ask an administrator (US4)

1. Start a request for `messages:read` on a private channel Hamlet is not in
   but Iago is.
2. As Hamlet: the channel is marked **Needs approval**, only **Ask an
   administrator** is offered, and
   `POST /json/app_connections/requests/$ID/connect` is refused.
3. Iago receives a Notification Bot direct message; in **Organization
   settings → API tokens & apps → Requests** the screen states that the app
   will act as Iago. Approve.
4. The app's poll returns a token whose `email` is Iago's. Both Hamlet's and
   Iago's **Connected apps** lists show it, "approved by Iago".
5. As Hamlet, try to rotate it, add a channel, extend expiry and change the
   hook through `PATCH`/`rotate`: all refused; rename and disconnect work.
6. Repeat with a request that has `messages:read` and no channel list:
   **Ask an administrator** is refused with the "must name the channels"
   explanation.
7. Try `approve` with Iago's Full access key over `/api/v1`: no such route.

## Scenario 5: administrator oversight (US5)

1. As Iago open **Organization settings → API tokens & apps**: all tokens
   from the scenarios above are listed, with no secrets.
2. Revoke Hamlet's token while its event queue is open: next request fails
   as invalid, queue stops, Hamlet gets a Notification Bot message.
3. Set the maximum lifetime to 30 days: the confirmation reports how many
   tokens were shortened; no token now expires later than 30 days out.
4. Deactivate a user who has tokens: their tokens fail immediately and
   appear on their profile for Iago. Reactivate: tokens stay revoked.
5. Change Hamlet's password: his remaining tokens fail.
6. Check the audit record:

   ```bash
   ./manage.py shell -c "from zerver.models import RealmAuditLog; \
     print(list(RealmAuditLog.objects.filter(event_type__in=[<API_TOKEN_* values>]).values('event_type','acting_user__full_name','extra_data')))"
   ```

   Expect created, approved, access-changed and revoked rows with reasons,
   and no secret or hash anywhere in `extra_data`. An organization setting
   changed with a token shows `api_token_id` in its row.

## Scenario 6: rotation (US6)

1. Run a local HTTPS receiver that records requests (any echo server behind
   a certificate the development server trusts) and, in the development
   environment only, list its address under `[http_proxy] allow_addresses`.
2. On a token, enable rotation every 1 day with the hook URL; note the
   signing secret shown once. **Send test delivery**: the receiver gets a
   signed sample with no real secret; the panel shows the status code and a
   plain-text excerpt.
3. Force a rotation:
   `./manage.py process_api_token_schedule --force-rotate <token id>`.
   Expect the receiver to get a signed payload; both old and new secrets
   work; after moving the overlap deadline into the past, only the new one.
4. Verify the signature per
   [contracts/rotation-hook.md](./contracts/rotation-hook.md).
5. Destination checks. Set the hook to each of the following and use
   **Send test delivery**; expect "destination not allowed" and no request
   made: `http://…` (refused when saving), `https://127.0.0.1/`,
   `https://169.254.169.254/`, `https://10.0.0.1/` (not allow-listed),
   `https://zulip.zulipdev.com/`, and a public URL that redirects to any of
   these.
6. Stop the receiver and force a rotation: activity shows failed attempts;
   the old secret keeps working; after the retries a Notification Bot
   message arrives. Manual **Rotate** still yields a working secret.

## Scenario 7: upgrade (US7)

1. With the connection token from scenario 3, start an upgrade request
   (basic auth with that token) adding `messages:send`.
2. The screen shows what would be added. Approve as the connection's
   token's user.
3. The same secret can now send to the listed channel; activity and the
   audit record show the change.
4. A request naming the connection without its secret, or approved by a
   different approver, is refused.

## Scenario 8: feature switch and compatibility

1. Set `API_TOKENS_ENABLED = False` in the development settings and restart:
   the panels are absent, token requests fail as invalid, Full access keys
   work. Set it back: unexpired, unrevoked tokens work again.
2. Run an existing integration, `zulip-send` from `python-zulip-api`, and the
   mobile login flow with the Full access key: unchanged.

## Visual checks

For each new screen (personal panel, new-token modal, secret reveal, connect
screen, Requests tab, organization list, Activity view, profile tab) follow
`.claude/rules/ui-testing.md`: light and dark themes, narrow widths, long
names (60 characters, with Markdown and HTML characters, shown literally),
and a translated language.
