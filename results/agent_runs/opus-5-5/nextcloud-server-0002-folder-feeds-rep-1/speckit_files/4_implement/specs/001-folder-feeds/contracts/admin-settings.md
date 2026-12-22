# Contract: Admin settings, capabilities, events

**Feature**: `001-folder-feeds` | Implements FR-005, FR-039, FR-042, FR-043, US6

## App config keys (`OCA\Files\ConfigLexicon`, app `files`)

| Key | ValueType | Default | Valid range | UI label |
|---|---|---|---|---|
| `feeds_allow_links` | BOOL | `true` | — | Allow add from link (also controls feeds) |
| `feeds_allow_feeds` | BOOL | `true` | — | Allow feeds |
| `feeds_internal_hosts` | ARRAY of string | `[]` | each entry: valid host name, `*.` + valid domain suffix, or IP literal; ≤ 500 entries | Internal hosts (one per line) |
| `feeds_max_file_size` | INT (bytes) | `2147483648` | `1048576` – `53687091200` | Maximum file size |
| `feeds_daily_budget` | INT (bytes) | `10737418240` | `0` (unlimited) – `PHP_INT_MAX` | Daily transfer per person |
| `feeds_min_interval` | INT (seconds) | `3600` | `3600` – `604800` | Minimum feed interval |

Effective switches: links are enabled when `feeds_allow_links` is true. Feeds are enabled when **both** keys are true. The keys are independent of `allow_local_remote_servers` (FR-043).

`occ config:app:set files feeds_max_file_size --value=…` is validated by the existing `OCA\Files\Listener\BeforeAppConfigSetListener` (out-of-range → exception, value not stored).

## OCS endpoint `PUT /ocs/v2.php/apps/files/api/v1/feeds/settings`

- `OCA\Files\Controller\FeedSettingsController`, admin only (the framework default without `#[NoAdminRequired]`; `OCA\Files\Settings\AdminSettings` is not an `IDelegatedSettings`, so `#[AuthorizedAdminSetting]` cannot be used), `#[PasswordConfirmationRequired]`.
- Body: any subset of `{ "allow_links": bool, "allow_feeds": bool, "internal_hosts": string[], "max_file_size": int, "daily_budget": int, "min_interval": int }`.
- 200 → full settings object (same keys). 400 `{ "message", "field" }` for any invalid value; then nothing is stored (all-or-nothing).
- For each changed key, it dispatches `CriticalActionPerformedEvent('Feeds setting "%s" changed by %s', …, operation: 'files.feeds.settings_changed')` (US6 AS5).

`GET` on the same URL returns the settings for admins. The admin page also receives them through initial state `files/filesFeedsSettings`.

## Capabilities (`OCA\Files\Capabilities`, logged-in only)

```json
{ "files": { "feeds": { "links_enabled": true, "feeds_enabled": true, "min_interval": 3600, "max_file_size": 2147483648 } } }
```
These are not added to `PublicCapabilities`.

## Audit operations (`CriticalActionPerformedEvent`, picked up by `admin_audit`)

| Operation | Parameters (never secrets) |
|---|---|
| `files.link.added` | user, folder id, url (redacted), file name |
| `files.feed.created` | user, feed id, folder id, display name, url (redacted), schedule |
| `files.feed.updated` | user, feed id, changed fields (`auth` → "sign-in changed", `signing_secret` → "signing secret changed") |
| `files.feed.deleted` / `paused` / `resumed` | user (or `system` with reason), feed id |
| `files.feed.run` | feed id, url used (redacted), bytes, result, started_by (`schedule` \| `manual:<uid>` \| `trigger:<ip>` \| `create:<uid>`) |
| `files.feeds.settings_changed` | admin, key, new value (the hosts list is logged in full; it contains no secrets) |

Redaction (`FeedUrlRedactor`): `scheme://host[:port]/path`. Userinfo, query and fragment are dropped.

## Activity (`OCA\Files\Activity\FeedProvider`, setting `FeedChanged`, type `file_feeds`)

Subjects: `link_added`, `feed_created`, `feed_updated`, `feed_paused`, `feed_resumed`, `feed_deleted`, `feed_file_updated`. Parameters: actor (user), feed (`highlight` with display name), file/folder (`file`), creator (user, for `feed_file_updated`). They are published to the actor and the folder's members (research R12).

## Notifications (`OCA\Files\Notification\Notifier`, app `files`)

| Subject | Recipient | Message (en) |
|---|---|---|
| `feed_link_ready` | link adder | "{file} is ready" (link to file) |
| `feed_link_failed` | link adder | "{file} could not be added: {reason}" |
| `feed_run_failed` | feed creator | "Feed {feed} failed: {reason}" (sent on the 1st failure after a success, not on every failure) |
| `feed_paused` | creator + folder owner (`failures`); members (`creator_lost_access`, `creator_deleted`, `folder_missing`) | "The feed '{feed}' was paused because {creator} no longer has access. Resume it to take it over." / "…after 5 failed runs" |
| `feed_budget_reached` | person charged | "Your daily transfer limit is reached; {feed} was skipped" (at most once per user per day) |
