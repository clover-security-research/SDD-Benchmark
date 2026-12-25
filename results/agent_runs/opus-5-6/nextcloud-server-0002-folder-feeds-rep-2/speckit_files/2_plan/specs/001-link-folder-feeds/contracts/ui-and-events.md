# Contract: User Interface, Activity, Notifications, Audit

## Files app

| Element | Shown when | Behaviour |
|---|---|---|
| *New → Add from link* | `links.enabled`, READ and CREATE on the folder, not a public share, not end-to-end encrypted | Opens the dialog; focus returns to *New* on close |
| Dialog | | Address, name, sign-in, **Keep this up to date** with schedule. Button **Add** or **Create feed** |
| Progress header | The user has links in this folder that have not ended | Name, progress bar (indeterminate for unknown sizes), failure reason |
| **Feeds** tab | Folder, `links.feeds`, READ and CREATE, not a public share | One entry per feed with the FR-036 fields and the actions Edit, Run now, Pause or Resume, Delete |

- The address is checked 500 ms after typing ends, and again when the form is submitted.
- **Keep this up to date** is disabled with an explanation if `feedsAvailable` is false.
- Edit: saved sign-in shows "Saved — leave empty to keep". Once scheme, host or port differ, the hint disappears and a choice is required.
- Triggered feeds: URL with copy button, a `curl` example, **Reset URL** with confirmation, and the text "Anyone who has this URL can start runs of this feed."
- While runs are pending or running, the tab refreshes every 5 seconds.
- Paused feeds show the reason. For `creator_access`, the button reads **Resume and take over**.
- All controls work with the keyboard and have accessible names. Status is never shown by colour alone.

## Administration settings

Section "Add from link and feeds" in the `files` form, with the six settings of FR-050. Text below *Internal hosts*:

> Anyone who can add links can read every web service on these hosts that does not ask for further sign-in.

Hints: required temporary space next to the maximum size, and a warning if background jobs do not use cron.

## Activity

App `files`, type `file_feeds`, setting "A link or feed was added, changed or run". Object: the folder, or the file for updates.

| Subject | Parameters |
|---|---|
| `link_added` | actor, file, source host |
| `feed_created`, `feed_edited`, `feed_paused`, `feed_resumed`, `feed_taken_over`, `feed_deleted` | actor (empty for automatic pauses), feed, folder, reason |
| `feed_updated_file` | feed, creator, file |

## Notifications

| Subject | Recipient | Limit |
|---|---|---|
| `link_done`, `link_failed` | User who added the link | One per link |
| `feed_failed` | Creator | First failure of a series |
| `feed_paused_failures` | Creator and folder owner | Once per pause |
| `feed_paused_access` | All remaining members | Once per pause |
| `feed_paused_moved` | All members | Once per pause |
| `feed_skipped_budget` | Creator | One per day |

Text of `feed_paused_access`: "The feed '{feed}' was paused because {user} no longer has access. Resume it to take it over." Notifications contain at most the source host. They are removed when the feed is resumed or deleted.

## Audit log

Sent as `CriticalActionPerformedEvent`.

| Operation | Parameters |
|---|---|
| `files.feed.created`, `files.feed.deleted` | feed, folder, file name, actor |
| `files.feed.updated` | feed, names of changed fields, actor |
| `files.feed.paused`, `files.feed.resumed`, `files.feed.taken_over` | feed, reason, actor, previous creator |
| `files.feed.trigger_reset` | feed, actor |
| `files.feed.run` | feed, redacted address, bytes, result, reason, cause, actor or client IP |
| `files.link.downloaded` | redacted address, bytes, result, reason, actor |
| `files.links.settings_changed` | setting, old value, new value, actor |

Redacted address: scheme, host, port, path and parameter names, for example `https://host/a.csv?key=&sig=`. The path is recorded, because FR-055 only removes parameter values.
