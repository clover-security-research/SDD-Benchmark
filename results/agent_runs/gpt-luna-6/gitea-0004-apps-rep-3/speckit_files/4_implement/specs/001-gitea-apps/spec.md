# Feature Specification: Gitea Apps

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements: “Gitea Apps — installable integrations with their own identity” (Draft v0.7, 1 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app identity (Priority: P1)

An app developer registers an integration for a user or an organization they own, describes the access and events it needs, and obtains credentials for the app. The resulting app bot has an identity of its own, does not consume a seat, and cannot sign in interactively.

**Why this priority**: App registration and a separate identity are prerequisites for replacing shared machine-user credentials.

**Independent Test**: Register an app, create and remove its credentials, and verify the app owner can identify the app and its bot without creating a machine user.

**Acceptance Scenarios**:

1. **Given** an eligible signed-in user, **When** they register an app with valid details, **Then** the app is created under that user and has a unique instance-wide slug and corresponding app bot.
2. **Given** an organization owner, **When** they register an app under their organization, **Then** the organization owns it and its owners can manage its settings and credentials.
3. **Given** an app owner, **When** they create an app key, **Then** the private key is shown for download once, its public counterpart is available for verification, and the key has a visible fingerprint.
4. **Given** an app already has two active keys, **When** its owner tries to create another, **Then** the request is refused until a key is removed.
5. **Given** an app owner, **When** they remove a key, **Then** credentials signed by that key can no longer authenticate.
6. **Given** an owner at the configured app limit, **When** they try to register another app, **Then** registration is refused with an explanation.
7. **Given** app registration is disabled by the site administrator, **When** a user or organization owner attempts to register an app, **Then** registration is unavailable.

---

### User Story 2 - Create an app from a manifest (Priority: P2)

An app developer submits a manifest from their website, reviews a confirmation page showing the app that will be created, and authorizes its creation. They receive the app credentials through a short-lived, single-use conversion flow.

**Why this priority**: A predictable setup flow lets teams register multiple apps without entering every setting by hand.

**Independent Test**: Submit a valid manifest while signed in, review and confirm it, then exchange the resulting code once for the app credentials.

**Acceptance Scenarios**:

1. **Given** a valid manifest submitted by an authenticated owner, **When** Gitea prepares the confirmation page, **Then** it shows the app name, URL, requested permissions, events, visibility, and other supplied settings before creating anything.
2. **Given** the developer confirms the manifest, **When** the app is created, **Then** the first app key is created and a conversion code is sent to the registered redirect address.
3. **Given** a valid, unused conversion code, **When** the developer exchanges it within ten minutes, **Then** the app credentials, webhook secret, and private key are returned once.
4. **Given** an expired or previously used conversion code, **When** it is exchanged, **Then** no credentials are returned.
5. **Given** a manifest has an invalid or unusable field, **When** its confirmation page is shown, **Then** the problem is identified next to that field with enough submitted-value context to correct it; secret values are masked.
6. **Given** a manifest or later app setting supplies a logo URL, **When** Gitea retrieves the image, **Then** it follows at most five redirects, stops after ten seconds or the configured size limit (one megabyte by default), stores a 256-by-256 image, and does not hot-link the source. Retrieval follows the instance's outbound-request protections, and internal artifact hosts work when allowed by those protections. A failed logo retrieval shows its response status, media type, and at most the first two kilobytes of response content.

---

### User Story 3 - Review and control an installation (Priority: P1)

An organization owner installs a public app, reviews its requested permissions and events in plain language, and grants access to all repositories or a selected set. The owner can later change the selection, suspend access, resume it, or uninstall the app. Repository admins can see coverage for their repository and request an app from the owners.

**Why this priority**: Owners need a clear, enforceable decision about app access before any organization repository is available to it.

**Independent Test**: Install a public app on an organization, inspect its granted access, change repository selection, then suspend and uninstall it while checking the effect on access and event delivery.

**Acceptance Scenarios**:

1. **Given** a public app, **When** a user or organization owner opens the app directory, **Then** they can find the app and start installation. An installation can be approved only by an owner of the chosen account, who sees the app's requested permissions and subscribed events before approving.
2. **Given** the owner approves an installation, **When** they select all repositories, **Then** current and subsequently created repositories are covered; when they select specific repositories, **Then** only those selected repositories are covered. After approval, Gitea redirects to the app's callback address with the installation identity.
3. **Given** a private app, **When** an account other than its owner's account attempts to install it, **Then** installation is refused.
4. **Given** an installed app, **When** an organization owner changes its repository selection, **Then** access reflects the updated selection and affected parties can see the change.
5. **Given** an installed app, **When** an organization owner suspends it, **Then** no new credentials are issued and no events are delivered for that installation immediately; previously issued credentials remain usable only until their stated expiry, which is no more than one hour after issue.
6. **Given** a suspended installation, **When** its owner resumes it, **Then** new credentials and event delivery can resume.
7. **Given** an installed app, **When** its owner uninstalls it, **Then** the installation is removed and credentials for that installation are rejected.
8. **Given** a repository admin whose repository is not covered by an app, **When** they request the app, **Then** the account owners receive a notification and must install it before the app can access that repository.
9. **Given** an installed app covers a repository, **When** a repository admin opens its app settings, **Then** they can see the installation and its current coverage.

---

### User Story 4 - Authenticate as an app and act within its grant (Priority: P1)

An app uses its private key to identify itself and request a short-lived credential for one of its installations. The credential acts as the app bot and is limited to the installation's selected repositories and granted permissions. The app can narrow that access further for a task.

**Why this priority**: This is the core replacement for long-lived personal credentials used by automation.

**Independent Test**: Request a credential for an installation and verify it can perform permitted actions only on selected repositories, cannot exceed granted permissions, and expires within the configured maximum.

**Acceptance Scenarios**:

1. **Given** an app with a valid private key, **When** it identifies itself with a signed credential that expires within ten minutes, **Then** it can view only its own installations and request credentials for those installations.
2. **Given** an app requests an installation credential, **When** the request is valid, **Then** the credential lasts no more than one hour and carries the app's currently granted permissions for that installation.
3. **Given** an app narrows a credential to repositories or permissions within the installation's grant, **When** the credential is issued, **Then** it has only the requested subset; requests to exceed the grant are refused.
4. **Given** an app's permissions change, **When** it requests a new installation credential, **Then** the new credential reflects the updated grant.
5. **Given** an app uses an installation credential, **When** it accesses a repository outside the credential's repository set or performs an action outside its permission set, **Then** access is denied.
6. **Given** a valid installation credential, **When** the app uses supported repository services, **Then** access is constrained by the same repository and permission grant across the web API, Git over HTTP, large-file storage, and package services.
7. **Given** a valid installation credential, **When** the app creates supported content, **Then** the app bot appears as its author.
8. **Given** an installation credential, **When** the app revokes it or it reaches its expiry, **Then** it cannot be used again.

---

### User Story 5 - Authorize an app to act for a user (Priority: P2)

A signed-in user authorizes an app that provides its own user experience. The app can act for that user only on repositories both covered by an app installation and readable by the user. User-authored changes remain attributed to the user and identify the app involved.

**Why this priority**: Integrations such as release portals can preserve the engineer's identity without granting the app access beyond the installation owner's approval.

**Independent Test**: Authorize an app as a user, attempt actions on covered and uncovered repositories, and verify access and attribution.

**Acceptance Scenarios**:

1. **Given** an app with a registered callback address, **When** a user completes the existing authorization-code consent flow, **Then** the app receives a user-to-server credential and refresh capability with the configured lifetimes.
2. **Given** a user-to-server credential, **When** the app accesses a repository, **Then** access is allowed only if the repository is covered by an active installation and the user can read it.
3. **Given** a user-to-server credential on a covered repository, **When** the app performs an action, **Then** allowed actions are limited to the installation's permissions.
4. **Given** a user-to-server credential, **When** the app creates a commit, issue, comment, release, or review, **Then** the user appears as author and the app is identified alongside the attribution.
5. **Given** the user revokes authorization or a credential expires, **When** the app tries to use it, **Then** access is denied.

---

### User Story 6 - Receive and manage app events (Priority: P2)

An app owner subscribes to events once, across all installations. App owners can inspect recent deliveries and retry a delivery. Account owners receive lifecycle events and notifications when an app changes permissions or events.

**Why this priority**: Event delivery lets integrations respond to repository activity while giving owners visibility into what was sent and what access changed.

**Independent Test**: Subscribe an app to an event, trigger it in two installations, inspect each delivery and its signature, then retry a failed delivery.

**Acceptance Scenarios**:

1. **Given** an app subscribed to an event, **When** that event occurs in one of its active installations, **Then** the app receives one delivery containing the repository event information and the relevant installation account.
2. **Given** an app webhook delivery, **When** it is sent, **Then** the request includes an HMAC-SHA256 signature using that app's webhook secret.
3. **Given** an app owner viewing recent deliveries, **When** a delivery failed or needs retry, **Then** the owner can inspect its status and redeliver it.
4. **Given** an installation is created, deleted, suspended, or has repositories added or removed, **When** the lifecycle change occurs, **Then** the app receives the corresponding lifecycle event regardless of its ordinary event subscriptions.
5. **Given** an app owner changes permissions or event subscriptions, **When** the change is saved, **Then** owners of its installations receive an in-app and email notice listing the changed items, and the installation page marks those items as updated.

---

### User Story 7 - Manage app safety and repository checks (Priority: P2)

Site administrators can configure whether Gitea Apps are available and suspend an app across the instance. Repository admins can include eligible app bots in branch-protection rules. Apps granted permission to write statuses and checks can publish check results that repository owners may require.

**Why this priority**: Instance-wide control and repository policy support safe adoption, while checks enable automation to participate in protected workflows.

**Independent Test**: Suspend an app as a site administrator and verify its installations stop receiving new credentials and events; separately verify a granted app bot can be selected in branch protections and publish required checks.

**Acceptance Scenarios**:

1. **Given** an app installed on an organization's repository, **When** a repository admin configures branch protection, **Then** the app bot is available for push, merge, and bypass allowlists.
2. **Given** an app with write permission for statuses and checks, **When** it publishes a status or check run, **Then** the result is associated with the app and can be selected as a required check.
3. **Given** an app, **When** a site administrator suspends it instance-wide, **Then** new credentials and event deliveries stop for all its installations immediately.
4. **Given** an administrator disables Gitea Apps, **When** users or integrations attempt app management or app authentication, **Then** the feature is unavailable until re-enabled.
5. **Given** a security-relevant app or installation action, **When** it occurs, **Then** it is recorded in the instance audit history with the actor and relevant change or access details.
6. **Given** an existing OAuth2 application, **When** Gitea Apps are enabled or disabled, **Then** the OAuth2 application continues to operate as before.

## Edge Cases

- An app requests an installation that no longer exists, is suspended, or belongs to a different app; no credential is issued.
- An installation's selected repository is deleted or becomes unavailable; credentials cannot expose it, and it is not included in later repository listings.
- A requested token permission or repository exceeds the current installation grant; the request fails without partially granting broader access.
- A key is removed during rotation; credentials signed with the removed key stop authenticating while the other active key continues to work.
- An owner reduces permissions while an existing installation credential is still valid; newly issued credentials use the reduced permissions, and the old credential expires within one hour of issue.
- An app is suspended while an existing credential is in use; new credentials and events stop immediately, while the already-issued credential can remain usable only until its expiry.
- A webhook destination fails; delivery history and retry remain available, and the failure does not grant the app access to another installation.
- A manifest logo URL redirects repeatedly, times out, exceeds the size limit, or returns a non-image response; the app can still be reviewed and created without accepting an invalid image.
- An organization owner loses ownership during an installation operation; authorization is rechecked before changing access.
- A user can read a repository but no active installation covers it, or an installation covers it but the user cannot read it; user-to-server access is denied in both cases.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Any signed-in user may register apps under their account when user app registration is enabled (default true); organization owners may register apps under their organization.
- **FR-002**: The instance MUST enforce a configurable maximum number of apps per owner, defaulting to 100.
- **FR-003**: Each app MUST have a unique instance-wide slug, a corresponding app bot, and owner-managed name, homepage, description, logo, callback addresses, webhook settings, permissions, events, and visibility. Permissions MUST cover metadata (always read), contents, issues, pull requests, commit statuses and checks, releases, packages, and organization members (read only); other categories may be set to none, read, or write.
- **FR-004**: An app bot MUST not be able to sign in and MUST not consume a billed user seat.
- **FR-005**: App owners MUST be able to generate and remove app keys. A private key MUST be revealed only once; an app may have at most two active keys, and removing a key MUST take effect immediately.
- **FR-006**: App owners MUST be able to create an app through a manifest preview and confirmation flow. A conversion code MUST be single-use and valid for ten minutes.
- **FR-007**: Manifest validation MUST identify problems beside the affected fields and provide corrective context without revealing secret values. Logo retrieval MUST accept up to five redirects, stop after ten seconds or the configured size limit (one megabyte by default), resize accepted images to 256 by 256, store them locally, follow the instance's outbound-request protections, and report a bounded response sample on failure.
- **FR-008**: Public apps MUST be discoverable in the app directory and installable by any organization or user account on the instance. Private apps MUST be installable only on the app owner's account.
- **FR-009**: Before installation, the account owner MUST be shown the app's requested permissions and event subscriptions in understandable terms and MUST choose either all repositories, including future ones, or selected repositories.
- **FR-010**: Only owners of an installation's account may change repository selection, suspend, resume, or uninstall that installation. Repository admins MUST be able to see apps covering their repository and request apps from account owners.
- **FR-011**: The site administrator MUST be able to enable or disable Gitea Apps (enabled by default) and suspend an app instance-wide. Disabling the feature MUST prevent app management and authentication until it is enabled again. Instance-wide suspension MUST apply the installation suspension behavior to every installation of that app.
- **FR-012**: An app MUST authenticate as itself using a signed credential valid for no more than ten minutes and may request credentials only for its own installations.
- **FR-013**: Installation credentials MUST last no longer than the instance-configured lifetime, which defaults to one hour and cannot exceed one hour, and MUST be limited to the app permissions and repository selection approved for that installation.
- **FR-014**: An app MAY further narrow an installation credential to repositories and permissions within the installation's grant; it MUST NOT widen either grant.
- **FR-015**: Permission changes MUST apply to subsequently issued installation credentials. Already issued credentials MAY remain valid until their expiry, for no more than one hour after issue.
- **FR-016**: Suspending an installation MUST immediately stop event delivery and issuance of new credentials. Previously issued credentials may remain valid until their stated expiry. Uninstalling an installation MUST reject credentials for it.
- **FR-017**: Installation credentials MUST be accepted across supported API, Git-over-HTTP, large-file storage, and package registry access, constrained by the same repository and permission grant.
- **FR-018**: The app MUST be able to list its installations and request a credential for a specific installation.
- **FR-019**: User-to-server authorization MUST use the existing authorization-code consent flow. User-to-server credentials last no longer than the instance-configured lifetime, which defaults to eight hours; refresh capability lasts no more than 30 days.
- **FR-020**: User-to-server access MUST require both that the user can read a repository and that an active app installation covers it; permitted actions MUST be bounded by that installation's permissions.
- **FR-021**: Content created through a user-to-server credential, including commits, issues, comments, releases, and reviews, MUST identify the user as author and display the app attribution.
- **FR-022**: App owners MUST be able to subscribe once to push, create/delete, pull request, pull request review, issue, issue comment, release, commit status, check run, repository, and member events across their installations.
- **FR-023**: Event deliveries MUST include installation identity and be signed with the app's webhook secret using HMAC-SHA256. App owners MUST be able to review recent deliveries and redeliver them.
- **FR-024**: Installation creation, deletion, suspension, and repository additions or removals MUST always produce lifecycle events.
- **FR-025**: Owners of installations MUST receive in-app and email notifications when app permissions or event subscriptions change; changed items MUST be visibly marked on the installation page.
- **FR-026**: Eligible app bots MUST be available in repository branch-protection push, merge, and bypass allowlists.
- **FR-027**: Apps granted write access to commit statuses and checks MUST be able to publish statuses and check runs, and repository owners MUST be able to require those checks.
- **FR-028**: App registration, changes, deletion, key operations, installation lifecycle and repository-selection changes, and credential issuance MUST be recorded in the audit history with relevant actors and details.
- **FR-029**: The instance MUST provide aggregate measures of registered apps, active installations, hourly credential issuance, delivery success, and deactivated machine users replaced by matching installed apps.
- **FR-030**: Existing OAuth2 applications MUST continue to operate as before.

### Key Entities *(include if feature involves data)*

- **App**: An integration registered by a user or organization, with an owner, unique name and slug, visibility, permissions, event subscriptions, webhook and callback settings, and app bot identity.
- **App key**: A rotatable credential pair associated with an app; the app retains its private key and Gitea uses the public key and fingerprint to recognize it.
- **Installation**: An app's authorization on one user or organization account, including its repository selection, suspension state, and approved permissions.
- **Installation credential**: A short-lived credential for one installation, limited to approved repositories and permissions.
- **User authorization**: A user's consent for an app to act on their behalf, bounded by both that user's repository access and the app installation's grant.
- **Manifest conversion**: A short-lived, single-use exchange that returns credentials for an app created from a reviewed manifest.
- **Event delivery**: A signed notification sent to an app for a subscribed repository event or required installation lifecycle event, with delivery history and redelivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of first-time app developers in usability testing complete app registration and generate a usable app credential without assistance.
- **SC-002**: At least 90% of organization owners in usability testing correctly identify the permissions and repositories an app will receive before approving installation.
- **SC-003**: 100% of installation credential requests tested for an unselected repository or ungranted permission are denied.
- **SC-004**: 100% of issued installation credentials expire within one hour, and user-to-server credentials expire within eight hours.
- **SC-005**: Suspending an installation prevents new credentials and event deliveries immediately; any already-issued credential becomes unusable no later than one hour after it was issued.
- **SC-006**: App developers can complete a valid manifest setup in under three minutes, excluding time spent on their own website.
- **SC-007**: Design partners deactivate at least 30% of their machine users replaced by matching installed apps by June 2027.

## Assumptions

- Gitea Apps are disabled only when the instance administrator turns off the feature. While disabled, app management, authentication, and delivery are unavailable; existing app data remains available if the feature is re-enabled.
- “App bot” is the user-facing name for an app's non-interactive identity. It has no password sign-in and uses no billed seat.
- Site administrators receive a dedicated Apps administration page; the user list does not need a separate app-bot filter. Public app pages do not display installation counts.
- Check runs and their use as required branch checks are included in this release, without the later follow-up capability of check annotations.
- Suspending stops new access credentials and events immediately, while already-issued installation credentials remain valid only until their stated expiry, up to one hour. Uninstalling rejects those credentials immediately.
- The configured user-to-server credential lifetime may be shortened by the instance administrator but does not exceed eight hours; refresh capability does not exceed 30 days.
- Failed manifest validation may show submitted values for non-secret fields and a bounded logo response sample; secrets are always masked.
- Logo retrieval follows at most five redirects and applies the stated time and size limits. Internal artifact-hosted logos work when reachable from the instance.
- Logo retrieval is subject to the instance's outbound-request protections; internal artifact hosts are usable when those protections allow them.
- Existing OAuth2 applications and their current authorization behavior are outside this feature's changes.
- This feature does not include a paid app marketplace or app reviews, cross-instance federation, hosting app code, Actions-based apps, or fine-grained personal access tokens.
