# Contract: Channel feeds management API (feeds in)

**Feature**: `001-channel-feeds` | **Requirements**: FR-001 to FR-008, FR-017 to FR-022, FR-044, FR-046 | **Research**: R3, R4, R10, R11

The same endpoints serve the public API (`/api/v1/`) and the web app (`/json/`), as other Zulip endpoints do. Endpoint names are proposed here because the PRD's section 8 is not in this repository; the spec makes the API design part of this plan (spec Assumptions, "Public API").

## Endpoints

| Method | Path | Purpose | Permission |
|--------|------|---------|------------|
| `POST` | `/channel_feeds/preview` | Fetch the address now and return the three newest items as they would be posted. Nothing is stored. | Can add feeds |
| `GET` | `/channel_feeds` | List feeds the user can see, with an optional `stream_id` filter for the channel panel. | Any user (FR-021 scope) |
| `POST` | `/channel_feeds` | Create a feed. On success, post the three newest items and record the rest as seen (FR-008). | Can add feeds |
| `PATCH` | `/channel_feeds/{feed_id}` | Edit any editable field (FR-018), pause, or resume. | Creator, owners, administrators, channel subscribers (FR-017); company mark and company address: owners and administrators (FR-025) |
| `DELETE` | `/channel_feeds/{feed_id}` | Delete the feed and its credentials and items. Posted messages remain. | Same as PATCH |
| `POST` | `/users/me/feed_link_secret/reset` | Reset my feed links (FR-036). Invalidates every earlier signed link. | The user themself |
| `POST` | `/users/me/feed_links` | Return signed links for a narrow. Used by the "Copy feed link" menu (FR-030). | The user themself, only for narrows the user can open |

Field names are snake_case, as in the rest of the public API.

## Feed object (response)

```json
{
  "id": 17,
  "name": "Release notes",
  "url": "https://example.com/releases.atom",
  "stream_id": 7,
  "topic": "Releases",
  "topic_template": "{feed}",
  "interval_minutes": 15,
  "auth_type": "none",
  "has_credential": false,
  "on_company_network": false,
  "is_paused": false,
  "paused_reason": null,
  "creator_id": 42,
  "last_status": "200 OK",
  "last_fetched_at": "2026-12-24T18:00:00Z"
}
```

**Never returned**: usernames, passwords, tokens, header values (FR-027). Only `auth_type` and `has_credential` are included. The `url` is returned in full; the channel feeds panel shows only its host (FR-021), which the client derives.

## Request fields (create and edit)

Same fields for create and edit (FR-018):

| Field | Required on create | Notes |
|-------|--------------------|-------|
| `url` | Yes | HTTP or HTTPS (FR-002). |
| `stream_id` | Yes | A channel the user can select (FR-006). |
| `topic` | No | Defaults to the feed title. May include `{feed}` and `{author}` (FR-003). |
| `name` | No | Defaults to the feed title. |
| `interval_minutes` | No | 5, 15, 30 or 60. Default 15. |
| `auth_type` | No | `none`, `basic` or `header_token`. Default `none`. |
| `username`, `password` | If `basic` | Write-only. Stored encrypted (FR-026). |
| `header_name`, `header_value` | If `header_token` | Write-only. Stored encrypted. |
| `on_company_network` | No | Owners and administrators only (FR-022, FR-025). |
| `is_paused` | No | Edit only. |

To change a credential, send new values. Omitting the credential fields keeps the stored one. Sending `auth_type: none` deletes it.

## Errors

| Condition | Status | Message |
|-----------|--------|---------|
| Authenticated feed and encryption key not configured | `400` | Says that the operator must configure the feed encryption key (FR-029). |
| Preview cannot be read as a feed | `200` on preview | `status` and first 2,000 characters of the body, so the caller can show them (FR-005). The feed cannot be saved; the create endpoint returns `400`. |
| Company-network mark set by a non-owner | `403` | (FR-025). |
| Channel not visible to the Feed Bot and not fixable | `400` | Names the channel. |
| Feature disabled by the operator | `404` | (FR-045). |

## Preview response

```json
{
  "status": 200,
  "items": [
    {"title": "...", "author": "...", "published_at": "...", "rendered_content": "..."}
  ],
  "error_body_excerpt": null
}
```

`items` holds at most three entries, rendered as they would appear in the channel. Preview does not store anything and is rate-limited per user, so the server cannot be used as a general fetch proxy (R3).

## Audit and events

- Each create, edit, pause, resume, delete and company-mark change writes an audit row with the event type and changed field names only (FR-046, R11).
- Each change sends a `channel_feeds` event to users who can access the feed's channel (FR-047). Event payloads follow the feed object above, minus credential fields.

## Feature level

Adding these endpoints is an API change. It requires an entry in the double-entry changelog (`.claude/rules/api-changelog.md`) and a bump of `API_FEATURE_LEVEL` in `version.py` (currently 526), and the endpoints must be documented in `zerver/openapi/zulip.yaml`.

## GA addition: OPML

Out of beta scope (spec Assumptions). Planned here so that the beta data model is sufficient:

- `GET /channel_feeds/export.opml` returns OPML 2.0 with one `outline` per feed, carrying name, address, channel name, topic, interval and auth type. Never credential values (FR-028, FR-041).
- `POST /channel_feeds/import` accepts an OPML file. Entries match channels by name. Unmatched entries go to the channel the administrator chose in the request. Entries that need credentials are created with `paused_reason = NEEDS_CREDENTIALS` (FR-043).
