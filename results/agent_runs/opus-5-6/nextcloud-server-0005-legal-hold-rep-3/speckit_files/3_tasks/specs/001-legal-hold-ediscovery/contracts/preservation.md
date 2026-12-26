# Contract: Preservation

Behaviour of `PreservationStorage` and `HoldGuard`. The tests for User Stories 1 and 3 are written against this document.

## Guarantee

If an account was reported as on hold before an operation started, the operation destroys content in the account's home only after a preserved copy has been recorded and, except for a move into *Deleted files*, stored.

## Operations

"Home" means the home storage of a held account, limited to `files/`, `files_versions/`, `files_trashbin/files/` and `files_trashbin/versions/`, without `.part` files.

| Storage call | Preserved first | Mode |
|---|---|---|
| `unlink(path)` | The file | Stored |
| `rmdir(path)` | Every file below it | Stored, file by file |
| `rename(a, b)` within home | Existing content of `b` | Stored |
| … from `files/` to `files_trashbin/files/` | Also `a` | Pending |
| … between other folders of the home | Nothing else; the content still exists | – |
| `copy(a, b)`, `copyFromStorage(…, b)` | Existing content of `b` | Stored |
| `moveFromStorage(source, a, b)`, target is home | Existing content of `b` | Stored |
| `moveFromStorage(source, a, b)`, source is home, target is not the same home | `a`, including all files below it | Stored |
| `fopen(path, mode)` other than `r`, `rb` | Existing content | Stored |
| `file_put_contents`, `writeStream`, `completeChunkedWrite` | Existing content | Stored |
| `touch`, `mkdir`, reading | Nothing | – |

Content already stored for the same file, account and set of holds is recognised by ETag, size and modification time and is not copied again.

## Failure

- Any error while checking the hold, reading, storing or recording: the call returns `false` (or throws `GenericFileException` where the interface returns a size), and the inner storage is not called.
- For `rmdir` and folder moves, all files are preserved before the first is removed.
- Reasons are logged with level `error` for server admins. Nothing about a hold reaches the response.

## Not affected

- Accounts not on hold: one indexed query for each destructive call, no other work.
- Root storage, app data, external storage and group folders, except as targets of a move out of a home.

## Changes in other components

| Component | Change |
|---|---|
| `files_trashbin` | Wrapper priority 1 becomes 0 in `Storage::setupStorage()` and `EventListener` |
| `files_versions` | A failed `unlink` keeps the cache entry and version entity; new `BeforeVersionRestoredEvent`; a failed restore is reported |
| Core (`AppManager`) | New `OCP\App\Events\BeforeAppDisabledEvent`, `@since 36.0.0` |
| `provisioning_api` | `HintException` from account deletion is returned as an ordinary OCS error |
| `files`, `dav` | Search providers report unreadable or missing data instead of leaving it out |

These changes are useful without this feature and go into separate pull requests.

## Cleanup

Once per day, for each batch:

1. Delete links to released custodian rows. Log per case: "n copies no longer kept for this case".
2. In one transaction, delete copies without links. The condition is checked by the same statement.
3. For content without copies: lock the row, check again, set `deleting`, clear the key, delete the file, delete the row.

Storing a copy that reuses content locks the same row, so content cannot disappear between the check and the new copy.
