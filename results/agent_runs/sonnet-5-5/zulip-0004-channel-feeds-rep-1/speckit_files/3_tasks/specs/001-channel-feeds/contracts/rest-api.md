# Contract: Channel feed REST API

Authenticated like other `/api/v1` and `/json` endpoints (session or API key). All bodies are
form-encoded or JSON per Zulip conventions; errors use `{"result":"error","msg","code"}`. Secrets
are accepted on write and **never** returned. Every endpoint is documented in
`zerver/openapi/zulip.yaml` with a new `API_FEATURE_LEVEL` and changelog entry.

| Method & path | Who | Purpose |
|---|---|---|
| `POST /channel_feeds/preview` | `can_add_feeds_group` | Fetch with entered settings exactly as a scheduled fetch; returns 3 newest rendered items, or for a non-feed response `{http_status, body_excerpt (2000 chars)}`. Rate-limited. |
| `POST /channel_feeds` | `can_add_feeds_group` | Create. Fields: `url, channel_id, topic?, name?, interval_minutes?, authentication_type?, auth_username/auth_password or auth_header_name/auth_header_value, is_company_network? (admin)`. Posts 3 newest; remembers the rest. |
| `GET /channel_feeds?channel_id=` | channel-accessible users | List public representation. |
| `PATCH /channel_feeds/{feed_id}` | creator, admin, non-guest subscriber | Edit `name, url, channel_id, topic, interval_minutes, authentication_*, paused, is_company_network (admin)`. Address change on a credentialed feed requires new credentials, else credentials dropped and feed paused (`NEEDS_CREDENTIALS`); non-admin address/auth change on a company-network feed ⇒ `403`. |
| `DELETE /channel_feeds/{feed_id}` | creator, admin, non-guest subscriber | Stop polling; posted messages remain. |
| `POST /feed_links` | any user | Body `narrow`; returns `{url, json_url}` for the user (or anonymous URL for web-public views). |
| `POST /feed_links/reset` | self | Replace caller's feed-link secret; audit entry. |
| `GET /channel_feeds/export` (GA) | admin/owner | OPML 2.0 download. |
| `POST /channel_feeds/import` (GA) | admin/owner | Multipart OPML + `default_channel_id` + optional `channel_mapping`. |

Error codes: `CHANNEL_FEEDS_DISABLED`, `FEED_CREDENTIALS_KEY_MISSING`, `FEED_PREVIEW_FAILED`
(with `http_status`, `body_excerpt`), `FEED_NOT_PERMITTED`, plus standard `BAD_REQUEST` /
`UNAUTHORIZED_PRINCIPAL`.

Settings changes: `PATCH /realm` and `/register` response gain `realm_can_add_feeds_group`
(group-setting value, same rules as `can_create_bots_group`). `PATCH /settings` gets no new
fields (reset is its own endpoint).
