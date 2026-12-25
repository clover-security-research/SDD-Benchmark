# Contract: Reader token (host site → embed)

JWT (RFC 7519), header `{"alg":"HS256","typ":"JWT"}` (optional `kid` = key fingerprint). Signed with the host's sign-in key.

| Claim | Required | Description |
|-------|----------|-------------|
| `host` | yes | Id of the `EmbeddableHost` (shown on the host page). Must match the host owning the page and article. |
| `sub` | yes | Reader id on the host site (string, max 255). |
| `email` | yes | Verified email of the reader. |
| `iat` | yes | Issued at (not in the future, 60 s skew allowed). |
| `exp` | yes | Expiry. `exp - iat <= embed_reader_token_max_age_hours` (default 24 h, max 168 h). |
| `name` | no | Display name; used for username suggestion and account name on creation. |
| `avatar_url` | no | https URL; fetched in the background through `FinalDestination`. |

Rejected (reader treated as visitor, nothing created): missing claim, expired, future `iat`, over-long lifetime, bad signature, `alg` other than HS256, wrong host, key retired, feature setting off.

Delivery: the host page posts `{type: "discourse-embed-reader", token}` to the embed iframe (or passes the sign-in callback result); `embed.js` forwards it as header `X-Embed-Reader-Token`. Never put the token in a URL.
