# Contract: Changes Outside the App

Kept to what the app cannot do from outside. Each is useful on its own and can be reviewed as a separate pull request.

## New public event: `OCP\App\Events\BeforeAppDisableEvent` (since 36.0.0)

```php
public function __construct(string $appId, bool $automatic = false);
public function getAppId(): string;
public function isAutomatic(): bool;
```

- Dispatched by `AppManager::disableApp()` after the "always enabled" check and before any change.
- A listener may throw `OCP\Exceptions\AbortedEventException` with a message for the administrator. The app then stays enabled.
- If `isAutomatic()`, the exception is logged and the app is disabled anyway, because an upgrade must be able to continue.
- `occ app:disable` already shows exception messages. `apps/appstore` `ApiController::disableApp()` and `apps/provisioning_api` `AppsController::disable()` pass on the message of this exception type only.

## New events in `files_trashbin` and `files_versions`

`OCA\Files_Trashbin\Events\BeforeTrashExpirationEvent` and `OCA\Files_Versions\Events\BeforeVersionsExpirationEvent`:

```php
public function __construct(IUser $user);
public function getUser(): IUser;
public function skip(): void;
public function isSkipped(): bool;
```

| Dispatched at the start of | If skipped |
|---|---|
| `Trashbin::expire()`, `Trashbin::deleteExpiredFiles()` | Nothing is deleted, by age or for space |
| `Storage::expire()`, `Storage::expireOlderThanMaxForUser()` | Nothing is deleted |

`expire()` calls `deleteExpiredFiles()`; the event is dispatched once per run. Matching "finished" events let listeners know when the expiry ends, also after an error.

## Account deletion

`User::delete()` lets an `AbortedEventException` from `BeforeUserDeletedEvent` pass, as today; this becomes documented and tested behaviour. `UsersController::deleteUser()` answers with its message, `occ user:delete` prints it and returns 1.

## Encryption wrapper priority

`OC\Encryption\Manager::setupStorage()`: 2 → 3. No other wrapper in this repository uses 2 or 3.

## Existing search sources

The four corrections listed in [research.md, R11](../research.md#r11-search). Interfaces stay unchanged; `SearchTruncatedException` and `AccountUnavailableException` are already declared by `IAccountScopedSearchProvider`.

## Used, not changed

`IAccountScopedSearchProviderRegistry` (experimental in 36), `IDelegatedSettings`, `CriticalActionPerformedEvent`, `IUserManager`, `IGroupManager`, `INotificationManager`, `IMailer`, `IAppDataFactory`, `ICrypto`, `IPreview::getProviders()`, `IVersionManager`.
