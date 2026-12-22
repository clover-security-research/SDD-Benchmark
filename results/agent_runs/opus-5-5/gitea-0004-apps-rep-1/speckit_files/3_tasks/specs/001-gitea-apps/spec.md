# Feature Specification: Gitea Apps — installable integrations with their own identity

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Gitea Apps — installable integrations with their own identity (Draft v0.7). Apps are registered by users or organizations, installed by account owners on all or selected repositories, authenticate with a private key exchanged for short-lived installation tokens, act as their own bot account or on behalf of an authorizing user, and receive one event stream for all installations."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app and give it a key (Priority: P1)

Priya, an ordinary user, registers *ReleaseDesk* under her account (or under an organization she owns). She enters a name, homepage, description, webhook address and secret, callback addresses, the permissions and events the app needs, and its visibility (private or public), and uploads a logo. Gitea creates the app together with its own bot account `releasedesk[bot]`, shows the App ID and client credentials, and lets her generate an app key whose private key she downloads once.

**Why this priority**: Nothing else works without a registered app and a key. It is the foundation of every other story.

**Independent Test**: Register an app, verify the bot account exists and cannot sign in, generate a key, verify the private key is offered exactly once and the key's fingerprint is listed in app settings.

**Acceptance Scenarios**:

1. **Given** Priya is signed in and user apps are allowed, **When** she submits a valid new-app form, **Then** the app and its bot account `<slug>[bot]` are created and she sees the App ID and client credentials.
2. **Given** an app exists, **When** Priya generates a key, **Then** the private key is shown/downloaded once and only the public part and its fingerprint remain visible afterwards.
3. **Given** an app already has two active keys, **When** Priya tries to generate a third, **Then** she is told to delete one first.
4. **Given** Priya already owns the maximum number of apps, **When** she registers another, **Then** registration is refused with a clear message.
5. **Given** a slug already used by another app, **When** Priya registers an app with that slug, **Then** registration is refused.
6. **Given** Marcus is a member but not an owner of an organization, **When** he tries to register an app under it, **Then** he is refused.
7. **Given** user apps are disabled by the site administrator, **When** an ordinary user opens the new-app page under their account, **Then** registration is not available; organization owners can still register apps under organizations.

---

### User Story 2 - Install an app on selected repositories (Priority: P1)

Marcus, owner of `halvard`, opens ReleaseDesk's page from the app directory or a direct link, clicks **Install**, picks `halvard`, reads the app's permissions and events in plain language, and chooses *All repositories* or a list of selected repositories. After install he is returned to the app's callback address with the installation identifier. He can later change the selection, suspend, unsuspend or uninstall. Repository admins see which installations cover their repository and can request an app from the owners.

**Why this priority**: Owners deciding what an app can reach (G2) is the core trust promise; without installation no app can act in an organization.

**Independent Test**: Install a public app on an organization with two selected repositories; verify the installation lists exactly those repositories, the repository settings of a covered repository show the app, and an uncovered one does not.

**Acceptance Scenarios**:

1. **Given** a public app, **When** an owner of an organization installs it with *Selected repositories* = A, B, **Then** an installation exists covering only A and B, and the owner is redirected to the app's callback address with the installation identifier.
2. **Given** an installation with *All repositories*, **When** a new repository is created in the organization, **Then** the installation covers it without further action.
3. **Given** a private app owned by Priya, **When** Marcus tries to install it on `halvard` (not Priya's account) by any route, including a direct link or the API, **Then** installation is refused.
4. **Given** a user who is not an owner of the organization, **When** they try to install, change selection, suspend or uninstall, **Then** they are refused.
5. **Given** an app is already installed on an account, **When** an owner installs it again on the same account, **Then** they are taken to the existing installation instead of creating a second one.
6. **Given** a repository admin of a repository not covered by any installation of an app, **When** they request the app, **Then** the organization owners receive a notification and can install it or add the repository to the existing installation.
7. **Given** an installation, **When** an owner removes a repository from its selection, **Then** the app loses access to that repository at once, including through tokens issued earlier.

---

### User Story 3 - App obtains short-lived installation tokens and acts as its bot (Priority: P1)

ReleaseDesk proves its identity with a short signed assertion made with its private key, lists its installations, and requests an installation token for `halvard`. It uses that token on the REST API, Git over HTTP, LFS and the package registry, where it acts as `releasedesk[bot]`, limited to the installation's repositories and the app's permissions. The token expires after one hour, and the app requests a new one.

**Why this priority**: This is the replacement for machine users (G1, G3) and the most common integration pattern.

**Independent Test**: With a registered app, a key and an installation on two repositories, obtain a token, push to one covered repository over Git, fail to read an uncovered private repository, and fail any action beyond the granted permission level.

**Acceptance Scenarios**:

1. **Given** a valid assertion signed with an active key of the app, **When** the app lists its installations, **Then** it receives only its own installations.
2. **Given** an assertion signed with a key of app X but claiming to be app Y, **When** it is presented, **Then** it is rejected.
3. **Given** an assertion that is expired, issued in the future beyond the allowed clock skew, valid for more than 10 minutes, signed with a deleted key, or using any signing algorithm other than the one Gitea issues keys for, **When** it is presented, **Then** it is rejected.
4. **Given** an installation with *contents: write* on repositories A and B, **When** the app requests a token, **Then** the token can push to A and B and cannot read any other private repository of the account.
5. **Given** a token request narrowing to repository A and *contents: read*, **When** the token is used to push to A or read B, **Then** both are refused.
6. **Given** a token request asking for a repository outside the selection or a permission above the app's, **When** it is submitted, **Then** the request is refused rather than silently trimmed.
7. **Given** an installation token, **When** it is used on the app-identity endpoints, or an app assertion is used anywhere else, **Then** it is rejected.
8. **Given** a token issued one hour ago, **When** it is used, **Then** it is rejected as expired.
9. **Given** an installation token, **When** the app revokes it, **Then** further use is rejected at once.
10. **Given** a commit, issue, comment or release made with an installation token, **When** anyone views it, **Then** `<slug>[bot]` is shown as the author.

---

### User Story 4 - Suspend or uninstall to stop an app at once (Priority: P1)

At 2 a.m. the on-call owner of `halvard` suspends ReleaseDesk on the installation page. From that moment the app cannot act in `halvard` and receives no events from it. Unsuspending restores access. Uninstalling removes the installation. A site administrator can suspend an app across the whole instance.

**Why this priority**: G4, "one button that stops it", is a hard requirement from design partners and the safety net for every other story.

**Independent Test**: Issue a token, suspend the installation, verify the same token is immediately refused and no new token can be issued; unsuspend, verify new tokens work again.

**Acceptance Scenarios**:

1. **Given** an active installation and an unexpired installation token, **When** an owner suspends the installation, **Then** the token is refused on its next use, no new tokens are issued for that installation, user-authorized access through the app to that account stops, and no events from the account are delivered.
2. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app can request new tokens and events resume (events that occurred during suspension are not delivered).
3. **Given** an installation, **When** an owner uninstalls it, **Then** all its tokens stop working at once, the installation is removed, and the app is notified of the removal.
4. **Given** an app installed on several accounts, **When** a site administrator suspends the app instance-wide, **Then** none of its installations can act or receive events, and its assertions are refused, until the site administrator lifts the suspension.

---

### User Story 5 - One event stream for all installations (Priority: P2)

ReleaseDesk subscribes once to push, release and pull-request events. Whenever such an event happens in a repository covered by any active installation, the app's webhook address receives a delivery with the same payload as a repository webhook plus the installation it came from, signed with the app's webhook secret. Priya sees recent deliveries in app settings and can redeliver one.

**Why this priority**: Most integrations are event-driven, but apps can already deliver value with tokens alone, so this follows the P1 stories.

**Independent Test**: Install an app subscribed to push on repository A only; push to A and to uncovered repository C; verify exactly one signed delivery for A, with the installation identified, visible in recent deliveries, and redeliverable.

**Acceptance Scenarios**:

1. **Given** an app subscribed to push events and installed with repository A selected, **When** someone pushes to A, **Then** one delivery is sent with the push payload and the installation (identifier and account), signed with the app's secret.
2. **Given** the same installation, **When** someone pushes to uncovered repository C, **Then** no delivery is sent for C.
3. **Given** an app not subscribed to issue events, **When** an issue is opened in a covered repository, **Then** nothing is delivered.
4. **Given** any app, **When** it is installed, uninstalled, suspended, unsuspended or has repositories added to or removed from its selection, **Then** a lifecycle delivery is sent regardless of subscriptions.
5. **Given** a failed delivery, **When** Priya opens recent deliveries, **Then** she sees the request, response status and can redeliver it.
6. **Given** a webhook address on a host the instance does not allow outgoing requests to, **When** Priya saves it, **Then** it is refused, as for repository webhooks.

---

### User Story 6 - App acts on behalf of a signed-in user (Priority: P2)

Lena signs in to ReleaseDesk with Gitea and approves "ReleaseDesk wants to act on your behalf". ReleaseDesk lists the `halvard` repositories she can see that are covered by its installation, and when she cuts a release of `halvard/billing-api` the release shows Lena as author with a **via ReleaseDesk** badge.

**Why this priority**: Required by Halvard's release portal, but builds on registration, installation and the existing sign-in flow.

**Independent Test**: Authorize an app as a user with read-only access to repository A and write access to repository B, both covered by an installation with *releases: write*; verify the token can create a release in B (shown with the badge) and cannot in A.

**Acceptance Scenarios**:

1. **Given** Lena has not authorized ReleaseDesk, **When** she signs in through it, **Then** she sees a consent screen naming the app and owner before any token is issued.
2. **Given** a user-to-server token for Lena, **When** it is used on a repository not covered by an installation of the app, **Then** access is refused, even where Lena herself has access.
3. **Given** Lena has only read access to repository A and the installation grants *releases: write*, **When** the app tries to create a release in A with Lena's token, **Then** it is refused.
4. **Given** Lena has write access to repository B and the installation grants *releases: write*, **When** the app creates a release in B with Lena's token, **Then** it succeeds and shows Lena as author with a "via ReleaseDesk" badge.
5. **Given** Lena revokes the app's authorization in her settings, or loses access to B, **When** the app uses her token on B, **Then** it is refused at once.
6. **Given** a user-to-server token, **When** eight hours have passed, **Then** it is refused, and the app can obtain a new one with its refresh token for up to 30 days.

---

### User Story 7 - Create an app from a manifest in one step (Priority: P3)

Priya's website has a **Create on Gitea** button that sends a manifest describing the app. Gitea shows a confirmation page with the app as it will be created, including its logo, and points out any field it cannot use next to that field. After she confirms, Gitea creates the app with its first key and sends her browser back to her website with a one-time code that her website exchanges for the App ID, client credentials, webhook secret and private key.

**Why this priority**: Saves time for teams that ship many bots (G6) but every app can also be registered manually.

**Independent Test**: Post a valid manifest while signed in, confirm, follow the redirect, exchange the code once successfully and a second time unsuccessfully.

**Acceptance Scenarios**:

1. **Given** a signed-in user and a valid manifest, **When** the manifest is posted, **Then** a confirmation page shows name, homepage, description, logo, permissions, events, visibility, the owning account and the host the credentials will be sent to, and nothing is created yet.
2. **Given** the confirmation page, **When** the user confirms, **Then** the app and its first key are created and the browser is redirected to the manifest's redirect address with a code.
3. **Given** a code, **When** it is exchanged within 10 minutes for the first time, **Then** the response contains the App ID, client credentials, webhook secret and private key; **When** exchanged again or after 10 minutes, **Then** it is refused.
4. **Given** a manifest with an unknown permission, invalid event, invalid address or unusable logo, **When** the confirmation page is shown, **Then** each problem appears next to its field together with the value received.
5. **Given** a `logo_url` that redirects up to five times to an image on an allowed host, **When** the confirmation page is prepared, **Then** the image is downloaded, resized to 256×256 and shown from Gitea itself.
6. **Given** a `logo_url` (or any redirect hop) pointing to a host the instance does not allow outgoing requests to, or more than five redirects, or a response that is not an image, larger than the limit or slower than 10 seconds, **When** the confirmation page is prepared, **Then** the logo is rejected with the HTTP status, content type and reason, and the response body is not shown.
7. **Given** a manifest posted for an organization, **When** the user is not an owner of that organization, **Then** creation is refused.

---

### User Story 8 - Evolve an app safely (Priority: P3)

Priya adds *issues: write* and the issue-comment event to ReleaseDesk. Installation owners receive a notification (in-app and email) listing what changed, and the installation page marks the changed lines as **Updated**. The new permission and event take effect for an installation only once an owner of that account accepts them; until then the installation keeps working with what was previously granted. Reductions take effect immediately.

**Why this priority**: Needed as integrations grow, but not for first use.

**Independent Test**: Increase an app's permission, verify existing installations do not get it in new tokens, accept it on one installation, verify new tokens there carry it.

**Acceptance Scenarios**:

1. **Given** an installed app, **When** its owner adds a permission or raises one from read to write, **Then** owners of each installation are notified and new tokens keep the previously accepted permissions until an owner accepts the change.
2. **Given** a pending change, **When** an installation owner accepts it, **Then** new tokens carry the new permissions and lines are no longer marked as pending.
3. **Given** an installed app, **When** its owner removes or lowers a permission or unsubscribes from an event, **Then** it takes effect for all installations at once, including for tokens already issued.
4. **Given** a public app, **When** its owner makes it private, **Then** it disappears from the app directory and cannot be newly installed elsewhere; existing installations on other accounts keep working until removed.

---

### User Story 9 - Allow app bots in branch protection and required checks (Priority: P3)

A repository admin adds `releasedesk[bot]` to the branch-protection push, merge or bypass allowlist of the release branch, and makes the commit status the app posts a required status check.

**Why this priority**: Unblocks release and merge bots on protected branches, but only after the bot can act at all.

**Independent Test**: Install an app on an organization, add its bot to a branch push allowlist, push with an installation token to the protected branch.

**Acceptance Scenarios**:

1. **Given** an app installed on the repository's owner with the repository covered, **When** a repository admin edits branch protection, **Then** the app's bot can be chosen in push, merge and bypass allowlists.
2. **Given** an app not installed on the repository's owner or not covering the repository, **When** a repository admin edits branch protection, **Then** its bot is not offered and cannot be added.
3. **Given** an app with *commit statuses: write*, **When** it posts a status, **Then** the status can be selected as a required status check.

---

### Edge Cases

- The bot user is used to sign in on the web, over SSH, to create personal tokens or to be added to teams: all refused.
- An app deletes a key while it is signing with it: assertions with the deleted key are refused at once; installation tokens already issued with it stay valid until expiry, since deleting a key is routine rotation. A compromised key is handled by deleting it and suspending installations if needed.
- Two keys are active: assertions signed with either are accepted.
- The installing owner later loses ownership of the organization: the installation stays; it belongs to the account, not the person.
- A covered repository is transferred to another account: it leaves the installation, and tokens lose access at once.
- A covered repository is deleted or archived: deleted repositories disappear from the selection; archived repositories stay covered but read-only as for anyone else.
- An app is deleted: all installations, tokens, user authorizations and pending manifest codes are removed; the bot account is removed like a deleted user, so its past content shows as from a deleted user.
- An installation on a user account (not an organization): only that user, as the account owner, manages it.
- Events in private repositories of an account where the app covers only selected repositories are never delivered for uncovered repositories, including organization-level events that reveal repository names.
- Organization-membership events (member permission) are delivered only to apps holding *organization members: read*.
- Apps feature turned off by the site administrator: app pages, assertions, installation tokens and user-to-server tokens of apps are all refused; data is kept.
- A manifest is posted by a third-party website to a user who did not intend it: nothing happens until that user confirms on Gitea's own page, which names the owning account and where credentials will be sent.
- Token request for an installation that belongs to a different app: refused.
- The same installation token used concurrently from several jobs: allowed until expiry or revocation.

## Requirements *(mandatory)*

### Functional Requirements

**Registration, identity and keys**

- **FR-001**: Users MUST be able to register apps under their own account when user apps are allowed (default: allowed), and organization owners MUST be able to register apps under the organization.
- **FR-002**: The system MUST limit the number of apps per owner (default 100, configurable).
- **FR-003**: Each app MUST have a slug unique on the instance, and the system MUST create a bot account named `<slug>[bot]` with the app. The bot account MUST NOT use a seat, sign in through any interactive or SSH channel, hold passwords or personal tokens, or be added to teams or organizations.
- **FR-004**: An app MUST record name, slug, description, homepage, logo, permissions, subscribed events, webhook address, webhook secret, webhook active flag, callback addresses, visibility (private/public) and client credentials.
- **FR-005**: Permissions MUST be chosen per category with levels none/read/write: metadata (always read), contents, issues, pull requests, commit statuses, releases, packages, organization members (read only). Categories MUST correspond to the existing token scope categories.
- **FR-006**: Generating a key MUST return the private key exactly once and keep only the public key and its fingerprint. An app MUST have at most two active keys. Deleting a key MUST take effect immediately for app authentication.
- **FR-007**: Webhook and callback addresses MUST obey the instance's existing outgoing-request host restrictions used for webhooks.
- **FR-008**: App owners (the user, or the owners of the owning organization) MUST be able to edit and delete apps, manage keys and view deliveries; nobody else may, except site administrators for suspension.

**App authentication**

- **FR-009**: App-identity endpoints (the authenticated app, its installations, token issue) MUST accept only an app assertion and MUST reject every other credential; the app assertion MUST be rejected on all other endpoints.
- **FR-010**: An app assertion MUST be accepted only when signed with the single algorithm Gitea issues keys for, by an active key that belongs to the app named in the assertion, with an expiry no more than 10 minutes after issue, not expired, and not issued in the future beyond 60 seconds of clock skew.
- **FR-011**: The app-identity endpoints MUST only expose and act on the authenticated app's own installations.

**Installation**

- **FR-012**: Owners of an account MUST be able to install a public app on that account; a private app MUST be installable only on its owner's account. These rules MUST be enforced for every installation route (UI, API, direct links).
- **FR-013**: The install screen MUST list the app's permissions and events in plain language and require a repository selection: all repositories (including future ones) or selected repositories.
- **FR-014**: An app MUST have at most one installation per account.
- **FR-015**: After installing, the owner MUST be redirected to one of the app's registered callback addresses with the installation identifier.
- **FR-016**: Owners of the installation's account MUST be able to change the repository selection, suspend, unsuspend and uninstall, through UI and API.
- **FR-017**: Repository admins MUST see the installations covering their repository and MUST be able to request an app, which notifies the account owners.
- **FR-018**: Site administrators MUST be able to list all apps and suspend or unsuspend any app instance-wide.

**Installation tokens**

- **FR-019**: Installation tokens MUST be issued only for active (not suspended, not instance-wide suspended) installations of the requesting app.
- **FR-020**: An installation token's repositories and permissions MUST be computed at issue from the installation's accepted permissions and repository selection, and MAY be narrowed by the request to a subset of repositories and lower permission levels. Requests exceeding the computed set MUST be refused.
- **FR-021**: Every use of an installation token MUST additionally be limited by the installation's current state: suspension, uninstall, removal of a repository from the selection, repository transfer, permission reductions and instance-wide suspension MUST take effect for already-issued tokens immediately.
- **FR-022**: Installation tokens MUST expire after the configured lifetime (default and maximum one hour) and MUST be revocable by the app.
- **FR-023**: Installation tokens MUST work on the REST API, Git over HTTP, LFS and the package registry, acting as the bot account, limited per FR-020/FR-021. They MUST NOT grant access to anything a repository-level permission does not cover (account settings, administration, other accounts).
- **FR-024**: Tokens MUST be stored only in a form that cannot be reversed to the token, and displayed only once.
- **FR-025**: An installation token MUST be able to list the repositories it can access.

**Acting for a user**

- **FR-026**: Users MUST be able to authorize an app through the existing sign-in-with-Gitea flow, using the app's client credentials and registered callback addresses, after a consent screen naming the app and its owner.
- **FR-027**: A user-to-server token MUST only reach repositories that are covered by an active installation of the app and accessible to the user, and on each its effective permission MUST be the lower of the user's own permission and the installation's permission.
- **FR-028**: User-to-server tokens MUST expire after the configured lifetime (default eight hours), with refresh for up to 30 days; users MUST be able to revoke an app's authorization at any time, effective immediately.
- **FR-029**: Content created with a user-to-server token (commits through the API, issues, comments, releases, reviews) MUST show the user as author with a "via <app name>" badge.

**Changing an app**

- **FR-030**: When an app owner adds or raises permissions or adds events, owners of every installation MUST be notified in-app and by email with the list of changes, the installation page MUST mark changed lines as **Updated**, and the change MUST apply to an installation only after an owner of that account accepts it.
- **FR-031**: Removing or lowering permissions and removing events MUST apply to all installations at once.

**Events**

- **FR-032**: An app MUST be able to subscribe once, for all installations, to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository, member.
- **FR-033**: An event MUST be delivered to an app only when the event's repository is covered by an active installation that has the subscription accepted and the permission needed to read that kind of content.
- **FR-034**: Payloads MUST have the same shape as repository webhook payloads plus the installation (identifier and account), signed with the app's webhook secret the same way repository webhooks are signed.
- **FR-035**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added/removed) MUST always be delivered.
- **FR-036**: App settings MUST list recent deliveries with request and response details and allow redelivery, with the same retry behavior as repository webhooks.

**Manifests and logos**

- **FR-037**: Signed-in users MUST be able to submit a manifest (name, homepage, description, logo address, webhook address and active flag, redirect address, callback addresses, visibility, default permissions, default events) for their account, or for an organization they own, and see a confirmation page showing the app as it will be created, its owning account and the redirect host. Nothing is created before the user confirms on that page.
- **FR-038**: The confirmation page MUST show each manifest problem next to its field with the received value.
- **FR-039**: On confirmation, the system MUST create the app and its first key and redirect to the redirect address with a code that is single-use, valid 10 minutes, stored only in irreversible form, and exchangeable without other authentication for the App ID, client credentials, webhook secret and private key.
- **FR-040**: Logo downloads (from manifests and when an owner sets a logo address in settings) MUST obey the instance's outgoing-request host restrictions on the initial address and on every redirect hop, follow at most five redirects, time out after 10 seconds, accept at most the configured size (default 1 MB), accept only images, and store the result resized to 256×256 in Gitea so the logo is never loaded from a third-party host.
- **FR-041**: A failed logo download MUST report the HTTP status, content type and failure reason, and MUST NOT show the response body.

**Branch protection and statuses**

- **FR-042**: Repository admins MUST be able to add the bot account of an app whose active installation covers the repository to branch-protection push, merge and bypass allowlists.
- **FR-043**: Apps with *commit statuses: write* MUST be able to post commit statuses, which can be used as required status checks.

**Configuration, audit and metrics**

- **FR-044**: Site administrators MUST be able to configure: feature on/off (default on), whether ordinary users may register apps (default yes), installation token lifetime (default and maximum one hour), user token lifetime (default eight hours), apps per owner (default 100), logo size limit (default 1 MB).
- **FR-045**: The system MUST record audit events for app creation, update (with changed fields), deletion, key creation and deletion, installation creation, deletion, suspension, unsuspension, repository selection changes, permission-change acceptance, instance-wide suspension and installation token issue (installation, repository count, permissions). Secrets, keys and tokens MUST NOT be recorded.
- **FR-046**: The system MUST make available counts of apps registered, active installations, tokens issued per hour and delivery success rate to site administrators.

### Key Entities

- **App**: An integration registered by a user or organization (its owner). Holds descriptive data, logo, requested permissions and events, webhook settings and secret, callback addresses, visibility, client credentials and a link to its bot account.
- **Bot account**: A non-interactive account `<slug>[bot]` created with the app; the author of everything done with installation tokens.
- **App key**: A public key and fingerprint belonging to one app; at most two active.
- **Installation**: An app installed on one account. Holds repository selection mode, the permissions and events accepted by the account owners, installer, and suspension state.
- **Installation repository**: A repository included in a *selected repositories* installation.
- **Installation token**: A one-hour credential for one installation, with its repository set and permissions fixed at issue and further limited by the installation's current state.
- **Manifest code**: A one-time, 10-minute code linking a manifest-created app to the website that requested it.
- **User authorization**: A user's consent for an app to act on their behalf, backing user-to-server tokens.
- **App delivery**: An event delivery to an app's webhook address, tied to an installation, with request/response history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app and download its private key in under 5 minutes; from a manifest, in one confirmation click.
- **SC-002**: An organization owner can install an app on selected repositories in under 2 minutes, and sees every permission and event before confirming.
- **SC-003**: After suspend, uninstall, removal of a repository from a selection, or instance-wide suspension, 100% of subsequent requests by the app to the affected repositories are refused, with no grace period.
- **SC-004**: No credential an app sends with a request (other than to obtain tokens) is valid for more than one hour (installation) or eight hours (user-to-server).
- **SC-005**: In tests, no installation token or user-to-server token reaches a repository outside its installation or exceeds the lower of the granted permissions, across REST API, Git over HTTP, LFS and the package registry.
- **SC-006**: Bot accounts consume no seats; 30% of design-partner machine users are deactivated after a matching app is installed, by June 2027.
- **SC-007**: 99% of event deliveries to reachable app endpoints succeed within the existing webhook retry policy, and each delivery is visible in recent deliveries.
- **SC-008**: Developers fix rejected manifests without support help: every rejected manifest field shows the reason and received value.

## Assumptions

- **Security over PRD wording — suspension (G4 vs PRD FR-7)**: The PRD states issued tokens stay valid after suspension so running jobs finish; this contradicts G4 ("cuts off access at once") and the Ondine Energy need. Suspension, uninstall, selection changes and permission reductions take effect immediately for issued tokens (FR-021), as GitHub Apps do.
- **Security over PRD wording — user-to-server permissions (PRD FR-10)**: The PRD grants user-to-server tokens the installation's permissions; that would let Lena (read access) write through the app. Effective permission is the lower of the user's and the installation's (FR-027), matching GitHub and GitLab practice.
- **Security over PRD wording — permission increases (PRD 7.6/FR-5)**: An app owner could otherwise grant themselves new access to every installed organization without owner review, defeating G2. Increases require acceptance per installation (FR-030); reductions apply at once. This mirrors GitHub Apps.
- **Security over PRD wording — logo download (PRD 7.2)**: Logo downloads follow the existing `[security]` outgoing host allow list on every hop, so internal artifact servers work once the site administrator allows them, as for webhooks. The first 2 KB of the response body is not shown, since any user could otherwise read internal HTTP responses through the logo fetcher; status, content type and reason are enough to fix a manifest.
- **App assertion verification (PRD 9.2)**: The key found by fingerprint must belong to the app named in the assertion, and only one signing algorithm is accepted, so one app's key can never authenticate as another app.
- **Private apps (PRD 12)**: "Only on the owner's account" is enforced on every install route, not just by hiding from the directory.
- **Events (PRD 9.4)**: Events are filtered by the installation's repository selection and permissions, not only by the repository owner, so selected-repository installations (Corvina Health) never see uncovered repositories.
- **Check runs (PRD open question 3)**: Gitea has no check-run API today; 1.29 covers commit statuses only and the check-run event is not offered. Check runs follow in a later release.
- **App directory install counts (open question 1)**: Shown only to site administrators and the app owner, to avoid revealing which organizations use which vendor.
- **Admin listing (open question 2)**: A separate **Site administration → Apps** page; bot accounts are also visible in the user list with their existing Bot type.
- **Naming (open question 4)**: The UI uses "bot account", matching Gitea's existing Bot user type.
- **Installations on user accounts**: Supported (PRD 7.3); the user is the account owner.
- **Key deletion**: Does not revoke installation tokens already issued (at most one hour left); suspension is the tool for a compromised app.
- **App deletion**: Removes installations, tokens, authorizations and codes; the bot account is deleted the same way users are, keeping history attributed to a deleted user.
- **Manifest flow**: Arriving cross-site without a form token is intended (as on GitHub); nothing is created or downloaded into permanent storage until the user confirms on Gitea's page, and the page names where credentials will be sent.
- **Reused infrastructure**: Existing sign-in-with-Gitea (OAuth2) provider, webhook delivery queue, retry policy and signature format, avatar storage, notification/email and audit systems are reused; existing OAuth2 applications keep working unchanged.
- **Out of scope**: marketplace, billing, app reviews, multi-instance apps, hosting app code, replacing OAuth2 applications, fine-grained personal access tokens, check runs and annotations.
