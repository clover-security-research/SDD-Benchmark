# Contract: Reader token

This is the external contract that host sites implement. The host signs one token per reader page view, server-side, with the host's sign-in key.

## Format

A compact JWS (JWT, RFC 7519), with the header `{"alg": "HS256", "typ": "JWT"}`. Any other `alg` is rejected, and so is any `kid` or `jku` header.

Signing key: the sign-in key shown once on the host page (URL-safe base64 string, used as raw UTF-8 bytes for HMAC).

## Claims

| Claim | Required | Type | Rule |
|-------|----------|------|------|
| `host` | yes | string | Must equal the embeddable host's `host` (case-insensitive, without scheme/path, port included if configured). Must also be the host of the article being viewed |
| `sub` | yes | string ≤ 255 | Stable reader id on the host. (`host`, `sub`) identifies the reader link |
| `email` | yes | string | Valid email. Used only when the (`host`, `sub`) pair is not linked yet |
| `iat` | yes | NumericDate | `iat ≤ now + 60 s` |
| `exp` | yes | NumericDate | `exp > now` and `exp − iat ≤ embed_reader_token_max_age_hours × 3600` (default 24 h, max 168 h) |
| `name` | no | string ≤ 255 | Used for the display name and the username suggestion on account creation |
| `avatar_url` | no | http(s) URL ≤ 1000 | Fetched through outbound-request protections when the account is created or the value changes |

Unknown claims are ignored.

## Verification order (server)

1. The flag is on, and the host for the article (or for `embed_url` when no topic exists yet) is found and has a key.
2. Decode the header and require `alg == HS256`.
3. Verify the signature with the current key. If that fails and the previous key is still within its grace period, verify with the previous key.
4. Validate the claims (table above).
5. Check the rate limits.

Any failure → the response is `{ "status": "visitor" }`. The reason is not revealed to the client, but it is logged at debug level with the failure reason and never with the token.

## Example (Ruby, host side)

```ruby
JWT.encode(
  { host: "culture.meridianpress.example", sub: "u_8812", email: "ana@example.com",
    name: "Ana K", iat: Time.now.to_i, exp: Time.now.to_i + 3600 },
  ENV["DISCOURSE_EMBED_KEY"], "HS256"
)
```
