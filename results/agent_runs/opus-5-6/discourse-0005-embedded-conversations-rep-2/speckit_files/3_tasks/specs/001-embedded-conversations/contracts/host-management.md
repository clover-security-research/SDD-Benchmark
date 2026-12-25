# Contract: Host Management

## Access

| Action | Host team | Admin | Others, including moderators |
|---|---|---|---|
| View the host page, change its settings, manage keys, see reports, download commenters | Own hosts | All hosts | 404 |
| Create or delete a host; change address rules, team or approved internal names | No | Yes | No |

Membership is checked on every request. Refusals are 404 with no host details. All routes return 404 while the feature is off.

## Host page endpoints

### `GET /embedding.json`

`{ "hosts": [{ "id": 12, "host": "news.example.com", "allowed_paths": "/politics/.*" }] }`

### `GET /embedding/:id.json`

```json
{
  "host": {
    "id": 12,
    "host": "news.example.com",
    "allowed_paths": "/politics/.*",
    "issuer": "embed-host-12",
    "commenting_enabled": true,
    "sign_in_url": "https://news.example.com/login",
    "feed_url": "https://news.example.com/politics.rss",
    "category_id": 8,
    "category_status": "ok",
    "intranet": { "approved": false, "enabled": false },
    "key": {
      "exists": true,
      "created_at": "2027-02-15T09:00:00Z",
      "previous_expires_at": null,
      "readable": true,
      "rotation_advised": false
    },
    "feed_check": {
      "checked_at": "2027-02-15T09:15:00Z",
      "outcome": "ok",
      "response_status": 200,
      "entry_count": 40,
      "response_excerpt": "<?xml version=…"
    }
  },
  "categories": [{ "id": 8, "name": "Politics" }]
}
```

- `category_status` is `ok`, `not_readable` or `missing`.
- `categories` lists those where the team's group may create topics. Admins get all.
- `response_excerpt` is shown as text only. For a blocked fetch, `outcome` is `blocked` and status and excerpt are null.
- Approved internal names are shown to admins only.

### `PUT /embedding/:id.json`

Accepts `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id` and `intranet_enabled`. Any other field, including `team_group_id` and `intranet_host_names`, is ignored. Returns 200 with the host, or 422 with errors. The category is checked against the team's group again when saving.

### `POST /embedding/:id/key.json`

Body: `{ "revoke_existing": false }`. Returns 201 with `{ "key": "…64 characters…", "issuer": "embed-host-12" }`. This is the only response that ever contains a key.

- Default: the previous key works for one more hour; signed-in readers continue.
- `revoke_existing: true`: all previous keys and embed sign-ins end immediately.

### `GET /embedding/:id/report.json`

Last 30 days: `totals` (`comments`, `commenters`, `readers_signed_in`, `continued_share`) and `articles`, a list of `title`, `url` and `comments_count`, 50 per page. An article the viewer cannot read counts in the totals but is not listed.

### `GET /embedding/:id/commenters.csv?from=YYYY-MM-DD&to=YYYY-MM-DD`

At most 366 days. Dates are inclusive, in UTC.

| Column | Content |
|---|---|
| `username` | |
| `name` | Column present only when `enable_names` is on |
| `avatar_url` | Absolute address |
| `external_id` | The reader's id on **this** host; blank otherwise. Several ids are separated by `;` |
| `comments_count` | Visible comments on this host's articles in the period, excluding the article post |
| `last_commented_at` | ISO 8601, UTC |

One row per account, sorted by username. Only links in state `provisional` or `confirmed` give an `external_id`. Cells that a spreadsheet could read as a formula are prefixed with an apostrophe. The download is logged with the host and period before the file is sent.

## Admin endpoints (existing, extended)

`POST` and `PUT /admin/embeddable_hosts` also accept:

- `team_group_id`: automatic groups and groups with free joining are refused with 422. The form warns before saving that changing or removing a team revokes the host's keys and sign-ins.
- `intranet_host_names`: refused with 422 when the operator has disabled intranet hosts.

## Interface

- User menu, profile tab: **Embedding**, shown only to members of a host team. It lists their hosts.
- `/embedding` lists hosts. `/embedding/:id` shows settings, key, feed status and reports.
- The key appears once in a dialog with a copy button and a warning that it cannot be shown again.
- A notice asks remaining members to rotate the key when someone has left the team since it was generated.
