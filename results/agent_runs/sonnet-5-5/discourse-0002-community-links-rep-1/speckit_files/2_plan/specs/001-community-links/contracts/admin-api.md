# Contract: Admin and bridge-manager API

All routes under `/community-links/` (JSON, session or API key auth, CSRF enforced). Guardian checks live in the services; non-staff get 403. Feature off → 404.

## Links (site admin only)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/admin/plugins/community-links/links` | List: partner title, address, status, bridge count, last in/out delivery |
| POST | `…/links` | Create invitation `{ partner_url, display_name }` → `{ id, code, expires_at }` (code shown once) |
| POST | `…/links/preview` | Accept step 1 `{ code }` → partner title, logo, address (no state change) |
| POST | `…/links/accept` | Accept step 2 `{ code, confirmed: true }` → link |
| PUT | `…/links/:id/rotate` | Rotate secret |
| PUT | `…/links/:id` | Update `trust_partner_moderators` |
| DELETE | `…/links/:id` | Remove link (immediate) |
| POST/DELETE | `…/links/:id/approved_hosts` | Approve / revoke a host `{ host, allow_http }` |
| GET | `…/links/:id/activity` | Per-day in/out counts, failures with reasons, median latency |

## Bridges (category moderators of the local category, or admins)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/community-links/links/:link_id/partner_categories` | Partner's offered categories (proxied via signed fetch; cached briefly) |
| GET | `/community-links/categories/:category_id/bridge` | Current bridge for a category |
| POST | `/community-links/bridges` | Propose `{ link_id, local_category_id, partner_category_id, direction }`; non-public local category requires admin |
| PUT | `/community-links/bridges/:id/accept` | Accept a proposal |
| PUT | `/community-links/bridges/:id/pause` / `resume` | |
| DELETE | `/community-links/bridges/:id` | Remove |

## Errors
`403` not permitted (including non-admin on non-public category), `404` unknown/disabled, `409` link cap, duplicate/self link, category already bridged, `410` expired/used code, `422` validation. Responses never include secrets, tokens after creation, or fingerprint data.

## Serialized shapes
Link: `{ id, partner_title, partner_base_url, partner_logo_url, status, bridges_count, last_inbound_at, last_outbound_at, trust_partner_moderators, approved_hosts[] }`. Bridge: `{ id, link_id, local_category_id, partner_category_name, direction, status, partner_mods_group }`. Site/topic serializers add `community_links` data: post `via` badge `{ partner_title }` and topic notice `{ partner_title, shared_until }`.
