# Feature Specification: Gitea Apps — installable integrations with their own identity

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Gitea Apps — installable integrations with their own identity (Draft v0.7, last updated 1 December 2026, target release 1.29)"

## Overview

Teams automate Gitea today with "machine users": ordinary accounts holding broad, never-expiring personal tokens that use a seat, belong to no one and reach more than anyone remembers. Gitea Apps replace them with a first-class integration model:

- An **app** is registered once on the instance with the permissions and events it needs.
- An account owner **installs** it on an organization or user account, on all repositories or a selection, after reviewing those permissions.
- The app proves its identity with a private key, obtains **short-lived installation tokens** and acts as its own **bot account** (`<slug>[bot]`).
- The app can also act **on behalf of a signed-in user** who authorizes it.
- The app receives **one event stream** for all its installations.

Where the PRD's wording would let an app, a user or an outside party reach more than the installing owner reviewed, this specification states the stricter behaviour. Every such decision is listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app and its key (Priority: P1)

Priya, an app developer with an ordinary account, registers *ReleaseDesk* under her account or under an organization she owns. She enters name, homepage, description, webhook address and secret, callback address, permissions, events and visibility, and uploads a logo. Gitea creates the app and its bot account and shows the App ID and client credentials. She generates an app key and downloads the private key, which is shown only once.

**Why this priority**: Nothing else exists without a registered app and a key. It is also the first milestone of the PRD.

**Independent Test**: Register an app in user settings and in organization settings, generate and delete keys, and confirm the bot account exists, cannot sign in and uses no seat.

**Acceptance Scenarios**:

1. **Given** a signed-in user and user app registration is allowed, **When** they submit the new-app form with valid values, **Then** the app is created with a unique slug, a bot account named `<slug>[bot]` exists, and the App ID and client credentials are shown.
2. **Given** an organization, **When** a member who is not an owner opens the organization's app settings or tries to register an app there, **Then** access is refused.
3. **Given** an app with no keys, **When** its owner generates a key, **Then** the private key is offered for download once, and afterwards only the key's fingerprint and creation and last-use times can be seen.
4. **Given** an app with two active keys, **When** its owner tries to generate a third, **Then** the request is refused until one is deleted.
5. **Given** an owner who already has the maximum number of apps, **When** they register another, **Then** the request is refused with a message naming the limit.
6. **Given** a name whose slug is already used by another app, or would collide with an existing or reserved account name, **When** the form is submitted, **Then** it is refused and the conflict is shown next to the name field.
7. **Given** the instance setting that allows user-owned apps is off, **When** an ordinary user opens their app settings, **Then** they cannot register an app, and organization owners still can.
8. **Given** a homepage, webhook or callback address that is not an `http` or `https` address, **When** the form is submitted, **Then** it is refused.

---

### User Story 2 - Install an app on chosen repositories (Priority: P1)

Marcus, owner of the `halvard` organization, opens ReleaseDesk's page from the app directory or a link, clicks **Install**, picks `halvard`, reads the permissions and events in plain language, chooses *All repositories* or *Selected repositories* and confirms. Gitea creates the installation and sends him to the app's registered callback address with the installation's identifier.

**Why this priority**: Goal G2: an owner decides what an app can reach before it can do anything. Without an installation an app has no access at all.

**Independent Test**: Install a public app on an organization with a selection of two repositories and verify on the installation page that exactly those repositories and the listed permissions are recorded; attempt the same as a non-owner and with a private app on a foreign account.

**Acceptance Scenarios**:

1. **Given** a public app, **When** an organization owner installs it, **Then** the install screen names the app, its owner, each permission ("Read and write releases") and each event ("Receive push events"), and nothing is installed until the owner confirms.
2. **Given** the account picker, **When** a user opens it, **Then** it lists only their own account and organizations they own.
3. **Given** *Selected repositories*, **When** the owner chooses repositories, **Then** only repositories owned by the account being installed on can be chosen, in the interface and through the API alike.
4. **Given** a private app, **When** anyone other than the app owner (or an owner of the owning organization) opens its page or tries to install it, **Then** the app is reported as not found, and it can be installed only on the app owner's own account.
5. **Given** an app already installed on an account, **When** an owner installs it again, **Then** they are taken to the existing installation instead of creating a second one.
6. **Given** an installation, **When** an owner changes the repository selection, **Then** the change is recorded and takes effect immediately.
7. **Given** an organization member who is not an owner, **When** they try to install, change, suspend or uninstall, **Then** the request is refused.
8. **Given** a repository covered by installations, **When** a repository admin opens the **Apps** tab in repository settings, **Then** they see those installations with their permissions, and can request another app; the account's owners receive a notification with a link to the install screen.

---

### User Story 3 - The app authenticates and works as its bot (Priority: P1)

ReleaseDesk signs a short-lived app credential with its private key, lists its installations, requests an installation token for one of them and uses that token on the API, Git over HTTP, LFS and the package registry until it expires. Everything it does appears under `releasedesk[bot]`.

**Why this priority**: Goals G1 and G3: an integration with its own identity and only short-lived credentials on the wire. This is what lets customers retire machine users.

**Independent Test**: With a key, request an installation token, read and write within the granted repositories and permissions, and confirm that every request outside them, and every malformed or foreign credential, is refused.

**Acceptance Scenarios**:

1. **Given** a valid app credential, **When** the app lists its installations, **Then** it receives only its own installations.
2. **Given** an app credential signed with a key that belongs to a different app than the one it names, **When** it is presented, **Then** it is refused.
3. **Given** an app credential that is expired, dated in the future beyond the allowed clock skew, valid for longer than 10 minutes, signed with a deleted key, or not signed with the required signature scheme, **When** it is presented, **Then** it is refused.
4. **Given** a valid app credential, **When** the app requests a token for an installation of another app, **Then** the installation is reported as not found.
5. **Given** an installation on selected repositories with *releases: write* and *contents: read*, **When** the app uses its token, **Then** it can create a release in a selected repository, cannot push commits there, and cannot see a private repository of the same organization that is not selected.
6. **Given** a token request that narrows repositories or permissions, **When** the request names a repository outside the installation or a permission above the installation's, **Then** the request is refused; otherwise the token carries exactly the narrowed set.
7. **Given** an installation token, **When** one hour (or the shorter configured lifetime) has passed, or the app revokes it, **Then** it is refused everywhere.
8. **Given** an installation token, **When** it is used to change the bot account's own settings or credentials, to create other tokens or keys, to administer a repository or organization, or to write anything outside its installation, **Then** the request is refused.
9. **Given** an app credential, **When** it is sent to any endpoint other than the app endpoints, **Then** it is refused; **and given** any other credential, **When** it is sent to the app endpoints, **Then** it is refused.
10. **Given** an action performed with an installation token, **When** a person views the result, **Then** the bot account is shown as its author.

---

### User Story 4 - Suspend or uninstall, effective at once (Priority: P1)

A bot misbehaves at 2 a.m. The on-call owner opens the installation page and clicks **Suspend**. From that moment the app receives no events for the account and none of its credentials work for the account. **Unsuspend** restores it. **Uninstall** removes it. A site administrator can suspend an app for the whole instance.

**Why this priority**: Goal G4 and the "one button that stops it" ask. Owners will not install apps they cannot stop.

**Independent Test**: Issue an installation token, suspend the installation and verify the very next request with that token is refused; unsuspend and verify a new token works.

**Acceptance Scenarios**:

1. **Given** an installation token that has not expired, **When** the installation is suspended or uninstalled, **Then** the next request with that token is refused, on every surface.
2. **Given** a suspended installation, **When** the app requests a new token for it, **Then** the request is refused with a reason saying the installation is suspended.
3. **Given** a suspended installation, **When** events occur in the account, **Then** nothing is delivered to the app for that account.
4. **Given** a user-to-server token, **When** the installation covering a repository is suspended or uninstalled, **Then** the token no longer reaches that account's repositories.
5. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app can request tokens and receives events again; tokens issued before the suspension stay refused.
6. **Given** an app, **When** a site administrator suspends it instance-wide, **Then** its app credentials, installation tokens and user-to-server tokens are refused and no events are delivered, on every account, until the administrator lifts the suspension.
7. **Given** a repository removed from an installation's selection, or transferred to another owner, **When** a token issued earlier is used on it, **Then** the request is refused.

---

### User Story 5 - Receive events for all installations (Priority: P2)

ReleaseDesk subscribes once to the events it needs and receives them, signed with its webhook secret, for every repository its installations cover. Priya sees recent deliveries in app settings and can redeliver one.

**Why this priority**: Most integrations react to events, but an app that only polls is already useful once Stories 1–4 exist.

**Independent Test**: Install an app subscribed to push events on one selected repository, push to that repository and to an unselected one, and verify exactly one signed delivery arrives, carrying the installation.

**Acceptance Scenarios**:

1. **Given** an app subscribed to an event and installed on selected repositories, **When** the event happens in a selected repository, **Then** one delivery is sent, shaped like the repository webhook payload plus the installation's identifier and account, and signed with the app's webhook secret.
2. **Given** the same installation, **When** the event happens in a repository of the account that is not selected, **Then** nothing is delivered.
3. **Given** an app, **When** its owner subscribes it to an event, **Then** only events whose content the app's permissions allow it to read can be chosen (for example, push events need *contents: read*).
4. **Given** any app with a webhook address, **When** it is installed, uninstalled, suspended, unsuspended, or repositories are added to or removed from the selection, **Then** the matching lifecycle event is delivered regardless of the app's subscriptions.
5. **Given** app settings, **When** the app owner opens **Recent deliveries**, **Then** they see each delivery with its outcome and can redeliver it; redelivery is refused when the installation it belonged to is gone, suspended or no longer covers the repository.
6. **Given** a webhook address that the instance's rules for outgoing requests do not permit, **When** a delivery is attempted, **Then** it is not sent and the delivery is recorded as blocked.

---

### User Story 6 - An app acts for a signed-in user (Priority: P2)

Lena opens ReleaseDesk and clicks **Sign in with Gitea**. On first use she approves "ReleaseDesk wants to act on your behalf". ReleaseDesk lists the `halvard` repositories she can see that its installation covers. She cuts a release on `halvard/billing-api`, one of the two services she has write access to. The release shows Lena as author with a **via ReleaseDesk** badge.

**Why this priority**: Needed for apps with their own interface and asked for by one design partner; it builds on installations and is the last milestone.

**Independent Test**: As a user with read access to one covered repository and write access to another, authorize the app and verify that writes succeed only on the second, and that nothing outside the installation is reachable.

**Acceptance Scenarios**:

1. **Given** a user who has not authorized the app, **When** the app starts the sign-in flow, **Then** the user sees a consent screen naming the app and its owner, and nothing is issued until they approve.
2. **Given** a user-to-server token for Lena, **When** the app lists repositories, **Then** it sees only repositories that are covered by an active installation of the app **and** readable by Lena.
3. **Given** the installation grants *releases: write* and Lena has only read access to `halvard/ledger`, **When** the app creates a release there with her token, **Then** it is refused.
4. **Given** the installation grants *releases: write* and Lena has write access to `halvard/billing-api`, **When** the app creates a release there with her token, **Then** it succeeds, Lena is the author and the release carries a "via ReleaseDesk" badge.
5. **Given** the installation grants only *issues: read* and Lena is an admin of the repository, **When** the app tries to push or change repository settings with her token, **Then** it is refused.
6. **Given** Lena is a site administrator or an organization owner, **When** the app uses her token, **Then** it gains no administrative ability and cannot reach her account settings, credentials, notifications or repositories outside the app's installations.
7. **Given** a user-to-server token, **When** eight hours have passed, **Then** it is refused, and the app can obtain a new one with its refresh token for 30 days.
8. **Given** an authorized app, **When** the user revokes it in their settings, **Then** its tokens and refresh tokens for that user stop working at once.
9. **Given** the app's client credentials, **When** they are used in the sign-in flow with any requested scope, **Then** the resulting token is always limited as described here and never a general-purpose token for the user.

---

### User Story 7 - Create an app from a manifest (Priority: P3)

Priya's website shows a **Create on Gitea** button that submits a manifest. Gitea shows a confirmation page with the app as it will be created; Priya clicks **Create app**; Gitea creates the app and returns her to her website with a one-time code, which the website exchanges for the App ID, client credentials, webhook secret and private key.

**Why this priority**: Goal G6 saves developers time but every app can also be registered by hand.

**Independent Test**: Submit a manifest from an external page, confirm, exchange the code once, and verify a second exchange and an exchange after 10 minutes fail.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** an external site submits a manifest, **Then** Gitea shows a confirmation page with every value that will be used, the account that will own the app and the address that will receive the credentials, and creates nothing.
2. **Given** the confirmation page, **When** the user clicks **Create app**, **Then** the app is created exactly as shown and the user is sent to the manifest's return address with a one-time code.
3. **Given** a manifest submitted by another site, **When** the user never confirms inside Gitea, **Then** no app, bot account or key exists.
4. **Given** a one-time code, **When** it is exchanged within 10 minutes, **Then** the credentials are returned once; any later exchange of the same code, or an exchange after 10 minutes, is refused, and the private key and client secret cannot be obtained in any other way.
5. **Given** a manifest with unusable fields, **When** the confirmation page is shown, **Then** each problem appears next to its field with the value Gitea received, displayed as plain text, and **Create app** is unavailable until the manifest is resubmitted.
6. **Given** a manifest with a logo address, **When** the confirmation page is prepared, **Then** Gitea fetches the image, stores its own resized copy and shows it; if the fetch fails the page says why (not permitted, unreachable, HTTP status, not an image, too large, timed out) without showing any of the fetched content.
7. **Given** a logo address, or any redirect from it, that points to a destination the instance's rules for outgoing requests do not permit (by default: loopback, private and link-local addresses), **When** Gitea would fetch it, **Then** it does not, and reports "not permitted".
8. **Given** a site administrator has permitted the internal artifact host for outgoing requests, **When** a manifest uses a logo hosted there, **Then** the logo is fetched like any other.

---

### User Story 8 - Apps change over time, owners stay in control (Priority: P3)

Priya adds a permission and an event to ReleaseDesk. Marcus receives a notification listing the change; the installation page marks the changed lines as **Updated** and asks him to approve the added access. Until he approves, the installation keeps working with what he approved before.

**Why this priority**: Apps must be able to grow, but the first release is useful with fixed permissions.

**Independent Test**: Raise an installed app's permission, confirm a new token still carries the old permission, approve as owner and confirm the next token carries the new one; then lower a permission and confirm an existing token loses it at once.

**Acceptance Scenarios**:

1. **Given** an installed app, **When** its owner adds a permission, raises one from read to write, or subscribes to an additional event, **Then** every installation's owners are notified in-app and by email with the list of changes, and the installation page marks those lines **Updated** with an **Approve** action.
2. **Given** a pending change, **When** the app requests tokens or events occur, **Then** the installation behaves as last approved.
3. **Given** a pending change, **When** an owner approves it, **Then** tokens issued afterwards carry the new permissions and the new events are delivered.
4. **Given** an installed app, **When** its owner removes or lowers a permission or unsubscribes from an event, **Then** it applies to all installations and to tokens already issued immediately, and owners are notified.
5. **Given** a public app installed on other accounts, **When** its owner tries to make it private, **Then** the change is refused until those installations are removed.

---

### User Story 9 - Site administrator oversight (Priority: P3)

Aditya configures whether apps are enabled, whether ordinary users may register them, token lifetimes and limits. In **Site administration → Apps** he sees every app with its owner and installation count and can suspend any of them. Security-relevant app actions appear in the audit log.

**Why this priority**: Required for a safe general release, not for the design-partner beta.

**Independent Test**: Turn the feature off and verify every app page, endpoint and credential stops working; turn it on and verify audit entries for a registration, an installation and a token.

**Acceptance Scenarios**:

1. **Given** Gitea Apps are turned off, **When** anyone opens an app page or uses any app credential, installation token or user-to-server token, **Then** the page is unavailable and the credential is refused, and no events are delivered.
2. **Given** an installation token lifetime configured above one hour, **When** the instance starts, **Then** one hour is used.
3. **Given** any action listed in FR-055, **When** it happens, **Then** an audit entry records who did it, to what, and what changed, without any secret, key or token.
4. **Given** the admin apps page, **When** an administrator opens it, **Then** they see all apps, public and private, with owner, visibility, installation count and suspension state.

---

### Edge Cases

- **Key rotation**: with two active keys an app can sign with either; deleting one refuses credentials signed with it from the next request.
- **Key of another app**: a credential naming app A but signed with a key of app B is refused, whichever app the key holder owns.
- **Repository created later**: under *All repositories* it is covered as soon as it exists; under *Selected repositories* it is not.
- **Repository transferred, deleted or made private**: a transfer out of the account ends coverage immediately; a transfer into an account with *All repositories* starts it. Visibility changes do not change coverage.
- **Narrowed token**: a token narrowed to some repositories never widens when the selection later grows.
- **Redirect on a logo address** to a non-permitted destination, to a non-`http(s)` scheme, or more than five times: the fetch stops and nothing from the response is shown.
- **Logo that is not an image**, is larger than the size limit, or takes longer than 10 seconds: refused with the reason; the app is created without a logo if the developer resubmits without one.
- **Manifest confirmation abandoned**: a logo stored for a confirmation that never completes is removed.
- **One-time code intercepted after use**: useless; codes are single-use, expire after 10 minutes and are not guessable.
- **Callback redirect after install**: the installation identifier in the redirect is not proof that the visitor owns that installation; the documentation tells app developers to verify it with the app's own credentials.
- **Bot on a branch-protection allowlist after uninstall or suspension**: the entry has no effect while the installation does not cover the repository, and the bot still needs the matching permission from the installation.
- **App deleted**: its installations, keys, tokens and user authorizations end at once; content it authored remains, attributed as content of a deleted account is today.
- **Owner account deletion**: an account that still owns apps cannot be deleted until they are deleted.
- **Organization owner loses ownership**: they immediately lose management of the organization's apps and installations; the apps and installations stay.
- **User loses access to a repository**: their user-to-server tokens lose it at the same moment.
- **User-owned apps turned off later**: existing user-owned apps keep working; no new ones can be registered. The administrator can suspend them individually.
- **Redelivery** uses the app's current webhook address and secret.
- **Packages under *Selected repositories***: only packages linked to a selected repository are reachable.

## Requirements *(mandatory)*

### Functional Requirements

#### Registration, identity and keys

- **FR-001**: Any signed-in user MUST be able to register apps under their own account when the instance allows user-owned apps; organization owners MUST be able to register apps under their organization. Nobody else may register, edit or delete an account's apps, manage their keys or see their deliveries.
- **FR-002**: An app MUST have a name, a slug, homepage, description, logo, permissions, subscribed events, webhook address, webhook secret and active flag, callback addresses, and visibility (private or public).
- **FR-003**: Slugs MUST be unique on the instance, MUST NOT collide with an existing or reserved account name, and MUST NOT change after the app is created.
- **FR-004**: Registering an app MUST create a bot account named `<slug>[bot]`. The bot account MUST NOT be able to sign in, hold a password, personal tokens or keys, MUST NOT count as a seat, and MUST have no access other than through installation tokens. Ordinary accounts MUST NOT be able to take a name ending in `[bot]`.
- **FR-005**: The number of apps per owner MUST be limited (default 100).
- **FR-006**: Homepage, webhook, callback, return and logo addresses MUST be `http` or `https` addresses. App names, descriptions and every other app-supplied value MUST be shown as plain text wherever they appear.
- **FR-007**: Uploaded and fetched logos MUST be verified to be images, limited in size (default 1 MB), resized to 256×256 and stored by Gitea; app pages MUST never load a logo from another host.
- **FR-008**: Generating an app key MUST return the private key exactly once and keep only what is needed to verify signatures, a fingerprint, and creation and last-use times. An app MUST have at most two active keys. Deleting a key MUST take effect on the next request.
- **FR-009**: Client secrets and webhook secrets MUST be shown only when created or regenerated, and MUST NOT appear in pages, API responses, delivery records, logs or audit entries afterwards.

#### App credentials

- **FR-010**: The app endpoints MUST accept only an app credential, and an app credential MUST NOT be accepted anywhere else.
- **FR-011**: An app credential MUST be accepted only if it names an app, is signed with an active key **belonging to that app**, uses the one required signature scheme, carries issue and expiry times, expires no more than 10 minutes after issue, and is within its validity allowing 60 seconds of clock skew. The request then runs for that app only.
- **FR-012**: Through the app endpoints an app MUST be able to read its own registration and its own installations and request tokens for them, and MUST NOT be able to learn of or act on another app's installations.
- **FR-013**: App credentials of an app suspended instance-wide MUST be refused.

#### Installations

- **FR-014**: Public apps MUST be listed in an app directory and be installable on any organization by its owners and on any user account by that user. Private apps MUST be visible to and installable only on the app owner's own account.
- **FR-015**: The install screen MUST show the app's name, owner, permissions and events in plain language and MUST require an explicit confirmation by an owner of the target account.
- **FR-016**: An installation MUST record the permissions and events its owner approved, and a repository selection: all repositories of the account (including later ones) or selected repositories. Selected repositories MUST belong to the installation's account; this MUST be enforced on every path that changes the selection.
- **FR-017**: An app MUST have at most one installation per account.
- **FR-018**: Only owners of an installation's account (the user, for a user account) MUST be able to view its details, change its selection, approve changes, suspend, unsuspend or uninstall it. Requests naming an installation that does not belong to the addressed account MUST be answered as not found.
- **FR-019**: After installing, the owner MUST be sent only to a callback address registered for the app, with the installation's identifier.
- **FR-020**: Repository admins MUST be able to see the installations covering their repository and request an app; the account's owners MUST be notified of the request.

#### Installation tokens

- **FR-021**: An app MUST be able to obtain an installation token for an installation that is not suspended. The token MUST carry the installation's approved permissions limited to the app's current permissions, on the repositories the installation covers.
- **FR-022**: A token request MAY narrow the token to named repositories within the installation and to lower permissions. A request for anything beyond the installation MUST be refused as a whole.
- **FR-023**: Installation tokens MUST expire after the configured lifetime, at most one hour, and MUST be revocable by the app. The token value MUST be shown only in the response that issues it.
- **FR-024**: Every request with an installation token MUST be checked against the present state: the token is refused when the installation is suspended or removed, the app is suspended or deleted, or the feature is off; a repository is reachable only while the installation still covers it; and a permission applies only while both the app and the installation's approval still include it.
- **FR-025**: Installation tokens MUST work on the REST API, Git over HTTP, LFS and the package registry, with the same limits on each.
- **FR-026**: Each permission category (metadata, contents, issues, pull requests, commit statuses, releases, packages, organization members) MUST be enforced on its own: holding one MUST NOT grant another. Metadata is always read; organization members is read at most.
- **FR-027**: An installation token MUST NOT allow anything outside those categories: no repository or organization administration (settings, collaborators, teams, webhooks, secrets, deploy keys, branch protection), no instance administration, no changes to the bot account, no creation of credentials, and no writes outside the installation. Outside its installation it MUST see no more than an anonymous visitor.
- **FR-028**: An app MUST be able to list the repositories its current token can reach.
- **FR-029**: Actions taken with an installation token MUST be attributed to the bot account.

#### Acting for a user

- **FR-030**: A user MUST be able to authorize an app through the instance's existing sign-in authorization flow using the app's client credentials and one of its registered callback addresses; consent MUST be asked on first use and name the app and its owner.
- **FR-031**: A user-to-server token MUST reach only repositories that are covered by an active installation of the app and readable by the user. On each such repository it MUST allow only what **both** the user's own access and the installation's permissions allow.
- **FR-032**: A user-to-server token MUST NOT carry the user's administrative roles and MUST NOT reach the user's settings, credentials, notifications, or anything outside the app's installations, other than the basic profile needed to sign the user in.
- **FR-033**: Tokens obtained with an app's client credentials MUST always be limited as in FR-031 and FR-032, whatever scope is requested.
- **FR-034**: User-to-server tokens MUST expire after the configured lifetime (default eight hours) with a refresh token valid 30 days. Users MUST be able to see and revoke their authorized apps; revocation, app suspension, app deletion and turning the feature off MUST end those tokens at once.
- **FR-035**: Content created with a user-to-server token MUST show the user as author together with a "via <app>" badge.

#### Events

- **FR-036**: An app MUST be able to subscribe, once for all installations, to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository and member events. An event MUST be selectable only when the app's permissions allow reading what the event carries.
- **FR-037**: An event MUST be delivered to an app only for an installation that is active, has approved that event, and covers the repository in which it happened.
- **FR-038**: Payloads MUST have the shape of repository webhook payloads plus the installation's identifier and account, and MUST be signed with the app's webhook secret in the same way repository webhooks are.
- **FR-039**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added, repositories removed) MUST be delivered to every app with an active webhook, regardless of subscriptions.
- **FR-040**: App owners MUST see recent deliveries and be able to redeliver one, subject to FR-037 at the time of redelivery.
- **FR-041**: Deliveries MUST follow the instance's existing rules, limits and retry behaviour for outgoing webhook requests.

#### Manifests

- **FR-042**: A signed-in user MUST be able to arrive from an external site with a manifest describing an app (name, homepage, description, logo address, webhook address and active flag, return address, callback addresses, visibility, permissions, events) for their account or an organization they own.
- **FR-043**: Receiving a manifest MUST only show a confirmation page; the app MUST be created only by a confirmation made inside Gitea that another site cannot trigger. The page MUST show the owning account and the return address that will receive the credentials.
- **FR-044**: Unusable manifest fields MUST be reported next to the field with the value received, and block creation.
- **FR-045**: After confirmation the user MUST be returned to the manifest's return address with a one-time code that is unguessable, single-use and valid 10 minutes. Exchanging it MUST return the App ID, client credentials, webhook secret and private key once.
- **FR-046**: Secrets awaiting exchange MUST NOT be recoverable by anyone but the holder of the code, and MUST NOT remain recoverable after the exchange or after the code expires.
- **FR-047**: When a logo address is given, in a manifest or in app settings, Gitea MUST fetch it without any credentials, within 10 seconds, up to the logo size limit and following at most five redirects, and MUST apply the instance's rules for outgoing requests to the address and to every redirect. Destinations those rules do not permit (by default loopback, private and link-local addresses) MUST NOT be contacted unless a site administrator has permitted them.
- **FR-048**: A failed logo fetch MUST be reported by reason only (not permitted, unreachable, HTTP status, not an image, too large, timed out). The fetched content MUST NOT be shown, stored or logged unless it is a valid image.

#### Changing an app

- **FR-049**: App owners MUST be able to change an app's details, permissions, events, webhook settings and visibility.
- **FR-050**: Added or raised permissions and added events MUST NOT apply to an existing installation until an owner of that installation approves them. Removed or lowered permissions and removed events MUST apply to all installations and existing tokens immediately.
- **FR-051**: When permissions or events change, owners of every installation MUST be notified in-app and by email with the list of changes, and the installation page MUST mark the changed lines as **Updated** and offer approval where needed.
- **FR-052**: A public app MUST NOT be made private while it is installed on accounts other than its owner's.

#### Branch protection and statuses

- **FR-053**: Repository admins MUST be able to add the bot account of an app whose installation covers the repository to branch-protection push, merge and bypass allowlists. The entry MUST have effect only while the installation covers the repository and grants the permission the action needs.
- **FR-054**: Apps with *commit statuses: write* MUST be able to post commit statuses, and these MUST be usable as required status checks.

#### Administration, configuration and audit

- **FR-055**: These actions MUST be recorded in the audit log, with actor, target and change, and never with secrets: app created, updated (changed fields), deleted, suspended or unsuspended instance-wide; app key created or deleted; app created from a manifest; installation created, deleted, suspended, unsuspended, repositories changed, permission change approved; installation token issued (installation, repository count, permissions); user authorization granted or revoked.
- **FR-056**: Site administrators MUST be able to list all apps and suspend or unsuspend any app instance-wide.
- **FR-057**: The instance configuration MUST provide: feature on/off (default on), user-owned apps allowed (default on), installation token lifetime (default and maximum one hour), user-to-server token lifetime (default eight hours), apps per owner (default 100), logo size limit (default 1 MB).
- **FR-058**: With the feature off, all app pages and endpoints MUST be unavailable, all app-related credentials refused and no events delivered; existing data MUST be kept.
- **FR-059**: The instance MUST expose counts of apps registered, active installations, tokens issued and delivery outcomes for operators.
- **FR-060**: The API reference and user documentation MUST describe the new endpoints, the credential flows, and how app developers should verify installations.

### Key Entities

- **App**: An integration registered by a user or organization. Has identity (name, immutable slug, App ID), presentation (homepage, description, logo), requested permissions and events, webhook and callback settings, visibility, client credentials, and an instance-wide suspension state.
- **Bot account**: The account `<slug>[bot]` that belongs to exactly one app and is the author of what the app does on its own.
- **App key**: A signing key of one app; Gitea holds only the verifying half and a fingerprint. At most two per app.
- **Installation**: One app on one account. Records the approved permissions and events, the repository selection (all or selected, with the selected repositories), who installed it, and suspension state.
- **Installation token**: A short-lived credential for one installation, optionally narrowed in repositories and permissions; revocable.
- **User authorization**: A user's consent for one app to act on their behalf, and the user-to-server and refresh tokens issued under it.
- **Manifest code**: A single-use, short-lived code tying a confirmed manifest to the credentials its submitter may collect once.
- **Delivery**: One event sent to an app for one installation, with its outcome; can be redelivered.
- **App request**: A repository admin's request to the account's owners to install an app.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app by hand and obtain a working installation token in under 10 minutes, and from a manifest in under 1 minute with a single confirmation.
- **SC-002**: An organization owner can install an app on a chosen set of repositories in under 2 minutes, having seen every permission and event before confirming.
- **SC-003**: After an owner suspends or uninstalls an app, 100% of the app's subsequent requests for that account are refused, starting with the first request after the action completes.
- **SC-004**: In testing, 0 requests succeed with an app-related credential outside the repositories and permissions the installing owner approved, across the API, Git over HTTP, LFS and the package registry.
- **SC-005**: In testing, a token acting for a user never performs an action that the user could not perform themselves or that the installation does not permit.
- **SC-006**: No credential sent with a request by an app is valid for more than eight hours, and installation tokens for no more than one hour.
- **SC-007**: 100% of events delivered to an app concern repositories covered by an active installation at the time of delivery.
- **SC-008**: In testing, no app-related feature causes the instance to contact a destination that its rules for outgoing requests forbid, and no page shows content fetched from another host other than a validated logo.
- **SC-009**: Apps and their bot accounts consume 0 billed seats.
- **SC-010**: By June 2027, design-partner organizations have deactivated at least 30% of their machine users after installing a matching app.
- **SC-011**: Every action listed in FR-055 appears in the audit log within seconds, and no audit entry, log line or delivery record contains a private key, secret or token.

## Assumptions

### Decisions that depart from the PRD

Each of these resolves a place where the PRD, read literally, conflicts with its own goals G2–G4 or would expose data. They need confirmation at the design-partner review but the specification does not depend on it.

- **App credentials are bound to the app's own keys** (FR-011). PRD §9.2 looks the key up by fingerprint across the instance and then loads the app from the credential's issuer without tying the two together; any app's key holder could then act as any other app. The credential is valid only when the signing key belongs to the named app.
- **Suspension, uninstall and removals take effect on tokens already issued** (FR-024, Story 4). PRD FR-5 and FR-7 fix a token's reach at issue and keep it valid after suspension, which contradicts G4 and §7.7 ("its tokens stop working"). G4 wins: a running job fails when its installation is suspended.
- **Permission increases need the installation owner's approval** (FR-050). PRD §7.6 and FR-5 let an app owner raise permissions on every installation with only a notification, which defeats G2. Reductions still apply at once.
- **A user-to-server token is limited by the user's own access as well as the installation's** (FR-031). PRD FR-10 and §9.3 give it the installation's permissions on every repository the user can read, which would let a read-only member, or any instance user on a public repository, write through the app.
- **User-to-server tokens do not carry general account access or admin roles** (FR-032, FR-033). The PRD reuses the existing authorization grants "unchanged"; those grant broad access to the user's account.
- **Events respect the repository selection and the app's permissions** (FR-036, FR-037). PRD §9.4 selects installations by account and event only, which would send events from unselected repositories to the app.
- **Logo fetches obey the instance's outgoing-request rules, and response content is never shown** (FR-047, FR-048). PRD §7.2 asks that internal artifact servers work for any user's manifest and that the first 2 KB of a failed response be displayed; together these would let any user read internal services through Gitea. Internal hosts work once a site administrator permits them (the existing allow-list for outgoing requests); the failure message keeps the HTTP status and reason.
- **Selected repositories must belong to the installation's account** (FR-016, FR-018), stated explicitly because the PRD's management endpoints take bare repository and installation identifiers.
- **Branch-protection allowlists accept bots whose installation covers the repository** (FR-053), not every app installed on the owner as PRD FR-15 says.
- **The private key and client secret from a manifest are not kept in recoverable form** (FR-046). The PRD's data model has no place for them between creation and exchange; how they are produced for the exchange is left to planning.
- **Permission categories are enforced individually** (FR-026). The PRD says they map 1:1 to token scope categories; the existing token scopes are coarser (one `repository` category covers contents, pull requests and releases), so a 1:1 mapping would widen every grant.

### Open questions from the PRD, resolved

- **Install counts** are shown to site administrators and the app's owner only, not in the public directory, because they reveal which organizations use what.
- **Site administration** gets a separate Apps page; the user list is not given an extra filter.
- **Check runs are out of scope for 1.29.** The instance has no check-run concept outside Actions today. Commit statuses are in scope; the "check run" event and check-run posting follow with annotations in a later release.
- **The UI says "bot account".**

### Other assumptions

- User accounts can install apps as the PRD's concepts state; the account's user plays the owner role, and installation management exists for user accounts as it does for organizations.
- Installation tokens narrow by repository name within the installation's account.
- Packages belong to accounts, not repositories: under *All repositories* the packages permission covers the account's packages; under *Selected repositories* only packages linked to a selected repository.
- *Contents: write* includes workflow files, as it does for any user with write access; the install screen says so. A separate workflows permission is not part of this release.
- Wikis, projects, Actions, repository settings and other areas without a permission category are not reachable by apps in this release.
- The app's bot account is not added to teams or as a collaborator; its access comes only from installations.
- Public repositories and other public data are readable with an app-related token exactly as they are without one.
- Existing OAuth2 applications, personal access tokens and repository webhooks are unchanged.
- Outgoing requests made for apps (deliveries, logo fetches) reuse the instance's existing outgoing-request allow-list and proxy settings; no new allow-list is introduced.
- Expired tokens and codes, abandoned manifest logos and old deliveries are cleaned up on the instance's usual retention schedule.
- Out of scope, as in the PRD: marketplace, billing and reviews; federation across instances; hosting app code; replacing OAuth2 applications; fine-grained personal access tokens. Also out of scope: transferring an app to another owner.
- The seat and machine-user metrics (SC-009, SC-010) are measured with the instance's existing reporting; no new reporting is built for them.
