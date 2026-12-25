# Data Model: Service Accounts

Tables are prefixed `oc_` by the platform; all created via `apps/service_accounts/lib/Migration`. Timestamps are Unix seconds (BIGINT). Secrets are never stored in plain text.

## service_accounts
| Column | Type | Notes |
|---|---|---|
| id | BIGINT PK auto | |
| uid | STRING(64) unique | user id; also mirrored as preference `core/service_account=1` |
| description | TEXT | searchable in sharing |
| scan_enabled | BOOL | default false |
| scan_receivers | TEXT JSON | `null` = everyone, else list of group ids |
| default_scope | TEXT JSON null | scope blob applied to paired tokens (null = everything reachable) |
| created_by | STRING(64) | |
| created_at | BIGINT | |

Validation: `uid` must not collide with an existing user (unless converting) or group id (FR-005). Display name is the core user display name.

## service_account_managers
| id | BIGINT PK |
| account_id | BIGINT FK service_accounts, index |
| type | SMALLINT (1 user, 2 group) |
| principal | STRING(64) (uid or gid) |
| added_by, added_at | |

Unique (account_id, type, principal). Rule: at least one `type=1` row at create/convert (FR-001). Delete cascade on account deletion; a user row is removed on user deletion (FR-036); group rows on group deletion. A user is a manager if a direct row exists or they are in a group row.

## service_account_tokens
| token_id | BIGINT PK, = `authtoken.id` |
| account_id | BIGINT index |
| lifetime_seconds | INT | chosen at creation, capped by policy on renew/rotate |
| created_by | STRING(64) null | person; null when created by pairing/rotation |
| last_rotation | BIGINT | drives 30-day rotation |
| device_name | STRING(128) null | |
| pairing_code_id | BIGINT null | |
| pending_secret | TEXT null | `ICrypto` encrypted, delivery pending |
| pending_old_token_id | BIGINT null | old token valid until delivery or window end |
| delivery_deadline | BIGINT null | creation + 24 h |
| next_delivery_attempt | BIGINT null, index | |
| reminder_sent_at | BIGINT null | |

State: `active` -> (renew) `active` | (rotate) `pending delivery` -> `active` (2xx) or old invalidated + managers notified (deadline) | `revoked` = row deleted with the authtoken row. Pre-existing app passwords have no row here and are shown as "no managed lifetime".

## service_account_codes
| id | BIGINT PK |
| account_id | BIGINT index |
| code_hash | STRING(64) | salted HMAC, never reversible |
| salt | STRING(32) |
| max_devices | SMALLINT 1–50 |
| used_devices | SMALLINT |
| failed_attempts | SMALLINT |
| state | SMALLINT: active, used_up, expired, replaced |
| created_by, created_at, expires_at | expires = created + 7 d |

Transitions: active -> used_up (devices exhausted or 5 failures; failures notify managers); active -> expired (time); active/used_up/expired -> replaced (new code). Only the newest active code is checked. Counters change through conditional atomic `UPDATE`s.

## service_account_delivery
| account_id | BIGINT PK |
| url | TEXT | http(s) only |
| set_by_type | SMALLINT (person, token) |
| set_by | STRING(64) |
| set_at | BIGINT |

## service_account_dlog
| id | BIGINT PK |
| account_id | BIGINT index |
| attempted_at | BIGINT |
| url | TEXT |
| status | INT null (null for timeout/transport error) |
| duration_ms | INT |
| response_excerpt | TEXT (≤4096 bytes) |
| kind | SMALLINT (rotation, test) |

Pruned after 90 days by `PruneJob`; deleted with the account (FR-035).

## service_account_scans
| id | BIGINT PK |
| account_id | BIGINT index |
| uid | STRING(64) | receiving person |
| file_id | BIGINT | |
| delivered_at | BIGINT, index (account_id, uid, delivered_at) |

Limits listing/retrieval to files this account delivered (spec decision, SC-009). Row removed when the file is deleted (node deleted listener).

## Core-side data
- User preference `core/service_account` (mirror flag).
- User preference `files/scans_folder` (default `/Scans`).
- Account property `badge_number` (IAccountManager), scope private by default, unique across instance.
- App config keys: `enabled` (default yes), `max_token_lifetime_days` (90; 7–365), `manager_groups` (JSON list), `delivery_enabled` (yes).

## Implementation notes
- Oracle limits table names to 27 characters without the `oc_` prefix, so `service_account_pairing_codes` is stored as `service_account_codes` and `service_account_delivery_log` as `service_account_dlog`.
- Every table has an auto-increment `id`. In `service_account_tokens` the `id` is the `authtoken.id` and not auto-generated. `service_account_delivery` has a unique `account_id` next to its `id`.
