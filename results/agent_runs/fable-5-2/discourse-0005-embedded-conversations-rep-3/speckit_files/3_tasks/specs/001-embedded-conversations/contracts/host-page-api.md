# Contract: Host Page, Admin and Link Confirmation Endpoints

**Audience**: the forum's Ember application. Standard session-authenticated endpoints with the forum's normal CSRF protection.

## Authorisation

| Caller | Host page endpoints | Admin host endpoints |
|---|---|---|
| Admin | All hosts | Yes |
| Current member of the host's team group | That host only | No |
| Anyone else, including a member of another host's team and moderators | `404`, identical to a host that does not exist | `404` (existing admin constraint) |
| Feature switched off | `404` for everyone | Existing behaviour; new fields are ignored |

Membership is checked on every request.

## Host page

### `GET /embedding/hosts.json`

The hosts the caller may manage.

```json
{ "hosts": [ { "id": 7, "host": "news.example.com", "commenting_enabled": true } ] }
```

### `GET /embedding/hosts/:id.json`

```json
{
  "host": {
    "id": 7,
    "host": "news.example.com",
    "commenting_enabled": true,
    "sign_in_url": "https://news.example.com/login",
    "feed_url": "https://news.example.com/culture/feed.xml",
    "feed_supported": true,
    "team_category_id": 12,
    "team_category_valid": true,
    "effective_category_id": 12,
    "selectable_category_ids": [12, 15],
    "intranet": false,
    "sign_in_key": { "present": true, "prefix": "a41f", "created_at": "…", "previous_expires_at": null },
    "feed_check": {
      "checked_at": "…", "outcome": "ok", "http_status": 200,
      "entry_count": 20, "imported_count": 1, "updated_count": 0,
      "response_excerpt": "<?xml version=…", "next_check_at": "…"
    }
  }
}
```

- `selectable_category_ids`: categories an admin made available to the host **and** in which the caller may create topics.
- `sign_in_key` never contains the key or anything it can be derived from.
- `response_excerpt` is at most 2,000 characters and the client renders it as text.
- `intranet` is read-only here.

### `PUT /embedding/hosts/:id.json`

Accepts exactly: `commenting_enabled`, `sign_in_url`, `feed_url`, `team_category_id`. Any other field makes the request fail with `400`; in particular `host`, `team_group_id`, `intranet`, `available_category_ids` and `category_id`.

| Field | Rule | Failure |
|---|---|---|
| `sign_in_url` | http or https, no credentials, at most 2,000 characters, or blank | `422` |
| `feed_url` | http or https, no credentials, on the host's own address, or blank | `422` |
| `team_category_id` | In `selectable_category_ids`, or blank | `422` |

Success: `200` with the host payload above. Logged as `embeddable_host_settings_change` with the names of the changed fields. Changing the category affects only articles imported afterwards.

### `POST /embedding/hosts/:id/sign_in_key.json`

Generates the key, or rotates it when one exists.

`201`:

```json
{ "key": "<shown once>", "prefix": "a41f", "previous_expires_at": "<one hour ahead, when rotating>" }
```

This response is the only time the key leaves the server. Logged as `…_sign_in_key_generate` or `…_sign_in_key_rotate`, without the value. Rate limited per user.

### `DELETE /embedding/hosts/:id/sign_in_key.json`

Revokes at once: current and previous keys stop being accepted and all of the host's embed sessions end. `204`. Logged as `…_sign_in_key_revoke`.

### `GET /embedding/hosts/:id/stats.json`

Aggregates for the last 30 days, limited to articles the caller can read.

```json
{
  "period_days": 30,
  "totals": { "comments": 412, "commenters": 96, "readers_signed_in": 1830, "continued_to_forum_share": 0.07 },
  "articles": [ { "topic_id": 991, "title": "…", "url": "…", "comments": 40 } ]
}
```

`articles` holds at most the 50 most-commented articles. No per-reader data.

### `GET /embedding/hosts/:id/commenters.csv`

Query: `from`, `to` (dates; default the last 30 days; at most 366 days apart).

A CSV download with exactly these columns:

| Column | Content |
|---|---|
| `username` | |
| `name` | Blank when the site does not show names. |
| `reader_ids` | The reader ids linked to **this** host through confirmed links, separated by `;`. Blank when none. |
| `comment_count` | Comments on this host's articles in the period. |
| `last_comment_at` | ISO 8601. |

One row per account that commented on this host's articles in the period, limited to articles the caller can read. No email address, IP address or any other column. Cells starting with `=`, `+`, `-` or `@` are prefixed so spreadsheets do not treat them as formulas. Logged as `embeddable_host_commenter_list_download`. Rate limited per user.

## Admin host endpoints (existing, extended)

`POST /admin/embeddable_hosts.json` and `PUT /admin/embeddable_hosts/:id.json` additionally accept:

| Field | Rule |
|---|---|
| `team_group_id` | A non-automatic group, or blank to remove the team. A change is logged as `embeddable_host_team_change`. |
| `available_category_ids` | List of category ids. |
| `intranet` | Accepted only when the operator permits intranet hosts; otherwise `422`. |
| `commenting_enabled`, `sign_in_url`, `feed_url`, `team_category_id` | Same rules as on the host page. |

The serialized host gains the same fields. The embedding payload gains `intranet_hosts_permitted`.

## Link confirmation

### `GET /embedding/link/:ticket.json`

Requires a signed-in forum session. Does not consume the ticket.

| Situation | Response |
|---|---|
| Ticket valid and the signed-in account is the link's account | `200` `{ "host": "news.example.com", "requires_session_confirmation": true }` |
| Ticket valid, signed in as a different account | `200` `{ "host": "news.example.com", "wrong_account": true }` — nothing about the target account |
| Ticket unknown, used or expired | `404` |

### `POST /embedding/link/:ticket/confirm.json`

Requires the signed-in account to be the link's account and a freshly confirmed session (the forum's existing confirm-session flow). Consumes the ticket and marks the link confirmed. `204`. Otherwise `403`.

## Member's own links

### `GET /u/:username/embed-reader-links.json`

For the member and admins: `{ "links": [ { "id": 3, "host": "news.example.com", "status": "confirmed", "confirmed_at": "…" } ] }`. The reader id is not included.

### `DELETE /u/:username/embed-reader-links/:id.json`

Removes the link. The reader is a visitor on that host from their next action. `204`.

## Current user payload

`can_manage_embedding_hosts: true` is present when the feature is on and the user is an admin of a site with hosts or a member of at least one host's team. It controls the **Embedding** entry in the user menu.
