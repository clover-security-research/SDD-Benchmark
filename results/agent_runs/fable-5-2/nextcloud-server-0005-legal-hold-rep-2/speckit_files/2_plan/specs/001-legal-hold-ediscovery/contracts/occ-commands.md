# Contract: `occ` commands and events

## Commands (server command line = instance admin)

All list commands support `--output=plain|json|json_pretty`.

| Command | Output |
|---|---|
| `legal_hold:cases [--status=open\|closed]` | ID, name, matter number, owner, status, created, closed, number of custodians |
| `legal_hold:custodians <caseId>` | user ID, display name, hold type, hold start, hold end, notice state, acknowledged |
| `legal_hold:held-accounts` | user ID, number of active holds, earliest hold start, preserved copies, preserved bytes |
| `legal_hold:metrics` | only the aggregate figures of FR-056: open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians, deliveries per destination type |
| `legal_hold:disable [--confirm]` | lists held accounts, states that preservation stops and that preserved copies are kept, asks for confirmation (or takes `--confirm`), then disables the app |

Exit codes: `0` success, `1` failure, `2` invalid input (unknown case).

No command creates, changes or deletes cases, custodians or preserved copies.

## Events added to other bundled apps

Both follow the shape of the existing `MoveToTrashEvent` / `CreateVersionEvent`.

### `OCA\Files_Trashbin\Events\BeforeTrashExpiredEvent`

Dispatched at the start of automatic trash expiry for one user (background job, `trashbin:expire`, quota-driven expiry).

| Method | Meaning |
|---|---|
| `getUser(): IUser` | whose trash is about to be expired |
| `skipExpiry(): void` | nothing is expired for this user in this run |
| `shouldExpire(): bool` | false once any listener called `skipExpiry()` |

Not dispatched for a user emptying their own trash or deleting single items from it.

### `OCA\Files_Versions\Events\BeforeVersionsExpiredEvent`

Same methods; dispatched at the start of automatic version expiry for one user (background job, `versions:expire`, quota-driven expiry).

## Admin audit log operations

Sent as `CriticalActionPerformedEvent` with these operation names (recorded when `admin_audit` is enabled):

`legal_hold.case.opened`, `legal_hold.case.closed`, `legal_hold.case.deleted`, `legal_hold.case.handed_over`, `legal_hold.member.added`, `legal_hold.member.removed`, `legal_hold.custodian.added`, `legal_hold.custodian.removed`, `legal_hold.hold.placed`, `legal_hold.hold.released`, `legal_hold.export.created`, `legal_hold.destination.added`, `legal_hold.destination.changed`, `legal_hold.delivery.started`, `legal_hold.delivery.finished`, `legal_hold.account.deletion_refused`, `legal_hold.onprem_host.added`, `legal_hold.onprem_host.removed`, `legal_hold.preservation.stopped`.

`hold.placed` / `hold.released` are per account (first hold begins / last hold ends); `custodian.added` / `custodian.removed` are per case. Parameters never include credentials.
