# Access requests HTTP and UI contract

Proposed JSON namespace `/api/access-requests`. Endpoints below are relative to it. Authenticated browser sessions use Grafana's usual CSRF protections. Programmatic clients must represent an authenticated human user for requester and voting operations. The server derives actor, channel and organization authority. Times are RFC 3339 UTC, durations integer seconds.

| Method and path | Input and result |
| --- | --- |
| POST /preview | Target {orgId, kind, uid}, optional contextDashboardUid, home reference, level, duration or permanent flag and justification. Return viewer-filtered card, allowed levels and duration defaults. Permit partial form values for preview. |
| POST /requests | Same subject and context, chosen home, level, duration and reason, plus Idempotency-Key. Resolve and compare home to canonical home. Return 201 with request ID, pending or completed state and card. Exact replay returns same ID. |
| GET /requests?view=mine or inbox | Optional state, opaque cursor, bounded limit. Return items and next cursor after per-request authorization. |
| GET /requests/{id} | Request state, card, timeline, allowed actions, grant status and authorized local target link when effective. Poll while pending. |
| POST /requests/{id}/decisions | Vote approve or deny. Return current state and distinct eligible vote count. Same vote replay returns current result. A conflicting repeat or losing terminal race returns conflict. Email opens the authenticated request via GET and requires a separate deliberate decision. |
| POST /requests/{id}/cancel | Requester only, pending only. Return updated state. |
| POST /grants/{id}/extensions | Holder supplies reason, duration and idempotency key. Resolve live policy and produce linked request. Expired grant returns conflict with fresh-request action. |
| POST /grants/{id}/revoke | Current eligible approver or owning org admin. Return grant state, or 202 with status link during durable cleanup. |
| GET /notices; POST /notices/{id}/read | Paginated personal in-app notices and read acknowledgement. Re-authorize any linked content. |
| GET, PUT /orgs/{org}/settings | Org admin reads or updates organization controls, default policy and org-role delegation. Writes use revision precondition. |
| GET, PUT, DELETE /orgs/{org}/policies/{homeKind}/{homeId} | Home or owning org admin reads effective policy including inheritance origin, replaces local override or restores inheritance. Validate scoped references, quorum, limits and revision. Org default is managed via settings. |
| POST /orgs/{org}/policies/{homeKind}/{homeId}/test-source | Authorized policy manager submits draft or saved source reference. Return bounded status, selector match count and redacted response shape. Omit credentials, header values and raw personal data. |
| POST /integrations/slack/interactions | Verify Slack signature and timestamp on raw body, replay guard, installed workspace/app, request/contact point binding and unique verified-email identity. Queue decision with channel Slack after verification and recheck current eligibility at commit. Unverifiable actions return a neutral response with Grafana link and zero mutations. |

Use 400 for malformed inputs, 401 for missing authentication, 403 for visible but forbidden actions, 404 for inaccessible private records, 409 for stale version or incompatible state and 422 for visible policy violations. Nonmembers supply a specific owning organization from the shared link. Never search all organizations for a matching UID. Collapse unknown, ambiguous and private resolution failures into the same generic unavailable projection for unentitled viewers. No mutation is allowed when canonical resolution fails.

## Card and navigation

Dashboard/folder options are View/Edit/Admin, data source options Query/Edit/Admin, team option Member, elevation Editor/Admin. Denied routes render the shared form for signed-in users including None before any admin-only page guard can hide the entry point. Use the same card on preview, request detail, inbox and confirmation. The minimum card contains caller-supplied reference, requested level, duration, reason and safe routing status. Recheck field-specific permissions before projecting saved or live titles, folder paths, descriptions, tags, direct dashboard count/titles, data source type/URL/database/configured username, admin names/logins/emails, approver identities, contact point and Slack channel name/ID. Strip credentials from URLs. Never serialize a hidden field to the client. Redact channel deliveries to the information appropriate to every recipient or use a minimal card linking back to Grafana.

Dashboard menu opens org elevation with the dashboard context. Add team Member request and adjacent Permissions/policy views for home admins. Administration → Users and access → Access requests hosts org settings and policy management. Requester history supports state filters. Authorized inbox rows open detail with current actions and timeline. Only navigate to a server-constructed, same-instance target in the owning org after confirmed usable access.
