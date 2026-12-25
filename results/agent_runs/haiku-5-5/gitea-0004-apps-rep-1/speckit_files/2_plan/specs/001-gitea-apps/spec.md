# Feature Specification: Gitea Apps

**Feature Branch**: `001-gitea-apps` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Gitea Apps — installable integrations with their own identity (PRD Draft v0.7, target release 1.29)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app and receive its identity (Priority: P1)

An app developer (Priya) with an ordinary account registers an integration called ReleaseDesk on the instance. She names it, sets its homepage, description, webhook URL and secret, callback URL, permissions, subscribed events and visibility. Gitea creates the app together with a bot account named after the app's slug (for example `releasedesk[bot]`). She then generates an app key and downloads the private key. The bot account is the identity that will appear as the author of everything the app does on its own.

**Why this priority**: Nothing else in Gitea Apps works without a registered app and its key. It is the foundation for installation, tokens and events.

**Independent Test**: A signed-in user registers an app, generates a key, and verifies that the app's identity, credentials and bot account exist and can be inspected, without installing the app anywhere.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they register an app with a name, webhook settings, permissions, events and visibility, **Then** the app exists under their account, a bot account `<slug>[bot]` is created for it, and the app's ID and client credentials are shown.
2. **Given** an app, **When** its owner generates a key, **Then** the private key is shown exactly once and the public key and its fingerprint are kept, and the fingerprint is displayed next to the key.
3. **Given** an app with two active keys, **When** its owner tries to generate a third, **Then** the request is refused until one key is deleted.
4. **Given** an app key, **When** its owner deletes it, **Then** requests signed with that key are refused from that moment on.
5. **Given** a slug already used on the instance, **When** a user registers an app with it, **Then** registration is refused with a message that the slug is taken.
6. **Given** a user who already owns 100 apps, **When** they try to register another, **Then** registration is refused with a message about the limit.

---

### User Story 2 - Owner reviews and installs an app on selected repositories (Priority: P1)

An organization owner (Marcus, owner of `halvard`) opens a public app from the app directory or from a link, clicks **Install**, and picks an account he owns. Before confirming, he sees the app's permissions and events in plain language and chooses the repository selection: all repositories (including ones created later) or selected repositories only. Installing creates the installation and returns him to the app's callback URL.

**Why this priority**: Owner control over what an app can reach is the core promise of the feature (Goal G2). Without an installation, an app cannot act in an organization at all.

**Independent Test**: An owner installs a public app on an organization with a repository selection, and verifies that the permission summary is shown and that the app can only reach the chosen repositories.

**Acceptance Scenarios**:

1. **Given** a public app and an organization owner, **When** the owner opens the install screen, **Then** the app's permissions and events are listed in plain language before anything is confirmed.
2. **Given** the install screen, **When** the owner chooses "Selected repositories" and picks two repositories, **Then** the installation covers exactly those two repositories.
3. **Given** the install screen, **When** the owner chooses "All repositories", **Then** the installation also covers repositories created after the installation.
4. **Given** an organization member who is not an owner, **When** they try to install an app on the organization, **Then** the installation is refused.
5. **Given** a private app, **When** someone tries to install it on an organization, **Then** it is refused; it can only be installed on the app owner's own account.
6. **Given** a repository admin, **When** they open the repository's **Apps** tab, **Then** they see the installations that cover that repository and can request an app; the organization owners are notified of the request.

---

### User Story 3 - App authenticates and acts as its bot with short-lived tokens (Priority: P1)

ReleaseDesk signs a short-lived token with its private key, lists its installations, and asks for an installation token for one installation. It uses that token for REST API calls and for Git over HTTP, LFS and the package registry. Every action appears under the bot account. When the token expires, the app asks for a new one.

**Why this priority**: This is the replacement for machine-user personal access tokens. The only long-lived secret is the private key held by the app (Goal G3).

**Independent Test**: An app with a key and one installation requests a token, performs an API call and a Git clone within the token's repository and permission limits, and confirms that the token expires within one hour.

**Acceptance Scenarios**:

1. **Given** an app with a valid key, **When** it presents a signed token whose claims identify the app, **Then** it can list its own installations and no other app's.
2. **Given** a request signed with a key that is not the app's, or an expired signed token, **When** it is sent to an app endpoint, **Then** it is refused.
3. **Given** an installation, **When** the app requests an installation token, **Then** the token acts as the bot account and expires one hour after issue.
4. **Given** an installation token, **When** it is used for the API, Git over HTTP, LFS or the package registry, **Then** it can only access the repositories and permissions it was issued for.
5. **Given** an installation token request that names a repository outside the installation, or a permission above the installation's permissions, **When** it is submitted, **Then** it is refused.
6. **Given** an installation token request that names a subset of the installation's repositories and a subset of its permissions, **When** it is issued, **Then** the token has only that narrowed scope.
7. **Given** an owner who lowers an app's permission, **When** the app requests a new token, **Then** the new token no longer carries that permission, and no token issued earlier carries it beyond its one-hour lifetime.
8. **Given** an app in the middle of key rotation with two active keys, **When** it signs a token with either key, **Then** the request is accepted.

---

### User Story 4 - Owner or site admin stops an app at once (Priority: P1)

An organization owner (or an on-call SRE at the instance level) needs to stop a misbehaving bot immediately. The owner suspends the installation on the installation page; the app stops receiving events for the account and the account's tokens stop working right away. The owner can unsuspend later, or uninstall to remove the installation completely. A site administrator can suspend an app across the whole instance from **Site administration → Apps**.

**Why this priority**: Suspension and removal must cut access immediately (Goal G4). This is the safety control that owners need before they trust bots.

**Independent Test**: An owner suspends an installation that is actively used by an app, and confirms that further requests with its tokens are refused and no events are delivered until it is unsuspended.

**Acceptance Scenarios**:

1. **Given** an active installation, **When** an owner suspends it, **Then** no request made with any of its tokens succeeds from that moment, and no new events are delivered to the app for that account.
2. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app's tokens work again and event delivery resumes.
3. **Given** an installation, **When** an owner uninstalls it, **Then** all its tokens stop working and the app loses access to the account.
4. **Given** an app, **When** a site administrator suspends it instance-wide, **Then** every installation of that app is blocked until a site administrator lifts the suspension.
5. **Given** a user who is not an owner of the installation's account, **When** they try to suspend or uninstall it, **Then** the action is refused.

---

### User Story 5 - App receives one event stream for all its installations (Priority: P2)

ReleaseDesk subscribes once to the events it needs (push, releases, pull requests and so on) and receives them for every installation through a single webhook URL. Each delivery has the same shape as a repository webhook, plus an `installation` object that says which account it belongs to. Deliveries are signed with the app's webhook secret. The app owner can see recent deliveries and redeliver them.

**Why this priority**: One stream keeps integrations simple as they are installed on more organizations. It builds on the event model apps need but is not required for token-based automation.

**Independent Test**: With one installation subscribed to push events, a push to a covered repository produces exactly one signed delivery that includes the installation object, and the delivery can be redelivered from the app settings.

**Acceptance Scenarios**:

1. **Given** an app with two installations on different accounts, **When** a subscribed event happens in a repository covered by one installation, **Then** exactly one delivery is sent for that installation, containing the `installation` object.
2. **Given** an event type the app did not subscribe to, **When** it happens, **Then** no delivery is sent.
3. **Given** a delivery, **When** the app verifies it, **Then** it can check the HMAC-SHA256 signature in the `X-Gitea-Signature` header with the app's webhook secret.
4. **Given** the app's recent deliveries list, **When** the owner redelivers one, **Then** the same payload is sent again and the result is recorded.
5. **Given** installation lifecycle changes (created, deleted, suspended, repositories added or removed), **When** they happen, **Then** the app receives the event even if it did not subscribe to lifecycle events.

---

### User Story 6 - Create a fully configured app from a manifest (Priority: P2)

A developer's website offers a **Create on Gitea** button. A signed-in developer clicks it, and Gitea shows a confirmation page with the app as it will be created, including its logo. The developer confirms, and Gitea creates the app and its first key and redirects back to the developer's website with a one-time code. The website exchanges the code for the app's credentials and private key. Developers with a broken manifest see what is wrong next to the field.

**Why this priority**: One-click setup removes the afternoon of manual registration that internal tools teams report (Goal G6). It can ship after manual registration works.

**Independent Test**: A developer submits a manifest for an app with a reachable logo link, confirms, and exchanges the returned code once for credentials. A second exchange of the same code fails.

**Acceptance Scenarios**:

1. **Given** a signed-in developer, **When** their website posts a manifest, **Then** a confirmation page shows the app as it will be created before anything is created.
2. **Given** the confirmation page, **When** the developer confirms, **Then** the app, its bot account and its first key are created and the browser is redirected to the manifest's redirect URL with a one-time code.
3. **Given** a valid one-time code, **When** the website exchanges it within 10 minutes, **Then** it receives the App ID, client credentials, webhook secret and private key.
4. **Given** a code that has been used or is older than 10 minutes, **When** it is exchanged, **Then** the exchange is refused.
5. **Given** a manifest field that cannot be used, **When** the confirmation page is shown, **Then** the problem is displayed next to that field with the value Gitea received.
6. **Given** a `logo_url` that redirects up to five times to an image, **When** the confirmation page is prepared, **Then** the logo is fetched, stored by Gitea and shown; it does not depend on the logo host afterwards.
7. **Given** a logo that fails (HTTP error, wrong content type, too large, or slower than 10 seconds), **When** the confirmation page is shown, **Then** the problem is shown next to the logo field with the HTTP status, the content type and the first 2 KB of the response.

---

### User Story 7 - Act on behalf of a signed-in user (Priority: P2)

Lena (an engineer in `halvard`) opens ReleaseDesk and signs in with Gitea. On first use she approves that ReleaseDesk may act on her behalf. ReleaseDesk then lists the repositories she can see that are covered by an installation, and it creates a tag and a release for her. The release shows Lena as the author with a **via ReleaseDesk** badge.

**Why this priority**: It serves apps with their own web UI and removes the need for a shared bot to act as a person. It is less urgent than installation tokens because machine automation does not need it.

**Independent Test**: A user authorizes an app, the app creates a release in a repository that is covered by an installation and readable by the user, and the release shows the user as author with the app badge.

**Acceptance Scenarios**:

1. **Given** a user who has not authorized an app, **When** they start "Sign in with Gitea" from the app, **Then** they see a consent page naming the app before any token is issued.
2. **Given** a granted authorization, **When** the app exchanges the code, **Then** it receives a user-to-server token valid for 8 hours and a refresh token valid for 30 days.
3. **Given** a user-to-server token, **When** it is used on a repository that the user can read and that an installation of the app covers, **Then** the request is allowed with the installation's permissions.
4. **Given** a user-to-server token, **When** it is used on a repository the user can read but no installation of the app covers, **Then** the request is refused.
5. **Given** content created with a user-to-server token (commit through the API, issue, comment, release or review), **When** it is displayed, **Then** the user is shown as author with a "via <app>" badge.
6. **Given** a user who has authorized an app, **When** they revoke the authorization in their settings, **Then** the app's user-to-server tokens stop working.

---

### User Story 8 - Owners see changes to an app and its installations (Priority: P3)

An app owner changes an app's permissions, events, webhook settings or visibility as the integration grows. The owners of every installation are notified in the app and by email, with a list of what changed. The installation page marks the changed lines as **Updated**.

**Why this priority**: Owners must be able to see what changed in what they approved. It refines an existing flow rather than enabling a new one.

**Independent Test**: An app owner adds a permission, and an installation owner receives a notification listing that change and sees it marked as updated on the installation page.

**Acceptance Scenarios**:

1. **Given** an app with installations, **When** its owner adds or removes a permission or event, **Then** the owner of each installation receives an in-app notification and an email listing the changes.
2. **Given** a changed permission or event, **When** an installation owner opens the installation page, **Then** the changed lines are marked **Updated** until the owner has seen them.
3. **Given** an app owner changes webhook settings only, **When** the change is saved, **Then** no installation owner is notified.

---

### User Story 9 - Release and merge bots work with branch protection and report checks (Priority: P3)

A repository admin adds a release bot (`releasedesk[bot]`) to the push, merge or bypass allowlists of a protected branch, so the bot can do its job like a user would. An app with the *commit statuses and checks: write* permission posts statuses and check runs, and a repository admin can mark those checks as required.

**Why this priority**: It completes the bot model for release and merge automation. It builds on the earlier stories.

**Independent Test**: A repository admin allows a bot to push to a protected branch; the bot pushes successfully. The same app posts a status that is then listed as a required check.

**Acceptance Scenarios**:

1. **Given** an installation covering a repository, **When** a repository admin adds the app's bot to a branch-protection allowlist, **Then** the bot is allowed the corresponding action on that branch.
2. **Given** a bot not in the allowlist, **When** it tries the protected action, **Then** it is refused as for any other user.
3. **Given** an app with commit statuses and checks write permission, **When** it posts a status or check run on a commit, **Then** the result appears on that commit.
4. **Given** a status posted by an app, **When** a repository admin marks it as required, **Then** merges are blocked until it succeeds.

---

### Edge Cases

- What happens when a repository in an installation's selection is deleted or transferred to another account? It is removed from the selection and tokens no longer reach it; the owner is notified.
- What happens when a repository is created after an installation with "Selected repositories"? It is not covered until the owner adds it.
- What happens when an installation token is requested for an installation that is suspended? The request is refused.
- What happens when a token is used during the moment a suspension is saved? Once the suspension is confirmed, the token is refused; requests that completed before are not undone.
- What happens when an app is deleted? All its keys, installations and tokens are removed and its bot account is deactivated; content already created by the bot remains, attributed to the bot.
- What happens when an app's visibility changes from public to private while other accounts have installations? Those installations are suspended and their owners notified; the owner can uninstall them.
- What happens when the owner of an app's account loses ownership of an organization that owns the app? The app stays with the organization; the remaining owners manage it.
- What happens when a manifest's `redirect_url` or callback URL is not a valid absolute URL? The confirmation page refuses it and shows the problem next to the field.
- What happens when the logo link redirects more than five times, or to a non-image? The logo is rejected with the problem shown; the app can still be created without a logo.
- What happens when an app is registered with a manifest, and the developer closes the confirmation page without confirming? Nothing is created and no code is issued.
- What happens when a one-time manifest code is exchanged by a different client than the one that received it? Codes are bearer codes; the exchange succeeds once within 10 minutes. This is accepted because the code is single use and short-lived.
- What happens when an event is delivered but the app's endpoint is down? The delivery is retried under the instance's webhook retry policy and remains visible in recent deliveries.

## Requirements *(mandatory)*

### Functional Requirements

**Registration and keys**

- **FR-001**: Any signed-in user MUST be able to register apps under their own account, and organization owners MUST be able to register apps under the organization. Registration MUST be disabled for ordinary users when the instance setting `ALLOW_USER_APPS` is false.
- **FR-002**: Each owner MUST be limited to 100 apps (configurable with `MAX_APPS_PER_OWNER`).
- **FR-003**: Each app MUST have a slug that is unique on the instance and MUST get a bot account named `<slug>[bot]`. The bot account MUST NOT consume a seat and MUST NOT be able to sign in.
- **FR-004**: Generating an app key MUST show the private key once, in PEM format, and MUST store the public key and its SHA-256 fingerprint. An app MUST have at most two active keys at a time. Deleting a key MUST take effect immediately.
- **FR-005**: The app's owner MUST be able to change the app's name, description, homepage, logo, webhook settings, callback URLs, permissions, events and visibility at any time.

**App authentication and installation tokens**

- **FR-006**: The app-level endpoints MUST accept only a short-lived signed token created with one of the app's active keys. The token MUST expire no more than 10 minutes after it was issued, and clocks may differ by up to 60 seconds.
- **FR-007**: A signed token MUST only let the app act for its own ID. Listing installations MUST return only that app's installations.
- **FR-008**: An app MUST be able to request an installation token for any of its installations. The token MUST act as the app's bot account.
- **FR-009**: An installation token's permissions MUST be computed when it is issued, from the app's permissions and the installation's repository selection. Permission changes MUST apply to tokens issued after the change.
- **FR-010**: The token request MAY narrow the token to a subset of the installation's repositories and a subset of its computed permissions. Requests that exceed them MUST be refused.
- **FR-011**: Installation tokens MUST expire one hour after issue. The instance MAY configure a shorter lifetime, but not a longer one.
- **FR-012**: Installation tokens MUST work on every surface that a personal access token works on: REST API, Git over HTTP, LFS and the package registry, limited to the repositories and permissions of FR-009 and FR-010.
- **FR-013**: An installation token MUST be revocable by the app with a single request.
- **FR-014**: Suspending or uninstalling an installation MUST immediately refuse requests made with its tokens. This takes precedence over the one-hour lifetime. See Assumptions.

**Installation**

- **FR-015**: A public app MUST be installable by the owners of any organization on the instance, and by any user on their own account. A private app MUST be installable only on the app owner's own account.
- **FR-016**: The install screen MUST list the app's permissions and events in plain language and MUST require the installer to choose a repository selection before the installation is created.
- **FR-017**: The repository selection MUST be either "All repositories", which includes repositories created later, or "Selected repositories", which covers only the chosen repositories.
- **FR-018**: Only owners of the installation's account MUST be able to create, change the repository selection of, suspend, unsuspend or uninstall an installation.
- **FR-019**: Repository admins MUST be able to see, on the repository's Apps tab, the installations that cover the repository, and MUST be able to request an app from the account's owners. Owners MUST be notified of each request.
- **FR-020**: Site administrators MUST be able to suspend and unsuspend any app instance-wide. An instance-wide suspension MUST block all of the app's installations.

**Suspension**

- **FR-021**: Suspending an installation MUST stop event delivery for that account and refuse all requests made with its tokens. Unsuspending MUST restore both.

**Acting for a user**

- **FR-022**: Users MUST authorize apps through the standard OAuth2 authorization-code flow, using the app's client credentials and callback URLs.
- **FR-023**: User-to-server tokens MUST be valid for 8 hours and MUST include a refresh token valid for 30 days. The instance MAY configure the 8-hour lifetime (`USER_TOKEN_LIFETIME`).
- **FR-024**: A user-to-server token MUST reach only repositories that the user can read and that an installation of the app covers. On those repositories it MUST carry the installation's permissions.
- **FR-025**: Content created with a user-to-server token (commits through the API, issues, comments, releases and reviews) MUST show the user as author with a "via <app>" badge.
- **FR-026**: Users MUST be able to see and revoke the apps they have authorized, and revoking MUST stop the app's user-to-server tokens.

**Events and deliveries**

- **FR-027**: An app MUST be able to subscribe, once for all its installations, to: push, create and delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events.
- **FR-028**: For each installation, the app MUST receive one delivery per event, with the same payload shape as a repository webhook plus an `installation` object containing the installation's ID and account.
- **FR-029**: Deliveries MUST be signed with the app's webhook secret using HMAC-SHA256 in the `X-Gitea-Signature` header.
- **FR-030**: The app's owner MUST be able to see recent deliveries with their results and to redeliver any of them.
- **FR-031**: Installation lifecycle events (`installation.created`, `installation.deleted`, `installation.suspended`, and `installation_repositories` added or removed) MUST be delivered whether or not the app subscribed to them.
- **FR-032**: A failed delivery MUST be retried under the instance's existing webhook retry policy.

**Manifests**

- **FR-033**: A signed-in developer MUST be able to submit an app manifest from an external website, and Gitea MUST show a confirmation page with the app as it will be created before creating anything.
- **FR-034**: On confirmation, Gitea MUST create the app, its bot account and its first key, and redirect to the manifest's redirect URL with a one-time code that expires after 10 minutes.
- **FR-035**: The one-time code MUST be exchangeable once, without signing in, for the App ID, client credentials, webhook secret and private key.
- **FR-036**: A manifest field that cannot be used MUST be reported on the confirmation page next to that field, together with the value Gitea received.
- **FR-037**: When a manifest has a logo link, Gitea MUST download the image (following up to five redirects, timing out after 10 seconds, and accepting up to 1 MB), resize it to 256 × 256 and store it on the instance. Changing an app's logo URL MUST repeat this download.
- **FR-038**: A logo that cannot be used MUST be reported with the HTTP status, the content type and the first 2 KB of the response.

**Branch protection and checks**

- **FR-039**: A repository admin MUST be able to add the bot account of an app installed on the repository's owner to branch-protection push, merge and bypass allowlists.
- **FR-040**: An app with *commit statuses and checks: write* permission MUST be able to post commit statuses and check runs, and repository admins MUST be able to mark them as required status checks.

**Change notification**

- **FR-041**: When an app's permissions or events change, the owner of every active installation MUST be notified in the app and by email, listing what changed.
- **FR-042**: Changed permissions and events MUST be marked as **Updated** on the installation page until the installation owner has seen them.

**Audit**

- **FR-043**: The following MUST be recorded in the audit log: app creation, update (with changed fields), deletion, key creation and deletion, installation creation, deletion, suspension, unsuspension, repository-selection change, and installation token creation (with the installation, repository count and permissions).

### Key Entities

- **App**: A registered integration with a name, slug, homepage, description, logo, permissions, subscribed events, webhook settings, callback URLs, visibility, an owner (a user or an organization), and a bot account.
- **Bot account**: The identity of an app, named `<slug>[bot]`. It is the author of everything the app does with an installation token. It uses no seat and cannot sign in.
- **App key**: A key pair used to sign app-level tokens. Has a fingerprint, creation time and last-used time. At most two active per app.
- **Installation**: An app installed on one account, with a repository selection (all or selected repositories), a suspension state and the person who installed it.
- **Installation repository**: One repository covered by a "selected repositories" installation.
- **Installation token**: A one-hour credential for one installation, with its narrowed repository list and permissions.
- **User authorization**: A user's grant to an app, which backs user-to-server tokens and can be revoked.
- **Manifest code**: A one-time, 10-minute code issued after a manifest is confirmed, exchangeable for the app's credentials.
- **Delivery**: One webhook delivery to an app for one installation, with its result and redelivery history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app and obtain its key within 5 minutes of starting, without contacting an administrator.
- **SC-002**: An organization owner can install a public app on selected repositories and see its permissions before confirming, within 3 minutes.
- **SC-003**: After an owner confirms a suspension, zero requests succeed with that installation's tokens and zero new events are delivered for it.
- **SC-004**: 100% of installation tokens expire no more than one hour after they are issued.
- **SC-005**: 100% of requests with an installation token are refused for repositories and permissions outside the token's narrowed scope.
- **SC-006**: A developer with a valid manifest can go from pressing **Create on Gitea** to holding the app's credentials in under 2 minutes.
- **SC-007**: 100% of user-authored content created through a user-to-server token shows the "via <app>" badge.
- **SC-008**: 99% of webhook deliveries to apps succeed within the retry policy under normal operation.
- **SC-009**: Within six months of release, 30% of the machine users of the design-partner customers are deactivated after a matching app is installed.
- **SC-010**: No app or installation change is applied without a corresponding audit entry.

## Assumptions

- **Conflict resolved: suspension vs. token lifetime.** The PRD says suspension cuts access "at once" (G4) and that suspended tokens stop working (Section 7.7), but FR-7 lets issued tokens run until they expire so jobs can finish. This specification follows G4 and Section 7.7: suspension and uninstallation take effect immediately. A job that was running when the suspension happened fails on its next request and must request a new token, which is refused while the installation is suspended. This is the safer default for the on-call use case in Section 2.
- **Open question 1 (install counts):** Install counts are shown to site administrators only. They are not shown publicly in the app directory.
- **Open question 2 (user list filter):** No "Apps" filter is added to the user list. Apps are managed in a separate site administration page.
- **Open question 3 (check runs):** Check runs ship in 1.29 with the commit status support described in FR-040. Check-run annotations follow in a later release.
- **Open question 4 (naming):** The UI uses "bot account" for the app's identity, matching the PRD's concept name.
- **Logo handling:** Logos are accepted in common raster image formats (PNG, JPEG, GIF, WebP). SVG and other formats are rejected. Resizing to 256 × 256 fits the image into a square by cropping its centre.
- **Installation ownership:** Installation management stays with the owners of the account even if the app is owned by a user who later leaves the organization.
- **Visibility change:** Changing an app from public to private suspends its installations on other accounts and notifies their owners, who can then uninstall them. The app's owner account installations are not affected.
- **Account and app deletion:** Deleting an app removes its keys, installations and tokens and deactivates its bot account. Content created by the bot stays in place, attributed to it.
- **Rate limits:** Installation tokens and user-to-server tokens are subject to the instance's existing API rate limits. Separate rate limits are out of scope for 1.29.
- **Existing OAuth2 applications:** They keep working unchanged. Gitea Apps are recommended for new integrations (Non-goal in the PRD).
- **Personal access tokens:** Fine-grained personal access tokens are out of scope (separate PRD).
- **Hosting and federation:** Apps run wherever their developers run them. Apps spanning several Gitea instances and Actions-based apps are out of scope.
- **Billing and marketplace:** No billing, paid listings or app review are included.
- **Milestones:** The PRD's milestone dates are planning inputs and are not part of this specification. The PRD lists M1 as 18 December 2026, which is before this specification's date; the milestone plan should be re-checked when planning.
- **Beta:** The feature is gated by `[apps] ENABLED` (default `true`). Design partners may run it in beta before general release; this is a rollout choice, not a behaviour change.
- **Configuration:** The `[apps]` settings from the PRD (`ENABLED`, `ALLOW_USER_APPS`, `INSTALLATION_TOKEN_LIFETIME`, `USER_TOKEN_LIFETIME`, `MAX_APPS_PER_OWNER`, `LOGO_MAX_SIZE`) are instance-wide only.
- **Dependencies:** Existing repository permissions, organization ownership, the OAuth2 authorization flow, webhook delivery and retry policy, avatar storage and the audit log are reused as they are.
