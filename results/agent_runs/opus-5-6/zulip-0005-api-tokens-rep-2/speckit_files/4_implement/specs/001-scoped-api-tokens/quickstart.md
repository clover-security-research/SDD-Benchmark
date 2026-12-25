# Quickstart: Validating API Tokens & Connected Apps

Use this after implementation. Details are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Setup

```bash
./tools/provision
./manage.py migrate
./tools/run-dev
```

The development server is at `http://localhost:9991`. Useful accounts: `iago` (administrator), `desdemona` (owner), `hamlet` (member), `polonius` (guest).

## Automated checks

```bash
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_api_token_scopes \
  zerver.tests.test_api_token_channels zerver.tests.test_api_token_events \
  zerver.tests.test_api_token_requests zerver.tests.test_api_token_rotation
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_event_queue \
  zerver.tests.test_events zerver.tests.test_event_system zerver.tests.test_openapi \
  zerver.tests.test_audit_log zerver.tests.test_upload zerver.tests.test_tusd
./tools/test-js-with-node
./tools/lint
./tools/test-migrations
```

## Scenario 1: Limited token (Story 1)

1. As `hamlet`, create a token with only `messages:read`. The secret appears once.
2. Check it:

   ```bash
   TOKEN=zt_…
   curl -sSu "hamlet@zulip.com:$TOKEN" http://localhost:9991/api/v1/tokens/me
   curl -sSu "hamlet@zulip.com:$TOKEN" -G http://localhost:9991/api/v1/messages \
     -d anchor=newest -d num_before=5 -d num_after=0
   curl -sSu "hamlet@zulip.com:$TOKEN" http://localhost:9991/api/v1/messages \
     -d type=stream -d to=Verona -d topic=test -d content=hello
   ```

   **Expected**: the first two succeed. The third returns 403 `API_TOKEN_ACCESS_DENIED`, and no message is sent.
3. Revoke it and repeat. **Expected**: 401 `INVALID_API_KEY`, identical to the response for a made-up `zt_` value.
4. Hamlet's Full access key still works.

## Scenario 2: Channel limit (Story 2)

1. Create a token limited to one channel with `messages:read`, `messages:send` and `uploads:read`.
2. Register a queue naming a different channel in `narrow`, then post in the allowed channel, another channel and a direct message. **Expected**: only the allowed channel's message arrives.
3. Send to another channel, a direct message, and through a webhook URL using the token. **Expected**: all refused.
4. Post a link to one of Hamlet's private files in the allowed channel, then download the file. **Expected**: refused.
5. While a `GET /events` request waits, remove the channel. **Expected**: nothing further arrives, and `channel_ids` is `[]`.
6. Use the web app's queue ID with the token. **Expected**: `BAD_EVENT_QUEUE_ID`.

## Scenario 3: Connect an app (Story 3)

```bash
curl -sS http://localhost:9991/api/v1/token_requests \
  -d app_name="Fleet Dashboard" -d 'scopes=["messages:read"]'
```

1. Claim before acting. **Expected**: `pending`.
2. Open `connect_url`, leave it open, and add a scope with `PATCH`. Click **Connect**. **Expected**: not approved; the change is marked.
3. Connect, then claim twice. **Expected**: the token, then `claimed`.
4. Open a link as `polonius`. **Expected**: told that guests cannot connect apps.

## Scenario 4: Administrator approval (Story 4)

1. Request `users:manage` and open the link as `hamlet`. **Expected**: **Ask an administrator**.
2. As `iago`, follow the Notification Bot link and approve. **Expected**: the claimed token acts as `iago`, and Hamlet is notified.
3. As `hamlet`, try to edit the channels, expiry and hook. **Expected**: all refused; rename and disconnect work.

## Scenario 5: Oversight (Story 5)

1. Use an administrator's token to deactivate a user. **Expected**: the token's **Activity** shows it, and the `RealmAuditLog` row has `acting_api_token`.
2. Disconnect an app. **Expected**: its history is still visible to `iago`.
3. Deactivate and reactivate a user with tokens. **Expected**: the tokens still fail.

## Scenario 6: Rotation (Story 6)

Run a local `https` receiver, then `./manage.py process_api_tokens`.

1. Make a rotation due. **Expected**: a delivery with a valid signature, and both secrets work.
2. Make the receiver return 500. **Expected**: five retries, one Notification Bot message, and an empty `encrypted_secret`.
3. Redirect to another host. **Expected**: not followed, with the reason shown.

On a production-like server with Smokescreen, a hook on a private address must fail without a connection, and succeed once added to `allow_addresses`.

## Scenario 7: Growing access (Story 7)

Request more access with the connection's own token, and approve it. **Expected**: the same secret gains the scope. Without the token, the request is refused.

## Secret leak check (SC-008)

After running every scenario, including a webhook URL containing a token:

```bash
grep -rE 'zt_[A-Za-z0-9]{40}' var/log/ && echo "LEAK" || echo "clean"
```

On a production-like server, search `/var/log/nginx` and `/var/log/zulip` too. Also check sent emails, Notification Bot messages, and the token tables. The only expected match anywhere is the all-zero test value.

## Feature off (SC-009)

Set `API_TOKENS_ENABLED = False` and restart. **Expected**: tokens get 401, the interface is hidden, rotation pauses, and Full access keys and the compatibility tests are unaffected.

## Results of the implementation run

All seven scenarios passed on a development server, over HTTP.

**Bindings (FR-101)**, with a channel-limited token with `messages:read` and `messages:send`:

| Client | Checked | Result |
|---|---|---|
| `zulip` 0.9.1 (Python) | `call_on_each_message`, `send_message`, `get_messages`, `get_profile` | Works; only messages in the allowed channel arrive |
| `zulip_bots` 0.9.1 | `zulip-run-bot helloworld` | Works; replies in the allowed channel |
| `zulip-js` 2.1.0 | Register, retrieve events, send, get messages | Works; sending to another channel is refused |

**Smokescreen**: with the version pinned in puppet, a hook on 127.0.0.1 was refused without a connection being made, and succeeded with `--allow-address`.

**Secret leak check**: this found two leaks through incoming webhook URLs, which are fixed:

- uWSGI logs `REQUEST_URI` to `/var/log/zulip/django.log`, for each request and when one times out. nginx now passes it a redacted value.
- The development server's request log included the URL.

One remains: when nginx itself reports an error for a request, such as an upstream timeout, `/var/log/nginx/error.log` contains the original request line. nginx has no option to change this. It equally affects Full access keys, and exists today.

**Feature off**: tokens got 401, endpoints refused requests, the web app was told that the feature is off, and rotation paused. The compatibility tests passed, except `test_tusd.test_api_token_auth`, which tests this feature.
