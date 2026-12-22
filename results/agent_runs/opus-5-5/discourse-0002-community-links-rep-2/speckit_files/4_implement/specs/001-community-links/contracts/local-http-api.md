# Contract: Local HTTP API (this site's UI ↔ server)

These are conventional Discourse JSON endpoints used by the plugin's Ember UI. They use a session and are CSRF-protected. Every handler calls a `Service::Base` service (see the [data-model service map](../data-model.md#service-map-business-logic-servicebase)). Authorisation goes through Guardian extensions:
- `can_manage_community_links?`: site admin only (FR-001).
- `can_manage_bridge?(category)`: site admin, or a member of one of the category's moderation groups (FR-007). Category moderators are **not** link managers.

Errors use Discourse's standard `failed_json` shape with translated messages. When the plugin is disabled, all routes return `404`. The JSON:API Kit is not used (research R-12).

## Admin (mounted under `/admin/plugins/discourse-community-links`)

| Method & path | Body / params | Success | Notes |
|---|---|---|---|
| `GET /links.json` | — | `200 {links: [LinkSummary]}` | FR-005 fields |
| `POST /links.json` (invite) | `{base_url, title, handle?}` | `201 {link: LinkSummary, code: "clk1.…"}` | The code is returned once and never again |
| `POST /links/preview.json` | `{code}` | `200 {partner: {title, base_url, logo_url, site_id, protocol_version}}` | No persistence |
| `POST /links/accept.json` | `{code, handle}` | `201 {link: LinkSummary}` | Runs the handshake and confirmation |
| `GET /links/:id.json` | — | `200 {link: LinkDetail}` | Bridges, hosts, approvals, handle |
| `POST /links/:id/rotate-secret.json` | — | `204` | |
| `DELETE /links/:id.json` | — | `204` | FR-042 cascade |
| `PUT /links/:id/private-hosts/:hostname.json` | `{status: "approved"\|"revoked", allow_http: bool}` | `200 {private_host: PrivateHost}` | FR-040; staff-logged |
| `GET /activity.json` | `?link_id&days=1..30` | `200 {links: [LinkActivity]}` | FR-046 |
| `GET /links/:id/deliveries.json` | `?status&direction&before_id` | `200 {deliveries: [DeliverySummary]}` | Paginated, 50 per page; no payload bodies |

`LinkSummary`: `{id, uuid, partner_title, partner_base_url, partner_logo_url, handle, status, bridge_count, last_success_in_at, last_success_out_at, pending_private_host_count}`. It **never** includes secrets, digests or keys.

`LinkActivity`: `{link_id, days: [{date, in_count, out_count, failed_count, dropped_count}], recent_failures: [{event, direction, last_error, at}], median_latency_ms}`.

## Bridge managers (mounted under `/community-links`)

| Method & path | Body / params | Success | Guardian |
|---|---|---|---|
| `GET /categories/:category_id/bridges.json` | — | `200 {bridges: [Bridge], links: [{id, partner_title}]}` | `can_manage_bridge?` |
| `GET /links/:link_id/partner-categories.json` | — | `200 {categories: [...]}` (signed fetch from the partner, cached 5 min) | any bridge manager |
| `POST /bridges.json` | `{link_id, category_id, partner_category_id, direction}` | `201 {bridge: Bridge}` | `can_manage_bridge?(category)` |
| `PUT /bridges/:id/accept.json` | — | `200 {bridge}` | same |
| `PUT /bridges/:id/pause.json` / `resume.json` | — | `200 {bridge}` | same |
| `DELETE /bridges/:id.json` | — | `204` | same; admins can remove any bridge |
| `POST /bridges/:id/included-categories.json` | `{category_id}` | `201` | same, on the subcategory too |
| `DELETE /bridges/:id/included-categories/:category_id.json` | — | `204` | same |
| `GET /bridges/:id/partner-mod-requests.json` | — | `200 {requests: [...]}` | same |
| `PUT /partner-mod-requests/:id.json` | `{decision: "approve"\|"decline"}` | `200 {request}` | same |

`Bridge`: `{id, uuid, link_id, partner_title, category_id, partner_category_name, direction, status, paused_by, accepted_at, ended_at, included_category_ids, partner_mods_group_name}`.

## Users (mounted under `/community-links`)

| Method & path | Body | Success | Notes |
|---|---|---|---|
| `GET /account-links.json` | — | `200 {links: [{link_id, partner_title, status, remote_username, suggest_by_email, suggested?}]}` | Own account only |
| `POST /account-links.json` | `{link_id}` | `201 {redirect_url}` | Starts the two-sided flow (research R-08); rate-limited 5/hour per user |
| `DELETE /account-links/:link_id.json` | — | `204` | Revoke |
| `PUT /account-links/:link_id/suggestions.json` | `{suggest_by_email: bool}` | `204` | FR-031 opt-in |
| `GET /account-links/confirm` (HTML) + `POST /account-links/confirm.json` | `{link, challenge, local_username}` | `200 {redirect_url}` | The partner-side confirmation page; requires login |

## Serializer additions (read paths)

| Serializer | Field | Condition |
|---|---|---|
| `PostSerializer` | `community_links_via: {partner_title, partner_profile_url?}` | The post has a `mirrored_posts` row with `origin: partner`; preloaded per topic view (no N+1) |
| `TopicViewSerializer` | `community_links_shared: {partner_title, ended_at?}` | The topic has a `mirrored_topics` row |
| `UserCardSerializer` / `UserSerializer` | `community_links_member_of: {partner_title, profile_url}` | The user is a shadow user |
| `CategorySerializer` (edit only) | `community_links_can_manage_bridges` | `can_manage_bridge?` |

When these fields change, the matching frontend model `Fields` interfaces and type tests are updated in the same change (CLAUDE.md "Model types follow the server").
