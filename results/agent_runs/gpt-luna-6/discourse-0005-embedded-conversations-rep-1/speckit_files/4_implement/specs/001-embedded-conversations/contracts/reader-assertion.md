# Reader Assertion Contract

This is the host-to-Discourse authentication contract for Embedded Conversations. A host signs an assertion for a reader only after verifying that reader's email address. The assertion is a bearer credential: send it only over HTTPS, keep it out of URLs/logs/referrers, and deliver it to the registered Discourse iframe using an exact-origin `postMessage`.

## Signing

- Algorithm: `HS256` only. Discourse rejects `none`, algorithm negotiation, and unknown algorithms.
- Key: the host's current generated signing key. Discourse accepts the previous key only until its recorded one-hour rotation deadline.
- Token: compact JWT with JSON claims.
- Audience: the canonical Discourse origin (scheme and host, including non-default port).
- Issuer: the exact canonical registered host value from the EmbeddableHost configuration.

Required payload claims:

| Claim | Meaning |
|---|---|
| `iss` | Registered host identity; must match the resolved EmbeddableHost. |
| `aud` | This Discourse site origin. |
| `sub` | Stable, non-empty reader identifier unique within this host. |
| `email` | Host-verified email address. |
| `email_verified` | Must be boolean `true`. |
| `iat` | Issuance time in Unix seconds. |
| `exp` | Expiration time in Unix seconds; must be in the future and no older than the configured maximum assertion age (default 24 hours, maximum 168 hours). |

Optional claims:

| Claim | Meaning |
|---|---|
| `name` | Display name used as profile input and username suggestion at account creation. |
| `picture` | HTTPS avatar URL. It may be used at account creation and refreshed from later valid assertions. It is fetched only through Discourse's protected remote-image path. |

Tokens missing required claims, with invalid types, invalid audience/issuer, untrusted key, expired/future-invalid timestamps, unverified email, or excessive lifetime are rejected. A rejected assertion does not authenticate or authorize a write. Public reads continue according to category permissions.

## Exchange and identity behavior

1. Publisher code sends the assertion to the Discourse iframe via `postMessage` with the precise Discourse iframe origin as `targetOrigin`.
2. The iframe accepts messages only when `event.origin` exactly matches the registered host origin and the expected message shape. It posts the assertion and article URL to the embed session exchange endpoint over HTTPS.
3. Discourse resolves the registered host from the article URL and request origin, verifies the signature and claims, and looks up `(host, sub)`.
4. On first use, Discourse links to the existing account with the same verified email or creates an account with confirmed host-verified email. The link is unique and immutable on subsequent assertions. An email change never relinks the stable subject.
5. Discourse issues a host-scoped runtime token for the linked forum user. Its expiry does not exceed the assertion `exp`. The token contains no email or other host-private claim and is held in iframe memory only.

The public identity rendered in the embed is the linked Discourse profile. Host management and reports do not receive assertion claims, email, or IP address. A host may rotate its key at any time; the old key is accepted for one hour, while already-issued runtime tokens remain valid until their own expiry. Current host settings (including commenting enabled and category visibility) still apply to every request.

## Security requirements

- Bind the exchange to a registered host and article URL; a valid signature from one host cannot authenticate at another.
- Validate exact origins for `postMessage`; do not use `*` as `targetOrigin`.
- Never put the assertion, runtime token, signing key, or one-time handoff code in a query string or fragment.
- Do not cache exchange responses, user identity, or personalized comment state in a shared cache.
- Keep host key fields encrypted at rest and exclude them from normal serializers, logs, exception details, and audit history. Reveal a generated/rotated key only in that action's response.
- Rate-limit assertion exchange and reject requests when the feature or host is disabled for authentication.

## Host implementation examples

The companion integrator guide should provide the same payload/signing behavior for Node, PHP, and Python. WordPress support should consume this contract through the coordinated WordPress integration release; no WordPress plugin source exists in this Discourse checkout.
