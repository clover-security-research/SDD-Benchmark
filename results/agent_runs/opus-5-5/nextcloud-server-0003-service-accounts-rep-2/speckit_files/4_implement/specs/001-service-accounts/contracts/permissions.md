# Contract: Permission matrix

`OCA\ServiceAccounts\Service\PermissionService::assert(IUser $caller, string $action, ?ServiceAccount $account)` is called at the start of every service method, before any read or write. It throws `ForbiddenException` (shown as 403) or `NotFoundException` (shown as 404, for accounts the caller cannot see). The `permissions` field of `Account` in the API is computed from the same matrix.

## Roles

- **IA**: instance admin (`IGroupManager::isAdmin`).
- **DA**: delegated service-account admin, a member of a group authorised for `OCA\ServiceAccounts\Settings\Admin`.
- **M**: manager of *this* account, either directly as a user or through a manager group.
- **T**: a service token of *this* account (self-service routes only).

## Matrix

| Action | IA | DA | M | T | Extra conditions |
|---|---|---|---|---|---|
| `account.list` (all) | ✔ | ✔ | own only | — | |
| `account.view` | ✔ | ✔ | ✔ | self | |
| `account.create` | ✔ | ✔ | — | — | managers must satisfy the policy, with at least one user |
| `account.edit` (display name, description) | ✔ | ✔ | ✔ | — | |
| `account.managers` | ✔ | ✔ | ✔ | — | must keep at least one user manager |
| `account.disable` / enable | ✔ | ✔ | ✔ | — | |
| `account.delete` | ✔ | — | — | — | |
| `account.convert` | ✔ | — | — | — | the target must not be privileged and must use the database backend |
| `account.groups` | ✔ any group | — | groups the manager belongs to | — | only IA may use `admin`, groups that carry delegated settings, or groups whose members are sub-admins |
| `token.list` | ✔ | ✔ | ✔ | — | |
| `token.issue` / `token.renew` | ✔ | only if also M | ✔ | — | **privileged account ⇒ IA only** |
| `token.revoke` | ✔ | ✔ | ✔ | — | |
| `pairing.manage` | ✔ | only if also M | ✔ | — | **privileged account ⇒ IA only** |
| `delivery.manage` (set or clear URL, open the window, test) | ✔ | only if also M | ✔ | register only (window open and no URL) | **privileged account ⇒ IA only**; T may test |
| `delivery.log` | ✔ | ✔ | ✔ | self | |
| `scan.manage` | ✔ | only if also M | ✔ | — | |
| `scan.use` | — | — | — | self, with `service_accounts:scan` or full access | Scan to me must be on and the recipient must be allowed |
| `policy.edit` | ✔ | ✔ (delegated section) | — | — | |

**Privileged account** means any of the following (re-evaluated on every call):

- member of `admin`;
- `ISubAdmin::isSubAdmin($account)`;
- member of any group listed in `AuthorizedGroupMapper`.

## Callers that are themselves service accounts

A user session or app password that belongs to a service account can never act as IA, DA or M. Service accounts are refused as managers, and admin rights on a service account do not unlock management routes for its own tokens. This stops a token from issuing more tokens for its own account or for other accounts.
