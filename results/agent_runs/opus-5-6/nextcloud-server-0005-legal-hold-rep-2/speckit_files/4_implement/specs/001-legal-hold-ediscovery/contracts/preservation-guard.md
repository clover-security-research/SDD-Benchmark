# Contract: Preservation Guard

The central promise of the feature: **no content of a held account is lost after the case shows the hold as active.** Implemented by `PreservationWrapper` (one per mount) and `PreservationGuard` (decision and copying).

## Protected area

A path is protected if it is in a home storage (`IHomeStorage`), reached directly or through a share, below:

- `files/`
- `files_trashbin/files/` and `files_trashbin/versions/`
- `files_versions/`

Not protected: `uploads/`, `cache/`, `thumbnails/`, encryption keys, and the server's own temporary upload files (`*.ocTransferId<number>.part`). A file merely named `*.part` is protected.

Mounts of received shares are not wrapped: they lead to the wrapped home storage of the owner.

## Operations

| Operation | Previous content preserved |
|---|---|
| `unlink`, `rmdir` | The file, or every file below the folder |
| `file_put_contents`, `writeStream`, `fopen` with a writing mode | The existing file |
| `rename`, `copy`, `copyFromStorage` onto an existing target | The target, including folders |
| `rename` within the protected area | Nothing, or a record without a copy if the target is in *Deleted files* and the source is not |
| `rename` from the protected to an unprotected area | The source and its versions, reason `moved_out` |
| `moveFromStorage` into this storage | An existing target, **and the source** if it is in a protected area of any home storage |
| `completeChunkedWrite` | The existing file |
| `touch`, `mkdir`, reading | Nothing |

- `completeChunkedWrite` reaches storages through `Wrapper::__call()` and must be declared explicitly.
- An operation may call others inside (a move may end in copy and delete). The content is preserved once: the guard remembers what the current outer operation has handled.
- If the target does not exist, the hold state is not queried.
- `reason` is `expired` / `version_expired` when the operation runs within an expiry announced by the events in [server-extension-points.md](server-extension-points.md).

## Sequence

```text
1  epoch := last epoch known to this process for the account, or 0
2  acquire shared lock legalhold/<uid>/<epoch>
3  in a transaction (primary database): read epoch and unreleased holds
4  if the epoch differs: release, use the new epoch, go to 2
5  if there are holds:
     a  write the blob (unless an unchanged one exists)
     b  in a transaction: insert the copy and one link per hold from step 3
6  perform the storage operation
7  release the lock; for a returned stream, when it is closed
```

A web request keeps lock and state after step 7 and reuses them for its next operations, for at most 5 s after step 2 unless an operation is still running. This saves most of the queries, as a deletion consists of several operations. The hold is not `active` before the lock is released, so guarantee 2 is not affected. The command line and background jobs do not keep them.

Placing a hold:

```text
1  in a transaction: lock the case row, insert the hold as "placing", epoch := e + 1, write the log entry
2  acquire the exclusive lock legalhold/<uid>/<e>, up to 10 s, else continue in a job; release it
3  in a transaction: "placing" → "active", write the log entry
4  send the notice, if notified
```

## Guarantees

1. An operation that begins after step 1 of placing preserves for that hold, except in a web request that still keeps the earlier state.
2. When a hold is `active`, no operation that did not see it is still running.
3. If step 2, 3 or 5 fails, step 6 does not happen.
4. If step 6 fails after step 5, a surplus copy remains. This is harmless and not undone.
5. An account without a hold costs one indexed query in a transaction, and one lock and unlock. Nothing is copied.

Content is stored completely or not at all: if fewer bytes are read than the file has, step 5 fails, also in the background job. For encrypted files, whose recorded size can be wrong, a second read has to end at the same place.

## Failure

The wrapper throws `OCP\Files\StorageNotAvailableException` with the generic message *"Storage is temporarily not available"*. WebDAV answers 503. The message, the log entry visible to the account and the response must not mention a hold.

Instance admins get a notification (at most one per hour and cause) and an entry in the server log.

## Required tests

- Every row of the operations table, for: local and object storage as primary storage; with and without server-side encryption; as owner, share recipient, public link and background job.
- Moves from a held home to another home, external storage and a received share, on local storage and within one bucket. These are the cases in which `unlink()` is never called.
- Trash app or versions app disabled; `X-NC-Skip-Trashbin`; file too large for *Deleted files*; `occ trashbin:cleanup`, `versions:cleanup`, `trashbin:expire`, `versions:expire`, `files:transfer-ownership`.
- Wrapper order: trash outside preservation outside encryption.
- Concurrency: an operation paused between steps 3 and 6 while a hold is placed. The hold must stay `placing` until it finishes.
- Failure of the database, the lock and the blob store: the original is still there.
