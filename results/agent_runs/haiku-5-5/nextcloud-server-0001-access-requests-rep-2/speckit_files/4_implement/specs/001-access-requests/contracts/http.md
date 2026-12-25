# HTTP Contract: Access Requests

**Feature**: 001-access-requests | **Date**: 2026-12-24 | **Data model**: [../data-model.md](../data-model.md)

All routes are registered in `apps/files_sharing/appinfo/routes.php`. Paths are relative to the
Nextcloud web root. Each route states its access class. Every permission check runs before the
operation it guards (AGENTS.md), and the UI never being the only check.

Access classes:

- **Signed-in**: `#[NoAdminRequired]`, session and CSRF token required.
- **Public**: `#[PublicPage]` + `#[NoCSRFRequired]`. The token or item ID in the path is the only input
  to trust. Rate limits apply.
- **Admin**: `#[AuthorizedAdminSetting]` or admin-only routes.

Common errors: `403` for a failed permission check, `404` for an unknown token or item, `410` for an
expired or closed request (FR-037 says the page reads "no longer open"; the status code is `410`
with a page body), `429` for rate limits, `409` for "already answered" (FR-020).

## Signed-in routes

| Method | Path | Access | Purpose | Requirements |
|---|---|---|---|---|
| GET | `/apps/files_sharing/accessrequests/items/{fileId}` | Signed-in | Card data for the item (FR-001, FR-002, FR-006). Returns `accessible`, `not_found` (FR-005), `ask_admin` (FR-006), or `requestable` with the requester's current share level, if any (FR-010). | Item must not be readable by the user for `requestable`. |
| POST | `/apps/files_sharing/accessrequests/items/{fileId}` | Signed-in | Create a request (FR-007–FR-009). Body: `permissions` (`1`, `15`/`3`, or `19`/`31`), `message` (≤ 1000). If the user already has a share, the body must ask for a higher level (FR-010) or the response is `409` "already have this access" (US4 scenario 3). Auto-approved requests return `201` with `autoApproved: true` and the share URL. | Item exists and is requestable. Feature enabled for signed-in channel. |
| GET | `/apps/files_sharing/accessrequests/items/{fileId}/pending` | Signed-in | Pending requests for the item, for the Requests section (FR-019). | Caller must be a decider of the item (FR-014). Otherwise `403`. |
| POST | `/apps/files_sharing/accessrequests/{id}/decide` | Signed-in | Decide. Body: `action` (`approve`, `decline`), `permissions` (lower or equal to requested, FR-017), `note` (optional). | Caller is a decider now (FR-021). First decision wins (FR-020): `409` with "Already answered by {name}". |
| POST | `/apps/files_sharing/accessrequests/{id}/withdraw` | Signed-in | Withdraw own pending request (FR-033). | Caller is the requester. Only from `pending`. |
| GET | `/apps/files_sharing/accessrequests/items/{fileId}/rules` | Signed-in | Rules for a folder (FR-031). | Caller is a decider of the folder. |
| POST | `/apps/files_sharing/accessrequests/items/{fileId}/rules` | Signed-in | Add a rule. Body: `kind` (`group`, `domain`), `value`. | Caller is a decider of the folder. For `group`, caller is a member. Channel "auto-approve" enabled (FR-039). |
| DELETE | `/apps/files_sharing/accessrequests/rules/{ruleId}` | Signed-in | Remove a rule (FR-031, US5 scenario 4). | Caller is a decider of the rule's folder. |

## Public routes

| Method | Path | Access | Purpose | Requirements |
|---|---|---|---|---|
| GET | `/apps/files_sharing/accessrequests/public/{fileId}` | Public | Request page: card and form (FR-003). Shows name, type, owner, folder, size, date, thumbnail (FR-002). "This item no longer exists" for missing or trashed (FR-005). | Guest channel enabled (FR-039). Rate limit 120/h per IP. |
| POST | `/apps/files_sharing/accessrequests/public/{fileId}` | Public | Submit. Body: `name`, `email` or `federatedCloudId` (exactly one, FR-011), `permissions`, `message`. Email requests get a confirmation with status link (US3 scenario 2). Federated requests are validated and their details retrieved once (FR-025). Auto-approve match: `303` to the item, and the email with the same link is sent (FR-029). | Rate limit 20/h per IP (FR-013, SC-008). `#[BruteForceProtection]`. Channel enabled for the identifier type. |
| GET | `/apps/files_sharing/accessrequests/public/{fileId}/thumbnail` | Public | 256 px thumbnail, or type icon (FR-002). | Rate limit per IP (FR-013). Returns no data for missing or trashed items. |
| GET | `/apps/files_sharing/accessrequests/status/{token}` | Public | Status page (FR-035): state, level, notified deciders, requester name, avatar, message. | Token must match (FR-034). Unknown token: `404` "no longer open" page (FR-037). |
| POST | `/apps/files_sharing/accessrequests/status/{token}/withdraw` | Public | Withdraw (FR-033). | Token matches a `pending` request. Otherwise no action (FR-037). |
| GET | `/apps/files_sharing/accessrequests/decide/{token}` | Public | Decision confirmation page for a signed-out decider (FR-018, SC-003). Parameters: `d` (decider UID), `a` (action), `s` (HMAC). Performs no change. | HMAC valid (R6). Request `pending`. Otherwise "no longer open" (FR-037). |
| POST | `/apps/files_sharing/accessrequests/decide/{token}` | Public | Commit the decision (FR-017, FR-018). Parameters as GET plus `permissions`. | HMAC valid. Decider still has Share permission (FR-021). First commit wins (FR-020). |

Email decision links carry the GET parameters. The POST form repeats them as hidden fields. Mail
scanners that follow links only reach the confirmation page.

## Admin routes

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/apps/files_sharing/accessrequests/admin/settings` | Admin | Current values (see [admin-config.md](admin-config.md)). |
| PUT | `/apps/files_sharing/accessrequests/admin/settings` | Admin | Update values. Range checks: expiry 1–90 (FR-040). Allowlist entries must be valid hostnames (FR-026). |

## Response shapes (summary)

- Card data: `{ "state": "requestable|accessible|not_found|ask_admin", "file": {...}, "owner": {...}, "folder": "...", "size": n, "mtime": n, "thumbnailUrl": "...", "existingPermissions": n|null, "pendingRequest": {...}|null, "levels": [...] }`
- Errors: `{ "message": "..." }` with the status codes above. Messages are translatable.

## Out of scope for this contract

- OCS endpoints. The feature uses app routes for the UI, consistent with other `files_sharing` pages.
  If API clients need access, an OCS route is a follow-up.
