# Contract: Internal hooks and extension points

## Retention-hold check (new, in core apps)

A narrow public-in-app interface `OCP\Files\Retention\IRetentionHold` is **not** added. Instead `files_trashbin` and `files_versions` dispatch a typed event before any destructive step:

- `OCA\Files_Trashbin\Events\BeforeTrashExpiryEvent` and `OCA\Files_Versions\Events\BeforeVersionExpiryEvent` carry `uid` and have `preventExpiry()`.
- The same two events (`BeforeTrashItemDeleteEvent`, covering single-item delete and empty-trash) carry `preventDeletion()`.
- When prevented, the core code returns early and logs at debug level. `legal_hold` listens and prevents when `HoldRegistry::isHeld(uid)`.
- If `legal_hold` is disabled, no listener exists and behaviour is unchanged.

## Storage wrapper

`legal_hold` registers its wrapper with `Filesystem::addStorageWrapper('legal_hold', …, priority)` for home storages of held users only, which is decided at wrapper-construction time **and** re-checked on each destructive call (the user may be added while a session is open).

## Events emitted by the app

Typed events (consumed by `admin_audit` and tests): `CaseOpened`, `CaseClosed`, `CaseDeleted`, `CaseHandedOver`, `CustodianAdded`, `CustodianReleased`, `HoldPlaced`, `HoldReleased`, `ExportCreated`, `DeliveryAttempted`. `apps/admin_audit` registers listeners that write the FR-033 subset through `IAuditLogger`.

## Background jobs

`RunSearch`, `BuildExport`, `Deliver` (queued, with backoff up to 24 h), `ProtectExisting` (copy trash and versions on hold start), `SendReminders` (hourly), `PurgeReleased` and `PurgeExports` (nightly).
