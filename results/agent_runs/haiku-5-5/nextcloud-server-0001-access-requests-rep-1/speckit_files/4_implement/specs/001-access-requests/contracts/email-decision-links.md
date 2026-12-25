# Contract: Email Decision Links

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [research.md](../research.md) (R-7)

Links in decider emails and the requester confirmation or decision emails. Decider links must work without signing in (FR-027, SC-003).

## Email content

**Decider email** (FR-029, FR-030): sent to each decider for each new pending request. Shows requester name, avatar (when available), message, and requested level. Offers three actions:

| Action | Link | Result |
|---|---|---|
| Approve (requested level) | `GET /index.php/apps/files_sharing/accessrequest/mail/{token}/approve` | Opens the confirmation page; the POST approves at requested level |
| Approve as View only | `GET /index.php/apps/files_sharing/accessrequest/mail/{token}/approve-view` | Opens the confirmation page; the POST approves at View |
| Decline | `GET /index.php/apps/files_sharing/accessrequest/mail/{token}/decline` | Opens the confirmation page; the POST declines |

Each link carries a per-decider token (data-model `DecisionToken`, R-7). The token names the decider (FR-027).

**Requester confirmation email** (FR-031): sent when a request is submitted without an account or with a Federated Cloud ID, and when a local request is submitted and email is configured (spec Assumptions). Contains the status link `/index.php/apps/files_sharing/accessrequest/status/{token}` (FR-033).

**Requester decision email** (FR-032): approved, declined, or expired. Approval emails to people without an account include the share link (FR-032).

## Decision by link

**Method**: `GET` for approve, approve-view and decline. Link-prefetch by mail clients must not change state, so each action first shows a confirmation page, and the state change happens on `POST`. The link itself never changes state by `GET`. This is a deliberate choice, recorded here, that refines SC-003 without removing the action from the email.

Flow:
1. `GET .../mail/{token}/{action}` renders a confirmation page showing the request, the requested level, the action, and any "Already answered by {name}" state (US2 scenario 4).
2. `POST .../mail/{token}/{action}` with the confirmation form applies the decision.

**Checks, in service layer, before any write**:
1. Token exists and purpose is `decide` (data-model `DecisionToken`).
2. Token is not used, the request is still `pending`, and it has not expired (FR-023, Edge Cases).
3. The decider named in the token still holds Share permission on the item now (FR-020, FR-028). Otherwise the decision is refused (US2 scenario 6).
4. Requested level is not raised above the requested level (FR-022).

**Results**:
- Applied: page "Request approved" or "Request declined", with the status link. Other deciders' notifications are dismissed and their email tokens show "Already answered by {name}" (US2 scenario 4).
- Already decided, withdrawn or expired: page shows the current status and offers no action (Edge Cases, FR-023).
- Token invalid: generic "This link is no longer valid" page, with no detail about the request.
- Share refused by policy: page explains the reason to the decider, and the request stays pending (Edge Cases).

## Security notes

- Tokens are random, stored hashed, and bound to one request and one decider (R-7).
- The response for an invalid token does not reveal whether the request exists (uniform message).
- The `POST` requires the CSRF-equivalent confirmation form token used by public pages. `#[PublicPage]` and `#[NoCSRFRequired]` are only set where the public-page framework requires it, and the reason is written in the controller docblock.
- The decision is recorded with the decider named in the token (FR-027) in activity and audit (FR-044, FR-045).

## Rate limit

Decision POSTs are limited per token with `#[AnonRateLimit]` (R-8 pattern) to stop repeated guessing. Token guessing is not practical at 256 bits of entropy, so the limit is a defense in depth.
