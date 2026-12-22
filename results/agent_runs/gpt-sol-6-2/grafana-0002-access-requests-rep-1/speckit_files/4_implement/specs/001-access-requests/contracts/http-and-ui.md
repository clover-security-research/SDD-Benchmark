# HTTP and UI Contract

Use Grafana JSON request/response and error conventions. Routes below are proposed under `/api/access-requests`. Human operations require signed-in Grafana users, including basic role None. Exclude service accounts and anonymous identities. Resolve explicit owning-org hints server-side without changing session org; reauthorize each operation against that scope.

| Method and suffix | Input | Success |
|---|---|---|
| POST /preview | Owning org hint, typed target, explicit typed home, optional server-verified dashboard context | 200 with viewer-projected card, enabled entitlements, duration defaults/ceilings and allowed actions |
| POST /requests | Preview fields plus entitlement, duration seconds or permanent marker, justification and idempotency key | 201 with request snapshot projection, status and canonical request URL. Replaying identical input returns the same record. |
| GET /requests | `view=mine\|inbox`, optional state and opaque cursor | 200 with projected paginated summaries scoped to the actor and relevant owning orgs |
| GET /requests/{id} | Request ID | 200 with projected snapshot, timeline, state, grant end if visible and authorized actions |
| POST /requests/{id}/decisions | Approve or deny | 200 with resulting request projection. Replay of the same actor decision returns its existing outcome. |
| POST /grants/{id}/extensions | Explicit target/home context, duration and justification plus idempotency key | 201 with linked request, subject to ordinary submission checks |
| POST /grants/{id}/revoke | Grant ID | 202 with current or pending reversal status |
| GET, PUT, DELETE /policies/{kind}/{id} | Owning org and home, policy fields on PUT, expected revision on writes | 200 with policy and effective policy source, or 204 on deletion |
| GET, PUT /org-settings | Owning org, enablement and elevation settings, default and delegations, expected revision | 200 with sanitized settings |
| POST /schedule-sources/test | Owning org, authorized home/source reference or proposed config and test identity | 200 with redacted connection and matching diagnostics |
| GET /notifications | Cursor | 200 with recipient-scoped projected notices and canonical links |
| POST /slack/actions | Slack signed callback payload | Acknowledge after authenticating and durably accepting a bound action. The shared decision path rechecks the mapped actor and the current request before mutation. |

Use ordinary unavailable responses for unknown or non-disclosable targets, cross-org access when disabled, and records the viewer cannot see. For visible records, return 403 for forbidden operations, 400 for invalid inputs or home/context mismatches, and 409 for stale revisions, changed idempotency payloads or incompatible lifecycle state. Invalid Slack origin, timestamp, message binding or identity prevents all mutations. Bind callbacks to the installation, posted message, action and request. Webhook-only contacts without verification link to Grafana and receive status follow-ups when edits are unavailable.

## User interactions

- Eligible resource access errors link to the shared request form. Team pages expose Join. Dashboard and org menus expose elevation when enabled. The form submits a server-resolved explicit home and displays only the preview projection.
- My requests and the approver inbox provide state filters. The request page shows current state, eligible actions and a projected timeline. Email links land on this page after authentication. After access becomes effective, the open requester page checks access and navigates to the canonical resource link; a concurrent withdrawal or deletion shows the resulting state instead.
- Place policy controls next to Permissions on folder, team and data source pages. Org settings expose admission, role controls, delegation and defaults. Display inherited source and sanitized schedule test results.
- Use typed server-generated links for resources and requests. No credentials or private metadata in URLs, payload projections, email or Slack rendering. A shared Slack message uses only fields authorized for the configured destination.
