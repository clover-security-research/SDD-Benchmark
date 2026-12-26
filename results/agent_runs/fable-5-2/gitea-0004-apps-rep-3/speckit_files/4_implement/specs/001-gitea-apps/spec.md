# Feature Specification: Gitea Apps — installable integrations with their own identity

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Gitea Apps — installable integrations with their own identity (Draft v0.7, 1 December 2026, target release 1.29). Replace machine users with apps that are registered once, installed by an account owner on all or selected repositories, authenticate with a private key, act through short-lived installation tokens as their own bot account or on behalf of a signed-in user, and receive one event stream for all installations."

## User Scenarios & Testing *(mandatory)*

Personas: **Priya** (app developer, ordinary account, builds *ReleaseDesk*), **Marcus** (owner of the `halvard` organization), **Lena** (member of `halvard`, read access to most repositories, write access to two), **repository admins**, **Aditya** (site administrator).

### User Story 1 - Register an app and its keys (Priority: P1)

Priya registers ReleaseDesk under her account (or under an organization she owns): name, homepage, description, logo, webhook address and secret, callback address, the permissions it needs per category, the events it wants, and whether it is private or public. Gitea creates the app together with its bot account `releasedesk[bot]`, shows the App ID and client credentials, and lets her generate a key whose private half she downloads once.

**Why this priority**: Nothing else exists without a registered app; it is the entry point for every other story.

**Independent Test**: Register an app in settings, generate a key, and confirm the app, its bot account and the key fingerprint appear, and that the private key cannot be retrieved a second time.

**Acceptance Scenarios**:

1. **Given** a signed-in user and user-owned apps allowed on the instance, **When** they submit the new-app form with valid values, **Then** the app and a bot account named `<slug>[bot]` exist and the App ID and client credentials are shown.
2. **Given** an organization, **When** a non-owner member tries to register or edit an app under it, **Then** the action is refused.
3. **Given** an app with no keys, **When** its owner generates a key, **Then** the private key is offered for download exactly once and only the public key and its fingerprint remain visible afterwards.
4. **Given** an app with two active keys, **When** its owner tries to generate a third, **Then** the request is refused until one key is deleted.
5. **Given** an owner who already has the maximum number of apps, **When** they register another, **Then** the request is refused with an explanation.
6. **Given** a name whose slug, or whose bot account name, is already taken on the instance, **When** the form is submitted, **Then** it is refused and nothing is created.
7. **Given** user-owned apps are disabled by the site administrator, **When** an ordinary user opens their app settings, **Then** they cannot register an app, while organization owners still can for their organization.

---

### User Story 2 - Install an app and choose what it can reach (Priority: P1)

Marcus opens ReleaseDesk's page from the app directory or a link, clicks **Install**, picks `halvard`, reads the app's permissions and events in plain language, chooses *All repositories* or *Selected repositories*, and confirms. He is sent to the app's callback address with the installation's identifier.

**Why this priority**: The owner's informed decision is the control the whole model rests on (goal G2).

**Independent Test**: Install a public app on an organization with a selection of repositories and confirm the installation lists exactly those repositories and the permissions that were shown.

**Acceptance Scenarios**:

1. **Given** a public app, **When** an organization owner installs it with *Selected repositories*, **Then** the installation covers only the chosen repositories.
2. **Given** an installation with *All repositories*, **When** a repository is later created in the account, **Then** the installation covers it without further action.
3. **Given** a public app, **When** a user who is not an owner of the organization tries to install it there, **Then** the organization is not offered and a direct attempt is refused.
4. **Given** a private app, **When** anyone tries to view or install it other than on its owner's own account, **Then** the app is not shown and installation is refused.
5. **Given** an existing installation, **When** an owner changes the repository selection, **Then** the app's reach changes accordingly at once.
6. **Given** an app already installed on an account, **When** an owner starts installing it again, **Then** they are taken to the existing installation instead of creating a second one.

---

### User Story 3 - The app authenticates and acts as its bot (Priority: P1)

ReleaseDesk proves its identity with a short-lived signed assertion made with its private key, lists its installations, and asks for an installation token for `halvard`. With that token it calls the API, pushes over Git, uses LFS and the package registry, limited to the installation's repositories and permissions. Everything it does is attributed to `releasedesk[bot]`.

**Why this priority**: This is the replacement for machine users and long-lived tokens (goals G1, G3).

**Independent Test**: With a registered, installed app, obtain an installation token and confirm it can do what the installation allows on a covered repository, is refused everywhere else, and stops working after its lifetime.

**Acceptance Scenarios**:

1. **Given** a valid app assertion, **When** the app lists installations, **Then** it sees only its own installations.
2. **Given** an assertion signed with a key that belongs to app A but naming app B as issuer, **When** it is presented, **Then** it is rejected.
3. **Given** an assertion that is expired, issued in the future beyond the allowed clock skew, valid for longer than ten minutes, or signed with a deleted key, **When** it is presented, **Then** it is rejected.
4. **Given** app A, **When** it requests a token for an installation of app B, **Then** the request is refused as if the installation did not exist.
5. **Given** an installation with *releases: write* and *issues: none* on selected repositories, **When** the app uses its token, **Then** it can create a release on a selected repository, cannot read issues there, and cannot reach a private repository outside the selection.
6. **Given** a token request that names a subset of repositories and lower permissions, **When** the token is issued, **Then** it is limited to that subset; a request naming repositories outside the selection or permissions above the installation's is refused.
7. **Given** an installation token, **When** its lifetime (one hour at most) has passed, **Then** every surface rejects it.
8. **Given** an installation token, **When** it is used for anything that is not covered by a permission category (account settings, creating credentials, administration, other accounts' private data), **Then** it is refused.
9. **Given** a bot account, **When** someone tries to sign in as it, set a password or create a personal token for it, **Then** this is impossible; it does not count as a seat.

---

### User Story 4 - Suspend or uninstall an app at once (Priority: P1)

At 2 a.m. the on-call owner opens the installation page and clicks **Suspend**. From that moment the app cannot act in the organization and receives no events from it. **Unsuspend** restores it; **Uninstall** removes it.

**Why this priority**: The stop button is a stated goal (G4) and a design-partner requirement; without it owners cannot safely install third-party apps.

**Independent Test**: Issue a token, suspend the installation, and confirm the very next request with that token is refused and no further events are delivered for the account.

**Acceptance Scenarios**:

1. **Given** an installation with tokens already issued, **When** an owner suspends it, **Then** those tokens, and any user-acting tokens of the app, are refused for that account's repositories immediately, and no new token can be issued for it.
2. **Given** a suspended installation, **When** an event occurs in the account, **Then** nothing is delivered to the app for it, except the notice that the installation was suspended.
3. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app can obtain new tokens and receives events again.
4. **Given** an installation, **When** an owner uninstalls it, **Then** its tokens stop working immediately and the installation disappears from the app's list.
5. **Given** a non-owner member, **When** they try to suspend, unsuspend, uninstall or change the repository selection, **Then** the action is refused.

---

### User Story 5 - One event stream for all installations (Priority: P2)

ReleaseDesk subscribes once to the events it cares about and receives them, signed, for every repository its installations cover, each carrying which installation it came from. Priya can see recent deliveries in app settings and redeliver one.

**Why this priority**: Most integrations are event-driven, but an app that only polls is already useful without this.

**Independent Test**: Subscribe an app to push events, push to a covered and an uncovered repository, and confirm exactly one signed delivery arrives, for the covered one.

**Acceptance Scenarios**:

1. **Given** an app subscribed to release events and installed on selected repositories, **When** a release is published in a selected repository, **Then** one delivery is sent, signed with the app's webhook secret and naming the installation and account.
2. **Given** the same installation, **When** a release is published in a repository of the account that is not selected, **Then** nothing is delivered.
3. **Given** an app without read permission on issues, **When** its owner tries to subscribe it to issue events, **Then** the subscription is refused.
4. **Given** any installation, **When** it is created, deleted, suspended, unsuspended or its repositories change, **Then** the app is told, regardless of its subscriptions.
5. **Given** a failed delivery, **When** the app owner opens **Recent deliveries**, **Then** they see it and can redeliver it.

---

### User Story 6 - The app acts on behalf of a signed-in user (Priority: P2)

Lena clicks **Sign in with Gitea** in ReleaseDesk and approves "ReleaseDesk wants to act on your behalf". ReleaseDesk lists the `halvard` repositories she can see and, on a repository where she has write access, cuts a release that shows **Lena** as author with a **via ReleaseDesk** badge.

**Why this priority**: Needed by apps with their own interface; bot-only apps work without it.

**Independent Test**: Authorize an app as a user with mixed access and confirm it can do, as that user, only what both the user and the installation are allowed to do.

**Acceptance Scenarios**:

1. **Given** Lena has write access to `billing-api` and the installation has *releases: write*, **When** ReleaseDesk creates a release with her token, **Then** the release is created with Lena as author and a "via ReleaseDesk" badge.
2. **Given** Lena has only read access to `ledger` and the installation has *releases: write*, **When** ReleaseDesk tries to create a release there with her token, **Then** it is refused.
3. **Given** Lena has write access to a repository that the installation does not cover, or a category the installation does not grant, **When** ReleaseDesk uses her token there, **Then** it is refused.
4. **Given** a repository covered by the installation that Lena cannot see, **When** ReleaseDesk lists or reads repositories with her token, **Then** it does not appear and cannot be read.
5. **Given** Lena's access to a repository is reduced or she leaves the organization, **When** ReleaseDesk next uses her token, **Then** the reduced access applies immediately.
6. **Given** Lena has authorized the app, **When** she revokes the authorization in her settings, **Then** her tokens for the app stop working immediately.
7. **Given** a user-acting token, **When** eight hours have passed, **Then** it is refused until refreshed; the refresh credential stops working after 30 days.

---

### User Story 7 - Changing an app without widening access behind owners' backs (Priority: P2)

Priya adds *issues: write* and the issue-comment event to ReleaseDesk. Existing installations keep working with what their owners approved. Marcus gets a notification listing the change, sees the new lines marked **Updated** on the installation page, and accepts them; only then does the installation gain the new permission and event.

**Why this priority**: Apps evolve, and owners' approval must keep its meaning after installation.

**Independent Test**: Raise an app's permissions and confirm an existing installation's tokens do not gain them until an owner of that installation accepts.

**Acceptance Scenarios**:

1. **Given** an installed app, **When** its owner adds a permission, raises one from read to write, or adds an event, **Then** owners of every installation are notified in-app and by email with what changed, and the installation shows the pending lines as **Updated**.
2. **Given** a pending change, **When** the app requests a token before an owner accepts, **Then** the token carries only the previously approved permissions and events for the new subscription are not delivered for that account.
3. **Given** a pending change, **When** an owner of the installation accepts it, **Then** tokens issued afterwards carry the new permissions.
4. **Given** an installed app, **When** its owner removes or lowers a permission or removes an event, **Then** it applies to every installation without approval: new tokens no longer carry it and no token carries it for more than one hour.
5. **Given** a public app with installations on other accounts, **When** its owner makes it private, **Then** existing installations keep working and no new account can install it.

---

### User Story 8 - Create an app from a manifest in one step (Priority: P3)

Priya's website has a **Create on Gitea** button that submits a manifest. Gitea shows her a confirmation page with the app exactly as it will be created, including its logo, permissions, events and where she will be sent afterwards. She clicks **Create app**; her website receives a one-time code and exchanges it for the app's identifiers and secrets.

**Why this priority**: A convenience for teams shipping many apps (goal G6); manual registration already covers the need.

**Independent Test**: Submit a manifest, confirm, exchange the code, and verify the created app matches the manifest and the code cannot be used twice.

**Acceptance Scenarios**:

1. **Given** a signed-in user and a valid manifest, **When** the manifest is submitted, **Then** a confirmation page shows every value and nothing is created until the user confirms on that page.
2. **Given** a confirmed manifest, **When** the website exchanges the code within ten minutes, **Then** it receives the App ID, client credentials, webhook secret and private key; a second exchange, or one after ten minutes, fails and the private key is no longer retrievable.
3. **Given** a manifest with an unusable field, **When** the confirmation page is shown, **Then** the problem appears next to the field with the value Gitea received from the manifest, and the app cannot be created until it is fixed.
4. **Given** a manifest whose logo address is reachable and allowed, **When** the confirmation page is prepared, **Then** the logo is fetched, resized and shown from Gitea's own storage.
5. **Given** a logo address (or a redirect from it) that points at a destination the instance's outbound-request policy does not allow, such as the server itself or its internal network, **When** the page is prepared, **Then** no request reaches that destination and the page says the address is not allowed, without revealing anything about the destination.
6. **Given** a logo address that answers with an error, a non-image or an oversized body, **When** the page is prepared, **Then** the page shows the HTTP status and content type next to the field and never shows any part of the response body.
7. **Given** a manifest submitted to an organization's address, **When** the signed-in user is not an owner of that organization, **Then** it is refused.

---

### User Story 9 - Repository admins see, request and allowlist apps (Priority: P3)

A repository admin opens the **Apps** tab in repository settings, sees which installed apps cover the repository and what they can do, and requests a public app; owners are notified and decide. The admin can add the bot of an app that covers the repository to branch-protection allowlists, and require a status the app posts.

**Why this priority**: Improves transparency and lets release and merge bots work on protected branches; the core model works without it.

**Independent Test**: As repository admin, view the Apps tab, request an app, and add a covering app's bot to a push allowlist; confirm the bot can then push with a token that has *contents: write*.

**Acceptance Scenarios**:

1. **Given** installations on the account, **When** a repository admin opens the Apps tab, **Then** only installations that cover this repository are listed, with their permissions.
2. **Given** a public app not installed on the account, **When** a repository admin requests it, **Then** the account's owners are notified and nothing is installed until one of them installs it.
3. **Given** an app whose installation covers the repository, **When** a repository admin edits branch protection, **Then** its bot can be added to the push, merge and bypass allowlists; bots of apps that do not cover the repository are not offered and are refused.
4. **Given** a bot on an allowlist, **When** the installation is suspended, uninstalled or no longer covers the repository, **Then** the allowlist entry gives the bot nothing.
5. **Given** an app with *commit statuses: write*, **When** it posts a status on a covered repository, **Then** that status context can be selected as a required check.

---

### User Story 10 - Site administrator oversight (Priority: P3)

Aditya configures whether the feature is on, whether ordinary users may register apps, token lifetimes and limits. From **Site administration → Apps** he sees all apps and can suspend one instance-wide.

**Why this priority**: Operational safety net; individual account owners already have their own stop button.

**Independent Test**: Suspend an app instance-wide and confirm it can no longer authenticate, use any token, or receive events anywhere.

**Acceptance Scenarios**:

1. **Given** an app with several installations, **When** a site administrator suspends it, **Then** its assertions, installation tokens and user-acting tokens are refused everywhere immediately, no events are delivered, and it cannot be newly installed.
2. **Given** the feature is turned off, **When** anyone uses an app credential or opens an app page, **Then** it is refused or unavailable, and no events are delivered.
3. **Given** any app or installation lifecycle action, **When** it happens, **Then** it appears in the audit log with who did it and what changed.

---

### Edge Cases

- A repository covered by an installation is deleted, or transferred to another account: it leaves the installation at once; tokens stop reaching it.
- A token request narrows to a repository name that does not exist or is outside the selection: the whole request is refused; no partial token.
- An installation's selection becomes empty (last selected repository removed): the installation stays but its tokens reach no repositories.
- An app is deleted: all installations, keys, tokens and user authorizations end immediately; installed accounts are notified; past content stays, attributed the way content of a deleted account is.
- An account that owns apps is to be deleted: deletion is refused until its apps are deleted, as for owned repositories.
- An account with installations is deleted: its installations are removed and the apps are told.
- An organization owner who installed an app leaves: the installation is unaffected; it belongs to the account, not the person.
- A user's authorization exists but the app is not installed on any account covering the repository: the token reaches no private repository there.
- The app's webhook address is unreachable or not allowed by the instance's outbound-request policy: deliveries fail visibly in **Recent deliveries**; the installation keeps working.
- Two keys active during rotation: assertions signed with either are accepted; after one is deleted, only the other.
- A manifest is submitted while not signed in: the user signs in first and is then shown the confirmation page; nothing is created before confirmation.
- A logo link redirects more than five times, takes longer than ten seconds or exceeds the size limit: the logo is rejected with the reason; the app can still be created without a logo.

## Requirements *(mandatory)*

### Functional Requirements

**Registration, identity and keys**

- **FR-001**: Any user MUST be able to register apps under their own account when the instance allows user-owned apps; organization owners MUST be able to register apps under their organization. Each owner is limited to a configurable number of apps (default 100).
- **FR-002**: An app MUST have a name, an instance-unique slug, homepage, description, optional logo, permissions, subscribed events, webhook address, secret and active flag, one or more callback addresses, and a visibility of *private* or *public*.
- **FR-003**: Creating an app MUST create a bot account named `<slug>[bot]` that uses no seat, cannot sign in, cannot hold a password, personal tokens or keys of its own, and cannot be granted access by any route other than the app's installations. Registration MUST fail if the slug or bot name collides with an existing account or app, and ordinary accounts MUST NOT be able to take a name of the form `…[bot]`.
- **FR-004**: Only the app owner (the user, or owners of the owning organization) MUST be able to view an app's settings, edit it, manage its keys, view its deliveries or delete it.
- **FR-005**: App owners MUST be able to generate signing keys. The private key is shown for download once and is not retained by the instance (except as described in FR-041); the public key and its fingerprint are kept and displayed. An app has at most two active keys. Deleting a key makes every assertion signed with it invalid immediately.
- **FR-006**: The app's webhook secret and client secret MUST be stored so that they cannot be read back in clear text from the instance's data; the client secret is shown once.

**App authentication and installation tokens**

- **FR-007**: The app-only endpoints MUST accept only an app assertion: signed with one of the app's active keys, naming the app as issuer, with an issue time and an expiry no more than ten minutes later (60 seconds of clock skew tolerated). They MUST NOT accept personal, installation or user-acting tokens.
- **FR-008**: An assertion MUST be accepted only if the key that verifies it belongs to the app named as issuer. An assertion naming one app and signed with another app's key MUST be rejected, and all rejections MUST be indistinguishable to the caller.
- **FR-009**: With a valid assertion an app MUST be able to read its own details, list and read its own installations, and request an installation token for one of its own installations. Installations of other apps MUST be treated as nonexistent.
- **FR-010**: An installation token MUST be limited to the repositories covered by the installation and to the permissions the installation's owners have approved (FR-024), capped by the app's current permissions.
- **FR-011**: A token request MAY narrow the token to named repositories within the selection and to permissions no higher than the installation's. A request exceeding either MUST be refused in full.
- **FR-012**: Installation tokens MUST expire after a configurable lifetime of at most one hour, MUST be revocable by the app, and MUST be stored so that the token value cannot be recovered from the instance's data.
- **FR-013**: Installation tokens MUST work on every surface a personal token works on — the API, Git over HTTP, LFS and the package registry — and on every one of them MUST be limited to the token's repositories and permissions. Anything outside the permission categories (account and organization settings, credentials, administration, creating or deleting repositories) MUST be refused. Public content remains readable as it is to any signed-in account.
- **FR-014**: Actions taken with an installation token MUST be attributed to the app's bot account.
- **FR-015**: No token MUST be issued for a suspended installation or a suspended app.

**Installation**

- **FR-016**: A public app MUST be installable on an organization by its owners and on a user account by that user. A private app MUST be installable, and visible, only on its owner's account.
- **FR-017**: Before installing, the installer MUST be shown the app's permissions and events in plain language and MUST choose *All repositories* (including future ones) or *Selected repositories*.
- **FR-018**: An app MUST have at most one installation per account. After installing, the installer is redirected to one of the app's registered callback addresses with the installation identifier.
- **FR-019**: Only owners of the installation's account MUST be able to change the repository selection, accept permission changes, suspend, unsuspend or uninstall.
- **FR-020**: Suspending or uninstalling an installation, suspending an app instance-wide, deleting an app, and removing a repository from an installation MUST take effect on the next request: tokens already issued (installation and user-acting) MUST be refused for the affected repositories from that moment.
- **FR-021**: Public apps MUST be discoverable in an app directory visible to signed-in users; each app has a page showing its description, owner, permissions and events.
- **FR-022**: Repository admins MUST be able to see the installations covering their repository and to request a public app; a request notifies the account's owners and grants nothing by itself.

**Changing an app**

- **FR-023**: App owners MUST be able to change permissions, events, webhook settings, callback addresses, logo and visibility at any time.
- **FR-024**: Each installation MUST record the permissions and events its owners approved. When an app adds or raises a permission or adds an event, existing installations MUST keep operating with what was approved until an owner of the installation accepts the change.
- **FR-025**: When an app's permissions or events change, owners of every installation MUST be notified in-app and by email with what changed, and the installation page MUST mark changed lines as **Updated**, with an action to accept those awaiting approval.
- **FR-026**: Removing or lowering a permission or removing an event MUST apply to all installations without approval; no token may carry a removed permission for more than one hour after the change.
- **FR-027**: Making a public app private MUST prevent new installations on other accounts and leave existing installations in place.

**Acting for a user**

- **FR-028**: A user MUST be able to authorize an app to act on their behalf through the instance's standard sign-in-with authorization flow, using the app's client credentials and a registered callback address, with an explicit approval on first use.
- **FR-029**: A user-acting token MUST reach only repositories that are covered by a non-suspended installation of the app **and** accessible to the user, and on each such repository MUST allow only what **both** the user's own access and the installation's approved permissions allow. It MUST never allow an action the user could not perform themselves.
- **FR-030**: Beyond repositories, a user-acting token MUST allow reading the user's basic profile and nothing else of the user's account (no settings, credentials, or administrative rights the user may hold).
- **FR-031**: User-acting tokens MUST expire after a configurable lifetime (default eight hours) and be renewable with a refresh credential valid 30 days. Users MUST be able to see and revoke their app authorizations; revocation is immediate.
- **FR-032**: Content created with a user-acting token (commits made through the API, issues, comments, releases, reviews) MUST show the user as author together with a "via <app>" badge.

**Events**

- **FR-033**: An app MUST be able to subscribe, once for all installations, to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository, member.
- **FR-034**: Subscribing to an event MUST require at least read permission on the category the event's content belongs to; lowering that permission to none removes the subscription.
- **FR-035**: An event MUST be delivered to an app only for repositories covered by a non-suspended installation, and only if the installation's approved permissions and events include it. One delivery per installation per event.
- **FR-036**: Deliveries MUST have the same content as repository webhooks for the same event plus the installation's identifier and account, MUST be signed with the app's webhook secret, and MUST follow the instance's existing webhook rules for allowed destinations, timeouts and retries.
- **FR-037**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added or removed) MUST always be delivered to the app when its webhook is active.
- **FR-038**: App owners MUST be able to see recent deliveries with their outcome and redeliver one.

**Manifests and logos**

- **FR-039**: A signed-in user MUST be able to create an app from a manifest submitted from another website, for their own account or for an organization they own. The manifest carries name, homepage, description, logo address, webhook address and active flag, redirect address, callback addresses, visibility, default permissions and default events.
- **FR-040**: A submitted manifest MUST only produce a confirmation page showing every value that will be used, including the address the user will be sent to afterwards. The app MUST be created only by the user's explicit confirmation on that page, which MUST NOT be triggerable by another website.
- **FR-041**: On confirmation the instance creates the app and its first key and redirects to the manifest's redirect address with a one-time code. The code MUST be unguessable, usable once and valid ten minutes. Exchanging it returns the App ID, client credentials, webhook secret and private key. The private key MUST be held only until the code is exchanged or expires, then discarded.
- **FR-042**: When a field of the manifest cannot be used, the confirmation page MUST show the problem next to the field together with the value received in the manifest, displayed as plain text.
- **FR-043**: When a logo address is given (in a manifest or in app settings), the instance MUST fetch the image itself, resize it to 256×256 and store it, so pages never load the logo from a third-party host. Uploading a logo file MUST also be possible.
- **FR-044**: Logo fetches MUST obey the instance's outbound-request policy set by the site administrator: destinations the policy does not allow — by default the server itself, private and other non-public network addresses — MUST NOT be contacted. The policy MUST be applied to the address actually connected to, and again to every redirect; at most five redirects are followed. Only web addresses (http/https) are accepted. Internal hosts, such as an internal artifact server, work when the site administrator has allowed them.
- **FR-045**: Logo fetches MUST stop after ten seconds and after the configured size limit (default 1 MB), and MUST accept only content that decodes as a supported image.
- **FR-046**: When a logo fetch fails, the user MUST be shown the reason; for a response from an allowed destination this is the HTTP status and declared content type. The response body, response headers and any network-level detail of a disallowed destination MUST NOT be shown.

**Branch protection and statuses**

- **FR-047**: Repository admins MUST be able to add to branch-protection push, merge and bypass allowlists the bot of an app whose installation covers that repository. An allowlist entry has effect only while such an installation is active and the token used carries write permission on contents.
- **FR-048**: Apps with write permission on commit statuses MUST be able to post commit statuses on covered repositories, and those statuses MUST be selectable as required checks.

**Administration, configuration and audit**

- **FR-049**: Site administrators MUST be able to turn the feature on or off, allow or disallow user-owned apps, set the installation-token lifetime (never above one hour), the user-acting token lifetime, the per-owner app limit and the logo size limit.
- **FR-050**: Site administrators MUST have a page listing all apps with their owner and number of installations, and MUST be able to suspend and unsuspend any app instance-wide.
- **FR-051**: The audit log MUST record: app created, updated (with changed fields), deleted, suspended and unsuspended instance-wide; key created and deleted; installation created, deleted, suspended, unsuspended, repositories changed, permission change accepted; installation token issued (installation, number of repositories, permissions); manifest converted. Secrets MUST never appear in the audit log or application logs.
- **FR-052**: The instance MUST expose counts of registered apps, active installations, tokens issued and delivery success rate to site administrators.
- **FR-053**: The public API description and user documentation MUST cover the new endpoints, settings and the app developer workflow.

**Permission categories**

- **FR-054**: Permissions are set per category as none, read or write: metadata (always read), contents, issues, pull requests, commit statuses, releases, packages, organization members (read at most). Each category MUST grant only the corresponding repository capabilities, and *contents: write* is required to push over Git.

### Key Entities

- **App**: An integration registered by a user or organization. Has identity (name, slug, logo, homepage, description), requested permissions and events, webhook settings, callback addresses, visibility, client credentials, and an instance-wide suspended state.
- **Bot account**: The non-human account tied one-to-one to an app; author of what the app does on its own behalf.
- **App key**: A signing key of an app; the instance holds the public half and fingerprint, with creation and last-use times. At most two per app.
- **Installation**: An app installed on one account. Holds the repository selection (all or selected), the permissions and events its owners approved, who installed it, and suspension state. One per app and account.
- **Selected repository**: A repository included in an installation with a *selected* choice.
- **Installation token**: A short-lived credential for one installation with its own repository list and permissions, never broader than the installation.
- **User authorization**: A user's consent for an app to act on their behalf, with its short-lived token and refresh credential.
- **Manifest conversion**: A pending one-time code tied to a newly created app, holding the secrets to hand over until exchanged or expired.
- **Delivery**: One event sent to an app for one installation, with outcome and the ability to redeliver.
- **App request**: A repository admin's request that owners install an app.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app, generate a key and obtain a first installation token for their own account in under 10 minutes following the documentation.
- **SC-002**: An organization owner can install a public app on a selection of repositories in under 2 minutes, and the install screen states every permission and event the app will have.
- **SC-003**: After an owner suspends or uninstalls an installation, or a site administrator suspends an app, 100% of the app's requests against the affected repositories are refused from the next request onward (within 5 seconds).
- **SC-004**: No credential an app sends with a request is valid for more than one hour (installation) or eight hours (user-acting); the only long-lived secrets are the private key and the client secret held by the app.
- **SC-005**: In testing, 0 requests succeed that exceed what an installation's owners approved — outside the repository selection, above the approved permission level, or for another app's installation.
- **SC-006**: In testing, 0 actions succeed through a user-acting token that the same user could not perform directly.
- **SC-007**: In testing, 0 logo fetches reach a destination outside the instance's outbound-request policy, directly or through a redirect, and no response content from a fetched address is ever displayed.
- **SC-008**: A developer can go from clicking **Create on Gitea** to a fully configured app with credentials in under 1 minute.
- **SC-009**: At least 99% of events for covered repositories are delivered to a reachable app within 10 seconds, and 0 events are delivered for repositories outside an installation's selection.
- **SC-010**: 30% of design-partner machine users are deactivated after a matching app is installed by June 2027, and bot accounts consume 0 seats.
- **SC-011**: Every app and installation lifecycle action is traceable in the audit log to the person or app that performed it.

## Assumptions

### Decisions where this specification departs from, or tightens, the PRD

Nobody was available to confirm these; each should be reviewed by the PRD author and engineering lead before planning.

- **Suspension revokes existing tokens (PRD FR-7 vs. G4 and §7.7).** The PRD says tokens already issued stay valid until expiry so running jobs finish cleanly, but also that suspending "cuts off its access at once" and "its tokens stop working". These conflict. This spec follows the goal and the design-partner ask ("one button that stops it"): suspension, uninstall and repository removal take effect on the next request (FR-020). A job interrupted by a deliberate stop is the intended result.
- **Permission increases need the installation owner's acceptance (PRD §7.6, FR-5).** The PRD lets an app owner raise permissions at any time, with installations only notified, and tokens picking up the app's current permissions. That would let any app developer grant themselves more access to every organization that installed the app, defeating G2. This spec keeps the notification and **Updated** marking but makes increases pending until accepted (FR-024); reductions still apply without approval. This matches how GitHub Apps treat permission changes.
- **User-acting tokens are limited by the user's own access (PRD FR-10, §9.3).** The PRD gives such a token the installation's permissions on any repository the user can *read*. Lena, with read access to most repositories, could then write through ReleaseDesk wherever the installation has write. This spec makes the token the intersection of the user's access and the installation's permissions (FR-029), as GitHub does. The PRD's walkthrough still works on repositories where Lena has write access.
- **The signing key must belong to the app named in the assertion (PRD §9.2).** The PRD describes finding the key by its fingerprint and then loading the app from the issuer claim, without tying the two together; any registered app could then act as any other. FR-008 requires the match.
- **Events respect the repository selection and permissions (PRD §9.4, FR-12).** The PRD describes delivering events to installations on the repository's *owner*. An app installed on twelve repositories would then receive content from all the others. FR-034 and FR-035 restrict delivery to covered repositories and to events whose content the app is allowed to read.
- **Logo fetching follows the instance's outbound-request policy and never shows response bodies (PRD §7.2).** The PRD asks for redirects to be followed, for internal artifact servers to "work the same way", and for the first 2 KB of the response to be shown on errors. Since any user can submit a manifest, that would let any user make the server fetch internal addresses and read the answers. This spec applies the existing administrator-controlled allow-list for outbound requests to every hop (FR-044) and shows only status and content type (FR-046). Tessaract's internal artifact server works once their administrator allows that host; this is a deployment step to communicate to them.
- **Branch-protection allowlists require the installation to cover the repository (PRD FR-15).** The PRD says "installed on the repository's owner"; this spec requires coverage of the specific repository and an active installation (FR-047).
- **Manifest private key is held temporarily.** The PRD says the instance keeps only the public key, but the manifest flow must hand the private key over at code exchange. It is held for at most ten minutes and discarded on exchange or expiry (FR-041).

### PRD open questions, resolved for this release

- **Install counts** are shown only to site administrators (and to the app's owner for their own app), not publicly.
- **Site administration** gets a separate Apps page; no "Apps" filter is added to the user list. Bot accounts appear in the user list as bots already do.
- **Check runs** are out of scope for 1.29 and follow with annotations in a later release; the instance has no check-run concept for external integrations today. The permission category is named "commit statuses" and the check-run event is not offered until then.
- **Naming**: the interface says "bot account".

### Other assumptions

- Out of scope, per the PRD: marketplace, billing, reviews, federation across instances, hosting app code, replacing existing OAuth2 applications, fine-grained personal tokens.
- Existing OAuth2 applications, personal tokens, deploy keys and repository webhooks keep working unchanged.
- The standard authorization flow, webhook delivery (including its destination rules, retries and history), avatar storage, notification and audit facilities already in the product are reused.
- A private app's page is visible only to its owner; "a link the developer sends" works for public apps and for the owner's own account.
- The slug is derived from the app name at creation and does not change when the app is renamed, so the bot account name is stable.
- Deleting a key does not revoke installation tokens already issued; they expire within the hour, and suspension is the tool for an immediate stop.
- Installation tokens read public content like any signed-in account; the selection limits private repositories and all write access.
- An app whose owner raises permissions keeps working for installations that have not accepted; there is no deadline after which unaccepted installations are suspended.
- App requests from repository admins are limited to public apps and to private apps owned by the same account.
- Milestone dates and the beta for design partners are delivery planning matters and are not requirements of this specification.
