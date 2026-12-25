# Access requests HTTP contract

Proposed JSON endpoints under `/api/access-requests/orgs/{orgId}`. The owning org is explicit even for signed-in nonmembers. Every handler authorizes against server-resolved resources and identities. Document handlers with Grafana's Swagger annotations.

| Method and suffix | Input | Successful response and authority |
|---|---|---|
| POST /preview | Intent below, with optional duration/reason | 200 card, available levels, durations, policy and permitted contact information for a signed-in requester |
| POST /requests | Complete intent and Idempotency-Key header | 201 persisted card, or same request on identical retry |
| GET /requests | perspective=requester or approver, optional state, cursor and limit | 200 filtered page and next cursor. Include owning-org admins in approver view. |
| GET /requests/{id} | Authenticated viewer | 200 projected snapshot, current timeline, allowed actions and application progress for requester, eligible approvers or org admins |
| POST /requests/{id}/decisions | outcome approve or deny, optional server-issued email-origin reference | 200 updated card. Compute actor, eligibility and channel server-side. Identical repeat returns current result. |
| POST /requests/{id}/cancel | Requester | 200 cancelled card while voting is open |
| POST /grants/{id}/revoke | Current eligible approver or org admin | 200 result or 202 pending reversion. Repeat safely. |
| POST /grants/{id}/extend | Requester, durationSeconds, justification, Idempotency-Key | 201 linked request for the original target, home and level under current policy |
| GET, PUT /settings | Org admin, revision on update | 200 org switches and default policy |
| GET, PUT, DELETE /policies/{homeType}/{homeId} | Home or org admin, revision on change | 200 local and effective policy or 204 on removal. Removing an override restores inheritance. |
| POST /policies/{homeType}/{homeId}/test-source | Home or org admin, proposed permitted source or stored reference | 200 bounded redacted status, response content and selected matches, or a sanitized connection/configuration error |

Intent includes target {type, id}, home {type, id}, level, optional contextDashboardUid, durationSeconds or permanent, and justification. An org elevation names the owning org as target. The server validates home even for programmatic clients. A missing owner hint for a non-unique link prompts org selection from already known context or a corrected link before preview. Resolve the canonical resource in that org before exposing a card.

For example, submit a dashboard request to `POST /api/access-requests/orgs/2/requests` with a fresh Idempotency-Key and this body.

```json
{"target":{"type":"dashboard","id":"payments"},"home":{"type":"folder","id":"operations"},"level":"View","durationSeconds":7200,"justification":"Investigating payment latency"}
```

A card includes safe title, request kind, level, home, reason, duration, decision count and display-safe approver/destination labels. Apply existing field-level read authority on every response, including stored summaries, email, Slack and source tests. Restrict private inventory, connection metadata, personal contact details and routing IDs independently of authority to vote. Strip userinfo and credentials from captured URLs. Return omitted fields consistently. Use neutral unavailable responses where existence is private.

Use 400 for malformed or mismatched intent, 401 for missing login, 403 for disallowed actions, 404 for unavailable resources or hidden requests, 409 for stale versions/closed decisions/conflicting retries and 503 for a temporarily unavailable authority. Disable creation/preview/extension with the feature or org switch. Continue authenticated access to outstanding records and revocation. Cookie-authenticated mutations use Grafana's CSRF protections. Email GET opens the request and a subsequent authenticated POST records the vote.

The separate instance callback `POST /api/access-requests/slack/actions` accepts Slack's signed interaction payload. Verify signature and timestamp using the integration secret, deduplicate delivery, bind workspace, channel, message and action to the stored destination, then map verified workspace email uniquely to an eligible Grafana user. Acknowledge promptly after durable receipt and recheck eligibility when recording the vote. Unverified actions cannot mutate state. A link button opens the authenticated page.
