# Data Model: Gitea Apps

All tables are added by `modelmigration/v29/v370.go`. Timestamps are `TimeStamp` unix ints per xorm convention.

## app
| Field | Notes |
|---|---|
| id | pk; the public App ID |
| owner_id | index; user or organization |
| slug | unique, lower-case, immutable, validated against reserved names |
| name, description, homepage_url, logo | logo is a storage path |
| permissions | JSON map category→none/read/write; metadata fixed read; members read only |
| events | JSON list of subscribed event names |
| webhook_url, webhook_secret (encrypted), webhook_active | |
| callback_urls | JSON list; http/https only |
| is_public | private apps install only on owner |
| bot_user_id | unique, FK to `user` |
| client_id (unique), client_secret_hash | secret shown once; reuses OAuth2 application row (R7) via `oauth2_application_id` |
| suspended_at, suspended_by | instance-wide suspension |
| created_unix, updated_unix | |

Rules: per-owner count ≤ `MAX_APPS_PER_OWNER`; `user_registration` switch applies to non-owner, non-admin users. Delete: uninstall all, delete tokens and keys, deactivate bot, keep slug.

## app_slug_reservation
`slug` unique (lower-cased), `app_id`. Prevents reuse after deletion.

## app_key
`id`, `app_id` (index), `fingerprint` (unique), `public_key_pem`, `created_unix`, `last_used_unix`. Max two per app.

## app_installation
| Field | Notes |
|---|---|
| id | pk |
| app_id, account_id | unique pair |
| repo_selection | `all` or `selected` |
| approved_permissions, approved_events | JSON snapshot approved by an owner |
| installer_id | informational only, no access effects |
| suspended_unix, suspended_by | |
| created_unix, updated_unix | |

Derived: pending changes = app.permissions/events minus approved (shown as **Updated**). State: active ⇄ suspended → deleted.

## app_installation_repo
`installation_id`, `repo_id`; unique pair, index on `repo_id`. Rows are removed on repo delete or transfer-out.

## app_token
| Field | Notes |
|---|---|
| id | pk |
| kind | `installation` or `user` |
| installation_id | index |
| user_id | acting user for user tokens |
| hash, salt, last_eight | token never stored in clear |
| permissions, repo_ids | JSON narrowing snapshot at issue (installation tokens) |
| refresh_hash, refresh_expires_unix | user tokens only |
| expires_unix | index, purged by cron |
| created_unix | |

## app_user_authorization
`id`, `app_id`, `user_id` unique pair, `oauth2_grant_id`, `created_unix`. Deleting it deletes the user's tokens for the app.

## app_manifest_code
`code_hash` unique, `app_id`, `encrypted_private_key`, `expires_unix`. Single-use; row deleted on exchange or expiry.

## app_delivery link
`hook_task` gains nullable `app_id`, `installation_id` (indexed) so Recent deliveries and redelivery can filter by app and verify the installation is still active.

## Additions to existing tables
- `user.type`: new `UserTypeBot`.
- `issue`, `comment`, `release`, `review`: nullable `via_app_id`.
- `protected_branch` allowlists: unchanged columns; bot IDs are stored like user IDs and filtered at evaluation against active installations.

## Config mapping
See research.md R13 for `[app]` settings.
