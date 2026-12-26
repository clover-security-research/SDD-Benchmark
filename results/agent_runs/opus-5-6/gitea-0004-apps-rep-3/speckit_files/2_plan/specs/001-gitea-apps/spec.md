# Feature Specification: Gitea Apps

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: PRD "Gitea Apps — installable integrations with their own identity", Draft v0.7, 1 December 2026 (target release 1.29). References such as "PRD FR-7" point to that document; plain `FR-0xx` numbers belong to this specification.

## Overview

Teams automate Gitea today with "machine users": ordinary accounts holding long-lived, broadly scoped personal tokens that belong to nobody. Gitea Apps replace them. An app is registered once, reviewed and installed by the owner of each account it should work on, authenticates with its own key, works through short-lived tokens as its own bot account, can act for a user who authorizes it, and receives one event stream for all its installations.

The PRD contradicts itself in a few places, mostly where a detailed requirement weakens a goal. This specification resolves each one; see [Decisions that change or resolve the PRD](#decisions-that-change-or-resolve-the-prd).

**Personas**: Priya (app developer), Marcus (owner of the `halvard` organization), repository admins, Lena (member of `halvard`: read access to most repositories, write access to two), Aditya (site administrator).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app and manage its keys (Priority: P1)

Priya registers ReleaseDesk under her account, or under an organization she owns, choosing its permissions, events and visibility. She receives the App ID and client credentials, generates a key and downloads the private key once.

**Why this priority**: Nothing else exists without a registered app that has its own identity.

**Independent Test**: Register an app, generate a key, and call the "authenticated app" endpoint with a request signed by that key.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** she submits a valid app form, **Then** the app and its bot account `<slug>[bot]` are created and the App ID and client credentials are shown.
2. **Given** an app with one active key, **When** a second key is generated, **Then** its private key is offered once and cannot be retrieved again, and both keys work; a third key is refused until one is deleted.
3. **Given** an app key, **When** it is deleted, **Then** the next request signed with it is refused, and installation tokens obtained with it stop working.
4. **Given** apps A and B, **When** a request names app A as issuer but is signed with app B's key, **Then** it is refused, whatever key identifier it carries.
5. **Given** an organization member who is not an owner, **When** they try to register or edit an app under the organization, **Then** they are refused.
6. **Given** a bot account, **When** anyone attempts to sign in as it, **Then** sign-in fails, and it is not counted as a seat.

---

### User Story 2 - Install an app on chosen repositories (Priority: P1)

Marcus opens an app's page, reviews in plain language what it may do and receive, and installs it on `halvard` for all repositories or only the ones he selects.

**Why this priority**: Owner consent and repository choice are the core of the trust model.

**Independent Test**: Install an app on two of five repositories and confirm the installation shows exactly the reviewed permissions, events and repositories.

**Acceptance Scenarios**:

1. **Given** a public app, **When** Marcus chooses `halvard`, selects twelve repositories and confirms, **Then** the installation covers exactly those twelve and he is redirected to the app's registered callback URL with `installation_id`.
2. **Given** an "All repositories" installation, **When** a repository is created in or transferred into the account, **Then** it is covered; **When** one is transferred out, **Then** it is no longer covered.
3. **Given** a private app, **When** someone tries to install it on an account other than the app owner's, **Then** it is refused, and people who cannot install it do not learn that it exists.
4. **Given** an app already installed on an account, **When** an owner opens the install page for that account, **Then** they are taken to the existing installation instead of creating a second one.
5. **Given** a user who does not own `halvard`, **When** they attempt to install, change, suspend or uninstall an app there, **Then** they are refused.

---

### User Story 3 - Work with short-lived installation tokens (Priority: P1)

ReleaseDesk signs a short request with its private key, obtains a one-hour token for one installation, and uses it for the API, Git over HTTP, LFS and packages as `releasedesk[bot]`.

**Why this priority**: This is what replaces machine-user tokens; stories 1–4 together form the minimum viable product.

**Independent Test**: Issue a token for a selected-repositories installation and exercise every surface against a covered and an uncovered repository.

**Acceptance Scenarios**:

1. **Given** an installation with *releases: write* and *contents: read*, **When** the app uses its token on a covered repository, **Then** it can create a release and clone, the bot is shown as author, and pushing is refused.
2. **Given** the same token, **When** it is used on an uncovered repository, including a public one, **Then** access is refused and the repository does not appear in lists or search results.
3. **Given** a token request naming a subset of repositories and permissions, **When** it is issued, **Then** the token has only that subset; a request exceeding the installation is refused rather than silently reduced.
4. **Given** a token, **When** one hour has passed or the app has revoked it, **Then** it is refused everywhere.
5. **Given** app A, **When** it requests a token for an installation of app B, **Then** the response is the same as for an installation that does not exist.

---

### User Story 4 - Stop an app immediately (Priority: P1)

At 2 a.m. an on-call owner presses **Suspend**. The app loses access to the account and stops receiving its events at once. Aditya can do the same for the whole instance.

**Why this priority**: Owners will not trust an integration they cannot stop.

**Independent Test**: Hold valid installation and user-to-server tokens, suspend the installation, and confirm the next request with each is refused.

**Acceptance Scenarios**:

1. **Given** unexpired installation tokens, **When** the installation is suspended or uninstalled, **Then** the next request using any of them is refused and no new token can be issued.
2. **Given** a user-to-server token, **When** the installation is suspended, **Then** the token no longer reaches that account's repositories but still works for the app's other active installations.
3. **Given** events queued but not yet sent, **When** the installation is suspended, **Then** they are not sent.
4. **Given** a suspended installation, **When** it is unsuspended, **Then** the app can request new tokens; tokens issued before the suspension stay unusable and events missed in between are not sent.
5. **Given** an app misbehaving across accounts, **When** Aditya suspends it instance-wide, **Then** its signed requests, installation tokens, user-to-server tokens, sign-in flow and events all stop, and account owners cannot lift that suspension.
6. **Given** an installation, **When** an owner removes a repository from the selection, **Then** existing tokens lose that repository on the next request.

---

### User Story 5 - Act on behalf of a signed-in user (Priority: P2)

Lena signs in to ReleaseDesk with Gitea and approves it once. She then cuts a release from the portal, and Gitea shows her as author "via ReleaseDesk".

**Why this priority**: The main request of a design partner, but automation without a user delivers value first.

**Independent Test**: Authorize an app as a user with mixed read and write access and compare what the token can do with what the user and the installation each allow.

**Acceptance Scenarios**:

1. **Given** Lena can write to `halvard/billing-api` and the installation has *contents: write* and *releases: write*, **When** she cuts a release through ReleaseDesk, **Then** the tag and release are created with Lena as author and a "via ReleaseDesk" badge.
2. **Given** Lena can only read `halvard/payroll` and the installation has *contents: write*, **When** ReleaseDesk tries to write there with her token, **Then** it is refused.
3. **Given** Lena can write to a repository but the installation grants only read, **When** the app writes with her token, **Then** it is refused.
4. **Given** a repository Lena can read that no active installation of the app covers, **When** the app requests it with her token, **Then** it is refused.
5. **Given** a site administrator authorizes an app, **When** the app uses the token, **Then** it gains no administrative access and no repositories the administrator reaches only through being an administrator.
6. **Given** Lena revokes the authorization, loses access to a repository or is deactivated, **When** the app next uses her token, **Then** the change is already in effect.

---

### User Story 6 - Receive events from all installations (Priority: P2)

ReleaseDesk configures one webhook and receives signed events from every account that installed it, only for repositories and data those accounts agreed to share.

**Why this priority**: Most integrations are event-driven, but polling with tokens works meanwhile.

**Independent Test**: Install on selected repositories, trigger events in covered and uncovered repositories, and inspect what arrives.

**Acceptance Scenarios**:

1. **Given** an app subscribed to push events, **When** someone pushes to a covered repository, **Then** one signed delivery arrives containing the installation's `id` and `account`.
2. **Given** a selected-repositories installation, **When** an event happens in another repository of the same account, **Then** nothing is delivered.
3. **Given** an app without *issues: read*, **When** it attempts to subscribe to issue events, **Then** the form explains which permission is required.
4. **Given** a failed delivery, **When** the app owner redelivers it from **Recent deliveries**, **Then** it is sent again, provided the installation is active and still covers the repository.

---

### User Story 7 - Change an app with owner consent (Priority: P2)

Priya adds a permission as ReleaseDesk grows. Marcus is notified, sees exactly what changed and approves it. Until then the installation keeps working with what he already approved.

**Why this priority**: Without it, approval at install time could be bypassed later.

**Independent Test**: Install a read-only app, add a write permission, and confirm new tokens stay read-only until the owner approves.

**Acceptance Scenarios**:

1. **Given** an installation with *contents: read*, **When** the app is changed to *contents: write*, **Then** owners are notified in-app and by email, the line is marked **Updated**, and tokens keep *contents: read* until an owner approves.
2. **Given** a pending request, **When** an owner declines or ignores it, **Then** the installation continues unchanged.
3. **Given** an app that drops a permission or event, **When** the change is saved, **Then** no approval is needed, new tokens lack the permission, and the event is no longer delivered.

---

### User Story 8 - Create an app from a manifest (Priority: P2)

Priya clicks **Create on Gitea** on her website, checks the confirmation page and clicks **Create app**. Her website receives the credentials by exchanging a one-time code.

**Why this priority**: Saves significant time for teams with many bots; manual registration covers the need until then.

**Independent Test**: Submit a manifest from another website, confirm, exchange the code, and authenticate with the returned key.

**Acceptance Scenarios**:

1. **Given** a valid manifest posted from another website, **When** the page opens, **Then** Priya sees the app as it will be created, including owner, permissions, webhook, callback and redirect addresses, and nothing has been created yet.
2. **Given** the confirmation page, **When** she clicks **Create app**, **Then** the app and its first key are created and she is redirected to the manifest's `redirect_url` with a code.
3. **Given** a code, **When** it is exchanged within 10 minutes, **Then** the App ID, client credentials, webhook secret and private key are returned once; a second, concurrent or late exchange fails.
4. **Given** a logo on an internal server that the site administrator has allowed, **When** the manifest is submitted, **Then** the logo is fetched, following up to five redirects, and stored on the instance.
5. **Given** a logo address, or a redirect target, on an internal address that is not allowed, **When** the manifest is submitted, **Then** no request is made to it and the page says the address is not allowed on this instance.
6. **Given** a field that cannot be used, **When** the page is shown, **Then** the problem and the received value appear next to that field.

---

### User Story 9 - See and request apps on a repository (Priority: P3)

A repository admin sees which installed apps cover the repository and asks the account owners to install another.

**Why this priority**: Improves transparency; owners can already install directly.

**Independent Test**: As a repository admin, view the **Apps** tab and submit a request; confirm owners are notified.

**Acceptance Scenarios**:

1. **Given** a covered repository, **When** its admin opens **Apps** in repository settings, **Then** the installations covering it and their permissions are listed.
2. **Given** a repository admin who is not an owner, **When** they request an app, **Then** owners are notified and nothing is installed until an owner does so.
3. **Given** an identical request already pending, **When** it is repeated, **Then** owners are not notified again.

---

### User Story 10 - Let bots work with protected branches and required statuses (Priority: P3)

A repository admin adds `releasedesk[bot]` to a branch's push, merge or bypass allowlist, and requires a status the app posts.

**Why this priority**: Needed by release and merge bots; other integrations work without it.

**Independent Test**: Add a bot to an allowlist, push with its token, then uninstall the app and confirm the entry has no effect.

**Acceptance Scenarios**:

1. **Given** an app covering the repository with *contents: write*, **When** its bot is on the push allowlist, **Then** it can push to the protected branch.
2. **Given** an allowlisted bot whose token lacks *contents: write* or does not include the repository, **When** it pushes or merges, **Then** it is refused.
3. **Given** an app with *commit statuses: write*, **When** it posts a status, **Then** the status can be selected and enforced as a required check.
4. **Given** an app that does not cover the repository, **When** an admin searches for accounts to allowlist, **Then** its bot is not offered and cannot be added.

---

### User Story 11 - Administer apps on the instance (Priority: P3)

Aditya sees all apps with their owners and installation counts, suspends an app, and configures who may register apps.

**Why this priority**: Instance-wide suspension is delivered with story 4; the rest is oversight.

**Independent Test**: Turn off user registration and confirm existing apps work while new personal apps are refused.

**Acceptance Scenarios**:

1. **Given** user-owned apps are disabled, **When** an ordinary user tries to register one, **Then** it is refused; organization owners can still register apps under organizations.
2. **Given** Gitea Apps are turned off, **When** any app credential is used, **Then** it is refused and no events are sent; turning them on again restores existing apps and installations.

### Edge Cases

- **Key rotation**: both keys work during the overlap. Deleting a key also ends the tokens obtained with it, so developers switch to the new key first.
- **Repository deleted, transferred or renamed**: deletion or transfer removes it from the old account's selection and existing tokens; renaming has no effect. Moving it back does not restore a removed selection.
- **Selection becomes empty**: the installation remains and reaches no repositories. It never falls back to "All repositories".
- **App made private after being installed elsewhere**: existing installations continue; new ones on other accounts are refused.
- **App deleted**: installations, keys, tokens, user authorizations and pending codes end immediately. Existing content stays attributed to the bot, and the slug is not reused.
- **The app's owner is deactivated**: the app keeps working so production does not break, but installation pages and the admin list flag it. An account that still owns apps cannot be deleted until they are deleted.
- **The person who installed an app leaves**: the installation belongs to the account and is unaffected.
- **Lowering the app limit** below the current count blocks new apps only.
- **A request is already running when an app is suspended**: it may finish; every later request is refused. A long clone may therefore complete.
- **Event loops**: an app receives events caused by its own actions. The sender is in the payload, so the app can ignore them.
- **Manifest submitted while signed out**, or when the browser withholds the session on a cross-site submission: the user can sign in and continue without resubmitting.
- **Logo unavailable, too large, too slow or not an image**: the app can still be created without it.
- **Manifest code never exchanged**: the held private key is erased and the key removed from the app; the owner can generate another.
- **Packages without a repository**: only reachable as described in FR-026.

## Requirements *(mandatory)*

### Functional Requirements

#### Registration, identity and keys

- **FR-001**: Users MUST be able to register, edit and delete apps under their own account when the instance permits it; organization owners MUST be able to do so under their organizations. The number of apps per owner MUST be limited (default 100). *(PRD FR-1)*
- **FR-002**: An app MUST have a name, unique slug, homepage, description, logo, permissions, subscribed events, webhook URL, secret and active state, one or more callback URLs, and visibility (private or public). The slug MUST NOT change after creation. *(PRD FR-3)*
- **FR-003**: Creating an app MUST create a bot account named `<slug>[bot]` that cannot sign in, cannot hold a password, personal tokens or SSH keys, uses no seat and is recognizable as a bot wherever shown. The name MUST NOT collide with an existing or built-in account.
- **FR-004**: Bot accounts MUST NOT gain access through team membership, collaboration, repository ownership or administrator status; their only access is that of the installation token in use.
- **FR-005**: App owners MUST be able to generate keys; the private key is shown once and not retained, except as FR-047 allows. Each key's fingerprint is displayed. At most two keys may be active. *(PRD FR-2)*
- **FR-006**: Deleting a key MUST immediately invalidate it and every installation token obtained with it.
- **FR-007**: App owners MUST be able to replace the client secret and the webhook secret. The client secret is shown only when created. All stored secrets MUST be protected at rest and never appear in logs, audit records or delivery history.

#### App authentication

- **FR-008**: App endpoints MUST accept only requests signed with an app key, and such signatures MUST NOT be accepted anywhere else. *(PRD FR-4)*
- **FR-009**: The signing key MUST belong to the app named as issuer. Any mismatch between issuer and key owner MUST be refused.
- **FR-010**: Only RS256 signatures MUST be accepted. A signed request MUST carry an issue and an expiry time, be valid for at most 10 minutes, be neither expired nor issued in the future (60 seconds of clock difference tolerated), and name a known key.
- **FR-011**: An app MUST only be able to see and request tokens for its own installations; others MUST be indistinguishable from nonexistent ones.

#### Installation and consent

- **FR-012**: Only owners of an account MUST be able to install an app there, approve its changes, change its repository selection, suspend, unsuspend or uninstall it. This applies to organizations and to personal accounts.
- **FR-013**: Public apps MUST be installable on any account; private apps only on the app owner's account. An app has at most one installation per account.
- **FR-014**: Before installation, the owner MUST see the app's owner, permissions and events in plain language and choose all or selected repositories. Write access to contents MUST be described as including workflow files.
- **FR-015**: Each installation MUST record the permissions and events its owner approved. An installation MUST never exceed what was approved, even if the app later asks for more.
- **FR-016**: When an app adds or raises a permission or adds an event, the addition MUST remain inactive for each existing installation until an owner approves it. Removals and reductions MUST apply without approval.
- **FR-017**: When permissions or events change, owners of every affected installation MUST be notified in-app and by email with the differences, and the changed lines MUST be marked **Updated** until reviewed. *(PRD 7.6)*
- **FR-018**: After installation the user MUST be redirected only to a callback URL registered for the app; if none exists, to the installation page.
- **FR-019**: An app directory MUST list public apps to signed-in users with their owner. Private apps MUST be visible only to their owner, owners of accounts where they are installed, repository admins for installations covering their repository, and site admins.
- **FR-020**: Repository admins MUST be able to see installations covering their repository and request an app from the account's owners. A request MUST NOT grant any access.

#### Permissions and tokens

- **FR-021**: Permission categories MUST be metadata (always read), contents, issues, pull requests, commit statuses, releases, packages and organization members (none or read). Every category other than metadata defaults to none.
- **FR-022**: Any operation not covered by a category MUST be refused to installation and user-to-server tokens. This includes repository and organization settings, collaborators, teams, webhooks, deploy keys, secrets, branch protection, user account settings, credentials, app and installation management, and site administration.
- **FR-023**: An installation token MUST carry the installation's approved permissions, limited to what the app still requests, for the covered repositories at issue time. The app MAY narrow repositories and permissions; a request for more MUST be refused. *(PRD FR-5, FR-6)*
- **FR-024**: Installation tokens MUST expire at most one hour after issue, and apps MUST be able to revoke the token they are using.
- **FR-025**: Installation tokens MUST work for the REST API, Git over HTTP, LFS and packages. Every surface, including lists, search and activity, MUST apply the token's repositories and permissions, with no additional access to public or internal content outside the installation. *(PRD FR-8)*
- **FR-026**: A package linked to a repository MUST follow that repository's coverage. Packages not linked to a repository, and publishing new packages, MUST require an "All repositories" installation and a token not narrowed by repository. The token must also have the packages permission.
- **FR-027**: Merging a pull request MUST require write on both contents and pull requests. Creating a release MAY create its tag with *releases: write*; other changes to tags, branches or files require *contents: write*. Branch and tag protection always apply.
- **FR-028**: Installation tokens MUST be stored so that the original value cannot be recovered.

#### Suspension and removal

- **FR-029**: Suspending or uninstalling MUST take effect from the next request on every surface: installation tokens are refused, no new ones are issued, user-to-server tokens no longer reach the account, and queued events are not sent. *(Goal G4; replaces the second sentence of PRD FR-7)*
- **FR-030**: Unsuspending MUST restore the installation with its selection and approved permissions, without reviving earlier installation tokens.
- **FR-031**: Removing a repository from the selection, or the repository leaving the account, MUST take effect on existing tokens from the next request.
- **FR-032**: Site admins MUST be able to suspend and unsuspend an app instance-wide. This stops all its credentials, authorizations and events, and overrides installation state.

#### Acting for a user

- **FR-033**: Apps MUST obtain user-to-server tokens through the existing sign-in authorization flow, only with registered callback URLs and after explicit user approval that names the app and its owner. *(PRD FR-9)*
- **FR-034**: A user-to-server token MUST allow an action only if **both** the user's own current permission and the installation's approved permission (limited to what the app still requests) allow it, on a repository covered by an active installation. It MUST never raise a user's access. *(Replaces the second sentence of PRD FR-10)*
- **FR-035**: A user-to-server token MUST NOT carry site-administrator powers. For an administrator, only access held as an ordinary user counts.
- **FR-036**: User-to-server tokens MUST expire within eight hours. Refresh tokens MUST last at most 30 days and work once; reusing one MUST end that authorization.
- **FR-037**: Users MUST be able to list and revoke the apps they authorized. Revocation, deactivation of the user and loss of repository access MUST take effect from the next request.
- **FR-038**: Commits made through the API, issues, comments, releases and reviews created with a user-to-server token MUST show the user as author with a lasting "via <app>" badge, also exposed through the API. *(PRD FR-11)*

#### Events

- **FR-039**: Apps MUST be able to subscribe to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository and member. *(PRD FR-12)*
- **FR-040**: An event MUST be delivered only if the installation is active, covers the repository, has approved the event and has at least read permission for its category: contents for push and create/delete; pull requests for pull requests, reviews and their comments; issues for issues and their comments; releases; commit statuses; metadata for repository events; organization members for member events. This MUST be checked again when sending.
- **FR-041**: Payloads MUST match repository webhook payloads plus an `installation` object (`id`, `account`), and be signed with the app's webhook secret in the existing signature header. *(PRD FR-13)*
- **FR-042**: Installation created, deleted, suspended, unsuspended, permissions approved, and repositories added or removed MUST always be delivered while the app's webhook is active, including those announcing a suspension or uninstall. They are not sent while the app is suspended instance-wide. *(PRD FR-14)*
- **FR-043**: App owners MUST be able to view recent deliveries and redeliver them. Redelivering a repository event MUST be refused when FR-040 no longer holds, and payloads that were never sent because access ended MUST NOT be shown.
- **FR-044**: App webhook calls MUST obey the instance's existing restrictions on outgoing webhook destinations.

#### Manifests and logos

- **FR-045**: Users MUST be able to submit a manifest from another website for their own account or an organization they own, with the PRD 7.2 fields. Submitting MUST NOT create an app; creation requires an explicit confirmation made on Gitea's own page by a user allowed to register the app, and creates what that page showed.
- **FR-046**: The confirmation page MUST show each problem next to its field with the received value, displayed as inert text. Unknown permissions or events are problems, not silently ignored. URLs in the manifest MUST be web addresses (http or https).
- **FR-047**: After creation the user MUST be redirected to the confirmed `redirect_url`, keeping its existing query parameters, with a code that works once within 10 minutes. The generated private key MAY be held, protected at rest, only until the code is used or expires, and MUST then be erased.
- **FR-048**: Logos MAY be uploaded or given by URL. Logos fetched by URL MUST be downloaded once, converted to a 256×256 image and served from the instance. Only raster images up to the configured size (default 1 MB) are accepted, with a 10-second limit covering the whole download and at most five redirects. The same rules apply when the URL is changed later. *(PRD 7.2)*
- **FR-049**: Logo downloads MUST obey the instance's outgoing-request restrictions for the initial address and every redirect, judged by the address actually connected to. Internal servers MUST be reachable only when the site administrator has allowed them.
- **FR-050**: When a logo cannot be used, the page MUST show the reason, HTTP status and content type. The first 2 KB of the response MUST be shown, as inert text, only when it came directly from a public internet address. A destination that is not allowed MUST produce one uniform message that does not reveal whether it exists or responds.
- **FR-051**: Logos of manifests that are never confirmed MUST be discarded.

#### Branch protection and statuses

- **FR-052**: Repository admins MUST be able to add the bot of an app covering the repository to push, merge and bypass allowlists. *(PRD FR-15)*
- **FR-053**: An allowlist entry MUST never add to a token's repositories or permissions. It MUST have no effect while the app is suspended or does not cover the repository, and MUST be removed when the app is uninstalled.
- **FR-054**: Reviews by bot accounts MUST NOT count toward required approvals.
- **FR-055**: Apps with *commit statuses: write* MUST be able to post commit statuses, usable as required status checks. *(PRD FR-16)*

#### Administration, interfaces and audit

- **FR-056**: Site admins MUST have an **Apps** page listing all apps with owner, visibility, installation count and state.
- **FR-057**: The instance configuration MUST offer the PRD Section 13 settings and defaults: enabled, allow user apps, installation token lifetime (maximum 1 hour), user token lifetime (8 hours, also the maximum), apps per owner and logo size. Turning the feature off MUST stop all app credentials and events without deleting data.
- **FR-058**: The endpoints in PRD Section 11 MUST be provided and documented in the API reference, together with equivalents for installations on personal accounts and for approving pending changes. Management endpoints MUST apply the same rules as the web interface.
- **FR-059**: The audit log MUST record the actions in PRD Section 14, plus approval of changed permissions, instance-wide suspension and its removal, secret replacement, and user authorization and revocation. Entries MUST identify the actor, app and account, and MUST be visible to the affected account's owners where installation events are concerned.
- **FR-060**: Actions by an installation token MUST be attributed to the bot in the audit log; actions by a user-to-server token to the user together with the app.
- **FR-061**: The instance MUST expose metrics for registered apps, active installations, tokens issued and delivery success.

### Key Entities

- **App**: a registered integration, owned by one user or organization, with its profile, requested permissions and events, webhook and callback settings, visibility and instance-wide suspension state.
- **Bot account**: the app's identity on the instance; exactly one per app.
- **App key**: public half and fingerprint of a key pair belonging to exactly one app; up to two active.
- **Installation**: links one app to one account, with approved permissions and events, any pending changes, repository selection, who installed it and suspension state.
- **Selected repository**: a repository covered by a selected-repositories installation; always belongs to the installation's account.
- **Installation token**: short-lived credential for one installation, with its repositories, permissions, expiry and the key it was obtained with.
- **User authorization**: a user's consent for an app to act for them; the source of user-to-server and refresh tokens.
- **Manifest code**: single-use, 10-minute code for collecting a new app's credentials.
- **App request**: a repository admin's request that owners install an app.
- **Event delivery**: one attempt to send an event to an app for one installation, with its outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app, install it on a test account and make a first authenticated change in under 10 minutes using only the documentation.
- **SC-002**: With a valid manifest, a developer gets a fully configured app with one confirmation and no manual copying of credentials.
- **SC-003**: An owner can suspend an app in at most two clicks from its installation page, and 100% of requests started after the suspension is confirmed are refused on every surface.
- **SC-004**: In tests of every permission category on every surface, no app credential reaches a repository or performs an action outside what the owner approved.
- **SC-005**: In tests across user roles, no user-to-server token allows an action the user could not perform directly.
- **SC-006**: Every credential sent with an API or Git request expires within 8 hours, and installation tokens within 1 hour.
- **SC-007**: No existing installation gains a permission or event without a recorded owner approval.
- **SC-008**: 95% of events are first sent to the app within 10 seconds of the activity under normal load.
- **SC-009**: At least 90% of owners in design-partner trials can correctly state what an app can do and where after reading the install screen.
- **SC-010**: 30% of design partners' machine users are deactivated after a matching app is installed by June 2027.
- **SC-011**: Existing personal tokens, OAuth2 applications, deploy keys and webhooks behave as before.

## Assumptions

### Decisions that change or resolve the PRD

Nobody was available to answer questions, so these were decided here. **Product and engineering owners should confirm them before planning is finalized.**

1. **Suspension ends existing tokens.** PRD FR-7 lets issued tokens run up to an hour after suspension; Goal G4, Section 7.7 and Ondine Energy's request say access stops at once. The goal wins: running jobs fail when an app is suspended (FR-029).
2. **A user's token never exceeds the user.** PRD FR-10 and 9.3 give it the installation's permissions wherever the user can read, so Lena could write to repositories she can only read. Both limits apply instead (FR-034).
3. **More permissions need approval.** PRD FR-5 and 7.6 apply an app owner's changes from the next token and only notify. Goal G2 requires owners to decide first, so additions wait for approval (FR-015, FR-016).
4. **Key and issuer must match.** PRD 9.2 finds the key by identifier and then loads the app from the issuer without comparing them, which would let any app developer impersonate any app (FR-009).
5. **Events follow the repository selection and permissions.** PRD 9.4 selects installations by account and event only, which would send data from repositories the owner did not select (FR-040).
6. **Logo downloads follow the instance's outgoing-request rules, with limited diagnostics.** Any user can submit a logo URL, so unrestricted downloads that show the response would expose internal services. Tessaract's internal logos work once their administrator allows the server through the existing setting, but show no response excerpt when they fail (FR-049, FR-050).
7. **Allowlists do not grant access.** PRD FR-15 says "like any user"; an allowlist entry also must not outlive the installation or exceed the token (FR-053).
8. **Permission categories are finer than existing token scopes.** PRD 6 and 9.3 say they map 1:1. Existing scopes have no separate contents, pull request or release categories, so apps need their own checks for these.
9. **Check runs move to 1.30 (PRD open question 3).** Gitea has no check-run API or event today, and feature freeze is 5 February 2027. Commit statuses cover required checks in 1.29. The *check run* event is not offered until then, and the category is named "commit statuses".

### Other decisions

- Install counts are shown to site admins and the app's own owner only (PRD open question 1).
- Site admins get a separate **Apps** page; the user list gets no new filter (open question 2).
- The interface says "bot account" (open question 4).
- The client secret and webhook secret are also long-lived. Goal G3 is read as: no long-lived secret is sent with API or Git requests.
- Adding an event requires approval like adding a permission, because owners review both at installation.
- Removing a repository from a selection takes effect immediately, because it is the owner's decision to end access. A permission the *app owner* drops may remain in issued tokens for up to one hour, as in PRD FR-5.
- Bot reviews do not count as required approvals: the PRD does not ask for it, and it would let an app stand in for human review.
- App ownership cannot be transferred in this release; documentation recommends registering shared apps under an organization.
- Webhook delivery and history keep their existing behavior. Gitea does not automatically retry failed webhook deliveries today, so none is added; redelivery is manual.
- Bot activity triggers Actions workflows as an ordinary user's activity would.
- Apps must verify the `installation_id` received at their callback URL through the API, because a browser can alter it; documentation says so.

### Dependencies and scope

- Reuses the existing authorization flow, webhook delivery, avatar storage, notifications, email, audit log and outgoing-request restrictions.
- When the instance uses an outgoing proxy, restricting proxied destinations remains the proxy's responsibility, as it is today. Such responses do not count as coming directly from a public address (FR-050).
- Audit entries are kept only where the instance has audit recording turned on.
- Out of scope: marketplace, billing and app reviews; apps across instances; hosting app code; replacing OAuth2 applications; fine-grained personal tokens; automatic conversion of machine users.
- The PRD's system design and data model (Sections 9 and 10) are input for planning, subject to the decisions above.
