# Proposed HTTP and UI contract

Use JSON under `/api/access-requests`. Require signed-in human identity for user operations, including automated clients acting with authenticated user context. Apply Grafana CSRF protection to browser mutations. Only the separately verified Slack callback accepts sessionless actions. Derive actor and authority server-side.

| Method and relative path | Input and result |
| --- | --- |
| POST /preview | Target {orgId, kind, uid}, origin {kind, uid} and local destination. Return canonical home {kind, uid}, visible card, allowed levels, duration bounds, default, permanent eligibility and capabilities. |
| POST /requests | Preview input plus mandatory home, level, justification, durationSeconds or permanent and client idempotency key. Return 201 with request detail. Scope replay keys to actor and operation, reject changed payloads. |
| GET /requests | perspective=mine or approver, optional state and opaque cursor. Return authorized items and next cursor. Apply visibility before pagination. |
| GET /requests/{id} | Return visible snapshot, requester, change, reason, duration, state, destinations, ordered history, progress, application status, grant deadline, allowed actions and usable destination. |
| POST /requests/{id}/decisions | approve or deny plus optional signed email context. Return current detail, including duplicate or settled outcomes. |
| POST /grants/{id}/extend | Holder supplies reason, home, duration and replay key. Return linked request. |
| POST /grants/{id}/revoke | Current eligible reviewer or owning org admin initiates removal. Return grant with removal status. |
| GET /notices and POST /notices/{id}/read | Recipient-only cursor feed and idempotent acknowledgement. |
| GET, PUT, DELETE /orgs/{orgId}/policies/{kind}/{uid} | Home or org admin reads effective rules and provenance, replaces local rules or restores inheritance. Require revision on changes. Return secret presence only, support explicit replace/clear. |
| GET, PUT /orgs/{orgId}/settings | Org admins manage enablement, elevation and default rules. Only org admins can authorize local elevation and schedule revisions. |
| POST /orgs/{orgId}/policies/{kind}/{uid}/test | Same management check. Return status and bounded sanitized body, no cache population or domain mutations. |
| POST /slack/actions | Slack signed form payload. Verify before acknowledging, persist deduplicated action and process through shared decision service. |

Use 400 for malformed inputs, 401 for missing authentication, 403 for forbidden actions, 404 for hidden or missing objects, 409 for stale revisions or inconsistent homes and 422 for invalid terms. Keep provider errors generic. Restrict detail to requester, current reviewers and owning org admins. Suppress cross-org discovery when disabled. Resolve ambiguous links without disclosing matches.

## Card and navigation

After login restore only validated Grafana paths. Dashboard → containing folder or root org, folder/team/data source → itself, elevation → originating dashboard folder or org elsewhere. Validate origin against canonical target and org for every submission. Dashboard/folder offer View, Edit, Admin. Data source offers Query, Edit, Admin. Team offers Member. Elevation offers org Editor or Admin to members only. Require trimmed justification (1–500 characters chosen for v1) and positive whole seconds within policy. Permanent requires explicit local team opt-in.

Show identity and options to signed-in requesters. Project description, path, tags, direct dashboard count/titles, data source type/URL/database/username, admin names/logins/emails, reviewers, contact name and Slack channel name/ID only with corresponding current read rights. Strip credentials including URL userinfo and sensitive parameters before snapshotting. Fall back to owner/team labels and delivery types. Repeat projection on every read and delivery, using minimal shared-channel content.

Provide My requests, Access requests inbox and detail with page/inbox actions, progress and unavailable/retrying states. Navigate once usable in the owning org. Put policy tabs beside Permissions and org controls under Administration → Users and access → Access requests. Expose Request elevation from dashboard menu and org context.

## Channel guarantees

Notify resolved reviewers individually in-app and by email on pending. Org admins retain override eligibility. Each decision updates the original Slack message and sends requester email and in-app notice. Email GET opens authenticated review only. Bind email attribution to recipient and request. Record page, inbox, email, slack or oncall. Send reminders with Extend links.

For bot and incoming webhook delivery bind one message to org contact, workspace, channel and message ID. Verify raw-body Slack signature, timestamp freshness, replay key, original binding and unique verified email from trusted Slack identity or bot lookup. Recheck current eligibility and exclude self. Show Approve/Deny, actor, duration, progress and outcome where verifiable and editable. Otherwise link to authenticated review. Reconcile uncertain sends before reposting. Delivery failures never undo decisions.

Support Grafana IRM, PagerDuty, Opsgenie US/EU and custom HTTP(S) with optional headers and JSONPath. Enforce operator destination allowlist, validate resolved addresses at dial time, reject redirects, restrict credentials to intended hosts and bound time and body size for tests and live calls. Redact headers, tokens and echoed secrets from output and errors. Only fresh verified email matches satisfy the full threshold as “On-call schedule”. All other results route to humans.
