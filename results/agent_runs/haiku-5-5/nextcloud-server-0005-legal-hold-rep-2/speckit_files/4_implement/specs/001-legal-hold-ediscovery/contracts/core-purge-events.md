# Contract: Core purge-veto events

**Feature**: 001-legal-hold-ediscovery | **Requirements**: FR-014, US1 s4 | **Research**: [R-2](../research.md)

The feature needs two events that do not exist yet, one in `files_trashbin` and one in `files_versions`. They let an app stop trash and version data being removed. Both are dispatched through the server event dispatcher, like the existing `BeforeNodeDeletedEvent`.

## `OCA\Files_Trashbin\Events\BeforeTrashPurgeEvent`

Dispatched before any item is removed from *Deleted files*. This covers the scheduled expiry (`ExpireTrash` → `Trashbin::expire`), *Empty Deleted files*, and deleting a single item from the trash.

```php
class BeforeTrashPurgeEvent extends Event {
    public function __construct(
        private readonly string $ownerUid,
        private readonly string $trashItemName,   // name in the trash store
        private readonly int $trashTimestamp,
        private readonly string $reason,          // 'expire' | 'empty' | 'delete'
    )

    public function getOwnerUid(): string;
    public function getTrashItemName(): string;
    public function getTrashTimestamp(): int;
    public function getReason(): string;

    /** Stop this item from being removed. Any listener may call it. */
    public function veto(): void;
    public function isVetoed(): bool;
}
```

Behaviour:
- If `isVetoed()` is true after dispatch, the item is left in the trash and the purge is skipped for it. The expiry job continues with the next item.
- A veto does not raise an error. The operation reports the item as skipped, not as failed.
- With no listener, behaviour is unchanged.

## `OCA\Files_Versions\Events\BeforeVersionPurgeEvent`

Dispatched before a version is removed by expiry or by a user action.

```php
class BeforeVersionPurgeEvent extends Event {
    public function __construct(
        private readonly string $ownerUid,
        private readonly int $fileId,
        private readonly int $versionTimestamp,
        private readonly string $reason,          // 'expire' | 'user'
    )

    public function getOwnerUid(): string;
    public function getFileId(): int;
    public function getVersionTimestamp(): int;
    public function getReason(): string;

    public function veto(): void;
    public function isVetoed(): bool;
}
```

Behaviour matches the trash event. The veto skips that version only.

## How `legal_hold` uses them

| Event | Listener action |
|-------|-----------------|
| `BeforeTrashPurgeEvent` | If the owner is held, call `veto()`. Hold check is by owner UID, against `legal_hold_custodians` |
| `BeforeVersionPurgeEvent` | If the owner is held, call `veto()` |
| `BeforeNodeWrittenEvent` (public OCP) | If the owner is held and the file exists, store its current content as a preserved copy (reason `overwritten`) |
| `BeforeNodeDeletedEvent` (public OCP) | If the owner is held, store the content as a preserved copy (reason `deleted`) |

## Compatibility

- Both events are new, so existing listeners are unaffected.
- The veto is opt-in per listener. Other apps can add their own vetoes.
- The event classes are not marked `@since` and not `#[Consumable]` in this release. Making them public API is a separate decision for the core maintainers.
