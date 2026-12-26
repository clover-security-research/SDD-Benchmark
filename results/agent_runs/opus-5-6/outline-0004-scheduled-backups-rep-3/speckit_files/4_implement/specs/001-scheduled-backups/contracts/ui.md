# UI Contract

All text uses `t()`. Buttons, dialogs, tables and inputs reuse existing components. Actions are shown from `policies`, which the server also enforces.

## Settings → Backups (`/settings/backups`)

Shown to people with the `createBackup` ability, and to admins while backups are off so they can turn them on. People who only have the `restoreBackup` ability see the page with just the Restore from backup and History buttons, as they can restore an uploaded archive. On cloud without the plan, the existing locked upsell scene is used.

1. **Settings** (admins): Enable scheduled backups, Collection managers can set up backups, Backup time zone.
2. **Schedules**: name, collections with "and N others" for hidden ones, destination, timing with time zone, last result, next run. Menu: Edit, Run now, Pause or Resume, History, Delete. A held schedule shows a notice with Confirm destination, or who can confirm.
3. **Destinations**: name, provider, bucket, added by, last check. Menu: Edit, Check connection, Delete.
4. **Restore from backup** button.

## Destination form

- Provider pre-fills endpoint and path style; both stay editable.
- The secret field is never filled. When one is saved the placeholder is "Saved on {{ date }}. Leave empty to keep." After a change of endpoint, bucket or access key id it is required.
- Warnings: `http` traffic is not encrypted; anyone who can read the bucket can read the backups; changing the prefix or bucket leaves older archives in place, and they will no longer be removed automatically.
- Check connection lists the four steps with a spinner, tick or error each, announced in an `aria-live` region.

## Schedule form

- Scope is a radio group: Selected collections, Whole workspace (admins only). Nothing is preselected for the collection list.
- The collection picker offers only collections the person manages. For a person who manages only some, destination and prefix are disabled with an explanation.
- Frequency, time and day, with the time zone beside the time and the next run shown below.

## History dialog

Start time, duration, path, size, started by, outcome. Failed rows show the reason, completed rows show warnings and omitted collections.

Run now while a run is active shows the toast "A backup is already running".

Delete confirmation: "Archives already in your storage will not be deleted."

## Restore dialog

1. **Source**: destination and archive list, newest first, or Upload an archive.
2. **Collection**: if there are several; for uploads and unrecorded archives, after inspection.
3. **Verification**: "Verified", or "Created outside Scheduled Backups" with a warning that its contents cannot be verified and a required checkbox.
4. **Mode**: Restore as a new collection, or Restore in place with a target picker. In place explains that archived pages are overwritten with a revision kept, and newer pages stay.
5. **Progress and result**: pages and attachments done; then the summary and a link. The dialog can be closed; the run stays in history.

An altered archive shows "This archive was changed after it was created" with no way to continue.

## Collection overview

`CollectionMeta` shows "Last backed up 3 hours ago", using the `Time` component, when `lastBackedUpAt` is set and the tab is Overview. Nothing is shown on public shares.

## Notification settings

Under Workspace: "Backup problems", covering both new event types.
