# Contract: Reader proof (host site → embed)

Format: JWT, `alg: HS256` only, signed with the host's sign-in key.

| Claim | Required | Rules |
|---|---|---|
| `host` | yes | Must equal the embeddable host record the embed belongs to (e.g. `culture.meridianpress.example`). |
| `sub` | yes | The host's reader id. String, 1–255 chars. |
| `email` | yes | The reader's verified email. |
| `iat` | yes | Not in the future (30 s skew). |
| `exp` | yes | Not in the past. `exp - iat <= embed_proof_max_age_hours * 3600`. |
| `name` | no | Display name, used on account creation only. |
| `avatar_url` | no | `http(s)` address; fetched by a background job through `FinalDestination`. |

Verification order: parse header (reject any `alg` other than HS256) → look up host → verify with current key, else with previous key if `previous_key_expires_at` is in the future → claims. Every failure returns the same generic "not signed in" result. No detail is revealed to the page.

Sample signers for Node, PHP and Python are documentation deliverables (`docs/developer-guides`).
