# Contract: Rotation hook

What Zulip sends to a secret store when a token rotates, and which
addresses it is willing to send to. This contract is published in the
API documentation (FR-069).

## Address rules (checked when the address is saved and again on every delivery)

| Rule | Detail |
|---|---|
| Scheme | `https` only |
| Form | Has a host; no user name or password; at most 2,048 characters |
| Destination | Must not be inside the server's own network: loopback, private, link-local (including cloud metadata addresses), unique-local, unspecified, multicast or reserved ranges — judged on the address actually connected to, not only on the name |
| Operator exception | A host listed exactly in the server setting `ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS` is allowed. Only the server operator can change that list. |
| Redirects | At most three; each must satisfy every rule above. Otherwise the delivery fails and the body is not sent to the new location. |
| Timeout | 10 seconds per request |

A refused destination is reported as a failed delivery with the reason
"destination not allowed". The reason never says what the name resolved
to.

## Delivery request

```http
POST <hook address>
Content-Type: application/json
User-Agent: ZulipRotationHook/<zulip version>
X-Zulip-Signature: sha256=<hex HMAC-SHA256 of the raw body, keyed with the signing secret>
X-Zulip-Delivery: <delivery id>
```

```json
{
  "type": "token_rotated",
  "test": false,
  "token_id": 17,
  "name": "CI bot",
  "email": "ci-bot@example.zulipchat.com",
  "secret": "zt_…40 characters",
  "expires_at": 1803859200,
  "previous_secret_expires_at": 1798848000,
  "realm_url": "https://example.zulipchat.com"
}
```

The receiver verifies the signature by computing HMAC-SHA256 over the
exact bytes of the body with the signing secret it was shown when
rotation was turned on, and comparing in constant time.

## Outcome

| Response | Meaning |
|---|---|
| Any `2xx` | Delivered. The stored payload is erased. |
| Redirect | Followed under the address rules |
| Anything else, a timeout, or a refused destination | Failed attempt |

A failed attempt is retried after 1, 5, 15, 39 and 60 minutes. After
the fifth retry fails, the payload is erased, the failure is recorded
in Activity, and the token's user and the connection's requester get a
direct message from Notification Bot saying the new secret was not
delivered and when the previous one stops working. The previous secret
still stops 24 hours after the rotation.

## Test delivery

Same request, with `"type": "test"`, `"test": true` and
`"secret": "zt_TEST_NOT_A_REAL_SECRET_0000000000000000000"`. It is
signed with the real signing secret so the receiver can test its
signature check. It is never retried. The person who pressed the button
sees the status code and at most the first 1,000 characters of the
response, shown as plain text. Limited to 5 per token per 10 minutes.

## What never happens

- A rotation does not change the token's expiry; an expired or revoked
  token is not rotated.
- No delivery carries a secret for a token other than the one the hook
  belongs to.
- An organization administrator cannot set or change the hook of
  another user's token (FR-052).
