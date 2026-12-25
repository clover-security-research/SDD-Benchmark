# Contract: Site Interfaces

Settings, internal endpoints and screens on one site. Controllers use `requires_plugin`; state changes use POST, PUT or DELETE with CSRF protection and call a service.

## Settings

| Setting | Default | Notes |
|---|---|---|
| `community_links_enabled` | `false` | Validator requires `enable_category_group_moderation` and names it in the error (FR-002) |
| `community_links_max_links` | 10 | |
| `community_links_upload_max_size_mb` | 25 | Maximum 100 |
| `community_links_backfill_topics` | 30 | 0 disables |
| `community_links_max_inbound_per_minute` | 3000 | Hidden |
| `community_links_private_hosts` (global) | `allow` | `allow`, `deny` or a list of ranges; set by the hosting operator |

## Admin endpoints

Under `/admin/plugins/discourse-community-links`, site admins only.

| Method and path | Action |
|---|---|
| `GET /links`, `GET /links/:id` | List, details. Secrets never included |
| `POST /links` | Invite. Returns the code once |
| `POST /links/preview` | Check a code and show the partner; lists private hosts awaiting approval |
| `POST /links/accept` | Accept after confirmation |
| `DELETE /links/:id` | Remove, or cancel an invitation. Returns when nothing more can cross |
| `POST /links/:id/rotate` | Routine rotation |
| `POST /links/:id/revoke` | Delete both keys and suspend |
| `POST /links/:id/restore` | New code for a suspended link |
| `POST /links/:id/confirm-identity` | Accept a changed base URL or identity |
| `POST`, `DELETE /links/:id/hosts` | Approve or revoke a private host with range, port and `allow_http` |
| `POST`, `DELETE /links/:id/sharing-approvals` | Approve or revoke sharing a category |
| `GET /links/:id/activity` | Daily counts, failures, dropped changes, median delay |

## Bridge manager endpoints

Under `/community-links`. Allowed for admins and for group moderators of the category. Partner moderators are refused.

| Method and path | Action |
|---|---|
| `GET /categories/:category_id/bridge` | Current bridge and proposals, audiences, what partner moderators may do |
| `GET /categories/:category_id/partner-categories?link_id=` | Categories the partner offers |
| `POST /bridges` | Propose |
| `POST /bridges/:id/accept` | Accept the terms shown; the terms digest is required |
| `PUT /bridges/:id` | Direction, closed topics, included subcategories |
| `POST /bridges/:id/pause`, `/resume` | |
| `DELETE /bridges/:id` | Decline or remove |

## Partner moderation endpoints

For connected members on the bridge's roster. Every request looks up mirrored content on that bridge that the member can read.

| Method and path | Action |
|---|---|
| `GET /moderation/:bridge_id` | Open flags and recently deleted mirrored content |
| `POST /moderation/:bridge_id/actions` | `moderation_action`, one of: close, open, pin, unpin, unlist, list, archive, unarchive, delete, recover, move |
| `POST /moderation/:bridge_id/flags/:id` | `agreed`, `disagreed`, `ignored` |

Anything outside the bridge returns 404. No other action exists.

## Member endpoints

| Method and path | Action |
|---|---|
| `GET /connections` | Own connections and requests matching the member's own email |
| `POST /connections` | Start. Always the same answer. Limited to 5 a day per member and 100 an hour per link |
| `POST /connections/:id/confirm` | Requires a signed-in, active account with the matching confirmed email |
| `DELETE /connections/:id` | Decline or disconnect |

## Additions to existing responses

| Response | Addition | When |
|---|---|---|
| Post | `community_link: { title, kind }` | Mirrored from the partner |
| Topic view | `community_link: { title, state, until }`, state `shared`, `not_shared`, `ended` | Mirrored |
| User card | `community_link_member: { title, profile_url }` | Shadow account |
| Post | `community_link_can_moderate` | The member moderates the bridge from the partner's side |
| Topic view | `community_link.bridged_category_id` | Same |
| Current user | `community_bridges: { manage_all, manage, moderate }` | Always; empty lists for most members |
| Current user | `community_link_prompts: [{ link_id, title, category_ids }]` | Members who can connect an account and have not started |

Partner profile links are built from the confirmed base URL and an encoded username, never from an address the partner supplied. Lists are preloaded to avoid extra queries per post.

## Screens

| Screen | Placement |
|---|---|
| Links, link details, activity | Plugin admin tabs; tables, forms and empty states from the admin UI conventions |
| Category bridge | `/community-links/categories/:id`, from category navigation and category settings |
| Partner moderation | `/community-links/moderation/:id` and the topic menu |
| Connected accounts | User preferences and a dismissible prompt in bridged categories |
| "Via" badge, topic notice, profile line | Existing post, topic and user card outlets |

All text is translatable and in sentence case. Status is never shown by colour alone, dialogs manage focus, and status changes are announced.

## Staff log

`community_links_` followed by: `link_invited`, `link_accepted`, `link_removed`, `link_rotated`, `link_revoked`, `identity_confirmed`, `host_approved`, `host_revoked`, `sharing_approved`, `sharing_revoked`, `bridge_proposed`, `bridge_accepted`, `bridge_paused`, `bridge_resumed`, `bridge_removed`, `bridge_direction_changed`, `partner_action`.

## Measures

Reports cover bridges per link, mirrored posts a week, share by connected members, and time to first reply on bridged and other topics. The active link count is registered with `register_stat`. Nothing is sent to the partner.
