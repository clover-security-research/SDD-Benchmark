# Contract: Audit log, Activity and notifications

No entry ever contains sign-in details, signing secrets, trigger URLs or content from a source.

## Audit log (`CriticalActionPerformedEvent`)

Source addresses keep parameter names, but every query value becomes `***`. User info and fragments are removed.

| Operation | Fields |
|---|---|
| `files_feeds.link.added` | link, folder, address, user |
| `files_feeds.feed.created`, `.deleted`, `.paused`, `.resumed` | feed, name, folder, user, reason |
| `files_feeds.feed.updated` | feed, name, folder, user, changed field names (`sign-in`, `signing secret`, `address`, …) |
| `files_feeds.feed.taken_over` | feed, old creator, new creator |
| `files_feeds.trigger.replaced` | feed, user |
| `files_feeds.settings.updated` | user, setting name, old and new value |
| `files_feeds.run.finished` | run, feed or link, address, bytes, result, reason, started by: `schedule`, user, or trigger with client IP |

The user is always named in the entry, because background jobs have no session. Automatic pauses and deletions name `system`.

## Activity

Object: the folder. Affected users: all members. Source: host only.

| Subject | Author |
|---|---|
| `link_added` | Person who added it |
| `feed_created`, `feed_updated`, `feed_paused`, `feed_resumed`, `feed_deleted` | Acting member; none if automatic |
| `feed_file_updated` ("Feed *Nightly report* by *Jakob* updated *report.csv*") | Creator |

One activity setting, `files_feeds`: on in the stream, off for email.

## Notifications

| Subject | Recipients | When |
|---|---|---|
| `link_done`, `link_failed` | Person who added it | Always |
| `feed_failed` | Creator | First failure in a row |
| `budget_reached` | Creator or person who added the link | Once per person and day |
| `feed_paused_failures` | Creator and folder owner | After the 5th failure |
| `feed_paused_access` | All remaining members | "The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over." |
| `feed_paused_moved` | All remaining members | File or folder moved |

Notifications link to the folder with the Feeds tab open. Resuming or deleting a feed removes its open notifications.
