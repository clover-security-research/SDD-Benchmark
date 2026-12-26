# HTTP and interaction contract

Proposed JSON routes below `/api/access-requests`. Require a signed-in instance user even without org membership, except for the isolated Slack callback. Derive actor from authenticated context. Preserve Grafana CSRF checks for browser mutations. Use opaque IDs and server UTC dates. Require Idempotency-Key on creates and extensions. Identical retries return the original result after authorization. Changed input conflicts.

| Method and path | Input and result |
|---|---|
| POST /preview | target and optional context. Return canonical org, target, home, permitted card, available levels, durations, reviewers, destinations and shortfall. No writes. |
| POST /requests | Canonical scope plus level, durationSeconds or permanent, justification. Re-resolve server-side. Return 201 with request and application status. |
| GET /requests | Optional state, role (requester, reviewer, admin), cursor and limit. Return authorized items and next cursor. |
| GET /requests/{id} | Requester, current reviewers and owning admins only. Return filtered snapshot, current timeline, grant window, delivery status and allowed actions. |
| POST /requests/{id}/decisions | outcome approve or deny. Current independent reviewer or owning admin only. Return updated detail. Same vote is idempotent, conflicting or late votes return 409. |
| POST /requests/{id}/revoke | Current independent reviewer or owning admin. Return removal status for an active grant. |
| POST /requests/{id}/extensions | Recipient supplies new durationSeconds and justification. Derive immutable scope and validate home. Return 201 linked request. |
| GET or PUT /orgs/{orgId}/settings | Owning org admin only. Read or replace requestsEnabled, elevationEnabled and default policy. |
| GET or PUT /orgs/{orgId}/policies/{kind}/{id} | Home or org admins read effective policy and source, replace local policy or clear override with null. |
| POST /orgs/{orgId}/policies/{kind}/{id}/test | Same manager authority. Validate proposed schedule and return status, sanitized bounded body and freshness without creating a decision. |
| POST /slack/actions | Slack form payload. Validate raw body before parsing identity. Acknowledge accepted actions promptly and process through the shared decision service. |

Use If-Match revision for settings and policy writes, returning 412 on stale edits. Return 400 for invalid fields, 401 for missing authentication, 403 for unauthorized actions, indistinguishable 404 for hidden, missing or ambiguous targets and 409 for changed scope or state. Use sanitized message codes and field errors. Never render remote HTML.

## Scope and presentation

Example request body for a blocked dashboard

```json
{"orgId":2,"target":{"kind":"dashboard","uid":"latency"},"home":{"kind":"folder","uid":"payments"},"level":"Edit","durationSeconds":7200,"justification":"Investigate payment latency"}
```

Dashboard and folder allow View, Edit, Admin. Data source allows Query, Edit, Admin. Team allows Member. Organization allows Editor, Admin. Use UID for dashboard, folder and data source, ID for team and org. Dashboard home is containing folder or root org. Contextual org elevation carries contextDashboardUid and uses its folder or root org. Other targets are their own home. Reject missing or inconsistent scope, blank trimmed justification or more than 500 characters. Only allow permanent instead of timed for explicitly enabled team membership.

Card fields include reference, kind, title, folder path, description, tags, direct dashboard count and titles, data source type, credential-free URL, database and username, admin names/logins/emails, reviewers, contact point and Slack channel name/ID. Omit each unauthorized field. Restricted views use permitted labels and reference only. My requests and inbox show state, actor, time, channel, outcome and distinct application status. Email links open detail without deciding. Signed-in confirmation requires explicit POST. Attribute email or Slack confirmation via server-bound navigation context, never a client-supplied actor.

## Configuration and integrations

Require accessRequests and [access_requests] enabled (both false by default). Proposed operator defaults are max_duration=8h (positive, ceiling 24h), cleanup_interval=60s, cross_org=true, schedule_freshness=30s and empty custom destination allowlist. Org switches can only narrow intake. Keep existing detail, revocation and cleanup available. Policy fields follow [data-model.md](../data-model.md). Default threshold one, durations default to effective maximum. Enforce positive default ≤ local max ≤ instance max. Only same-org Slack contact points are selectable. Secrets are write-only with configured indicators.

- For Grafana IRM, PagerDuty, Opsgenie US/EU and custom HTTP(S), normalize current shift emails or configured JSON list path with optional protected headers. Require unique verified requester email and unambiguous current match. Cache only successful fresh results by org, effective policy ID/version and configuration including secret revision, bounded by freshness and shift end. Any uncertainty routes to humans. Apply [shared destination restrictions](../research.md) to Test source too.
- Send individual in-app and email messages to each resolved reviewer and one Slack post per request. Notify requester on each vote through both personal channels. Update original Slack progress/outcome with actor and duration. Use bot or webhook with correlated update capability as detailed in research. Verify configured Slack signing secret over timestamp and raw bytes, reject stale or invalid signatures, deduplicate retries and reject mismatched request, workspace, channel or message. Resolve Slack user via trusted profile or directory email to exactly one currently eligible Grafana identity. Record verified direct votes as Slack. Missing verification capability or uncertain identity yields a signed-in confirmation link only. No callback can supply a Grafana actor directly.
