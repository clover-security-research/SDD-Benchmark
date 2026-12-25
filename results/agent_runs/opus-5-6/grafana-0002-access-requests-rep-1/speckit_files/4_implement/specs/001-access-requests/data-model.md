# Data Model: Access Requests & Just-in-Time Access

Migrations go in `pkg/services/sqlstore/migrations/access_requests_mig.go`. All migrations only add. Times are UTC epoch seconds (`BigInt`); UIDs are `util.GenerateShortUID()`. Design reasons are in [research.md](./research.md).

## Overview

```text
access_request ──< access_request_decision
      │        ──< access_request_event          (append-only timeline)
      │        ──< access_request_delivery       (email, Slack)
      │        ──< access_request_notification   (in-app)
      └──────── access_grant ──< access_grant_item ──> role / org_user / team_member /
                                                      temp_user / service account / token
access_request_policy ──< access_request_policy_approver
access_request_org_settings   access_request_user_quota   access_epoch
```

## New tables

### access_request

| Column | Type | Notes |
|---|---|---|
| id, uid | BigInt PK, varchar(40) unique | |
| org_id | BigInt | Org the request belongs to, not necessarily the requester's current org |
| requester_id | BigInt | User |
| kind | varchar(20) | `resource`, `team`, `elevation` |
| target_kind, target_uid | varchar(20), varchar(190) | `dashboard`, `folder`, `datasource`, `team`, `org` |
| origin_dashboard_uid | varchar(190) null | Elevation only |
| level | varchar(20) | `View`, `Edit`, `Admin`, `Query`, `Member`; role `Editor` or `Admin` for elevation |
| home_kind, home_uid | varchar(20), varchar(190) | Last derived home, for listing. Re-derived at each decision |
| duration_seconds | BigInt null | Null means permanent (team only). `"default"` is resolved when the request is submitted, see contracts/rest-api.md |
| justification | text | 1–500 characters after trimming |
| state | varchar(20) | See below |
| state_reason | varchar(190) null | For example `target_deleted`, `feature_disabled` |
| required_approvals | int | At submission; the current policy's value is used if higher |
| summary | text (JSON) | Resource summary as submitted. No credentials |
| extends_grant_uid | varchar(40) null | |
| pending_key | varchar(64) null, unique | Hash of org, user, target and level while pending; null otherwise |
| oncall_state | varchar(20) | `none`, `checking`, `matched`, `not_matched`, `error` |
| created, updated, expires_at, decided_at | BigInt | `expires_at` = created + 7 days |

Indexes: `(org_id, state, created)`, `(requester_id, state)`, `(org_id, home_kind, home_uid, state)`, `(state, expires_at)`.

### access_request_decision

`id`, `request_uid`, `decider_id` (0 for on-call), `decider_type` (`user`, `oncall`), `outcome` (`approve`, `deny`), `channel` (`grafana`, `email`, `slack`, `oncall`), `source` (on-call source name), `created`.
Unique `(request_uid, decider_type, decider_id)`.

`email` is recorded when the approver reached the page from the email link. It is informational and carries no authority.

### access_request_event

`id`, `request_uid`, `type`, `actor_id` null, `channel`, `data` (JSON), `created`. Types: `created`, `oncall_checked`, `notified`, `delivery_failed`, `approved`, `denied`, `cancelled`, `expired`, `applied`, `apply_failed`, `extended`, `ended`, `end_failed`, `revoked`. The store exposes insert and list only.

### access_request_delivery

`id`, `request_uid`, `type` (`new`, `outcome`, `reminder`), `channel`, `recipient_id` null, `receiver_uid`, `integration_uid`, `fingerprint`, `slack_team_id`, `slack_channel_id`, `slack_message_ts`, `action_token_hash` null unique, `state` (`queued`, `sent`, `failed`), `attempts`, `next_attempt_at`, `last_error` (no secrets).
Unique `(request_uid, type, channel, recipient_id)` with `recipient_id` 0 for Slack, so a retry can't send twice by creating a second row.

### access_request_notification

`id`, `user_id`, `org_id`, `request_uid`, `type`, `created`, `read_at` null. Index `(user_id, read_at)`. Deleted after 90 days.

### access_grant

| Column | Type | Notes |
|---|---|---|
| uid | varchar(40) unique | |
| request_uid | varchar(40) unique | The request that created it |
| org_id, user_id | BigInt | |
| state | varchar(20) | See below |
| starts_at, ends_at | BigInt null | `ends_at` is null until applied |
| reminder_sent_at | BigInt null | Cleared by an extension |
| end_reason, ended_by | varchar(20) null, BigInt null | `expired`, `revoked`, `user_removed`, `target_deleted` |
| attempts, next_attempt_at, last_error | | For retries |

Indexes: `(state, ends_at)`, `(org_id, user_id, state)`.

### access_grant_item

One row per thing the grant added. `id`, `grant_uid`, `org_id`, `kind`, `derived` (bool), `created_by`, `assignee_type`, `assignee_id`, `role_id` null, `ref` (scope, team ID, invitation code, service account or token ID), `value` (level or role), `created`, `removed_at` null.

| kind | What ending does |
|---|---|
| `permission` | Delete the grant role, its permissions and assignments |
| `basic_role` | Recompute `org_user.elevated_role` from remaining active items |
| `team_member` | Delete the `team_member` row if still `grant_only` and no other active item covers it |
| `org_member` | Delete the `org_user` row if still `grant_only`, and no other active grant or standing access remains in the org. If standing access remains, clear `grant_only` |
| `invitation` | Set `temp_user` to `Revoked` if pending |
| `service_account` | Disable the account and revoke its tokens |
| `service_account_token` | Revoke the token |

Items already gone are treated as removed. Ending can run more than once with the same result.

### access_request_policy

| Column | Notes |
|---|---|
| org_id, home_kind, home_uid | Unique together. `home_kind = 'org'` is the org default |
| required_approvals | 1 or 2 |
| default_duration_seconds, max_duration_seconds | Default ≤ maximum ≤ instance maximum |
| allow_permanent | Teams only |
| allowed_kinds | Subset of `resource`, `team`, `elevation` that makes sense for the home |
| receiver_uid, integration_uid, receiver_fingerprint, receiver_confirmed_by | Slack contact point |
| oncall_type, oncall_config, oncall_secure, oncall_changed_by | `oncall_config` holds schedules, region and URL; `oncall_secure` holds encrypted key and header values |
| elevation_delegated, elevation_delegated_by | Folders only |
| elevation_suspended | Set when a non-org-admin changes approvers, required approvals, contact point or on-call source |
| version | Optimistic concurrency |

`access_request_policy_approver`: `policy_id`, `type` (`user`, `team`), `approver_id`. Unique on all three.

### Small tables

- `access_request_org_settings`: `org_id` PK, `enabled` (default true), `elevation_enabled` (default true), `updated_by`, `updated`. A missing row means defaults.
- `access_request_user_quota`: `user_id` PK, submission, page-open and source-test counters with window starts.
- `access_epoch`: `org_id` PK, `epoch`. A missing row means 0.

## Changed tables

| Table | Column | Default | Purpose |
|---|---|---|---|
| org_user | `elevated_role` varchar(20) null | null | Highest role from active grants |
| org_user | `grant_only` bool | false | Membership exists only because of grants |
| team_member | `grant_only` bool | false | Same |
| temp_user | `access_grant_uid` varchar(40) null | null | Invitation created under a grant |
| user | `email_trust` varchar(20) | `''` | See research R12. No backfill: existing users start untrusted |

## Request states

```text
            ┌─ cancel / target deleted / feature off ─> cancelled
            ├─ any denial ────────────────────────────> denied
pending ────┼─ 7 days ────────────────────────────────> expired
            └─ enough approvals, or on-call match ────> approved ─┬─ grant window closes ─> expired
                                                                  └─ revoked early ───────> revoked
```

`denied`, `cancelled`, `expired` and `revoked` are final. An approved extension stays `approved` while the original grant is active and then follows it. An approved permanent team membership also stays `approved`.

**Permanent team membership** is written as ordinary standing membership through the team permission service. No `access_grant` row is created, because nothing has to end. Team admins remove it from the *Members* page.

## Grant states

```text
applying ──> active ──> ending ──> ended | revoked
   │  ▲                   │  ▲
   ▼  │ retry (org admin) ▼  │ retry (automatic, with backoff up to 60 s)
  failed                 (stays in ending)
```

An `applying` grant older than one minute is resumed by the sweeper. A `failed` grant holds no access.

## Validation rules

- **Level** must suit the target: dashboard and folder View/Edit/Admin; data source Query/Edit/Admin; team Member; elevation Editor/Admin.
- **Duration** is `default` or a number of seconds from 300 up to the lower of the policy and instance maximum. `permanent` needs a team target and `allow_permanent`.
- **Home** is always derived. A supplied home that differs is refused.
- **Policy lookup**: folder → nearest ancestor with a policy → org default for durations, approvals and kinds only. Approvers, contact point and on-call source are never taken from the org default unless the home is the org.
- **Delegated elevation** needs at least one named approver, and applies only where the folder's effective policy is the one that carries it.
- **Eligible approver**: enabled, standing member of the org, in the policy's approvers (or holds standing Admin on the home, or is a standing org admin), and not the requester. For org Admin elevation, a standing org admin only.
- **Extension**: the new end is the earlier of `ends_at + duration` and `approval time + maximum`. It never shortens the grant. If the grant has ended, a new one is created.
- **Already has access**: refused if effective permissions already cover the level, except for extensions.
