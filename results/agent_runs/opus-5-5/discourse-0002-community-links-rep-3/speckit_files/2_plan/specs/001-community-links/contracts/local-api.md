# Contract: Local HTTP API (Ember client ↔ own server)

**Feature**: `001-community-links` | See [plan.md](../plan.md), [data-model.md](../data-model.md).

These JSON endpoints serve the plugin's own UI. They are ordinary plugin Rails controllers inheriting `::ApplicationController` (JSON:API Kit is not used). They require login and CSRF and are XHR. Every controller action calls one `Service::Base` service (`DiscourseCommunityLinks::*`) and maps outcomes with `on_success`, `on_failed_policy`, `on_failed_contract` and `on_model_not_found`. Mutations are POST, PUT or DELETE. Successful updates without a body return `204`, and creations return `201` with the resource (CLAUDE.md HTTP rules). When the feature is off, every route returns 404 (`requires_plugin`).

## Admin — `AdminConstraint`, prefix `/admin/plugins/discourse-community-links`

| Method | Path | Service | Response |
|---|---|---|---|
| GET | `/links.json` | `Links::List` | `200 {links:[{id, partner_title, partner_display_name, partner_base_url, partner_logo_url, handle, status, bridges_count, last_success_in_at, last_success_out_at, pending_internal_hosts:[], approved_hosts:[]}]}` (FR-043) |
| POST | `/links.json` | `Links::Invite` `{base_url, display_name}` | `201 {link:{…}, code:"<link code>"}`. The code appears only in this response (FR-001). `422` on limit or invalid URL |
| POST | `/links/preview.json` | `Links::PreviewCode` `{code}` | `200 {partner:{title, logo_url, base_url}}`. Nothing is stored (FR-003) |
| POST | `/links/accept.json` | `Links::Accept` `{code, display_name, handle}` | `201 {link}`. `422 {errors}` for an expired, used or invalid code |
| POST | `/links/:id/rotate.json` | `Links::RotateSecret` | `204` |
| DELETE | `/links/:id.json` | `Links::Remove` | `204` |
| POST | `/links/:id/approved-hosts.json` | `Links::ApproveHost` `{host}` | `201`. The host must be in `pending_internal_hosts` or typed by an admin |
| DELETE | `/links/:id/approved-hosts/:host.json` | `Links::RevokeHost` | `204` |
| GET | `/links/:id/activity.json` | `Links::Activity` | `200 {days:[{date, in_count, out_count}], failures:[{id, direction, event, error, queued_at, attempts}], median_latency_ms}`, covering 30 days (FR-043) |
| DELETE | `/identities/:id.json` | `Identity::Disconnect` (admin) | `204` (FR-036) |

All mutations require `guardian.is_admin?`, and every successful one writes a `StaffActionLogger#log_custom` entry (FR-008).

## Bridge managers — prefix `/community-links`

Authorization: `guardian.can_manage_community_link_bridge?(category)` = admin, or a member of one of the category's moderation groups while category group moderation is enabled (FR-010, US2 AS8).

| Method | Path | Service | Response |
|---|---|---|---|
| GET | `/categories/:category_id/bridges.json` | `Bridges::ListForCategory` | `200 {bridges:[…], links:[{id, partner_title}], restricted_subcategories:[{id,name,opted_in}]}` |
| GET | `/links/:link_id/offered-categories.json` | `Bridges::FetchOfferedCategories` (signed call to partner, cached 5 min) | `200 {categories:[…]}` |
| POST | `/categories/:category_id/bridges.json` | `Bridges::Propose` `{link_id, partner_category_id, direction}` | `201 {bridge}` |
| POST | `/bridges/:id/accept.json` | `Bridges::Accept` | `204` |
| PUT | `/bridges/:id.json` | `Bridges::Update` `{status?: "paused"/"active", opted_in_category_ids?: []}` | `204` |
| DELETE | `/bridges/:id.json` | `Bridges::Remove` | `204` |
| GET | `/bridges/:id/partner-moderators.json` | `Bridges::ListPartnerModerators` | `200 {members:[…], suggestions:[{remote_username, local_user?}]}` (FR-039) |
| PUT | `/bridges/:id/partner-moderators.json` | `Bridges::UpdatePartnerModerators` `{usernames:[]}` | `204`. `422` if any user is not a confirmed connection on this link |

## Current user — prefix `/community-links/identities`

| Method | Path | Service | Response |
|---|---|---|---|
| GET | `/identities.json` | `Identity::ListMine` | `200 {identities:[{id, partner_title, remote_username, connection_state}]}` |
| POST | `/identities/:id/confirm.json` | `Identity::Confirm` | `204`. Only the prompted user may confirm (FR-034) |
| POST | `/identities/:id/decline.json` | `Identity::Decline` | `204` |
| DELETE | `/identities/:id.json` | `Identity::Disconnect` | `204` (FR-036) |
| POST | `/identities/request.json` | `Identity::RequestManualConnect` `{link_id, remote_username}` | `201`. Creates a `prompted` row the user must still confirm |

## Serializer additions (core models)

| Serializer | Attribute | Include when |
|---|---|---|
| `PostSerializer` | `community_link_via: {title, base_url}` | The post has a `community_link_posts` row (preloaded via `TopicView.on_preload`) |
| `TopicViewSerializer` | `community_link_shared_until: {title, date}` | The topic has `shared_until` |
| `CategorySerializer` (edit) | `can_manage_community_link_bridges: bool` | The feature is enabled |
| `UserCardSerializer` | `community_link_member_of: {title, profile_url}` | The user is a shadow identity |

Per the CLAUDE.md rule "Model types follow the server", any frontend model `Fields` interface for these serializers must be updated with matching type tests in the same change.
