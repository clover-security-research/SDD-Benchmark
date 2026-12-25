# Contract: Public Pages and Email Links

These routes need no login. They use `#[PublicPage]` and `#[NoCSRFRequired]` only on GET pages that are safe to repeat. State-changing calls use POST and keep CSRF protection, with the token in the form. Email decisions are POST after a landing page (see plan, Autonomous decisions, item 3).

Base path: `/index.php/apps/files_access_requests`

## Public request page

### GET `/request/{fileId}`

Public form for anonymous and cross-server requesters (User Story 4, FR-013). Shows the same item fields as the card (FR-006) and the owner's name. It also shows the address the visitor is about to submit, so mistyped addresses are visible (Edge Cases).

If the item does not exist or is in the trash, the page shows "This item no longer exists" (FR-005). For items in group folders or external storage, it shows "Ask the folder administrator" and no form (FR-045).

Query parameter `cloudId` is not accepted. The form takes one of two identities: email or Federated Cloud ID.

### POST `/request/{fileId}`

**Form fields**: `requesterType` (`email` | `cloud_id`), `name`, `email` or `cloudId`, `level` (`view` | `edit` | `edit_share`), `message` (max 1,000 characters), CSRF token.

**Rate limit**: `#[AnonRateLimit(limit: 20, period: 3600)]`, per client IP (FR-014). Beyond the limit: 429 page with a clear message.

**Response**: Redirect to `/request/{fileId}/sent?requestToken=...`. The page shows "Request sent" and states that a confirmation email was sent (User Story 4, scenario 2). For `cloud_id`, the name and avatar are fetched first; failures fall back to the Cloud ID (FR-040).

**Errors**: validation errors shown inline; duplicate pending request for the same identity replaces the earlier one (FR-008).

## Status page

### GET `/status/{token}`

Reached from the "See your request" link in the confirmation email (FR-035). No login needed.

Shows, and only shows (Edge Cases, token alone reveals no more than status):
- state: pending, approved, declined, expired or withdrawn
- requested level
- notified deciders, by display name (FR-036)
- "Your request as deciders see it": requester name, avatar and message (FR-036)

### POST `/status/{token}/withdraw`

Withdraws a pending request (FR-037). **Response**: the status page with state `withdrawn`. If the request is already decided, the page shows the current state and changes nothing (FR-024).

## Decision links

Sent to each decider by email (User Story 2, scenario 3). Each decider receives their own decision token, so the decider identity is inside the secret (FR-021, FR-022).

### GET `/decide/{decisionToken}`

Landing page. Shows the request summary and three buttons:

- "Approve (Edit)" → approve at the requested level (FR-018)
- "Approve as View only" → approve at View
- "Decline" with an optional note (FR-017)

If the request is already withdrawn, declined, expired or decided, the page shows the current state and no button (FR-024). If the decider no longer has Share permission, the page says the decision is refused (FR-020).

### POST `/decide/{decisionToken}`

Body: `action` = `approve_edit` | `approve_view` | `decline`, `note` (optional), CSRF token.

Verify, in order, before any change:
1. The token resolves to a decider row for a request.
2. The request is `pending`.
3. The decider is still a decider, recomputed now (FR-020).
4. The item still exists and is not in the trash (Edge Cases).

Then apply the conditional state update (FR-019). **Response**: confirmation page. "Already answered by [name]" when another decider won (User Story 2, scenario 5, SC-005).

**Errors**: unknown or stale token shows a generic "This link is no longer valid" page with no request details, so tokens cannot be used to probe for requests.

## Notifications and emails sent

| Event | Recipients | Channel |
|---|---|---|
| Request created | Every decider (FR-015, FR-016) | Notification and email with decision links |
| Request created | Requester (email or Cloud ID) | Confirmation email with status link (FR-035) |
| Approved | Requester | Email with share link (email requester) or federated share notice (FR-028) |
| Declined | Requester | Email or notification |
| Expired | Requester | Email or notification (FR-009) |
| Decided, withdrawn or expired | Deciders | Notifications dismissed (FR-037) |
