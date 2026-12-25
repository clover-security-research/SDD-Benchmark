# Contract: Admin and category-manager API (session-authenticated)

Ordinary Rails JSON controllers in the plugin. They are not part of the JSON:API Kit and do not touch it. All state changes use POST, PUT or DELETE with CSRF. Success with no data is `204`, creation is `201`. Errors use the standard Discourse `failed` JSON. All writes are service objects ([research R-19](../research.md)). Plugin enabled and `enable_category_group_moderation` required.

## Admin (admin only) — prefix `/admin/plugins/community-links`
| Method + path | Purpose | Notes |
|---|---|---|
| `GET /links` | list links: partner title, address, status, bridge count, last in/out delivery | FR-006 |
| `POST /links` | create an invitation `{partner_address, display_name}` | `201 {code, expires_at}`. The code is shown once (FR-003). `422` at the max links |
| `POST /links/preview` | `{code}` → partner title/logo/address and `announced_hosts` with private hosts flagged | stores nothing |
| `POST /links/accept` | `{code, approved_hosts:[host], match_by_email}` | `201`. Refused for used, expired or wrong codes |
| `PUT /links/:id` | `{match_by_email}`, `{approved_hosts}` | host approvals are staff-logged |
| `POST /links/:id/rotate_secret` | rotate, with the previous secret valid for 24 h | `204` |
| `DELETE /links/:id` | remove the link (immediate, signed notice sent) | `204` |
| `GET /activity` | per link: daily in/out counts, failures with `last_error`, median latency | FR-042. `?days=` ≤ 30 |

## Category managers — prefix `/community-links/categories/:category_id`
Allowed for admins and members of the category's moderation groups (`Guardian#can_manage_community_links_bridge?`).
| Method + path | Purpose |
|---|---|
| `GET /bridges` | bridges and incoming proposals for the category, plus the offered partner categories per active link |
| `POST /bridges` | propose `{link_id, remote_category_id, direction}` → `201` |
| `PUT /bridges/:id/accept` | accept an incoming proposal (`direction` may be set) → `204` |
| `PUT /bridges/:id/pause` / `PUT /bridges/:id/resume` | → `204` |
| `DELETE /bridges/:id` | remove → `204` |

## Serializer additions (for the client)
- Post: `community_links_via` `{partner_title, partner_url}` (null for purely local posts).
- Topic view: `community_links_retired` `{partner_title, until}` (read-only notice).
- User card: `community_links_remote` `{partner_title, profile_url}` for shadow users.
- Category: `community_links_can_manage` (boolean).
These attributes require updates to the corresponding frontend model `Fields` interfaces and type tests in the same change (per `CLAUDE.md`).

## Staff action log entries
`community_links_link_invited`, `_link_accepted`, `_link_removed`, `_secret_rotated`, `_host_approved`, `_bridge_proposed`, `_bridge_accepted`, `_bridge_paused`, `_bridge_removed` (FR-041).
