# Feature Specification: Gitea Apps

**Feature Branch**: `not created (specification only)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Gitea Apps — installable integrations with their own identity” (Draft v0.7, 1 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app (Priority: P1)

An app developer registers an integration under their user or organization account, describes the access and events it needs, and obtains credentials that let the integration identify itself independently of a person. They can also create the app from a manifest submitted by their website.

**Why this priority**: Registration creates the app identity and is required before owners can install or use an integration.

**Independent Test**: Register an app through settings and through a valid manifest, then verify that its owner can view its settings, identify its bot account, and retrieve its initial private key once.

**Acceptance Scenarios**:

1. **Given** an authenticated user with app registration enabled, **When** they create an app with valid details, **Then** the app is owned by that user, has a unique slug and associated bot account, and its name, description, homepage, logo, callback, webhook, visibility, permissions, and events appear in their app settings.
2. **Given** an organization owner, **When** they register an app under their organization, **Then** the organization owns the app and its authorized owners can manage it.
3. **Given** an app manifest with valid fields, **When** its developer submits it and confirms the preview, **Then** Gitea creates the app and returns a single-use conversion code that can be exchanged within ten minutes for the app credentials and private key.
4. **Given** a manifest with an invalid or unusable field, **When** Gitea prepares the preview, **Then** the developer sees the received value and a field-specific explanation before deciding whether to continue or correct the manifest.
5. **Given** an app already has two active keys, **When** its owner tries to add another, **Then** the request is rejected until a key is removed; each private key is downloadable only when created, and a removed key cannot authenticate further requests.
6. **Given** a manifest or app setting with a usable logo URL, **When** Gitea imports the logo, **Then** it follows up to five redirects, stores a 256×256 copy, and displays that copy without hot-linking the original host; an unusable or oversized image produces a field-specific problem with the HTTP status, content type, and first 2 KB of the response.
7. **Given** an app owner, **When** they edit the app’s details, permissions, events, webhook settings, or visibility, **Then** the updated settings are saved and reflected in the app’s settings view.
8. **Given** a public app, **When** an instance user opens the app directory, **Then** they can browse the app’s public details and open its installation page.
9. **Given** an app owner, **When** they delete an app, **Then** its installations and app access end immediately, while existing content and historical attribution remain identifiable.

---

### User Story 2 - Install and control an app (Priority: P1)

An organization owner reviews an app’s requested permissions and events, chooses all or selected repositories, and installs it. The owner can later change repository coverage, suspend, resume, or uninstall it. Repository admins can see coverage and request an app from the organization owners.

**Why this priority**: Installation is the consent and access-control point that replaces broad, unmanaged machine-user credentials.

**Independent Test**: Install a public app on a test organization with selected repositories, verify its listed access and repository coverage, then suspend and uninstall it and verify that no new access is granted.

**Acceptance Scenarios**:

1. **Given** an organization owner viewing an installable app, **When** they start installation, **Then** Gitea shows the app’s permissions and subscribed events in understandable language and lets the owner choose all repositories or a selection.
2. **Given** a public app, **When** an organization owner installs it, **Then** it becomes available only to the repositories selected by that owner; an all-repositories installation also covers repositories created later.
3. **Given** a private app, **When** an account other than its owner attempts to install it, **Then** installation is denied.
4. **Given** a public app, **When** a user installs it on their own account, **Then** access is limited to the repositories selected by that user.
5. **Given** a repository admin who is not an organization owner, **When** they request an app for a repository, **Then** the organization owners receive a request notification and the app gains no access until an owner installs it.
6. **Given** an active installation, **When** an owner changes its repository selection, **Then** future access is limited to the updated selection and the app is notified that installation coverage changed.
7. **Given** an active installation, **When** an owner suspends it, **Then** new credentials and event deliveries stop immediately; previously issued credentials remain usable only until their normal expiry, no later than one hour after issue.
8. **Given** an active or suspended installation, **When** an owner uninstalls it, **Then** the installation is removed and no new access or event delivery is available to the app.

---

### User Story 3 - Use the app’s identity and permissions (Priority: P1)

An installed app proves its identity, obtains a short-lived credential for one installation, and performs only the actions and repository access approved for that installation. Its activity appears under the app’s bot identity and uses no user seat.

**Why this priority**: This enables integrations to replace machine users while keeping access scoped and attributable.

**Independent Test**: Use an app’s credential against an allowed and a disallowed repository, exercise allowed and disallowed permission levels, and confirm the credential expires within its stated lifetime and the action is attributed to the app bot.

**Acceptance Scenarios**:

1. **Given** an app with an active key and installation, **When** it requests an installation credential, **Then** the credential grants only the app’s current permissions and repositories in that installation and expires within one hour.
2. **Given** an installation credential, **When** the app narrows it to repositories or permissions within the installation’s approved access, **Then** the resulting credential grants only that narrower access; requests to exceed the approved access are rejected.
3. **Given** an installation credential, **When** the app accesses a repository outside its credential’s repository set or performs an action beyond its permission level, **Then** access is denied.
4. **Given** a valid installation credential, **When** the app uses supported REST, Git-over-HTTP, large-file storage, or package-registry functions, **Then** the same repository and permission limits apply on each surface.
5. **Given** the app owner changes app permissions or subscribed events, **When** an installation is next used, **Then** newly issued credentials reflect the current app settings, each affected installation owner receives in-app and email notifications, and changed lines are marked on the installation page.
6. **Given** an app installed on a repository’s owner has a bot account, **When** an authorized repository admin reviews branch-protection allowlists, **Then** the bot can be added to eligible push, merge, and bypass lists like other eligible accounts.
7. **Given** an app with write access to commit statuses and checks, **When** it posts a status or check result, **Then** repository administrators can use that result as a required status check.
8. **Given** an app bot account, **When** a person attempts to sign in as that account, **Then** sign-in is unavailable and the account does not consume a user seat.
9. **Given** an app with an active key, **When** it authenticates using a credential that expires within ten minutes and lists its installations, **Then** it sees only its own installations and can request a credential only for one of them.
10. **Given** an app with an active installation credential, **When** it revokes that credential, **Then** the revoked credential can no longer be used.

---

### User Story 4 - Receive and manage app events (Priority: P2)

An app owner configures one webhook destination and event subscriptions for the app. The app receives events for its active installations, can verify their origin, and the owner can inspect and redeliver recent deliveries.

**Why this priority**: Centralized event delivery lets an integration serve multiple installations without separately configuring each repository.

**Independent Test**: Install an app on two accounts, trigger subscribed events in covered repositories, and verify each delivery identifies the installation, is verifiable with the configured secret, and can be viewed and redelivered by the app owner.

**Acceptance Scenarios**:

1. **Given** an app subscribed to an event, **When** that event occurs in a repository covered by an active installation, **Then** the app receives a delivery containing the event data and the installation account identity.
2. **Given** an event occurs outside an app’s repository coverage or is not subscribed to, **When** Gitea processes the event, **Then** the app receives no corresponding delivery.
3. **Given** an installation is created, deleted, suspended, or has repositories added or removed, **When** the lifecycle change occurs, **Then** the app receives the corresponding lifecycle event even if it did not subscribe to ordinary repository events.
4. **Given** a delivery attempt, **When** an owner opens recent deliveries, **Then** they can inspect its outcome and request redelivery.
5. **Given** an app owner who updates event subscriptions or webhook settings, **When** they save the changes, **Then** future deliveries use the updated settings and the app remains manageable from its settings page.

---

### User Story 5 - Authorize an app to act for a user (Priority: P2)

A signed-in user authorizes an app with its own user-facing interface to act on their behalf. The app can reach only repositories both covered by an app installation and readable by that user. Content created through this authorization identifies the user and the app.

**Why this priority**: User authorization supports portals and tools where actions should be attributed to the person using the integration.

**Independent Test**: Authorize an app as a user with mixed repository access, verify the app can reach only the overlap of user-readable and installed repositories, create supported content, and verify attribution names the user and app.

**Acceptance Scenarios**:

1. **Given** a user who has not authorized an app, **When** they approve its authorization request, **Then** the app receives user authorization through the standard sign-in flow.
2. **Given** an authorized user, **When** the app requests access to repositories, **Then** it can reach only repositories that are both covered by an installation and readable by that user, with permissions limited to the installation’s permissions.
3. **Given** a user-authorized app creates a commit, issue, comment, release, or review, **When** the content is displayed, **Then** the user is shown as its author with an indication that it was created through the app.
4. **Given** a user’s authorization credential expires, **When** the app continues its session, **Then** it can renew the authorization within its refresh period; after revocation or expiration, the former credential no longer grants access.

---

### User Story 6 - Govern apps across the instance (Priority: P2)

The site administrator enables or disables Gitea Apps, controls user app registration and global limits, and can suspend an app across the instance. The administrator can review app and installation activity.

**Why this priority**: Instance-wide controls let administrators roll out the feature safely and respond to misuse.

**Independent Test**: Change app feature and user-registration settings, verify that registration and installation behavior follows those settings, then suspend an app globally and verify it cannot gain access through its installations.

**Acceptance Scenarios**:

1. **Given** Gitea Apps are disabled, **When** a user attempts to use app registration or installation, **Then** those capabilities are unavailable and existing app access is not granted through the disabled feature.
2. **Given** user app registration is disabled, **When** an ordinary user attempts to register an app, **Then** registration is denied while organization owners can still register apps for organizations.
3. **Given** an app has reached its owner’s configured app limit, **When** the owner attempts to register another app, **Then** registration is denied with an explanation.
4. **Given** a site administrator suspends an app instance-wide, **When** any of its installations attempt to obtain new access or deliver events, **Then** those operations are blocked until the administrator restores the app.
5. **Given** an administrator changes app, user-registration, app-count, credential-lifetime, or logo-size settings, **When** a user next registers or uses an app, **Then** the changed policy applies, with installation credentials capped at one hour.
6. **Given** an app or installation security action occurs, **When** an administrator reviews the audit history, **Then** app changes, key changes, installation changes, and installation credential issuance are recorded.

### Edge Cases

- A slug already in use cannot be registered again; the owner is told which field must change.
- A manifest logo URL that cannot be retrieved, exceeds the configured size limit, or does not provide a usable image is reported in the preview; Gitea does not hot-link it as the app logo.
- A selected repository that is no longer available to the installing account cannot receive app access; the owner can review the current selection.
- Removing an app key blocks future authentication with that key immediately, even while another key remains active.
- An app permission or event change is reflected in newly issued credentials and triggers owner notifications for affected installations.
- Suspending an installation or app blocks new credentials and event deliveries immediately; an already issued installation credential can remain valid only until its one-hour expiry.
- A user-to-server credential cannot expand access beyond the intersection of the user’s readable repositories and repositories covered by the app’s installations.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gitea MUST allow any authenticated user to register an app under their own account when app registration is enabled, and organization owners to register apps under their organization.
- **FR-002**: Gitea MUST enforce the configured maximum number of apps per owner, defaulting to 100.
- **FR-003**: An app MUST have a unique instance-wide slug, owner, name, description, homepage, logo, callback details, webhook destination and secret, visibility, permission set, event subscriptions, and an associated bot account named from its slug. Permissions MUST cover metadata (read-only), contents, issues, pull requests, commit statuses and checks, releases, packages, and organization members (read-only), using none, read, or write where applicable.
- **FR-004**: App bot accounts MUST not be able to sign in and MUST not consume a user seat.
- **FR-005**: App owners MUST be able to create and remove app keys; the private key MUST be shown for download only when created, and no app may have more than two active keys.
- **FR-006**: Gitea MUST support manifest-based app registration with a reviewable confirmation step, field-specific validation feedback, a single-use conversion code valid for ten minutes, and delivery of the created app’s ID, client credentials, webhook secret, and private key upon successful exchange.
- **FR-007**: Gitea MUST import an app logo from its configured URL, store a 256×256 image for use by Gitea, follow up to five redirects, and reject downloads that exceed the configured one-megabyte default limit or ten-second timeout.
- **FR-008**: App owners MUST be able to edit app details, permissions, events, webhook configuration, visibility, and keys, and view recent webhook deliveries with the option to redeliver.
- **FR-009**: A public app MUST be installable by any account on the instance; a private app MUST be installable only on its owner’s account.
- **FR-010**: Before installation, Gitea MUST show the requested permissions and events and let an account owner choose all repositories or selected repositories.
- **FR-011**: An all-repositories installation MUST include repositories created later; a selected-repositories installation MUST be limited to the chosen repositories.
- **FR-012**: Only owners of the installation account MUST be able to change its repository selection, suspend, resume, or uninstall it. Repository admins MUST be able to view installations covering their repository and request an installation from its owners.
- **FR-013**: A repository app request MUST notify the installation account’s owners and MUST NOT grant access before an owner installs the app.
- **FR-014**: An app MUST be able to use proof of its active private key, in an authentication credential expiring within ten minutes, to list its installations and request an installation credential for one of them.
- **FR-015**: An installation credential MUST expire within one hour of issue and MUST grant only the current app permissions and repositories allowed by that installation.
- **FR-016**: An app MUST be able to narrow an installation credential to a subset of the installation’s repositories and permissions, and MUST NOT be able to expand either set.
- **FR-017**: Installation credentials MUST apply their repository and permission limits to repository API actions, Git-over-HTTP, large-file storage, and package-registry access.
- **FR-018**: App permission or event changes MUST be reflected in newly issued installation credentials and MUST notify owners of affected installations by in-app and email notifications with a summary of the changed permissions or events; affected lines MUST be marked as updated on the installation page.
- **FR-019**: Suspending an installation or an app MUST immediately prevent new credentials and event deliveries. Existing installation credentials MUST remain valid only until their normal expiry, no later than one hour after issue.
- **FR-020**: A user MUST be able to authorize an app through the standard authorization-code sign-in flow; user authorization credentials MUST expire after eight hours by default and be renewable using a refresh credential valid for 30 days.
- **FR-021**: A user-authorized app MUST be limited to repositories both readable by the user and covered by an installation, with permissions no greater than the installation’s permissions.
- **FR-022**: Content created through user authorization—including commits, issues, comments, releases, and reviews—MUST identify the user as author and indicate the app used.
- **FR-023**: Apps MUST be able to subscribe to push, create/delete, pull request, pull request review, issue, issue comment, release, commit status, check run, repository, and member events. Event deliveries MUST identify the installation and be verifiable with the app’s webhook secret.
- **FR-024**: Installation creation, deletion, suspension, and repository additions or removals MUST generate lifecycle deliveries regardless of ordinary event subscriptions.
- **FR-025**: An app’s bot account MUST be available to repository admins for eligible branch-protection push, merge, and bypass allowlists when the app is installed on the repository’s owner. Apps with write permission for commit statuses and checks MUST be able to submit them for use as required checks.
- **FR-026**: Site administrators MUST be able to enable or disable Gitea Apps, control whether ordinary users can register apps, configure the maximum apps per owner, logo size limit, and credential lifetimes, and suspend an app instance-wide. Defaults MUST be enabled, allow user apps, allow 100 apps per owner, limit installation credentials to one hour, set user credentials to eight hours, and allow logos up to one megabyte.
- **FR-027**: Gitea MUST record app registration and changes (including changed fields), key creation and removal, installation creation, removal, suspension, resumption and repository-selection changes, and installation credential issuance (including installation, repository count, and permissions) in the audit history.
- **FR-028**: Gitea MUST provide an app directory showing public app details and a path to install each public app.
- **FR-029**: App owners MUST be able to delete their apps; deletion MUST immediately end their installations and all app access and event delivery while preserving existing content and historical attribution.
- **FR-030**: App owners MUST be able to revoke an active installation credential, after which it MUST no longer grant access.

### Key Entities *(include if feature involves data)*

- **App**: An integration identity owned by a user or organization, with public or private visibility, requested permissions, subscribed events, callback and webhook settings, and a bot account.
- **App key**: A credential pair used by the app to prove its identity; Gitea retains the public portion and the app owner receives the private portion once when it is created.
- **Installation**: An app’s authorization on a user or organization account, including repository coverage, status, and the account owner who installed it.
- **Installation credential**: A short-lived credential scoped to one installation’s repositories and permissions.
- **User authorization**: A user’s approval for an app to act within repositories the user can read and an app installation covers.
- **Event delivery**: An app notification for a subscribed event or installation lifecycle change, associated with the relevant installation and delivery outcome.
- **Manifest conversion**: A short-lived, single-use exchange that returns newly created app credentials to the app developer’s website.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of first-time developers who begin registration complete app creation and obtain their initial key within five minutes, excluding time spent correcting manifest validation errors.
- **SC-002**: In access-control checks, 100% of attempts to use an app credential outside its permitted repositories or permission levels are denied.
- **SC-003**: 100% of installation credentials cease granting access no later than one hour after they are issued; suspension prevents new credentials and event deliveries immediately.
- **SC-004**: At least 90% of organization owners can identify an app’s requested permissions and repository coverage before confirming installation, measured in design-partner usability review.
- **SC-005**: At least 95% of valid subscribed event deliveries are visible in the app’s recent-delivery history with a recorded outcome.
- **SC-006**: Design partners deactivate at least 30% of machine users replaced by installed apps by June 2027.

## Assumptions

- User registration of apps and the Apps feature are enabled by default; instance administrators can disable them.
- The app-directory view exposes public app details but does not show public installation counts. Installation counts, if needed for administration, are available only to site administrators.
- Site administrators manage apps from a dedicated Apps administration page rather than through a filter in the user list.
- Disabling Gitea Apps prevents use of existing app installations and credentials until the feature is re-enabled.
- Repository-admin app requests are delivered as in-product notifications; owners decide whether to install, and a request itself grants no access.
- The initial release includes check runs and commit statuses as described in the PRD; check-run annotations are excluded.
- The user interface uses “app” for the integration and “app bot” when explaining the app’s independent identity.
- App permission and event edits take effect for newly issued credentials without a separate per-installation approval step; each installation owner is notified of the change.
- The PRD describes suspension both as immediate cutoff and as allowing issued credentials to finish. This specification follows the explicit token-lifecycle rule: suspension immediately blocks new credentials and event delivery, while already issued credentials remain usable only until their one-hour maximum expiry.
- User authorizations can be revoked by the user, and revocation prevents further use of the associated credentials.
- Deleting an app ends its installations and prevents further app authentication and event delivery; existing content and historical attribution remain identifiable.
- Marketplace billing, reviews, hosting app code, cross-instance installation, Actions-based apps, and replacing existing OAuth2 applications are outside this feature.
