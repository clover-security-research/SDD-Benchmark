# Contract: Rotation Hook Delivery

What Zulip sends to a token's rotation hook, and what the receiver must do (FR-036–FR-043,
research R10).

## Request

```http
POST <rotation_hook_url>
Content-Type: application/json
User-Agent: ZulipAPITokenRotation/<zulip version>
X-Zulip-Signature: t=1791000000,v1=5257a869e7ecebeda32affa62cdca3fa51cad7e77a0e56ff536d0ce8e108d8bd
```

```json
{
  "type": "api_token_rotation",
  "api_token_id": 17,
  "name": "Standup reporter",
  "site": "https://example.zulipchat.com",
  "email": "reporter-bot@example.zulipchat.com",
  "secret": "zt_…",
  "expires_at": 1798761600,
  "previous_secret_valid_until": 1791086400
}
```

A test delivery has `"type": "api_token_rotation_test"` and
`"secret": "zt_TEST0000000000000000000000000000000000000"`, which is never a valid token.

## Signature

`v1` is the hex `HMAC-SHA256`, keyed with the token's rotation signing secret, of the string
`<t>.<raw request body>`. Receivers should recompute it, compare in constant time, and reject
deliveries whose `t` is more than five minutes old.

The signing secret is shown once, when rotation is turned on for the token, and again only if
rotation is turned off and on again (which generates a new one).

## Response expected

Any `2xx` status means the receiver has stored the secret. Only then does the delivered secret
become valid. Anything else, a timeout (10 seconds) or a refused destination counts as a failure.

## Retries

| Attempt | Delay after the previous attempt |
|---------|----------------------------------|
| 1 | — (at rotation time) |
| 2 | 1 minute |
| 3 | 5 minutes |
| 4 | 15 minutes |
| 5 | 30 minutes |
| 6 | 69 minutes |

That is 5 retries over 2 hours. **Each attempt carries a different new secret**; a receiver must
keep the secret from the most recent delivery it answered with `2xx`. After the last failure the
token's user, and the requester for a connection, receive a Notification Bot direct message that
contains no secret, and can rotate manually. The previous secret still stops working at
`previous_secret_valid_until`.

## Destination rules

- The URL must use `https` and contain no username or password.
- Every delivery, including test deliveries, goes through the server's outgoing HTTP proxy, which
  refuses private, loopback and link-local addresses based on the address it actually connects
  to. Only the server operator can allow additional destinations (`allow_addresses` and
  `allow_ranges` under `[http_proxy]` in `/etc/zulip/zulip.conf`); organization administrators and
  users cannot.
- If the server has no outgoing proxy configured, rotation hooks are unavailable and saving one is
  refused with an explanation.
- At most 3 redirects are followed, each only to an `https` URL, and each is checked by the proxy
  like the original destination.
- The rules are applied when the URL is saved, when it is tested, and at every delivery.

## What the person setting it up sees

- **Send test delivery** returns the HTTP status code and at most 200 characters of the response
  body as plain text.
- Each delivery's outcome (delivered with status, or failed with a reason) appears in the token's
  Activity. Changing the hook URL is recorded in the Activity and in the audit record.
