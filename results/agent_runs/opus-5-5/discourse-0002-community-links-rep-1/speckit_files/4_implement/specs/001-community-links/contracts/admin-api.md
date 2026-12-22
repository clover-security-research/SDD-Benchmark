# Contract: Local HTTP endpoints (plugin UI)

**Feature**: `001-community-links` | **Plan**: [../plan.md](../plan.md)

JSON endpoints consumed by the plugin's Ember UI. All require login, `requires_plugin`, CSRF token, and `community_links_enabled`. Each controller action calls one `Service::Base` service (`plugins/discourse-community-links/app/services/community_links/…`) and maps results with the standard `on_success / on_failed_policy / on_model_not_found / on_failed_contract` handlers (failed policy → `403`, model not found → `404`, failed contract → `400` with errors). Status codes follow CLAUDE.md. Every successful mutating action writes a staff action log entry (research R16).

Guardian helpers (`CommunityLinks::GuardianExtensions`):

- `can_manage_community_links?` → `is_admin?`
- `can_manage_category_bridges?(category, link = nil)` → `is_admin?` || (`link&.allow_category_moderators?` && user is in a moderation group of `category`)
- `can_view_community_link_activity?` → `is_admin?`

## Site-admin: links (`/admin/plugins/discourse-community-links/…`)

Controller `CommunityLinks::Admin::LinksController < Admin::AdminController` (admin-only by inheritance; moderators denied, FR-007).

| Method & path | Service | Params (contract) | Success |
|---|---|---|---|
| `GET /links.json` | `CommunityLinks::Link::List` | — | `200 {links: [LinkSerializer]}` — partner title, address, status, bridges count, last success in/out (FR-005) |
| `POST /links.json` | `CommunityLinks::Link::Invite` | `partner_url` (required, URL), `display_name` (required, ≤ 100), `handle` (optional, `[a-z0-9_]{2,16}`), `approve_private_host` (bool) | `201 {link: LinkSerializer, code: "dcl1.…"}` — **only response that ever contains the code** |
| `POST /links/preview.json` | `CommunityLinks::Link::PreviewCode` | `code`, `approve_private_host` | `200 {partner: {title, base_url, logo_url, site_id}}`; nothing stored |
| `POST /links/accept.json` | `CommunityLinks::Link::Accept` | `code`, `handle`, `approve_private_host` | `201 {link}`; failures → `422 {errors: ["…translated…"]}` (expired/used/altered, mismatch, max links) |
| `GET /links/:id.json` | `CommunityLinks::Link::Show` | — | `200 {link, bridges: [BridgeSerializer], partner_moderator_suggestions: […]}` |
| `PUT /links/:id.json` | `CommunityLinks::Link::Update` | `allow_category_moderators` (bool), `handle` (pending only) | `200 {link}` |
| `POST /links/:id/rotate-secret.json` | `CommunityLinks::Link::RotateSecret` | — | `204`; partner unreachable → `422` and nothing changes |
| `PUT /links/:id/private-hosts.json` | `CommunityLinks::Link::ApprovePrivateHosts` | `hosts[]` (each must be partner base host or announced upload host) | `200 {link}`; `403` when `community_links_allow_private_hosts` is false |
| `DELETE /links/:id.json` | `CommunityLinks::Link::Remove` | — | `204` |
| `GET /links/:id/activity.json` | `CommunityLinks::Link::Activity` | `days` (1–30, default 14) | `200 {daily: [{date, in_completed, in_failed, out_completed, out_failed}], latency_ms: {in_median, out_median}, last_success: {in, out}, recent_failures: [{event_type, direction, last_error, attempts, queued_at}], warnings: […]}` |

`LinkSerializer` **never** includes secret, previous secret, fingerprint key, invitation token or digest.

## Bridge managers: category bridges (`/community-links/categories/:category_id/…`)

Controller `CommunityLinks::CategoryBridgesController`.

| Method & path | Service | Params | Success |
|---|---|---|---|
| `GET /bridges.json` | `CommunityLinks::Bridge::ListForCategory` | — | `200 {bridges: […], available_links: [{id, partner_title}], offerable: bool}` (links where the user may manage this category) |
| `GET /links/:link_id/offered-categories.json` | `CommunityLinks::Bridge::FetchOfferedCategories` | — | `200 {categories: […]}` (signed call to partner; `502` if unreachable) |
| `POST /bridges.json` | `CommunityLinks::Bridge::Propose` | `link_id`, `partner_category_id`, `direction` ∈ `two_way\|receive_only\|send_only` | `201 {bridge}` |
| `POST /bridges/:id/accept.json` | `CommunityLinks::Bridge::Accept` | — (only when `proposed_by_side = partner`) | `200 {bridge}` |
| `POST /bridges/:id/decline.json` | `CommunityLinks::Bridge::Decline` | — | `204` |
| `POST /bridges/:id/pause.json` / `resume.json` | `CommunityLinks::Bridge::Pause` / `Resume` | — | `200 {bridge}` |
| `DELETE /bridges/:id.json` | `CommunityLinks::Bridge::Remove` | — | `204` |
| `PUT /offerable.json` | `CommunityLinks::Category::SetOfferable` | `offerable` (bool) | `204` |
| `POST /bridges/:id/partner-moderators/:remote_author_id/approve.json` / `dismiss.json` | `CommunityLinks::PartnerModerator::Decide` | — | `204` |

Policies: `can_manage_category_bridges?(category, link)`; link `active`; category has no other live bridge (propose).

## Current user: identity matches (`/community-links/identity-matches/…`)

Controller `CommunityLinks::IdentityMatchesController` — acts only on remote authors whose `matched_user_id` (or fingerprint match) is the current user.

| Method & path | Service | Success |
|---|---|---|
| `GET /identity-matches.json` | `CommunityLinks::IdentityMatch::List` | `200 {matches: [{id, partner_title, partner_username, state}]}` |
| `POST /identity-matches/:id/confirm.json` | `CommunityLinks::IdentityMatch::Confirm` | `200 {match}`; reattribution enqueued |
| `POST /identity-matches/:id/decline.json` | `CommunityLinks::IdentityMatch::Decline` | `204` |
| `POST /identity-matches/:id/undo.json` | `CommunityLinks::IdentityMatch::Undo` | `204` |
| `POST /identity-matches/start.json` | `CommunityLinks::IdentityMatch::Start` (`link_id`) | `200 {matches}` — looks up remote authors on that link whose last fingerprint equals the user's fingerprint |

Users who are suspended/silenced cannot confirm (policy).

## Serializer additions (read paths)

| Serializer | Attribute | Condition |
|---|---|---|
| `PostSerializer` | `community_link_via` → `{partner_title}` | post mirrored with `origin_local = false` (preloaded per topic view) |
| `TopicViewSerializer` | `community_link_notice` → `{partner_title, shared_until}` | mirrored topic `ended` or `left` |
| `UserCardSerializer` / `UserSerializer` | `community_link_member_of` → `{partner_title, profile_url}` | user is a shadow account |
| `CategorySerializer` (edit) | `community_links_offerable` | `can_manage_category_bridges?` |

Per CLAUDE.md "Model types follow the server": if any affected frontend model has a typed `Fields` interface, add the new optional fields and update its type test in the same change.
