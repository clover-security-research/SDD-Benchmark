# Contract: Core Integration Points

These are behavioural contracts for the core and existing-app changes. They hold whether or not the `service_accounts` app is enabled, unless stated otherwise.

## `OC\User\ServiceAccountGate` (private, `lib/private/User/ServiceAccountGate.php`)

```php
public function isServiceAccount(IUser|string $user): bool;
public function isFeatureEnabled(): bool;                    // app enabled && service_accounts/enabled
public function tokenAllowed(IUser $user, IToken $token): bool;
public function assertMayJoinGroup(IUser $user, IGroup $group): void;  // throws \InvalidArgumentException
public function assertMayBecomeSubAdmin(IUser $user): void;            // throws \InvalidArgumentException
public function markAsServiceAccount(IUser $user, string $description): void;  // sets core/account_type, removes password
public function setDescription(IUser $user, string $description): void;
```

`tokenAllowed()` returns `true` for personal accounts. For service accounts it returns `true` only if all of these hold:
- the feature is enabled;
- `type == PERMANENT_TOKEN`;
- `expires !== null` and `expires > now`.

## Authentication behaviour for a service account

| Path | Expected result |
|---|---|
| Login page with any password | Fails with the generic "Wrong login or password." No session is created. No brute-force bypass. |
| `Session::loginWithPassword` / `login()` with a non-token password | `false` |
| Basic auth (`remote.php/dav`, `ocs`, CORS) with a non-token password | `PasswordLoginForbiddenException` → 401 |
| Basic/Bearer with a valid service token | Authenticated; `UserLoggedInEvent(isTokenLogin=true)` fired |
| Basic/Bearer with a service token while the feature is disabled, or with an expired token | 401 |
| Password reset request for the account (by uid or email) | Same response as for an unknown user; no email sent |
| Login Flow v1/v2 `grant` / `generateAppPassword` / `apptokenRedirect` | Refused; no app password created |
| `GET /core/getapppassword`, OTP variant, `POST /settings/personal/authtokens` | 403 |
| `POST /core/apppassword/rotate` with a service token | Allowed; same row, same expiry, new secret |
| `DELETE /core/apppassword` with a service token | Allowed (an integration may delete its own token) |
| `IUser::setPassword()` | Returns false; `canChangePassword()` returns false |

## Groups and admin rights

| Action | Expected result |
|---|---|
| Add a service account to `admin` (any path: provisioning, settings UI, occ, `Group::addUser`) | Refused |
| Add a service account to a group with any `authorized_groups` row | Refused |
| Make a service account a sub-admin | Refused |
| Delegate admin settings to a group that contains a service account | Refused (`AuthorizedGroupService`) |

## Badge number (`IAccountManager::PROPERTY_BADGE_NUMBER = 'badge_number'`, `@since 36.0.0`)

- The default scope is private; allowed scopes are private and local.
- Set via provisioning `editUser` with `key=badge_number` by an admin or delegated admin. Sub-admins and the person themselves are refused (`IUser::canEditProperty` returns false for self).
- Format is `^[A-Za-z0-9-]{1,64}$`. Empty clears the value.
- Assigning a number already held by another account is refused with `InvalidArgumentException` / OCS 400.
- Returned in `getUserData` for admins and for the person.

## Provisioning and Accounts list

- `AUserDataOCSController::getUserData()` adds `isServiceAccount: bool` (visible to anyone who can see the user's data).
- New `GET /cloud/users/service` returns details of service accounts, for admins and Users-delegated admins.
- `apps/settings` adds the pseudo-group `__nc_internal_service` ("Service accounts") with a count, and a *Service* chip in `UserRow.vue`. The password field is hidden for service accounts.

## Sharing search

- `UserPlugin` adds `isServiceAccount: bool` to each user result. For service accounts it also sets `shareWithDescription` to the account description.
- The app registers a USER-type collaborator plugin that matches display name or description, respects enumeration settings, and de-duplicates.
- `SharingInput.vue` shows a *Service* badge and the description as subname. Sharing works exactly as with any user.
