# Contract: Widget identity token and preview code

**Identity token** — compact JWS, header `alg` MUST be `HS256` (any other, incl. `none`, ⇒ anonymous). Signed with the changelog's **identity secret** (never the public widget key).

| Claim | Required | Rule |
|---|---|---|
| `sub` | yes | string ≤ 255; reader id |
| `email`, `name` | no | used as feedback requester |
| `audiences` | no | string[]; keys not defined in the workspace are ignored |
| `exp` | yes | not expired, and `exp - now ≤ 86400 s` |

Sent in `X-Changelog-Identity` (or `PlaneChangelog.identify(token)`). Any failure ⇒ treated as anonymous (no error shown). Customer docs include Node (`jsonwebtoken`) and Python (`PyJWT`) examples.

**Preview code** — opaque random string created by a signed-in member via the app API, stored hashed, valid ≤ 1 h, sent as `X-Changelog-Preview`; makes widget responses include unpublished releases, always `no-store`.
