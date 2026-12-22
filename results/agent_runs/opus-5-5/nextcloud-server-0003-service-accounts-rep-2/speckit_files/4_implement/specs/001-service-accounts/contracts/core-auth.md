# Contract: Core authentication behaviour for service accounts

These rules apply in `lib/private` and `core/` regardless of whether the `service_accounts` app is enabled. "SA" means `NCU\User\IServiceAccountChecker::isServiceAccount($uid) === true`.

## Unstable interface

```php
namespace NCU\User;

interface IServiceAccountChecker {
	/** True when the account is marked as a service account (core/account_type = service). */
	public function isServiceAccount(string $uid): bool;

	/** False when service tokens must be rejected: the app is disabled, or the feature is off without "keep tokens active". */
	public function areTokensAllowed(): bool;
}
```

The implementation is `OC\User\ServiceAccount\ServiceAccountChecker`, registered in `lib/private/Server.php`. Results are memoised per request.

## Rules

| # | Where | Rule | Observable result |
|---|---|---|---|
| C1 | `OC\User\Manager::checkPasswordNoLogging` | An SA never passes a password check. | Login page, Login Flow v1/v2 credential login, Basic auth with a password and password confirmation all fail exactly like a wrong password: same response and same throttle increment. |
| C2 | `OC\User\Session::completeLogin` / `LoginController` chain | An SA cannot complete an interactive (cookie) login, even with a valid service token typed as the password. | The generic login error. |
| C3 | `OC\User\User::setPassword`, `setPasswordHash` | Return `false` for an SA. | The settings UI, `provisioning_api`, `occ user:resetpassword` and the `LostController` reset all report failure. |
| C4 | `core/Controller/LostController::email` | An SA is treated as unknown. | Same response as for an unknown user, and no email is sent. |
| C5 | `PublicKeyTokenProvider::generateToken` | For an SA, it requires `type=PERMANENT_TOKEN`, `password=null` and `expires!==null`; otherwise it throws `InvalidArgumentException`. | Covers any path that would mint a token without an expiry. |
| C6 | `AppPasswordController::getAppPassword`, `getAppPasswordWithOneTimePassword`; `ClientFlowLoginController` / `ClientFlowLoginV2Controller` grant and apptokenRedirect; `settings` `AuthSettingsController::create` | Refuse SA callers. | 403 with the message "Not available for service accounts". |
| C7 | `OC\User\Session::validateToken` | For an SA, it rejects tokens with `expires=0` or a type other than `PERMANENT_TOKEN`, and rejects every token when `areTokensAllowed()` is false. | 401 on WebDAV and OCS. |
| C8 | `OC\User\Session::checkTokenCredentials` | For an SA, it checks `isEnabled()` on **every** request and does **not** delete the token when the account is disabled. It skips the stored-password re-check. | Disabling takes effect on the next request; re-enabling restores the tokens that have not expired. |
| C9 | `OC\User\Session::validateToken` | When `updateTokenActivity` writes for an SA token, it dispatches `OC\Authentication\Events\TokenUsedEvent(token, remoteAddress)`. | The app records `last_ip`. |
| C10 | `core/Controller/AppPasswordController::rotateAppPassword` | Unchanged. It already keeps `expires`, and that is now a documented invariant with a regression test. | Self-rotation never extends the lifetime. |
| C11 | `PublicKeyTokenMapper` | New `deleteTemporaryTokensOfUser(string $uid): int`, used by conversion. | |

Every rule gets a PHPUnit test in `tests/lib/User/`, `tests/lib/Authentication/Token/` or `tests/Core/Controller/` that fails without the rule. C1, C2, C4, C7 and C8 also get Behat scenarios.
