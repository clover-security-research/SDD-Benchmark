# Data Model: Access Requests

The feature records live in Grafana's SQLStore. All records are scoped by the owning organization. Request summaries are sanitized snapshots for the requester and authorized reviewers; they never include secret values. Records include creation/update timestamps and actor IDs where applicable. The migration is append-only and adds indexes for organization, requester, approver inbox, home, status, and due-time scans.

## Access Request

Represents a request for a resource level, team membership, or organization role elevation.

| Field | Description |
| --- | --- |
| `id` | Stable request identifier. |
| `org_id` | Owning organization whose policy governs the request. For cross-organization requests, this is the resource-owning organization. |
| `requester_user_id` | Signed-in user who submitted the request. |
| `kind` | `dashboard`, `folder`, `datasource`, `team_membership`, or `org_role`. |
| `target_uid` | Resource UID or team UID; unset for organization role elevation. |
| `requested_access` | Kind-specific level: dashboard/folder `view`, `edit`, `admin`; datasource `query`, `edit`, `admin`; team `member`; org role `editor` or `admin`. |
| `home_kind`, `home_uid` | Canonical policy home: containing folder, folder, datasource, team, or organization. Organization home UID may be empty. |
| `justification` | Requester's explanation, bounded by API validation. |
| `requested_duration` | Positive duration, or permanent only for team membership when policy permits. |
| `summary` | Sanitized resource/admin/approver summary captured for review. No credentials or secure values. |
| `policy_revision` | Policy revision evaluated when submitted, for audit and decision context. |
| `status` | `pending`, `approved`, or `denied`. Only `pending` may transition to a decision state. |
| `extension_of_grant_id` | Optional active grant the request proposes to extend. |
| `created_at`, `updated_at`, `resolved_at` | UTC lifecycle timestamps. |

**Validation and transitions**:

- Target and home are resolved by the server; clients cannot choose an arbitrary home or approver list.
- The target must exist and remain the same target at request creation and grant application. A missing or moved target cannot be substituted silently.
- The request kind and access level must be allowed by the effective policy and organization/instance controls.
- Requested duration must not exceed the effective policy maximum or instance maximum. A permanent team request is valid only when the team policy permits it.
- `pending -> approved` or `pending -> denied` is serialized and atomic with decision recording. Later decisions do not change a resolved request.
- Extension is a new request linked to an active grant. Its approval moves the existing grant end time; it does not create a second concurrent grant.

## Approval Policy

Defines the rules used for a canonical home. Policy data is versioned so request and decision history can identify which policy governed submission.

| Field | Description |
| --- | --- |
| `id` | Stable policy identifier. |
| `org_id` | Owning organization. |
| `home_kind`, `home_uid` | Unique policy home key. |
| `approver_user_ids` | Optional explicitly named users. |
| `approver_team_ids` | Optional explicitly named teams. |
| `required_approvals` | `1` or `2`. |
| `allowed_kinds` | Request kinds allowed for the home. |
| `default_duration`, `maximum_duration` | Durations used to populate and constrain request choices. |
| `allow_permanent_team_membership` | Whether team membership can be permanent. False for all other request kinds. |
| `slack_contact_point_uid` | Optional existing same-organization Slack contact point reference; no credentials are copied into this record. |
| `on_call_source` | Optional provider kind and secure configuration reference. Secret values are stored using Grafana secure settings. |
| `revision`, `updated_by`, `updated_at` | Policy history metadata. |

**Validation and resolution**:

- Folder requests use the nearest folder ancestor with a defined policy; a descendant policy overrides its ancestors.
- Team, datasource, and organization requests resolve to the policy for that exact home.
- Empty explicit approvers means ask home administrators. Organization administrators may always view and decide requests in their organization.
- Remove the requester from eligible approvers. If no eligible approver remains, route to organization administrators; never permit self-approval.
- If an on-call source cannot confirm a current assignment, continue with the human approver set.
- The organization-level Access Requests setting controls whether requests and role elevation are available. Instance configuration controls cross-organization requests and the duration ceiling.

## Decision

An append-only approval, denial, or on-call determination for a request.

| Field | Description |
| --- | --- |
| `id` | Stable decision identifier. |
| `request_id` | Associated access request. |
| `actor_user_id` | Eligible Grafana user for a human decision; absent for provider determination. |
| `outcome` | `approve` or `deny`. |
| `channel` | `grafana`, `slack`, or `on_call`. |
| `actor_label` | Verified actor or provider/schedule identity displayed in history. |
| `provider_reference` | Optional non-secret provider schedule/action reference. |
| `created_at` | UTC decision time. |

**Rules**: A human actor must be an eligible approver or organization administrator at decision time and cannot be the requester. For one required approval, the first valid decision resolves the request. For two approvals, any denial resolves immediately; otherwise two approvals resolve approved. A decision and request status update commit together. Repeated Slack callback deliveries are idempotent.

## Access Grant

Represents the access mutation applied after an approved request.

| Field | Description |
| --- | --- |
| `id` | Stable grant identifier. |
| `request_id` | Approved request that created or extended the grant. |
| `org_id`, `user_id` | Owning organization and grantee. |
| `target_kind`, `target_uid`, `access_level` | Granted resource, membership, or role. |
| `starts_at`, `ends_at` | UTC active window; `ends_at` is absent only for policy-permitted permanent team membership. |
| `status` | `active`, `expired`, or `revoked`. |
| `applied_effect` | Structured record of the change this grant made, prior state, applied state, and ownership needed for safe reversal. Contains no credentials. |
| `last_reminder_at` | Ensures the 15-minute expiry reminder is sent once. |
| `created_at`, `updated_at`, `revoked_by` | Grant lifecycle audit metadata. |

**Reversion rules**:

- Revert through the owning Grafana service and remove only the effect attributable to this grant.
- If access existed before the grant, do not remove it on expiry. If current state has changed independently since application, preserve the independent change rather than restoring a stale snapshot.
- For temporary organization role elevation, restore the prior role only if the current role still equals the role applied by this grant; otherwise preserve the newer role.
- Cross-organization approval first establishes membership with no basic role through the organization service, then applies the requested resource permission. Track both effects for expiry or revocation.
- Expiry and revocation are idempotent transitions from `active`; the worker must retry partial failures without duplicating or broadening access.

## Request Event and Notification Outbox

Feature-owned append-only events provide the request history and in-app inbox state; outbox delivery records make email and Slack notification attempts retryable.

| Field | Description |
| --- | --- |
| `id` | Stable event or delivery ID. |
| `request_id`, `grant_id` | Related request or grant, if applicable. |
| `org_id`, `actor_user_id` | Tenant scope and actor. |
| `event_type` | Request created, decision recorded, grant applied, grant reverted, policy changed, reminder due, or delivery result. |
| `channel`, `recipient_user_id` | Optional delivery destination and recipient. |
| `payload` | Minimal, sanitized event context. No credentials or secret values. |
| `delivery_status`, `attempt_count`, `next_attempt_at` | Outbox state for retryable messages; absent for history-only events. |
| `created_at`, `delivered_at` | UTC event/delivery timestamps. |

The inbox API derives requester and approver views from request state and event records. A user sees only requests they submitted or are currently authorized to review; organization administrators can see requests in their organization.
