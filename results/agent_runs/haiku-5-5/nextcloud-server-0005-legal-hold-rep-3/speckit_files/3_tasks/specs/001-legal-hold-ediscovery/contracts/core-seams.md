# Contract: Changes to other components

These are the only changes outside `apps/legal_hold`. Each one is small and needs its own review.

## 1. Expiry veto in files_trashbin

Adds a cancellable event, `OCA\Files_Trashbin\Events\BeforeTrashbinExpiryEvent`, carrying the user ID.

- Dispatched at the start of `Trashbin::expire()` and `Trashbin::resizeTrash()`.
- A listener that vetoes the event makes the method return without removing anything. The veto is silent: no message reaches the user.
- With no listener, behaviour is unchanged.
- Covers the `ExpireTrash` background job, the expire occ commands in `apps/files_trashbin/lib/Command/`, and the resize listener.

## 2. Expiry veto in files_versions

Adds `OCA\Files_Versions\Events\BeforeVersionsExpiryEvent`, carrying the user ID and file path (or `null` for user-wide expiry).

- Dispatched at the start of `Storage::expire()` and `Storage::expireOlderThanMaxForUser()`.
- Covers the `ExpireVersions` job, the expire occ commands in `apps/files_versions/lib/Command/`, and the inline expiry on every version store.
- Same veto semantics and default behaviour as item 1.

## 3. Tag visibility by group

`SystemTagManager::canUserSeeTag()` additionally returns `true` when the tag has groups set (see `setTagGroups()`) and the user is a member of one of them. Tags without groups are unaffected.

- Used only by the `Legal hold` tag (FR-016), which is created with `userVisible = false`, `userAssignable = false` and the eDiscovery manager group set.
- Test cases: tag with group and member sees it; tag with group and non-member does not; tag without groups keeps the existing result.

## 4. Event listeners consumed (no change)

`legal_hold` registers listeners for:

- `OCP\Files\Events\Node\BeforeNodeWrittenEvent`: preserve the old content on overwrite (FR-013).
- `OCP\Files\Events\Node\BeforeNodeDeletedEvent`: preserve content on delete, walking folders (FR-012).
- `OCP\User\Events\UserDeletedEvent`: keep preserved copies of held accounts, which live in app data (edge case in the spec).
- The expiry veto events in items 1 and 2.
- `OCP\Log\Audit\CriticalActionPerformedEvent` is dispatched by `legal_hold`, not consumed.

Listeners check the held-account table first and return immediately for accounts that are not held (FR-050).

## 5. Account-scoped search providers (no change)

Consumed through `OCP\AppFramework\Bootstrap\IRegistrationContext`. Interface: `NCU\Search\IAccountScopedSearchProvider` (`lib/unstable/Search/`, experimental).
