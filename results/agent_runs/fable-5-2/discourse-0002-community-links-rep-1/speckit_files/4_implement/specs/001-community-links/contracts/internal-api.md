# Contract: Browser-facing endpoints and UI surfaces

**Feature**: `001-community-links` | Audience: the plugin's own frontend. These are ordinary session-authenticated, CSRF-protected Discourse endpoints. Each action is a thin controller over a `Service::Base` service; errors use the standard Discourse JSON error shape. All return `404` when the plugin is disabled.

Status codes follow the repository rules: `201` with the resource on create, `200` with the resource when the client needs the changed data, `204` for actions with nothing to return.

## 1. Admin endpoints (site admins only — FR-010)

Base path: `/admin/plugins/discourse-community-links`

| Method and path | Purpose | Success |
|---|---|---|
| `GET /links.json` | List links (FR-008). | `200 { "links": [Link] }` |
| `POST /links.json` | Invite. Params: `partner_url`, `partner_title`, `handle?`, `allow_private_network?`. | `201 { "link": Link, "link_code": "cl1...." }` — the only response that ever contains the code. |
| `POST /links/preview.json` | Decode a pasted code and fetch the inviter's manifest. Params: `link_code`, `allow_private_network?`. Stores nothing. | `200 { "partner": { "title", "base_url", "logo_url", "suggested_handle" } }`; `422` with `private_network_required` and the host when the address is private and not yet allowed. |
| `POST /links/accept.json` | Confirm and run the handshake. Params: `link_code`, `handle?`, `allow_private_network?`. | `201 { "link": Link }` |
| `GET /links/:id.json` | Link detail incl. hosts and bridges. | `200 { "link": Link, "hosts": [Host], "bridges": [Bridge] }` |
| `DELETE /links/:id.json` | Remove the link (FR-058). | `204` |
| `POST /links/:id/rotate-secret.json` | Rotate (FR-009). | `204` |
| `PUT /links/:id/hosts/:host_id.json` | Approve / revoke private-network access for one host. Params: `private_network_approved`. | `200 { "host": Host }` |
| `GET /activity.json` | Activity view (FR-064). Params: `link_id?`, `days?` (default 30, max 30). | `200 { "links": [LinkActivity] }` |
| `GET /stats.json` | FR-065 measures. | `200 { "stats": { ... } }` |

`Link`: `id`, `partner_title`, `partner_base_url`, `partner_logo_url`, `handle`, `status` (`pending|active|removed`), `role`, `bridges_count`, `last_delivery_in_at`, `last_delivery_out_at`, `invitation_expires_at`, `activated_at`, `removed_at`. Never any secret or code.

`Host`: `id`, `host`, `kind`, `announced`, `private_network_approved`, `resolves_to_private` (computed at read time).

`LinkActivity`: `link_id`, `days: [ { "date", "in", "out", "failed" } ]`, `median_delay_seconds`, `failures: [ { "delivery_id", "kind", "direction", "last_error", "attempts", "queued_at" } ]` (most recent 50).

Errors to cover: link maximum reached; invalid/used/expired code (one message); partner identity mismatch, own site, or already linked; group moderation not enabled; non-admin → `403`/`404` as core does for admin routes.

## 2. Category bridge endpoints (bridge managers — FR-011, FR-012)

Base path: `/community-links`. Authorisation: `guardian.can_manage_community_link_bridges?(category)` (admin, or member of a moderation group of the category that is not a partner-mods group). Others get `403`.

| Method and path | Purpose | Success |
|---|---|---|
| `GET /categories/:category_id/bridge.json` | Current state for the category: its bridge or incoming proposal (with direction), whether it is covered by an ancestor's bridge, and the active links to choose from. | `200 { "bridge": Bridge \| null, "covered_by": Bridge \| null, "links": [ { "id", "partner_title" } ] }` |
| `GET /links/:link_id/partner-categories.json` | Partner's offered categories, fetched live. | `200 { "categories": [ { "id", "name", "parent_id", "bridged" } ] }` |
| `POST /categories/:category_id/bridge.json` | Propose. Params: `link_id`, `partner_category_id`, `direction` (default `two_way`). | `201 { "bridge": Bridge }` |
| `POST /bridges/:id/accept.json` | Accept an incoming proposal. | `200 { "bridge": Bridge }` |
| `POST /bridges/:id/decline.json` | Decline an incoming proposal / withdraw own. | `204` |
| `POST /bridges/:id/pause.json` | Pause. | `200 { "bridge": Bridge }` |
| `POST /bridges/:id/resume.json` | Resume. | `200 { "bridge": Bridge }` |
| `DELETE /bridges/:id.json` | Remove. | `204` |

`Bridge`: `id`, `link_id`, `partner_title`, `category_id`, `partner_category_id`, `partner_category_name`, `direction` (`two_way|receive_only|send_only`, from our side), `status` (`proposed|active|paused|removed`), `proposed_by_us`, `paused_by_us`, `paused_by_partner`, `accepted_at`, `removed_at`, `held_deliveries_count`.

Errors to cover: category already in a bridged tree (FR-016); link not active; partner unreachable; partner refused; wrong state for the action.

## 3. Additions to existing serializers

Added with `add_to_serializer`, only when the plugin is enabled and only when there is something to show.

| Serializer | Attribute | Shape | Used for |
|---|---|---|---|
| Post | `community_link` | `{ "partner_title", "origin_url" }` on mirrored posts | "via <partner title>" badge (FR-037) |
| Topic view | `community_link_share` | `{ "partner_title", "active": bool, "ended_at" }` | "Shared with …" marker and "was shared with … until <date>" notice (FR-060, research R5) |
| User card / user | `community_link_member` | `{ "partner_title", "profile_url" }` for shadow users | "Member of <partner title>" (FR-034) |
| Category (edit / detail) | `can_manage_community_link_bridges` | bool | Show the tab / button |

If any of these models has a typed `Fields` interface in the frontend, its interface and type test are updated in the same change.

## 4. UI surfaces

| Surface | Where | Notes |
|---|---|---|
| Admin: Links, Activity, Settings tabs | `/admin/plugins/discourse-community-links/...` | Link list table, invite form, accept form with preview step, link detail (hosts, bridges, rotate, remove), one-time code modal. |
| Enable banner | Admin plugin page | Shown when `enable_category_group_moderation` is off; button switches it on (FR-062). |
| Category bridge panel | Edit-category tab `community-links` and route `/community-links/category/:category_id` | Same component; link picker, partner category picker, direction (two-way preselected), proposal accept/decline, pause/resume/remove. |
| Post badge | `post-meta-data-poster-name` outlet | Icon + "via <partner title>", links to the original. |
| User card line | `user-card-after-metadata` outlet | "Member of <partner title>" + profile link. |
| Topic notice | `topic-above-post-stream` outlet | Active: "Shared with <partner title>". Ended: "This conversation was shared with <partner title> until <date>". |

## 5. Staff action log custom types (FR-063)

`community_links_link_invited`, `community_links_link_accepted`, `community_links_link_removed`, `community_links_secret_rotated`, `community_links_bridge_proposed`, `community_links_bridge_accepted`, `community_links_bridge_paused`, `community_links_bridge_resumed`, `community_links_bridge_removed`, plus system-authored `community_links_upload_hosts_changed`, `community_links_host_private_access_changed`, `community_links_partner_mod_added`, `community_links_partner_mod_removed`. Details never include secrets or codes.
