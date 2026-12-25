# Data Model: Access Requests for Files and Folders

**Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

Five new tables, created by one migration in `apps/files_sharing/lib/Migration`. Names stay within the 30-character limit, including the `oc_` prefix. Times are Unix timestamps in UTC. Shares stay in the existing `share` table, which is not changed.

## `share_access_request`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment | no | Primary key |
| `reference` | string(16) | no | Unique. Random, shown as `AR-XXXX-XXXX`. Grants nothing (FR-031) |
| `file_id` | bigint | no | As submitted; may not exist |
| `requester_type` | smallint | no | 0 local, 1 email, 2 federated |
| `requester_id` | string(255) | no | User ID, normalised email address or Cloud ID |
| `requester_name` | string(100) | yes | As typed, or fetched from the remote server. Local names are read live |
| `avatar_file` | string(64) | yes | App data file name; federated only |
| `kind` | smallint | no | 0 new access, 1 upgrade |
| `level` | smallint | no | Requested: 1 View, 2 Edit, 3 Edit & share |
| `message` | text | yes | At most 1,000 characters |
| `language` | string(10) | yes | For emails to external requesters |
| `state` | smallint | no | See [states](#request-states) |
| `state_changed_at` | bigint | no | Used to release stale `deciding` claims |
| `dispatch_state` | smallint | no | 0 waiting, 1 running, 2 done |
| `dispatch_claimed_at` | bigint | yes | |
| `shadow` | smallint | no | 0 none, 1 item cannot be requested, 2 suppressed by a limit |
| `active_key` | string(64) | yes | Unique. SHA-256 of item, type and requester. Null when closed or `shadow = 2` |
| `status_token_hash` | string(64) | no | Unique. SHA-256 |
| `confirmation_sent_at` | bigint | yes | Counts towards the daily email limit |
| `decided_by` | string(64) | yes | Decider, or rule creator |
| `decided_via` | smallint | yes | 0 session, 1 email link, 2 rule |
| `decided_level` | smallint | yes | |
| `decision_note` | text | yes | At most 1,000 characters |
| `share_id` | string(64) | yes | Full share ID, such as `ocinternal:12` |
| `created_at`, `expires_at` | bigint | no | |
| `closed_at` | bigint | yes | |

**Indexes**: `reference`, `active_key`, `status_token_hash` (unique); (`file_id`, `state`); (`requester_type`, `requester_id`); (`state`, `expires_at`); `closed_at`.

**Normalisation**: email addresses are compared in lower case with the domain in ASCII form. Cloud IDs go through `ICloudIdManager`. A Cloud ID on this server is rejected with a hint to log in.

### Request states

| Value | State | Shown to the requester as |
|---|---|---|
| 0 | `pending` | Pending |
| 1 | `deciding` (internal, lasts seconds) | Pending |
| 2 | `approved` | Approved |
| 3 | `declined` | Declined, with note |
| 4 | `withdrawn` | Withdrawn |
| 5 | `replaced` | Replaced by a newer request |
| 6 | `expired` | Expired |
| 7 | `closed` (requester already has the access) | Closed, access already available |

```text
pending ──claim──> deciding ──share created──> approved
   ^                  │
   └── share failed ──┘   (also after a 10-minute stale claim)

pending ──> declined | withdrawn | replaced | expired | closed
```

- Every change is a conditional `UPDATE` on the current state. Zero affected rows means someone else was first.
- No state after `pending` and `deciding` is ever left.
- Closing clears `active_key`, sets `closed_at`, and dismisses notifications.
- Only a signed-in requester can cause `replaced`.
- Every decision also requires `shadow = 0`, `expires_at` in the future, the feature and requester type switched on, and the item resolvable now.

### Level to permissions

| Level | Folder | File |
|---|---|---|
| View | Read | Read |
| Edit | Read, Update, Create, Delete | Read, Update |
| Edit & share | Edit + Share | Edit + Share |

A decider may grant a level only if they hold every permission in it. **Edit & share** needs a local requester and resharing allowed on the instance.

## `share_access_link`

One decision link per decider and request. Rows stay after the decision so an old link can show who answered; they are deleted with the request.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment | no | Primary key |
| `request_id` | bigint | no | |
| `user_id` | string(64) | no | The decider the link belongs to |
| `token_hash` | string(64) | no | Unique. SHA-256 |
| `created_at` | bigint | no | |

**Indexes**: unique (`request_id`, `user_id`), unique `token_hash`, `user_id`.

## `share_access_rule`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment | no | Primary key |
| `folder_id` | bigint | no | |
| `kind` | smallint | no | 0 group, 1 domain |
| `value` | string(255) | no | Group ID, or lower-case ASCII domain |
| `created_by` | string(64) | no | |
| `created_at` | bigint | no | |

**Index**: `folder_id`; `created_by`. The service prevents a creator from adding the same rule twice. Another decider may add it too, because a rule only works while its own creator qualifies.

**Matching** (all required): level is View; the item is the folder or below it; the requester is a local member of the group, or an email requester with exactly that domain; the creator is a decider for the *requested item* now; for group rules, the creator is in the group; auto-approve rules are switched on. Rules are tried from the nearest folder up, oldest first. A rule whose share is refused by a sharing rule is skipped.

## `share_access_visibility`

| Column | Type | Null | Notes |
|---|---|---|---|
| `file_id` | bigint | no | Primary key |
| `audience` | smallint | no | 0 nobody, 1 signed-in users, 2 anyone with the link |
| `set_by` | string(64) | no | Ignored unless this is still the owner |
| `updated_at` | bigint | no | |

The nearest choice from the item up to the home root applies; without one, nobody. **Anyone** counts as **signed-in users** while the owner may not create public links. Choosing **Nobody** where no parent has a choice deletes the row.

## `share_access_stat`

| Column | Type | Null | Notes |
|---|---|---|---|
| `day` | integer | no | `YYYYMMDD` |
| `metric` | string(32) | no | For example `link_opened`, `link_not_found`, `requests_email` |
| `value` | bigint | no | Incremented atomically |

**Primary key**: (`day`, `metric`). No item or person is stored. Filled only while telemetry is enabled; removed after 90 days.

## Configuration (`ConfigLexicon`, app `files_sharing`)

| Key | Type | Default | Notes |
|---|---|---|---|
| `access_requests_enabled` | bool | true | Also needs the share API enabled |
| `access_requests_email` | bool | true | Effective only if link and mail sharing are allowed, `sharebymail` is enabled and share mails can be sent |
| `access_requests_federated` | bool | true | Effective only if outgoing federated shares are allowed |
| `access_requests_rules` | bool | true | |
| `access_requests_expiry_days` | int | 30 | 1 to 90. Changes affect new requests |
| `access_requests_trusted_servers` | array | `[]` | List of `{"host": "...", "range": "..."}` |

A trusted entry is an exact host name, or a domain starting with a dot for all hosts below it, plus one CIDR range. Entries with an empty or bare-dot host, an IP address as host, or an invalid range are rejected.

## Limits

| Limit | Value | Requirement |
|---|---|---|
| Deciders notified per request | 50 | FR-025 |
| Wait after a decline | 24 hours | FR-015 |
| Public submissions per network address | 20 per hour | FR-057 |
| Signed-in submissions per user | 30 per hour | FR-057 |
| Confirmation emails per external address | 5 per day | FR-058 |
| Pending external requests per item | 100 | FR-058 |
| Retention after closing | 90 days | FR-064 |

They are constants in one class, so the beta can tune them.

## Clean-up

| Trigger | Action |
|---|---|
| Hourly job | Expire requests and tell requesters; release stale claims; retry dispatch; close requests that are no longer needed |
| Daily job | Delete requests closed for 90 days with links and pictures; handle permanently deleted items ([R19](./research.md#r19-interpretations-of-the-spec)); delete rules, visibility choices and statistics no longer needed |
| `UserDeletedEvent` | Delete the account's requests, decision links, rules and visibility choices. Decisions they made on other people's requests stay until retention ends |
| `GroupDeletedEvent` | Delete rules for the group |
