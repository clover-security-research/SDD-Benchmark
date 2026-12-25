# Contract: Activity, Notifications and Audit Log

No entry may contain sign-in details, signing secrets, trigger URLs, response content or resolved addresses. Activity and notifications contain no source URLs either.

## Activity (app `files`, type `feeds`)

Object: the folder, or the file for `feed_updated` and `link_added`. Sent to everyone with access to the folder.

| Subject | Text |
|---------|------|
| `link_added` | {actor} added {file} from a link |
| `feed_created`, `feed_edited`, `feed_resumed`, `feed_deleted` | {actor} created / edited / resumed / deleted the feed "{feed}" |
| `feed_paused` | {actor} paused the feed "{feed}", or without a person: The feed "{feed}" was paused |
| `feed_updated` | {feed} updated {file} — feed set up by {creator} |

`link_added` is written when the file has been stored.

## Notifications (app `files`)

| Subject | To | Text |
|---------|----|------|
| `link_finished` | person who added it | {file} was added to {folder} |
| `link_failed` | person who added it | "{name}" could not be added: {reason} |
| `feed_failed` | creator, for the first failure in a row | The feed "{feed}" could not be updated: {reason} |
| `feed_paused_failures` | creator and folder owner | The feed "{feed}" was paused after 5 failed attempts: {reason} |
| `feed_paused_creator` | remaining members | The feed '{feed}' was paused because {creator} no longer has access. Resume it to take it over. |
| `feed_paused_moved`, `feed_paused_location` | members | The feed "{feed}" was paused because its file / folder was moved |
| `budget_reached` | feed creator or person who added the link, once per day | Your daily transfer limit is reached. Transfers continue tomorrow. |

Object: `feed`, `link` or `transfer_budget`, with its ID. Resuming or deleting a feed removes its notifications.

## Audit log

`CriticalActionPerformedEvent`, recorded by `admin_audit`.

| Operation | Parameters |
|-----------|------------|
| `files.feed.created`, `.deleted`, `.paused`, `.resumed`, `.trigger_url_replaced` | feed ID, feed name, folder ID, person, (paused) reason |
| `files.feed.edited` | as above, and names of changed fields: `name`, `url`, `file_name`, `schedule`, `sign-in`, `signing secret` |
| `files.feed.run` | feed ID, feed name, source URL, bytes received, result and reason, cause, person or client IP |
| `files.link.added` | link ID, folder ID, person, source URL |
| `files.link.run` | link ID, person, source URL, bytes received, result and reason |
| `files.feed_settings.changed` | setting, old value, new value |

- Source URLs are reduced to scheme, host, port and path. For a trigger with its own URL, that URL is used.
- Every started or refused run is recorded, including `skipped` and `discarded`.
- Run events are sent only from background jobs, never during a trigger call, because log entries include the request address.
