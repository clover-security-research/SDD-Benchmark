# Contract: Interface surfaces, capabilities and records

What the feature exposes besides its HTTP endpoints ([ocs-api.md](./ocs-api.md), [trigger-endpoint.md](./trigger-endpoint.md)).

## Capabilities (signed-in users only)

Added to the Files capabilities returned by `apps/files/lib/Capabilities.php`; not added to the public capabilities.

```text
files.link_fetch = {
  "enabled": bool,          # Add from link available
  "feeds_enabled": bool,    # false when either switch is off
  "max_size": int,          # bytes
  "min_interval": int       # seconds
}
```

The interface uses these values only to hide options; the server enforces every rule again.

## Interface surfaces

| Surface | Shown when | Behaviour |
|---|---|---|
| *New → Add from link* (`apps/files/src/newMenu/`) | `link_fetch.enabled`, the current folder has create **and** read permission for the signed-in user, not a public share page | Opens the dialog |
| Add from link dialog | — | Address field (checked on paste/blur through `POST /links/check`), editable suggested name, *Sign in to this site* (none / username and password / token; warning for `http` addresses), *Keep this up to date* with the schedules the check returned (hidden when `feedsAllowed` is false). Primary button **Add** or **Create feed** |
| Pending links header in the file list | The signed-in user has pending links in the open folder | One row per link with name and progress; disappears when done; the new file is announced with `files:node:created` |
| *Feeds* sidebar tab | Node is a folder, signed-in user has create permission, `feeds_enabled`, not a public share page | Lists feeds (name, source host, schedule and effective interval, last run time/result/size, next run, set up by), actions Edit, Pause/Resume, Run now, Delete, and for *When triggered* feeds the trigger URL with Copy and Regenerate. Sign-in fields in Edit show "Saved — leave empty to keep" and never a value |
| *Admin settings → Add from link and feeds* (existing Files admin page) | Administrator | The six settings of FR-036; saving asks for password confirmation |

The menu entry, the tab and the dialog are not registered in public share pages or embedded pickers; there is no public counterpart of these surfaces.

## Notifications (app `files`, existing notifier)

| Subject | To | Content |
|---|---|---|
| `link_ready` | Person who added the link | File name, link to the file |
| `link_failed` | Person who added the link | File name, reason category |
| `feed_run_failed` | Feed creator | Feed name, reason category; replaces an earlier one for the same feed |
| `feed_paused` | `failures`: creator and folder owner. `creator_access_lost`, `unsupported_location`: folder members | Feed name, reason; for `creator_access_lost` the takeover text of US6 |
| `budget_reached` | Person whose budget is used up | At most once per day |

## Activity (app `files`, shown in the folder's stream)

| Type | Subject parameters |
|---|---|
| `link_added` | actor, file, source host |
| `feed_created`, `feed_edited`, `feed_paused`, `feed_resumed`, `feed_deleted` | actor, feed name, folder, source host |
| `feed_file_updated` | feed name, file, feed creator ("*Nightly report* updated *report.pdf* — feed set up by *Jakob*") |

Only the source host appears, never the full address.

## Admin audit log (`OCP\Log\Audit\CriticalActionPerformedEvent`)

| Operation | Fields |
|---|---|
| `files.feed.created` / `.deleted` / `.paused` / `.resumed` / `.trigger_regenerated` | feed id, name, folder id, actor, pause reason where relevant |
| `files.feed.edited` | feed id, actor, list of changed fields with old/new values; sign-in and signing secret only as `sign-in changed` / `signing secret changed` |
| `files.feed.run` | feed id, source address without query part, bytes, result, reason, started by (`first`, `schedule`, `manual` + user, `trigger` + caller address) |
| `files.link.run` | user, folder id, source address without query part, bytes, result, reason |
| `files.feed.trigger_refused` | caller address, refusal kind (`not_found`, `rate_limited`, `too_large`, `signature`, `malformed`, `url`, `file_name`), feed id when the token matched |
| `files.linkfetch.setting_changed` | administrator, setting, old value, new value |

## Never present in any of the above (FR-050)

Sign-in details, signing secrets, trigger tokens or full trigger URLs, query parts of source addresses, and response content from sources. This also holds for the Nextcloud server log.
