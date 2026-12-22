# HTTP Contract

Proposed same-origin JSON API under `/api/access-requests`. All operations require a signed-in Grafana identity except the verified Slack callback. Use Grafana's normal authentication and CSRF controls. Every target-scoped operation uses the explicitly scoped owning org and checks authorization server-side.

| Method and path | Input | Result and access |
| --- | --- | --- |
| POST /preview | Target kind, stable ID/link, optional org hint and origin | Request-safe card, canonical home, available levels and duration bounds, or generic unavailable. Resolve org and home on the server. |
| POST /requests | Target, explicit home, origin, level, duration in seconds or null, justification, optional extension grant ID | 201 with request detail. Revalidate preview inputs and effective policy. |
| GET /requests | Scope `mine` or `inbox`, state, page cursor | Scoped summaries and next cursor. No results for requests outside caller visibility. |
| GET /requests/{id} | Request ID | Detail and ordered timeline for requester, eligible routed approvers and org admins. |
| POST /requests/{id}/decisions | Approve or deny | Updated detail. Eligible routed approvers or owning org admins, excluding requester. Duplicate actor submissions do not record another vote. |
| POST /grants/{id}/revoke | Grant ID | Current or scheduled removal status. Eligible routed approvers or owning org admins, excluding requester. |
| GET, PUT, DELETE /orgs/{org}/policies/{homeKind}/{homeId} | Home reference and policy fields | Read, update or clear the local policy for the authorized home/org admin. Return effective policy separately from local override. Use revision preconditions for writes. |
| POST /orgs/{org}/policies/{homeKind}/{homeId}/test-source | Proposed source type, selected settings and protected credential input or authorized stored reference | Sanitized verification classification for an authorized policy manager. |
| GET, PUT /orgs/{org}/settings | Intake and elevation flags, default policy reference | Owning org admin only. |
| GET /notifications, POST /notifications/{id}/read | Cursor or notification ID | Own persistent notifications and read state. |
| POST /slack/actions | Signed interaction payload | Acknowledge verified interaction and apply through normal decision processing. Require freshness, trusted message binding and a verified mapping from Slack workspace/user to an eligible Grafana actor. |

Paths in the table are relative to the API prefix. Use 400 for malformed fields, 401 for missing authentication, 403 for explicit denied management or voting operations on visible objects, 404 for unavailable or concealed targets or objects, and 409 for stale revisions or conflicting transitions. Return the current operation state for valid idempotent repeats. Never include credentials or restricted routing and connection metadata in payloads. Treat justification and provider-supplied labels as text.
