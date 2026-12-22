# Feature Specification: Gitea Apps — installable integrations with their own identity

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Gitea Apps — installable integrations with their own identity (PRD Draft v0.7, target release 1.29)."

## User Scenarios & Testing *(mandatory)*

Personas used below (from the PRD): **Priya**, app developer building *ReleaseDesk*; **Marcus**, owner of the `halvard` organization; **Lena**, `halvard` member with read access to most repositories and write access to two; **repository admins**; **Aditya**, site administrator.

### User Story 1 - Register an app with its own bot identity (Priority: P1)

Priya registers *ReleaseDesk* under her account (or an organization she owns). She gives it a name, homepage, description, logo, webhook URL and secret, callback URLs, the permissions and events it needs, and its visibility (private or public). Gitea creates the app together with a bot account `releasedesk[bot]`, shows the App ID and client credentials, and lets her generate an app key whose private half she downloads once.

**Why this priority**: Nothing else works without a registered app, its bot identity and a key. It is the foundation of G1 (integrations without machine users).

**Independent Test**: Register an app through settings, generate a key, and verify the app, the bot account and the key fingerprint are listed, that the private key is offered exactly once, and that the bot account cannot sign in and uses no seat.

**Acceptance Scenarios**:

1. **Given** Priya is signed in and user apps are allowed, **When** she submits the new-app form with valid values, **Then** the app is created with a unique slug, a bot account `<slug>[bot]` exists, and the App ID and client credentials are shown.
2. **Given** an app exists, **When** Priya generates an app key, **Then** she downloads the private key once, the key's fingerprint is listed in app settings, and the private key can never be shown or downloaded again.
3. **Given** the app already has two active keys, **When** Priya tries to generate a third, **Then** the request is refused with a message telling her to delete a key first.
4. **Given** Priya is a member but not an owner of an organization, **When** she tries to register an app under that organization, **Then** she is refused.
5. **Given** an owner already has the configured maximum number of apps, **When** a new app is registered for that owner, **Then** it is refused with a clear message.
6. **Given** another app already uses the slug, **When** Priya registers an app with the same name, **Then** she is asked to choose a different name.
7. **Given** someone tries to sign in as `releasedesk[bot]` or create a personal access token for it, **Then** both are refused.

---

### User Story 2 - Install an app on an organization with a repository selection (Priority: P1)

Marcus finds ReleaseDesk in the App directory (or via a link from Priya), clicks **Install**, picks the `halvard` organization, reads the permissions and events in plain language, chooses *All repositories* or *Selected repositories*, and installs. He is redirected to the app's callback URL with the installation ID.

**Why this priority**: Owner consent and repository scoping are the core of G2 and the main ask of Corvina Health. Without an installation an app can reach nothing.

**Independent Test**: Install a public app on an organization with three selected repositories; verify the installation lists exactly those repositories, the install screen listed every permission and event, and the callback received the installation ID.

**Acceptance Scenarios**:

1. **Given** a public app and Marcus owns `halvard`, **When** he installs it with *Selected repositories* = `billing-api`, `ledger`, **Then** an installation is created covering exactly those two repositories and he is redirected to a registered callback URL with `installation_id`.
2. **Given** an installation with *All repositories*, **When** a new repository is created in `halvard`, **Then** the installation covers it automatically.
3. **Given** a private app owned by Priya, **When** Marcus tries to install it on `halvard`, **Then** the app is not offered and a direct install attempt is refused.
4. **Given** Lena is a member but not an owner of `halvard`, **When** she tries to install an app on `halvard`, **Then** she is refused.
5. **Given** an installation, **When** Marcus adds or removes selected repositories or switches between *All* and *Selected*, **Then** the change applies to tokens issued afterwards and the app receives an `installation_repositories` event.
6. **Given** an app is already installed on `halvard`, **When** Marcus installs it again, **Then** he is taken to the existing installation instead of creating a second one.
7. **Given** a repository admin of `halvard/billing-api`, **When** they open the repository's **Apps** settings tab, **Then** they see the installations covering the repository and can request an app, which notifies the organization owners.

---

### User Story 3 - App authenticates and acts as its bot with short-lived tokens (Priority: P1)

ReleaseDesk signs a short-lived App JWT with its private key, lists its installations, and requests a one-hour installation token for `halvard`. It uses that token on the REST API, Git over HTTP, LFS and the package registry, acting as `releasedesk[bot]`, limited to the installation's repositories and the app's permissions.

**Why this priority**: This is the replacement for machine-user tokens (G1, G3). Together with Stories 1 and 2 it forms the MVP.

**Independent Test**: With a generated key, sign a JWT, request an installation token, push a tag over Git HTTP to a selected repository, and confirm the push is attributed to the bot; then confirm the same token cannot read a repository outside the selection and expires after one hour.

**Acceptance Scenarios**:

1. **Given** a valid App JWT, **When** the app lists its installations, **Then** it sees only its own installations.
2. **Given** a valid App JWT, **When** the app requests a token for one of its installations, **Then** it receives a token that expires within one hour, together with the list of repositories and the permissions it carries.
3. **Given** the request narrows the token to one repository and to `contents: read`, **Then** the token carries exactly that; **When** the request asks for a repository outside the selection or a permission above the app's, **Then** the request is refused.
4. **Given** an installation token with `contents: write` on `billing-api`, **When** it is used to push over Git HTTP, **Then** the push succeeds and is attributed to `releasedesk[bot]`; **When** it is used on a repository outside the token's list, **Then** the repository is treated as not found.
5. **Given** an installation token, **When** it is used to call an endpoint that needs a permission the token lacks, **Then** the request is refused.
6. **Given** an App JWT, **When** it is used on any endpoint outside the app endpoints, **Then** it is rejected; **Given** an installation token, **When** it is used on app endpoints, **Then** it is rejected.
7. **Given** an App JWT whose lifetime exceeds 10 minutes, which has expired, whose signing key was deleted, or whose key belongs to a different app than the one it claims to be, **Then** it is rejected.
8. **Given** an app is mid-rotation with two active keys, **When** it signs with either key, **Then** authentication succeeds.
9. **Given** an installation token, **When** the app revokes it through the API, **Then** it stops working immediately.

---

### User Story 4 - Suspend or uninstall an app instantly (Priority: P1)

At 2 a.m. ReleaseDesk misbehaves. The on-call owner of `halvard` opens the installation page and clicks **Suspend**. The app immediately stops receiving events for `halvard` and every token it holds for `halvard` stops working. Later the owner unsuspends it, or uninstalls it entirely. Aditya can suspend an app across the whole instance.

**Why this priority**: G4 and the Ondine Energy ask; an integration model without a kill switch is not safe to adopt.

**Independent Test**: Issue an installation token, suspend the installation, and confirm the token is rejected on the very next request and no further deliveries are queued for the account.

**Acceptance Scenarios**:

1. **Given** an active installation and an unexpired installation token, **When** an owner suspends the installation, **Then** the token is rejected on its next use, new tokens cannot be issued for the installation, and no events for the account are delivered.
2. **Given** a suspended installation, **When** the owner unsuspends it, **Then** the app can request new tokens and event delivery resumes; tokens issued before the suspension do not come back.
3. **Given** an installation, **When** the owner uninstalls it, **Then** all its tokens stop working, user-to-server access through it ends, and the app receives `installation.deleted`.
4. **Given** an app, **When** Aditya suspends it instance-wide, **Then** all its installation tokens and user-to-server tokens stop working, its App JWTs are rejected, no deliveries are sent, and it cannot be installed anywhere until unsuspended.
5. **Given** a user-to-server token acting through a suspended installation, **Then** it no longer reaches that account's repositories.

---

### User Story 5 - Receive one event stream for all installations (Priority: P2)

ReleaseDesk subscribes once to push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository and member events, and receives them for every installation, each payload carrying the installation it belongs to. Priya sees recent deliveries in app settings and can redeliver.

**Why this priority**: Most integrations react to events; without this the app needs per-repository webhooks again. It builds on Stories 1–3.

**Independent Test**: Subscribe the app to push, install it on two organizations, push to a selected repository in each, and confirm two signed deliveries with the right installation object appear in Recent deliveries; push to an unselected repository and confirm nothing is delivered.

**Acceptance Scenarios**:

1. **Given** the app subscribes to push and is installed on `halvard` with `billing-api` selected, **When** someone pushes to `billing-api`, **Then** the app receives one push delivery with the same payload shape as a repository webhook plus an `installation` object (`id`, `account`), signed with the app's webhook secret.
2. **Given** the same installation, **When** someone pushes to a `halvard` repository that is not selected, **Then** nothing is delivered.
3. **Given** a delivery failed, **When** Priya clicks **Redeliver**, **Then** it is sent again and both attempts appear in Recent deliveries.
4. **Given** any installation change (created, deleted, suspended, unsuspended, repositories added or removed), **Then** the matching lifecycle event is delivered even if the app did not subscribe to it.
5. **Given** an event in a private repository, **Then** it is delivered only to apps whose installation covers that repository and whose permissions allow reading the related content.

---

### User Story 6 - App acts on behalf of a signed-in user (Priority: P2)

Lena signs in to ReleaseDesk with Gitea and approves "ReleaseDesk wants to act on your behalf". ReleaseDesk lists the `halvard` repositories she can reach through it, and when she clicks **Cut release** on `halvard/billing-api` the release is created with Lena as author and a **via ReleaseDesk** badge.

**Why this priority**: Halvard's release-portal ask; important but only for apps with their own UI, and it builds on the installation model.

**Independent Test**: Authorize the app as Lena, create a release on a repository where she has write access and confirm it shows Lena with the badge; try the same on a repository where she has only read access and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** the app is installed on `halvard`, **When** Lena authorizes it, **Then** the app receives a token acting as Lena that expires after the configured user-token lifetime, plus a refresh token valid 30 days.
2. **Given** Lena's user-to-server token, **When** the app lists repositories, **Then** it sees only repositories that Lena can read **and** that are covered by an installation of the app.
3. **Given** Lena has write access to `billing-api` and the installation grants `releases: write`, **When** the app creates a release with her token, **Then** the release shows Lena as author with a "via ReleaseDesk" badge.
4. **Given** Lena has only read access to `halvard/ledger` while the installation grants `releases: write`, **When** the app tries to create a release there with her token, **Then** it is refused, because the token never exceeds what Lena herself may do.
5. **Given** the installation grants only `issues: read`, **When** the app tries to comment as Lena, **Then** it is refused, because the token never exceeds what the installation allows.
6. **Given** Lena revokes the app's authorization in her settings, **Then** its access and refresh tokens stop working immediately.

---

### User Story 7 - Create an app from a manifest in one click (Priority: P2)

Tessaract's internal tools team puts a **Create on Gitea** button on their bot's website. It sends the manifest to Gitea while the developer is signed in. Gitea shows a confirmation page with the app as it will be created, including the logo it fetched and any problems next to the affected fields. After **Create app**, the developer is redirected back with a one-time code that the website exchanges for the App ID, client credentials, webhook secret and private key.

**Why this priority**: G6 and the Tessaract ask; it accelerates registration but Story 1 already covers the capability.

**Independent Test**: Submit a manifest from an external page, confirm the preview, follow the redirect, exchange the code once successfully and a second time unsuccessfully.

**Acceptance Scenarios**:

1. **Given** a valid manifest posted while signed in, **When** the confirmation page renders, **Then** it shows every field as it will be created and nothing has been created yet.
2. **Given** the developer clicks **Create app**, **Then** the app, its bot account and its first key are created and the browser is redirected to `redirect_url` with a code.
3. **Given** a code, **When** it is exchanged within 10 minutes, **Then** the response contains the App ID, client credentials, webhook secret and private key; **When** it is exchanged a second time or after 10 minutes, **Then** it is refused.
4. **Given** a manifest with an unusable field (unknown permission, invalid URL, unknown event), **Then** the confirmation page shows the problem next to the field together with the received value, and **Create app** is disabled until the manifest is fixed.
5. **Given** a `logo_url` that redirects up to five times to an allowed host serving a valid image within limits, **Then** the logo is downloaded, resized to 256×256 and shown on the confirmation page.
6. **Given** a `logo_url` (or any redirect hop) pointing to a host the instance's outbound-request policy does not allow, **Then** the logo is not fetched and the page explains the host is not allowed.
7. **Given** a logo download that fails (non-image, too large, timeout, error status), **Then** the page shows the HTTP status, content type and reason, but never the response body.

---

### User Story 8 - App owner changes permissions and installation owners approve (Priority: P3)

Priya adds `issues: write` to ReleaseDesk. Every installation owner is notified (in-app and email) with the list of changes, and the installation page marks changed lines as **Updated**. Reduced permissions and event changes take effect right away; additional permissions take effect for an installation only once its owner accepts them.

**Why this priority**: Needed for apps to evolve safely, but not for first adoption.

**Independent Test**: Install an app, add a permission as the app owner, confirm new tokens do not carry it until the installation owner accepts, then accept and confirm they do.

**Acceptance Scenarios**:

1. **Given** an installation, **When** Priya removes a permission, **Then** tokens issued afterwards no longer carry it and owners are notified.
2. **Given** an installation, **When** Priya adds or raises a permission, **Then** owners are notified, the installation shows the request as pending with changed lines marked **Updated**, and new tokens keep the previously accepted permissions until an owner accepts.
3. **Given** a pending permission request, **When** Marcus accepts it, **Then** tokens issued afterwards carry the new permissions and an audit event is recorded.
4. **Given** Priya changes subscribed events, **Then** owners are notified of the change.
5. **Given** a public app with installations on other accounts, **When** Priya makes it private, **Then** existing installations keep working but it can no longer be newly installed outside her account.

---

### User Story 9 - Bots in branch protection and required checks (Priority: P3)

A repository admin adds `releasedesk[bot]` to the push and merge allowlists of a protected branch, and requires the status context that ReleaseDesk posts.

**Why this priority**: Unblocks release and merge bots on protected branches; useful once apps are installed.

**Independent Test**: Install an app with `commit statuses: write`, add its bot to the push allowlist of a protected branch, push with an installation token and post a status that is a required check.

**Acceptance Scenarios**:

1. **Given** an app installed with a selection covering the repository, **When** a repository admin edits branch protection, **Then** the app's bot can be picked for push, merge and bypass allowlists.
2. **Given** an app not installed on the repository's owner or whose installation does not cover the repository, **Then** its bot cannot be added to allowlists.
3. **Given** the bot is in the push allowlist, **When** the app pushes with an installation token that has `contents: write`, **Then** the push to the protected branch succeeds; without `contents: write` it fails even though the bot is allowlisted.
4. **Given** an app with `commit statuses: write`, **When** it posts a status, **Then** the status can be selected as a required status check.

---

### User Story 10 - Site administration (Priority: P3)

Aditya configures the `[apps]` settings, sees all apps under **Site administration → Apps**, and suspends any app instance-wide.

**Why this priority**: Operational control; the instance-wide kill switch is covered by Story 4.

**Independent Test**: Disable apps through configuration and confirm the UI, API and app tokens are unavailable; re-enable and confirm they work again.

**Acceptance Scenarios**:

1. **Given** apps are disabled in configuration, **Then** app settings pages, the directory, the app API endpoints, App JWTs and installation tokens are all unavailable.
2. **Given** user apps are disallowed, **Then** ordinary users cannot register apps under their account, while organization owners still can.
3. **Given** the admin apps page, **Then** Aditya sees every app with its owner, visibility, install count and suspension state, and can suspend or unsuspend it.

---

### Edge Cases

- **Repository leaves the selection or is deleted/transferred** while a token lists it: the token immediately stops reaching it; a repository transferred to another account is no longer covered by the old account's installation.
- **Repository made private or public**: coverage follows the installation selection only; visibility does not widen what a token reaches beyond its list.
- **Key deleted while JWTs are in flight**: JWTs signed with the deleted key are rejected immediately; installation tokens already issued are not affected.
- **JWT `kid` belongs to app A but `iss` names app B**: rejected.
- **Clock skew**: `iat`/`exp` tolerate 60 seconds; JWTs with lifetime above 10 minutes are rejected.
- **Installation account is deleted** (organization or user): the installation and its tokens are removed and `installation.deleted` is delivered.
- **App deleted**: all installations, tokens, keys, user authorizations and pending deliveries are removed; the bot account is kept as a ghost-like author so history remains readable, but it can no longer act.
- **App owner loses ownership** (user deleted, or organization owner removed): organization-owned apps remain manageable by the remaining owners; a user-owned app is deleted with its owner.
- **Bot account name collision**: a user named `<slug>[bot]` cannot exist because `[` and `]` are not allowed in user names, so bot names never collide with people.
- **Installer leaves the organization**: the installation stays; it belongs to the account, not to the person who installed it.
- **User-to-server token after the user loses access** to a repository: the next request is refused for that repository.
- **Lena is removed from `halvard`**: her user-to-server tokens no longer reach `halvard` repositories.
- **Manifest posted while signed out**: the developer is asked to sign in and then returns to the confirmation page with the manifest intact.
- **Manifest code exchanged concurrently**: exactly one exchange succeeds.
- **Logo URL redirect loop or more than five redirects**: download stops with a clear error.
- **Logo URL changed later in app settings**: the same download rules and outbound-host policy apply.
- **Event fires during suspension**: it is not queued and not delivered later on unsuspend.
- **Two tokens per installation**: an app may hold several valid tokens at once; each expires independently.
- **Installation token lifetime configured above 1 hour**: capped at 1 hour.

## Requirements *(mandatory)*

### Functional Requirements

#### Registration, identity and keys

- **FR-001**: Users MUST be able to register apps under their own account when user apps are allowed, and organization owners MUST be able to register apps under the organization.
- **FR-002**: System MUST limit the number of apps per owner to a configurable maximum (default 100).
- **FR-003**: Each app MUST have a slug unique on the instance and MUST get a bot account named `<slug>[bot]` that cannot sign in, cannot hold passwords or personal access tokens, and does not count as a seat.
- **FR-004**: Each app MUST have name, slug, homepage, description, logo, permissions, subscribed events, webhook URL, webhook secret, webhook active flag, callback URLs and visibility (private or public).
- **FR-005**: Permissions MUST be set per category with `none`, `read` or `write`: metadata (always read), contents, issues, pull requests, commit statuses, releases, packages, and organization members (read only).
- **FR-006**: Generating an app key MUST return the private key exactly once and keep only the public key and its fingerprint; an app MUST have at most two active keys, and deleting a key MUST take effect immediately.
- **FR-007**: The webhook secret and client secret MUST be stored so they cannot be read back in clear text from the database alone, and MUST NOT be shown again after creation, except that the app owner may regenerate them.
- **FR-008**: The app owner (the user, or owners of the owning organization) MUST be the only ones able to edit the app, manage keys and view deliveries.

#### Installation

- **FR-009**: Owners of an account MUST be able to install a public app on that account; a private app MUST be installable only on its owner's account.
- **FR-010**: The install screen MUST list every permission and subscribed event in plain language and require the owner to choose *All repositories* or *Selected repositories* before installing.
- **FR-011**: *All repositories* MUST cover repositories created later; *Selected repositories* MUST cover only the chosen ones.
- **FR-012**: After installing, the browser MUST be redirected to one of the app's registered callback URLs with the installation ID.
- **FR-013**: An app MUST have at most one installation per account.
- **FR-014**: Owners of the installation's account MUST be able to change the repository selection, suspend, unsuspend and uninstall.
- **FR-015**: Repository admins MUST see the installations covering their repository and MUST be able to request an app, which notifies the account owners.

#### App authentication and installation tokens

- **FR-016**: App endpoints MUST accept only an App JWT signed with RS256 by an active key of the app named in the JWT's issuer; the JWT MUST name its key, MUST have a lifetime of at most 10 minutes, and MUST be checked for expiry and issue time with 60 seconds of tolerance.
- **FR-017**: App JWTs MUST NOT be accepted anywhere outside the app endpoints, and installation or user tokens MUST NOT be accepted on the app endpoints.
- **FR-018**: An app MUST only be able to list and request tokens for its own installations.
- **FR-019**: An installation token MUST be computed at issue time from the app's accepted permissions and the installation's repository selection, and MUST NOT carry more than either.
- **FR-020**: The token request MAY narrow the token to named repositories within the selection and to permissions at or below the computed ones; requests for anything beyond MUST be refused.
- **FR-021**: Installation tokens MUST expire after the configured lifetime, at most 1 hour.
- **FR-022**: Installation tokens MUST work on the REST API, Git over HTTP, LFS and the package registry, acting as the app's bot account, limited to the token's repositories and permissions; repositories outside the token's list MUST be treated as not found.
- **FR-023**: Installation tokens MUST stop working immediately when the installation is suspended or uninstalled, when the app is suspended instance-wide or deleted, or when the app revokes the token.
- **FR-024**: Installation tokens MUST be stored only as hashes; only the last eight characters may be shown.
- **FR-025**: The app MUST be able to list the repositories its current installation token can access.

#### Acting for a user

- **FR-026**: User-to-server tokens MUST be issued through the existing sign-in authorization flow with the app's client credentials and a registered callback URL, after the user approves the app.
- **FR-027**: A user-to-server token MUST reach only repositories that are both covered by an active installation of the app and readable by the user, and on each MUST carry only the permissions that both the user and the installation have.
- **FR-028**: User-to-server tokens MUST expire after the configured user-token lifetime (default 8 hours) and come with a refresh token valid 30 days; users MUST be able to revoke an app's authorization at any time with immediate effect.
- **FR-029**: Content created with a user-to-server token (commits through the API, issues, comments, releases, reviews) MUST show the user as author with a "via <app name>" badge.

#### Events

- **FR-030**: An app MUST be able to subscribe once to push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository and member events for all its installations.
- **FR-031**: Events MUST be delivered only for repositories covered by an active installation, and only for event types whose content the app's permissions allow reading.
- **FR-032**: Payloads MUST match repository webhook payloads plus an `installation` object (`id`, `account`), MUST be signed with the app's webhook secret, and MUST appear in a Recent deliveries list in app settings with redelivery.
- **FR-033**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added, repositories removed) MUST always be delivered.
- **FR-034**: Deliveries MUST obey the instance's outbound-request host policy and webhook delivery settings, exactly as repository webhooks do.

#### Manifests

- **FR-035**: Signed-in users MUST be able to submit a manifest (name, url, description, logo_url, hook_attributes, redirect_url, callback_urls, public, default_permissions, default_events) for their account or an organization they own, and MUST see a confirmation page before anything is created.
- **FR-036**: The app MUST be created only by an explicit **Create app** action of the signed-in user, protected against cross-site request forgery.
- **FR-037**: On creation, the system MUST generate the first key and redirect to the manifest's redirect URL with a code that is single use, valid 10 minutes, and exchangeable without sign-in for the App ID, client credentials, webhook secret and private key.
- **FR-038**: Unusable manifest fields MUST be shown on the confirmation page next to the field with the received value.
- **FR-039**: When a logo URL is given (in a manifest or later in app settings), the system MUST download it, following at most five redirects, with a 10-second timeout and the configured size limit (default 1 MB), resize it to 256×256 and store it locally.
- **FR-040**: Logo downloads MUST obey the instance's outbound-request host policy for the initial URL and every redirect hop; internal hosts are reachable only when the site administrator allows them.
- **FR-041**: When a logo download fails, the system MUST show the HTTP status, content type and failure reason, and MUST NOT show any part of the response body.

#### Changing apps

- **FR-042**: App owners MUST be able to change permissions, events, webhook settings and visibility at any time.
- **FR-043**: When permissions or events change, the owners of every installation MUST be notified in-app and by email with the list of changes, and the installation page MUST mark changed lines as **Updated**.
- **FR-044**: Permission reductions MUST apply to tokens issued afterwards; permission increases MUST apply to an installation only after one of its owners accepts them.

#### Branch protection and checks

- **FR-045**: Repository admins MUST be able to add the bot of an app whose active installation covers the repository to branch-protection push, merge and bypass allowlists; the bot MUST still need the matching token permission to act.
- **FR-046**: Apps with `commit statuses: write` MUST be able to post commit statuses, and those statuses MUST be usable as required status checks.

#### Administration, configuration and audit

- **FR-047**: Site administrators MUST be able to list all apps and suspend or unsuspend any app instance-wide.
- **FR-048**: The instance MUST provide settings to enable apps (default on), allow user apps (default on), set the installation token lifetime (default and maximum 1 hour), user token lifetime (default 8 hours), maximum apps per owner (default 100) and logo maximum size (default 1 MB).
- **FR-049**: The system MUST record audit events for app create/update (with changed fields)/delete, key create/delete, installation create/delete/suspend/unsuspend, repository selection updates, permission acceptance, and installation token issue (installation, repository count, permissions).
- **FR-050**: All new management actions MUST also be available through the REST API, and the API documentation MUST describe them.

### Key Entities

- **App**: An integration registered by a user or organization (the app owner). Has identity and display fields, permissions, subscribed events, webhook configuration, callback URLs, visibility, a bot account, client credentials, and a suspension state.
- **Bot account**: A non-human account created with the app, named `<slug>[bot]`, shown as the author of what the app does with installation tokens. Cannot sign in and uses no seat.
- **App key**: A public key with its fingerprint belonging to one app; at most two active.
- **Installation**: An app installed on one account, with repository selection (all or selected), the accepted permission set, installer, and suspension state.
- **Installation repository**: A repository chosen in a *Selected repositories* installation.
- **Installation token**: A short-lived credential for one installation with its repository list, permissions and expiry.
- **Manifest code**: A single-use, 10-minute code tying a manifest creation to its result.
- **User authorization**: A user's approval of an app to act on their behalf, with its access and refresh tokens.
- **Pending permission request**: The difference between an app's current permissions and an installation's accepted ones, awaiting owner acceptance.
- **App delivery**: A webhook delivery for an app and installation, with request, response and redelivery history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app and download its private key in under 5 minutes through settings, and in under 1 minute from a manifest.
- **SC-002**: An organization owner can install an app on a chosen set of repositories in under 2 minutes, and sees every permission and event before confirming.
- **SC-003**: After a suspension or uninstall, 100% of the app's subsequent requests against that account are refused and no further events are delivered for it.
- **SC-004**: No credential usable for repository access lives longer than 8 hours (1 hour for app identity tokens) without renewal.
- **SC-005**: In tests, no installation or user-to-server token ever reaches a repository outside its installation selection or exceeds the permissions of the installation (and, for user-to-server tokens, of the user).
- **SC-006**: 95% of event deliveries succeed on first attempt to a healthy receiver, at the same latency as repository webhooks.
- **SC-007**: Each of the four design partners replaces at least one machine user with an app during the beta, and 30% of design-partner machine users are deactivated by June 2027.
- **SC-008**: Integrations that already support GitHub Apps can support Gitea Apps with only configuration and URL changes for the common flows (JWT, installation token, manifest, events).

## Assumptions

- **Permissions for user-to-server tokens (deviates from PRD FR-10)**: the token carries the intersection of the user's and the installation's permissions, not the installation's alone. Otherwise Lena, who only has read access to most repositories, could write to them through ReleaseDesk, which breaks repository permissions. This matches GitHub's user-to-server model.
- **Suspension revokes issued tokens immediately (deviates from PRD FR-7)**: G4 ("cuts off its access at once") and the Ondine Energy ask take precedence over letting running jobs finish; a misbehaving job must stop. Uninstall, instance-wide suspension and app deletion behave the same.
- **Permission increases need owner acceptance (refines PRD 7.6/FR-5)**: otherwise an app owner could widen access in every organization without consent, breaking G2. Reductions apply immediately. This matches GitHub prior art.
- **Logo download follows the outbound host policy and never shows the response body (refines PRD 7.2)**: downloads and every redirect hop are checked against `[security]` `ALLOWED_HOST_LIST`/egress mode, like webhooks and migrations. Internal artifact servers (Tessaract) work once the site admin allows them. The first 2 KB of the response are not shown, because doing so would let any user read internal services through Gitea; status, content type and reason are enough to debug a manifest.
- **App JWT key ownership**: the key named by the JWT must belong to the app named as issuer; looking up the key alone is not enough.
- **Events filtered by selection and permission**: an installation receives events only for its covered repositories and for content it may read, so events never reveal more than tokens can.
- **Check runs are out of scope for 1.29** (PRD open question 3): Gitea has commit statuses but no check runs today; apps get commit statuses (required checks included) now, check runs follow with annotations in a later release. The "check run" event is deferred with them.
- **Member event**: covers organization membership and repository collaborator changes; requires `organization members: read` for organization membership changes.
- **Install counts** (PRD open question 1): shown to the app owner and site admins only, not publicly.
- **Admin listing** (PRD open question 2): a separate **Site administration → Apps** page; bot accounts also appear in the user list with their existing Bot type.
- **Naming** (PRD open question 4): the UI says "bot account", matching the existing Bot user type and the `[bot]` suffix.
- **One installation per app per account**, matching GitHub.
- **Installations on user accounts** follow the same rules as organizations, with the user as the only owner.
- **Callback URL validation**: redirects after install and authorization go only to callback URLs registered on the app.
- **Deleted app's bot account** is kept, disabled, so authorship in history stays readable.
- **Existing OAuth2 applications** keep working unchanged; Gitea Apps reuse the existing sign-in authorization flow and webhook delivery.
- **Disabling apps** (`ENABLED = false`) hides all app UI and rejects all app credentials but keeps data, so re-enabling restores the previous state.
- Scope excludes a paid marketplace, federation, hosting app code and fine-grained personal access tokens (PRD non-goals).
