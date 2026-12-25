# UI Contract

Uses existing components (`Scene`, `Tabs`, `SettingRow`, `PaginatedList`, `InputSelect`, `Switch`, `ConfirmationDialog`, `sonner` toasts). All text goes through `t()` or `Trans`. Forms are usable by keyboard; step results, progress and errors are announced through live regions.

## Settings → Backups

Listed in the Workspace group after Export, only if `backupSettings.info` grants `read`. Shown on plans that lack the feature as an upsell for admins, using the existing `entitlement` mechanism on cloud only.

| Tab | Content |
|---|---|
| Schedules | List: name, scope, frequency, next run, last result. Actions: New schedule, Run now, Pause or Resume, Edit, Delete. Opening one shows its run history. |
| Destinations | List: name, provider, bucket, added by, last check, "Held for review" badge. Admins get Confirm on held ones. |
| Archives | Destination picker, then archives newest first with Restore. Notice when `truncated`. |
| Restores | Recent restores with progress and summary. |
| Options | Admins only: backups on or off, Collection managers can set up backups, time zone. |

**Destination form**: Choosing a provider fills endpoint and path style; both stay editable. `http` shows the unencrypted warning. The secret field shows "Set, last changed …" and becomes required once endpoint or access key id changes. Keyless help appears only if `instanceCredentialsAvailable`. Check connection shows four steps with a tick, a cross with status, code and message, or "Not run".

**Schedule form**: Scope is an explicit choice; Whole workspace appears only for admins. The collection picker lists only managed collections, then "and 2 more you do not manage" when relevant. Destination and folder are disabled, with an explanation, for people who fail FR-021. Hourly is disabled with a plan note when unavailable. Times show the workspace time zone.

**Run now** while a run is active: toast "A backup is already running for this schedule."

## Restore dialog

Opened from Archives or from the collection menu's Restore from backup, with the collection preselected.

1. **Choose**: a destination archive or an uploaded zip. People who cannot set up backups see only upload.
2. **Review**: archive time and origin, collection to restore if there are several, mode, target. Unverified archives are labelled "Created outside Scheduled Backups" or "From another workspace".
3. **Confirm**: checkboxes for each confirmation that [api.md](./api.md) requires.
4. **Progress**: pages and attachments restored so far. The dialog can be closed; the restore continues and stays in the Restores tab for those who can see it, or in the reopened dialog.
5. **Summary**: counts from the data model, and a link to the collection.

## Collection Overview

"Last backed up 3 hours ago" with an exact time in the tooltip, when `lastBackedUpAt` is set. "Not backed up yet" when covered but no backup has finished. Nothing when not covered or in a public share. Updates from the websocket message.

## Notifications

| Event | In-app text | Link |
|---|---|---|
| Three failures | "Backup “{{ name }}” failed three times in a row" | The schedule |
| Destination held | "Backups to “{{ name }}” are on hold and need review" | The destination |

Both can be turned off in notification settings.
