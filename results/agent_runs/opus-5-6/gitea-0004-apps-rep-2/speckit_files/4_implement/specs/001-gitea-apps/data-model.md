# Data Model: Gitea Apps

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

New tables live in `models/app`. IDs are 64-bit auto-increment; times are `timeutil.TimeStamp` (Unix seconds). One migration, **370** (`modelmigration/v29/v370.go`), creates the tables and adds the columns. If another migration takes that number first, use the next free one.

## Overview

```mermaid
erDiagram
  USER ||--o{ APP : owns
  APP ||--|| USER : "bot account"
  APP ||--|| OAUTH2_APPLICATION : "client credentials"
  APP ||--o| WEBHOOK : "webhook"
  APP ||--o{ APP_KEY : has
  APP ||--o{ APP_INSTALLATION : "installed as"
  USER ||--o{ APP_INSTALLATION : "account"
  APP_INSTALLATION ||--o{ APP_INSTALLATION_REPO : selects
  APP_INSTALLATION ||--o{ APP_INSTALLATION_TOKEN : issues
  APP_INSTALLATION_TOKEN ||--o{ APP_INSTALLATION_TOKEN_REPO : "limited to"
  APP ||--o{ APP_REQUEST : "requested by"
  APP ||--o| APP_MANIFEST_CODE : "exchanged with"
  OAUTH2_APPLICATION ||--o{ OAUTH2_GRANT : "user authorization"
  WEBHOOK ||--o{ HOOK_TASK : deliveries
```

## Shared value types

### Permissions (embedded columns)

Small integers: 0 none, 1 read, 2 write. Values match `perm.AccessMode`.

| Column | Category (API name) | Allowed | Repository unit |
|---|---|---|---|
| – | `metadata` | always read, not stored | – |
| `perm_contents` | `contents` | none, read, write | Code |
| `perm_issues` | `issues` | none, read, write | Issues |
| `perm_pull_requests` | `pull_requests` | none, read, write | PullRequests |
| `perm_statuses` | `statuses` | none, read, write | – |
| `perm_releases` | `releases` | none, read, write | Releases |
| `perm_packages` | `packages` | none, read, write | Packages |
| `perm_members` | `members` | none, read | – |

### Events (bit mask)

Column `events`, `BIGINT`. Bit positions are permanent; new events take the next free bit.

| Bit | Event | Bit | Event |
|---|---|---|---|
| 0 | `push` | 6 | `issue_comment` |
| 1 | `create` | 7 | `release` |
| 2 | `delete` | 8 | `status` |
| 3 | `pull_request` | 9 | `repository` |
| 4 | `pull_request_review` | 10 | `member` |
| 5 | `issues` | | |

The interface offers `create` and `delete` together (FR-045). Lifecycle events have no bit; they are always sent.

## New tables

### `app`

| Column | Type | Rules |
|---|---|---|
| `id` | PK | The public App ID |
| `owner_id` | index | User or organization |
| `bot_user_id` | unique | Bot account |
| `oauth2_application_id` | unique | Client credentials |
| `slug` | unique, 35 | Fixed after creation; see [R9](./research.md#r9-bot-accounts) |
| `name` | 100 | Required, not unique |
| `description` | text | At most 2,000 characters |
| `homepage_url` | text | Required, `http`/`https` |
| `is_public` | bool | Default false |
| *permissions* | embedded | Requested |
| `events` | bigint | Requested; each needs its category at *read* or above |
| `permissions_version` | bigint | Increased when permissions or events change |
| `is_suspended`, `suspended_unix` | bool, time | Instance-wide; site administrators only |
| `created_unix`, `updated_unix` | time | |

Callback URLs are held by the OAuth2 application (`redirect_uris`); the first is used after installing. The logo is the bot account's avatar. The webhook's URL and active flag are in `webhook`.

Validation: at most `MAX_APPS_PER_OWNER` apps per owner, counted under a lock per owner; user owners need `ALLOW_USER_APPS`.

### `app_key`

| Column | Type | Rules |
|---|---|---|
| `id` | PK | |
| `app_id` | unique with `fingerprint` | |
| `fingerprint` | 64 | `SHA256:<base64>` of the public key; the `kid` |
| `public_key` | text | PEM |
| `created_unix`, `last_used_unix` | time | Last use is updated at most once a minute |

At most two per app, enforced under a lock per app. Deleting a row ends its use at once.

### `app_installation`

| Column | Type | Rules |
|---|---|---|
| `id` | PK | The public `installation_id` |
| `app_id` | unique with `owner_id` | |
| `owner_id` | index | Account; for a private app, the app's owner at installation |
| `all_repositories` | bool | If false, only rows in `app_installation_repo` |
| *permissions* | embedded | **Approved** |
| `events` | bigint | **Approved** |
| `reviewed_version` | bigint | `permissions_version` the owner last approved or declined |
| `reviewed` | JSON text | Permissions and events at that time; only for marking **Updated** |
| `installer_id` | bigint | Who installed it |
| `is_suspended`, `suspended_unix`, `suspended_by_id` | | By an account owner |
| `created_unix`, `updated_unix` | time | |

**Invariant**: approved ≤ requested, for every category and event.

**Pending change** (derived): approved < requested. **Active** (derived): not suspended, app not suspended, feature enabled.

### `app_installation_repo`

`installation_id` + `repo_id` (unique), index on `repo_id`. Only repositories with `repository.owner_id = installation.owner_id`.

### `app_installation_token`

| Column | Type | Rules |
|---|---|---|
| `id` | PK | Carried in the doer data |
| `installation_id` | index | |
| `token_hash` | unique, 64 | SHA-256, hex |
| `is_repo_limited` | bool | If true, only rows in `app_installation_token_repo`, even when there are none |
| *permissions* | embedded | Granted at issue |
| `created_unix` | index | For the metric |
| `expires_unix` | index | At most one hour after creation |
| `revoked_unix` | time | Zero while valid |

### `app_installation_token_repo`

`token_id` + `repo_id` (unique), index on `repo_id`.

### `app_request`

| Column | Type | Rules |
|---|---|---|
| `id` | PK | |
| `app_id`, `repo_id` | unique together | One pending request; a row exists only while pending |
| `requester_id` | bigint | |
| `created_unix` | time | |

The row is deleted when an owner installs the app so that it covers the repository, dismisses the request, or when the app or repository is deleted.

### `app_manifest_draft`

| Column | Type | Rules |
|---|---|---|
| `id` | PK | |
| `key_hash` | unique, 64 | SHA-256 of the random key in the URL |
| `organization` | text | As submitted; empty for the user's own account |
| `content` | long text | Raw manifest, at most 64 KB, untrusted |
| `state` | text | At most 1 KB, returned unchanged |
| `user_id` | bigint | 0 until the first eligible viewer opens it |
| `logo_path`, `logo_result` | text | Result of the single fetch |
| `expires_unix` | index | One hour after submission |

### `app_manifest_code`

| Column | Type | Rules |
|---|---|---|
| `id` | PK | |
| `app_id` | unique | |
| `code_hash` | unique, 64 | SHA-256 |
| `private_key_encrypted`, `client_secret_encrypted` | text | Erased with the row |
| `expires_unix` | index | 10 minutes after creation |

### `app_commit`

`repo_id` + `commit_sha` (unique), `app_user_id` (the bot). Written for commits created through the API with a user token. Deleted with the repository.

## Changed tables

| Table | Change |
|---|---|
| `webhook` | `app_id` (index, default 0); `secret_encrypted` (text). For app webhooks `secret`, `repo_id` and `owner_id` stay empty |
| `hook_task` | `installation_id` (index, default 0), `repo_id` (default 0), `app_category` (small int, permission needed) |
| `notification` | `app_installation_id`, `app_request_id` (default 0); new source *app*; `repo_id` is 0 for these rows |
| `issue`, `comment`, `release` | `via_app_id` (default 0): the bot's user ID |

Unchanged tables that gain rows: `user` (bot), `oauth2_application` (`uid` = bot), `oauth2_grant` (user authorization).

Existing rows need no conversion: every new column defaults to "not an app".

## Access rules

Used for every request, list and event; see [R2](./research.md#r2-computing-permissions).

**Covers(installation, repository)** is true when the installation is active, the repository's owner is the installation's owner, and either `all_repositories` is set or a selected row exists.

| Credential | Repository in reach | Level per category |
|---|---|---|
| Installation token | Covers, and in the token's list if limited | min(token, approved) |
| User token | Covers, and accessible to the user | min(user, approved) |
| App bot without a token | none | none |

## State transitions

### Installation

```mermaid
stateDiagram-v2
  [*] --> Active : owner installs
  Active --> Suspended : owner suspends
  Suspended --> Active : owner unsuspends
  Active --> [*] : uninstall
  Suspended --> [*] : uninstall
```

Instance-wide suspension of the app and `[apps] ENABLED = false` block access on top of this state without changing it. When they are lifted, each installation is as its owner left it.

### Permission change

| Change by the app owner | Installation | Owner must act |
|---|---|---|
| Raise or add | Approved stays; becomes pending; owners notified | Approve to apply, or decline |
| Lower or remove | Approved lowered in the same transaction; owners notified | No |
| Remove, then add again | Approved was lowered; becomes pending | Approve |

Approving with an outdated `permissions_version` changes nothing and shows the page again.

### Manifest

`submitted` → `opened` (bound to a user, logo fetched once) → `confirmed` (draft deleted; app, key and code created) → `exchanged` or `expired` (code row deleted).

## Deletion

| Deleted | Also removed | Kept |
|---|---|---|
| Installation | Selected repositories, tokens and their lists, bot entries in branch protection | Deliveries, until history cleanup |
| App | Keys, installations, requests, code, OAuth2 application and grants; webhook after its last notice | Bot account (no sign-in), its content, the slug |
| Repository | Rows naming it in the selected, token, request and commit tables | – |
| Account | Its installations; refused while it owns apps | – |
| User authorization | Grant, which ends access and refresh tokens | Content created through the app |
