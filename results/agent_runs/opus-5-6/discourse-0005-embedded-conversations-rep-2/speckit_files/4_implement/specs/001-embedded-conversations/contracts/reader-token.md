# Contract: Reader Token

A JWT created by the host's **server** for a reader who is signed in there. The sign-in key must never reach a browser.

## Format

Header: `{ "alg": "HS256", "typ": "JWT" }`. The HMAC key is the sign-in key exactly as displayed (64 ASCII characters, not hex-decoded).

| Claim | Required | Rules |
|---|---|---|
| `iss` | Yes | `embed-host-<id>`, shown on the host page |
| `sub` | Yes | The reader's permanent id on the host; a non-empty string of up to 255 characters |
| `email` | Yes | An address the host has verified |
| `iat` | Yes | Issue time, Unix seconds |
| `exp` | Yes | Expiry time, Unix seconds |
| `name` | No | Display name; text over 255 characters is cut |
| `picture` | No | `http` or `https` avatar address; an invalid one is ignored |

Unknown claims are ignored. Tokens over 4 KB are refused.

```json
{
  "iss": "embed-host-12",
  "sub": "subscriber-48213",
  "email": "reader@example.com",
  "name": "Sam Reader",
  "picture": "https://news.example.com/avatars/48213.png",
  "iat": 1802563200,
  "exp": 1802566800
}
```

## Acceptance

The owning host is found from the article first. The token is then accepted only if:

1. `alg` is exactly `HS256`. The header never chooses the algorithm or key.
2. The signature matches that host's current key, or its previous key within one hour of rotation.
3. `iss` names that host.
4. `exp` is later than now, with no allowance.
5. `iat` is no more than 60 seconds ahead.
6. `exp - iat` is above zero and within `embed_reader_token_max_hours`.
7. `sub` and `email` are valid.

Any failure gives the same `invalid_token` response, changes nothing, and does not say which check failed.

A token can be used more than once before it expires, for example in two tabs.

## Documentation

`docs/developer-guides/docs/06-general-guides/06-embedded-conversations.md` includes signing examples for Node, PHP and Python, and explains rotation, clock differences and why pages containing a token must not be cached publicly.
