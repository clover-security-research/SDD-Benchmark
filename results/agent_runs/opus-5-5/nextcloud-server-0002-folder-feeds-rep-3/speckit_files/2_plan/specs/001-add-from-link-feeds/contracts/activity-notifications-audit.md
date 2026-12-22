# Contract: Activity, notifications, audit log, statistics

## Activity (FR-053) — app `files`, new activity type `files_feeds`

Provider `OCA\Files\Activity\FeedProvider`, setting `OCA\Files\Activity\Settings\FeedChanged`
(registered in `apps/files/appinfo/info.xml`). Recipients: every user with access to the folder
(`IShareManager::getAccessList($folder, true)`), object type `files`, object id = folder ID (file ID for
`feed_file_updated`).

| Subject | Parameters | English rendering |
|---|---|---|
| `link_added` | actor, file | *{actor} added {file} from a link* |
| `feed_created` | actor, feed, folder | *{actor} set up the feed {feed} in {folder}* |
| `feed_edited` | actor, feed | *{actor} changed the feed {feed}* |
| `feed_paused` | actor?, feed, reason | *{actor} paused the feed {feed}* / *The feed {feed} was paused* |
| `feed_resumed` | actor, feed | *{actor} resumed the feed {feed}* |
| `feed_taken_over` | actor, feed, previous | *{actor} took over the feed {feed} from {previous}* |
| `feed_deleted` | actor, feed | *{actor} deleted the feed {feed}* |
| `feed_file_updated` | feed, file, creator | *{feed} updated {file} — feed set up by {creator}* |

## Notifications (FR-055, FR-041, FR-018) — app `files`, `Notification\Notifier`

| Subject | Recipient | Message |
|---|---|---|
| `link_ready` | link creator | *{file} was added from a link* (action: open file) |
| `link_failed` | link creator | *Could not add {name} from a link: {reason}* |
| `feed_run_failed` | creator | *The feed {feed} could not update {file}: {reason}* (deduplicated: replaces previous for same feed) |
| `feed_paused_failures` | creator + folder owner | *The feed {feed} was paused after 5 failed runs* |
| `feed_paused_access` | all folder members | *The feed '{feed}' was paused because {creator} no longer has access. Resume it to take it over.* |
| `budget_reached` | creator / link user | *Your daily download limit was reached; {feed/name} was skipped* |

`{reason}` is a translated string from the RunResult error code (+ HTTP status when relevant); never response
bodies (spec edge case).

## Audit (FR-054, US7-5…7) — `OCP\Log\Audit\CriticalActionPerformedEvent`

| Event | Message format | Parameters |
|---|---|---|
| created | `Feed "%s" created by "%s" in folder "%s"` | id, actor, folderId |
| edited | `Feed "%s" edited by "%s", changed: %s` | id, actor, comma-separated field names; credentials → `sign-in changed`, secret → `signing secret changed` |
| paused / resumed / deleted / taken over | `Feed "%s" %s by "%s"` | id, action, actor (or `system: <reason>`) |
| run | `Feed "%s" run (%s) url "%s" result "%s" bytes "%s"` | id, origin (`schedule` / `user:<uid>` / `trigger:<ip>` / `create`), redacted URL, status[:error], bytes |
| link | `Link download by "%s" url "%s" result "%s" bytes "%s"` | uid, redacted URL, result, bytes |
| setting | `Feeds setting "%s" changed to "%s" by "%s"` | key, value, admin uid |

Redaction (`UrlRedactor`): remove userinfo; replace every query parameter value with `***`; drop fragment.

## Statistics (FR-057)

App-config counters: `feeds_stats_links_added`, `feeds_stats_runs_total`, `feeds_stats_runs_unchanged`,
`feeds_stats_runs_day_<YYYY-MM-DD>` (7-day window), `feeds_stats_size_hist` (log2 buckets, JSON) — plus feeds
per schedule type via DB count. Contains no URLs, host names or file names.
