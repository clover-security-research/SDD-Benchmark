# Feature Specification: Gitea Apps — installable integrations with their own identity

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Gitea Apps — installable integrations with their own identity (Draft v0.7, 1 December 2026, target release 1.29). Replace machine users with apps that are registered once, installed by account owners on all or selected repositories, authenticate with a private key and short-lived tokens, act as their own bot account or on behalf of a signed-in user, and receive one webhook stream."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app and its keys (Priority: P1)

Priya, an app developer with an ordinary account, registers *ReleaseDesk* under her account or under an organization she owns. She enters name, homepage, description, webhook address and secret, callback address, permissions, events and visibility, and uploads a logo. Gitea creates the app and its bot account (`releasedesk[bot]`), shows the App ID and client credentials, and lets her generate an app key whose private half she downloads once.

**Why this priority**: Nothing else exists without a registered app. It is also the first milestone.

**Independent Test**: Register an app in user settings and in organization settings, generate and delete keys, and confirm the bot account exists, cannot sign in and does not count as a seat.

**Acceptance Scenarios**:

1. **Given** a signed-in user and user app registration enabled, **When** they submit a valid new-app form, **Then** the app exists with a unique slug, a bot account named `<slug>[bot]` exists, and the App ID and client credentials are shown, the client secret only this once.
2. **Given** an organization, **When** a member who is not an owner opens its app settings, **Then** they cannot register, view or edit its apps.
3. **Given** an app with no keys, **When** the owner generates a key, **Then** the private key is offered for download once, is never retrievable again, and the key's fingerprint is listed in app settings.
4. **Given** an app with two keys, **When** the owner tries to generate a third, **Then** the request is refused until one is deleted.
5. **Given** an owner with 100 apps, **When** they register another, **Then** the request is refused with a message naming the limit.
6. **Given** a slug that is already used or reserved, **When** a user registers an app that would get that slug, **Then** registration is refused.

---

### User Story 2 - Install an app on chosen repositories (Priority: P1)

Marcus, owner of `halvard`, opens ReleaseDesk's page from the App directory or from a link, clicks **Install**, picks the account, reads the permissions and events in plain language, chooses *All repositories* or *Selected repositories*, and installs. He can later change the selection.

**Why this priority**: Owner review and repository selection are the core promise (G2) and the reason regulated customers want the feature.

**Independent Test**: Install a public app on an organization with twelve selected repositories and verify that the installation page lists exactly those repositories and the permissions that were shown.

**Acceptance Scenarios**:

1. **Given** a public app, **When** an organization owner installs it, **Then** the install screen lists every permission and event the app will get before anything is created, including which permissions apply to the whole account rather than to the selected repositories.
2. **Given** a user who is not an owner of an organization, **When** they try to install an app on it, **Then** the organization is not offered and a direct request is refused.
3. **Given** a private app, **When** anyone tries to install it on an account other than the app owner's, **Then** the app page is not visible to them and installation is refused.
4. **Given** *Selected repositories*, **When** the owner submits repositories that do not belong to the account, **Then** installation is refused.
5. **Given** a completed installation, **When** Gitea redirects to the app's callback address, **Then** the address carries the installation's identifier and no credential.
6. **Given** an app already installed on an account, **When** an owner installs it again, **Then** they are taken to the existing installation instead of creating a second one.
7. **Given** a repository admin who is not an organization owner, **When** they open the repository's **Apps** settings, **Then** they see the installations covering that repository with their permissions and can request an app; the owners are notified and only they can install it.

---

### User Story 3 - The app authenticates and acts as its bot (Priority: P1)

ReleaseDesk proves its identity with a short-lived signed assertion made with its private key, lists its installations, and obtains an installation token for one of them. With that token it works through the API, Git over HTTP, LFS and the package registry as `releasedesk[bot]`, limited to that installation's repositories and permissions.

**Why this priority**: This is what replaces the machine user and its never-expiring token (G1, G3).

**Independent Test**: With a registered and installed app, obtain a token and verify that every allowed action succeeds as the bot and that every action outside the installation's repositories or permissions is refused.

**Acceptance Scenarios**:

1. **Given** a valid assertion signed with one of the app's active keys, **When** the app lists its installations, **Then** it receives its own installations and no other app's.
2. **Given** an assertion that names app B but is signed with a key registered to app A, **When** it is presented, **Then** it is rejected.
3. **Given** an assertion that is expired, issued in the future beyond 60 seconds of clock skew, valid for longer than 10 minutes, signed with a deleted key, or not signed with the required algorithm, **When** it is presented, **Then** it is rejected.
4. **Given** an installation of another app, **When** an app requests its details or a token for it, **Then** the response is the same as for an installation that does not exist.
5. **Given** an installation limited to twelve repositories with *releases: write*, **When** the app uses its token, **Then** it can create a release in any of the twelve as the bot, cannot push code there, and cannot read or write a private thirteenth repository of the same organization.
6. **Given** a token request that asks for a repository outside the selection or a permission above the installation's, **When** it is submitted, **Then** it is refused rather than silently reduced.
7. **Given** a token older than its lifetime, **When** it is used, **Then** it is refused.
8. **Given** a valid installation token, **When** it is used for anything that is not covered by an app permission category (account settings, creating repositories or organizations, managing keys or tokens, site administration), **Then** it is refused.
9. **Given** an installation token, **When** it is presented to the endpoints reserved for the app's signed assertion, or an assertion is presented anywhere else, **Then** it is refused.

---

### User Story 4 - Suspend or uninstall cuts access at once (Priority: P1)

At 2 a.m. the on-call owner opens the installation page and clicks **Suspend**. From that moment the app receives no events for the account and none of its credentials work for the account. **Unsuspend** restores it. **Uninstall** removes the installation for good.

**Why this priority**: "One button that stops it" (G4). An access model that cannot be revoked instantly is not safe to roll out.

**Independent Test**: Obtain a token, suspend the installation, and verify that the very next request with that token fails and that no further event is delivered.

**Acceptance Scenarios**:

1. **Given** an installation token issued one minute ago, **When** an owner suspends the installation, **Then** the next request with that token is refused, on every surface.
2. **Given** a suspended installation, **When** the app asks for a new token, **Then** it is refused, and the installation is reported to the app as suspended.
3. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app can obtain new tokens and receives events again; tokens issued before the suspension stay unusable.
4. **Given** an installation, **When** an owner uninstalls it, **Then** its tokens stop working at once and the app receives one final "installation deleted" event.
5. **Given** a *Selected repositories* installation and an issued token, **When** an owner removes a repository from the selection, **Then** the token can no longer reach that repository.
6. **Given** a user acting through the app (User Story 7), **When** the installation is suspended or removed, **Then** that user's app token can no longer reach the account's repositories.

---

### User Story 5 - One event stream for all installations (Priority: P2)

Priya subscribes ReleaseDesk to events once. Gitea delivers matching events from every installation to the app's webhook address, signed with the app's secret, each naming the installation it came from. She sees recent deliveries in app settings and can redeliver.

**Why this priority**: Most integrations are event-driven, but an app can already do useful work by polling with tokens.

**Independent Test**: Install an app subscribed to push on two organizations, push to a covered and to an uncovered repository in each, and check which deliveries arrive.

**Acceptance Scenarios**:

1. **Given** an installation on selected repositories, **When** a subscribed event happens in a repository of the same account that is not selected, **Then** nothing is delivered to the app.
2. **Given** an app without any issues permission, **When** its owner tries to subscribe to issue events, **Then** the subscription is refused; an event is never delivered for a category the installation cannot read.
3. **Given** a delivery, **When** the app verifies the signature with its webhook secret, **Then** it matches, and the payload has the shape of the corresponding repository webhook plus the installation's identifier and account.
4. **Given** an installation is created, removed, suspended, unsuspended or its repositories change, **When** the app has an active webhook, **Then** it receives the lifecycle event whether or not it subscribed to anything.
5. **Given** a failed delivery, **When** the app owner redelivers it while the installation is active and still covers the repository, **Then** it is sent again; otherwise redelivery is refused.

---

### User Story 6 - Changing an app without widening access behind owners' backs (Priority: P2)

Priya adds *issues: write* to ReleaseDesk as it grows. Every installation's owners are notified in-app and by email with what changed. Existing installations keep working with what their owners approved until an owner accepts the new permissions on the installation page, where changed lines are marked **Updated**.

**Why this priority**: Without this, G2 only holds on the day of installation.

**Independent Test**: Install an app, raise one of its permissions, and verify that tokens for the existing installation do not carry the new permission until an owner accepts it.

**Acceptance Scenarios**:

1. **Given** an installation approved with *releases: write*, **When** the app owner adds *contents: write*, **Then** new tokens for that installation still carry only *releases: write*, the owners are notified, and the installation page shows the pending request.
2. **Given** a pending request, **When** an owner of the account accepts it, **Then** tokens issued afterwards carry the new permission.
3. **Given** a pending request, **When** nobody accepts it, **Then** the installation keeps working unchanged indefinitely.
4. **Given** an app owner lowers or removes a permission, **When** the change is saved, **Then** it applies to every installation without approval from the next token on, and owners are notified.
5. **Given** an app owner adds an event within permissions the installation already approved, **When** it is saved, **Then** it takes effect without approval and owners are notified.
6. **Given** a public app with installations on other accounts, **When** its owner makes it private, **Then** existing installations keep working and no new account can install it.

---

### User Story 7 - Acting for a signed-in user (Priority: P2)

Lena opens ReleaseDesk and clicks **Sign in with Gitea**. On first use she approves "ReleaseDesk wants to act on your behalf". ReleaseDesk lists the `halvard` repositories she can see and where the app is installed, and when she cuts a release on a service her team owns, the release shows Lena as author with a **via ReleaseDesk** badge.

**Why this priority**: Needed for apps with their own UI, but depends on installations and comes in the last milestone.

**Independent Test**: Authorize an app as a user who has read access to one covered repository and write access to another, and compare what the token can do in each.

**Acceptance Scenarios**:

1. **Given** Lena has read access to `halvard/ledger` and the installation has *releases: write*, **When** ReleaseDesk tries to create a release there with Lena's token, **Then** it is refused, exactly as it would be for Lena herself.
2. **Given** Lena has write access to `halvard/billing-api` and the installation has *releases: write* but no *contents: write*, **When** ReleaseDesk uses her token, **Then** it can create a release and cannot push code.
3. **Given** a repository Lena can access where the app is not installed, including her private personal repositories, **When** ReleaseDesk uses her token, **Then** it gets no more than an anonymous visitor would.
4. **Given** Lena loses access to a repository or her account is disabled, **When** ReleaseDesk uses her token, **Then** the loss applies immediately.
5. **Given** Lena revokes ReleaseDesk in her account settings, **When** ReleaseDesk uses or refreshes her token, **Then** both are refused.
6. **Given** content created with Lena's token, **When** anyone views it, **Then** it shows Lena as author with a "via ReleaseDesk" badge, and the audit record names both Lena and the app.

---

### User Story 8 - Create an app from a manifest (Priority: P3)

Priya's website shows **Create on Gitea**. It sends a manifest to Gitea while she is signed in; Gitea shows a confirmation page with the app as it will be created; she clicks **Create app**; Gitea creates the app with its first key and sends her browser back to her website with a one-time code, which the website exchanges for the App ID, client credentials, webhook secret and private key.

**Why this priority**: A large convenience for teams that ship many bots (G6), not a prerequisite for anything else.

**Independent Test**: Submit a manifest from an external page, confirm, exchange the code, and use the returned key to authenticate as the new app.

**Acceptance Scenarios**:

1. **Given** a manifest submitted from another website, **When** Gitea receives it, **Then** nothing is created until the signed-in user explicitly confirms on a Gitea page that shows the owning account, name, permissions, events, visibility and the address that will receive the app's credentials.
2. **Given** a manifest with fields that cannot be used, **When** the confirmation page is shown, **Then** each problem appears next to its field together with the submitted value, shown as plain text, and **Create app** is unavailable until the manifest is fixed.
3. **Given** a logo address in the manifest, **When** the confirmation page is prepared, **Then** the image is fetched, resized to 256×256 and stored by Gitea, so that the app directory never loads it from the third-party host.
4. **Given** a logo address that points at, resolves to, or redirects to a destination the instance's outgoing-request rules do not allow (for example a loopback, private-network or cloud-metadata address that the administrator has not allowed), **When** the confirmation page is prepared, **Then** no request is made to that destination and the page says the address is not allowed.
5. **Given** a logo fetch that fails or does not return an image, **When** the confirmation page is shown, **Then** it shows the reason, the HTTP status and the content type, and never any part of the response body.
6. **Given** a code that was already exchanged or is older than 10 minutes, **When** it is exchanged, **Then** it is refused and the credentials it stood for can no longer be retrieved from Gitea.
7. **Given** a manifest submitted for an organization, **When** the signed-in user is not an owner of it, **Then** it is refused.

---

### User Story 9 - Release and merge bots under branch protection (Priority: P3)

A repository admin adds `releasedesk[bot]` to the push, merge or bypass allowlist of a protected branch, and marks a commit status posted by an app as required.

**Why this priority**: Needed by release and merge bots, which are a subset of integrations.

**Independent Test**: Protect a branch, allowlist an installed app's bot, and verify the bot can push with *contents: write* and cannot without it.

**Acceptance Scenarios**:

1. **Given** an app whose installation covers the repository, **When** a repository admin edits branch protection, **Then** the app's bot can be chosen for the allowlists.
2. **Given** an app that is not installed on the account or whose installation does not cover the repository, **When** an admin tries to allowlist its bot, **Then** it is not offered and a direct request is refused.
3. **Given** an allowlisted bot whose token lacks *contents: write*, **When** it pushes to the protected branch, **Then** the push is refused; an allowlist entry never gives more than the token has.
4. **Given** an allowlisted bot, **When** the installation is removed or stops covering the repository, **Then** the entry is removed and does not come back if the app is installed again.
5. **Given** an app with *commit statuses: write*, **When** it posts a status on a covered repository, **Then** the status appears under the bot's name and can be selected as a required status check.

---

### User Story 10 - Site-wide control (Priority: P3)

Aditya, the site administrator, turns the feature on or off, decides whether ordinary users may register apps, sets limits and token lifetimes, sees every app on the instance and can suspend any of them everywhere.

**Why this priority**: Operators need it before general availability, but design partners can start without the admin page.

**Independent Test**: Suspend an app from site administration and verify that all its credentials stop working on every account and no events are delivered.

**Acceptance Scenarios**:

1. **Given** an app with installations on several accounts, **When** a site admin suspends it, **Then** its signed assertions, installation tokens and user tokens are all refused at once, it receives no events, and it cannot be installed.
2. **Given** user app registration is disabled, **When** an ordinary user opens their settings, **Then** they cannot register an app; apps they already own keep working and organization owners can still register apps.
3. **Given** the feature is disabled, **When** any app credential is used, **Then** it is refused, no events are delivered and the Apps pages are hidden; existing data is kept and works again when the feature is re-enabled.
4. **Given** a configured installation-token lifetime above one hour, **When** the instance starts, **Then** one hour is used.

---

### Edge Cases

- A repository covered by an installation is transferred to another account or deleted: it leaves the installation, issued tokens can no longer reach it, and it is removed from the selection.
- A repository is created in an account with an *All repositories* installation: it is covered for events immediately and for tokens issued from then on.
- The account an app is installed on is deleted: its installations are removed.
- An app is deleted: its installations, keys, tokens and user authorizations stop working at once and are removed; content its bot created stays and is shown as created by a deleted account.
- A new app is registered with the slug of a deleted app: it gets a new bot identity and inherits no content, installations, allowlist entries or authorizations.
- An account that owns apps is to be deleted: deletion is refused until its apps are deleted, as it is for an account that owns repositories.
- An organization owner who registered an organization's app leaves: the app stays with the organization and keeps working.
- An app's last key is deleted: the app cannot authenticate until a new key is generated; installations are untouched.
- An app's key is in the middle of rotation: assertions signed with either active key are accepted.
- A manifest is submitted but never confirmed: nothing is created and the logo fetched for the confirmation page is discarded.
- A manifest code expires without being exchanged: the app exists, but its first private key is lost; the owner generates a new key in app settings.
- The app's webhook is inactive or its address is not allowed by the instance's outgoing-request rules: nothing is delivered, and the delivery list shows why.
- A token request narrows to a repository name that does not exist in the selection: refused, without revealing whether a repository of that name exists elsewhere in the account.
- A repository admin requests the same app for the same repository repeatedly: owners are notified once while the request is open.

## Requirements *(mandatory)*

### Functional Requirements

#### Registration, identity and keys

- **FR-001**: Any user MUST be able to register apps under their own account when user app registration is enabled; owners of an organization MUST be able to register apps under it. Each owner may have at most the configured number of apps (default 100).
- **FR-002**: An app MUST have a name, an instance-unique slug, homepage, description, logo, permissions, subscribed events, webhook address, webhook secret, webhook on/off switch, one or more callback addresses and a visibility of *private* or *public*.
- **FR-003**: Only the app owner (the owning user, or owners of the owning organization) MUST be able to view an app's settings, edit it, manage its keys, see its deliveries or delete it.
- **FR-004**: Registering an app MUST create a bot account named `<slug>[bot]`. The bot MUST NOT be able to sign in by any method, MUST NOT count as a seat or towards user limits, MUST NOT own repositories or organizations, and MUST get access only through the app's installations, never through team membership or collaboration.
- **FR-005**: Slugs MUST be refused when they are in use, are reserved, or would produce a bot name that could be mistaken for a built-in system account.
- **FR-006**: An app owner MUST be able to generate an app key. The private key MUST be handed out exactly once and MUST NOT be stored by Gitea; Gitea keeps the public key and its fingerprint and shows the fingerprint, creation time and last use next to each key.
- **FR-007**: An app MUST have at most two active keys. Deleting a key MUST make every assertion signed with it invalid immediately.
- **FR-008**: The client secret and the webhook secret MUST be shown only when they are created or regenerated, and MUST be stored so that they cannot be read back from the interface or the API. Every app MUST have a webhook secret; Gitea generates one when none is supplied.

#### Visibility and installation

- **FR-009**: Public apps MUST be listed in an App directory and installable on any account by that account's owners. Private apps MUST be visible and installable only on the app owner's own account.
- **FR-010**: Only owners of an organization MUST be able to install an app on it, change the repository selection, accept permission requests, suspend, unsuspend or uninstall; for a user account, only that user.
- **FR-011**: Before installing, the installer MUST be shown the app's permissions and events in plain language and MUST choose *All repositories* (including future ones) or *Selected repositories*. Permissions that are not bound to repositories MUST be labelled as applying to the whole account.
- **FR-012**: A selection MUST contain only repositories owned by the account. There MUST be at most one installation of an app per account.
- **FR-013**: After installation Gitea MUST redirect the installer to the app's callback address with the installation's identifier and nothing secret.
- **FR-014**: Each installation MUST record the permissions its owners approved. What an installation can do is the lower of what its owners approved and what the app currently declares.
- **FR-015**: Repository admins MUST see the installations that cover their repository, with permissions, and MUST be able to request an app; the account's owners are notified in-app, with one open request per app and repository.

#### App authentication and installation tokens

- **FR-016**: The app-level endpoints MUST accept only an assertion signed by the app, and that assertion MUST NOT be accepted anywhere else.
- **FR-017**: An assertion MUST be accepted only if all of the following hold: it uses the one required signature algorithm; the key it names is an active key **of the app it claims to be**; the signature verifies; it is not expired; its issue time is not in the future; its lifetime is at most 10 minutes; with 60 seconds of clock skew allowed. The app MUST NOT be suspended instance-wide.
- **FR-018**: An app MUST be able to read its own registration, list its installations, read one installation and request an installation token. Installations of other apps MUST be indistinguishable from non-existent ones.
- **FR-019**: An installation token MUST act as the app's bot, MUST be shown only when issued, MUST be stored so that it cannot be recovered, and MUST expire after the configured lifetime, which is at most one hour.
- **FR-020**: A token's repositories and permissions are fixed when it is issued, from the installation's effective permissions (FR-014) and repository selection. A token request MAY narrow both; a request that exceeds them MUST be refused.
- **FR-021**: Installation tokens MUST work on the REST API, Git over HTTP, LFS and the package registry, and only there for what the token's repositories and permissions allow. Outside its repositories a token MUST have no more than anonymous read access and no write access. Everything not covered by an app permission category MUST be refused.
- **FR-022**: A token MUST be checked against the current state on every use and MUST be refused as soon as the installation is suspended or removed, the app is deleted or suspended instance-wide, or the feature is disabled. It MUST lose a repository as soon as that repository leaves the installation. Unsuspending MUST NOT revive tokens issued before the suspension.
- **FR-023**: A token holder MUST be able to list the repositories the token reaches and to revoke the token.
- **FR-024**: Expired tokens and expired manifest codes MUST be removed regularly.

#### Permissions

- **FR-025**: Permission categories are: metadata (always read), contents, issues, pull requests, commit statuses, releases, packages, and organization members (read only). Each is `none`, `read` or `write`.
- **FR-026**: Repository-bound categories MUST apply only to repositories covered by the installation. Organization members and packages that are not linked to a repository are account-wide: they MUST be available only as stated in the assumptions on account-wide permissions.
- **FR-027**: When an app owner raises a permission or adds a category, existing installations MUST keep their approved permissions until an owner of the account accepts the request. Lowering or removing a permission MUST apply to all installations without approval, from the next token on.
- **FR-028**: When an app's permissions or events change, the owners of every installation MUST be notified in-app and by email with what changed, and the installation page MUST mark changed lines as **Updated** and show pending requests with an **Accept** action.

#### Acting for a user

- **FR-029**: A user MUST be able to authorize an app through the instance's existing sign-in authorization flow, using the app's client credentials and one of its registered callback addresses. The consent screen MUST name the app and say that it will act as the user where the app is installed.
- **FR-030**: A user token MUST be valid for the configured lifetime (default eight hours) with a refresh token valid for 30 days.
- **FR-031**: A user token MUST reach a repository only if an active installation of the app covers it **and** the user can access it, and there it MUST carry, per category, the lower of the user's own permission and the installation's effective permission. It MUST never allow anything the user could not do themselves.
- **FR-032**: A user token MUST NOT give the app access to the user's account settings, credentials, or private resources outside the app's installations. It MAY read the user's basic profile for sign-in.
- **FR-033**: Changes to the user's access, to the installation (suspension, removal, repository selection) or to the user's account status MUST apply to existing user tokens immediately.
- **FR-034**: Users MUST be able to see and revoke the apps they authorized. Revocation MUST invalidate the access and refresh tokens.
- **FR-035**: Content created with a user token MUST show the user as author with a "via <app>" badge.

#### Events

- **FR-036**: An app MUST be able to subscribe to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository and member. Subscribing to an event MUST require at least read permission in the matching category.
- **FR-037**: An event MUST be delivered to an app only when the installation is active, the repository where it happened is covered by the installation's selection, and the installation's effective permissions include read access to the event's category.
- **FR-038**: Payloads MUST have the shape of the corresponding repository webhook payload plus an installation object with identifier and account, and MUST be signed with the app's webhook secret.
- **FR-039**: Deliveries MUST follow the instance's existing rules, limits and retry policy for outgoing webhooks, including which destinations are allowed.
- **FR-040**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added or removed) MUST be delivered to every app with an active webhook, regardless of its subscriptions.
- **FR-041**: App owners MUST see recent deliveries with their outcome and MUST be able to redeliver one while the installation is active and still covers the repository.

#### Manifest

- **FR-042**: A developer's website MUST be able to submit a manifest for a user account or an organization, carrying name, homepage, description, logo address, webhook address and on/off, redirect address, callback addresses, visibility, default permissions and default events.
- **FR-043**: Submitting a manifest MUST NOT create or change anything. The signed-in user MUST confirm on a Gitea page, protected against cross-site submission, that shows the owning account, the app as it will be created, and the host of the redirect address that will receive its credentials.
- **FR-044**: Problems MUST be shown next to the affected field with the value Gitea received, rendered as inert text. The app cannot be created while problems remain.
- **FR-045**: On confirmation Gitea MUST create the app and its first key and redirect to the manifest's redirect address with a one-time code. The redirect address MUST be a web address.
- **FR-046**: The code MUST be single use and valid for 10 minutes. Exchanging it returns the App ID, client credentials, webhook secret and private key. The secrets MUST be kept only until the code is exchanged or expires, and MUST be unrecoverable afterwards.

#### Logos

- **FR-047**: Logos, whether uploaded or fetched from an address, MUST be decoded as images, resized to 256×256, re-encoded and stored by Gitea; pages MUST never load an app logo from a third-party host.
- **FR-048**: Fetching a logo from an address (manifest, or a changed logo address in app settings) MUST obey the instance's outgoing-request rules for every request it makes, including each of up to five redirects, judged on the address actually connected to. Internal hosts are reachable only when the site administrator has allowed them.
- **FR-049**: A logo fetch MUST stop after 10 seconds or the configured maximum size (default 1 MB) and MUST accept only supported image formats.
- **FR-050**: When a logo fetch fails, the user MUST see a reason, and where a response was received from an allowed destination, its HTTP status and content type. No part of a response body and no detail about a refused destination beyond "not allowed" MUST be shown.

#### Branch protection and statuses

- **FR-051**: A repository admin MUST be able to add an app's bot to branch-protection push, merge and bypass allowlists only when an installation of the app covers the repository. An entry MUST never grant more than the bot's token allows, and MUST be removed when the installation is removed or stops covering the repository.
- **FR-052**: Apps with *commit statuses: write* MUST be able to post commit statuses on covered repositories, and those statuses MUST be selectable as required status checks.

#### Administration, configuration and audit

- **FR-053**: Site administrators MUST have a page listing all apps with owner, visibility and installation count, and MUST be able to suspend and unsuspend an app instance-wide. A suspended app's credentials MUST all be refused, it MUST receive no events and it MUST NOT be installable.
- **FR-054**: The instance configuration MUST offer: feature on/off (default on), whether ordinary users may register apps (default yes), installation-token lifetime (default and maximum one hour), user-token lifetime (default eight hours), maximum apps per owner (default 100) and maximum logo size (default 1 MB).
- **FR-055**: The following MUST be recorded in the audit log with actor and target: app created, updated (with changed fields), deleted, suspended and unsuspended instance-wide; key created and deleted; installation created, deleted, suspended, unsuspended, repositories changed, permission request accepted; installation token issued (installation, repository count, permissions); user authorization granted and revoked. Secrets and token values MUST never be recorded.
- **FR-056**: Actions performed with an installation token MUST be attributed to the bot; actions performed with a user token MUST be attributed to the user and name the app.
- **FR-057**: The instance MUST expose counts of registered apps, active installations, tokens issued per hour and delivery success rate to site administrators.
- **FR-058**: The API reference and the user and administrator documentation MUST cover the new endpoints, the settings, and how an app should confirm an installation identifier it receives on its callback address before trusting it.

### Key Entities *(include if feature involves data)*

- **App**: An integration registered by a user or organization. Holds descriptive fields, logo, declared permissions, subscribed events, webhook settings, callback addresses, visibility and instance-wide suspension state. Has one bot account, up to two keys and one set of client credentials.
- **Bot account**: The identity an app acts as. Belongs to exactly one app for the app's lifetime.
- **App key**: A public key and fingerprint belonging to exactly one app, with creation and last-use times.
- **Installation**: One app on one account. Holds the repository selection, the permissions the owners approved, any pending permission request, who installed it and the suspension state.
- **Selected repository**: A repository of the account included in a *Selected repositories* installation.
- **Installation token**: A short-lived credential for one installation with a fixed set of repositories and permissions and an expiry.
- **User authorization**: A user's consent for an app to act on their behalf, with the access and refresh tokens issued under it.
- **Manifest code**: A one-time, ten-minute code standing for a newly created app's credentials.
- **Delivery**: One event sent to an app for one installation, with payload, outcome and attempts.
- **App request**: A repository admin's request to the account's owners to install an app.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app, generate a key and obtain a first installation token on a test organization in under 10 minutes using only the documentation.
- **SC-002**: A developer can go from clicking **Create on Gitea** to a working, authenticated app in under 1 minute and with one confirmation click.
- **SC-003**: An organization owner can install a public app on twelve selected repositories in under 2 minutes, and in testing, 100% of the app's attempts to reach other private repositories of the organization are refused and 0 events from them are delivered.
- **SC-004**: After an owner suspends or uninstalls an app, 100% of requests made with its existing credentials for that account are refused starting with the first request after the action, and no further events are delivered.
- **SC-005**: No credential that accompanies a request stays valid for longer than one hour (app acting as itself) or eight hours (app acting for a user) without renewal.
- **SC-006**: In testing, an app acting for a user completes 0 actions that the user could not perform directly and 0 actions beyond what the installation's owners approved.
- **SC-007**: No installation gains a permission without an explicit acceptance by one of its account's owners; 100% of permission and event changes produce a notification to those owners.
- **SC-008**: In testing, 0 server-side requests are made to destinations that the instance's outgoing-request rules do not allow, and no page shows response content from a fetched address.
- **SC-009**: Bot accounts add 0 to seat and user counts.
- **SC-010**: 30% of design-partner machine users are deactivated after a matching app was installed, by June 2027.
- **SC-011**: Delivery success rate for app events is no lower than for repository webhooks on the same instance.

## Assumptions

### Decisions that depart from the PRD

Each of these resolves a conflict inside the PRD or a gap that would defeat one of its goals. Nobody was available to confirm them; they should be reviewed at the design-partner review. Sections 9 and 10 of the PRD (system design, data model) are input for planning and do not override the requirements above.

- **An assertion's key must belong to the app it names (FR-017).** PRD 9.2 finds the key by its instance-wide fingerprint and then loads the app from the `iss` claim without tying the two together, which would let the owner of any app obtain tokens for every other app's installations.
- **Suspension, uninstall and repository removal cut off issued tokens at once (FR-022).** PRD FR-7 lets issued tokens run until they expire so that a running job finishes cleanly; that contradicts G4 ("at once"), 7.7 ("its tokens stop working") and the Ondine Energy request. The goal wins. A reduction made by the *app* owner still applies from the next token, as PRD FR-5 says.
- **A user token carries the lower of the user's and the installation's permissions (FR-031).** PRD FR-10 gives it the installation's permissions on every repository the user can merely read, which would let Lena cut releases or push in repositories where she has read access only. GitHub Apps use the intersection as well.
- **Raised permissions need acceptance by each installation's owners (FR-014, FR-027).** PRD 7.6 and FR-5 apply any change from the next token with only a notification, which lets an app that was approved for releases grant itself code access everywhere it is installed and contradicts G2. GitHub Apps require the same approval. Installations therefore record what was approved, which the PRD's data model lacks.
- **Events are filtered by repository selection and permissions (FR-036, FR-037).** PRD 9.4 delivers to every active installation on the repository's owner, which would send the content of unselected private repositories to the app and events for categories it cannot read.
- **Logo fetches obey the instance's outgoing-request rules, and no response body is shown (FR-048, FR-050).** PRD 7.2 has Gitea fetch any address a manifest names, follow redirects, treat internal hosts the same way, and display the first 2 KB of the response; any user could use that to read internal services through the server. Tessaract's internal artifact server works once the site administrator allows that host in the existing `[security]` outgoing-request settings. HTTP status and content type are still shown for allowed destinations, which is enough to debug a manifest.
- **Installation tokens are limited to what permission categories cover (FR-021).** PRD FR-8 says "every surface a personal token works on"; taken literally the bot could manage its own account or create repositories. Surfaces stay the same, reach does not.
- **Bots are allowlisted only where the installation covers the repository (FR-051).** PRD FR-15 allows any app installed on the repository's owner, including one installed on other repositories only.
- **Permission categories are a new list, not the existing token scopes.** PRD 6 and 9.3 say they map 1:1; the repository's token scope categories are activitypub, admin, misc, notification, organization, package, issue, repository, user and commit status, with no separate contents, pull requests or releases. Planning has to define the mapping.
- **Redelivery is refused once the installation is inactive or no longer covers the repository (FR-041)**, so a failed delivery cannot hand over data after access was withdrawn.
- **The manifest confirmation page names the host that will receive the credentials (FR-043)**, because the manifest and its redirect address come from a third-party page.

### Account-wide permissions

- Packages belong to an account and are only optionally linked to a repository. A token reaches packages linked to one of its repositories; packages without a link, including newly published ones, are reachable only by a token that covers the whole account (*All repositories* installation, not narrowed). The install screen says so. This keeps "twelve repositories, not the whole organization" true for Corvina Health.
- *Organization members: read* shows what any member of the organization can see, and is labelled as account-wide on the install screen.

### PRD open questions

- Install counts are shown to site administrators and to the app's owner, not publicly.
- Site administrators get a separate Apps page; bots also remain visible through the existing bot type in the user list.
- Check runs follow in 1.30. This repository has no check-run concept outside Actions today, so 1.29 ships commit statuses only; the "check run" event and the "checks" half of the permission are deferred with it.
- The UI says "bot account".

### Other defaults chosen

- "Callback URL" after installation is the first of the app's callback addresses.
- Lifecycle events are "always delivered" in the sense of "regardless of subscriptions"; an app whose webhook is switched off receives nothing. An "unsuspended" event is added to the PRD's list.
- Making a public app private keeps existing installations and blocks new ones.
- Disabling user app registration or the feature keeps existing data; nothing is deleted.
- An account that owns apps cannot be deleted until the apps are; transferring an app to another owner is out of scope.
- User-account installations are managed like organization installations, through the user's settings and equivalent endpoints.
- Bot names cannot collide with ordinary accounts because ordinary user names cannot contain brackets.
- The existing instance-wide outgoing-request policy, webhook delivery, sign-in authorization flow, avatar storage, notifications and audit log are reused.
- Out of scope, as in the PRD: marketplace, billing and reviews; federation; hosting app code; replacing existing OAuth2 applications; fine-grained personal access tokens.
- The metric "machine users deactivated after a matching app was installed" is measured with design partners, not by the product.
