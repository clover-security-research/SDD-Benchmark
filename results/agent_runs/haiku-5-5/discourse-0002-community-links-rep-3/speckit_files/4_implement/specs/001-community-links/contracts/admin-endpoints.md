# Contract: Staff endpoints

**Audience**: this site's staff, from the admin UI and staff API clients.
**Base path**: `/community-links` (JSON, prefixed `/community-links/admin/` where staff-only).
**Authorisation**: links and invitations are admin-only (FR-006). Bridge proposals are open to bridge managers, meaning category moderators or admins (FR-008). Bridge pause and removal are open to bridge managers (FR-013, FR-014). Every state change is written to the staff action log (FR-048).
**Status codes**: `201` for creation, `204` for removal with no body, `200` with a body for other actions (CLAUDE.md).

---

## Feature and settings

| Method | Path | Notes |
|---|---|---|
| `GET` | `/community-links/admin/status.json` | Returns whether the feature is enabled, and whether the category-group-moderation prerequisite (FR-045) is met. |

The enabling switch is the site setting `community_links_enabled` (FR-044). Enabling it when category-group moderation is off returns `422` with the reason, so the admin UI can ask the admin to turn it on (FR-045).

---

## Links

| Method | Path | Status | Notes |
|---|---|---|---|
| `GET` | `/community-links/admin/links.json` | `200` | FR-004: title, base address, status, bridge count, last successful delivery each way |
| `POST` | `/community-links/admin/invitations` | `201` | FR-001. Body: none. Returns the code **once**; never returned again. |
| `POST` | `/community-links/admin/links/preview` | `200` | Body: `{ "base_url": "…" }`. Fetches the manifest so the accepting admin can see title, logo and address (FR-002). Refuses on protocol mismatch (FR-007). |
| `POST` | `/community-links/admin/links` | `201` | Body: `{ "base_url", "code" }`. Redeems the invitation (see `partner-protocol.md` §2). Refused at the link maximum (FR-003). |
| `POST` | `/community-links/admin/links/:id/rotate-secret` | `200` | FR-005. Returns `{ "rotated_at" }`. The previous secret remains valid for 24 hours. |
| `GET` | `/community-links/admin/links/:id/activity.json` | `200` | FR-047: deliveries in and out per day, failures with last error, median delivery time |
| `DELETE` | `/community-links/admin/links/:id` | `204` | Either admin. Stops all bridges now and sends the removal notice (US7 s4). |

Links are never created or accepted by a non-admin (FR-006), so these routes require admin, not bridge manager.

---

## Bridges

| Method | Path | Status | Notes |
|---|---|---|---|
| `GET` | `/community-links/admin/links/:id/offered-categories.json` | `200` | Partner categories visible to everyone (FR-009). Restricted categories are absent. |
| `GET` | `/community-links/admin/bridges.json` | `200` | Filter by `status`, by link, or to the caller's own categories for bridge managers |
| `POST` | `/community-links/admin/bridges` | `201` | Body: `{ "link_id", "local_category_id", "remote_category_id", "direction" }`. `direction` is one of `two_way` (default), `receive_only`, `send_only` (FR-010). Refused if the caller does not moderate `local_category_id` (US2 s5), or if the category tree overlaps another bridge (FR-015). |
| `POST` | `/community-links/admin/bridges/:id/accept` | `200` | Local acceptance. Activates the bridge once the partner has also accepted (FR-011). |
| `POST` | `/community-links/admin/bridges/:id/pause` | `200` | FR-013 |
| `POST` | `/community-links/admin/bridges/:id/resume` | `200` | Delivers held activity in order (US7 s2). Held activity older than 7 days has already been dropped. |
| `DELETE` | `/community-links/admin/bridges/:id` | `204` | FR-014. Gives mirrored topics the removal notice (A-9). |

**Refusals** return `403` with a reason when the caller is not a bridge manager of the category (US2 s5), and `422` for an overlapping tree or a restricted category (FR-015, FR-009). Both messages are shown in the admin UI.

---

## Moderation and review

Moderator actions on mirrored content use the existing core endpoints (close, pin, unlist, delete, recover, flag). The plugin does not add parallel routes. The effect is mirrored by the delivery operations (`delivery-api.md`).

Partner moderators act from this site through the partner-moderators group, which grants only what category moderation already grants (FR-031, US5 s4). They use the core endpoints and need no separate route.

---

## Errors

Every error response uses the core shape `{ "errors": [ "…" ] }`, with a clear message the admin UI can show as-is (US1 s3, US1 s4).
