# Contract: User Interface

Only what users see and must be able to do. All controls have labels, work with the keyboard and announce results with live regions. Strings use `t()` and US English.

## Settings → Backups

In the **Workspace** group, after Export. Visible to admins when backups are available, even if disabled, and to managers when they can set up backups.

| Tab | Contents |
| --- | -------- |
| Schedules | List with collections, destination, next run, last result and "Needs review". Menu: Run now, Edit, Pause or Resume, History, Delete |
| Destinations | List with provider, bucket, who added it, last check. Menu: Edit, Check connection, Restore from backup, Delete |
| Settings (admins) | **Enable scheduled backups**, **Collection managers can set up backups** |

When disabled, only the Settings tab shows. The page header has **Restore from backup**.

### Destination form

- Choosing a provider fills in the endpoint and path style. A later change of provider does not overwrite an endpoint the user edited.
- **Check connection** is available before saving. The four steps show running, tick, failed or not run, with the error as text.
- On edit, the secret field is empty with the placeholder "Saved. Leave empty to keep it". Changing the endpoint or access key id makes it required and says why.
- Leaving both keys empty shows "Uses this server's AWS identity" only where that is allowed.
- `http` shows a persistent warning that content is not encrypted in transit.
- A note says that anyone with access to the bucket can read the archives.

### Schedule form

- Scope has two options with nothing selected at first: **Selected collections** and **Whole workspace** (admins).
- The picker offers only collections the user manages. Hidden collections show as "and 2 collections you can't see".
- Time zone defaults to the user's own. The next run is previewed in that zone.
- Destination and folder are read-only, with an explanation, when the user may not change them.
- "Hourly" is disabled with an explanation when the plan excludes it.

### History

Start time, duration, result, size, archive path, who started it, collections left out and missing attachments. Restores of the current user, or of everyone for admins, are listed in a separate section.

## Restore dialog

Opened from Settings, a destination, a collection's menu for its managers, or **Restore from backup** beside New collection in the sidebar for anyone who can create collections. The last two also work when the managers setting is off. People who cannot set up backups are offered only **Upload a file**.

1. **Choose an archive**: a destination, with the archive list filtered by schedule, or upload a file.
2. **Choose what and where**: collection, then **Restore as new collection** or **Restore in place** and its target.
3. **Review**: waits for the preparation. Shows schedule, time and collections from the manifest. For in place: pages updated, brought back, created, moved and skipped. Warnings: public links, "Created outside Scheduled Backups" with a required checkbox.
4. **Progress**: pages and attachments done. The dialog can be closed; the restore continues.
5. **Summary**: counts, skipped items with reasons, new addresses, missing attachments, and a link to the collection.

## Collection overview

"Last backed up 3 hours ago" for anyone who can open the collection. Nothing else about backups. Updates live. Not rendered on public shares or when there has been no backup.

## Notifications

| Type | In the app | Email |
| ---- | ---------- | ----- |
| Backup failed | "Legal nightly failed three times in a row" | Schedule, last error, link to history |
| Backup needs review | "Legal nightly needs review" | Who lost access, schedule and destination names, link |

Both have a switch in Settings → Notifications and link to the schedule. Error text follows FR-019.
