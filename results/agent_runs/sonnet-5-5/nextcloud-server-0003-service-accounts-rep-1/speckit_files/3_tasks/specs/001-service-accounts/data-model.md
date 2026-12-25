# Data Model: Service Accounts

All tables are created by one migration in `apps/service_accounts/lib/Migration`, with prefix `oc_` omitted. Existing tables are `users`, `authtoken`, `groups` and `preferences`.

## service_accounts
| Column | Type | Notes |
|--------|------|-------|
| uid | string(64), PK | Equals the user id in `users` |
| description | string(1024) | Shown in the sharing dialog |
| disabled_by | string(64), null | Manager or admin who disabled the account |
| scan_enabled | bool | Scan to me switch, default false |
| scan_groups | text (JSON list), null | Null means everyone |
| delivery_url | string(2048), null | One per account |
| delivery_set_by | string(64), null | User id or `token:<id>` |
| default_scope | text (JSON), null | Null means everything the account can reach |
| created_at | bigint | |

Validation: uid must exist and have no password hash. Deleting the user deletes the row.

## service_managers
| Column | Type | Notes |
|--------|------|-------|
| id | bigint, PK | |
| account_uid | string(64), idx | |
| manager_type | smallint | 0 user, 1 group |
| manager_id | string(64) | User or group id |

Unique (`account_uid`, `manager_type`, `manager_id`). Rule: at least one user manager per account; the last user manager can only be removed by deleting that user, which triggers the notification (FR-030).

## service_tokens
| Column | Type | Notes |
|--------|------|-------|
| token_id | bigint, PK | `authtoken.id` |
| account_uid | string(64), idx | |
| creator | string(64) | User id, `pairing` or `rotation` |
| device_name | string(128), null | Paired devices only |
| pairing_id | bigint, null | Reference to `service_pairing_codes` |
| lifetime_days | int | Lifetime at creation or renewal |
| reviewed_at | bigint | Last manager confirmation, starts the review period |
| rotated_at | bigint, null | |
| state | smallint | 0 active, 1 pending (rotation secret not yet delivered) |
| replaces_token_id | bigint, null | Old token kept valid until delivery |

Rules: effective expiry is the lower of `authtoken.expires` and `reviewed_at + max lifetime`. Rotation never changes `reviewed_at`. Pending tokens are not accepted until activated. State moves `pending -> active` on 2xx delivery, which deletes the replaced token. Tokens in `authtoken` with no row here are shown as legacy.

## service_pairing_codes
| Column | Type | Notes |
|--------|------|-------|
| id | bigint, PK | |
| account_uid | string(64), idx | |
| code_hash | string(255) | Non-reversible, never the plain code |
| creator | string(64) | |
| expires_at | bigint | 7 days after creation |
| capacity | smallint | 1 to 50 |
| used | smallint | Devices paired |
| attempts | smallint | Wrong tries, limit 5 |
| state | smallint | 0 active, 1 exhausted, 2 used up (attempts), 3 superseded |

Transitions: creating a code sets earlier active codes to superseded. `attempts` reaching 5 sets used up and notifies managers. `used` reaching `capacity` sets exhausted. Counters change by atomic conditional updates only.

## service_delivery_secrets
| Column | Type | Notes |
|--------|------|-------|
| id | bigint, PK | |
| account_uid | string(64), idx | |
| token_id | bigint | The pending token |
| url | string(2048) | URL in force when rotation began |
| secret_enc | text | Encrypted with `ICrypto`; removed on delivery or abandon |
| started_at, next_attempt_at, deadline | bigint | Deadline is 24 hours after start |

## service_delivery_log
| Column | Type | Notes |
|--------|------|-------|
| id | bigint, PK | |
| account_uid | string(64), idx | |
| attempted_at | bigint | |
| url | string(2048) | |
| status | smallint, null | HTTP status, null on connection failure |
| duration_ms | int | |
| response | string(4096) | First 4 KB |
| kind | smallint | 0 rotation, 1 test |

## service_scans
| Column | Type | Notes |
|--------|------|-------|
| id | bigint, PK | |
| account_uid | string(64) | |
| user_uid | string(64) | Recipient |
| file_id | bigint | |
| delivered_at | bigint | |

Index (`account_uid`, `user_uid`, `delivered_at`). Rows are removed when the file is deleted (node deleted listener).

## Per-user settings (existing `preferences` table)
- `files`/`scans_folder`: path, default `/Scans`.
- `service_accounts`/`scan_optout`: `0` or `1`.
- Profile property `badge_number`: stored in the accounts data; uniqueness enforced by a lookup before save, with a unique index on the normalised value in `accounts_data`.

## Instance policy (app config of `service_accounts`)
`enabled` (default yes), `max_lifetime_days` (default 90, 7 to 365), `manager_groups` (JSON list, empty means everyone), `delivery_enabled` (default yes), `delivery_allow_list` (JSON list of hosts and CIDR ranges, default empty).
