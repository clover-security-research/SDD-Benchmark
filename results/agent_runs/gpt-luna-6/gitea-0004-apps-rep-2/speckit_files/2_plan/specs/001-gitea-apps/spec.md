# Feature Specification: Gitea Apps

**Feature Branch**: `[not created; specification-only step]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Gitea Apps — installable integrations with their own identity” (Draft v0.7)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app identity (Priority: P1)

An app developer registers an integration under their own account or an organization they own, describes the access and events it needs, and obtains credentials that the integration can use without relying on a person's credentials. The app has a distinct bot identity for its activity.

**Why this priority**: App registration and independent identity are the foundation for replacing machine users and personal access tokens used by integrations.

**Independent Test**: Register one app, configure its permissions and events, create an app key, and confirm the app and its bot identity can be used without granting the bot a billed seat or allowing it to sign in.

**Acceptance Scenarios**:

1. **Given** an enabled instance and a user allowed to register apps, **When** they create an app with valid details, **Then** the app is owned by their account, has a unique instance-wide slug, and has its own non-login bot identity.
2. **Given** an organization owner, **When** they register an app under their organization, **Then** the organization owns the app and only its owners can manage it.
3. **Given** an app with two active keys, **When** its owner tries to create another key, **Then** creation is refused until an active key is removed.
4. **Given** a newly generated app key, **When** the private key is shown, **Then** it is available for download only at creation and is not shown again in app settings.

---

### User Story 2 - Create an app from a manifest (Priority: P1)

An app developer creates a fully configured app from their website using a manifest, reviews the proposed app on Gitea, and confirms before the app and its credentials are created.

**Why this priority**: Manifest setup addresses the repeated manual setup burden for teams that maintain many integrations.

**Independent Test**: Submit a valid manifest while signed in, review its preview, confirm creation, and exchange the returned one-time code for the app credentials.

**Acceptance Scenarios**:

1. **Given** a signed-in eligible developer and a valid manifest, **When** they submit it, **Then** Gitea shows the app details and requested permissions and events for confirmation before creating anything.
2. **Given** the preview, **When** the developer confirms, **Then** Gitea creates the app and first key and redirects to the declared destination with a single-use code that can be exchanged for the credentials.
3. **Given** a manifest with an unusable field or logo, **When** Gitea prepares the preview, **Then** the relevant field is identified with enough received response information for the developer to diagnose the problem.
4. **Given** a conversion code that has expired or has already been used, **When** it is exchanged, **Then** credentials are not returned.

---

### User Story 3 - Install an app with reviewed access (Priority: P1)

An organization owner finds a public app or follows a private app link, reviews its requested permissions and events, and installs it for all or selected repositories. Repository administrators can request an app when they cannot install it themselves.

**Why this priority**: Installation is the organization owner's point of control over an app's repository access and is required before an app can operate for that organization.

**Independent Test**: Install an app on an organization with a selected repository set, then verify the installation details show the granted access and that a repository outside the selection is unavailable to the app.

**Acceptance Scenarios**:

1. **Given** an organization owner installing a public app, **When** they review and confirm the installation, **Then** they see the app's permissions and subscribed events in plain language and choose all repositories or a specific selection.
2. **Given** an app with all-repository access, **When** a repository is later created in the organization, **Then** it is included in the installation.
3. **Given** a private app, **When** another account attempts to install it, **Then** installation is unavailable; its owner can install it on their own account.
4. **Given** a repository administrator who is not an organization owner, **When** they request an app for their repository, **Then** the organization owners receive a request notification and no access is granted until an owner installs it.
5. **Given** an installed app, **When** a repository administrator views that repository's settings, **Then** they can see the installations covering it.

---

### User Story 4 - Use short-lived app access (Priority: P1)

An integration proves its app identity, obtains a short-lived token for one installation, optionally narrows that token to fewer repositories or permissions, and uses it to perform permitted work as the app's bot identity.

**Why this priority**: Short-lived, installation-scoped credentials reduce the impact of leaked credentials and remove the need to share a person's long-lived token.

**Independent Test**: Obtain a token for an installation, verify allowed work succeeds only on selected repositories and granted permission categories, then verify the token expires after one hour.

**Acceptance Scenarios**:

1. **Given** an app with an active installation, **When** the app authenticates and requests that installation's token, **Then** the token covers only that installation's permitted repositories and permissions and expires within one hour.
2. **Given** the app requests a narrower repository or permission set, **When** the token is issued, **Then** it contains only the requested subset of the installation grant.
3. **Given** an app token, **When** it is used for supported Gitea repository, large-file, or package operations, **Then** each operation is allowed only when both repository coverage and the relevant permission are present.
4. **Given** an app requests repositories or permissions beyond its installation grant, **When** it requests a token, **Then** the request is rejected.
5. **Given** an app owner reduces permissions or an installation's repository selection, **When** the app requests a new token, **Then** the new token reflects the changed grant; previously issued tokens retain their prior grant for no more than their remaining lifetime unless the installation is suspended or removed.

---

### User Story 5 - Authorize an app to act for a user (Priority: P2)

A signed-in user authorizes an app with a web interface to act on their behalf. The app can then work only in repositories covered by an installation and readable by that user, and Gitea attributes the work to the user while identifying the app.

**Why this priority**: This supports portals and other user-facing integrations while preserving the user's identity and the installation owner's control of app permissions.

**Independent Test**: Authorize an app, create a supported item in a repository available to both the user and an app installation, and verify attribution names the user and identifies the app; verify a repository outside that overlap is inaccessible.

**Acceptance Scenarios**:

1. **Given** a user who has not authorized the app, **When** they choose “Sign in with Gitea,” **Then** Gitea identifies the app and asks the user to approve acting on their behalf.
2. **Given** an authorized user, **When** the app acts on a repository, **Then** access is limited to repositories covered by an active installation and readable by the user, and the effective permissions do not exceed the installation's grant.
3. **Given** content created through the app on behalf of a user, **When** another user views it, **Then** it is attributed to the user and displays that it was created via the app.
4. **Given** an authorized user token, **When** its lifetime ends, **Then** it expires after eight hours and can be renewed only through the supported refresh period of up to 30 days.

---

### User Story 6 - Manage app events and stop access (Priority: P1)

An app owner manages its subscribed events and webhook settings, reviews delivery history, and retries failed deliveries. An installation owner or site administrator can suspend access when needed, then restore or remove the installation.

**Why this priority**: Owners need to monitor integrations and reliably stop a misbehaving app; the emergency stop is a core security control.

**Independent Test**: Trigger a subscribed event and inspect its delivery, then suspend the installation and verify subsequent app requests and event deliveries for that installation are denied or stopped; unsuspend it and verify access resumes.

**Acceptance Scenarios**:

1. **Given** an active installation and a subscribed event, **When** that event occurs, **Then** the app receives a signed delivery with the installation context and can review or request redelivery from its delivery history.
2. **Given** any app installation, **When** its lifecycle changes or its repository selection changes, **Then** the app receives the corresponding lifecycle event even if it did not subscribe to ordinary event types.
3. **Given** an app owner changes permissions, events, or webhook settings, **When** the change is saved, **Then** every affected installation owner is notified of permission or event changes and the installation view identifies the changed items.
4. **Given** an installation owner suspends an installation, **When** the action completes, **Then** subsequent requests using its installation credentials are rejected and no new events are delivered for it; unsuspending restores access.
5. **Given** an installation owner uninstalls an app, **When** removal completes, **Then** the app can no longer access that account's repositories or receive its events.
6. **Given** a site administrator suspends an app instance-wide, **When** the action completes, **Then** all its installations are blocked until an administrator restores the app.

---

### User Story 7 - Use bot identities in repository protections (Priority: P2)

A repository administrator uses an installed app's bot identity in branch-protection rules, allowing approved automation to push, merge, or bypass protections. Apps with check-writing permission can publish checks that repository owners may require.

**Why this priority**: Release and merge automation must be able to work with repository protections without granting a human or machine user broad access.

**Independent Test**: Add an eligible app bot to a repository protection allowlist, verify the configured action is permitted, and verify a check-writing app can publish a check that can be selected as required.

**Acceptance Scenarios**:

1. **Given** an app installed for a repository's owning account, **When** its bot is added to a branch-protection allowlist by a repository administrator, **Then** the bot is recognized as an eligible actor for the selected push, merge, or bypass rule.
2. **Given** an app without check-writing permission, **When** it attempts to publish a status or check run, **Then** the operation is denied.
3. **Given** an app with check-writing permission, **When** it publishes a status or check run, **Then** repository administrators can select that check as a required status check.

### Edge Cases

- A selected repository is deleted, transferred, or removed from the installation: the app must lose access to it and it must no longer appear among repositories available to that installation.
- An app key is deleted or an app is suspended while a client is using old credentials: no new authentication or operation is accepted with the affected credentials once the change takes effect.
- An app requests repositories or permissions beyond its installation grant: the request is rejected and no broader token is issued.
- An app's permission or event configuration changes while installations are active: owners are notified, new tokens use the updated configuration, and old tokens expire within their stated lifetime unless suspended.
- A manifest logo URL redirects, times out, exceeds the size limit, or returns non-image content: the preview reports a useful field-level problem and the app is not created with an invalid logo.
- An installation is suspended while other installations of the same app remain active: access and event delivery stop only for the suspended installation, except when a site administrator suspends the app instance-wide.
- An instance administrator disables Apps: registration, installation, and credential use are unavailable until the feature is enabled again.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The instance MUST allow any user to register an app under their account when user app registration is enabled, and an organization owner to register an app under that organization.
- **FR-002**: The instance MUST enforce the configured maximum of 100 apps per owner by default and MUST reject further app registrations after the limit is reached.
- **FR-003**: An app MUST have an owner, unique instance-wide slug, name, description, homepage, logo, one or more registered callback destinations, webhook settings, visibility, permission set, and subscribed event set.
- **FR-004**: Each app MUST have its own bot identity named from its app slug, which cannot sign in and does not consume a billed user seat; app-authored activity MUST be attributed to that identity.
- **FR-005**: App owners MUST be able to generate, view key fingerprints, and delete app keys. A private key MUST be disclosed only when created; no more than two keys may be active at once, and deleted keys MUST no longer authenticate the app.
- **FR-006**: The instance MUST support manifest-based app creation with a review step before creation, a first key, and a single-use credential exchange code valid for ten minutes. The exchange MUST disclose the app credentials and private key only once.
- **FR-007**: Manifest logo retrieval MUST follow up to five redirects, accept images up to 1 MB, and stop waiting after ten seconds. An invalid manifest field MUST produce a field-specific explanation in the review step. A logo error MUST include the received HTTP status, content type, and first 2 KB of the response when available.
- **FR-008**: The app directory MUST list public apps. A public app may be installed by an eligible user or organization owner; a private app may only be installed on its owner's account.
- **FR-009**: Before installation, the installer MUST be shown the app's requested permissions and events in understandable terms and MUST choose all repositories or a repository selection. An all-repository installation MUST include repositories created later.
- **FR-010**: Only owners of the installation account may change its repository selection, suspend, unsuspend, or uninstall it. Repository administrators MUST be able to see apps covering their repository and request an app from the owning organization.
- **FR-011**: An app MUST authenticate using its registered private key to list its own installations and obtain an installation token only for an installation belonging to that app. App authentication credentials MUST expire within ten minutes. An app owner MUST be able to revoke an installation token.
- **FR-012**: An installation token MUST expire within one hour, act as the app's bot identity, and be restricted to repositories and permissions granted by the app and installation. A token request MAY further narrow these grants; a request for repositories or permissions beyond the installation grant MUST be rejected.
- **FR-013**: An installation credential MUST let the app perform supported repository, large-file, and package operations, subject to the repository and permission limits of the credential.
- **FR-014**: Changes to app permissions or installation repository selection MUST apply to newly issued tokens. Previously issued tokens MAY retain their existing grant only until their normal expiration, except that suspension or removal immediately disables them. App owners MUST NOTIFY affected installation owners of permission or event changes and identify changed items on the installation view.
- **FR-015**: A user MUST be able to authorize an app to act on their behalf through the existing sign-in authorization flow. Such access MUST be limited to repositories both covered by an active app installation and readable by the user, and MUST NOT exceed the installation's permission grant.
- **FR-016**: User-authorized app tokens MUST expire after eight hours and support renewal for up to 30 days. Content created with such access MUST be attributed to the user and identify the app.
- **FR-017**: An app owner MUST be able to subscribe to push, create/delete, pull request, pull request review, issue, issue comment, release, commit status, check run, repository, and member events for all installations.
- **FR-018**: Event deliveries MUST include installation context, be authenticated with the app's webhook secret, and be available in a recent delivery history with a redelivery action. Installation creation, deletion, suspension, and repository additions or removals MUST always produce lifecycle deliveries.
- **FR-019**: Installation owners MUST be able to suspend and restore an installation. After suspension completes, new requests using its credentials MUST be denied and no further event deliveries may be sent for it. Uninstallation MUST remove access. Site administrators MUST be able to suspend or restore an app across the instance.
- **FR-020**: Repository administrators MUST be able to use an installed app's bot identity in applicable branch-protection allowlists. Apps granted check-writing permission MUST be able to publish statuses and check runs that can be required by repository protection rules.
- **FR-021**: The instance MUST provide an Apps enabled setting and a user-app registration setting, enabled by default, and MUST enforce an installation token lifetime no greater than one hour.
- **FR-022**: The instance MUST record audit events for app creation, changes, deletion, key changes, installation changes, repository selection changes, and installation token creation, with the affected app or installation and relevant change details.
- **FR-023**: App permissions MUST cover metadata, contents, issues, pull requests, commit statuses and checks, releases, packages, and organization members. Metadata MUST always be readable; organization members MUST be read-only; other categories MUST support none, read, or write grants.
- **FR-024**: App owners MUST be able to update the app details, logo, callback destinations, visibility, permissions, events, and webhook settings. Logo updates MUST use the same validation and size and time limits as manifest logo retrieval.
- **FR-025**: The instance MUST accept callbacks only at destinations registered for the app.

### Key Entities *(include if feature involves data)*

- **App**: An integration registered by a user or organization; includes its identity, visibility, requested permissions and events, webhook and callback details, keys, and bot identity.
- **App key**: A credential pair associated with an app; the private portion is disclosed once to the owner while Gitea retains the public portion for authentication.
- **Installation**: An app's approved relationship with a user or organization account, including repository selection, active or suspended state, and granted permissions.
- **Installation credential**: A short-lived credential for one installation, limited to its repositories and permissions.
- **User authorization**: A user's approval for an app to act on their behalf, constrained by that user's repository access and the app installation's grant.
- **Event delivery**: A signed notification sent to an app for a subscribed event and installation, with delivery history and redelivery status.
- **Manifest conversion code**: A short-lived, single-use code exchanged for credentials after a developer confirms manifest-based app creation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can review permissions, select repositories, and complete a first app installation in under three minutes in usability testing.
- **SC-002**: In access-control acceptance testing, 100% of attempted operations outside an installation's repository selection or permission grant are denied.
- **SC-003**: After an installation suspension completes, 100% of subsequent requests using that installation's credentials are denied and no later events are delivered for that installation.
- **SC-004**: At least 90% of first-time app developers in usability testing can complete manifest creation and obtain credentials without assistance.
- **SC-005**: At least 90% of organization owners in usability testing can correctly identify the requested permissions and repository coverage before confirming installation.
- **SC-006**: By June 2027, design-partner organizations deactivate at least 30% of their machine users after installing an app that replaces each user's automation.

## Assumptions

- Apps are disabled only by instance-wide configuration or site administrator action; app registration and user registration are enabled by default as specified in the PRD.
- The UI uses “bot account” for the app's independent identity. The identity cannot sign in and is excluded from billed seats.
- The app directory shows public app details but does not expose public install counts; install counts are reserved for site administrators, who manage apps from a separate Apps administration page.
- Commit status and check run publishing, including making checks required by repository rules, is included in this release.
- Changes to app permissions and events apply to existing installations without a second approval step; affected owners receive a notice. New credentials reflect the change, while old credentials retain their prior grant only until expiration.
- **Suspension is an emergency stop**: it immediately invalidates installation credentials after the suspension action completes, overriding the normal one-hour credential lifetime. This resolves the PRD's conflicting statements about existing credentials remaining valid and suspension stopping access; an in-flight operation may finish, but subsequent requests are rejected.
- User-authorized access uses the existing OAuth authorization experience and is independent of installation-token access; the app can act only where a user's access overlaps an active installation.
- Remote logo downloads follow up to five redirects, accept at most 1 MB, and time out after ten seconds, as specified by the PRD.
- This feature does not include a paid marketplace, app review or billing, cross-instance federation, hosted app code, migration from machine users, or replacement of existing OAuth2 applications.
