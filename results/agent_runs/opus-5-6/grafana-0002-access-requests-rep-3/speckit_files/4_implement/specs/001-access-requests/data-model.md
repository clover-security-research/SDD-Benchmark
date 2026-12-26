# Data Model: Access Requests & Just-in-Time Access

**Phase 1 output** | **Spec**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

Migrations go in `pkg/services/sqlstore/migrations/accessrequests_mig.go`, called from `migrations.go`. They always run, whether or not the feature is on. All times are Unix seconds (`BIGINT`). UIDs are `NVARCHAR(40)`. JSON is stored as text.

## access_request

| Field | Type | Notes |
|---|---|---|
| `id`, `uid` | bigint, uid | `uid` is unique across orgs; Slack clicks look it up |
| `org_id` | bigint | Org that owns the target |
| `requester_id` | bigint | Always the signed-in user, never taken from the body |
| `kind` | varchar | `resource`, `team_membership`, `role_elevation` |
| `target_kind`, `target_uid` | varchar | `dashboard`, `folder`, `datasource`, `team`, `org` |
| `level` | varchar | View, Edit, Admin, Query, Member, or role Editor/Admin |
| `duration_seconds` | bigint | 0 means permanent, team membership only |
| `justification` | text | 1–500 characters |
| `home_kind`, `home_uid` | varchar | `folder`, `team`, `datasource`, `org`. Worked out by the server; refreshed at decision time. A dashboard outside any folder has the org as its home |
| `summary` | text (JSON) | Approver summary, with credentials removed before storing. Filtered per viewer on read |
| `state`, `version` | varchar, int | See below; `version` is for compare-and-set |
| `requester_is_member`, `deliverable` | bool | See research R11 |
| `extends_grant_id` | bigint, null | Set for extensions |
| `on_call_check` | varchar | `not_configured`, `on_call`, `not_on_call`, `failed` |
| `slack_contact_point_uid`, `slack_channel`, `slack_message_ts`, `slack_fingerprint` | varchar, null | Where the message was posted |
| `created_at`, `expires_at`, `closed_at` | bigint | `expires_at` = created + 7 days |
| `pending_key` | varchar, null, unique | Hash of org, requester, kind and target while pending; null afterwards. Enforces one pending request |

**Indexes**: unique `uid`; unique `pending_key`; `(org_id, state, created_at)`; `(requester_id, state)`; `(org_id, home_kind, home_uid, state)`; `(state, expires_at)`.

**Fixed after creation** (FR-005): requester, org, kind, target, level, duration, justification.

### States

```text
pending ──► approved
   ├──────► denied      any denial
   ├──────► cancelled   by the requester, or the target or requester was removed
   └──────► expired     7 days without a decision
approved ─► revoked     the grant was ended early
```

An approved request stays `approved` when its grant ends on time. The grant's own state shows that.

## access_request_decision

| Field | Notes |
|---|---|
| `id`, `request_id` | |
| `actor_kind`, `actor_id` | `user` with a user ID, or `on_call` with 0 |
| `outcome` | `approve`, `deny` |
| `channel` | `web`, `email`, `slack`, `on_call` |
| `reason` | Optional, plain text, up to 500 characters |
| `created_at` | |

Unique `(request_id, actor_kind, actor_id)`: the same person counts once. When the request completes, each approver is checked again and no longer eligible approvals are not counted. An `on_call` approval satisfies the whole policy.

## access_request_event

The timeline (FR-048): `id`, `request_id`, `type`, `actor_kind`, `actor_id`, `channel`, `details` (JSON), `created_at`.

Types: `submitted`, `on_call_checked`, `approved`, `denied`, `cancelled`, `expired`, `applied`, `apply_failed`, `extended`, `revoked`, `ended`, `end_failed`, `side_effect_kept`. `details` never holds secrets, and is filtered for requesters.

## access_grant

| Field | Notes |
|---|---|
| `id`, `uid`, `request_id` | `request_id` is unique: one grant per request |
| `org_id`, `user_id`, `kind`, `target_kind`, `target_uid`, `level` | Copied from the request |
| `state` | See below |
| `permanent` | Team membership only |
| `added_org_membership` | The grant added the user to the org with role `None` |
| `membership_claim` | Team membership: `held` or `superseded` |
| `starts_at`, `ends_at` | Set when applied. Null `ends_at` only when `permanent` |
| `state_changed_at` | Read by the cache watcher |
| `end_reason`, `ended_by` | `window_closed`, `revoked`, `given_up`, `target_deleted`, `user_removed` |
| `attempts`, `next_attempt_at`, `last_error` | Retry with backoff, up to 5 minutes apart, no limit on attempts |
| `reminded_at` | 15-minute reminder |

**Indexes**: `(org_id, user_id, state, ends_at)` for the role lookup; `(state, ends_at)` for the sweeper; `state_changed_at`.

### States

```text
applying ──► active ──► ending ──► ended
    │                      └─────► revoked
    └──► ended   (withdrawn before it could be applied)
```

- An elevation counts only while `state = active`, `ends_at > now` and the user is still in the org.
- `ending` means the decision to end is made and cleanup is being retried. An elevation has already stopped here.
- A grant is **overdue** when it is `active` or `ending` more than 2 minutes after `ends_at`.
- `ends_at - starts_at` never exceeds the smallest of the policy maximum, `max_grant_duration` and 24 hours. An extension sets `ends_at` to at most the policy maximum from its approval.
- Removing a user from an org marks their grants `ending` in the same transaction, so re-adding them does not bring an elevation back.

### Ending a grant

1. Set `ending` (compare-and-set). Elevations stop here.
2. Remove the grant's role, or the team membership if the claim is still `held`.
3. Revert open side effects, or move them to another active grant that allows them.
4. If `added_org_membership`, and the role is still `None` with no other permission, team or grant, remove the membership without deleting the user.
5. Set `ended` or `revoked`, add the timeline event and notify.

Each step can safely run again.

## access_grant_side_effect

Access created or changed using a grant ([research R5](./research.md#r5-access-created-with-a-grant-fr-029)).

| Field | Notes |
|---|---|
| `id`, `uid`, `grant_id`, `org_id` | |
| `actor_id` | Who made the change; may be a service account |
| `kind` | `permission`, `org_membership`, `org_role`, `invitation`, `team`, `team_membership`, `service_account`, `service_account_token`, `external` |
| `subject_kind`, `subject_id` | Who gained access: `user`, `team`, `builtin_role`, `service_account` |
| `object_kind`, `object_id` | What it is on |
| `before_value`, `after_value` | Level or role; empty means none |
| `state` | `intent`, `open`, `reverted`, `kept`, `superseded` |
| `closed_by`, `created_at`, `closed_at`, `last_error` | |

**Indexes**: `(grant_id, state)`; `(org_id, state, subject_kind, subject_id)`; `(org_id, object_kind, object_id, state)`; `(state, created_at)` for the sweeper.

`kept` needs a standing org admin other than the grant holder. An `intent` older than 1 minute is compared with the real state and then confirmed or discarded.

## access_policy

| Field | Rules |
|---|---|
| `id`, `org_id`, `home_kind`, `home_uid` | Unique together. `home_kind = org` is the org default |
| `version` | For compare-and-set on save |
| `approvers` | JSON list of `{kind: user\|team, uid}`, up to 50. Empty means the default approvers |
| `required_approvals` | 1 or 2 |
| `max_duration`, `default_duration` | default ≤ max ≤ `max_grant_duration` ≤ 24 h |
| `allowed_kinds` | Subset of the kinds that apply to the home |
| `contact_point_uid` | Must be readable by the person saving, and contain a Slack integration |
| `slack_confirmed_fingerprint`, `slack_confirmed_by` | Cleared when the contact point changes |
| `on_call_source`, `on_call_secrets` | Configuration as JSON; keys and headers encrypted |
| `allow_permanent_membership` | Teams only, default false |
| `elevation_delegation`, `elevation_on_call_secrets` | Folders only. Own approvers (at least one) and optional on-call source. Editor only. Written only by standing org admins |
| `created_by`, `updated_by`, `created_at`, `updated_at` | |

**Lookup**: the home's own policy, then the nearest ancestor folder's, then the org default, then the built-in default: default approvers, 1 approval, maximum `max_grant_duration`, default 1 h, all kinds, no Slack or on-call. A policy applies as a whole; fields are not merged. A subfolder with its own policy does not inherit its parent's elevation delegation.

**On-call source** (JSON): `type` (`grafana_irm`, `pagerduty`, `opsgenie`, `custom`), `url` or `region`, `scheduleId`, `headerNames`, `emailsPath`. Changing `type`, `url` or `region` discards stored secrets.

## access_org_settings

One row per org: `org_id` (unique), `enabled` (default true), `elevation_enabled` (default true), `cross_org_enabled` (default true), `updated_by`, `updated_at`. The instance setting and feature toggle must also be on.

## access_slack_connection

`org_id` and `contact_point_uid` (unique together), `signing_secret` (encrypted), `set_by`, `updated_at`. Deleted with the contact point.

## Existing data

| Table | Effect |
|---|---|
| `role`, `permission`, `user_role` | One `accessrequest:<grantUID>:permissions` role per resource grant |
| `team_member` | Time-boxed membership rows |
| `org_user` | A `None` row for approved non-members. `role` is **never** changed by an elevation |
| `user_role`, `team_member`, `temp_user`, service account rows | Changed only when a side effect is reverted |

## Retention and deletion

- Closed requests, with their decisions, events, ended grants and closed side effects, are deleted 12 months after `closed_at` by `pkg/services/cleanup`. Anything tied to an unfinished grant is skipped.
- Deleting a target cancels its pending requests and ends its grants. Deleting a home removes its policy.
- Deleting an org removes its rows after its grants are ended. Deleting a user ends their grants and cancels their requests; past decisions keep the user ID.

## Monitoring

| Metric (as scraped) | Type | Labels |
|---|---|---|
| `grafana_access_requests_total` | counter | `kind`, `state` |
| `grafana_access_request_decision_seconds` | histogram | `channel` |
| `grafana_access_grants_active` | gauge | none |
| `grafana_access_grants_overdue` | gauge | none |
| `grafana_access_oncall_lookup_errors_total` | counter | `source` |

Names are declared in full, with `grafana_`, as `contribute/backend/instrumentation.md` asks. All label values come from fixed lists. The gauges are read from the database, so every instance reports the same value and dashboards should use `max`.
