# Contract: Channel feeds REST API

Authenticated with the usual session/API key. Errors use the standard `{result:"error", code, msg}` shape. Credentials appear only in request bodies, never in any response.

| Method & path | Who | Purpose |
|---|---|---|
| `GET /api/v1/channel_feeds` | any member | list feeds in accessible channels (FR-049) |
| `POST /api/v1/channel_feeds/preview` | `can_add_feeds_group` | fetch and render 3 newest items |
| `POST /api/v1/channel_feeds` | `can_add_feeds_group` | create |
| `PATCH /api/v1/channel_feeds/{feed_id}` | creator, admin, channel subscriber | edit/pause/resume |
| `DELETE /api/v1/channel_feeds/{feed_id}` | same | delete |
| `GET /api/v1/users/me/feed_links?narrow_path=` | self | signed (and, if web-public, unsigned) `atom_url`/`json_url` for a view |
| `POST /api/v1/users/me/feed_links/reset` | self | regenerate `feed_link_secret` |
| `GET /api/v1/channel_feeds/export` (GA) | admin | OPML 2.0 |
| `POST /api/v1/channel_feeds/import` (GA) | admin | multipart OPML + `default_channel_id` |

## Create/preview/edit parameters
`name`, `url`, `channel_id`, `topic`, `interval_minutes` (5|15|30|60), `authentication` (JSON: `{"type":"none"}` | `{"type":"basic","username","password"}` | `{"type":"header","header_name","header_value"}`), `company_network` (admin only), `paused`. PATCH accepts any subset; omitted/blank authentication keeps stored credentials unless FR-019 applies.

## Feed object (response / list / events)
`id, name, url, channel_id, topic, interval_minutes, authentication_type, has_credentials, company_network, creator_id, paused, status, last_status_text, last_fetch_time, date_created`. Never any credential field.

## Preview response
`{result, items:[{title, link, rendered_content}], feed_title}` on success. On unparseable response: `{result:"error", code:"FEED_FETCH_FAILED", http_status, excerpt?}` – `excerpt` (first 2000 chars) only per FR-029; `offer_company_network: true` for admins on unreachable-host failures.

## Errors
`UNAUTHORIZED_PRINCIPAL`-style refusals via existing `JsonableError` subclasses (add `FeedsNotEnabledError`, `FeedCredentialsKeyMissingError`). Disabled server-wide (`CHANNEL_FEEDS_ENABLED=False`) → all endpoints 404/feature-disabled error.

## Changelog
Bump `API_FEATURE_LEVEL`; add entry in `api_docs/changelog.md` and fixtures in `zerver/openapi/zulip.yaml`; new `realm` property `can_add_feeds_group` and `server_channel_feeds_enabled` in register response.
