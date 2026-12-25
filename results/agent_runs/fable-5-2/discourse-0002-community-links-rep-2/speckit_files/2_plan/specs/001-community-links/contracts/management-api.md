# Contract: Management API (browser ⇄ own site)

**Feature**: `001-community-links` | See [research.md](../research.md) R10, R12, R13 and [data-model.md](../data-model.md).

JSON endpoints used by the plugin's own frontend. Standard Discourse session authentication and CSRF protection apply. State changes use `POST`/`PUT`/`DELETE`. Each action is a thin controller calling one `Service::Base` service; authorisation is a service policy backed by a Guardian method. Response codes follow `CLAUDE.md` → HTTP Response Codes.

Errors use the standard Discourse shape (`{ "errors": [...] }`): `403` when not allowed, `404` when the record is not visible to the caller, `422` for validation failures.

## Guardian methods (plugin extension)

| Method | True for |
|---|---|
| `can_administer_community_links?` | Site admins |
| `can_manage_community_bridge?(category)` | Site admins; members of the category's moderation groups **excluding partner-moderators groups**, when `enable_category_group_moderation` is on |
| `can_decide_community_pairing?(pairing)` | The pairing's own user, in an interactive session (not an API key) |
| `can_remove_community_pairing?(pairing)` | The pairing's own user; site admins |

No serializer in this API ever includes a link secret, pairing key, invitation token (after creation), member email address or pairing tag.

## 1. Links — site admins only (`/admin/plugins/discourse-community-links/…`)

| Method & path | Purpose | Success |
|---|---|---|
| `GET links.json` | List links: `id`, `display_name`, `handle`, `partner_title`, `partner_base_url`, `status`, `bridges_count`, `last_delivery_out_at`, `last_delivery_in_at`, `pending_host_approvals` (FR-006) | `200` |
| `POST links/invitations.json` | Body `partner_base_url`, `display_name`. Creates a pending link and returns `link` plus `code` — the only time the code is returned (FR-001) | `201` |
| `POST links/acceptances/preview.json` | Body `code`. Fetches the inviter's manifest and returns `title`, `logo_url`, `base_url`, and whether a host approval is needed. Stores nothing as active (FR-002) | `200` |
| `POST links/acceptances.json` | Body `code`, `display_name`, `confirmed: true`. Starts the handshake; returns the pending link | `201` |
| `GET links/:id.json` | Link detail incl. host approvals | `200` |
| `PUT links/:id.json` | `display_name`; `handle` only while no remote author exists | `200` |
| `POST links/:id/rotate-secret.json` | Rotate (FR-007) | `204` |
| `DELETE links/:id.json` | Remove link (FR-059). Requires `confirmed: true`; the UI explains that replies in transit are lost | `204` |
| `PUT links/:id/hosts/:host.json` | Body `status: approved \| revoked`, `allow_plain_http`. Response and confirmation dialog show the resolved addresses (FR-053) | `200` |
| `GET links/:id/activity.json` | Per-day counts in/out, failures with latest error, refusals by reason, throttling, pairing evaluations, median latency, 30 days (FR-065) | `200` |
| `GET bridges.json` | All bridges on the site (FR-019) | `200` |
| `DELETE bridges/:id.json` | Remove any bridge | `204` |
| `POST bridges/:id/moderator-blocks.json` | Body `remote_author_id`. Remove from partner-moderators group and block (FR-046) | `201` |
| `DELETE bridges/:id/moderator-blocks/:block_id.json` | Unblock | `204` |
| `DELETE pairings/:id.json` | Remove a member's pairing (FR-039) | `204` |

Failure cases that must be distinguishable in the UI: link cap reached; invalid/expired/used code (one message); partner unreachable; partner host needs private-network approval; private-network reach disabled by the operator.

## 2. Bridges — bridge managers (`/community-links/categories/:category_id/…`)

Every action first loads the category and checks `can_manage_community_bridge?(category)`; a user who cannot see the category gets `404`.

| Method & path | Purpose | Success |
|---|---|---|
| `GET bridges.json` | Bridges and incoming proposals for this category, active links to choose from, whether the category is restricted and its audience (group names). Nothing else about the category (FR-014) | `200` |
| `GET links/:link_id/offered-categories.json` | Partner's offered categories for that link, fetched server-side (FR-011) | `200` |
| `POST bridges.json` | Propose: `link_id`, `remote_category_id`, `direction`, `audience_confirmed` (FR-011, FR-015) | `201` |
| `POST bridges/:id/accept.json` | Accept an incoming proposal: `audience_confirmed` (FR-012, FR-015) | `200` |
| `POST bridges/:id/decline.json` | Decline | `204` |
| `POST bridges/:id/pause.json` / `resume.json` | (FR-018) | `200` |
| `DELETE bridges/:id.json` | Remove (FR-019) | `204` |
| `PUT offered.json` | Body `link_id`, `offered: true \| false`. Offer this restricted category to that link (FR-013); logged | `200` |

Rules enforced server-side: the link must be `active`; the bridge must belong to `:category_id`; `audience_confirmed` must be `true` when either side is restricted (`422` otherwise); one non-removed bridge per (link, category).

## 3. Pairing — the member (`/community-links/pairings/…`)

| Method & path | Purpose | Success |
|---|---|---|
| `GET pairings.json` | Current user's invitations and pairings: partner title, remote username and name, partner profile URL, sample mirrored post, status | `200` |
| `POST pairings/:id/confirm.json` | Owner confirms (FR-038). Refused for API-key requests and for admins acting on another user | `200` |
| `POST pairings/:id/decline.json` | Owner declines; not asked again (FR-039) | `204` |
| `DELETE pairings/:id.json` | Owner removes a confirmed pairing | `204` |

## 4. Additions to existing serializers (`add_to_serializer`)

| Serializer | Attribute | Content |
|---|---|---|
| Post | `community_link` (only for mirrored posts) | `{ partner_title, kind: "remote" \| "paired" }` (FR-041) |
| User card / user | `community_link_member` (only for shadow accounts) | `{ partner_title, profile_url }` — URL built server-side from the link's stored address (FR-037) |
| Topic view | `community_link_share` (only for shared topics) | `{ partner_title, state, ended_at }` (FR-061) |
| Current user | `can_manage_any_community_bridge`, `pending_community_pairings_count` | For navigation |

When an attribute changes what the server sends for a typed frontend model, update that model's `Fields` interface and type test in the same change (`CLAUDE.md` → Comments & Types).

## 5. Staff action log entries (FR-064)

`community_links_link_invited`, `…_link_accepted`, `…_link_removed`, `…_secret_rotated`, `…_host_approved`, `…_host_revoked`, `…_bridge_proposed`, `…_bridge_accepted`, `…_bridge_paused`, `…_bridge_resumed`, `…_bridge_removed`, `…_restricted_category_offered`, `…_partner_moderator_blocked`. Details include link/bridge/category names; never secrets or codes.
