# Contract: Channel Feeds REST API

All endpoints are under `/api/v1`, require authentication, return 400 `JsonableError` with
`code` on failure, and are documented in `zerver/openapi/zulip.yaml` with a new
`API_FEATURE_LEVEL`. Secrets are never present in any response.

| Method & path | Purpose | Permission |
|---|---|---|
| `GET /channel_feeds` (`channel_id` optional) | List feeds (only channels caller can access) | any user |
| `POST /channel_feeds/preview` | Fetch with entered settings; 3 newest items rendered, or status + first 2,000 chars | `can_add_feeds_group` |
| `POST /channel_feeds` | Create; posts 3 newest | `can_add_feeds_group` |
| `PATCH /channel_feeds/{feed_id}` | Edit name, url, channel_id, topic, interval_minutes, auth, paused, on_company_network | creator / admin / channel subscriber |
| `DELETE /channel_feeds/{feed_id}` | Delete | same |
| `GET /export/channel_feeds` | OPML 2.0 (GA) | admin |
| `POST /import/channel_feeds` | OPML import with `fallback_channel_id` (GA) | admin |
| `POST /users/me/feed_links/reset` | Regenerate `feed_link_secret` | self |

## Feed object
`id, name, url, channel_id, topic, interval_minutes, auth_type, auth_identifier, on_company_network,
creator_id, paused, pause_reason, last_fetch_time, last_fetch_status, consecutive_failures, date_created`.
`last_fetch_detail` appears only for administrators of company-network feeds (FR-026).

## Errors
`FEEDS_DISABLED`, `FEED_ENCRYPTION_NOT_CONFIGURED`, `FEED_PERMISSION_DENIED`, `FEED_CHANNEL_INACCESSIBLE`,
`FEED_COMPANY_NETWORK_ADMIN_ONLY`, `FEED_CREDENTIALS_REQUIRED_FOR_DESTINATION_CHANGE`, `FEED_INVALID_URL`.

## Setting
`PATCH /realm` accepts `can_add_feeds_group` (group setting change request).
