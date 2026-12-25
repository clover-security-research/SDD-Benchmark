# Contract: Local API and UI

Endpoints used by our own front end. Standard Discourse session and CSRF rules apply. Creation returns `201`, actions without a result `204`, failures `422` with `errors`. Unauthorised access returns `403`, or `404` where existence itself is private.

## Admin (`/admin/plugins/discourse-community-links`, site admins only)

| Method and path | Purpose | FR |
|-----------------|---------|----|
| `GET /links` | List: title, address, handle, status, error, bridge count, last success each way | 009 |
| `POST /links/invitations` | `url`, `name`, `handle`, optional approval of a private address. Returns the code **once** | 003 |
| `DELETE /links/invitations/:id` | Cancel | 002 |
| `POST /links/preview` | `code`. Returns title, logo, address, public and private hosts | 004 |
| `POST /links` | `code`, `handle`, approved hosts. Returns `201` with a pending link; the page polls | 004 |
| `GET /links/:id` | Detail, hosts, bridges, key age | 009 |
| `DELETE /links/:id` | Remove. Returns only after sharing has stopped here | 062 |
| `POST /links/:id/rotate-secret` | `revoke_previous` optional | 008 |
| `POST /links/:id/revoke-previous-secret` | | 008 |
| `PUT /links/:id/hosts/:host_id` | Approve. Refused with an explanation if outside permitted ranges | 012 |
| `POST /identity/confirm` | After the site's address changed: keep links, or start a new identity | |
| `GET /activity` | Per link: daily counts each way, failures by reason, median delay | 066 |

No response ever contains a secret, a proof key, post text or a partner's response body.

## Bridge managers (`/community-links`)

Access rule for all: site admin, or member of **that category's** moderation groups while category group moderation is on. Partner moderators never qualify (FR-017).

| Method and path | Purpose |
|-----------------|---------|
| `GET /categories/:id` | Bridge, links, partner's offered categories, audience, subcategories split into shared, excluded and included |
| `PUT /categories/:id/offer`, `DELETE` same | Offer a restricted category |
| `POST /bridges` | Propose |
| `POST /bridges/:id/accept`, `/decline`, `/pause`, `/resume` | `accept` must repeat `terms_version`; `resume` after narrowing must repeat the audience shown |
| `PUT /bridges/:id/terms` | Change direction or included subcategories; needs both sides |
| `PUT /bridges/:id/moderation` | Allow or stop partner moderation; immediate |
| `DELETE /bridges/:id` | Remove |

An excluded subcategory is listed only if the person can read it. Others are shown as a count, without names.

## Partner moderators with a connected account

| Method and path | Purpose |
|-----------------|---------|
| `GET /topics/:id/flags` | Open flags on posts shared on the bridge, without who flagged them |
| `PUT /flags/:id` | `agree`, `disagree`, `ignore` or `delete_post`. No account penalties |

Closing, pinning, unlisting, deleting, recovering and moving use core endpoints through the guardian rules in research R11.

## Members

| Method and path | Purpose |
|-----------------|---------|
| `GET /connections` | Own connections and links available |
| `POST /connections` | Start; returns the partner URL to visit |
| `GET /connect/:request_id` | Page: confirm on the second site, or finish on the first |
| `PUT /connect/:request_id` | Confirm. Requires a signed-in member; finishing requires the starting session |
| `DELETE /connections/:id` | Disconnect |

## Data added to core serializers

Loaded in one query per page; no query per post.

| Serializer | Added | When |
|------------|-------|------|
| Post | `community_link`: `community`, `from_partner`, `edited_locally` | Shared posts |
| Post, staff only | `community_link.text_withheld` | |
| Topic view | `community_link`: `community`, `state` (`active`, `stopped`, `ended`), `ended_on`, `can_connect` | Shared topics |
| Category | `community_link_name` | Bridge covers the category |
| User card | `community_link`: `community`, `profile_url` | Shadow accounts |
| Current user | `community_links_managed_category_ids` | Bridge managers |

`profile_url` is built from the link's stored address and an encoded username. Partner titles and names are always rendered as text.

## User interface

| Place | Extension | Shows |
|-------|-----------|-------|
| Plugin admin page | `addAdminPluginConfigurationNav` | Links, Activity |
| Category editor (admins) | `registerEditCategoryTab` | Bridge panel |
| Category navigation bar (other managers) | `addNavigationBarItem` | Link to the same panel |
| Category header | `category-heading` outlet | "Shared with X" |
| Composer | `composer-fields-below` outlet | "Your post will also appear on X" |
| Post | `post-meta-data-poster-name` outlet | "via X" badge |
| Topic | `topic-above-post-stream` outlet, in both the flat and nested views | Stopped or ended notice; offer to connect |
| User card and profile | `user-card-metadata`, `user-profile-secondary` outlets | "Member of X" and partner profile link |
| Preferences | `user-preferences-nav` outlet, `user.preferences` route | Connected communities |

Before accepting a bridge, the panel states direction, both audiences, subcategories, what partner moderators can do, and that copies remain after a bridge ends. Approving plain HTTP shows a warning. Status is never shown by colour alone, and notices are ordinary text that screen readers reach in page order.

## Staff log entries

Custom actions prefixed `community_links_`: `link_invited`, `link_accepted`, `link_removed`, `secret_rotated`, `secret_revoked`, `host_approved`, `bridge_proposed`, `bridge_accepted`, `bridge_declined`, `bridge_paused`, `bridge_resumed`, `bridge_removed`, `partner_moderation`. The last names the partner, the remote person, the action and the topic or post.

## Reports

`community_links_bridges`, `community_links_mirrored_posts`, `community_links_connected_share`, `community_links_time_to_first_reply`, `community_links_delivery_failures`.
