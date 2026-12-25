# Data Model: Gitea Apps

**Feature**: `001-gitea-apps` | **Date**: 2026-12-24 | **Inputs**: [spec.md](spec.md), [research.md](research.md)

Tables use Gitea's XORM conventions: `id` primary key, `*_unix` timestamps, and
`db.RegisterModel` in each model's `init`. All tables are created by one migration,
`modelmigration/v370.go`, the next after `v369`. Each new table is listed in
`models/db` registration. Fields marked *derived* are not stored.

## Entities

### App (`app`)

An integration registered on the instance (spec: Key Entities "App").

| Field | Type | Rules |
| :--- | :--- | :--- |
| `id` | int64 | PK |
| `slug` | string | Unique across the instance (FR-003). Lowercase letters, digits and hyphens. |
| `owner_id` | int64 | User or organization that owns the app. Index. |
| `bot_user_id` | int64 | Unique. The `<slug>[bot]` user (type `UserTypeBot`). |
| `oauth2_application_id` | int64 | The client credentials row used for user authorization (research D6). |
| `name`, `description`, `homepage` | string | Shown in the directory and on the install page. |
| `logo_path` | string | Path in `AppLogos` storage. Empty if none. |
| `visibility` | enum | `public` or `private` (FR-026). |
| `permissions` | JSON map | Permission name → `read` or `write` (FR-029). |
| `events` | JSON list | Subset of the supported events (FR-015). |
| `webhook_url`, `webhook_secret` | string | Delivery target and signing secret (FR-016). |
| `callback_urls` | JSON list | Authorization callback links. |
| `suspended_by_admin_unix` | int64 | Non-zero while the app is suspended instance-wide (FR-030). Covers installations made later. |
| `created_unix`, `updated_unix` | int64 | |

**Rules**: at most 100 apps per owner (FR-001, `MAX_APPS_PER_OWNER`). A registration
that would exceed the limit is refused. A private app can only be installed on its owner's
own account (FR-026). A new installation starts suspended while the app's suspension is set.

### App key (`app_key`)

| Field | Type | Rules |
| :--- | :--- | :--- |
| `id` | int64 | PK |
| `app_id` | int64 | Index. |
| `fingerprint` | string | Unique per app. SHA-256 of the public key. Shown in the UI. |
| `public_key` | text | PEM. The private key is never stored (FR-002). |
| `created_unix`, `last_used_unix` | int64 | |

**Rules**: at most two rows per app (FR-002). Deleting a row takes effect at once (FR-002,
User Story 3 scenario 4). The private key exists only in the response that generated it.

### Installation (`app_installation`)

An app installed on one account (spec: Key Entities "Installation").

| Field | Type | Rules |
| :--- | :--- | :--- |
| `id` | int64 | PK |
| `app_id` | int64 | Unique with `account_id`. |
| `account_id` | int64 | The user or organization the app is installed on. |
| `installer_user_id` | int64 | The owner who installed it. |
| `all_repositories` | bool | `true` for "All repositories" (FR-005, US1 scenario 3). |
| `granted_permissions` | JSON map | Snapshot of the app's permissions when last confirmed. Drives the "Updated" marker (FR-029). |
| `granted_events` | JSON list | Snapshot of the app's events when last confirmed. |
| `suspended_by_owner_unix` | int64 | Non-zero while suspended by an owner (FR-009). |
| `suspended_by_admin_unix` | int64 | Non-zero while the app is suspended instance-wide (FR-030). |
| `created_unix`, `updated_unix` | int64 | |

**Derived**: `suspended` = either suspension timestamp is non-zero. An owner can clear
only `suspended_by_owner_unix`; `suspended_by_admin_unix` is cleared only by a site
administrator (User Story 10 scenario 2).

### Installation repository (`app_installation_repo`)

| Field | Type | Rules |
| :--- | :--- | :--- |
| `installation_id`, `repo_id` | int64 | Unique pair. Index on `repo_id` for event fan-out. |

**Rules**: Used only when `all_repositories` is `false`. Removing a row takes effect at
once (edge case "Repository leaves the selection").

### Installation credential (`app_credential`)

Short-lived credential issued to an app for one installation (spec: Key Entities).

| Field | Type | Rules |
| :--- | :--- | :--- |
| `id` | int64 | PK |
| `installation_id` | int64 | Index. |
| `token_hash` | string | Unique. SHA-256 of the token. The token is shown once. |
| `token_last_eight` | string | For display only. |
| `repo_ids` | JSON list | Narrowed repository set, or empty for all of the installation's (FR-006). |
| `permissions` | JSON map | Narrowed permissions, computed at issue time (FR-005). |
| `expires_unix` | int64 | `issued + INSTALLATION_TOKEN_LIFETIME`, at most one hour (FR-007). |
| `revoked_unix` | int64 | Non-zero when revoked by the app (FR-010). |
| `created_unix`, `last_used_unix` | int64 | |

**Rules**: a credential is valid when `now < expires_unix`, `revoked_unix == 0`, and its
installation is not suspended (FR-009). All three are checked on each request, with no
cache.

**State**: `issued` → `expired` (time passes) or `revoked` (app request) or
`refused` (installation suspended or uninstalled; the row is deleted on uninstall).

### Manifest code (`app_manifest_code`)

| Field | Type | Rules |
| :--- | :--- | :--- |
| `id` | int64 | PK |
| `app_id` | int64 | The app created by this manifest. |
| `code_hash` | string | Unique. SHA-256 of the one-time code. |
| `expires_unix` | int64 | Issue time plus 10 minutes (FR-023). |
| `used_unix` | int64 | Non-zero after the single exchange (FR-023). |

**State**: `issued` → `used` or `expired`. Either refuses the exchange with no credentials
returned (edge case "Manifest code reused or expired").

### User authorization (`oauth2_grant` and `oauth2_access_token`)

Reused from the existing OAuth2 provider, not a new table (research D6). The app link is
`app.oauth2_application_id`. Lifetimes come from `models/app`: access token 8 hours, refresh
token 720 hours (FR-013).

### Check run (`check_run`)

| Field | Type | Rules |
| :--- | :--- | :--- |
| `id` | int64 | PK |
| `repo_id` | int64 | Index with `head_sha`. |
| `head_sha` | string | Commit checked. |
| `app_id` | int64 | The app that posted it. |
| `name` | string | Check name, used as the required-check context. |
| `status` | enum | `queued`, `in_progress`, `completed`. |
| `conclusion` | enum | Set when completed. `success`, `failure`, `neutral`, `cancelled`, `skipped`, `timed_out`. |
| `created_unix`, `updated_unix` | int64 | |

**Rules**: usable as a required status check (FR-021, US8 scenario 4). Annotations are out
of scope for 1.29 (spec Assumptions).

### Content attribution (`app_content_attribution`)

| Field | Type | Rules |
| :--- | :--- | :--- |
| `content_type` | enum | `issue`, `comment`, `release`, `review`. |
| `content_id` | int64 | Index with `content_type`. |
| `app_id` | int64 | The app that acted for the user. |
| `user_id` | int64 | The user shown as author. |

**Rules**: written when content is created through a user-authorized app credential (FR-014).

### Webhook (`webhook`, existing) — new column

`app_id` (int64, index). Zero for repository, organization and owner webhooks. A non-zero
value marks the app's single event webhook (research D8). Deliveries use the existing
`hook_task` table unchanged.

## Relationships

```text
app 1─* app_key                 (at most 2 per app)
app 1─1 user (bot)              (bot_user_id)
app 1─1 oauth2_application      (oauth2_application_id)
app 1─* installation            (one per account, unique app_id+account_id)
installation 1─* installation_repo   (only when all_repositories = false)
installation 1─* app_credential
app 1─* manifest_code           (created by a manifest)
app 1─1 webhook                 (webhook.app_id)
app 1─* check_run               (app_id)
```

## Validation summary

- Slug unique across the instance and not equal to an existing username (FR-003, US3 scenario 5).
- Permissions and events limited to the supported vocabulary (FR-015, D13).
- A credential's permissions must be a subset of the installation's computed permissions, and
  its repositories a subset of the selection (FR-006); a larger request is refused.
- Logo: at most 1 MB, at most five redirects, 10-second timeout, resized to 256×256 (FR-025).
- Private apps are installable only on their owner's account (FR-026).

## Migration notes

- Only new tables and new columns (`webhook.app_id`, `app.suspended_by_admin_unix`, and others). No existing data changes.
- Indexes declared in the model struct tags, so `SyncAllTables` does not drop them
  (`docs/guidelines-backend.md`, XORM gotchas).
- Use `SyncWithOptions(IgnoreDrop...)` for the partial migration (`docs/guidelines-backend.md`).
- Migration test: `make test-migration` (`docs/testing.md`).
