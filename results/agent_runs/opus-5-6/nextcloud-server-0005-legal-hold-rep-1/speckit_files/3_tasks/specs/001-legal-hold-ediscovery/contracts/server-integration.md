# Contract: Changes to the Server and Bundled Apps

Without `legal_hold`, none of these changes behaviour except where the search providers report failures they used to hide.

## New events

| Event | Dispatched | Effect of a listener |
|---|---|---|
| `OCP\App\Events\BeforeAppDisableEvent` | `AppManager::disableApp()`, before anything changes | Exception stops it |
| `OCA\Files_Versions\Events\BeforeVersionRestoredEvent` | `VersionManager::rollback()`, before the backend | Exception stops it |
| `OCA\Files_Versions\Events\BeforeVersionsExpirationEvent` | `Storage::expire()`, `Storage::expireOlderThanMaxForUser()` | `pauseAgeBasedExpiration()` |
| `OCA\Files_Trashbin\Events\BeforeTrashExpirationEvent` | `Trashbin::expire()` | `pauseAgeBasedExpiration()` |
| `OCA\Files\Event\BeforeRawObjectModifiedEvent` | `occ files:object:put`, `files:object:delete`, if the object belongs to a file | Exception stops it |

Pausing affects age limits and version thinning, not deletion to free space.

## Search interface (`NCU\Search`, experimental since 36)

- New `Exceptions\SearchIncompleteException` with a list of reasons. `search()` may throw it **after** yielding every readable result.
- `get()` and `readContent()` return `null` only for items that do not exist or are not visible; read errors are thrown.
- `readContent()` of `files` returns a read-only object and emits no node events.
- `calendar` derives its time range also from `event_end >=` together with `event_start <=`.
- `occ search:query` prints the results and then the reasons, with exit code 1.

## Other

- `occ user:delete` refuses while `legal_hold` is enabled but not loaded (maintenance or upgrade mode).

## Listeners in `legal_hold`

| Event | Behaviour |
|---|---|
| `BeforeFileSystemSetupEvent` | Register `PreservationWrapper`, priority 0 |
| `BeforeUserDeletedEvent` (high priority) | Stop for held accounts |
| `BeforeAppDisableEvent` | Stop while any hold is `pending` or `active` |
| The other events above | Preserve, pause or stop as described |

## Errors a custodian can see

If preservation fails, the operation ends with `GenericFileException` and the translated text "The operation could not be completed. Please try again later." Instance admins get a notification, at most one per account and hour, plus a log entry; the custodian is left out even if they are an admin.

## Command line

| Command | Output (`--output=plain\|json\|json_pretty`) |
|---|---|
| `occ legal_hold:cases [--status=]` | ID, name, matter number, owner, status, number of custodians |
| `occ legal_hold:custodians <caseId>` | Account, type, state, start, acknowledgement |
| `occ legal_hold:accounts` | Held accounts, number of holds, size of preserved copies |

Reading only. Unknown case: exit code 1.
