# Contract: Backup Permissions

**Feature**: [../spec.md](../spec.md) | **API**: [api.md](./api.md) | **Research**: [../research.md](../research.md) (R15)

This matrix is the contract that policies in `server/policies/` and their tests implement. It is enforced on the server for every caller (app, API key, OAuth) at the time of each operation (FR-053). Hiding controls in the app is never the enforcement.

## Terms

| Term | Meaning |
|---|---|
| **Admin** | Workspace admin. |
| **Manager of C** | Has the `backup` ability on collection C: same workspace, C active and not personal, and the person is an admin or holds the collection `admin` permission directly or through a group. |
| **Can set up backups** | Feature available, and: Admin; or a member (not viewer, not guest) who manages one or more collections while "Collection managers can set up backups" is on (FR-050). |
| **Manages all** | Manages every collection currently in the schedule. Never true for a whole-workspace schedule unless Admin. |
| **Manages some** | Manages one or more collections currently in the schedule. |
| **Adder** | The person who added a destination, while they can still set up backups (FR-012). |

Viewers and guests: every cell below is **no**, including when they hold a collection `admin` membership.

## Destinations

| Action | Admin | Adder | Can set up backups | Others |
|---|---|---|---|---|
| List and read (name, provider, bucket, prefix, endpoint, region) | yes | yes | yes | no |
| See full access key id | yes | yes | last four characters | no |
| See secret | no | no | no | no |
| Create | yes | n/a | yes | no |
| Create or edit with "use the server's own storage credentials" | yes, when the operator allows it | no | no | no |
| Edit, delete | yes | yes | no | no |
| Check connection on a saved destination, no overrides | yes | yes | yes | no |
| Check connection with overrides on a saved destination | yes | yes | no | no |
| Check connection on unsaved settings | yes | n/a | yes | no |
| Choose for own schedule | yes | yes | yes | no |

## Schedules scoped to selected collections

| Action | Admin | Manages all | Manages some | Can set up backups, manages none of them | Others |
|---|---|---|---|---|---|
| Read, see run history | yes | yes | yes | no | no |
| See names of its collections | all | all | only those they can read; a count of the rest | n/a | n/a |
| Rename, change frequency, day or time | yes | yes | yes | no | no |
| Pause, resume, run now | yes | yes | yes | no | no |
| Add a collection | any non-personal | ones they manage | ones they manage | no | no |
| Remove a collection they manage | yes | yes | yes | no | no |
| Remove a collection they do not manage | yes | n/a | no | no | no |
| Change destination, folder, retention count, Include attachments | yes | yes | no | no | no |
| Change scope to whole workspace | yes | no | no | no | no |
| Delete | yes | yes | no | no | no |

A schedule with zero collections is readable and editable by Admins and by its creator while they can set up backups, so it can be repaired or deleted.

## Whole-workspace schedules

| Action | Admin | Everyone else |
|---|---|---|
| Create, read, change, pause, resume, run, delete, see run history | yes | no |
| Restore one of its archives | yes | no |

## Collection views

| Action | Who |
|---|---|
| See "Last backed up" time on the Overview | Anyone who can read the collection, including viewers and guests with access. Time only. |
| See schedules that include the collection, with destination name and bucket | Managers of the collection (FR-024). Whole-workspace schedules are shown to admins only. |
| Remove the collection from any schedule | Managers of the collection. |

## Archives and restore

| Action | Admin | Other people who can set up backups, or who manage the target |
|---|---|---|
| Browse a destination | All archives under its prefix | Only archives with a run record whose collections they all currently manage and whose scope is not whole workspace |
| Restore from a destination | Any archive under the prefix that is not `tampered` | Only when the verified manifest, or the run record, shows they manage every collection in it |
| Restore an `external` archive from a destination | yes, with confirmation | no |
| Restore an uploaded archive | Own upload | Own upload |
| Restore as new collection | yes | Members who can create collections |
| Restore in place into collection T | yes | Managers of T |
| See a restore run | yes | The person who started it |

Additional rules for restore in place, applied per page (FR-044, FR-045):

- A page id that belongs to another workspace is never read, changed or moved.
- A page in another collection of this workspace is moved into the target only when the person could move it by hand (`move` on the page and `createDocument` on the target).
- An existing attachment is reused only when it is in this workspace, attached to a page currently in the target collection, and readable by the person.
- Nothing from the archive sets permissions, memberships, sharing or ownership (FR-046).

## System actions

Scheduled runs, retention, run cleanup and notifications act without a user. They check only that the feature is available and enabled, and that the schedule is not paused. They never read a personal collection.

## Required tests

Each numbered case is a server test that asserts both the refusal and that stored state is unchanged.

1. A manager of one collection cannot change the destination, folder or retention of a shared schedule, remove another manager's collection, or delete the schedule (Story 5).
2. A person who can only view a collection cannot add it to a schedule.
3. A non-admin cannot create, read, run or restore from a whole-workspace schedule, and cannot change a schedule's scope.
4. Removing or deleting the last collection never produces a whole-workspace archive.
5. A manager browsing a shared destination sees no archive containing a collection they do not manage, and cannot restore one by naming its key.
6. A hand-made archive naming page ids from another workspace, and from a collection the person cannot move pages out of, leaves those pages unchanged and unreadable, and the summary reveals nothing about them.
7. A hand-made archive naming an existing attachment id the person cannot access results in no access to that attachment.
8. With "Collection managers can set up backups" off, managers are refused on every endpoint while schedules keep running.
9. Viewers and guests with a collection `admin` membership are refused on every endpoint.
10. No endpoint, event, notification or log line contains a secret access key; a non-editor sees only four characters of the access key id.
11. An editor cannot repoint a saved secret at a different endpoint, bucket, addressing style or key id without re-entering it, through update or through check.
12. API key and OAuth callers get the same results as session callers for cases 1 – 11.
