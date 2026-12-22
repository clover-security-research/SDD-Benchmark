# Contract: UI Entry Points, Activity, Notifications and Audit Log

**Feature**: `001-folder-feeds` | Requirements: FR-001, FR-007, FR-013, FR-033, FR-037 – FR-040

## UI entry points (Files app, Vue 3)

| Surface | Registered via | Shown when | Never shown |
|---|---|---|---|
| *New → Add from link* | `addNewFileMenuEntry()` in `apps/files/src/init.ts` | Logged in, `Permission.CREATE` on folder, capability `files.link_import.enabled` | Public share pages (`isPublicShare()`), read-only folders, federated shares |
| *Keep this up to date* (dialog section) | `AddFromLinkDialog.vue` | Above, plus `feeds` capability on, `Permission.CREATE` **and** `Permission.UPDATE`, folder not on team folder / external storage | Otherwise hidden; the server refuses anyway |
| Schedule options | dialog / edit form | Only options with interval ≥ `min_interval` (`triggered` always) | – |
| *Feeds* sidebar tab | `registerSidebarTab()` (`@nextcloud/files`) | Node is a folder, user has CREATE+UPDATE, not public share, feeds capability on | Read-only members, public visitors |
| Admin section "Add from link and feeds" | `apps/files/src/views/SettingsAdmin.vue` | Admin settings → Files (existing Files admin form) | – |

Placeholder: a loading-state node in the current folder listing showing `bytesDone / bytesTotal`, polled every 2 s from `GET /link/imports/{id}`; replaced by the real file on success, removed on failure.

Feeds tab per feed (FR-037): name, source host, schedule (localised, with time zone), last run (relative time, result, size), next run, creator; for triggered feeds the trigger address with *Copy* and *Regenerate trigger address*; actions *Run now*, *Pause*/*Resume*, *Edit*, *Delete*; *Advanced → Signing secret* (set/replace/remove; shows only "set"/"not set"). Sign-in fields in edit show placeholder "Saved — leave empty to keep".

## Activity (app `files`, type `files_feeds`, setting `FeedChanged`)

Recipients: users who have feed permission (CREATE+UPDATE) on the folder at the time of the event. Object: the folder.

| Subject | Rendered text (en) |
|---|---|
| `link_added` | {actor} added {file} from {host} |
| `feed_created` | {actor} created the feed {feed} |
| `feed_edited` | {actor} edited the feed {feed} |
| `feed_taken_over` | {actor} edited the feed {feed} and took it over from {previous} |
| `feed_paused` | {actor} paused the feed {feed} / The feed {feed} was paused: {reason} |
| `feed_resumed` | {actor} resumed and took over the feed {feed} |
| `feed_deleted` | {actor} deleted the feed {feed} |
| `feed_file_updated` | {feed} updated {file} — feed set up by {creator} |

No Activity is created for `unchanged` runs (SC-010). Parameters never include sign-in, secrets, tokens or query strings.

## Notifications (app `files`, `OCA\Files\Notification\Notifier`)

| Subject | To | Text (en) |
|---|---|---|
| `link_import_succeeded` | requester | {file} was added to {folder} |
| `link_import_failed` | requester | {file} could not be added: {reason} |
| `feed_run_failed` | creator | The feed {feed} failed: {reason} |
| `feed_paused` | creator + owner (failures); all members (lost access / folder trashed / file moved out) | The feed {feed} was paused because {reason}. / The feed '{feed}' was paused because {person} no longer has access. Resume it to take it over. |
| `feed_budget_reached` | person charged | Today's download limit was reached; the feed {feed} was skipped. |

Reasons are translated from result codes in data-model.md.

## Admin audit log (via `OCP\Log\Audit\CriticalActionPerformedEvent`)

| Action | Logged parameters |
|---|---|
| Feed created / deleted / paused / resumed | feed id, folder id, actor, source (redacted), reason (pause) |
| Feed edited | feed id, actor, changed field names; `sign-in changed`, `signing secret changed`, `trigger address regenerated` as labels without values |
| Feed run | feed id, source `scheme://host[:port]/path` (no user-info, no query values), effective file name, bytes, result, start type (`schedule` \| `manual` by {user} \| `trigger` from {ip} \| `create`) |
| One-off link download | requester, folder id, source (redacted), bytes, result |
| Admin setting changed | key, old value, new value |

`obfuscateParameters` stays `false` because no secret is ever passed as a parameter.
