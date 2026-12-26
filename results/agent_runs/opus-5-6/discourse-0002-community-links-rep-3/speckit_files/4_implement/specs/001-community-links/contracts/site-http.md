# Contract: Site HTTP API and Screens

Requests from a site's own signed-in users. Responses are JSON unless noted. State changes require CSRF protection. Each action is a `Service::Base` service that logs to the staff action log where FR-071 requires it.

Errors: 403 not allowed, 404 not found or feature off, 422 with `errors`, 409 when another person changed the item first.

## Admin

Base `/admin/plugins/discourse-community-links`, behind `AdminConstraint`. Moderators receive 404. Requests that change links are limited to 20 per hour.

| Request | Purpose | Success |
|---------|---------|---------|
| `GET /links.json` | Links and pending invitations | 200 |
| `POST /address-checks.json` | Resolve a typed address or code; show private host and range, unless the link to that address has an approval already | 200 |
| `POST /invitations.json` | `partner_url`, `display_name`, `handle`, `host_approval` | 201, with `code` **once** |
| `DELETE /invitations/:id.json` | Cancel | 204 |
| `POST /acceptances/preview.json` | `code`, `host_approval`; returns title, logo, address | 200 |
| `POST /acceptances.json` | `code`, `handle`; finishes in a job, reported by MessageBus | 202 |
| `GET /links/:id.json` | Details, bridges with managers and audience, hosts | 200 |
| `PUT /links/:id.json` | Change `handle`; existing usernames stay | 200 |
| `DELETE /links/:id.json` | Remove; returns after in-flight work ends | 204 |
| `POST /links/:id/rotation.json` | Routine rotation | 202 |
| `POST /links/:id/revocation.json` | Revoke now; returns a new code once | 200 |
| `POST /links/:id/hosts/:host_id/approval.json` | `ip_range`, `allow_http` | 200 |
| `DELETE /links/:id/hosts/:host_id/approval.json` | Withdraw approval | 204 |
| `GET /activity.json?link_id=&before=` | Daily volumes, failures, median delay, waiting hosts | 200 |
| `POST /deliveries/:id/retry.json` | Retry a failed item | 202 |

`code` is never stored in readable form, logged or returned again. `code` and `state` are added to `filter_parameters`.

## Bridge managers

Base `/community-links`. `BridgeAuthority` is checked on every request, including reads. If `enable_category_group_moderation` is off, only admins pass.

| Request | Purpose | Success |
|---------|---------|---------|
| `GET /categories/:category_id/bridge.json` | Current bridge, choices and permissions | 200 |
| `GET /links/:link_id/partner-categories.json?category_id=` | Categories the partner offers | 200 |
| `POST /categories/:category_id/bridge/review.json` | Audiences, subcategories, powers, topics to copy, warnings | 200, with `terms_digest` |
| `POST /categories/:category_id/bridge.json` | Propose; needs `terms_digest` | 201 |
| `POST /bridges/:id/acceptance.json` | Accept; needs the digest that was reviewed | 200 |
| `POST /bridges/:id/refusal.json` | Decline | 204 |
| `PUT /bridges/:id/terms.json` | Propose new terms | 200 |
| `POST`, `DELETE /bridges/:id/pause.json` | Pause or resume **our** side | 204 |
| `DELETE /bridges/:id.json` | Remove | 204 |
| `PUT`, `DELETE /categories/:category_id/offers/:link_id.json` | Offer or withdraw a restricted category | 204 |
| `GET /bridges/:id/moderators.json` | Partner moderators | 200 |
| `POST`, `DELETE /bridges/:id/moderators/:moderator_id/block.json` | Block or unblock | 204 |

`terms_digest` here covers the reviewed audiences too. A proposal of new terms by the partner can be left unanswered by keeping the current ones.

Accepting with an old digest, or after an audience changed, returns 409 and a fresh review.

## Members

| Request | Purpose | Success |
|---------|---------|---------|
| `GET /connections.json` | Own connections and available links | 200 |
| `POST /connections.json` | Start; returns the partner URL to visit | 201 |
| `GET /connect` (HTML) | Approval page on the second site; asks for sign-in | 200 |
| `POST /connect` | Approve or refuse | 302 to the first site |
| `GET /connect/return` (HTML) | Same session required; completes the connection | 302 to preferences |
| `DELETE /connections/:id.json` | Disconnect | 204 |
| `PUT /connection-prompts/:link_id.json` | Dismiss the prompt | 204 |

Visitors who are not signed in are sent to the login page and come back. With the feature off, a plain page request gets core's own page and JSON gets 404.

Redirect targets are built from the stored `partner_url`, never from a parameter. The approval page sends `X-Frame-Options: DENY`, `Cache-Control: no-store` and `Referrer-Policy: no-referrer`.

## Additions to existing data

| Serializer | Field | Notes |
|------------|-------|-------|
| Post | `community_link` | `{ partner_title, author_url, post_url }`; for remote authors and connected members |
| Topic view | `community_link` | `{ partner_title, state, shared_until, can_moderate }` |
| User card and profile | `community_link` | `{ partner_title, profile_url }` for shadows |
| Category | `community_link_can_manage` | Only when true |
| Current user | `community_link_prompts` | Links whose bridged categories the user can see |

Post and topic data are loaded in one query per page. Fields are omitted when absent. If a changed core model has a TypeScript `Fields` interface, update it and its type test too.

## Screens

| Screen | Where | Main states |
|--------|-------|-------------|
| Links | Plugin admin tab | Empty, list, pending, needs new code, removed |
| Invite / accept | Separate admin routes, FormKit | Address approval, code shown once, partner preview |
| Link details | Admin route | Bridges, hosts, rotate, revoke, remove |
| Activity | Plugin admin tab | Healthy, failures with retry, waiting hosts |
| Bridge | `/community-links/categories/:id`, reached from the category menu | None, review, waiting, offered, active, paused by either side |
| Connections | User preferences | Not connected, connected, suspended with reason |
| Connection prompt | Bridged category | Dismissible |
| Shared-until notice | Top of topic | Ended or stopped |
| "via" badge | Post header | Links to the original |

Screens use ui-kit components, sentence case, translated strings and BEM classes. Badges and status never rely on colour alone. Focus moves to the result after each step, and destructive actions use a confirmation dialog.

## Settings

| Setting | Default | Notes |
|---------|---------|-------|
| `community_links_enabled` | false | `client: true`; a validator requires `enable_category_group_moderation` and links to it |
| `community_links_max_links` | 10 | 1–100 |
| `community_links_upload_max_size_mb` | 25 | 1–100 |
| `community_links_backfill_topics` | 30 | 0–500; 0 disables |

Operator setting: `DISCOURSE_COMMUNITY_LINKS_ALLOW_PRIVATE_HOSTS` (default true).
