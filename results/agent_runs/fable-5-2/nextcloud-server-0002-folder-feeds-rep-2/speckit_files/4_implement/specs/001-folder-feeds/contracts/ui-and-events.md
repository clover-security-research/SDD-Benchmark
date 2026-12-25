# Contract: User interface surfaces, activity, notifications and audit entries

What users and administrators see, and what other apps (Activity, Notifications, Admin audit) receive. Texts are the English source strings, translated through the app's `l10n`.

## Files app surfaces

| Surface | Shown when | Not shown |
|---|---|---|
| *New → Add from link* | Signed-in user, folder has the create permission, *Allow add from link* on | Public share pages (all link types), read-only folders, switch off |
| **Keep this up to date** in the dialog | Additionally: *Allow feeds* on and the server reports `feedsSupported` for the folder | Team folders, external storage, folders from another server, end-to-end encrypted folders |
| **Feeds** sidebar tab on a folder | Signed-in user, folder has the create permission, both switches on | Files; public share pages; read-only folders |
| Download progress header in the file list | The current user has a one-off download queued or running for the open folder | Otherwise |
| *Admin settings → Basic settings → Add from link and feeds* | Administrators | — |

Hiding is a convenience; each rule is enforced by the server ([ocs-api.md](./ocs-api.md)).

### Dialog behaviour

- The address is checked after input (debounced) through `POST /check`; refusal shows "This address can't be reached from Nextcloud". An address with a user name and password shows "Remove the sign-in details from the address and use *Sign in to this site* instead".
- File name is pre-filled with the suggestion and editable.
- *Sign in to this site*: none / user name and password / token. On `http` addresses a warning is shown that the details are sent unprotected.
- With **Keep this up to date**: display name, schedule (*Every hour* — absent when the admin minimum interval is above one hour, *Every day at*, *Every week on*, *When triggered*), optional signing secret for *When triggered*. Primary button reads **Create feed**, otherwise **Add**.
- If `canUpdateFiles` is false, a note says that the feed can create its file but later changes need permission to edit files in this folder.
- A hint advises against addresses that contain access tokens because folder members can see the address.

### Feeds tab

Per feed: name, source host, schedule, last run (time, result, size), next run, set up by, last changed by, paused state with reason, and for *When triggered* feeds the trigger URL with a copy button and **Regenerate trigger URL** (with confirmation). Actions: **Run now**, **Pause** / **Resume**, **Edit**, **Delete** (with confirmation).

In the edit form, saved sign-in fields and the signing secret show "Saved — leave empty to keep". When the address is changed to another site the sign-in section becomes mandatory with the options to enter new details or choose *None*.

Resume on a feed paused with `creator_access` reads **Resume and take over**.

## Notifications (app `files_feeds`)

| Subject | Recipient | Text |
|---|---|---|
| `link_ready` | The adding user | "{file} was added from {host}" (links to the file) |
| `link_failed` | The adding user | "{name} could not be added from {host}: {reason}" |
| `run_failed` | Feed creator; the pressing member for *Run now* | "The feed '{feed}' could not update {file}: {reason}" |
| `feed_paused` (`failures`) | Creator and folder owner | "The feed '{feed}' was paused after 5 failed runs: {reason}" |
| `feed_paused` (`creator_access`) | Current folder members | "The feed '{feed}' was paused because {user} no longer has access. Resume it to take it over." |
| `feed_paused` (`unsupported_location`) | Current folder members | "The feed '{feed}' was paused because feeds are not available where its folder is now." |
| `budget_reached` | The charged person, once per day | "Your daily limit for adding files from links ({limit}) is reached. Downloads continue tomorrow." |

`{reason}` is the translated text of a reason code (see [data-model.md](../data-model.md)), `{host}` the host name only.

## Activity (type `files_feeds`)

| Subject | Affected users | Text |
|---|---|---|
| `link_added` | Folder members | "{actor} added {file} from a link" |
| `feed_created` / `feed_updated` / `feed_deleted` | Folder members | "{actor} created / changed / deleted the feed '{feed}'" |
| `feed_paused` / `feed_resumed` | Folder members | "{actor} paused / resumed the feed '{feed}'"; automatic pauses: "The feed '{feed}' was paused" |
| `file_updated` | Everyone with access to the file | "{feed} updated {file} — feed set up by {creator}" |

One activity setting ("A file was added from a link or updated by a feed") and one filter ("Feeds").

## Audit log (`OCP\Log\Audit\CriticalActionPerformedEvent`)

| Operation | Parameters |
|---|---|
| `files_feeds.link.added` | user, folder id, address, file name |
| `files_feeds.feed.created` | user, feed id, folder id, name, address, schedule |
| `files_feeds.feed.updated` | user, feed id, changed fields (names only; credentials appear as "sign-in changed") |
| `files_feeds.feed.deleted` | user or cause (`file_deleted`, `file_moved`, `folder_deleted`), feed id |
| `files_feeds.feed.paused` | user or cause, feed id, reason |
| `files_feeds.feed.resumed` | user, feed id, new creator if changed |
| `files_feeds.feed.token_regenerated` | user, feed id |
| `files_feeds.run.finished` | feed id (or "link"), address, bytes, outcome, reason, started by (`schedule`, `first`, `manual` + user, `trigger` + network address) |
| `files_feeds.trigger.rejected` | feed id if known, network address, time of the call (minute), cause (`not_found`, `signature`, `rate`, `invalid`). Written by a background job, so the entry does not carry the request address with the token; identical rejections within a minute share one entry |
| `files_feeds.settings.updated` | admin, key, old value, new value |

## Redaction (applies to every row above)

- Addresses are shown without user info and fragment, and with every query value replaced: `https://host/path?token=…&v=…`.
- Never present: sign-in details, signing secrets, trigger tokens, response bodies of failed fetches.
