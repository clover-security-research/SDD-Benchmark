# Data Model: Access Requests

The Access Requests service owns workflow state and grant provenance. It references Grafana users, organizations, resources, teams, and permissions by their stable identifiers; it does not duplicate or directly mutate the domain ACL schema. Persist timestamps in UTC. Keep any serialized provider/policy snapshots in text columns compatible with Grafana's supported SQL dialects.

## Entities

### Access Request (`access_request`)

| Field | Type | Rules |
|---|---|---|
| `id` | integer / public ID | Primary key; public API exposes an opaque stable ID |
| `uid` | string | Unique, immutable request identifier |
| `requester_id` | user ID | Required; must identify the signed-in actor |
| `source_org_id` | org ID | Organization from which request was initiated |
| `target_org_id` | org ID | Owning organization; equals source org unless validated cross-org flow |
| `target_kind` | enum | `dashboard`, `folder`, `datasource`, `team`, or `organization` |
| `target_id` | string | Stable domain UID/ID; must be resolved in `target_org_id` |
| `request_type` | enum | `resource_permission`, `team_membership`, or `organization_role` |
| `requested_access` | enum/string | Allowed level for target type: View/Edit/Admin, Query/Edit/Admin, membership, Editor/Admin |
| `duration_seconds` | integer or null | Positive and within instance and resolved policy maxima; null only for policy-permitted permanent team membership |
| `justification` | string | Required, trimmed, length-bounded plain text; no HTML rendering |
| `home_kind` | enum | `folder`, `datasource`, `team`, or `organization` |
| `home_id` | string | Resolved home reference used to select policy |
| `resource_summary` | text/JSON | Sanitized snapshot for request/review; excludes credentials and protected resource payloads |
| `policy_snapshot` | text/JSON | Immutable approved-policy inputs and resolved approver subjects for this request |
| `required_approvals` | small integer | 1 or 2, frozen at submission |
| `state` | enum | `pending`, `approved`, or `denied` |
| `created_at`, `updated_at` | timestamp | Required; server-generated UTC |
| `decided_at` | timestamp/null | Set when a final decision is reached |
| `extension_of_grant_id` | grant ID/null | Set for an extension; extension is a distinct request |
| `idempotency_key` | string/null | Optional caller-supplied deduplication token, unique per requester/organization when present |

Indexes: `(target_org_id, state, created_at)`, `(requester_id, state, created_at)`, `(home_kind, home_id, state)`, and unique `(requester_id, target_org_id, idempotency_key)` when the key is present.

### Approval Policy (`access_request_policy`)

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `org_id` | org ID | Required tenant boundary |
| `home_kind`, `home_id` | enum/string | Pair identifies folder/team/data source/organization home; unique per home |
| `required_approvals` | small integer | 1 or 2 |
| `allowed_request_types` | text/JSON | Non-empty list compatible with the home type and org role-elevation setting |
| `default_duration_seconds` | integer | Positive; not above the policy maximum |
| `maximum_duration_seconds` | integer | Positive and no greater than the configured instance maximum |
| `allow_permanent_team_membership` | boolean | Valid only for team policy |
| `slack_destination_ref` | string/null | Reference to action-capable configured destination; never contains a token or signing secret |
| `on_call_source_id` | ID/null | Reference to a securely stored source configuration |
| `created_by`, `updated_by` | user IDs | Auditing fields; changes require home administrator or org administrator |
| `created_at`, `updated_at` | timestamps | Server-generated UTC |

### Policy Approver (`access_request_policy_approver`)

| Field | Type | Rules |
|---|---|---|
| `policy_id` | policy ID | Foreign key |
| `subject_type` | enum | `user` or `team` |
| `subject_id` | stable ID | Must resolve in policy organization |

The composite key is `(policy_id, subject_type, subject_id)`. At request creation, resolve teams to eligible users and exclude the requester; save the resolved user set in the request's policy snapshot. If it is empty, route to organization administrators and preserve pending state.

### Decision (`access_request_decision`)

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `request_id` | request ID | Foreign key |
| `decider_user_id` | user ID/null | Required for human decisions; null for provider decision |
| `decider_source` | string/null | On-call schedule/provider identity for automatic decision |
| `outcome` | enum | `approved` or `denied` |
| `channel` | enum | `grafana`, `slack`, or `on_call` |
| `created_at` | timestamp | Server-generated UTC |
| `external_action_id` | string/null | Slack action/notification association; unique when present to reject replay |

One request can have at most one decision per resolved approver. A request requiring one approval finalizes on the first authorized decision; with two approvals, any denial finalizes denial and approval finalizes only after two distinct authorized users approve. Decisions and request state transition atomically.

### Request Event (`access_request_event`)

Append-only journal for submission, decision, grant application, reminder, expiry, revocation, and relevant failure/retry state. Fields: event ID, request ID, optional grant ID, event type, actor user/provider, channel, timestamp, and bounded structured detail. The detail must not contain provider credentials, Slack signing data, or data source secrets. Visibility follows authorization for the parent request/grant.

### Access Grant (`access_grant`)

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `uid` | string | Unique stable identifier |
| `request_id` | request ID | Unique; one grant per approved request |
| `org_id`, `user_id` | IDs | Tenant and beneficiary |
| `target_kind`, `target_id` | enum/string | Grant target |
| `granted_access` | enum/string | Exactly the approved access level |
| `state` | enum | `applying`, `active`, `expired`, `revoked`, or `failed` |
| `starts_at`, `ends_at` | timestamps/null | UTC; `ends_at` null only for permitted permanent team membership |
| `revoked_by` | user ID/null | Set for early revocation |
| `ended_at` | timestamp/null | Set on expiry/revocation |
| `version` | integer | Compare-and-swap for idempotent transitions |
| `created_at`, `updated_at` | timestamps | Server-generated UTC |

Index due grants by `(state, ends_at)` and reminders by `(state, ends_at)`. A pending extension never updates the active grant's `ends_at`; approval creates a separate grant/extension event and applies its effect according to the service's extension operation.

### Grant Mutation (`access_grant_mutation`)

Records each domain side effect attributable to a grant: mutation ID, grant ID, mutation kind, target/assignment reference, serialized before/current values where required for conditional restoration, whether membership was created by this grant, apply state, and removal state. Store a separate row per effect. Do not serialize secrets. Reversal removes only grant-owned assignments; role restoration and membership removal occur only if current state still matches the grant-owned state and no independent mutation is detected.

### Notification Delivery (`access_request_delivery`)

Durable outbox/delivery record: ID, request ID, optional grant ID, recipient user ID, channel (`in_app`, `email`, `slack`), event key, destination reference, delivery state (`pending`, `sent`, `retryable_failure`, `permanent_failure`), attempt count, last attempt/error code, external message reference, and timestamps. Unique `(event_key, recipient_user_id, channel)` prevents duplicate logical notifications. Persist only safe provider response identifiers, not secret payloads.

### On-call Source Configuration (`access_request_on_call_source`)

Configuration metadata includes ID, org ID, provider type (`irm`, `pagerduty`, `opsgenie`, `custom_https`), non-secret endpoint/schedule selectors, secure-secret reference, enabled state, last test result/time, and audit fields. Provider tokens and custom authorization values live in Grafana secure storage. Custom endpoint validation rejects unsupported schemes, unsafe IP ranges, and unsafe redirects; lookup requests have bounded deadlines and response sizes.

### Organization Settings (`access_request_org_settings`)

One row per org: `org_id`, `enabled`, `role_elevation_enabled`, default-policy reference or value, `cross_org_requests_enabled`, updater, and timestamps. Instance-wide enablement, hard maximum duration (at most 24 hours), default maximum (8 hours), and cross-org operator permission are instance configuration/feature-toggle values; organization settings cannot broaden them.

## Relationships

```text
Policy 1 ── * PolicyApprover
Request 1 ── * Decision
Request 1 ── * RequestEvent
Request 0..1 ── 1 Grant
Grant 1 ── * GrantMutation
Request/Grant 1 ── * NotificationDelivery
Policy 0..1 ── 1 OnCallSourceConfiguration
Organization 1 ── 1 OrganizationSettings
```

## Validation and Security Rules

- Resolve resource and home inside a server-validated organization boundary. For cross-org access, require both the instance setting and owning organization's setting; do not trust client-supplied org/home IDs.
- Enforce requested access/type against the resolved policy, organization role-elevation setting, and instance duration maximum on the server.
- Require authenticated human users for creation and decisions; do not permit service actors to satisfy a human approval unless explicitly authorized through the integrated workflow contract.
- Exclude requester from approvers. Re-evaluate authority when deciding; a stale policy snapshot does not preserve revoked authority.
- Limit justification and summary lengths, render them as text, and omit credentials/secret fields from all resource summaries and event payloads.
- Make decisions, grant application/removal, Slack action consumption, and notification dispatch idempotent. On-call positive verification is the only automatic approval path.
- Instance duration defaults to eight hours and cannot exceed 24 hours. The organization/policy maximum may be smaller. Only team policy can permit permanent membership.

## State Transitions

```text
Request: pending ── authorized approval threshold reached ──> approved
         pending ── any authorized denial ──────────────────> denied

Grant:   applying ── all grant mutations applied ──────────> active
         applying ── unrecoverable apply error ─────────────> failed
         active ──── ends_at reached and reversal succeeds ─> expired
         active ──── authorized early revocation ──────────> revoked
```

Partial grant application remains retryable in `applying`; reconciliation re-checks mutation ownership before applying or reversing. State updates use conditional writes/version checks, and each transition appends a request event in the same transaction where possible.
