# Feature Specification: Gitea Apps — installable integrations with their own identity

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Gitea Apps — installable integrations with their own identity' (Draft v0.7, target release 1.29): apps registered by users or organizations, installed by account owners on all or selected repositories, authenticating with a private key exchanged for short-lived installation tokens, acting as their own bot account or on behalf of a signed-in user, receiving one event stream for all installations, creatable in one step from a manifest, and suspendable by owners and site administrators."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app and authenticate as it (Priority: P1)

Priya, an ordinary user, registers *ReleaseDesk* under her account (or under an organization she owns). She gives it a name, homepage, description, logo, webhook URL and secret, callback URL, the permissions and events it needs, and its visibility (private or public). Gitea creates the app and its bot account `releasedesk[bot]`, and shows the App ID and client credentials. She generates an app key, downloads the private key once, and her service uses it to prove it is ReleaseDesk.

**Why this priority**: Nothing else works without an app identity and a way for the app to authenticate. It replaces the first step of every machine-user setup.

**Independent Test**: Register an app, generate a key, sign a short app assertion with the private key and call "who am I" for apps; the response identifies ReleaseDesk. A tampered, expired or wrongly signed assertion is rejected.

**Acceptance Scenarios**:

1. **Given** Priya is signed in and user apps are allowed, **When** she submits the new-app form with valid values, **Then** the app and its bot account `<slug>[bot]` exist, and the App ID and client credentials are shown.
2. **Given** an app exists, **When** Priya generates a key, **Then** the private key is offered for download exactly once, and the key's fingerprint is listed in app settings.
3. **Given** an app with two active keys, **When** Priya tries to generate a third, **Then** she is told to delete one first.
4. **Given** an assertion signed with a valid key of app A but naming app B as issuer, **When** it is presented, **Then** it is rejected.
5. **Given** Priya deletes a key, **When** an assertion signed with that key is presented, **Then** it is rejected immediately.
6. **Given** another app already uses the slug `releasedesk`, or a user named `releasedesk[bot]` would collide, **When** Priya registers ReleaseDesk, **Then** registration fails with a clear message.
7. **Given** the bot account `releasedesk[bot]`, **When** anyone tries to sign in as it, create a personal token for it or count it as a seat, **Then** none is possible.

---

### User Story 2 - Install an app on selected repositories (Priority: P1)

Marcus, owner of `halvard`, opens ReleaseDesk's page from the App directory or a link, clicks **Install**, picks `halvard`, reads the permissions and events in plain language ("Read and write releases", "Receive push events"), and chooses *Selected repositories* (twelve of them) or *All repositories*. Gitea creates the installation and sends him to the app's callback URL with the installation ID.

**Why this priority**: Owners deciding what an app can reach (G2) is the core trust promise and the main ask from regulated customers.

**Independent Test**: Install a public app on an organization with a repository selection; the installation appears for the owner and for admins of the covered repositories, and the app can list it.

**Acceptance Scenarios**:

1. **Given** a public app, **When** an owner of any organization installs it, **Then** the installation is created with the chosen repository selection and the owner is redirected to the app's callback URL with the installation ID.
2. **Given** a private app owned by Priya, **When** Marcus tries to install it on `halvard`, **Then** it is refused; Priya can install it on her own account.
3. **Given** an installation with *All repositories*, **When** a new repository is created in the organization, **Then** it is covered by the installation.
4. **Given** a member who is not an owner, **When** they try to install, change the selection, suspend or uninstall, **Then** it is refused.
5. **Given** a repository admin, **When** they open repository settings → Apps, **Then** they see the installations covering the repository and can request an app; the organization owners are notified of the request.
6. **Given** an app is already installed on `halvard`, **When** Marcus installs it again, **Then** he is taken to the existing installation instead of creating a second one.

---

### User Story 3 - Use short-lived installation tokens as the bot (Priority: P1)

ReleaseDesk lists its installations, requests a token for `halvard`'s installation (optionally narrowed to some repositories and permissions), and uses it for the REST API, Git over HTTP, LFS and the package registry. Everything it does is attributed to `releasedesk[bot]`. When the token expires it requests another.

**Why this priority**: This is what lets teams retire machine users and long-lived broad tokens (G1, G3).

**Independent Test**: Issue a token for an installation with selected repositories and `contents: write`; push to a selected repository succeeds as the bot, push to an unselected repository and use of an ungranted permission fail, and the token stops working after its lifetime.

**Acceptance Scenarios**:

1. **Given** an installation token, **When** it is used on a repository in its list for an action within its permissions, **Then** the action succeeds and is attributed to the bot account.
2. **Given** an installation token, **When** it is used on a repository outside its list, or for an action needing a permission it lacks, **Then** the repository is treated as inaccessible or the action is refused.
3. **Given** a token request narrowing to two repositories and `issues: read`, **When** the token is issued, **Then** it carries exactly that; a request for more than the installation grants is refused.
4. **Given** a token issued more than one hour ago, **When** it is used, **Then** it is rejected.
5. **Given** a valid token, **When** the app revokes it, **Then** it stops working immediately.
6. **Given** an installation token, **When** it is used to call app-management or account-management endpoints (create tokens, change keys, manage the user account), **Then** it is refused.

---

### User Story 4 - Suspend or uninstall instantly (Priority: P1)

At 2 a.m. a bot misbehaves. The on-call owner presses **Suspend** on the installation page: the app's tokens stop working on the account and events stop flowing. **Unsuspend** restores it. **Uninstall** removes it. A site administrator can suspend an app instance-wide.

**Why this priority**: "One button that stops it" (G4) is a launch blocker for operations-heavy customers and the safety net for everything else.

**Independent Test**: With a valid installation token in hand, suspend the installation; the next request with that token fails and no further events are delivered for the account.

**Acceptance Scenarios**:

1. **Given** an active installation with outstanding tokens, **When** an owner suspends it, **Then** every outstanding token for it stops working at once, no new tokens are issued, and no events are delivered for the account except the `installation.suspended` lifecycle event.
2. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app can request new tokens and events resume; tokens revoked by the suspension stay revoked.
3. **Given** an installation, **When** an owner uninstalls it, **Then** its tokens stop working, user-to-server access through it ends, and the app receives `installation.deleted`.
4. **Given** an app, **When** a site admin suspends it instance-wide, **Then** its app assertions, installation tokens and user-to-server tokens are rejected everywhere until a site admin lifts the suspension.
5. **Given** an owner removes a repository from an installation's selection, **When** an existing token lists that repository, **Then** the token can no longer reach it.

---

### User Story 5 - Receive one event stream for all installations (Priority: P2)

ReleaseDesk subscribes once to push, release and pull-request events. It receives them for every repository covered by any of its active installations, at one webhook URL, signed with its secret, with an `installation` object identifying the installation and account. Priya sees recent deliveries in app settings and can redeliver.

**Why this priority**: Most integrations react to events; one stream removes per-repository webhook setup, but the app is useful through the API without it.

**Independent Test**: Install the app on two accounts, push to a covered repository in each and to an uncovered one; exactly two signed deliveries arrive, each with the right installation object.

**Acceptance Scenarios**:

1. **Given** an app subscribed to push, **When** someone pushes to a repository covered by an active installation, **Then** one delivery is sent with the repository-webhook payload plus `installation` (`id`, `account`), signed with the app's secret.
2. **Given** an installation with *Selected repositories*, **When** an event occurs in an organization repository not in the selection, **Then** nothing is delivered to the app.
3. **Given** an app without read access to issues, **When** Priya tries to subscribe to issue events, **Then** she is told the event needs that permission.
4. **Given** installation lifecycle changes (created, deleted, suspended, unsuspended, repositories added/removed), **When** they happen, **Then** the app receives the matching lifecycle event even if it subscribed to nothing.
5. **Given** a failed delivery, **When** Priya opens Recent deliveries, **Then** she sees request, response and status and can redeliver.

---

### User Story 6 - Act on behalf of a user (Priority: P2)

Lena signs in to ReleaseDesk with Gitea and, on first use, approves "ReleaseDesk wants to act on your behalf". ReleaseDesk lists the `halvard` repositories it can act on for her and cuts a release on `halvard/billing-api` as Lena. The release shows **Lena** as author with a **via ReleaseDesk** badge.

**Why this priority**: Needed by portal-style apps (Halvard's release portal), but bot-identity apps deliver value without it.

**Independent Test**: Authorize the app as a user with write access to one repository and read access to another, both covered by the installation; the user-to-server token can create a release in the first, cannot in the second, and the release shows the user with the app badge.

**Acceptance Scenarios**:

1. **Given** Lena authorizes the app, **When** the authorization completes, **Then** the app receives a user-to-server token valid for eight hours and a refresh token valid 30 days.
2. **Given** a user-to-server token, **When** it is used on a repository that is covered by an installation of the app and readable by Lena, **Then** it acts with the lesser of Lena's own access and the installation's permissions.
3. **Given** a repository Lena can read but that no installation of the app covers, or a repository covered but not readable by Lena, **When** the token is used on it, **Then** it is treated as inaccessible.
4. **Given** content (API commits, issues, comments, releases, reviews) created with a user-to-server token, **When** it is displayed, **Then** it shows Lena as author with a "via ReleaseDesk" badge.
5. **Given** Lena loses access to a repository or revokes the app in her settings, **When** the token is next used, **Then** the change applies immediately.

---

### User Story 7 - Create an app from a manifest (Priority: P2)

Priya's website has a **Create on Gitea** button that posts a manifest to Gitea while she is signed in. Gitea shows a confirmation page with the app as it will be created, the owning account and where it will redirect. She clicks **Create app**; Gitea creates the app and its first key and redirects to her site with a one-time code, which her site exchanges for the App ID, client credentials, webhook secret and private key.

**Why this priority**: Saves an afternoon per bot for teams shipping many integrations (G6); manual registration covers the need meanwhile.

**Independent Test**: Post a valid manifest, confirm, follow the redirect and exchange the code; the returned credentials authenticate as the new app. A second exchange of the same code fails.

**Acceptance Scenarios**:

1. **Given** a valid manifest posted by a signed-in user, **When** the confirmation page is shown, **Then** nothing has been created and nothing has been fetched from the logo URL yet; it shows every field, the owning account and the redirect destination.
2. **Given** the confirmation page, **When** Priya clicks **Create app**, **Then** the app and its first key are created and the browser is redirected to the manifest's redirect URL with a code.
3. **Given** a code, **When** it is exchanged within 10 minutes for the first time, **Then** the credentials and private key are returned; a later or repeated exchange fails.
4. **Given** a manifest with an unusable field, **When** the confirmation page is shown, **Then** the problem is shown next to that field together with the value Gitea received.
5. **Given** a logo URL that fails (bad status, not an image, too large, timeout, disallowed host), **When** Priya clicks **Create app**, **Then** the page shows the HTTP status, content type and size received (never the response body) and lets her create the app without a logo or fix the manifest.
6. **Given** a non-owner of an organization, **When** they post a manifest to that organization's endpoint, **Then** it is refused.

---

### User Story 8 - Evolve an app safely (Priority: P3)

Priya changes ReleaseDesk's permissions, events, webhook settings and visibility as the integration grows. Owners of every installation are notified (in-app and email) of permission or event changes, and the installation page marks changed lines **Updated**. Added or raised permissions and events take effect on an installation only after one of its owners accepts them.

**Why this priority**: Required for long-term operation but not for first use.

**Independent Test**: Raise `issues` from read to write; existing and new tokens for an installation still carry read until an owner accepts, then new tokens carry write.

**Acceptance Scenarios**:

1. **Given** Priya raises or adds a permission or event, **When** she saves, **Then** installation owners are notified, and each installation keeps its previously accepted permissions and events until one of its owners accepts.
2. **Given** Priya lowers or removes a permission or event, **When** she saves, **Then** it applies to every installation immediately, including outstanding tokens.
3. **Given** Priya switches a public app to private, **When** she saves, **Then** existing installations on other accounts keep working and owners are told; no new installations on other accounts are possible.
4. **Given** Priya changes the logo URL, **When** she saves, **Then** the logo is downloaded under the same rules as for manifests.

---

### User Story 9 - Let bots pass branch protection and post statuses (Priority: P3)

A repository admin adds `releasedesk[bot]` to a protected branch's push, merge or bypass allowlist. An app with *commit statuses: write* posts statuses that can be required checks.

**Why this priority**: Unblocks release and merge bots, building on stories 2 and 3.

**Independent Test**: Add the bot of an app installed on the repository's owner to a push allowlist; a push with its installation token to the protected branch succeeds; without the entry it fails.

**Acceptance Scenarios**:

1. **Given** an app installed on the repository's owner, **When** a repository admin searches allowlist candidates, **Then** its bot can be added; bots of apps not installed there are not offered.
2. **Given** an app with *commit statuses: write*, **When** it posts a status on a covered repository, **Then** the status is recorded and can satisfy a required status check.

---

### Edge Cases

- **Key belongs to another app**: an assertion whose key is not one of the issuer app's own keys is rejected, so one app can never act as another.
- **Algorithm or lifetime abuse**: assertions using any algorithm other than RS256, without a key ID, with `exp` more than 10 minutes after `iat`, or with `iat` more than 60 seconds in the future are rejected.
- **Running jobs at suspension**: a job using a token when its installation is suspended fails from its next request. This is deliberate (G4 overrides the PRD's FR-7 grace period).
- **Repository leaves the selection or the organization** (removed, transferred, deleted): tokens and events stop covering it immediately.
- **Private repository visibility**: events and repository lists for an installation never include repositories outside its coverage, even when the event's actor or payload mentions them.
- **App deleted**: installations, keys, tokens and user authorizations are removed. The bot account is deactivated, not deleted, so past content keeps its author, and the slug stays reserved while the deactivated bot exists, so a new app cannot take over the old bot's name and history.
- **Owner leaves**: an app owned by a user who is deleted is deleted with them; an app owned by an organization stays when individual owners leave.
- **Max apps reached**: registration beyond the per-owner limit (default 100) is refused with the limit stated.
- **Feature disabled** (`ENABLED = false`): app pages, app endpoints and app/installation/user-to-server tokens are all rejected; data is kept for when it is re-enabled.
- **User apps disallowed** (`ALLOW_USER_APPS = false`): existing user-owned apps keep working, new ones cannot be registered under user accounts; organization owners can still register under organizations.
- **Logo redirects**: each of up to five redirects is re-checked against the instance's outbound host policy; a sixth redirect or a redirect to a disallowed host fails the download.
- **Manifest posted from a hostile site**: posting a manifest only shows the confirmation page; no outbound request is made and nothing is created until the user clicks **Create app** on Gitea's own CSRF-protected page.
- **Webhook URL**: app webhook deliveries follow the same outbound host policy as repository webhooks.
- **Lost private key**: the owner generates a new key; there is no way to recover a private key.
- **Bot in allowlists after uninstall**: allowlist entries stay but grant nothing, since the bot has no valid token for the account.
- **Concurrent token issue**: issuing many tokens is allowed; each is independently revocable and expires on its own.

## Requirements *(mandatory)*

### Functional Requirements

#### Registration and identity

- **FR-001**: Any user MUST be able to register apps under their own account when user apps are allowed (default); organization owners MUST be able to register apps under the organization. Each owner MAY have at most the configured number of apps (default 100).
- **FR-002**: An app MUST have a name, an instance-unique slug, homepage, description, optional logo, permissions, subscribed events, webhook URL, secret and active flag, one or more callback URLs, and visibility (private or public).
- **FR-003**: Registering an app MUST create a bot account named `<slug>[bot]` of the Bot user type that cannot sign in, cannot hold personal tokens, SSH keys or passwords, and does not use a seat.
- **FR-004**: Registration MUST show the App ID and client credentials. Client secrets and webhook secrets MUST be stored so they cannot be read back from storage in plain text by database readers.
- **FR-005**: App owners (the user, or owners of the owning organization) MUST be the only ones who can edit an app, manage its keys, view its deliveries and delete it.

#### Keys and app authentication

- **FR-006**: Generating a key MUST return the private key once in PEM and keep only the public key and its SHA-256 fingerprint. An app MAY have at most two active keys; deleting a key MUST take effect immediately.
- **FR-007**: App-level endpoints (the authenticated app, its installations, one installation, issuing installation tokens) MUST accept only an app assertion signed with RS256 by one of the app's own active keys, identified by the key fingerprint, with issuer equal to that app's ID, lifetime at most 10 minutes and at most 60 seconds of clock skew. They MUST reject every other credential type.
- **FR-008**: App assertions MUST be rejected for apps that are suspended instance-wide or deleted, and when the feature is disabled.

#### Installations

- **FR-009**: Owners of an organization MUST be able to install a public app on it; users MUST be able to install a public app on their own account. A private app MUST be installable only on its owner's account.
- **FR-010**: Before installing, the owner MUST see the app's permissions and events in plain language and choose *All repositories* (including later ones) or *Selected repositories*. An app MUST have at most one installation per account.
- **FR-011**: After installing, the owner MUST be redirected to one of the app's registered callback URLs with the installation ID.
- **FR-012**: Only owners of the installation's account MUST be able to change the repository selection, accept updated permissions, suspend, unsuspend and uninstall.
- **FR-013**: Repository admins MUST see the installations covering their repository and MUST be able to request an app; owners of the account MUST be notified of the request.
- **FR-014**: Site admins MUST be able to list all apps and suspend or unsuspend any app instance-wide.

#### Installation tokens

- **FR-015**: Issuing an installation token MUST compute its repositories and permissions from the installation's currently accepted permissions and repository selection; the request MAY narrow repositories (by name, within the selection) and permissions (at most the computed ones), and a request exceeding them MUST be refused.
- **FR-016**: Installation tokens MUST expire after the configured lifetime (default and maximum one hour) and MUST be revocable by the app.
- **FR-017**: At every use, an installation token MUST grant no more than the intersection of what it was issued with and the installation's current accepted permissions and selection. Suspension, uninstall, instance-wide suspension and app deletion MUST invalidate outstanding tokens immediately.
- **FR-018**: Installation tokens MUST work on the REST API, Git over HTTP, LFS and the package registry, acting as the bot account, limited to their repositories and permissions; they MUST NOT be usable for app, key, token, account or site administration endpoints.
- **FR-019**: The app MUST be able to list the repositories its current installation token can access.
- **FR-020**: Permission categories MUST be metadata (always read), contents, issues, pull requests, commit statuses, releases, packages and organization members (read only), each `none`, `read` or `write`, mapping to the existing token scope categories.

#### Acting for a user

- **FR-021**: Users MUST be able to authorize an app through the existing "Sign in with Gitea" authorization flow, using the app's client credentials and registered callback URLs, with an explicit consent screen on first use.
- **FR-022**: User-to-server tokens MUST be valid for the configured lifetime (default eight hours) with refresh tokens valid 30 days, and MUST be revocable by the user in their settings.
- **FR-023**: A user-to-server token MUST reach only repositories covered by an active installation of the app and readable by the user, and on each MUST grant the lesser of the user's current access and the installation's accepted permissions.
- **FR-024**: Content created with a user-to-server token (commits through the API, issues, comments, releases, reviews) MUST show the user as author with a "via <app>" badge.

#### Events

- **FR-025**: An app MUST be able to subscribe once, for all installations, to push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository and member events. Subscribing to an event MUST require read access to the category it reveals.
- **FR-026**: Events MUST be delivered only for repositories covered by an active installation, with the same payload as repository webhooks plus an `installation` object (`id`, `account`), signed with the app's secret using the existing HMAC-SHA256 signature header, under the existing webhook delivery, retry and outbound host rules.
- **FR-027**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added and removed) MUST always be delivered.
- **FR-028**: App settings MUST list recent deliveries with request, response and status, and allow redelivery.

#### Manifests

- **FR-029**: A signed-in user MUST be able to post a manifest (name, url, description, logo_url, hook_attributes, redirect_url, callback_urls, public, default_permissions, default_events) to their account's or an owned organization's manifest endpoint, and see a confirmation page with the app as it will be created, the owning account and the redirect destination. Nothing MUST be created or fetched before the user confirms on that page.
- **FR-030**: Each manifest field that cannot be used MUST be reported next to the field with the value received.
- **FR-031**: Confirming MUST create the app and its first key and redirect to the manifest's redirect URL with a code that is single-use and valid 10 minutes; exchanging it MUST return the App ID, client credentials, webhook secret and private key.

#### Logos

- **FR-032**: When a logo URL is given (manifest or app settings), Gitea MUST download it once, convert it to a 256×256 image in its own storage and never hot-link it. The download MUST follow at most five redirects, re-check every hop against the instance's outbound host policy, time out after 10 seconds and accept at most the configured size (default 1 MB).
- **FR-033**: A failed logo download MUST report the HTTP status, content type and size received, and MUST NOT reveal any part of the response body.
- **FR-034**: Owners MUST also be able to upload a logo file directly.

#### App changes

- **FR-035**: When an app's permissions or events change, owners of every installation MUST be notified in-app and by email of what changed, and the installation page MUST mark changed lines **Updated**.
- **FR-036**: Added or raised permissions and events MUST take effect for an installation only after one of its owners accepts them; removed or lowered ones MUST take effect immediately.

#### Branch protection and statuses

- **FR-037**: Repository admins MUST be able to add bot accounts of apps installed on the repository's owner to branch-protection push, merge and bypass allowlists.
- **FR-038**: Apps with *commit statuses: write* MUST be able to post commit statuses that can satisfy required status checks.

#### Directory, configuration and audit

- **FR-039**: An App directory MUST list public apps to signed-in users. Install counts MUST be visible only to the app's owners and site admins.
- **FR-040**: An instance-level `[apps]` configuration MUST control: enabled (default on), user apps allowed (default on), installation token lifetime (default and maximum 1h), user token lifetime (default 8h), maximum apps per owner (default 100), maximum logo size (default 1 MB).
- **FR-041**: These actions MUST be recorded as audit events: app created, updated (with changed fields), deleted; key created and deleted; installation created, deleted, suspended, unsuspended; repository selection updated; permission update accepted; app suspended and unsuspended instance-wide; installation token issued (installation, repository count, permissions).

### Key Entities

- **App**: an integration registered by a user or organization (its owner). Name, slug, description, homepage, logo, permissions, events, webhook settings, callback URLs, visibility, bot account, client credentials, instance-wide suspension state.
- **App key**: a public key and its fingerprint belonging to one app; at most two active per app; records creation and last use.
- **Bot account**: the app's own non-human user `<slug>[bot]`, author of everything done with installation tokens.
- **Installation**: one app on one account. Repository selection (all or selected), accepted permissions and events, pending permission update, installer, suspension state and who suspended it.
- **Installation repository**: a repository chosen in a *Selected repositories* installation.
- **Installation token**: short-lived credential for one installation; repositories, permissions, expiry; only a hash and its last characters are kept.
- **User authorization**: a user's consent for an app to act for them, with its user-to-server and refresh tokens.
- **Manifest code**: single-use, 10-minute code linking a manifest-created app to the developer's site; only a hash is kept.
- **App delivery**: an event sent to an app's webhook for one installation, with its request, response and status.
- **App request**: a repository admin's request that owners install an app.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer registers an app, generates a key and makes a first authenticated call as an installation in under 15 minutes without reading code.
- **SC-002**: A developer creates a fully configured app from a manifest in under 1 minute and one confirmation click.
- **SC-003**: An owner installs an app on selected repositories in under 2 minutes, and 100% of the time can see every permission and event before confirming.
- **SC-004**: After suspend or uninstall, 100% of the app's subsequent requests and event deliveries for that account are refused or withheld; none succeeds after the owner sees the confirmation.
- **SC-005**: No credential an app sends with a request is valid for more than 8 hours (installation tokens: 1 hour).
- **SC-006**: In security testing, no installation or user-to-server token reaches a repository, permission or event outside its installation's coverage and, for user tokens, outside the user's own access.
- **SC-007**: Bot accounts use zero seats.
- **SC-008**: 30% of design-partner machine users are deactivated after a matching app was installed, by June 2027.
- **SC-009**: At least 99% of app event deliveries to reachable endpoints succeed, the same as repository webhooks.

## Assumptions

Decisions taken without stakeholder input, where the PRD was silent, open or in conflict with its own goals:

- **Suspension revokes outstanding tokens (overrides PRD FR-7)**: G4 and Ondine's "one button that stops it" outweigh letting running jobs finish. A job interrupted by suspension fails and can be re-run after unsuspension.
- **App assertion key must belong to the issuer app**: the PRD looks up the key by fingerprint and the app by issuer separately; without checking they match, any app could act as any other. Only RS256 is accepted.
- **User-to-server tokens grant the lesser of user and installation access (overrides PRD FR-10)**: carrying the installation's permissions would let a read-only member like Lena write through an app. Consistent with GitHub's prior art for user-to-server tokens.
- **Permission increases need owner acceptance (refines PRD 7.6/FR-5)**: otherwise an app owner could grant themselves new access to every installation without the owners' review, contradicting G2. Decreases apply at once. Same as GitHub Apps.
- **Events limited to covered repositories (refines PRD 9.4)**: a *Selected repositories* installation must not receive events, including private-repository content, for repositories the owner did not select. Subscribing to an event requires read on the category it reveals.
- **Tokens re-checked at use**: the repository selection and accepted permissions are re-checked on every request, so removing a repository or lowering a permission is immediate rather than waiting up to an hour.
- **Logo downloads follow the instance's outbound host policy** (the existing `[security]` allowed host list and egress mode used by webhooks): internal artifact servers such as Tessaract's work once a site admin allows their host, and every redirect hop is re-checked.
- **Logo errors never echo the response body (overrides PRD 7.2's "first 2 KB")**: showing fetched content would turn the logo fetcher into a way to read internal services. Status, content type and size are enough to fix a manifest.
- **Logo is fetched only after confirmation**: manifests arrive by cross-site form post, so fetching while rendering the confirmation page would let any website make Gitea call arbitrary hosts on a signed-in user's behalf.
- **Check runs deferred to 1.30 (PRD open question 3)**: Gitea has no check-run model today; 1.29 covers commit statuses only and the check-run event is not offered.
- **Install counts visible only to app owners and site admins (open question 1)**: avoids revealing which organizations use which vendors.
- **Admin UI (open question 2)**: a separate **Site administration → Apps** page; bot accounts also appear in the user list with the existing Bot type filter.
- **Naming (open question 4)**: "bot" in the UI, matching the `[bot]` suffix and the existing Bot user type.
- **One installation per app per account**, as on GitHub.
- **App deletion**: removes installations, keys, tokens and authorizations; the bot account is deactivated rather than deleted so past content keeps its author.
- **App owners cannot transfer apps** to another owner in 1.29.
- **Existing OAuth2 applications, personal access tokens and repository webhooks** are unchanged.
- **Federation, a marketplace, billing, hosting app code, and fine-grained personal tokens** are out of scope (PRD non-goals).
- **Dependencies**: reuses the existing OAuth2 provider, webhook delivery queue and retry policy, avatar storage, notification and email system, branch protection and audit log.
