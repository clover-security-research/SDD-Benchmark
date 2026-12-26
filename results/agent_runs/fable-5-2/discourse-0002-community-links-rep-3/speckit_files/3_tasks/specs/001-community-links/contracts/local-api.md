# Contract: Local API (browser ↔ own site)

Endpoints used by the plugin's own UI. Session-authenticated, CSRF-protected, JSON. All return `404` when `community_links_enabled` is off. State-changing actions use `POST`/`PUT`/`DELETE`; `204` when nothing useful is returned, `201` with the resource on creation, `200` otherwise (repository HTTP conventions). Authorisation is enforced server-side with Guardian extensions (`user.guardian`), never by the UI alone.

**No response ever contains** a link secret, a link code after creation, a match key, or delivery failure reasons for non-admins.

## Admin — `/admin/plugins/discourse-community-links/…` (site admins only, FR-001)

| Method & path | Purpose | Notes |
|---|---|---|
| `GET links.json` | List links: partner title, address, handle, status, bridge count, last delivery each way, hosts awaiting approval (FR-067) | |
| `POST links/invite.json` | `{ partner_url, display_name, handle, acknowledge_private? }` → `201 { link, code }` | `code` appears in this response only. `422` at link limit, self-link, duplicate partner, private address without operator switch/acknowledgement. |
| `POST links/preview.json` | `{ partner_url, code }` → `200 { title, logo_url, base_url }` | Fetches partner details for the confirmation screen (FR-005). Does not consume the code. |
| `POST links/accept.json` | `{ partner_url, code, display_name, handle, confirmed: true }` → `201 { link }` | Link is `pending` until the handshake completes; UI polls `GET links/:id.json`. |
| `GET links/:id.json` | Link detail: hosts, bridges, partner moderators, identity-mismatch alert | |
| `DELETE links/:id.json` | Remove link → `204` | Ends all bridges immediately (FR-064). |
| `POST links/:id/rotate.json` | `{ immediate: bool }` → `204` | |
| `PUT links/:id/hosts/:host_id.json` | `{ status: "approved" | "rejected" }` → `200 { host }` | Approving a private host requires the operator switch (FR-014/015). |
| `GET links/:id/activity.json` | Deliveries per day each way, failures with reasons, typical delay, import failures (FR-068) | 30 days. |
| `PUT bridges/:id/included-categories.json` | `{ category_ids: [] }` → `200` | Restricted subcategories (FR-024). |
| `POST matches/:id/grant-moderation.json` | `{ group_id }` → `204` | Grants local rights to a matched partner moderator (FR-055). |
| `DELETE matches/:id.json` | Undo a confirmed match → `204` | |

Every action above that changes state writes a staff action log entry (FR-069).

## Bridge managers — `/community-links/…` (category group moderators who can see the category, and admins; FR-020)

| Method & path | Purpose | Notes |
|---|---|---|
| `GET categories/:category_id/bridge.json` | Current bridge / incoming proposal for the category, active links to choose from | `403` for non-managers. |
| `GET links/:link_id/partner-categories.json` | Categories the partner offers | Proxied from the partner's signed list. |
| `POST categories/:category_id/bridge.json` | `{ link_id, partner_category_ref, direction, confirmed: true }` → `201 { bridge }` | `confirmed` is required; the UI shows partner, partner category, direction and the visibility statement first (FR-023). `422` if the category (or an ancestor/descendant in scope) already has a bridge. |
| `POST bridges/:id/accept.json` | `{ confirmed: true }` → `200 { bridge }` | Triggers backfill; admins are notified (FR-028). |
| `POST bridges/:id/pause.json`, `POST bridges/:id/resume.json` | → `200 { bridge }` | |
| `DELETE bridges/:id.json` | → `204` | |
| `PUT categories/:category_id/offer.json` | `{ link_id, offered: bool }` → `204` | Offer a restricted category to a partner (FR-022). |

## Members — `/community-links/matches…` (the signed-in account holder only)

| Method & path | Purpose |
|---|---|
| `GET matches.json` | The user's own matches and their state. |
| `POST matches/:id/confirm.json` → `200 { match }` | Past and future mirrored posts move to the local account (FR-050). |
| `POST matches/:id/decline.json` → `204` | Never asked again (FR-051). |
| `DELETE matches/:id.json` → `204` | Undo a confirmed match. |

## Serializer additions (data sent with existing payloads)

| Where | Field | Shown as |
|---|---|---|
| Post | `community_link: { partner_title, kind: "from" | "via" }` | Badge on mirrored posts (FR-049). |
| Topic view | `community_link_notice: { partner_title, ended_at }` | "This conversation was shared with … until …" (FR-065). |
| User card / profile | `community_link_member: { partner_title, profile_url }` | "Member of …"; URL built from the stored link address. |
| Category (for managers) | `community_link_bridge: { status, partner_title, direction }` | Category settings section. |
| Topic move result | `community_link_move: "still_shared" | "sharing_stopped"` | Tells the mover which applies (FR-033). |

Frontend model `Fields` interfaces and type tests are updated in the same change as each serializer addition (repository rule "Model types follow the server").
