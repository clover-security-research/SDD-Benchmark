# Contract: Reader token

Produced by the host site, consumed by the forum's embed endpoints only.

- **Format**: compact JWT, header `{"alg":"RS256","typ":"JWT"}`. Any other `alg` is rejected.
- **Signing key**: the private key shown once by "Generate sign-in key". The forum verifies with the stored public key (current, or previous within 1 hour of rotation).

| Claim | Required | Rule |
|---|---|---|
| `host` | yes | Must equal the embeddable host that matches the embedding page (`record_for_url(referer)` or the `embed_url`). |
| `sub` | yes | Host reader id, string up to 255 characters. Stable per reader. |
| `email` | yes | Verified email. |
| `iat` | yes | Not in the future (60 s skew). |
| `exp` | yes | In the future, and `exp - iat <= embed_reader_token_max_lifetime_hours`. |
| `name` | no | Used for display name and username suggestion. |
| `avatar_url` | no | https URL. Fetched safely. |

Failure handling: any failure means "not signed in", with no account created and no error detail exposed beyond a generic state. Staff, suspended or silenced matches yield the visitor view with an explanatory message code (`reader_not_allowed`).
The token is never accepted by non-embed endpoints and never grants a forum login except through `/embed/reader/continue`.
