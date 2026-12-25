# Research: Service Accounts

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Findings come from reading this checkout (Nextcloud 36.0.0 dev). Nothing was run; PHP is not installed in the planning environment.

## R1. How to represent the account type

**Decision**: A dedicated user backend, `OC\ServiceAccounts\Backend`, with its own table, registered before `OC\User\Database`. It implements create, delete, display name, home, search, count, real UID and login-name lookup. It does not implement password checking, password setting, password hashes or `IPasswordConfirmationBackend`.

**Rationale**:
- "No password" holds by construction. `User::setPassword()` returns false for such backends, which covers the provisioning API, settings and `occ user:resetpassword`.
- `$user->getBackend()` answers "is this a service account?" without another query.
- All other data (files, shares, groups, preferences) is keyed by uid, so an account can change backend without moving data.
- Registering first means a same-named external account can never take precedence.

**Details**:
- `IPasswordConfirmationBackend::canConfirmPassword() === false` makes `PasswordConfirmationMiddleware` *skip* confirmation. Leaving the interface out makes confirmed operations fail for service tokens, as wanted.
- `OC_User::setupBackends()` clears all backends when `user_backends.default` is false; the service backend must be registered again afterwards.
- `createUserFromBackend()` requires a non-empty password and passes it to events. A random value is passed and discarded by the backend.

**Alternatives considered**: a flag in user preferences or a side table, keeping the account in `users` (every password path would need its own check, and a missed one is a sign-in); an unusable hash in `users` (can be overwritten by any reset).

## R2. Where to enforce, where to manage

**Decision**: Invariants in `lib/private`; management in a new always-enabled app `service_accounts`. No new `OCP` API in this release; bundled apps may use `OC\` classes, as `apps/dav` does with `LockdownManager`.

**Rationale**: FR-066 requires sign-in to stay refused while the feature is off. An app that can be disabled cannot promise that. Holding back public API avoids a long-term commitment before the beta.

**Alternatives considered**: extending `apps/settings` (already large, and unrelated jobs and device endpoints would land there); everything in core.

## R3. Refusing interactive sign-in

**Decision**: Refuse at the shared points, not per feature.

| Path | Point of refusal |
|---|---|
| Login page, email login | No backend accepts the password; reply is the usual "wrong password" |
| WebAuthn and other login chains, SSO apps calling `completeLogin()` | `Session::completeLogin()` unless a service token is passed; session cleared before throwing |
| Apache/SAML | `OC_User::loginWithApache()` before `setUserId()` and `createSessionToken()` |
| Remember-me cookie | `Session::loginWithCookie()` |
| Leftover or forged session | `Session::validateSession()`: a service account is valid only with an `app_password` of its own |
| Client login flows, OAuth, one-time codes, `getapppassword` | Token creation refused in `generateToken()` |
| "Use app password" step of login flows | `apptokenRedirect` in v1 and v2 refuses with the same "Invalid app password" reply |
| Password reset | `LostController` treats the account as not found; the reply is already always success |

**Neutral replies**: `LoginController::canResetPassword()` returns false for backends without password change and would thereby reveal the type on the login page. It must answer as for an ordinary local account.

**Out of reach**: an AppAPI ExApp can act as any user by design. ExApps are installed by instance admins and hold system-level trust, so this stays unchanged and is documented.

## R4. Keeping a service token from becoming more

**Decision**:
- `generateToken()` throws for service accounts. Only the new internal `issueServiceToken()` creates their tokens and always writes the companion row in the same transaction.
- `ServiceAccountMiddleware` turns `TemplateResponse` into 403 for service-account sessions, as `TokenScopeMiddleware` does for scoped tokens.
- `DirectController::getUrl` (links valid up to 24 h, surviving revocation) and `DirectEditing\Manager` (opens an editor as the user) refuse service accounts.
- `DELETE /core/apppassword` is refused: FR-007 allows no management operation beyond FR-047 and self-rotation. Managers revoke instead.
- Remote wipe through the provisioning API is refused for service accounts, because it converts tokens to another type outside the token list.

**Note**: `webhook_listeners` creates temporary tokens for configured users. For service accounts this now fails; its error handling for the `owner` and `trigger` roles must log and continue as it already does for `user_ids`.

## R5. Token storage and immediate revocation

**Decision**: Keep `authtoken` rows of type `PERMANENT_TOKEN` with no stored password, plus a companion table `service_tokens`. Never cache service tokens. `TokenGuard` runs whenever a token is resolved by its secret.

**Rationale**:
- `PublicKeyTokenProvider` caches tokens for 10 s in a *node-local* cache. Revoking on one node would leave the token valid on others for up to 10 s, which breaks FR-021 and SC-006.
- A blocked token must raise a subclass of `ExpiredTokenException`. `Session::logClientIn()` refuses those quietly. An ordinary invalid-token error would record a failed sign-in, so disabling an account with 140 copiers would throttle the whole site's address.
- `Session::checkTokenCredentials()` *deletes* a token when its user is disabled. Because the guard refuses earlier, tokens survive and work again after re-enabling.

**Cleanup**: `invalidateExpired()` deletes tokens 7 days after expiry and `invalidateOld()` deletes unused ones. Both must skip ids in `service_tokens`; the app's own job removes them 30 days after expiry (FR-022).

**Cost**: one indexed lookup per request with a permanent token; none for browser sessions. App config may be cached for 3 s per node, so turning the feature off takes effect within SC-006's 5 s.

**Alternatives considered**: a new token type (`type` is compared in many places, and a missed one changes behaviour); clearing caches across nodes (no such mechanism for local caches).

## R6. Server-initiated rotation with two valid secrets

**Decision**: Store the pending secret on the companion row: hash for lookup, `ICrypto`-encrypted value for sending. `getToken()` checks the pending hash after a miss on the current one. Promotion generates a new key pair under the new secret and swaps the hash with a compare-and-swap on the old hash and the pending hash.

**Rationale**: `rotate()` needs the old plaintext to re-encrypt the token's private key, and the server does not have it. That key only protects a stored password. Service tokens have none, so the key pair can simply be replaced. Keeping one row keeps the token id stable for hubs, visits, Activity and the token list.

**Expiry**: `rotate()` already leaves `expires` alone, which is FR-024. The existing `/core/apppassword/rotate` endpoint gains only: cancel a pending rotation, record the rotation time, write Activity and audit.

**Alternatives considered**: a second `authtoken` row (new id, duplicate list entries, two expiries to keep equal); storing all secrets encrypted (one leak of database plus config would expose every token).

## R7. Destination checks

**Decision**: `DestinationPolicy` parses and normalises the URL, `DeliveryClient` resolves the host on every attempt, checks *all* addresses, and pins the connection to them with `CURLOPT_RESOLVE`. Redirects and proxies are off, TLS verification is on.

| Address or scheme | Not approved | Approved (scheme, host, port) |
|---|---|---|
| Public, HTTPS | allowed | allowed |
| Public, HTTP | refused | allowed |
| Private or shared range | refused | allowed |
| Loopback, link-local, unspecified, multicast | refused | refused |

**Rationale**:
- The shared HTTP client knows only "all local addresses" or "none", and `allow_local_remote_servers = true` skips its check entirely, loopback included. Deliveries must not depend on that setting.
- Resolving once and connecting to exactly those addresses prevents DNS rebinding.
- `IpAddressClassifier` already unwraps IPv4-mapped, NAT64 and Teredo addresses. It gets one method for "never allowed" ranges.
- DNS resolution is private to `DnsPinMiddleware`. It moves to a `DnsResolver` class used by both, without behaviour change. IP literals are handled before resolution.
- With a proxy, the proxy chooses the address, so FR-037 cannot be met.

**Reply log**: read at most 4 KB plus the longest secret form, redact, then cut to 4 KB, so that a secret crossing the limit is not half-kept. Redacted are the sent value, its Base64 form, and anything shaped like a service token or generated app password.

**Alternatives considered**: `nextcloud.allow_local_address` for approved hosts (disables pinning and allows loopback).

## R8. Delivery scheduling

**Decision**: Two jobs. `RotateTokensJob` starts due rotations; `DeliverTokensJob` runs at every cron call, takes a lease on due rows, and retries after 5, 15 and 30 minutes, then 1, 2, 4 and 8 hours, with a last attempt at 24 hours. After one timeout for a URL, the remaining rows for that URL are postponed in that run.

**Rationale**: 140 tokens at 10 s each against a dead hub would block cron for 23 minutes. A lease prevents two cron nodes from sending twice.

**URL changed during a pending delivery**: the same pending secret is sent to the new URL, which a manager has confirmed. Discarding it could cut off a device that received it but whose answer was lost. Removing the URL, disabling the account or turning delivery off discards it.

## R9. Pairing

**Decision**: Public OCS endpoint. The code is stored as an HMAC keyed with the instance secret and a per-code salt. Slot use and wrong tries are conditional `UPDATE` statements judged by affected rows.

**Rationale**:
- A six-digit code can be guessed offline from any unkeyed hash. The instance secret is in `config.php`, not in the database, which meets FR-033.
- The two updates share the conditions `state = active`, `failed < 5` and `used < max`, so the limits are exact in every isolation level.
- Slots are claimed before the RSA key pair is generated, so 50 devices do not queue behind one row lock.
- Unknown accounts run the same HMAC against a dummy, and all refusals share one reply.

**Source limit**: wrong tries are counted with the existing rate-limit backend under its own identifier. The controller must not use `BruteForceProtection` (delays the address globally) or `AnonRateLimit` (counts successes). The address follows trusted-proxy settings; IPv6 uses the subnet.

**Consequence**: the code can be shown and printed only when created. "Replace" creates a new one with the same settings.

**Disabling an account** ends its active code permanently; tokens resume after re-enabling, codes do not.

## R10. Scan to me

**Decision**: OCS endpoints with multipart upload, separate from DAV.

| Topic | Choice |
|---|---|
| Recipient | Exactly one of `username` or `badgeNumber`, because one person's badge may equal another's username. Usernames resolve through `getUserNameFromLoginName()` so LDAP login names work |
| Token scope | `files:files:write` through the existing `TokenScope` attribute; reading a visit needs `files:files:read`. The middleware also admits tokens holding the whole-app scope, so `ScanService` additionally requires file access from `LockdownManager` |
| File name | Last path component, then `IFilenameValidator::sanitizeFilename()` |
| No overwrite | Free name chosen and file written under a per-recipient lock |
| No partial files | Free space checked first, size checked after writing, file deleted on failure |
| Attribution | Own Activity event with the service account as author; independent of the external Activity app's file hooks |
| Scans folder | Stored as file id, so it survives moves and renames |
| Eligibility | Checked on upload and again on every list, thumbnail and download |

**Why the ETag check**: a recipient may edit or replace a delivered file during the visit. The file id stays the same, so an id check alone would let the device read content it did not deliver (SC-009).

**Limitation**: with file locking disabled, two simultaneous scans of the same name for one person could collide. The implementation must refuse to replace an existing file in that case, not rely on the lock alone.

**Alternatives considered**: a DAV collection (clients expect listing and overwriting, both forbidden here); making the device upload to its own folder and share (no ownership or quota for the recipient).

## R11. Badge numbers

**Decision**: Own core table with a unique index, exposed as `badgeNumber` in the provisioning API. Trimmed and compared case-insensitively, up to 64 characters.

**Rationale**: account properties are stored as JSON and cannot guarantee uniqueness under concurrency. The provisioning API already has the right "who may edit this account" checks. Users themselves may only send an empty value. The value is returned only to the person and to those who may edit the account, never in profiles, contacts or search.

**Conflict reply**: "already in use" without naming the holder.

## R12. Groups and administration rights

**Decision**: Refuse in `Group::addUser()` and ignore rights where they are evaluated. "Privileged" means the `admin` group and any group with a row in `authorized_groups`.

**Rationale**: a group may gain rights after the account joined. Only the evaluation points can handle that. They look up the account type only after a positive match, so ordinary requests are unaffected.

**Own groups**: the acting person is a member, group sharing is allowed, `hideFromCollaboration()` is false, and the backend can add members.

## R13. Password confirmation and app passwords

**Decision**: `PasswordConfirmationRequired(strict: true)` on operations named in FR-025, as in `AuthSettingsController`; non-strict on renew, revoke, group changes and disabling. All management writes refuse sessions that carry `app_password`.

**Rationale**: the middleware exempts SAML and Global Site Selector users. With such an account, an app password alone would be enough to issue service tokens.

## R14. Conversion

**Decision**: One transaction: create the row in the service backend, delete the `users` row, clear stored passwords from kept tokens, add companion rows, remove other credentials, add the managers. Events and notifications follow after commit.

**Kept**: `PERMANENT_TOKEN` rows that do not belong to an OAuth client, with expiry `min(existing, now + maximum)`.

**Removed**: temporary, remember-me and one-time tokens, OAuth access tokens, WebAuthn credentials, pending password resets, direct-editing tokens and direct links.

**Rationale for clearing stored passwords**: every five minutes `checkTokenCredentials()` verifies the password stored in a token. With the password gone it would mark every carried-over token invalid.

**Refused for**: any backend other than `OC\User\Database`, admins, delegated admins, group admins, the acting admin, and anyone who manages a service account directly or through a group.

**Extra warning**: external storages that use the login credentials stop working.

## R15. Server-side encryption

**Decision**: Refuse creation, conversion and Scan to me when the active encryption module reports `needDetailedAccessList()`, meaning per-user keys. The master-key mode is supported.

**Rationale**: per-user keys are unlocked with the password, which these accounts do not have. `LostController` uses the same test.

## R16. User interface

**Decision**:
- Admin section *Service accounts* implementing `IDelegatedSettings`, with an empty authorised-config list so delegated admins cannot write policies through the generic config API.
- A personal section, visible only to managers, holding the account pages.
- A personal section *Scan to me*, visible when any account offers it.
- The scope picker is imported from `~/apps/settings/src/...`; cross-app imports with `~/apps` already exist in `files_sharing`.
- `GrantableApps` gets an optional user argument, so the picker offers apps available to the service account and not to the manager.

**Accounts list**: new filter next to *Disabled accounts*, backed by an endpoint modelled on `getDisabledUsersDetails`.

## R17. Records and metrics

**Decision**: Audit entries through `CriticalActionPerformedEvent` with stable operation names; Activity through an app provider, published to the account and each manager; metrics through `IMetricFamily` like `UsersByBackend`.

**Open point**: the PRD's metric list is unavailable here and must be compared before step 12 of the delivery order.
