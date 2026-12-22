# Interface Contracts

## Grafana HTTP API

Use session authentication for browser operations and existing authenticated principal support for automation. User-owned operations require a signed-in user identity. Authorized automation uses the same org, subject and home checks. Each request path carries the owning org explicitly. Apply Grafana's normal browser request protections. Routes below share the prefix `/api/access-requests/orgs/{orgId}`.

| Method and path | Input and behavior |
| --- | --- |
| POST /preview | Typed target and explicit home, optional context dashboard, level and duration. Returns the safe shared card, eligible levels, limits and disclosure-filtered routing summary |
| POST /requests | Preview input plus selected level, duration or permanence, and justification. Returns 201 with request ID and status |
| GET /requests/{id} | Returns viewer-filtered card, timeline, status and available actions |
| GET /requests | Scope mine or inbox, optional state and opaque pagination cursor. Return only authorized rows and continuation cursor |
| POST /requests/{id}/decisions | Approve or deny. Returns current state and quorum progress. Channel is determined by the server |
| POST /grants/{id}/extensions | Requester supplies explicit validated home, duration and justification. Server derives identical target and level from active grant. Returns linked request |
| POST /grants/{id}/revoke | Eligible approver or owning-org admin initiates durable cleanup, returning 202 while reconciliation proceeds |
| GET, PUT, DELETE /policies/{homeKind}/{homeUid} | Authorized home or org policy management. Use revision preconditions for edits and deletes. Return effective inherited policy for a read and omit credential values |
| POST /policies/{homeKind}/{homeUid}/schedule-test | Authorized policy admin tests configured source. Returns provider status and bounded, sanitized response fields. Caller may only select an operator-authorized destination |

Targets carry kind and UID. Home carries kind and UID, using the owning org identifier for org home. Return 400 for malformed input, 401 for an unauthenticated caller, 403 for prohibited actions on visible objects, 404 with a generic unavailable body for unresolved or undisclosable targets and requests, and 409 for stale revisions or conflicting transitions. An identical decision retry returns the recorded result without another approval or grant. Use one stable submit idempotency key per client attempt when retrying an uncertain response. Generic errors and pre-access projections must exclude protected resource content, connection information, admin identities and contact details.

## Slack and email

Use a dedicated POST interaction endpoint outside the org session routes. Resolve the org from the stored message and request binding. Verify the raw Slack request signature, timestamp, installation, workspace, action binding and actor mapping before invoking the shared decision operation. Acknowledge verified replay without extra side effects. Store only metadata needed for verification, update and audit. Update the existing card for partial and final decisions. Email and fallback Slack links open an authenticated Grafana request page and require an explicit decision there. Use a server-validated channel marker for attribution.

## Browser

- Restricted dashboard, folder and data source links open the shared request card when the target is eligible and disclosable. Ambiguous links require explicit org context. Team pages offer Member and dashboard menus and the global request entry offer role elevation.
- My requests shows progress, available actions, safe routing problems and authorized history. The approver inbox filters eligible requests by state. Ready requests can return the viewer to an authorized canonical target. Applying keeps pending access visible.
- Folder, data source and team Permissions surfaces link to policy controls. Org administration exposes defaults and org enable/elevation controls. Schedule tests show status and redacted results. In-app notifications link to the request or extension flow.
