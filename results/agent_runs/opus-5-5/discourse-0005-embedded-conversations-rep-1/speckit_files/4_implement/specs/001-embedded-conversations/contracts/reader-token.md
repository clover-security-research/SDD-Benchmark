# Contract: Reader token (host site → forum)

**Consumers**: host-site back ends (Node, PHP, Python snippets in [../quickstart.md](../quickstart.md)). **Producer of key**: host page (`POST /embedding/hosts/:id/key`).

## Format

A JWT (RFC 7519) in compact serialization, signed with **HS256** using the host's sign-in key as the HMAC secret. The key is the exact string shown once on the host page.

### Header

| Field | Required | Value |
|-------|----------|-------|
| `alg` | yes | `HS256`. Any other value, including `none`, is refused. |
| `typ` | no | `JWT` |
| `kid` | recommended | The key id shown next to the key. Required when several embeddable hosts share one hostname (research R3). |

### Claims

| Claim | Required | Type | Rule |
|-------|----------|------|------|
| `host` | yes | string | Must equal the embeddable host's `host` (case-insensitive, e.g. `news.example.com` or `localhost:3000`). |
| `sub` | yes | string, 1–255 chars | Stable, opaque id of the reader on the host site. Do not use the email. |
| `email` | yes | string | Valid email address. Used only when the `(host, sub)` pair is first linked. |
| `iat` | yes | NumericDate | Not in the future (30 s leeway). |
| `exp` | yes | NumericDate | In the future, and `exp - iat ≤ embed_reader_token_max_age_hours × 3600` (default 24 h, max 168 h). |
| `name` | no | string ≤ 255 | Display name, and the source for the suggested username. |
| `avatar_url` | no | absolute `http(s)` URL ≤ 1000 | Fetched with the standard outbound protections. |

Unknown claims are ignored.

## Verification order (server)

1. Parse the header. Choose the host by `kid`, or by a unique `host` claim match among hosts with a key (R3). If no host or more than one matches, the token is **invalid**.
2. Verify the signature with the current key, then with the previous key if it is within its 1-hour grace period.
3. Validate the required claims, `exp`/`iat`, the max age, and `host` equality.
4. Resolve the reader link (`Embed::ResolveReader`, research R15/R16).

Any failure gives the **visitor** result (no account created or linked; Story 1 #5). The client gets a generic `invalid_token` reason. Detailed reasons go to `Rails.logger` at `info` level only, without the token.

## Example payload

```json
{ "host": "news.example.com", "sub": "reader-8812", "email": "ana@example.org",
  "name": "Ana K", "avatar_url": "https://news.example.com/avatars/8812.png",
  "iat": 1797000000, "exp": 1797003600 }
```
