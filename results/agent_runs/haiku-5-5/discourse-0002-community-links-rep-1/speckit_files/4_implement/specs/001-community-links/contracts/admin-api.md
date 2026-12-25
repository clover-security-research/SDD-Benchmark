# Contract: Staff and Bridge-Manager JSON API

**Feature**: `001-community-links` | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md)

Endpoints used by this site's own admin UI and category settings. Session-authenticated, with normal CSRF protection on state-changing requests (POST, PUT, DELETE). Authorization is decided in services through Guardian, not in controllers.

Base paths: `/admin/plugins/community-links/...` for administrators and `/community-links/...` for bridge managers.

## Permission model

| Action | Who | Guardian/service check |
|--------|-----|------------------------|
| Read link list, detail, activity | Site administrator | `guardian.is_admin?` |
| Invite, accept, rotate secret, remove link | Site administrator | `guardian.is_admin?` (FR-006) |
| Propose bridge | Bridge manager for the category, or administrator | Member of a category moderation group for the category, or admin (FR-007) |
| Accept, pause, resume, remove bridge | Bridge manager for the local category, or administrator | Same as propose (FR-013, FR-015) |
| Read a category's bridge panel | Bridge manager or administrator | Same as propose |
| Enable plugin (master switch) | Site administrator, via site settings | Requires `enable_category_group_moderation` (FR-049) |

Non-administrators receive `403` for every link action (User Story 1 scenario 6).

Every state change writes a staff action log entry (FR-051, see [../data-model.md](../data-model.md)).

---

## Administrator: links

### `GET /admin/plugins/community-links/links.json`

Lists all links (FR-004).

**Response `200`**:
```json
{
  "links": [
    {
      "id": 1,
      "partner_title": "Northwind Community",
      "partner_address": "https://community.northwind.example",
      "status": "active",
      "bridge_count": 2,
      "last_delivered_out_at": "2027-02-10T09:12:00Z",
      "last_delivered_in_at": "2027-02-10T09:14:30Z"
    }
  ]
}
```

The secret and secret status values are never included.

### `POST /admin/plugins/community-links/links.json` (invite)

Creates a pending link and returns the invite code once (User Story 1 scenario 1).

**Request**: `{ "partner_name": "Northwind Community" }`

**Response `201`**:
```json
{
  "link": { "id": 1, "status": "pending", "partner_title": "Northwind Community" },
  "invite_code": "<base64url of {address, token}, shown once>",
  "expires_at": "2027-03-01T12:00:00Z"
}
```

**Errors**: `422 link_limit_reached` (FR-003, message names the configured maximum).

### `POST /admin/plugins/community-links/links/preview.json`

Calls the partner's handshake preview with the pasted code. Returns partner details for confirmation without storing anything (User Story 1 scenario 2).

**Request**: `{ "invite_code": "<pasted code>" }`

**Response `200`**: `{ "title": "...", "base_address": "...", "logo_url": "...", "file_hosts": ["..."], "expires_at": "..." }`

**Errors**: `422 invalid_code`, `422 invite_used`, `422 invite_expired`, `422 partner_unreachable`.

### `POST /admin/plugins/community-links/links/accept.json`

Confirms and completes the handshake (FR-001, FR-002).

**Request**: `{ "invite_code": "<pasted code>" }`

**Response `201`**: `{ "link": { "id": 2, "status": "active", "partner_title": "..." } }`

The secret is stored and never returned.

### `POST /admin/plugins/community-links/links/:id/rotate-secret.json`

Rotates the secret (FR-005). The previous secret remains valid for 24 hours.

**Response `200`**: `{ "link": { "id": 1, "status": "active" }, "previous_secret_valid_until": "2027-02-11T09:00:00Z" }`

**Errors**: `422 link_not_active`.

### `DELETE /admin/plugins/community-links/links/:id.json`

Removes the link. Stops all bridges and outbound deliveries immediately, and sends the removal notice (FR-044, FR-045).

**Response `204`** (`head :no_content`, per `CLAUDE.md` HTTP rules).

---

## Administrator: activity

### `GET /admin/plugins/community-links/links/:id/activity.json`

Activity for one link (FR-052). Retention is 30 days (FR-053).

**Query**: `from=<date>&to=<date>` (defaults to the last 30 days)

**Response `200`**:
```json
{
  "per_day": [
    { "date": "2027-02-09", "outbound": 41, "inbound": 38, "failed": 1 }
  ],
  "median_delivery_seconds": 2.4,
  "failures": [
    { "id": 991, "direction": "outbound", "event": "post_created", "attempts": 6, "last_error": "partner returned 503", "queued_at": "...", "status": "failed" }
  ]
}
```

`last_error` is a short reason. It never contains a secret, signature, fingerprint or email address.

---

## Bridges

### `GET /community-links/categories/:category_id/bridges.json`

Bridge panel for a category, visible to its bridge managers and administrators.

**Response `200`**:
```json
{
  "can_manage": true,
  "bridges": [
    { "id": 5, "link_id": 1, "partner_title": "Northwind Community", "remote_category_name": "Support", "direction": "two_way", "status": "active", "paused_at": null }
  ],
  "available_links": [ { "id": 1, "partner_title": "Northwind Community" } ]
}
```

### `GET /community-links/links/:link_id/categories.json`

The partner's publicly visible categories (FR-009), from the cached partner profile. Used by the proposal form.

**Response `200`**: `{ "categories": [ { "key": "cat-456", "name": "Support › Billing", "parent_key": "cat-123", "bridgeable": true } ] }`

### `POST /community-links/categories/:category_id/bridges.json` (propose)

**Request**:
```json
{ "link_id": 1, "partner_category_key": "cat-456", "direction": "two_way" }
```

`direction` is one of `two_way` (default), `receive_only`, `send_only` (FR-010).

**Response `201`**: `{ "bridge": { "id": 5, "status": "proposed", "direction": "two_way" } }`

**Errors**: `403` not a bridge manager, `422 category_already_bridged`, `422 category_not_public`, `422 link_not_active`, `422 group_moderation_disabled`.

### `POST /community-links/bridges/:id/accept.json`

Accepts a bridge proposed by the partner (FR-008). Starts the initial backfill (FR-012).

**Response `200`**: `{ "bridge": { "id": 5, "status": "active" } }`

### `POST /community-links/bridges/:id/pause.json` and `/resume.json`

Pause or resume (FR-013, FR-014). Pausing does not discard queued deliveries.

**Response `200`**: `{ "bridge": { "id": 5, "status": "paused" | "active" } }`

**On resume**: queued deliveries older than 7 days are expired and the administrator is shown a notice that some changes were not sent (User Story 7 scenario 3).

### `DELETE /community-links/bridges/:id.json`

Removes the bridge (FR-015). Mirrored topics remain readable with a notice.

**Response `204`**.

---

## Staff action log

All actions above write `StaffActionLogger#log_custom` entries with the custom types listed in [../data-model.md](../data-model.md), recording the acting user, the time, and the link or bridge identifier. Partner titles are recorded. Secrets, fingerprints and email addresses are not.
