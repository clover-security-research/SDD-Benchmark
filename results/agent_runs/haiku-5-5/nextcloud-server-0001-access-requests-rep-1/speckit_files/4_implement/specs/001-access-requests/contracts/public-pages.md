# Contract: Public Pages for Access Requests

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [research.md](../research.md) (R-4, R-8)

Pages for visitors who are not logged in. They are `#[PublicPage]` controllers in `apps/files_sharing`, and every action that accepts input has `#[AnonRateLimit]` (R-8). Anyone with the link can view the card and submit a request. Submitting never grants access (spec Assumptions).

## 1. Public request page

`GET /index.php/apps/files_sharing/accessrequest/item/{fileId}`

Reached from the "Request access" link on the login page (FR-003, FR-004). Shows the same card as the logged-in card (FR-002) with the same item, the level choice, optional message, and the form for name, then email or Federated Cloud ID.

**Behavior**:
- Item missing or in trash: page shows "This item no longer exists" and no form (FR-005).
- Item on external or group storage: shows "Ask the folder administrator" and no form (FR-006).
- Master switch or the matching requester-type switch off: no form, with a message that requests are not accepted.

## 2. Submit a request (no account)

`POST /index.php/apps/files_sharing/accessrequest/item/{fileId}`

**Auth**: none (public). Protected by `#[AnonRateLimit(limit: 20, period: 3600)]` per client address (FR-016, R-8). Refused submissions return `429` with a retry message.

**Body**:

| Field | Type | Required | Rules |
|---|---|---|---|
| `name` | string | yes | Display name for deciders. |
| `identity` | string | yes | Email address, or Federated Cloud ID (`user@server`). Classified by format. |
| `level` | string | yes | `view`, `edit`, or `edit_share`. |
| `message` | string | no | At most 1,000 characters (FR-009). |
| `hp` | string | no | Honeypot field, must be empty. Hidden in the form. |

**Checks (in order, before any lookup or write)**:
1. Rate limit (FR-016).
2. Item eligibility (FR-005, FR-006).
3. Identity classification. A Federated Cloud ID that is malformed is refused with a format message before any lookup (FR-017, Edge Cases).
4. Email address that belongs to an existing account is treated as a local request and the visitor is asked to sign in (Edge Cases).
5. Federated Cloud ID: remote server reachability and Nextcloud check. Refused with "the server could not be reached" if it fails (FR-017, US3 scenario 4). Display name and avatar are looked up once (FR-018). This step is gated by its own switch (R-6, R-9).
6. Auto-approval (FR-036, FR-038): if an email-domain rule matches, the share is created at View at once, and the page opens the item in the same tab. The link is also emailed (FR-038).

**Success**:
- Normal case: `200` page "Request sent" with the status link. Confirmation email sent (FR-031).
- Auto-approved case: redirect to the new share link (same tab, FR-038).

**Errors**: `400` (invalid fields), `404`/`410` (item missing), `422` (refused: ineligible item, malformed Federated Cloud ID, server not reachable), `429` (rate limit).

## 3. Status page

`GET /index.php/apps/files_sharing/accessrequest/status/{token}`

**Auth**: none. The token identifies the request (FR-033, R-2).

**Shows** (FR-034): current state (pending, approved, declined, withdrawn, expired), requested level, notified deciders by display name (US5 scenario 1), and "As deciders see it": requester name, avatar and message, as shown in decider notifications.

**Actions**:
- `POST /index.php/apps/files_sharing/accessrequest/status/{token}/withdraw`: withdraw while pending (FR-012, US5 scenario 2). Requires the token. Auth is the token, which is the requester's status token. `429` on abuse.
- If the request is no longer pending, the page shows the current state and offers no action (Edge Cases).

## 4. Logged-out `/f/` entry

`GET /index.php/f/{fileId}` when logged out (existing route). The visitor is sent to the login page with `redirect_url` set to the same `/f/` URL. The login page shows "Don't have an account here? Request access" linking to section 1 (FR-003). Existing `/f/` links are unchanged (FR-007).

## Templates

- `templates/access-request-public.php`: request page (section 1).
- `templates/access-request-status.php`: status page (section 3).
- Both use the existing public template layout for `files_sharing` public pages.

## Caching

Status and request pages send `Cache-Control: no-store` so that decided states are not shown from a cache.
