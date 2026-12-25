# Data Model: Access Requests

Tables are created by one migration in `apps/files_sharing/lib/Migration/`. Entities use `SnowflakeAwareEntity` and `QBMapper`, as `External\ExternalShare` does. Times are Unix seconds (UTC). Reasons for the design are in [research.md](./research.md).

## `share_access_requests`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | Snowflake |
| `reference` | string(16) | no | Unique, random, shown in every email. Grants nothing |
| `file_id` | bigint | no | As submitted; may not exist |
| `owner_uid` | string(64) | yes | Owner when processed; null until then or if not resolvable |
| `requester_type` | string(16) | no | `user`, `email`, `federated` |
| `requester_id` | string(255) | no | Account ID, email address as typed, or Federated Cloud ID |
| `requester_key` | string(64) | no | Keyed hash of type and normalised identifier |
| `typed_name` | string(255) | yes | Email and federated requesters |
| `remote_name` | string(255) | yes | From the remote lookup |
| `has_picture` | boolean | yes | Picture stored in app data `access-requests/{id}` |
| `address_confirmed_at` | bigint | yes | Email requesters only |
| `language` | string(16) | yes | For emails to requesters without an account |
| `level` | string(16) | no | `view`, `edit`, `edit_share` |
| `message` | text | yes | Plain text, at most 1,000 characters |
| `state` | string(16) | no | See below |
| `close_reason` | string(32) | yes | Internal; see below |
| `pending_key` | string(64) | yes | Unique. Hash of `requester_key` and `file_id` while pending, else null |
| `status_token_hash` | string(64) | yes | Unique. SHA-256 |
| `claim_id` | string(32) | yes | Current decision attempt |
| `claimed_until` | bigint | no | Default 0 |
| `decided_by` | string(64) | yes | Decider, or rule creator |
| `decision_channel` | string(16) | yes | `notification`, `files`, `email_link`, `rule` |
| `rule_id` | bigint | yes | While pending: rule matched by the background job, waiting for "Open item". After approval by rule: the rule applied. The ID survives rule removal |
| `granted_level` | string(16) | yes | |
| `decline_note` | text | yes | Plain text, at most 1,000 characters |
| `share_id` | string(64) | yes | Full share ID of the created or raised share |
| `created_at` | bigint | no | |
| `expires_at` | bigint | no | `created_at` + configured period, fixed at creation |
| `confirmation_sent_at` | bigint | yes | Counts towards the per-mailbox limit |
| `notified_at` | bigint | yes | Counts towards the per-item limit |
| `closed_at` | bigint | yes | Start of the 90-day retention |

**Indexes**: unique `reference`, `pending_key`, `status_token_hash`; (`file_id`, `state`); (`requester_key`, `created_at`); (`state`, `expires_at`); (`closed_at`); (`share_id`).

### States

```text
              confirm from mailbox
 unconfirmed ──────────────────────▶ pending ──▶ approved
      │                                 ├──────▶ declined
      │                                 ├──────▶ withdrawn
      └──────────▶ expired ◀────────────┘
```

| From | To | Trigger | Condition |
|---|---|---|---|
| – | `pending` | Submission | No pending request for this requester and item, and no 24-hour wait |
| – | `unconfirmed` | Email submission | A request is already pending, or the 24-hour wait is running |
| `unconfirmed` | `pending` | Confirmation from the status page | Wait is over; the earlier pending request is closed as `replaced` in the same transaction |
| `pending` | `approved` | Decision or rule | Claim held and share confirmed, or the level is already held |
| `pending` | `declined` | Decision by a person | Claim held |
| `pending` | `withdrawn` | Requester, replacement, account deletion | No live claim |
| `pending`, `unconfirmed` | `expired` | Time, item deleted, owner changed | No live claim |

- Closed states are final.
- A request is answerable only if `state = pending`, `expires_at > now` and no other live claim exists. This is checked in the claiming update itself, so late clean-up cannot extend a request.
- `unconfirmed` is shown to the requester as "waiting for your confirmation", never to deciders.
- `close_reason`: `replaced`, `requester`, `account_deleted`, `timeout`, `item_deleted`, `owner_changed`. For `item_deleted` and `owner_changed` the requester is shown "pending" until `expires_at`, then "expired" (R4).

### Validation

- `file_id` is a positive integer within bigint range.
- `level`: `edit_share` is refused for `email`.
- `typed_name`: required for `email` and `federated`, trimmed, 1–255 characters, control characters removed.
- Email: `IEmailValidator`, at most 255 characters, a single address.
- Federated Cloud ID: `ICloudIdManager::resolveCloudId()`, `http` or `https`, no credentials, query or fragment, and not this server.
- `message` and `decline_note`: at most 1,000 characters counted with `mb_strlen`, otherwise refused, not truncated.
- Normalising for `requester_key`: email lower-cased with ASCII domain; Federated Cloud ID with lower-case host and no scheme or trailing slash.

## `share_access_links`

One row per notified decider and request. It also serves as the notification cursor.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | Snowflake |
| `request_id` | bigint | no | |
| `user_id` | string(64) | no | The decider |
| `token_hash` | string(64) | yes | Unique. Null if the decider has no email address |
| `created_at` | bigint | no | |

**Indexes**: unique (`request_id`, `user_id`); unique `token_hash`; (`user_id`).

Rows stay while the request exists, so an old link can still show "Already answered by…". They are deleted with the request or the decider's account.

## `share_access_rules`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | Snowflake |
| `folder_id` | bigint | no | |
| `type` | string(16) | no | `group` or `domain` |
| `value` | string(255) | no | Group ID, or lower-case ASCII domain |
| `created_by` | string(64) | no | |
| `created_at` | bigint | no | |

**Indexes**: unique (`folder_id`, `type`, `value`, `created_by`), with hashed `value` if the index length requires it; (`created_by`).

**Validation**: the target is a folder in scope and not the home folder; the creator is a decider of it; for `group` the creator is a member; for `domain` the value is a valid domain with at least two labels, no wildcard and no `@`.

Two deciders may add the same rule. Each depends on its own creator (FR-032). Rules are deleted with their folder, creator or group.

## `share_access_standing`

Minimal memory needed for FR-011 and FR-035 after requests are deleted.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | Snowflake |
| `file_id` | bigint | no | |
| `requester_key` | string(64) | no | Keyed hash, no plain identifier |
| `status` | string(16) | no | `granted`, `declined`, `revoked` |
| `share_id` | string(64) | yes | For `granted`, to notice revocation |
| `updated_at` | bigint | no | Start of the 24-hour wait for `declined` |

**Indexes**: unique (`file_id`, `requester_key`); (`share_id`).

- Rules do not apply while the status is `declined` or `revoked`. Only an approval by a person sets `granted` again.
- Deleted when the item no longer exists or the local requester's account is deleted.

## `share_access_stats`

| Column | Type | Notes |
|---|---|---|
| `day` | integer | `YYYYMMDD`, PK part |
| `metric` | string(32) | `link_open`, `link_open_no_access`, PK part |
| `value` | bigint | |

Written only while `survey_client` is enabled. Rows older than 90 days are deleted. All other figures come from `share_access_requests`.

## Derived, not stored

- **Decider and permitted levels**: from ownership and current permissions, at every use (R6, R7).
- **Item name, path and type**: read when needed for people who may see the item. Never copied into the request.
- **Resulting share**: an ordinary `oc_share` row, owner and initiator both the item's owner.

## Settings (`files_sharing` app config)

| Key | Type | Default | Effective value |
|---|---|---|---|
| `access_requests_enabled` | bool | true | AND sharing API enabled |
| `access_requests_allow_email` | bool | true | AND master AND link sharing allowed AND email share provider present |
| `access_requests_allow_federated` | bool | true | AND master AND outgoing federated shares allowed |
| `access_requests_allow_rules` | bool | true | AND master |
| `access_requests_expiry_days` | int | 30 | Limited to 1–90 |
| `access_requests_private_servers` | array | empty | Validated host names, addresses and CIDR ranges |

Changing the expiry period affects new requests only.

## Background jobs

| Job | Kind | Work |
|---|---|---|
| `ProcessAccessRequestJob` | queued per request | Remote lookup, item resolution, confirmation email, rule check for email requesters, notifying deciders in batches |
| `AccessRequestMaintenanceJob` | hourly | Expire requests and tell requesters; close requests whose item is gone or changed owner; delete requests 90 days after closing with pictures and links; clean up rules, standing and stats |
