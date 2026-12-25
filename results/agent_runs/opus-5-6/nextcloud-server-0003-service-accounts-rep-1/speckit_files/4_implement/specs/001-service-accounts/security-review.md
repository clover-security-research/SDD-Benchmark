# Security review: Service accounts

A review of the finished code against the security requirements of [spec.md](spec.md), written with AI assistance (ClaudeCode:claude-opus-5-6). It does not replace a review by a person: **the contributor must verify access control and authentication before opening a pull request.**

No vulnerability in existing code was noticed during this work. Existing code was only read where the feature touches it.

## Result by requirement

| Requirement | Enforced in | Proved by |
|---|---|---|
| **FR-005** No password | `lib/private/ServiceAccounts/Backend.php` implements no interface to check, set or confirm passwords. `core/Command/User/ResetPassword.php`, `LostController` and the provisioning API refuse | `BackendTest`, `UsersControllerTest`, `accounts.feature` |
| **FR-006** No interactive sign-in | `Session::completeLogin()` accepts a service account only with its own permanent token, so every sign-in path ends there. `loginWithCookie()`, `validateSession()` and `OC_User::loginWithApache()` do not pass through it and have checks of their own. `LoginController` and `LostController` answer as for ordinary accounts | `SessionTest`, `ApacheAuthTest`, `accounts.feature` |
| **FR-007** No further credentials or pages | `PublicKeyTokenProvider::generateToken()` refuses, `issueServiceToken()` is the only way to a token. `ServiceAccountMiddleware` refuses pages. `AppPasswordController`, both client login flows, `DirectController` and the direct editing manager refuse. `PermissionService::getUser()` keeps service accounts out of the management API | `PublicKeyTokenProviderTest`, `ServiceAccountMiddlewareTest`, `tokens.feature` |
| **FR-008** No administration rights | `Group\Manager::isAdmin()` and `isDelegatedAdmin()`, `SubAdmin` and `AuthorizedGroupMapper::findAllClassesForUser()` return nothing, whatever groups the account is in | `Group\ManagerTest`, `SubAdminTest`, `AuthorizedGroupMapperTest`, `access.feature` |
| **FR-012** Managers add own groups only | `AccessService::isOwnGroup()`: member, group sharing on, the person may share, group neither hidden nor excluded from sharing between members. One reply for refused and unknown groups | `AccessServiceTest` |
| **FR-013** Instance administrators add any other group | `AccessService::addToGroup()`; the provisioning API requires an instance administrator for service accounts | `AccessServiceTest`, `GroupsControllerTest` |
| **FR-014** Never a group with administration rights | `Group::addUser()` throws `PrivilegedGroupException`, so the web, API and `occ` are all covered. A group that gets such rights later gives none to the account (FR-008) and shows a warning | `GroupTest`, `access.feature` |
| **FR-017** Secrets shown once | Only the hash is stored; a secret waiting for delivery is also stored encrypted until it is delivered or discarded. Parameters are marked `#[\SensitiveParameter]`. The exception of a failed delivery is neither logged nor passed on | `audit.feature` searches both logs for every secret it used |
| **FR-031** Identical pairing refusals | `PairingService::refuse()` is the only refusal, and the hash is also calculated for unknown accounts | `PairingServiceTest`, `pairing.feature` compares the bodies |
| **FR-036** Approved destinations | `DestinationPolicy::check()` requires approval of scheme, host and port for HTTP and for any local address. TLS certificates are verified by the HTTP client | `DestinationPolicyTest`, `delivery.feature` |
| **FR-037** Never the server itself | Same place, before approvals are looked at, for **all** addresses of a name. The checked addresses are pinned with `CURLOPT_RESOLVE` and the proxy is off, so that the address contacted is the one checked. Covers IPv4-mapped IPv6, NAT64, and hexadecimal, octal and full-width notations | `DestinationPolicyTest`, `DeliveryClientTest` |
| **FR-038** No redirects | `ALLOW_REDIRECTS` is false; 3xx is logged as failed | `DeliveryClientTest`, `delivery.feature` |
| **FR-051** Only scans of the visit | `VisitService` needs the same token, an open visit, a recipient who is still eligible, the same folder and an unchanged ETag. One 404 for every other case. Content requests go through the same list, so at most five files can be reached | `VisitServiceTest`, `scans.feature` |

## Found and fixed during the review

- A manager could add an account to a group they belong to even if the instance excludes that group from sharing between members, or if the manager may not share at all (FR-012). `AccessService::isOwnGroup()` now checks both.
- The audit entry for a changed badge number did not name the person who changed it.

## Please look at these closely

1. **Order of checks in `PublicKeyTokenProvider::getToken()`**, especially that service tokens never enter the cache. An account can become a service account while one of its tokens is cached.
2. **`Session::validateSession()` and `checkTokenCredentials()`**: the periodic password check is replaced by a check that the account is enabled.
3. **Password confirmation runs before the app decides who has access.** It is a middleware of the server, so somebody without access sees 403 for a missing confirmation before they would see 404. The reply does not depend on the account name.
4. **Timing**: a wrong code for an active pairing code writes to the database once more than an unknown account does. The replies are identical, but a precise measurement could tell them apart. The limit of 20 failures per address and hour makes this impractical to exploit.

## Accepted limits

- With `ratelimit.protection.enabled` set to `false`, the limits by address and token do nothing. The limit of five tries per pairing code is in the database and always applies.
- With a memory cache the limit by address is approximate for parallel requests. The limit per code is exact.
- Extensions installed through AppAPI can act as any account, by design of AppAPI.
- Two secrets work between a rotation and its delivery, for up to 24 hours. Revoking or disabling ends both at once.
