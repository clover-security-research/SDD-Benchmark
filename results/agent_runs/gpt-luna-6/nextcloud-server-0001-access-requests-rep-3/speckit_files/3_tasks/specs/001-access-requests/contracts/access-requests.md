# Access Requests Interface Contract

This contract describes the server-facing routes for the Files UI, public request/status pages, and email decision links. Route names are proposed for the implementation; retain Nextcloud's existing route registration and OCS conventions. All mutating operations use POST (or the OCS method shown), and every authorization check is repeated in the server service.

## Authentication and shared rules

- **Authenticated routes** require a logged-in Nextcloud user and a valid request origin/session. Decider operations require current permission to share the item. Requester withdraw requires the request's local requester identity.
- **Public routes** use a high-entropy bearer token. Status tokens permit status read and withdrawal only. Decider tokens permit a single decision for the bound local decider only. Store token hashes only. Never put tokens in logs or analytics.
- Public GET routes are read-only. Email action GET displays a confirmation; the decision is submitted by POST so link scanners cannot act.
- Permission levels are `view`, `edit`, and `edit_share`. An approved level must be no higher than requested. Normal share restrictions still apply.
- A stale/deleted/trashed item cannot be submitted against. Ineligible group-folder or external-storage items return a clear administrator referral and create no request.
- A decision/withdraw on a non-pending request returns `409 Conflict`; no share is created or changed. Unauthorized identifiers return `403` or an indistinguishable `404` according to the applicable route's enumeration policy.

## Public HTML routes

| Method and path | Purpose | Input / output |
|---|---|---|
| `GET /f/{fileId}` | Existing route. Preserve accessible-item behavior. If the requester lacks access, show the limited request entry for a supported item, subject to the admin settings and link disclosure policy. A signed-out visitor retains the same item context through sign-in and can choose the public request path. | Existing item ID. Returns Files view/request card or the normal no-longer-exists/unsupported response. Does not grant access. |
| `GET /access-requests/item/{fileId}` | Render the public request form for the same supported item, for signed-out visitors who choose the request path from the item-link sign-in flow. | Shows item name/type, owner display name/avatar, location in the owner's files, size, last-modified date, and preview capped at 256 px or a type icon; then shows currently enabled requester-type controls. |
| `POST /access-requests/item/{fileId}` | Submit a public email or federated request. | Form fields: `name`, exactly one of `email` or `federatedId`, `level`, optional `message` (maximum 1,000 characters). Returns a generic confirmation and private status link; matching automatic rules can immediately return the item redirect and email the created share link. Public attempts are limited to 20 per hour per client address. |
| `GET /access-requests/status/{token}` | Read status using a private bearer link. | Renders state, requested level, notified decider display names, requester identity/message presented to deciders, and decision note/result where applicable. Pending state exposes a withdrawal form. |
| `POST /access-requests/status/{token}/withdraw` | Withdraw a pending request using its status bearer token. | No extra body fields. On success, state becomes `withdrawn`, notices are dismissed, and the page shows confirmation. Only the first valid terminal transition succeeds. |
| `GET /access-requests/actions/{token}` | Display a confirmation page for the bound decider action token. | Shows request/item, requester identity/message, requested level, and available approve/decline actions. Makes no state change. |
| `POST /access-requests/actions/{token}` | Act from an email without signing in. | Fields: `decision` (`approve` or `decline`), optional `level` for approval, optional `note` for decline. Rechecks current decider eligibility and pending/expiry state. The token is single-use; a stale/ineligible action is rejected. |

## Authenticated OCS routes

Prefix: `/ocs/v2.php/apps/files_sharing/api/v1/access-requests` with `OCS-APIRequest: true` as required by Nextcloud OCS APIs. Response payloads use the normal OCS envelope.

| Method and path | Purpose | Input / output |
|---|---|---|
| `GET /?fileId={id}` | List requests for an item to an eligible decider; return the requester's current request to a local requester where appropriate. | Returns request summaries and permitted detail fields only. An ineligible user cannot enumerate requests. |
| `POST /` | Create/replace a local user's request from the item/share UI. | JSON: `fileId`, `level`, optional `message`, and optional `upgradeShareId` for an existing local share. Upgrade requests must exceed that share's current level; approval updates the same share. Returns request state and status URL. Matching auto-approval may return an approved request and resulting share. |
| `GET /{requestId}` | Read one request for a requester or eligible decider. | Returns state, requested/approved level, requester identity/message, notified deciders, and decision note subject to role-specific disclosure. |
| `POST /{requestId}/decision` | Approve at requested/lower level or decline. | JSON: `decision`, optional `level`, optional `note`. Server checks eligibility and state atomically. |
| `POST /{requestId}/withdraw` | Withdraw a pending local request. | Requester only. A non-pending request returns conflict and its terminal state is not changed. |
| `GET /rules?folderId={id}` | List automatic rules to current folder deciders. | Returns rule ID, type, normalized target, creator, and creation time. |
| `POST /rules` | Create a folder rule. | JSON: `folderId`, `type` (`group` or `email_domain`), `value`. Current folder decider only; rule always grants View. |
| `DELETE /rules/{ruleId}` | Remove a folder rule. | Any current decider of that folder may remove it. Emits activity and audit event. |

## Request and response shape

Request states: `pending`, `approved`, `declined`, `withdrawn`, `expired`, `superseded`.

Permission level values: `view`, `edit`, `edit_share`.

Expected errors:

| Status | Meaning |
|---|---|
| `400 Bad Request` | Invalid level, identity fields, message length, item kind, or rule target. |
| `403 Forbidden` | Authenticated requester/decider is not allowed to act or feature/requester type is disabled. |
| `404 Not Found` | Unknown request, expired/invalid token, missing item, or resource hidden by enumeration policy. |
| `409 Conflict` | Request is no longer pending or the submitted action conflicts with an already committed transition. |
| `429 Too Many Requests` | Public request submission exceeded the configured 20-per-hour limit. |

## Notifications and external effects

- Decider notification contains item, requested level, requester name, and message. In-product notifications link to the authenticated item request view. Email notifications link to the public confirmation route with a per-decider token.
- Requester confirmation contains a private status URL. Decision/expiry notices report the actual granted level or terminal state.
- Approval creates an ordinary user, email, or federated share through existing sharing logic and returns/records its share ID. Automatic rule approval creates View only.
- Activity/audit records cover request create/replacement, decision, withdrawal, expiry, automatic approval, and rule add/remove.

## Administrator controls

Expose controls in **Administration settings → Sharing**, using the existing delegated settings and authorized app-config patterns:

- Master access-request toggle, enabled by default.
- Separate email and federated requester toggles, bounded by the corresponding existing sharing settings.
- Automatic-rule toggle, enabled by default.
- Request expiry in whole days, constrained to 1–90 and defaulting to 30.
- Opt-in aggregate usage measurement.
- Any scoped private-network federation trust controls approved by the implementation design review; these must not change the global remote-host policy.

## Privacy and cache behavior

Public request/status/action pages must not be shared-cacheable or indexed. Status/action responses set a no-referrer policy and contain no third-party assets. Do not include token-bearing URLs in rendered item metadata, metrics, audit data, or logs. Item preview responses remain capped at 256 px and use the type icon when unavailable.
