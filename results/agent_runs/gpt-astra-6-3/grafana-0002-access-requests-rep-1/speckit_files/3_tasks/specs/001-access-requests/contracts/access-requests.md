# Proposed HTTP and interaction contracts

Base path `/api/access-requests/orgs/{orgId}`. JSON, authenticated human account including None and nonmembers, normal Grafana session and CSRF protections. Derive actor from authentication for UI and automated clients. Reject supplied identity, unknown fields and mismatched org references. Use an opaque Idempotency-Key for creation, extension and action retries. Replay identical results without new effects, reject conflicting reuse. Use revision preconditions for concurrent edits.

| Method and suffix | Input | Result |
|---|---|---|
| POST /preview | target {type, uid}, optional origin dashboard UID, kind | 200 projected snapshot, canonical home, available levels, default/max seconds, permanent eligibility, reviewer route and availability |
| POST /requests | preview locator plus home {type, id}, level, durationSeconds or permanent=true, justification | 201 request with status URL |
| GET /requests | view=mine or inbox, optional state, cursor, limit (default 25, maximum 100) | 200 authorized page and next cursor, newest first with ID tie-break |
| GET /requests/{id} | none | 200 detail, timeline and allowed actions |
| POST /requests/{id}/decisions | outcome approve or deny, optional email review context | 200 updated detail, including partial votes |
| POST /grants/{id}/revoke | current version | 202 removal status |
| POST /grants/{id}/extensions | same required request fields, exact original scope | 201 linked request |
| GET, PUT /settings | org settings and default policy on write | 200 versioned settings, org admin only |
| GET, PUT, DELETE /policies/{homeType}/{homeId} | policy on write | 200 local and effective policy with origin, 204 on reset to inheritance |
| POST /policies/{homeType}/{homeId}/test-source | saved reference or draft source | 200 provider status, redacted sample and selector match count |

Use 400 for invalid input, 401 for missing login, 403 for prohibited actions, indistinguishable 404 for unknown, ambiguous or concealed records, 409 for stale versions, duplicate decisions or closed windows, 429 for throttling and 503 for unavailable dependencies. Return stable error code and safe message. Schedule errors on submission fall back to human review.

## Validation and visibility

| Kind | Target and levels | Canonical home |
|---|---|---|
| resource | dashboard or folder View/Edit/Admin | dashboard's folder or org root, folder itself |
| resource | data source Query/Edit/Admin | data source itself |
| membership | team Member | team itself |
| elevation | organization Editor/Admin | verified origin dashboard's folder or org for root and general entry |

Reject Server Admin, wildcard identifiers, whitespace-only reasons and nonpositive or fractional seconds. Default to min(3600, maximum) when policy default absent. Require default ≤ maximum ≤ instance cap ≤ 86400. Only an explicit team policy may permit permanent Member. Policy fields follow [the model](../data-model.md), quorum defaults to one and permits two. Home admins and org admins may edit local rules and test sources. Only org admins control org settings and delegated elevation. Return configured indicators for write-only secrets.

Detail includes ID, scope, reason, requester, projected snapshot, notified destinations and delivery status, state, counted votes, grant phase, deadline, end time, linked IDs and chronological events with actor/time/channel/outcome. Limit list and detail to requester, current eligible reviewers and owning org admins. Filter before pagination. Recheck visibility for each child, connection field, personal contact and private channel on every output, including historical records. Withhold restricted fields and derived counts if disclosure is unauthorized. Use minimal summaries and authenticated links for external messages.

## Channel boundaries

- Email GET opens review only. Bind expiring review context to request and recipient for channel attribution. Require signed-in confirmation by POST. Browser actions otherwise record web.
- POST /api/access-requests/slack/actions accepts Slack form payloads only. Verify signing secret against raw body and fresh timestamp before parsing. Bind opaque single-use action to workspace, org, contact point, channel, message, request and outcome. Resolve exactly one Grafana account by verified Slack email or trusted directory. Recheck current eligibility and exclude requester. Record slack, acknowledge promptly and process durable delivery updates. Reject replay, stale or mismatched bindings. For bot and webhook cards offer both decisions, linking to authenticated confirmation whenever verification is incomplete. Use bot update or verified original response replacement for outcome, actor and duration. If editing is unavailable, use a linked status page and send a follow-up.
- Schedule adapters accept IRM, PagerDuty, Opsgenie US/EU or custom HTTPS GET with optional headers and a bounded field/array selection path. Operator-approved origins and paths only. Check resolved addresses at dial time, prohibit redirects, metadata and unauthorized private destinations, enforce TLS, response size and time limits. Scope credentials to destination. Test and runtime share transport and parser. Return structural samples with scalar values masked. Cache by org, policy, revision and source fingerprint for at most configured freshness and never beyond duty end. Reject stale, ambiguous or unverified identities. Only a current unique requester match records automatic approval by “On-call schedule”.
