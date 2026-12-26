# Quickstart: validating API Tokens & Connected Apps

A run guide for proving the feature works end to end. Details of
requests and responses are in [contracts/](./contracts/); fields are in
[data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`).
- Migrations applied (`./manage.py migrate`), development server
  running (`./tools/run-dev`), background jobs running
  (`./manage.py process_api_token_jobs` — started by `run-dev` once
  implemented).
- Development users: `iago@zulip.com` (administrator),
  `hamlet@zulip.com` (member), `polonius@zulip.com` (guest), on
  `http://zulip.zulipdev.com:9991` (called `$SITE` below).
- `curl` and `jq`. `$TOKEN` is a secret copied from the "shown once"
  dialog.

## Automated checks

Run these first; they are the acceptance gates.

```bash
./tools/test-backend zerver.tests.test_api_tokens            # tokens, scopes, lifecycle
./tools/test-backend zerver.tests.test_api_token_scopes      # SC-002: every route assigned or refused
./tools/test-backend zerver.tests.test_api_token_channels    # SC-003: channel-limit matrix
./tools/test-backend zerver.tests.test_app_connections       # connection requests
./tools/test-backend zerver.tests.test_rotation_hooks        # SC-011: destinations, redirects, retries
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_event_queue zerver.tests.test_events
./tools/test-backend zerver.tests.test_openapi               # documented endpoints match
./tools/test-js-with-node
./tools/lint
```

Expected: all pass. `test_decorators` and the existing API key tests
pass **without modification** (SC-009).

## Scenario 1 — scoped personal token (User Story 1)

1. Sign in as Hamlet → Personal settings → **API tokens & apps** →
   create a token named "read only" with `messages:read`, 30 days.
2. Expected: the secret is shown once with **Copy** and **Download**;
   after closing, only the last four characters are visible.

```bash
curl -sS -u hamlet@zulip.com:$TOKEN "$SITE/api/v1/messages?anchor=newest&num_before=1&num_after=0" | jq .result
# "success"
curl -sS -u hamlet@zulip.com:$TOKEN -X POST "$SITE/api/v1/messages" \
  -d type=stream -d to=Verona -d topic=t -d content=hi | jq '.code'
# "API_TOKEN_SCOPE_REQUIRED"
curl -sS -u iago@zulip.com:$TOKEN "$SITE/api/v1/messages?anchor=newest&num_before=1&num_after=0" | jq '.msg'
# "Invalid API key"  (same as any wrong key)
curl -sS -u hamlet@zulip.com:$TOKEN "$SITE/api/v1/api_tokens" | jq '.code'
# "API_TOKEN_OPERATION_NOT_ALLOWED"
```

3. Revoke the token in settings; repeat the first call.
   Expected: the wrong-key response. Hamlet's Full access key still
   works.

## Scenario 2 — channel limit (User Story 2)

1. As Hamlet create a token with `messages:read` and `messages:send`,
   limited to `Verona`. Send yourself a direct message and post in
   `Denmark` from the web app.

```bash
curl -sS -u hamlet@zulip.com:$TOKEN "$SITE/api/v1/messages?anchor=newest&num_before=50&num_after=0" \
  | jq '[.messages[] | .display_recipient] | unique'
# ["Verona"]
curl -sS -u hamlet@zulip.com:$TOKEN "$SITE/api/v1/messages/<id of the Denmark message>" | jq '.msg'
# "Invalid message(s)"
curl -sS -u hamlet@zulip.com:$TOKEN -X POST "$SITE/api/v1/messages" \
  -d type=stream -d to=Denmark -d topic=t -d content=hi | jq '.result'
# "error"
curl -sS -X POST "$SITE/api/v1/external/helloworld?api_key=$TOKEN&stream=Denmark" \
  -H 'Content-Type: application/json' -d '{"featured_title":"x","featured_url":"https://example.com"}' | jq '.result'
# "error"   (and "success" with stream=Verona)
```

2. Live events: register a queue with **no** narrow and poll it while
   posting in `Verona`, in `Denmark` and in a direct message.

```bash
Q=$(curl -sS -u hamlet@zulip.com:$TOKEN -X POST "$SITE/api/v1/register" | jq -r .queue_id)
curl -sS -u hamlet@zulip.com:$TOKEN "$SITE/api/v1/events?queue_id=$Q&last_event_id=-1"
```

   Expected: only the `Verona` message arrives. The register response
   has no `realm_users`, no `realm_bots` and no unread direct-message
   data.
3. With a poll open, remove `Verona` from the token in settings, then
   post in `Verona`. Expected: nothing is delivered.
4. Poll the same queue with Hamlet's Full access key.
   Expected: `BAD_EVENT_QUEUE_ID`.

## Scenario 3 — connect an app (User Stories 3 and 7)

```bash
R=$(curl -sS -X POST "$SITE/api/v1/app_connections/requests" \
  -d app_name='Report Tool' --data-urlencode 'scopes=["messages:read"]' --data-urlencode 'channels=["Verona"]')
ID=$(echo "$R" | jq -r .request_id); SECRET=$(echo "$R" | jq -r .request_secret)
curl -sS -X POST "$SITE/api/v1/app_connections/requests/$ID/claim" -d request_secret=$SECRET | jq .status
# "pending"
```

1. Open `connect_url` as Hamlet. Expected: app name marked as
   unverified, the scope in plain words, `Verona`, a 90-day default
   expiry, **Connect**.
2. Before clicking, update the request from the app (add
   `messages:send`), then click **Connect**. Expected: nothing is
   granted; the page reloads showing the new version.
3. Click **Connect** again, then claim twice:

```bash
curl -sS -X POST "$SITE/api/v1/app_connections/requests/$ID/claim" -d request_secret=$SECRET | jq '.status, (.secret|length)'
# "approved", 43
curl -sS -X POST "$SITE/api/v1/app_connections/requests/$ID/claim" -d request_secret=$SECRET | jq '.status, .secret'
# "claimed", null
curl -sS -X POST "$SITE/api/v1/app_connections/requests/$ID/claim" -d request_secret=wrong | jq .
# identical to the answer for a request ID that does not exist
```

4. Open the connect link as Polonius (guest). Expected: told that
   guests cannot connect apps.
5. Hamlet → **Connected apps** → **Disconnect**. Expected: the token
   stops working on the next call.

## Scenario 4 — ask an administrator (User Story 5)

1. Start a request for `users:manage` plus `messages:read` on
   `Verona`. Open the link as Hamlet. Expected: `users:manage` is
   marked **Needs approval**; the button is **Ask an administrator**.
2. Click it. Expected: Iago gets a direct message from Notification
   Bot with the app name as plain text and a link; the request is in
   Organization settings → **API tokens & apps** → **Requests**.
3. As Iago, approve. Expected: the review screen says the app will act
   under Iago's name and highlights `users:manage`. After approval the
   app's claim returns a token whose `email` is Iago's; Hamlet gets a
   direct message; both see the connection as approved by Iago.
4. As Hamlet try to add a channel to the connection. Expected: refused.
5. Repeat step 1 without `channels`. Expected: approval is refused
   until channels are named.

## Scenario 5 — administrator view and lifecycle (User Story 4)

1. As Iago open Organization settings → **API tokens & apps**.
   Expected: every token with owner, requester, approver, scopes,
   channels, expiry, last use; **Revoke** on each; no rotate, no
   secret.
2. Set the maximum lifetime to 90 days; as Hamlet try to create a
   365-day token. Expected: refused.
3. Change Hamlet's password (`./manage.py change_password
   hamlet@zulip.com`). Expected: every token of Hamlet's is refused.
4. Deactivate Hamlet. Expected: Hamlet's tokens and the connections
   Hamlet requested stop; Iago sees them on Hamlet's profile, and their
   Activity still lists who created, approved and revoked them.

## Scenario 6 — rotation hook (User Story 6)

Use a public HTTPS request inspector as the hook address.

1. On a token, turn on rotation every 1 day with the hook address.
   Expected: the signing secret is shown once.
2. **Send test delivery**. Expected: status code and the start of the
   response shown; the inspector received `"test": true`, no real
   secret, and an `X-Zulip-Signature` that verifies against the
   signing secret.
3. Enter each of `http://example.com/`, `https://127.0.0.1/`,
   `https://169.254.169.254/latest/meta-data/`, `https://localhost/`
   and an HTTPS address that redirects to one of them.
   Expected: the first is refused on save; the others fail with
   "destination not allowed" and no request leaves the server.
4. Force a rotation:

```bash
./manage.py shell -c "from zerver.models import ApiToken; from django.utils.timezone import now; ApiToken.objects.filter(name='ci').update(next_rotation_at=now())"
```

   Expected within a minute: the inspector receives the new secret;
   old and new secrets both work; after
   `previous_secret_expires_at` only the new one does. The token's
   expiry has not moved.

## Scenario 7 — server switch (FR-010)

Set `API_TOKENS_ENABLED = False` in `zproject/dev_settings.py` and
restart. Expected: every token gets the wrong-key response, the
settings sections and `/connect/…` are gone, Full access keys work.

## Manual UI checks

Follow `.claude/rules/ui-testing.md` for the new settings panels, the
"shown once" dialog, the connect screen and the Requests tab: light and
dark themes, narrow widths, a long app name, an app name made of
Markdown and HTML, and a translated language.
