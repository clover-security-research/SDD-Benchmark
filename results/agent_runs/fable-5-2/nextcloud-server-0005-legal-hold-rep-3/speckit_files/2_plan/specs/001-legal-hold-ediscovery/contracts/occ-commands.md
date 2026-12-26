# Contract: Command line and server-side extension points

**Feature**: `001-legal-hold-ediscovery`

## `occ` commands (FR-074)

All commands extend `OC\Core\Command\Base` and so accept `--output=plain|json|json_pretty`. They are read-only and are available only while the app is enabled. Running `occ` already implies full server access, so no further authorisation applies.

| Command | Output |
|---|---|
| `occ legal-hold:cases [--status=open\|closed]` | ID, name, matter number, owner, status, created, closed, number of active custodians |
| `occ legal-hold:custodians <case-id>` | User ID, display name, hold type, added, released, notice sent, acknowledged. Exit code 1 and an error on standard error when the case does not exist. |
| `occ legal-hold:held` | User ID, number of open cases holding the account, preserved-data size in bytes |

Exit code 0 on success. JSON output is a list of objects with the column names in camelCase.

## Events added to other bundled apps

Both events are dispatched once per user and expiry run. A listener calls `skip()` to leave age- and interval-based expiry out for that user in this run. Expiry needed to free space is not affected.

| Event | Dispatched from | Methods |
|---|---|---|
| `OCA\Files_Trashbin\Events\BeforeTrashExpiredEvent` | `Trashbin::expire()` before `deleteExpiredFiles()` | `getUser(): IUser`, `skip(): void`, `isSkipped(): bool` |
| `OCA\Files_Versions\Events\BeforeVersionsExpiredEvent` | `Storage::expireOlderThanMaxForUser()` and the interval-based part of `Storage::expire()` | `getUser(): IUser`, `skip(): void`, `isSkipped(): bool` |

## Service for other apps on the same server (FR-027)

`OCA\LegalHold\Service\PreservationInfo`, resolvable from the container while the app is enabled:

| Method | Meaning |
|---|---|
| `isHeld(string $userId): bool` | The account is a custodian of at least one open case. |
| `hasPreservedCopies(int $fileId): bool` | Preserved copies exist for this file. |

The service is for server-side callers such as the data-retention app. It is not exposed through any HTTP or DAV interface.

## Background jobs

| Job | Kind | Purpose |
|---|---|---|
| `RunSearchJob` | queued, re-queues itself | builds a result set |
| `BuildExportJob` | queued | builds an archive |
| `DeliverExportJob` | queued, re-scheduled on failure | delivers an archive; gives up 24 hours after the first attempt |
| `IndexPreservedJob` | queued | per-file rows and SHA-256 for preserved copies |
| `SendRemindersJob` | daily | reminders and retries of failed notice emails |
| `ExpireExportsJob` | daily | removes expired exports |
| `PurgePreservedJob` | nightly | removes preserved copies of accounts that are no longer held |
