# Quickstart: Validating API Tokens & Connected Apps

Run after implementation. Expected formats are in [contracts/](contracts/); states and limits are in [data-model.md](data-model.md).

## Prerequisites

```bash
./tools/provision
./manage.py migrate
./tools/run-dev        # http://zulip.zulipdev.com:9991
```

Sign in with the development login: Iago is an administrator, Hamlet a member, Polonius a guest. Outgoing email appears at `/emails`.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_api_token_scopes \
  zerver.tests.test_api_token_channel_limits zerver.tests.test_api_token_events \
  zerver.tests.test_app_connections zerver.tests.test_api_token_rotation \
  zerver.tests.test_api_token_audit
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_event_queue zerver.tests.test_events
./tools/test-js-with-node
./tools/test-api
./tools/lint --modified
```

## 1. Limited token (Story 1)

As Hamlet, create a token with only `messages:read`, then:

```bash
export SITE=http://zulip.zulipdev.com:9991 EMAIL=hamlet@zulip.com TOKEN=zt_...
curl -sSu "$EMAIL:$TOKEN" "$SITE/api/v1/api_tokens/current"
curl -sSGu "$EMAIL:$TOKEN" "$SITE/api/v1/messages" -d anchor=newest -d num_before=1 -d num_after=0
curl -sSu "$EMAIL:$TOKEN" "$SITE/api/v1/messages" -d type=stream -d to=Denmark -d topic=t -d content=hi
```

**Expect**: details without a secret; one message; then 403 `API_TOKEN_MISSING_SCOPE` naming `messages:send`, with nothing sent. Revoke it and repeat: 401 `INVALID_API_KEY`, while Hamlet's Full access key still works. As Polonius, creating a token is refused.

## 2. Channel limit against an uncooperative client (Story 2)

Create a token with `messages:read` and `messages:send` limited to `Verona`.

```bash
curl -sSu "$EMAIL:$TOKEN" "$SITE/api/v1/register" -d all_public_streams=true
curl -sSGu "$EMAIL:$TOKEN" "$SITE/api/v1/events" -d queue_id=<id> -d last_event_id=-1
```

As another user, send to `Verona`, to `Denmark`, and directly to Hamlet; react in `Denmark`.

**Expect**: only the `Verona` message arrives. Sending a direct message or to `Denmark` returns 403, and a made-up channel returns the *same* error. With the request waiting, remove `Verona`: nothing more arrives and the token has no channels. Using the queue ID with the Full access key gives `BAD_EVENT_QUEUE_ID`.

## 3. Connect an app (Story 3)

```bash
curl -sS "$SITE/api/v1/app_connections/requests" -d 'app_name=Fleet Dashboard' \
  -d 'scopes=["messages:read"]' -d 'channels=["Verona"]'
curl -sS "$SITE/api/v1/app_connections/requests/<request_id>/claim" --data-urlencode polling_secret=<secret>
```

**Expect**: `pending`. Open `connect_url` signed out, sign in as Hamlet, compare the code and connect. The next claim returns the token; later ones return `claimed`. In a second run, send an update after opening the page: **Connect** issues nothing and shows the change.

## 4. Administrator approval (Story 4)

Request a private channel that Iago is in and Hamlet is not. As Hamlet, **Ask an administrator**. As Iago, follow the Notification Bot link and approve.

**Expect**: Hamlet's page identifies the channel only as the app did. The claimed token acts as Iago, only in that channel, and cannot read Iago's direct messages. As Hamlet, adding a channel, extending the expiry, and rotating without delivery are refused; renaming and disconnecting work. Without a channel list, asking is refused.

## 5. Oversight (Story 5)

Disconnect the app as Hamlet, then deactivate Hamlet as Iago.

**Expect**: Iago still sees the ended token and its history, from organization settings and from Hamlet's profile. An audit row created through a token has its `api_token` set:

```bash
./manage.py shell -c 'from zerver.models import RealmAuditLog as R; print(R.objects.filter(api_token__isnull=False).values("event_type", "acting_user_id", "api_token_id", "api_token__requester_id"))'
```

## 6. Rotation (Story 6)

Run a local `https` receiver with a certificate the server trusts. Turn on rotation to it.

**Expect**: **Send test delivery** reports that the destination is not allowed, and the receiver sees no connection. Add it to `API_TOKEN_ROTATION_ALLOWED_INTERNAL_DESTINATIONS`, restart, and retry: a signed sample arrives. Set `next_rotation_at` to the past: the new secret is delivered and both secrets work. Stop the receiver and repeat, moving time forward in the automated test: after the last retry the current secret still works and Notification Bot explains.

## 7. Expansion (Story 7)

With a connection's token, `POST /app_connections/expansion_requests` adding `messages:send`. Approve as the token's user. **Expect**: the same secret gains only that scope. For access the user lacks, the app is told to start a new request.

## 8. No secrets left behind (SC-005)

After all of the above:

```bash
grep -rEl 'zt_[A-Za-z0-9]{40}' var/log/ ; echo "exit $? (1 means none found)"
```

**Expect**: no files, including after calling an incoming webhook URL with `?api_key=zt_…`. Confirm nginx redaction on a staging server; development does not use nginx.

## 9. Turning it off

Set `API_TOKENS_ENABLED = False` and restart. **Expect**: every token gives 401, pending requests are refused, the interface is hidden, and Full access keys are unaffected.
