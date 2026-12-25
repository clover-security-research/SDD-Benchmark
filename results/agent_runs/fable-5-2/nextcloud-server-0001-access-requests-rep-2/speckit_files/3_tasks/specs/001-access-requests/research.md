# Phase 0 Research: Access Requests for Files and Folders

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Nobody was available to answer questions, so every open point was decided here from the codebase. Each entry names the code it was checked against. Items marked **Verify in implementation** are assumptions that a task must confirm with a test before relying on them.

## R1. Where the feature lives

- **Decision**: Inside the bundled `files_sharing` app (PHP under `apps/files_sharing/lib/AccessRequest/`, controllers under `lib/Controller/`, Vue under `apps/files_sharing/src/`). Small hooks in `apps/files` (the `/f/` entry point) and `apps/settings` (admin Sharing form).
- **Rationale**: The spec says no new app. `files_sharing` already owns the Sharing sidebar tab, the share notifier, the share Activity providers, the share background jobs and migrations, and is always enabled with Files.
- **Alternatives considered**: `apps/sharing` (the new unified sharing API app) is API/occ only, has no UI, notifier or activity, and its share model is not the one the Sharing tab shows today. A new app contradicts the spec. `core` would put app logic and three tables in core.

## R2. Detecting "exists but you cannot see it" on `/f/{fileid}`

- **Decision**: `OCA\Files\Controller\ViewController::showFile()` keeps its current behaviour when the user has access. In its `NotFoundException` branch it redirects to the request-card page (`files_sharing.AccessRequestPage.card`) when the master switch is on and `files_sharing` is enabled; otherwise the existing redirect to the Files view stays. The card page itself is identical for every file id; it asks the server for one of four states.
- **Item classification** (`ItemResolver`): look up the file id through `IUserMountCache::getMountsForFileId()`.
  - No cache entry, or internal path under `files_trashbin/` → `gone`.
  - A home mount whose internal path is under `files/` → `requestable`; that mount's user is the owner, and the node is loaded with `IRootFolder::getUserFolder($owner)->getFirstNodeById()`.
  - Anything else (external storage, group folders, other mount providers) → `unsupported`.
- **Rationale**: A share never changes the file id, so the id always resolves to the source storage. The mount cache answers without setting up anyone's filesystem and without touching the item's name.
- **Alternatives considered**: Rendering the card inside the Files app's "The file could not be found" toast path (`apps/files/src/views/FilesList.vue`) would load the whole Files app and its item lookups before deciding; a dedicated page is smaller and cannot leak file-list data.
- **Verify in implementation**: the home-mount test (mount provider class of local and object-store home mounts) and that items inside a received federated share classify as `unsupported`.

## R3. Who is a decider

- **Decision**: `DeciderResolver::getDeciders(Node)` and `::isDecider(uid, Node)` compute the set on every call; nothing is stored. A user is a decider when all hold:
  1. the account exists and is enabled;
  2. `IShareManager::shareApiEnabled()` and not `sharingDisabledForUser($uid)`;
  3. the user is the owner, or resharing is allowed (`shareapi_allow_resharing`) and the user's own view of the node (`getUserFolder($uid)->getFirstNodeById()`) reports `isShareable()`.
- **Candidates** for the full list come from the shares on the node and its ancestors that carry `PERMISSION_SHARE` (user, group and team shares expanded to members via `IShareManager::getUsersForShare()`), each then confirmed through rule 3. `isDecider()` for one user skips candidate collection and checks rules 1–3 directly.
- **Rationale**: This is the same test `RestrictInteractionListener` applies when that user shares by hand, so "decider" and "can share by hand" cannot drift apart (FR-015). Recomputing at decision time gives FR-016.
- **Alternatives considered**: `IShareManager::getAccessList()` returns everyone with access, not everyone with Share permission. Storing deciders on the request would go stale.
- **Scale note**: confirming a candidate sets up that user's mounts. The list is only built when notifying (in a background job for public requests, R9) and when a decider opens the Requests section; decisions use the single-user check.

## R4. Approving creates or raises a share as the approving decider

- **Decision**: `ApprovalService::approve(request, deciderUid, level, via)` builds an `IShare` with `setSharedBy($deciderUid)` and calls `IShareManager::createShare()` / `updateShare()`. It never sets the share owner, never changes the user session and never bypasses the manager.
  - Local requester → `IShare::TYPE_USER`; no-account → `TYPE_EMAIL` with `setMailSend(true)`; federated → `TYPE_REMOTE`.
  - Level to permissions: View = `READ`; Edit = `READ|UPDATE` (folders also `CREATE|DELETE`); Edit & share = Edit + `SHARE`.
- **Level ceiling** (FR-019), checked by the service before the manager is called: approved level ≤ requested level, and the level's permissions ⊆ the decider's own permissions on the node. The manager repeats the second check (`RestrictInteractionListener`: "more permission than you have yourself") for both owner and initiator.
- **Sharing rules** (FR-022): group-only sharing, excluded groups, enforced expiry, email-share password policy (`ShareByMailProvider` auto-generates and mails a password when enforced) and federation switches are all enforced by the manager and providers exactly as for a share made by hand. A refusal is reported to the decider with the manager's message and the request stays pending.
- **Rationale**: Spec assumption "approvals are made as the approving decider". Using the public manager API is the only way to guarantee no special treatment.
- **Verify in implementation**: `OC\Share20\Manager` reads `IUserSession` in a few policy helpers (link password exclusion groups, link permission). The email-link path has no session, or the session of a different person. A task must cover every such read on the three share types used and add tests that the outcome depends on `getSharedBy()`, not on the session.

## R5. Raising access (upgrade requests)

- **Decision**:
  - Requester has a `TYPE_USER` share on this exact node → that share's permissions become `existing | level` through `updateShare()`. The decider must be allowed to edit that share by hand (file owner or the share's initiator, the rule in `ShareAPIController::canEditShare()`). Otherwise approval is refused for this decider with a reason, the request stays pending, and the sidebar does not offer the action to them.
  - Requester's access comes only from a group/team share or from a share on a parent folder → a new `TYPE_USER` share on the item is created for the requester alone. Group and parent shares are never modified.
  - Requester already holds the approved level or more → request closes as approved, `share_id` empty, nothing changes.
- **Rationale**: FR-023 and "no special treatment": a resharer cannot edit someone else's share by hand, so they cannot through a request either. The owner always can.
- **Alternatives considered**: Deleting and recreating the share as the decider changes its id and initiator and loses the recipient's mount point. Raising the group share is what the spec explicitly forbids.
- **Verify in implementation**: effective permissions when a user share and a group share exist for the same node (mount merging in `MountProvider`), and `userCreateChecks()` accepting a user share next to a same-owner group share.

## R6. First decision wins

- **Decision**: A decision runs in one database transaction: (1) `UPDATE … SET state, decided_by, decided_via, approved_level, decided_at WHERE id = ? AND state = pending`; zero affected rows means someone else won, so the caller gets "Already answered by X". (2) create or raise the share. (3) store `share_id`, clear `pending_key`, commit. Any exception in step 2 rolls the claim back and the request stays pending. Notifications, emails, activity and audit happen after commit.
- **Rationale**: The conditional update is atomic on SQLite, MySQL/MariaDB, PostgreSQL and Oracle; the row lock makes a concurrent decider wait and then lose, which yields exactly one share (FR-020).
- **Alternatives considered**: A "deciding" intermediate state needs crash recovery. Locking through `ILockingProvider` is not guaranteed to be distributed on all setups.

## R7. One pending request per requester and item

- **Decision**: Column `pending_key` = SHA-256 of `file_id|requester_type|requester_id`, set while pending and `NULL` once closed, with a unique index. Creating a request first closes the existing pending one as `superseded` (shown to the requester as withdrawn), deletes its decision links and its status secret, dismisses its notifications, then inserts the new row in the same transaction.
- **Rationale**: Enforces FR-008 in the database across all supported engines (which have no common partial-index syntax); deleting the link rows is what makes every old link stop working.
- **Normalisation of `requester_id`**: user id as is; email lower-cased with the domain in ASCII (punycode); Cloud ID as returned by `ICloudIdManager::resolveCloudId()`.

## R8. Secrets and links

- **Decision**: Three unrelated values.
  - **Status secret** (requester): 32 random bytes from `ISecureRandom`, sent only in the requester's confirmation email; only its SHA-256 is stored on the request row.
  - **Decision secret** (one per decider per request): same generation, stored hashed in `share_access_req_links` together with the decider uid and expiry (7 days). Sent only to that decider.
  - **Reference**: short random string shown in every email for support; a non-unique-lookup label with no route that accepts it.
- The decision URL carries the secret and an `action` of `approve`, `approve-view` or `decline`. The decider comes from the link row. The level comes from the request row (`approve`) or is the constant View (`approve-view`). No user id and no level are read from the URL (FR-026, FR-027).
- `GET` renders a confirmation page and changes nothing; only a `POST` from that page, with the normal CSRF token, decides (FR-028). Pages that carry a secret in the URL send `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.
- **Rationale**: SHA-256 is sufficient for 256-bit random values and allows an indexed lookup; `IHasher` (password hashing) would force a scan. `IVerificationToken` is bound to a local user and so does not fit no-account requesters.
- **Alternatives considered**: One signed token with claims inside (decider, level) is what the spec's assumptions reject.

## R9. Public form: rate limits, uniform responses, background work

- **Decision**: The public `POST` validates input, applies limits, stores the request and returns the same "Request sent" page in every accepted case. A `QueuedJob` then does everything whose duration or result could differ: federated lookup (R10), rule evaluation (R11), decider resolution, notifications and emails. Signed-in requests run the same steps inline so a rule grants access at once.
- **Limits** (FR-013):
  - per network address: `#[AnonRateLimit(limit: 20, period: 3600)]` on the public submit, plus `#[BruteForceProtection]` on the secret-bearing routes;
  - per item: at most 30 public requests per hour, counted in the requests table;
  - per recipient email address or Cloud ID: at most 3 per hour and 10 per day across all items, counted in the requests table;
  - signed-in: `#[UserRateLimit(limit: 30, period: 3600)]`.
  A limited submission gets HTTP 429 with "try again later"; nothing is stored, queued or sent.
- **Rationale**: `ILimiter` keys on identifier plus address, so it cannot express "per item across all addresses"; superseded rows are kept, so counting rows is exact. Moving the variable work to a job means the visitor's response and its timing do not depend on rules or on the remote server (FR-037, FR-041).
- **Trade-off**: for public requesters an auto-approval takes effect at the next background-job run (typically within 5 minutes), not within the HTTP request.

## R10. Lookups on behalf of federated requesters

- **Decision**: `RemoteProfileFetcher`, called only from the background job, at most once per request:
  - parses the Cloud ID with `ICloudIdManager`; skips the lookup when the host is one of this instance's own names (`ITrustedDomainHelper`, `overwrite.cli.url`);
  - requests `https://<remote>/index.php/avatar/<user>/128` (a public route on Nextcloud servers) through `IClientService` with a 5 s total / 3 s connect timeout, at most 2 redirects, HTTPS only, body capped at 512 KB;
  - relies on the client's default protections: `Client::preventLocalAddress()`, the redirect host check and `DnsPinMiddleware`. `allow_local_address` is **not** passed;
  - loads the body with `OCP\Image`, accepts PNG/JPEG/GIF/WebP only, scales to 128 px and re-encodes to PNG, stores the result in app data. The raw response is never stored or served.
  - Any failure is logged at debug level and ignored.
- **Administrator exception** (FR-036): app config `shareapi_access_requests_local_lookup_hosts`, a list of exact host names, empty by default. Only for a host on that list is `'nextcloud' => ['allow_local_address' => true]` passed, and redirects are disabled for that call so an allowed host cannot forward elsewhere. HTTP is permitted for listed hosts only.
- **Display name**: there is no unauthenticated, standard endpoint for a remote user's display name in this codebase, so no name is fetched. Deciders see the full Cloud ID and the name the requester typed, marked as provided by the requester; the picture is marked as coming from the other server (FR-038 as far as it applies).
- **Alternatives considered**: The global `allow_local_remote_servers` switch opens every outbound feature and is what the spec rules out. The lookup server is deprecated for this purpose and not reachable on many instances.

## R11. Auto-approve rules

- **Decision**: Rules are rows keyed by folder file id. On request creation `RuleMatcher` walks from the item up through the owner's folders, loads rules for those ids (nearest folder first, oldest first) and takes the first rule that is valid:
  - the admin switch for rules is on;
  - the rule's creator is a decider of the rule's folder right now (R3);
  - group rule: requester is local and both creator and requester are members of the group now;
  - domain rule: requester is no-account and the part of the validated address after the last `@`, lower-cased and in ASCII form, equals the rule value exactly.
  The match is then executed as `ApprovalService::approve(request, creator, VIEW, via: rule)`, so every check in R4–R6 applies to the creator. If that approval is refused, the next rule is tried; with none left the request goes to the deciders.
- **Management**: list, add and remove require the caller to be a decider of that folder; add also requires a folder in a requestable location and, for group rules, the caller's membership. Others get "not found" (FR-044).
- **Cleanup**: rules are deleted when their folder is deleted, their creator's account is deleted, or (group rules) the group is deleted.

## R12. Notifications, email, Activity, audit log

- **Notifications**: a new `AccessRequestNotifier` (`INotifier`) registered next to the existing share notifier. Stored subject parameters are ids only; text is built at render time from the request row. Requester name and message are set as plain parsed strings, never as rich-object links. Actions `approve`, `approve-view` (only when the requested level is above View) and `decline` are `POST` actions on the OCS endpoints. On decide, withdraw, supersede and expiry `INotificationManager::markProcessed()` removes them for all deciders.
- **Email**: `IMailer` with `IEMailTemplate`. Requester-supplied text is passed through `addBodyText()` with a single argument so the template escapes it, under a "Message from the requester" heading, and is never placed in a subject, link or button. Decider emails contain the item name (deciders can see it); requester emails never do before approval.
- **Activity**: a provider, a setting and events in `apps/files_sharing/lib/Activity/`, published to the owner and to each current decider for: created, approved, approved automatically, declined, withdrawn, expired, rule added, rule removed.
- **Audit log**: `OCP\Log\Audit\CriticalActionPerformedEvent`, which `admin_audit` already logs, with requester type and identifier, file id, level, decider, how it was decided and the share id. No change in `admin_audit`.
- **Alternatives considered**: New typed events plus a listener in `admin_audit` — more code for the same log line.

## R13. Login page entry point

- **Decision**: A listener on `BeforeLoginTemplateRenderedEvent` in `files_sharing` reads `redirect_url`, strips the web root and query, and matches the path against `^(/index\.php)?/f/(\d+)$`. On a match, with the master switch and at least one of the two public sub-switches on, it provides initial state containing a URL generated with `IURLGenerator::linkToRouteAbsolute()` from the integer alone, and loads a small script that renders "Don't have an account here? Request access" under the login form.
- **Rationale**: The link target is built from a number, never from the incoming URL, so it can only point at this instance's public request page (FR-003).
- **Verify in implementation**: a stable mount point for the link in `core/src/views/Login.vue`; if there is none, add one neutral placeholder element in that view rather than injecting into arbitrary markup.

## R14. Administrator settings

- **Decision**: App config under `core` with the existing `shareapi_` prefix (already covered by the Sharing section's delegated-admin pattern in `apps/settings/lib/Settings/Admin/Sharing.php`), declared in `core/AppInfo/ConfigLexicon.php`, edited in the admin Sharing form:

  | Key | Default |
  |---|---|
  | `shareapi_allow_access_requests` | on |
  | `shareapi_access_requests_allow_email` | unset = follows email sharing being available |
  | `shareapi_access_requests_allow_federated` | unset = follows `outgoingServer2ServerSharesAllowed()` |
  | `shareapi_access_requests_allow_rules` | on |
  | `shareapi_access_requests_allow_email_decision` | on |
  | `shareapi_access_requests_expire_days` | 30, clamped to 1–90 on read and write |
  | `shareapi_access_requests_local_lookup_hosts` | empty list |

  `AccessRequestConfig` is the single reader. A sub-feature is effective only if the master switch, its own switch and the underlying sharing capability are all on; every controller and the approval service ask it before acting.

## R15. Expiry, retention and clean-up

- **Decision**: One daily `TimedJob` in `files_sharing`:
  - pending requests older than the configured days → `expired`, requester told, notifications dismissed, links deleted;
  - pending requests whose item no longer resolves as requestable → closed as expired with reason "item gone";
  - decision links past 7 days → deleted;
  - for no-account and federated requests closed more than 90 days ago: identifier, name, message and stored picture removed (FR-045); type, level, state and timestamps stay for statistics.
- Listeners: `UserDeletedEvent` closes that user's pending requests and removes their rules; `GroupDeletedEvent` removes group rules; node deletion removes rules of that folder.

## R16. Usage statistics

- **Decision**: `AccessRequestStatistics` computes the aggregates of FR-046 from the requests table and exposes them through the existing metrics pattern in `apps/files_sharing/lib/OpenMetrics/`. Internal-link opens and "not found" outcomes are counted in the distributed cache and flushed to app config by the daily job; without a distributed cache that one rate is omitted.
- **Rationale**: The opt-in usage survey app is not part of this repository; its category class would be a follow-up there that calls this service.

## R17. Frontend stack and tests

- **Decision**: Vue 3 with `@nextcloud/vue` 9 and TypeScript, new entry points added to the `files_sharing` block of `vite.config.ts`. Unit tests with Vitest next to the components; PHP unit tests with PHPUnit under `apps/files_sharing/tests/`; end-to-end flows with Playwright under `tests/playwright/e2e/files_sharing/`.
- **Rationale**: These are the versions and locations already used (`package.json`, `vite.config.ts`, `tests/playwright`).

## R18. Delivery

- **Decision**: Recommend an upstream ticket for alignment before implementation, and delivery as a sequence of pull requests following the user-story priorities (see plan, "Delivery slices").
- **Rationale**: `AGENTS.md` asks for a ticket when a change spans several subsystems and for a warning when a pull request approaches several thousand lines; this feature does both.
