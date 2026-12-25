# Contract: Widget API

Base: `/api/public/widget/{widget_key}/`. Unknown/rotated key, disabled changelog → `404 {}` (no workspace information, uncached). Widget script: `/spaces/widget/v1.js` (hashed, immutable asset).

| Method & path | Notes |
|---|---|
| `GET entries/` | Neutral: latest 20 published, untargeted entries. `public, s-maxage=30`; cache key includes widget key and `content_version`. |
| `POST entries/identified/` | Body `{token}` (header `X-Plane-Widget-Token` alternative). Verified token → entries for its audiences + personal unread state. Always `private, no-store`. Invalid/expired/`exp>24h`/unsigned/wrong secret/missing `sub` → treated as anonymous (neutral payload, still `no-store`). |
| `POST entries/{entry_id}/react/` | `{emoji, token?, browser_id?}`; one per reader, replaces. Throttled. |
| `POST entries/{entry_id}/feedback/` | Requires valid token and configured feedback project (else `403`); text ≤ 2,000 chars; creates intake item (`Feedback on <release> — <entry>`). Throttled. |
| `POST seen/` | `{token, last_seen_at}` → unread count (identified readers). |

**Identity token** (HS256, signed with the workspace *signing secret*, never the widget key):
`{ "sub": "<user id>", "email": "...", "name": "...", "audiences": ["enterprise"], "exp": <unix, ≤ now+24h> }`.
Verification: `algorithms=["HS256"]` only, `exp` and `sub` required; unknown audience keys ignored.

Examples (Node, Python) are rendered on the settings page (FR-048); templates live in `apps/web` i18n-free code blocks.
