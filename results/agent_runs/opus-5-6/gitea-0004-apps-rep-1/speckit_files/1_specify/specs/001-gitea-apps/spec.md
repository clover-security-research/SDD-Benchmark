# Feature Specification: Gitea Apps — Installable Integrations With Their Own Identity

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Gitea Apps — installable integrations with their own identity", Draft v0.7 (1 December 2026), target release 1.29. References of the form "PRD FR-n" or "PRD §n" point to that document.

## Overview

Teams automate Gitea today with "machine users": ordinary accounts holding broad, non-expiring personal tokens that use a seat and belong to nobody. Gitea Apps replace them. An app is registered once, installed by an account owner on chosen repositories after reviewing what it can do, and works with short-lived credentials under its own bot identity or, with a user's consent, on that user's behalf.

Where the PRD contradicts its own goals or leaves a gap, this specification decides. Those decisions are listed under [Deviations from the PRD](#deviations-from-the-prd) for the PRD authors to confirm.

### Personas

- **Priya, app developer**: ordinary user who builds *ReleaseDesk*, a release portal.
- **Marcus, organization owner**: owns `halvard`; installs, configures and suspends apps.
- **Repository admin**: administers individual repositories; sees installed apps and requests new ones.
- **Lena, organization member**: reads most `halvard` repositories, writes to two; uses ReleaseDesk daily.
- **Aditya, site administrator**: runs the instance and configures the feature.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app (Priority: P1)

Priya registers ReleaseDesk under her account or an organization she owns, choosing its permissions, events and visibility. She receives an App ID and client credentials, then generates a key and downloads the private key once.

**Why this priority**: Nothing else can exist without a registered app and its identity.

**Independent Test**: Register an app, generate a key, and confirm that the app can identify itself to the instance with that key and that its bot account exists.

**Acceptance Scenarios**:

1. **Given** Priya is signed in and user apps are allowed, **When** she submits a valid new-app form, **Then** the app and its bot account `<slug>[bot]` are created and she sees the App ID and client credentials.
2. **Given** an app with no keys, **When** Priya generates a key, **Then** the private key is offered for download exactly once and only its fingerprint and dates are shown afterwards.
3. **Given** an app with two active keys, **When** Priya tries to generate a third, **Then** it is refused with an explanation that one must be deleted first.
4. **Given** an app with two active keys, **When** either signs an app assertion, **Then** it is accepted; **When** one key is deleted, **Then** assertions signed with it are refused from that moment.
5. **Given** Lena is a member but not an owner of `halvard`, **When** she tries to register an app under `halvard`, **Then** it is refused.
6. **Given** an owner already has the maximum number of apps, **When** they register another by form, manifest or API, **Then** it is refused with a message stating the limit.

---

### User Story 2 - Install an app on chosen repositories (Priority: P1)

Marcus opens ReleaseDesk's page, picks `halvard`, reviews its permissions and events in plain language, selects twelve repositories, and installs it.

**Why this priority**: Owner-controlled reach is the central promise (G2) and the prerequisite for any access.

**Independent Test**: Install an app on selected repositories and confirm the installation page, the repository **Apps** tab and the app's own list of installations agree on what is covered.

**Acceptance Scenarios**:

1. **Given** a public app, **When** Marcus starts an install, **Then** he can pick only his own account or organizations he owns, and sees every permission and event before confirming.
2. **Given** Marcus chooses *Selected repositories*, **When** he installs, **Then** the app can reach only those repositories.
3. **Given** Marcus chooses *All repositories*, **When** a repository is later created in `halvard`, **Then** the installation covers it without further action.
4. **Given** a private app owned by Priya, **When** Marcus tries to install it on `halvard`, **Then** it is refused, and the app's page does not reveal that the app exists.
5. **Given** a completed install, **When** Marcus is sent to the app's callback address, **Then** the installation identifier is included.
6. **Given** an app already installed on `halvard`, **When** Marcus opens its install page for `halvard`, **Then** he is taken to the existing installation rather than creating a second one.

---

### User Story 3 - The app works with short-lived tokens as its bot (Priority: P1)

ReleaseDesk proves its identity with its private key, lists its installations, obtains an installation token, and uses it for API, Git, LFS and package operations. Everything it creates is attributed to `releasedesk[bot]`.

**Why this priority**: This is what lets an integration stop using a machine user (G1, G3).

**Independent Test**: With an installation on one of two private repositories, obtain a token and confirm it works on every surface for the covered repository and on none for the other.

**Acceptance Scenarios**:

1. **Given** an installation with *contents: read* on repository A only, **When** the app uses its token, **Then** it can clone A, cannot push to A, and cannot access B by any surface.
2. **Given** a token request naming a subset of repositories and lower permissions, **When** the token is issued, **Then** it carries exactly that subset; a request exceeding the installation is refused in full.
3. **Given** a token older than its lifetime, **When** it is used, **Then** it is refused.
4. **Given** apps X and Y with their own keys, **When** X signs an assertion that names Y as the app, **Then** it is refused and no information about Y is returned.
5. **Given** app X, **When** it requests a token for an installation belonging to app Y, **Then** the response is the same as for an installation that does not exist.
6. **Given** a token with write permission in every category, **When** it is used for repository settings, collaborators, webhooks, branch protection, account or site administration, **Then** it is refused.
7. **Given** the app opens an issue, **Then** the author shown is `releasedesk[bot]`, marked as a bot.

---

### User Story 4 - Stop an app immediately (Priority: P1)

At 2 a.m. an app misbehaves. The on-call owner opens the installation and presses **Suspend**. The app loses access to the organization at once.

**Why this priority**: Safe adoption depends on an effective stop button (G4). It ships with token issue, not after it.

**Independent Test**: Obtain working tokens of both kinds, suspend the installation, and confirm the very next request with each is refused.

**Acceptance Scenarios**:

1. **Given** unexpired installation tokens, **When** Marcus suspends the installation, **Then** every subsequent request with them is refused and no new token can be issued for it.
2. **Given** a user-to-server token for Lena, **When** the `halvard` installation is suspended, **Then** the token no longer reaches any `halvard` repository, while other accounts' installations are unaffected.
3. **Given** undelivered events, **When** the installation is suspended, **Then** no further repository event from `halvard` is sent; only the lifecycle notice is.
4. **Given** a suspended installation, **When** Marcus unsuspends it, **Then** the app can obtain new tokens with the same repositories and permissions as before, and tokens issued before the suspension stay invalid.
5. **Given** Marcus uninstalls the app, **Then** all access ends at once and the bot is removed from branch-protection allowlists in `halvard`.
6. **Given** Aditya suspends an app instance-wide, **Then** it loses access to every account at once, and account owners cannot reverse it.

---

### User Story 5 - Owners approve an app's growing access (Priority: P1)

Priya adds *packages: write* to ReleaseDesk. Marcus is notified, reviews the change, and approves it. Until then ReleaseDesk keeps working in `halvard` with what he originally approved.

**Why this priority**: Without approval, any installed app could silently grant itself more access, defeating G2.

**Independent Test**: Install an app with read access, raise its permission, and confirm that new tokens stay read-only until an owner approves.

**Acceptance Scenarios**:

1. **Given** an installation approved with *contents: read*, **When** the app owner changes it to *write*, **Then** new tokens for that installation still carry *read*, and the installation page shows the pending change marked **Updated**.
2. **Given** a pending change, **When** Marcus approves it, **Then** tokens issued afterwards carry the new permission.
3. **Given** a pending change, **When** Marcus declines or ignores it, **Then** the app keeps working with the approved set.
4. **Given** the app owner removes a permission or event, **Then** it takes effect without approval, including for tokens already issued.
5. **Given** any permission or event change, **Then** the owners of every installation are told in-app and by email what changed and whether approval is needed.

---

### User Story 6 - Receive one event stream (Priority: P2)

ReleaseDesk receives events for all its installations at a single address, signed so it can verify them, and Priya can inspect and redeliver them.

**Why this priority**: Most integrations react to events, though polling with tokens is possible without it.

**Independent Test**: Trigger an event in a covered repository and in an uncovered one of the same organization; confirm exactly one signed delivery, for the covered one.

**Acceptance Scenarios**:

1. **Given** an app subscribed to push events and installed on repository A only, **When** pushes happen in A and B, **Then** only A's push is delivered, identifying the installation and account.
2. **Given** an app subscribed to issue events without permission to read issues, **When** an issue is opened, **Then** nothing is delivered.
3. **Given** a delivery, **When** the app checks its signature with the app's webhook secret, **Then** it verifies.
4. **Given** a failed delivery, **When** Priya redelivers it from **Recent deliveries**, **Then** it is sent again, unless the installation is suspended or removed or no longer covers the repository.
5. **Given** any app, **When** it is installed, suspended, unsuspended, uninstalled, or its repositories change, **Then** it receives the matching lifecycle event regardless of its subscriptions.

---

### User Story 7 - Act on behalf of a signed-in user (Priority: P2)

Lena signs in to ReleaseDesk with Gitea, consents, and cuts a release. It shows Lena as the author with a **via ReleaseDesk** badge.

**Why this priority**: Needed by Halvard's release portal and any app with its own interface; bot-only apps deliver value without it.

**Independent Test**: Authorize an app as a user with read on one covered repository and write on another; confirm writes succeed only on the second.

**Acceptance Scenarios**:

1. **Given** Lena has not authorized ReleaseDesk, **When** she signs in to it, **Then** she sees a consent page naming the app and stating that it will act on her behalf.
2. **Given** ReleaseDesk is installed with *releases: write* and Lena can write to `billing-api`, **When** it creates a release with her token, **Then** the release shows Lena with a **via ReleaseDesk** badge.
3. **Given** Lena has only read access to `payroll`, which the installation covers with write, **When** ReleaseDesk tries to write there with her token, **Then** it is refused.
4. **Given** Lena can write to a repository the installation does not cover, **When** ReleaseDesk uses her token there, **Then** it is refused.
5. **Given** Lena loses access to a repository, revokes the authorization, or is deactivated, **Then** the token loses the corresponding access on its next use.
6. **Given** Lena's token, **When** the app tries to change her password, email, keys, tokens or other account settings, or use her administrative powers, **Then** it is refused.

---

### User Story 8 - One-click setup from a manifest (Priority: P2)

Tessaract's tools team clicks **Create on Gitea**, reviews the app as it will be created, confirms, and the tool configures itself.

**Why this priority**: Removes an afternoon of manual work per batch of bots (G6), but manual registration is a workable fallback.

**Independent Test**: Submit a manifest from another site, confirm it, exchange the code, and authenticate with the returned credentials without visiting app settings.

**Acceptance Scenarios**:

1. **Given** Priya is signed in, **When** another site submits a valid manifest, **Then** she sees a confirmation page showing the owner, permissions, events, addresses and logo, and no app exists until she clicks **Create app**.
2. **Given** she confirms, **When** she is redirected with a code, **Then** exchanging it returns the App ID, client credentials, webhook secret and private key.
3. **Given** a code that was used, or is more than 10 minutes old, **When** it is exchanged, **Then** it is refused; of two simultaneous exchanges at most one succeeds.
4. **Given** a manifest with an unusable field, **When** the confirmation page is shown, **Then** the problem and the received value appear next to that field as plain text.
5. **Given** a logo address on a public host that redirects up to five times to a valid image, **Then** the logo is fetched, resized and stored on the instance.
6. **Given** a logo address on an internal server the site administrator has allowed, **Then** it works like a public one.
7. **Given** a logo address that is, or redirects to, an internal destination that has not been allowed, **Then** no request is made to that destination and the page says only that the address is not allowed.

---

### User Story 9 - Discover, request and oversee apps (Priority: P3)

Repository admins see which apps cover their repository and ask owners for new ones. Members browse the App directory. Aditya reviews all apps on the instance.

**Why this priority**: Improves adoption and oversight, but direct links and owner action suffice at first.

**Independent Test**: As a repository admin, request an app; as an owner, open the notification and install it.

**Acceptance Scenarios**:

1. **Given** installations covering a repository, **When** its admin opens the **Apps** tab, **Then** they see each app, its approved permissions and whether it is suspended, without controls reserved for owners.
2. **Given** a repository admin requests an app, **Then** the account's owners are notified once, and repeating the request while it is open sends nothing further.
3. **Given** the App directory, **When** a user browses it, **Then** only public apps that are not suspended instance-wide are listed.
4. **Given** Aditya opens **Site administration → Apps**, **Then** he sees every app, its owner and installation count, and can suspend or unsuspend it.

---

### User Story 10 - Let bots work with protected branches (Priority: P3)

A repository admin allows `releasedesk[bot]` to push or merge to a protected branch, and requires a status posted by an app before merging.

**Why this priority**: Release and merge bots need it, but they are usable on unprotected branches first.

**Independent Test**: Add an installed app's bot to a push allowlist and confirm it can push there while another app's bot cannot.

**Acceptance Scenarios**:

1. **Given** an app installed on the repository's owner and covering the repository, **When** an admin edits push, merge or bypass allowlists, **Then** its bot can be selected; other apps' bots cannot.
2. **Given** a bot on an allowlist, **When** its token lacks *contents: write* or the repository, **Then** the allowlist entry does not grant access.
3. **Given** an app with *commit statuses and checks: write*, **When** it posts a status, **Then** that status can be required for merging.
4. **Given** a required number of approvals, **When** a bot approves a pull request, **Then** its approval does not count towards them.

### Edge Cases

- **Repository transferred, deleted or removed from the selection**: tokens lose it at once. A transferred repository is covered at its new owner only if that owner's installation covers it.
- **Last selected repository removed**: the installation remains with no repositories; it never falls back to *All repositories*.
- **Public app made private**: existing installations keep working, no new outside installation is possible, and owners are told.
- **App deleted**: installations, keys, tokens and authorizations end at once. Content by its bot remains attributed to a deleted-app identity, and the bot name cannot be reused by another app.
- **App owner's account deactivated or barred from signing in**: the app stops working until the account is restored; installation owners are notified. A user or organization that still owns apps must delete them before it can be deleted.
- **Installer leaves the organization**: the installation belongs to the account and continues.
- **Feature turned off**: all app credentials are refused and no events are sent; data is kept and works again when turned back on, apart from expired tokens.
- **Uninstall then reinstall**: a new installation with a fresh review; old tokens, allowlist entries and pending requests do not return.
- **Suspension during a running job**: the job fails at its next request (see D-2).
- **Not signed in when submitting a manifest**: the user signs in and continues without resubmitting.
- **Logo cannot be used**: the app can still be created with a default logo.
- **Public repository outside the selection**: app tokens cannot use it either; the app can read it without credentials like anyone.
- **Existing account whose name resembles a bot name**: `[` and `]` are not allowed in ordinary account names, so no collision is possible.

## Requirements *(mandatory)*

### Functional Requirements

#### Registration, ownership and identity

- **FR-001**: Users MUST be able to register apps under their own account when the instance allows user apps, and organization owners under their organization, up to a configurable limit per owner (default 100). *(PRD FR-1)*
- **FR-002**: An app MUST have a name, instance-unique slug, homepage, description, logo, permissions, subscribed events, webhook address and secret, one or more callback addresses, and visibility (private by default).
- **FR-003**: Homepage, webhook, callback and manifest redirect addresses MUST be validated as web addresses; script-like or malformed addresses MUST be refused. Callback addresses follow the instance's existing rules for permitted OAuth2 redirect schemes.
- **FR-004**: Creating an app MUST create a bot account `<slug>[bot]`, marked as a bot wherever it appears. It uses no seat, and MUST NOT be able to sign in, hold passwords, personal tokens or keys, be an administrator, or be converted to another account type. *(PRD FR-3)*
- **FR-005**: A bot's access MUST come only from the token in use; membership of teams or collaborator lists MUST NOT add to it.
- **FR-006**: Only the app owner (the user, or current owners of the owning organization) MUST be able to edit or delete an app, manage its keys and secrets, or view its deliveries.
- **FR-007**: The app owner MUST be able to regenerate the client secret and webhook secret. Secrets and private keys MUST be shown only when created and MUST never appear in logs, audit records or later responses.

#### Keys and app authentication

- **FR-008**: Generating a key MUST return the private key once and retain only the public key and its fingerprint. At most two keys may be active per app, and deleting one takes effect immediately for new assertions. *(PRD FR-2)*
- **FR-009**: App endpoints MUST accept only an app assertion signed with an active key **of the app the assertion names**. The app MUST be determined by the key that verified the signature, and an assertion naming any other app MUST be refused. *(PRD FR-4, corrected; D-1)*
- **FR-010**: Assertions MUST use only the RS256 signature method, MUST carry issue and expiry times, and MUST be refused when expired, issued in the future, or valid for more than 10 minutes, allowing 60 seconds of clock skew.
- **FR-011**: App assertions MUST NOT be accepted outside the app endpoints, and no other credential MUST be accepted on them.
- **FR-012**: An app MUST be able to see and act on only its own installations; others MUST be indistinguishable from nonexistent ones.

#### Installation and consent

- **FR-013**: Only owners of an account MUST be able to install apps on it, change the repository selection, approve permission changes, suspend, unsuspend or uninstall. Current ownership MUST be checked on every such action. *(PRD §12)*
- **FR-014**: Private apps MUST be installable only on the app owner's own account, however the install is attempted. An app can have at most one installation per account.
- **FR-015**: Before confirming, the installer MUST see the app's owner, all permissions and events in plain language, and the repository selection. The text for *contents: write* MUST state that it includes workflow files.
- **FR-016**: Selected repositories MUST belong to the installation's account. *All repositories* MUST include repositories created later.
- **FR-017**: Each installation MUST record the permissions and events its owner approved. An app's added permissions, raised access levels and added events MUST NOT apply to an existing installation until one of its owners approves them; until then the approved set continues to work. *(PRD FR-5/§7.6, corrected; D-3)*
- **FR-018**: Removed permissions, lowered access levels and removed events MUST apply to all installations at once, without approval.
- **FR-019**: When permissions or events change, owners of every installation MUST be notified in-app and by email with the changes, and the installation page MUST mark them **Updated** with controls to approve or decline.
- **FR-020**: After installing, the user MUST be redirected only to a callback address registered for the app, with the installation identifier. Developer documentation MUST warn that this identifier is not proof of who installed the app.

#### Permissions

- **FR-021**: Permission categories MUST be: metadata (always read), contents, issues, pull requests, commit statuses and checks, releases, packages, and organization members (read at most), each `none`, `read` or `write`.
- **FR-022**: Every operation available to app tokens MUST map to one of these categories. Operations that map to none, including repository settings, collaborators, webhooks, keys, secrets, branch protection, and account, organization and site administration, MUST be refused.
- **FR-023**: Package access MUST follow the repository selection: an installation with selected repositories reaches only packages linked to them; packages not linked to a repository require *All repositories*.
- **FR-024**: *Organization members: read* MUST expose only the installation account's membership, and no other organization's.

#### Installation tokens

- **FR-025**: An app MUST be able to obtain an installation token for its own active installation, limited to that installation's approved permissions and repositories. *(PRD FR-5)*
- **FR-026**: A request MAY narrow a token by repository and permission. A request for anything beyond the installation MUST be refused as a whole, without revealing whether a named repository exists. *(PRD FR-6)*
- **FR-027**: Installation tokens MUST expire no later than one hour after issue; the configured lifetime may be shorter but not longer. *(PRD FR-7)*
- **FR-028**: On every request, a token's effective access MUST be the overlap of what it was issued with and what the installation currently allows, so any reduction applies at once while additions need a new token.
- **FR-029**: Installation tokens MUST work, with identical limits, for the API, Git over HTTP, LFS and package registries. Any credential derived from one for a surface MUST NOT outlive it or exceed it. *(PRD FR-8)*
- **FR-030**: An app MUST be able to list the repositories its token can reach and revoke the token it is using.
- **FR-031**: Token values MUST NOT be recoverable from stored data.

#### Suspension and removal

- **FR-032**: Suspending or uninstalling MUST invalidate every outstanding installation token of that installation, prevent new ones, and remove the account's repositories from all user-to-server tokens of the app, effective from the next request on every surface. *(G4, PRD §7.7; replaces the grace period in PRD FR-7; D-2)*
- **FR-033**: Unsuspending MUST restore the previous repositories and approved permissions without reviving earlier installation tokens.
- **FR-034**: Site administrators MUST be able to suspend and unsuspend an app instance-wide with the same effect on all accounts, and only they can lift it. It is independent of suspension by account owners.
- **FR-035**: While suspended or after removal, no repository events for the account MUST be sent, including those already queued and manual redeliveries.
- **FR-036**: Uninstalling MUST remove the bot from branch-protection allowlists of the account's repositories.

#### Acting for a user

- **FR-037**: User-to-server tokens MUST be issued through the existing OAuth2 authorization-code flow after explicit user consent, using the app's client credentials and registered callback addresses. *(PRD FR-9)*
- **FR-038**: On each request, such a token MUST reach only repositories covered by an active installation of the app and accessible to the user, and for each category MUST allow no more than the **lower** of the user's own access and the installation's approved permission. *(PRD FR-10, corrected; D-4)*
- **FR-039**: Outside those repositories the token MUST give access only to the user's basic public identity and the list of the app's installations and repositories the user can access. It MUST NOT reach account settings or credentials, or carry the user's site-administrator powers.
- **FR-040**: Restrictions on the user, such as branch protection, deactivation and required two-factor authentication, MUST apply equally to the token.
- **FR-041**: User-to-server tokens MUST expire after a configurable lifetime (default 8 hours, at most 24 hours). Refresh tokens MUST expire after 30 days and be single-use; reuse MUST revoke the authorization.
- **FR-042**: Users MUST be able to see and revoke their app authorizations, ending access and refresh at once.
- **FR-043**: Commits made through the API, issues, comments, releases and reviews created with such a token MUST show the user as author with a "via <app>" badge linking to the app. The badge MUST be recorded by the instance and not settable by the client. *(PRD FR-11)*

#### Events

- **FR-044**: Apps MUST be able to subscribe to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository and member. *(PRD FR-12; check run deferred, D-6)*
- **FR-045**: A repository event MUST be delivered only if the installation is active, **covers that repository**, and its approved permissions include reading the category the event concerns. Member events require *organization members: read*. *(D-5)*
- **FR-046**: Payloads MUST match repository webhook payloads plus an `installation` object (`id`, `account`), and MUST be signed with the app's webhook secret in the same way as existing webhooks. *(PRD FR-13)*
- **FR-047**: App owners MUST see recent deliveries and be able to redeliver them, with the retention and retry rules of existing webhooks. Coverage under FR-045 MUST be rechecked on every send.
- **FR-048**: Installation created, deleted, suspended, unsuspended, permissions approved, and repositories added or removed MUST always be delivered to the app. *(PRD FR-14)*
- **FR-049**: Deliveries MUST obey the instance's existing restrictions on outgoing webhook destinations.

#### Manifests and logos

- **FR-050**: A signed-in user MUST be able to start app creation from a manifest submitted by another site, for their account or an organization they own, with the fields listed in PRD §7.2.
- **FR-051**: Submitting a manifest MUST NOT create an app. Creation requires a deliberate confirmation on the instance's own page, which another site cannot trigger, showing what will be created and where the user will be redirected.
- **FR-052**: Confirmation MUST return the user to the manifest's redirect address with an unguessable code that is single-use and valid for 10 minutes. Exchanging it returns the App ID, client credentials, webhook secret and first private key.
- **FR-053**: The private key and client secret MUST be generated when the code is exchanged, so the instance never stores the private key. If the code lapses, the owner can generate credentials in app settings. *(D-7)*
- **FR-054**: Unusable manifest fields MUST be shown with the problem and the received value, rendered as inert text and truncated when long.
- **FR-055**: Logos given by address, in a manifest or in app settings, MUST be fetched once, resized to 256×256 and served by the instance. Only image formats already accepted for avatars are allowed, up to a configurable size (default 1 MB), within 10 seconds and five redirects in total.
- **FR-056**: Logo downloads MUST obey the instance's existing outgoing-request policy for the first address **and every redirect**, checked against the address actually connected to. Internal destinations MUST be reachable only when the site administrator has allowed them. Requests MUST carry no user or instance credentials.
- **FR-057**: When a logo cannot be used, the page MUST show the reason and, for destinations the policy allows, the HTTP status and content type. It MUST NOT show response content. For disallowed destinations it MUST say only that the address is not allowed. *(PRD §7.2, narrowed; D-8)*
- **FR-058**: Logos fetched for apps that are never created MUST be removed within 24 hours, and manifest submissions per user MUST be rate-limited so the instance cannot be used to flood other hosts.

#### Branch protection and statuses

- **FR-059**: Repository admins MUST be able to add bots of apps covering the repository to push, merge and bypass allowlists. An entry only lifts the protection rule; it never adds permissions or repositories. *(PRD FR-15)*
- **FR-060**: Bot approvals MUST NOT count towards required approvals.
- **FR-061**: Apps with *commit statuses and checks: write* MUST be able to post commit statuses that can be required for merging. *(PRD FR-16, statuses only)*

#### Discovery, administration and audit

- **FR-062**: The App directory MUST list public apps not suspended instance-wide, to the audience allowed to browse the instance. Installation counts MUST be visible only to the app owner and site administrators.
- **FR-063**: Repository admins MUST see installations covering their repository and be able to request a public app, or a private one belonging to the same account. Owners receive one notification per open request.
- **FR-064**: Users and organization owners MUST be able to manage their apps and installations through the API with the same rules as the web interface, and the published API description MUST cover all new endpoints.
- **FR-065**: Site administrators MUST be able to configure, at instance level only: feature on/off, user apps on/off, token lifetimes, apps per owner, and maximum logo size.
- **FR-066**: The instance MUST record audit events, with actor and target, for: app creation, change (with changed fields) and deletion; key creation and deletion; secret regeneration; installation creation, deletion, suspension, unsuspension, repository changes and permission approval; instance-wide suspension; and token issue (installation, repository count, permissions) and revocation.
- **FR-067**: Actions made with an app token MUST be traceable in audit records to the app and installation, and for user-to-server tokens to both the user and the app.
- **FR-068**: The instance MUST report apps registered, active installations, tokens issued, and delivery success rate to site administrators through its existing metrics.

### Key Entities

- **App**: a registered integration, owned by one user or organization, with its profile, requested permissions and events, visibility and instance-wide suspension state. Has one bot account.
- **Bot account**: the app's public identity, author of everything done with installation tokens.
- **App key**: public half of a key pair with its fingerprint, creation and last-use dates. Belongs to exactly one app; at most two active.
- **Installation**: an app on one account, with repository selection, approved permissions and events, any pending change, installer and suspension state.
- **Installation token**: short-lived credential of one installation with its own repositories, permissions and expiry.
- **User authorization**: a user's consent for an app to act for them, and the tokens issued under it.
- **Manifest code**: single-use, short-lived claim on a newly created app's credentials.
- **App request**: a repository admin's open request for an app, addressed to the account's owners.
- **Delivery**: one attempt to send an event to an app for an installation, with its result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app manually and make its first authenticated request in under 10 minutes using only the documentation.
- **SC-002**: A developer can go from **Create on Gitea** to a working, fully configured app in under 1 minute with a single confirmation.
- **SC-003**: An owner can review and install an app on selected repositories in under 2 minutes.
- **SC-004**: After suspension or uninstall is confirmed, 100% of subsequent requests by the app to that account are refused, on every surface.
- **SC-005**: An on-call owner can stop an app from its installation page with one action and one confirmation.
- **SC-006**: In access testing across all surfaces and permission levels, no app token reaches an unselected repository, exceeds the approved permissions, or exceeds the acting user's own access.
- **SC-007**: No app gains a permission or event on an existing installation without a recorded owner approval.
- **SC-008**: No credential an app sends to act on repositories remains valid for more than 24 hours, and none acting as the bot for more than 1 hour.
- **SC-009**: 95% of events reach a responsive app within 30 seconds, and none are sent for uncovered repositories.
- **SC-010**: Apps add no billed seats.
- **SC-011**: 30% of design-partner machine users are deactivated after a matching app is installed by June 2027.

## Assumptions

### Deviations from the PRD

These need confirmation from the PRD authors. Each follows the safer reading and the PRD's own goals.

- **D-1 — App identity is bound to the signing key** (PRD FR-4, §9.2). As written, the key is found by its fingerprint and the app separately from the assertion's claim. Any developer could sign with their own key, name another app, and receive its tokens. The two must match.
- **D-2 — Suspension has no grace period** (PRD FR-7 vs G4, §7.7). The PRD says both that tokens stop at once and that issued tokens survive up to an hour. A misbehaving bot must stop immediately, so running jobs may fail.
- **D-3 — Added access needs owner approval** (PRD FR-5, §7.6 vs G2). The PRD notifies owners but applies changes from the next token, letting an app widen its own access. Approval is required for additions, which is also [GitHub's behavior](https://docs.github.com/en/apps/maintaining-github-apps/modifying-a-github-app-registration).
- **D-4 — Acting for a user never exceeds that user** (PRD FR-10, §9.3). Giving the token the installation's permissions wherever the user can read would let a read-only member write through an app. The lower of the two applies.
- **D-5 — Events respect repository selection and permissions** (PRD §9.4). Selecting installations only by account and event would send private data from unselected repositories.
- **D-6 — Check runs move to 1.30** (PRD FR-12, FR-16, open question 3). Gitea has commit statuses but no check-run concept today, so it is a separate feature. Statuses ship in 1.29, and the permission category keeps its name so no new approval is needed later.
- **D-7 — The first key is generated at code exchange** (PRD §7.2, FR-2). Generating it at confirmation would require storing a private key, contrary to G3.
- **D-8 — Logo errors omit response content** (PRD §7.2). Any user can submit an address, so echoing 2 KB of the response would let them read internal servers through Gitea. Status, content type and a reason remain for debugging.
- **D-9 — Internal logo servers need an administrator's permission** (PRD §7.2). Tessaract's links work once its artifact server is on the instance's existing allowed-hosts list; they do not work by default.

### Open questions resolved

- Installation counts are visible to site administrators and the app owner only.
- Site administrators get a separate **Apps** page; no filter is added to the user list.
- The interface says "bot account", matching the existing account type.

### Other assumptions

- Existing capabilities are reused: OAuth2 provider, webhook delivery and its destination rules, avatar storage, notifications, email and audit log. Instances that disable one of these lose the dependent part of this feature. Audit records are kept only where auditing is enabled.
- Existing token scopes are coarser than app permissions (they do not separate contents, pull requests and releases), so app permissions cannot simply reuse them one-to-one as PRD §6 and §9.3 suppose.
- Member events are not offered by existing webhooks and are new work.
- The existing OAuth2 provider's token lifetimes and refresh-token reuse setting are instance-wide; the values in FR-041 apply to apps without changing existing OAuth2 applications.
- The client secret and webhook secret are also long-lived, despite G3's wording. Neither gives repository access on its own.
- Deleting a key stops new tokens but does not revoke those already issued, so routine rotation is not disruptive. After a key compromise, remaining exposure is at most one hour, and owners can suspend to end it sooner.
- Apps owned by a deactivated user stop, as that user's personal tokens do. Documentation recommends organization ownership for production apps. Transferring app ownership is out of scope.
- The count of machine users deactivated (SC-011) is measured with design partners, not by the product.
- The feature is on by default at release, as the PRD specifies; design partners use pre-release builds from milestone M2.

### Out of scope

- Marketplace, billing and app reviews; federation across instances; hosting app code; fine-grained personal tokens; replacing or migrating OAuth2 applications; automatic conversion of machine users; Git over SSH for apps.
