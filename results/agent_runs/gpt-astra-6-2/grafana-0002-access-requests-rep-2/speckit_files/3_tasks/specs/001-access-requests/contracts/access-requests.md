# Access request interfaces

All paths below use the proposed `/api/access-requests` prefix. Grafana authenticates a human principal for every operation except the Slack callback. Use the same handlers and validation for browser and programmatic callers. Protect session-authenticated writes with Grafana's CSRF middleware. Derive the requester, actor, time and channel on the server.

## Submit and review

| Operation | Input and result |
| --- | --- |
| `POST /preview` | Accept `targetOrgId`, `kind`, `target` and optional `home`. Return the canonical target and home, projected summary, safe routing label, allowed levels, term bounds, default term and availability. A preview has no side effects. |
| `POST /requests` | Require the canonical keys from preview plus `level`, `durationSeconds` and trimmed, nonempty `justification` (up to 1,024 characters). Recompute the owner, home, policy, eligibility and availability at submission. Return 201 and the request card, including its ID. Bind an optional `Idempotency-Key` to actor, organization, operation and body. An identical retry returns the original result. Changed input under the same key returns 409. |
| `GET /requests?view=mine\|inbox&state=Pending&cursor=…` | Return `{items,nextCursor}` in stable newest-first order. Paginate *after* applying visibility and state filters. Mine follows the requester across owning organizations. Inbox selects requests visible to this approver in the selected organization. |
| `GET /requests/{id}` | Return the card, viewer-allowed actions and a chronological timeline with actor, time, channel and outcome. Expose an applied grant ID and end time to its audience. The blocked resource page polls this operation while pending. On application, switch to the owning organization if needed and retry the ordinary resource route. |
| `POST /requests/{id}/decisions` | Accept `{"decision":"approve"}` or `{"decision":"deny"}`. Authenticate the eligible person, including signed-in email arrivals, then record one vote. Return the current card. Repeating an identical recorded vote returns its existing result. A conflicting vote or a new vote after closure returns 409. |
| `POST /requests/{id}/cancel` | Only the requester may cancel a pending request. Return the updated card. |
| `POST /requests/{id}/extensions` | Accept `durationSeconds` and `justification`. Only the beneficiary of a currently active timed grant may submit. Return 201 with a new pending request linked to the same grant. On approval atomically check the current deadline and active state, then add the approved term to the previous end time. |
| `POST /grants/{id}/revoke` | A current eligible decision maker or owning org admin may end an active grant. Return the updated grant/card once ordinary effective access reflects the change. |
| `GET /notifications?cursor=…` | Return the signed-in recipient's paged in-app submission, decision, reminder and lifecycle notices, each linked to its authorized card. |

Use an opaque UID for each resource and a decimal org ID encoded as a string for an org reference in `{kind,uid}`. A missing org hint can resolve a local link in its established org context. An ambiguous link requires a qualified target. Never search all organizations by UID and pick the first match. Requests for a different org require explicit owner context. Cross-org admission is limited to resource requests under the operator setting. Membership creation at None occurs on approval.

| Request kind | Target | Canonical home | Level |
| --- | --- | --- | --- |
| `resource` | dashboard | containing folder, or owning org at the root | View, Edit, Admin |
| `resource` | folder | that folder | View, Edit, Admin |
| `resource` | datasource | that data source | Query, Edit, Admin |
| `membership` | team | that team | Member |
| `elevation` | dashboard or org | dashboard's containing folder or owning org | Editor, Admin in the owning org |

A positive integer term must fit the effective policy and instance ceiling. An explicit null term denotes permanent Member and requires the team policy to permit it. The requester supplies the source dashboard for dashboard-originated elevation. The server resolves the privilege scope to the owning org and checks the explicit org delegation there.

Use 400 for malformed input or invalid bounds, 401 for a missing authenticated principal, 403 for a disallowed action on a visible object, 404 for an unavailable preview or invisible target/request, and 409 for state or version conflicts. Include a safe message and stable reason code. Disabled cross-org previews and missing targets use the same generic response. A pending request with insufficient eligible approvers remains readable and shows approval unavailable.

## Card projection and decision authority

Render one shared card from a server-authorized projection of the stored submission snapshot. Show safe identification, requested level, term, reason, request status, approval progress and routing label. Independently check current permissions before returning title/path, tags, description, direct child titles/counts, data source type/URL/database/username, admin names/logins/emails, contact point and Slack channel name/ID. Omit restricted fields entirely, including in lists, email, Slack and diagnostic output. Strip credentials from URLs. Use an audience-safe Slack message that links to the authenticated detailed card.

Resolve named users and current named-team members by Grafana user ID, or the home admins if no names are configured. Exclude the requester and disabled/ineligible identities. Route to eligible org admins if all local candidates are ineligible. Deduplicate recipients. Org admins have decision authority in their own org subject to four-eyes and the elevation ceiling. Capture submission routing for history and enforce current eligibility for actions. A home-local change cannot authorize elevation beyond the independently recorded org delegation.

## Policy and destination management

| Operation | Authority and behavior |
| --- | --- |
| `GET /orgs/{orgId}/policies/{homeKind}/{homeUid}` | Home or owning org admin sees local override, effective policy, inheritance source and revision. |
| `PUT` or `DELETE` on that path | Home or owning org admin creates/replaces an override or restores inheritance. Require the current revision for updates and deletion. Reject stale edits with 409. |
| `GET` or `PUT /orgs/{orgId}/settings` | Owning org admin reads or updates local enablement, elevation switch and the org default policy. |
| `PUT /orgs/{orgId}/delegations/{homeKind}/{homeUid}` | Only owning org admins set or withdraw the maximum org role and eligible approver users, teams or schedule for this home. |
| `POST /orgs/{orgId}/policies/{homeKind}/{homeUid}/test-source` | A policy admin tests a saved or draft source through the runtime adapter. Return status, selected count and a bounded masked JSON shape/sample. Test mode never votes, grants or populates the decision cache. |

A policy carries allowed kinds, one or two required approvals (default one), user and team identifiers, default/max seconds, team permanent option, optional receiver/integration UID and optional on-call source. Resolve the nearest folder override including ancestors, otherwise the org default. Team and data source policies apply at the target before the org default. Check receiver selection permissions in its owning org. Validate defaults against the same maximum as submissions. Org enablement and delegation always bound the effective result. Return write-only credential fields as configured flags. Omitting a credential preserves it; explicit replacement or removal requires an authorized write.

Gate new previews, submissions and approvals on the `accessRequests` toggle, `[access_requests] enabled` (default false) and the org setting. The operator controls `max_duration` (8h, maximum 24h), `expiry_check_interval` (60s), `cross_org_requests` (true) and `schedule_cache_ttl` (30s). Workers continue processing grant deadlines after disablement.

## On-call source contract

Each backend adapter receives the policy revision, authorized source, org and instant, and returns current assignees with verifiable emails and (when known) the end of their current shift. Grafana IRM resolves the authorized org installation and schedule. PagerDuty reads current on-calls for the configured schedule and resolves user email. Opsgenie uses the configured US or EU endpoint and current recipients for the schedule. Keep credentials bound to their configured provider. Exhaust pagination or treat an incomplete/invalid result as indeterminate. Compare normalized full verified email addresses. Only a current match under an authorized policy may satisfy the human threshold. Absence, unchecked address or lookup failure sends the request to human review.

For custom sources accept an operator-permitted HTTPS destination, optional write-only secret headers and a declarative selection path. Support object keys, integer array indexes and array wildcards ending in email strings (e.g. `rota[*].email`), with bounded traversal and no expression execution. Validate the destination at connection time, enforce operator-approved address ranges and disable redirects. Limit request time, response size and JSON depth. Apply the same rules to draft tests. Mask email values in test samples, omit unrelated values and suppress raw payloads, URLs containing credentials, keys and headers from all diagnostics. Key cached results by org, policy/home revision, source configuration and credential version. Expire at the earlier of configured TTL (default 30 seconds) or known shift change. Never use stale entries on error.

## Delivery and Slack decisions

Submission creates individual email and in-app delivery records per eligible resolved person, plus one delivery for the selected contact-point integration. Each recorded decision creates requester notices and an update for the original Slack delivery. Retries are keyed by event, recipient and channel. The durable timeline remains authoritative when a transport is unavailable. Email links route through Grafana sign-in and open the card. A server-issued, request-bound email context records channel `email` on an explicit authenticated POST. Opening the link or a mail scanner fetching it cannot cast a vote.

Bot mode retains the workspace, channel and message timestamp returned/verified for the original post. On decision edit that message to show the actor, outcome or remaining approvals and grant term. An incoming webhook supports a link to the signed-in card. Enable in-place updates when the installation also has the original message identity and authorized update capability. A webhook-only destination posts a decision follow-up with the original card link when editing is unavailable and exposes this limitation in policy setup. [Slack incoming webhook delivery](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/) and [message update requirements](https://docs.slack.dev/reference/methods/chat.update/).

`POST /slack/interactions/{installationId}` receives a bounded form-encoded Slack payload. Verify the signature over the original bytes and Slack's freshness window using the installation signing secret before consuming any action. Match workspace, channel, message timestamp, bound request and allowed action to the saved delivery. Retrieve the authenticated Slack user's email using the installation's authorized identity lookup and require one eligible Grafana account with that verified email. Recheck eligibility and state through the same decision command. Deduplicate callback retries and repeat votes by the same person across channels. Reject unauthenticated messages without disclosing request details. For a legitimate integration lacking identity lookup or action binding, offer a Grafana sign-in link. Direct actions never accept client-supplied actor, email or channel attribution. [Slack request verification](https://docs.slack.dev/authentication/verifying-requests-from-slack/).
