# Contract: Reader Token

Created on the **host site's server** and handed to the embed script. The sign-in key must never reach the browser.

## Format

JWT, compact form, HS256, signed with the host's sign-in key.

| Part | Name | Required | Rule |
|---|---|---|---|
| Header | `alg` | Yes | `HS256`; anything else is refused |
| Header | `kid` | Yes | Key id shown beside the key on the host page |
| Claim | `host` | Yes | The host entry's address, such as `news.example.com` |
| Claim | `sub` | Yes | The host's own reader id: a stable string, 1 to 255 characters |
| Claim | `email` | Yes | An address the host has verified |
| Claim | `iat` | Yes | Issue time in seconds; not in the future |
| Claim | `exp` | Yes | Expiry in seconds; at most `embed_reader_token_max_age_hours` after `iat` |
| Claim | `name` | No | Display name, used only when an account is created |
| Claim | `avatar_url` | No | `https` image address (`http` only on an approved intranet host) |

Maximum size 4 KB. Clock leeway 60 seconds.

## Verification order

1. Size and structure, then `alg`.
2. Find the key by `kid`: current, or previous within its hour.
3. Signature, then `iat`, `exp` and lifetime.
4. `host` equals the key's host entry.
5. The article named by the request belongs to that entry.

Every failure has the same result: the reader is a visitor. The response does not say which check failed; the host page shows a count of refused tokens by reason so a team can debug its signing.

## Example payload

```json
{
  "host": "news.example.com",
  "sub": "subscriber-48213",
  "email": "ana@example.com",
  "name": "Ana Souza",
  "iat": 1798034400,
  "exp": 1798038000
}
```

Node, PHP and Python examples are published in `docs/developer-guides/docs/06-general-guides/`.
