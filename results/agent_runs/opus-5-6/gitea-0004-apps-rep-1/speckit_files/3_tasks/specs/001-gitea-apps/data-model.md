# Data Model: Gitea Apps

New models live in `models/app`, which must not import `models/repo` or `models/perm/access` ([research R2](research.md#r2-repository-permission)). Times are Unix timestamps. Secrets marked *hash* are never stored in readable form.

## New tables

### `app`

| Field | Type | Notes |
|---|---|---|
| `id` | int64 | The App ID |
| `owner_id` | int64, index | Individual user or organization |
| `slug` | string, unique | `[a-z0-9]` and single inner hyphens, at most 34 characters |
| `name`, `description`, `homepage_url` | text | Name required |
| `bot_user_id` | int64, unique | `<slug>[bot]` |
| `oauth2_application_id` | int64, unique | Client credentials and callback addresses |
| `is_public` | bool | Default false |
| `permissions` | JSON | Requested: category → level |
| `events` | JSON | Requested event names |
| `revision` | int64 | Increases with each added permission, level or event |
| `suspended_unix`, `suspended_by_id` | | Instance-wide suspension |
| `created_unix`, `updated_unix` | | |

The webhook address and secret are in `webhook`; the logo is the bot's avatar.

**Usable** when the feature is on, the app is not suspended, and its owner is active and not barred from signing in.

### `app_key`

`id`, `app_id` (index), `public_key` (PEM), `fingerprint` (unique, SHA-256 of the DER public key), `created_by_id`, `created_unix`, `last_used_unix`.

At most two per app, enforced under a `globallock` for the app. Keys are RSA 2048-bit.

### `app_installation`

| Field | Type | Notes |
|---|---|---|
| `id` | int64 | |
| `app_id`, `account_id` | int64, unique together | One per account; index on `account_id` |
| `repository_selection` | `all` \| `selected` | |
| `permissions`, `events` | JSON | Approved by an owner |
| `reviewed_revision` | int64 | Last `app.revision` approved or declined |
| `token_generation` | int64 | Increases on each suspension |
| `installer_id` | int64 | Informational |
| `suspended_unix`, `suspended_by_id` | | Suspension by an account owner |
| `created_unix`, `updated_unix` | | |

### `app_installation_repo`

`id`, `installation_id` and `repo_id` (unique together, index on `repo_id`), `created_unix`. Used with `selected`; kept but ignored under `all`. IDs are never reused ([R7](research.md#r7-installation-tokens-and-immediate-stop)).

### `app_installation_token`

| Field | Type | Notes |
|---|---|---|
| `id` | int64 | |
| `installation_id` | int64, index | |
| `token_hash` | string, unique | *hash* |
| `generation` | int64 | Must equal the installation's |
| `permissions` | JSON | As issued |
| `scope` | `all` \| `selected` \| `explicit` | |
| `max_installation_repo_id` | int64 | For `selected` |
| `repo_ids` | JSON | For `explicit`, at most 500 |
| `created_unix`, `expires_unix` (index) | | Lifetime at most one hour |

### `app_user_session`

`id`, `grant_id` (index), `refresh_counter`, `created_unix`, `expires_unix` (index). One per completed sign-in; refresh and access JWTs carry its ID.

### `app_manifest`

| Field | Type | Notes |
|---|---|---|
| `id` | int64 | |
| `lookup_hash` | string, unique | *hash* of the value in the confirmation URL |
| `target_owner` | string | From the submission address |
| `content`, `state` | text | Content at most 64 KB |
| `user_id` | int64, index | 0 until claimed by a signed-in user |
| `claimed_unix` | | Used for the hourly limit |
| `logo_path` | string | Preview in avatar storage |
| `app_id` | int64 | Set on confirmation |
| `code_hash` | string, index | *hash* of the exchange code |
| `code_used_unix` | | |
| `created_unix`, `expires_unix` (index) | | 15 minutes until claimed, 1 hour until confirmed, then 10 minutes |

Rows are kept for 24 hours for the hourly limit; `content` is cleared on expiry or use.

### `app_request`

`id`, `app_id` and `account_id` (unique together), `repo_id`, `requester_id`, `created_unix`. A row exists only while the request is open; installing, dismissing or deleting the app removes it.

### `app_commit`

`id`, `repo_id` and `commit_sha` (unique together), `app_id`, `user_id`. Commits created through the API with a user-to-server token.

## Changed tables

| Table | Added | Purpose |
|---|---|---|
| `oauth2_application` | `app_id` (index, default 0) | Marks app credentials; excluded from OAuth2 application management |
| `webhook` | `app_id` (index, default 0) | Marks app webhooks; excluded from system and default webhook queries |
| `hook_task` | `app_installation_id`, `repo_id` (default 0) | Recheck before sending |
| `issue`, `comment`, `review`, `release` | `via_app_id` (default 0) | Badge |
| `notification` | `app_id`, `app_account_id`, `app_reason` | App notifications |

## Migrations

The last migration is 369. Add under `modelmigration/v29`, renumbering if others land first:

- **370**: create the new tables.
- **371**: add the columns above with `SyncWithOptions` and `IgnoreDropIndices`.

No existing data is changed.

## Validation

- **Addresses**: homepage, webhook, manifest redirect and logo must be absolute `http` or `https` URLs without credentials. Callbacks follow the OAuth2 rules, including `CUSTOM_SCHEMES`; at most 10.
- **Permissions**: known categories and levels only; *metadata* is always `read`; *organization members* at most `read`.
- **Events**: known names; the matching permission is not required but the form warns if it is missing.
- **Selected repositories**: must belong to the account. Unknown and foreign repositories give the same error.
- **App limit**: counted under a `globallock` for the owner.

## Effective access

For an installation token on a repository:

```text
app usable AND installation not suspended AND generation matches AND not expired
AND repository.owner_id = installation.account_id
AND repository in current selection AND repository in the token's scope
→ per category: min(token, installation approved, app requested)
```

For a user-to-server token, use the app's installation on the repository's owner without the token parts, then `min(user's own access, installation approved, app requested)`. The user must be active and meet two-factor enforcement, and the grant must exist.

## State transitions

**Installation**

| From | Action | To | Effects |
|---|---|---|---|
| none | install | active | Approved set = shown set; open request removed; `created` event |
| active | suspend | suspended | Generation +1; tokens deleted; `suspend` event |
| suspended | unsuspend | active | Same repositories and permissions; `unsuspend` event |
| any | uninstall | none | Tokens and repository rows deleted; bot removed from allowlists; `deleted` event |

Instance-wide suspension is separate, increments every installation's generation, and does not change account-level suspension.

**Pending change**: derived, not stored. It exists when the app requests more than approved. It is *Updated* while `reviewed_revision < app.revision` and *declined* otherwise; a declined change can still be approved.

**Manifest**: stored → claimed → confirmed (app created, code issued) → exchanged, or expired from any state. Each step is a conditional update.

## Deletion and ownership changes

| Event | Effect |
|---|---|
| App deleted | Installations, keys, tokens, grants, sessions, webhook and requests deleted; bot deactivated and kept |
| App made private | Existing installations stay; outside owners notified |
| Repository deleted or transferred | Rows in `app_installation_repo` removed; removal event; bots of the old account's apps removed from allowlists |
| User or organization deleted | Refused while it owns apps (purge deletes them); its installations are uninstalled |
| Installer leaves or is deleted | No effect on the installation |

## Cleanup

A cron task `cleanup_apps`, hourly, removes expired tokens, sessions, manifests and logo previews.
