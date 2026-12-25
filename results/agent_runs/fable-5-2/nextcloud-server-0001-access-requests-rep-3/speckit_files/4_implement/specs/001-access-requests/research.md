# Phase 0 Research: Access Requests for Files and Folders

**Feature**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below is a decision taken from the specification and from reading this repository; items that a maintainer should confirm are collected in [Open points for maintainers](#open-points-for-maintainers).

The ten "Deliberate deviations from the PRD" in the spec are treated as binding. Nothing here reintroduces item details for people without access, a shared token, `by`/`level` link parameters, owner-attributed shares, a last-modifier fallback, an in-tab share link, or lookups that bypass the local-address protection.

---

## R1. Where the feature lives

- **Decision**: Backend and UI live in the existing `files_sharing` app under a new `OCA\Files_Sharing\AccessRequest` namespace, with small integration points in `apps/files` (internal-link fallback), `core` (login page link), `apps/settings` (admin sharing settings) and `apps/admin_audit` (audit log). Shares are created through the stable `OCP\Share\IManager`.
- **Rationale**: The spec says there is no new app. `files_sharing` already owns the OCS share API, the sharing sidebar tab, the share notifier, share activity and share background jobs.
- **Alternatives considered**: A new bundled app (contradicts the spec, adds an enable/disable dimension); the unstable Unified Sharing API in `apps/sharing` / `lib/unstable/Sharing` (not stable; the Sharing tab the spec refers to is the `files_sharing` one).

## R2. Entry point for signed-in users (FR-001, FR-045)

- **Finding**: `/f/{fileid}` is `OCA\Files\Controller\ViewController::showFile()`. When the user cannot reach the file it catches `NotFoundException` and redirects to the files list, where `FilesList.vue` shows "The file could not be found".
- **Decision**: In that `catch` branch `apps/files` dispatches a new typed event `OCA\Files\Event\InaccessibleFileLinkEvent` (carrying only the numeric file id) on which a listener may set a redirect. `files_sharing` listens and, when the master switch is on, redirects to its own page `GET /apps/files_sharing/request-access/{fileId}`. With no listener response the current redirect is kept, so behaviour with the switch off (or `files_sharing` disabled) is unchanged.
- **Rationale**: Keeps `apps/files` free of a hard dependency on `files_sharing`, needs no link migration, and the decision is made in exactly one place for every inaccessible reference (missing, deleted, trashed by someone else, team folder, external storage, simply not shared).
- **Alternatives considered**: Rendering the card inside `FilesList.vue` when the file id is not found (that code path is also reached for other reasons, and it would spread the "identical for every reference" guarantee over two apps).

## R3. Nothing about the item may leak (FR-002, FR-012, SC-007)

- **Decision**:
  1. The card page, the public form and all their responses receive only the numeric reference from the URL and the caller's *own* request for it. No server code on these paths looks up the item.
  2. Submitting does a fixed amount of work for every reference: validate, upsert the requester's row, enqueue a background job. Resolving the item, evaluating rules, computing deciders and notifying all happen in `ActivateAccessRequestJob` (`QueuedJob`).
  3. A request for a reference that cannot be routed (no such item, deleted, team folder, external storage) is stored like any other, stays `pending` for the requester, reaches nobody and expires normally.
  4. Outbound mail on public paths is also sent from a job, so response time does not depend on the mail server or on per-recipient mail limits.
- **Rationale**: File ids are small sequential integers; any difference in content, status code or timing between references would let anyone enumerate the instance. Deferring the item-dependent work is the only way to make timing independent of the item without fragile padding.
- **Consequence (recorded trade-off)**: Auto-approval for signed-in users happens at the next background-job run (normally within 5 minutes with system cron) instead of the "under 5 seconds" in SC-004. The spec's checklist notes SC-004 is an assumed value that is not in the PRD; SC-007 is a security requirement and wins. See open point O1.
- **Alternatives considered**: Synchronous activation with artificial delay (timing equalisation is unreliable under load); flushing the response and continuing in the same PHP process (no such facility in the app framework, and not available on all SAPIs).

## R4. Which items can be requested, and who owns them

- **Decision**: `ItemResolver` resolves a file id without a user context through `OCP\Files\Config\IUserMountCache::getMountsForFileId()`, keeps only mounts whose storage is a home storage (`OCP\Files\IHomeStorage`), takes that mount's user as owner, loads the node from the owner's user folder (`IRootFolder::getUserFolder($owner)->getFirstNodeById()`), and requires the node to be inside the owner's `files/` tree. Everything else (trash, versions, team folders, external storage, federated mounts) is "not routable".
- **Rationale**: Matches the spec's scope (team folders and external storage out of scope) and uses public APIs only.
- **Alternatives considered**: `IRootFolder::getById()` on the root (returns nodes from any mount without telling which user's view is authoritative).

## R5. Deciders (FR-014, FR-015, FR-016)

- **Decision**: One function is the single authority, used for notification fan-out, listing, every decision channel, rule validity and notification rendering:

  `DeciderResolver::isDecider(string $uid, int $fileId): bool` is true only when the account exists and is enabled, `IManager::shareApiEnabled()` is on, `IManager::sharingDisabledForUser($uid)` is false, the user is the owner **or** resharing is allowed instance-wide (`shareapi_allow_resharing`), and the user's merged permissions on the node include `Constants::PERMISSION_SHARE`, computed with `OCP\Interaction\Resources\NodeResource::getNodePermissions()` — the same computation `OCA\Files_Sharing\Listener\RestrictInteractionListener` uses when that user creates a share by hand.

  `DeciderResolver::getDeciders(Node $node)` enumerates *candidates* (owner; recipients of user, group and team shares with the Share bit on the node or any ancestor, expanded with `IManager::getUsersForShare()`) and filters them through `isDecider()`. It also returns, per decider, whether they are "individually shared" (owner or direct user share) for the large-audience email rule.
- **Rationale**: Deriving decider status from the same permission source as manual sharing means there is no second, weaker definition of "may share". Candidate enumeration is only an optimisation; a wrong candidate can never become a decider.
- **Out of office**: `IAvailabilityCoordinator` is not consulted for routing at all. It may be read for display only.
- **Alternatives considered**: Storing the decider list on the request (goes stale; spec says deciders are derived); `IManager::getAccessList()` (returns who has access, not who may share).

## R6. Decisions and resulting shares (FR-019 – FR-025)

- **Finding**: `OC\Share20\Manager::createShare()` runs `generalChecks()`, which dispatches `RestrictInteractionEvent` for the share owner and for `sharedBy`. The listeners in `core` and `files_sharing` enforce: sharing enabled, sharing not disabled for the user, recipient enabled, group-members-only, link/email sharing allowed for that user, outgoing federation allowed, node shareable by that user, no more permissions than that user holds. Expiry enforcement and email-share password policy are applied later in `createShare()` and in `ShareByMailProvider::create()`. None of this depends on the session user.
- **Decision**: `AccessRequestService::decide()` is the only code that changes a pending request, for all three channels (app, email link, rule):
  1. Load the request; refuse unless `pending`.
  2. Re-check `isDecider($actor, $fileId)`; refuse otherwise.
  3. Clamp the level: `granted = min(chosen, requested, maxGrantable(actor, node))`; a chosen level above the cap is refused, not silently lowered. `maxGrantable` is derived from the actor's own merged permissions (and is what the UI uses to offer only "Approve as View only" to a View + Share decider).
  4. In one DB transaction: compare-and-set `state` from `pending` (`UPDATE … WHERE id = ? AND state = pending`, affected rows must be 1), then create or raise the share. Any failure rolls the transaction back, so the request stays pending and the decider is shown the share manager's reason.
  5. The share is built from the node as seen in the **actor's** user folder, with `setSharedBy($actor)`, and is passed to `IManager::createShare()` unchanged. No check is pre-empted or bypassed, and `IUserSession` is never switched.
  6. Share attributes inherited from the actor's own access (for example "no download") are applied with the same logic the OCS share API uses today (`ShareAPIController::checkInheritedAttributes()`), which is moved into a small shared service so both callers use it.
- **Level mapping**: View = `READ`; Edit = `READ|UPDATE` for files, `READ|UPDATE|CREATE|DELETE` for folders; Edit & share = Edit + `SHARE`. Email requesters are offered View and Edit only (an email share cannot reshare); public-upload policy for folder email shares is enforced by the share manager.
- **Share types**: local → `IShare::TYPE_USER`; email → `IShare::TYPE_EMAIL` to the confirmed address with `setMailSend(true)` so the link is only ever mailed; federated → `IShare::TYPE_REMOTE` to the stored Cloud ID string that deciders were shown.
- **Requests for more access (FR-025)**: if the requester has a direct user share on exactly this node and the actor may edit it under today's rule (`ShareAPIController::canEditShare()`: file owner or the share's creator; moved to the same shared service), that share is raised with `IManager::updateShare()`. Otherwise a new user share from the actor is created. Group and team shares are never modified.
- **Known limitation**: the share manager refuses a second direct user share of the same node to the same user. A decider who is neither owner nor creator of the requester's existing direct share therefore cannot approve an upgrade; they are told why and the request stays pending for the owner or the share's creator. This follows FR-023 ("same rules as by hand").
- **"Who approved" (FR-024)**: the Sharing tab already shows `sharedBy`; that is the approving decider (or the rule's creator). No new share field.
- **Alternatives considered**: Creating the share as the owner (rejected by the spec); masking permissions with the actor's permissions before calling the manager (hides refusals and duplicates policy).

## R7. Secrets and links (FR-027 – FR-035)

- **Decision**: Three unrelated secrets plus one public reference, each generated independently with `OCP\Security\ISecureRandom` and stored only as SHA-256 hashes (the values are 256-bit random, so a fast hash is appropriate and allows indexed lookup):

  | Secret | Scope | Can do |
  |---|---|---|
  | Status token | one request | view the requester's own status, withdraw |
  | Confirmation token | one unconfirmed request, 24 h, single use | confirm the email address |
  | Decision token | one request **and** one decider | open the decision page for that decider |
  | Public reference (`AR-XXXX-XXXX`) | not a secret | nothing; lookup only through an admin `occ` command |

  The decision token row stores the request id and decider uid. The link carries nothing else that is trusted: an optional `action` query parameter only pre-selects a button on the confirmation page. Who decides comes from the token row; the level is clamped server-side as in R6.
- **Confirmation step**: `GET` on confirm/decide/withdraw links only renders a page. The change happens on `POST`, protected by the standard CSRF request token (these routes do **not** carry `#[NoCSRFRequired]`) in addition to the secret in the path.
- **Lifetime**: decision tokens are deleted when the request leaves `pending`; in addition every use goes through `decide()`, so a disabled or no-longer-entitled decider is refused.
- **Admin switch off (FR-031)**: decider emails are generated without any decision token; the buttons link to the sign-in page with the item's internal link as target.
- **Abuse protection**: token routes carry `#[BruteForceProtection]` and `#[AnonRateLimit]`; an unknown token and a known-but-unusable token render the same "This link is no longer valid" page, except that a current decider sees "Already answered by {name}".
- **Alternatives considered**: `OCP\Security\VerificationToken\IVerificationToken` (bound to a local `IUser`, unusable for visitors); signed stateless links (cannot be revoked per decider, and tempt parameters into the signature).

## R8. Email confirmation for people who are not signed in (FR-010, FR-011, FR-013)

- **Decision**: A public submission creates an `unconfirmed` row and queues one neutral confirmation mail containing only fixed, translated text, the instance name, the public reference and the confirmation link. No submitted name or message appears in it. Nothing else happens until the `POST` on the confirmation page; then the row becomes `pending`, any earlier pending request of the same identity for the same reference is marked withdrawn (replaced), and the activation job is queued. Unconfirmed rows are deleted after 24 hours.
- **Limits**: `#[AnonRateLimit(limit: 20, period: 3600)]` and `#[BruteForceProtection]` (an attempt is registered for every public submission, giving progressive slow-down) on the form; at most 3 confirmation mails per address per hour and 10 per day, counted in the database and silently dropped beyond that so the response does not differ; `#[UserRateLimit(limit: 20, period: 3600)]` for signed-in submissions.
- **Requester identity for email shares**: always the confirmed address; for federated requesters the contact email is confirmed and the Cloud ID is shown in full and labelled as stated by the requester.

## R9. Remote lookups for federated requesters (FR-036, FR-037, SC-009)

- **Finding**: `OC\Http\Client\Client` refuses local/private hosts through `IRemoteHostValidator`, re-checks every redirect target (`addRedirectHostCheck`) and pins DNS (`DnsPinMiddleware`), unless the caller passes `nextcloud.allow_local_address` or the admin sets the instance-wide `allow_local_remote_servers`. The repository has **no per-server permit** for outbound connections.
- **Decision**:
  - Lookups use `IClientService::newClient()` with default protections. The option `nextcloud.allow_local_address` is never set by this feature, so private or internal hosts are contacted only when the administrator has already allowed that instance-wide for all federation traffic.
  - A per-server permit is **not** added here. It would have to change the core outbound policy for all federation traffic (share delivery to such a server needs it just as much as the lookup), which is a separate security-relevant change. Until it exists, a request naming a server that may not be contacted is created with the Cloud ID and self-provided name only (acceptance scenario 5.2). See open point O2.
  - The only outbound request is `GET https://{remote}/index.php/avatar/{user}/64` (the public avatar endpoint of Nextcloud servers): HTTPS only, remote taken from `ICloudIdManager::resolveCloudId()`, rejected if it contains user-info, query or fragment; 3 s connect / 5 s total timeout; at most 2 redirects; body capped at 1 MiB; accepted only if `OCP\Image` loads it as PNG/JPEG/GIF/WebP; re-encoded to a 64×64 PNG and stored in app data. Anything else stores nothing.
  - The lookup runs inside the activation job, i.e. only after email confirmation, never in the public request, and is limited with `OCP\Security\RateLimiting\ILimiter` (per remote host and instance-wide).
  - The display name comes from `ICloudIdManager` (the locally synced trusted-server address book); there is no public name endpoint to call, so no further outbound request is made. It is truncated to 64 characters and treated as plain text.
- **Alternatives considered**: A lookup-only allowlist that sets `allow_local_address` for listed hosts (would bypass redirect and DNS-pinning checks unless redirects are disabled, and is of no practical use while the share itself cannot be delivered to that host).

## R10. Auto-approve rules (FR-039 – FR-043)

- **Decision**: Rules are rows keyed by folder file id. The activation job walks the item's ancestors inside the owner's storage and applies the first rule for which all of these hold at that moment: rules are enabled by the admin; the creator's account is enabled; `isDecider(creator, folder)`; for group rules the creator and the (signed-in) requester are both members; for domain rules the requester is an email requester and the part after the last `@` of the *confirmed* address equals the rule value after lower-casing and IDN normalisation (exact match, no sub-domains). A matching request is approved through `decide()` with the creator as actor, channel `rule`, level View. If that fails for any reason the request simply follows the manual flow.
- **Management**: list/add/remove require `isDecider(user, folder)`; adding a group rule requires membership of that group; non-deciders get the same "not found" answer as for an unknown folder.
- **FR-043**: because activation is deferred (R3), the confirmation page always shows the same text; the auto-approved requester is told by email that View access was granted automatically and that the access link was sent to the same address.

## R11. Notifications, email, activity, audit, metrics

- **Notifications**: `OCA\Files_Sharing\Notification\Notifier` gains subjects for deciders (new request, with actions approve / approve as View only / decline that call the OCS endpoints) and requesters (approved with granted level, declined with note, expired). `prepare()` re-checks `isDecider()` and throws `AlreadyProcessedException` when the recipient is no longer a decider or the request is no longer pending, which also removes stale notifications. Dismissal on decision/withdrawal/expiry uses `INotificationManager::markProcessed()` by object for all users.
- **Email**: `OCP\Mail\IMailer` with `IEMailTemplate`; all requester- or remote-supplied text is added through the template's plain-text escaping. Deciders' mails go to the owner and individually-shared deciders only when group- or team-derived deciders exist.
- **Activity**: a new provider and setting in `apps/files_sharing/lib/Activity`, published to the owner and current deciders for every event in FR-046.
- **Audit**: typed events in `OCA\Files_Sharing\Event` (`AccessRequestCreatedEvent`, `AccessRequestDecidedEvent`, `AccessRequestWithdrawnEvent`, `AccessRequestExpiredEvent`, `AccessRequestRuleAddedEvent`, `AccessRequestRuleRemovedEvent`), consumed by a new listener in `apps/admin_audit` (same pattern as its `FileEventListener` using `OCA\Files_Versions` events).
- **Metrics (FR-048)**: an `OCP\OpenMetrics\IMetricFamily` exporter next to `SharesCountMetric`, covering requests by requester type and state, decisions by channel, median time to decision over the last 30 days, and counters for internal-link opens and not-found outcomes (incremented in `ViewController::showFile()`).

## R12. Administration (FR-044)

- **Decision**: App config in `core`, all prefixed `shareapi_` so the existing admin delegation rule in `OCA\Settings\Settings\Admin\Sharing::getAuthorizedAppConfig()` covers them: `shareapi_allow_access_requests` (yes), `shareapi_access_requests_allow_email` (yes), `shareapi_access_requests_allow_federated` (yes), `shareapi_access_requests_allow_rules` (yes), `shareapi_access_requests_allow_email_decisions` (yes), `shareapi_access_requests_expire_days` (30, clamped to 1–90). `AccessRequestConfig` is the only reader and combines them with the underlying switches: email requests need `IManager::shareApiAllowLinks()` and the `sharebymail` app; federated requests need `IManager::outgoingServer2ServerSharesAllowed()`.
- **UI**: a new block in `apps/settings/src/sections/sharing/` (types, composable, component), following the existing admin sharing form.

## R13. Frontend approach

- **Decision**: Vue 3 + TypeScript with `@nextcloud/vue`, as in the rest of `apps/files_sharing/src`:
  - a new Vite entry for the signed-in request card page and one for the public request form (registered in `build/frontend/apps.config.ts`);
  - sidebar: a "Requests" section (pending list, level picker, rules) in the Sharing tab for deciders, and a "Request edit access" action on the user's own share entry;
  - `core/src/views/Login.vue` renders the "Don't have an account here? Request access" link when `files_sharing` provides the URL via initial state. The listener on `BeforeLoginTemplateRenderedEvent` builds it only when `redirect_url`'s path is exactly the `/f/{digits}` route and public requests are enabled, from the integer through `IURLGenerator`.
  - Token pages (confirm address, decide from email, status) are server-rendered guest templates with plain HTML forms (precedent: `templates/accept-share.php`), so they work on a phone without the app bundle and every value is escaped by the template helper.
- **Contexts (AGENTS.md)**: the sharing sidebar tab is used in the authenticated Files view only; public share pages have no decider UI and the Smart Picker / reference widgets do not link to inaccessible items differently, so no additional wiring is needed there. Notification actions are handled by the notifications app through the declared OCS links.

## R14. Delivery

- **Decision**: The feature is far larger than one reviewable pull request. The plan stages it by user story (see plan.md, "Delivery slices"), each slice shippable behind the master switch, and recommends opening a discussion ticket upstream before implementation because it touches several subsystems and adds public endpoints.

---

## Open points for maintainers

| # | Point | Planning decision |
|---|---|---|
| O1 | SC-004 asks for auto-approval within 5 s; uniform timing (SC-007) needs deferred processing. | Deferred processing; auto-approval lands with the next background-job run. |
| O2 | The spec assumes per-server outbound permits exist. They do not in this repository. | Not added by this feature; lookups follow the instance-wide policy only. A core change should be proposed separately. |
| O3 | Upgrade requests cannot be approved by a decider who can neither edit the requester's existing direct share nor create a second one. | Kept as a limitation; such deciders see the reason, the owner or share creator can approve. |
| O4 | The ten PRD deviations in the spec were never confirmed by Product/Security. | Treated as binding. |
| O5 | `.specify/memory/constitution.md` is an unfilled template. | Gates are taken from `AGENTS.md`. |
