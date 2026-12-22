# Contract: Core changes

Generic hooks added to server core and the shipped apps. None of them mentions service accounts by name. Each one needs its own unit tests in `tests/lib`, `tests/Core` or the app's tests.

## C-1 `OCP\User\Backend\INonInteractiveBackend` (new public interface, `@since 36.0.0`)

```php
interface INonInteractiveBackend {
    /** Optional short description shown in sharing search; null if none. */
    public function getDescription(string $uid): ?string;
}
```

Semantics: a user whose backend implements this interface can authenticate **only** with app tokens over Basic/Bearer auth on OCS, WebDAV and API routes. They must never get a browser session.

Helper: `OC\User\User::isInteractive(): bool`, and the same on `OCP\IUser` as `@since 36.0.0`, which defaults to `true` for other backends.

## C-2 Refusal points (all return the response used for invalid credentials)

| Path | File | Behaviour for non-interactive user |
|---|---|---|
| Login form (password or token as password) | `lib/private/Authentication/Login/Chain.php` + new `NonInteractiveUserCheckCommand` after `UidLoginCommand` | `LoginResult::failure(LOGIN_MSG_INVALIDPASSWORD)`. No session token is created. A failed login is recorded as usual (throttler). |
| `Session::login()` token branch | `lib/private/User/Session.php` | Returns false. |
| `Session::createSessionToken()`, remember-me | same | Returns false, no cookie. |
| Login Flow v1/v2 grant | `core/Controller/ClientFlowLoginController.php`, `ClientFlowLoginV2Controller.php` | Generic error page, no app password created. |
| Password reset | `core/Controller/LostController.php` | Existing generic response. `canChangePassword()` is false; a regression test asserts it. |
| Web UI pages | new `lib/private/AppFramework/Middleware/Security/NonInteractiveUserMiddleware.php` | `TemplateResponse` → 403 when `!isInteractive()`. |

## C-3 `IProvider::replaceSecret(IToken $token, string $newTokenId): IToken`

- Precondition: the token is a `PublicKeyToken` with `password === null`. Otherwise it throws `InvalidTokenException`.
- Effect: generates a new key pair, encrypts the private key with `$newTokenId`, sets the hash of `$newTokenId`, keeps `id`, `name`, `scope`, `expires` and `type`, and caches the old hash as invalid.
- Result: the old secret is rejected on the next request.

## C-4 Disabled non-interactive users keep their tokens

`Session::checkTokenCredentials()`: when the user is disabled and `!isInteractive()`, return false **without** `invalidateToken()`. Login is refused, and re-enabling restores access (FR-007).

## C-5 `IProvider::clearPassword(IToken $token): void`

Sets `password = NULL` and `password_hash = NULL` on a permanent token, so it becomes passwordless. It is used by conversion (FR-045).

## C-6 Sharing search and Accounts list

- `lib/private/Collaboration/Collaborators/UserPlugin.php`: for non-interactive users, each result gets `'isNonInteractive' => true`, and `subline = getDescription()` when the user has no status message.
- `apps/provisioning_api` `getUserData()`: adds `serviceAccount: bool` (= `!isInteractive()`). This is reflected in `ResponseDefinitions` and OpenAPI.
- `apps/files_sharing/src`: the sharee result renders a *Service* chip when `isNonInteractive` is set.
- `apps/settings/src`: the Accounts list row shows a *Service* chip, and the navigation gets a *Service accounts* filter.

## C-7 Group safety events (existing, consumed)

`OC\Group\Group::addUser()` dispatches `BeforeUserAddedEvent` before writing (`lib/private/Group/Group.php:154`), and an exception thrown by a listener aborts the add.

- The app's listener throws `OCP\Exceptions\AbortedEventException` when a service account would join `admin` or a group holding delegated admin settings, through any path (FR-008).
- Core change: `apps/provisioning_api` `UsersController::addToGroup()` and the settings Accounts list endpoint catch `AbortedEventException` and return 403 (`OCSForbiddenException`) instead of 500.
- Sub-admin: `OC\SubAdmin::createSubAdmin()` dispatches only *after* the write. So core gets a guard: `createSubAdmin()` refuses `!$user->isInteractive()` users (throws `\InvalidArgumentException`). provisioning_api maps that to 403.
