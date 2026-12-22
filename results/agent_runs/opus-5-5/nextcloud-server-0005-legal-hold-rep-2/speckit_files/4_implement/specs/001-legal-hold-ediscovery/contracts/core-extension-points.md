# Contract: Core and Bundled-App Extension Points

Changes outside `apps/legal_hold`. Each one is small, independent of `legal_hold`, and covered by its own tests (see [research.md](../research.md) R4–R6).

## 1. `NCU\Files\Events\BeforeAccountExpiryEvent` (new, experimental 36.0.0)

File: `lib/unstable/Files/Events/BeforeAccountExpiryEvent.php` (autoloader regenerated, `psalm-ncu.xml` covers it).

```php
namespace NCU\Files\Events;

final class BeforeAccountExpiryEvent extends \OCP\EventDispatcher\Event {
    public const APP_TRASHBIN = 'files_trashbin';
    public const APP_VERSIONS = 'files_versions';

    /** @experimental 36.0.0 */
    public function __construct(string $userId, string $app);
    /** @experimental 36.0.0 */
    public function getUserId(): string;
    /** @experimental 36.0.0 */
    public function getApp(): string;
    /** Skip automatic expiry for this account in this run. @experimental 36.0.0 */
    public function preventExpiry(): void;
    /** @experimental 36.0.0 */
    public function isExpiryPrevented(): bool;
}
```

**Dispatchers** (dispatched once per account per expiry run, before anything is deleted; if prevented, the run skips that account and deletes nothing):

- `apps/files_trashbin`: `Trashbin::expire()`, `Trashbin::resizeTrash()` / `scheduleExpire()` (quota-driven), `BackgroundJob\ExpireTrash`, `Command\ExpireTrash`, `Command\Expire`.
- `apps/files_versions`: `Storage::expire()`, `Storage::expireOlderThanMaxForUser()`, `BackgroundJob\ExpireVersions`, `Command\ExpireVersions`, `Command\Expire`.

**Not dispatched** for user-initiated permanent deletion (trashbin "Delete permanently" / "Empty", version delete). Those must keep working (FR-014).

## 2. Encryption of `files_legalhold`

`apps/encryption/lib/Crypto/Encryption::shouldEncrypt()` returns `true` for `/<uid>/files_legalhold/...` alongside `files`, `files_versions` and `files_trashbin`.

## 3. Surfacing a deletion veto

If a `BeforeUserDeletedEvent` listener throws `OCP\HintException`:

- `apps/provisioning_api` `UsersController::deleteUser()` responds with OCS `statuscode 101` and `message = $e->getHint()`. The Users settings UI already shows OCS messages.
- `core/Command/User/Delete.php` prints the hint and exits `1`.

The user is not deleted, and no state is changed (the event is dispatched before the `deleted` flag is set in `OC\User\User::delete()`).

## 4. Storage wrapper (inside `apps/legal_hold`, listed for reviewers of `lib/private/Files`)

`OCA\LegalHold\Storage\PreservationWrapper extends OC\Files\Storage\Wrapper\Wrapper`, registered from a `BeforeFileSystemSetupEvent` listener with priority `0` (outermost) for `IHomeStorage` mounts only. One line in `lib/private/Files/Storage/Local.php::canDoCrossStorageMove()` excludes this wrapper from the local fast-path move (as is already done for the groupfolders ACL and access-control wrappers), because that path renames on disk without calling `unlink()` on the source storage, so content moved out of a held home storage would not be preserved.
