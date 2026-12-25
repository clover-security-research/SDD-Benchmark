# Data Model: Gitea Apps

Tables are created by one migration in `modelmigration/v1_27` and registered with `db.RegisterModel` in `models/app`. Times are `timeutil.TimeStamp`. Secrets are never stored recoverably except the two manifest fields noted below.

## app

| Field | Notes |
|-------|-------|
| id | PK, also the App ID used as JWT `iss` |
| owner_id | user or organization ID, indexed |
| bot_user_id | unique, the `<slug>[bot]` user |
| oauth2_application_id | unique, linked `OAuth2Application` (client ID/secret) |
| slug | unique, lower-case, username rules |
| name, homepage, description | text |
| logo | avatar storage path, empty for generated |
| callback_urls | JSON list; first is primary |
| webhook_url, webhook_secret_encrypted, webhook_active | secret encrypted with `modules/secret` (needed to sign deliveries) |
| permissions | JSON map category → `read`/`write` (requested) |
| events | JSON list of subscribed event names (requested) |
| is_public | visibility |
| suspended_unix | 0 = active; instance-wide suspension |
| created_unix, updated_unix | |

Validation: slug unique and valid; owner limited by `MAX_APPS_PER_OWNER`; callback URLs valid http(s) URLs; `metadata` is always `read`; `members` is read-only; events must be from the supported list.

## app_key

| Field | Notes |
|-------|-------|
| id | PK |
| app_id | index |
| public_key_pem | RSA, ≥ 2048 bits |
| fingerprint | SHA-256, unique per app |
| created_unix, last_used_unix | |

Rules: at most two per app; delete is a hard delete and takes effect at once.

## app_installation

| Field | Notes |
|-------|-------|
| id | PK |
| app_id, account_id | unique together; account is user or organization |
| installer_id | user who installed |
| repository_selection | `all` or `selected` |
| permissions | JSON, approved |
| events | JSON, approved |
| suspended_unix, suspended_by_id | 0 = active |
| created_unix, updated_unix | |

Derived: effective permissions/events = approved ∩ app's requested; `updated` flag = requested ⊄ approved.

State: `active ⇄ suspended` (owner), `active/suspended → deleted` (uninstall or app/account deletion). Visibility rules: private app only on the app owner's own account.

## app_installation_repo

`id`, `installation_id` (index), `repo_id` (index), unique (`installation_id`, `repo_id`). Present only for `selected` installations. Removed when the repository is deleted or transferred out of the account.

## app_installation_token

| Field | Notes |
|-------|-------|
| id | PK |
| installation_id | index |
| token_hash (unique), token_salt, token_last_eight | as `access_token` |
| repo_ids | JSON list fixed at issue, narrowed or full coverage resolved at issue |
| permissions | JSON, fixed at issue (an upper bound, re-intersected at use) |
| expires_unix | ≤ issue + 1 h |
| revoked_unix | 0 = valid |
| created_unix | |

Valid iff not revoked, not expired, installation active, app active. Rows are purged after expiry by a cron task.

## app_manifest_code

| Field | Notes |
|-------|-------|
| id | PK |
| code_hash | unique; code itself is random and shown only in the redirect |
| app_id, user_id | |
| secret_payload_encrypted | private key PEM, webhook secret and client secret, encrypted; cleared on use or expiry |
| expires_unix | created + 10 min |
| used_unix | 0 = unused |

Single use and cleared on exchange; a cron task clears expired payloads.

## app_delivery

| Field | Notes |
|-------|-------|
| id | PK |
| uuid | unique, sent as `X-Gitea-Delivery` |
| app_id, installation_id | indexed |
| event_type | |
| payload_content | JSON, retained per existing hook task retention |
| request_info, response_info | JSON, as hook tasks |
| is_delivered, is_succeed | |
| delivered_unix, created_unix | |

Redelivery creates a new row; refused if the installation is suspended or gone.

## Added columns on existing tables

| Table | Column | Purpose |
|-------|--------|---------|
| oauth2_application | app_id (index, default 0) | Links the app's client identity; such rows are hidden from the user's OAuth2 list and use app token lifetimes |
| issue, comment, review, release | via_app_id (index, default 0) | "via <app>" badge, set by services from the doer only |

The `user` table gets no new columns; bots are rows of the existing bot type.

## Catalogs (code, not tables)

- **Permission categories**: `metadata` (read), `contents`, `issues`, `pull_requests`, `commit_statuses`, `releases`, `packages`, `members` (read, account-level), each `none|read|write`.
- **Events**: push, create, delete, pull_request, pull_request_review, issues, issue_comment, release, status, repository, member; lifecycle: installation (created, deleted, suspend, unsuspend), installation_repositories (added, removed).
