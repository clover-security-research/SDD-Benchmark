# Feature Specification: Gitea Apps

**Feature Branch**: `001-gitea-apps` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Gitea Apps — installable integrations with their own identity" (PRD Draft v0.7, 1 December 2026, target release 1.29)

## Summary

Integrations that automate Gitea today run as "machine users": a person-less account with a long-lived personal access token, often with the `all` scope, that nobody owns or reviews. Gitea Apps replace this with installable integrations that have their own identity. An app is registered once, an organization owner reviews its permissions and installs it on all or selected repositories, and the app then acts as its own bot account using short-lived credentials. An app can also act on behalf of a signed-in user who authorizes it. Each app receives one event stream for all of its installations.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app and install it on selected repositories (Priority: P1)

An app developer registers an app with the permissions and events it needs. An organization owner reviews those permissions, installs the app on the organization, and chooses either all repositories or a selection. Until the owner installs it, the app can do nothing in the organization.

**Why this priority**: This is the core trust model of the feature (G2). Without it there is no app identity to build on, and it is the first thing security reviewers evaluate.

**Independent Test**: Register an app as a user, install it on an organization with a two-repository selection, and confirm that the install screen lists the requested permissions in plain language and that the installation covers exactly the selected repositories.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they register an app with a name, homepage, webhook URL and secret, callback URL, permissions, events and visibility, **Then** the app is created with a bot account named `<slug>[bot]` and its App ID and client credentials are shown.
2. **Given** an organization owner viewing a public app, **When** they open the install screen, **Then** every requested permission and event is listed in plain language before anything is installed.
3. **Given** an owner who chooses "Selected repositories" with two repositories, **When** they confirm the install, **Then** the installation covers exactly those two repositories and new repositories in the organization are not covered.
4. **Given** an owner who chooses "All repositories", **When** a new repository is later created in the organization, **Then** the installation covers it too.
5. **Given** a private app owned by user A, **When** user A tries to install it on an organization they own, **Then** the installation is refused; the app can only be installed on user A's own account.

---

### User Story 2 - App authenticates and acts as its bot account (Priority: P1)

The app holds its private key, which is the only long-lived secret. It exchanges that key for a short-lived installation token per installation and uses the token like any other credential. Everything the app does with the token is attributed to its bot account, and the token can reach only the repositories and permissions the installation grants.

**Why this priority**: This replaces the shared personal access token problem (G1, G3) and is the main value to integration developers.

**Independent Test**: With a registered and installed app, obtain an installation token, create an issue through the API with it, and confirm the author is the bot account. Then confirm the token is refused on a repository outside the selection.

**Acceptance Scenarios**:

1. **Given** an app with a valid key and an installation, **When** it requests a token for that installation, **Then** it receives a token valid for one hour.
2. **Given** an installation token, **When** the app uses it on a repository in the selection, **Then** the action succeeds and is attributed to the bot account.
3. **Given** an installation token, **When** the app uses it on a repository outside the selection, **Then** the request is refused as if the repository did not exist for the bot.
4. **Given** an app that requests a token with a narrower repository list or narrower permissions, **When** the token is issued, **Then** it carries only the narrowed set; requesting a permission the installation does not grant is refused.
5. **Given** an app that has lost a permission, **When** it requests its next token, **Then** the new token no longer carries that permission; tokens issued earlier carry it for at most one hour.
6. **Given** an installation token, **When** it is used for a Git operation over HTTP, LFS transfer or package registry access, **Then** it is limited to the same repositories and permissions as for API calls.
7. **Given** an installation token, **When** the app revokes it through the API, **Then** that token stops working immediately.
8. **Given** a request signed with an app key that has been deleted, **When** it is made, **Then** it is refused immediately.

---

### User Story 3 - Owner suspends or uninstalls an app at once (Priority: P1)

When an app misbehaves, the owner of the installation's account needs one action that stops it. Suspending cuts off the app's access to the account immediately; unsuspending restores it. Uninstalling removes the installation entirely.

**Why this priority**: Owners must be able to stop an integration at any time (G4). Ondine Energy's on-call requirement depends on this.

**Independent Test**: With an app holding a valid installation token and actively receiving events, suspend the installation and confirm that the token is refused, no further events are delivered, and the app's API calls on that account fail. Then unsuspend and confirm access returns.

**Acceptance Scenarios**:

1. **Given** an installation with an active token, **When** the owner suspends it, **Then** the existing token is refused on the next request and no new token can be issued for that account.
2. **Given** a suspended installation, **When** the owner unsuspends it, **Then** the app can request a new token and events resume.
3. **Given** an installation, **When** the owner uninstalls it, **Then** the app loses all access to the account and the installation no longer appears in the app's installation list.
4. **Given** a site administrator, **When** they suspend an app instance-wide, **Then** all of its installations stop working until the suspension is lifted.

---

### User Story 4 - Create a fully configured app from a manifest (Priority: P2)

A developer's website offers a "Create on Gitea" button. A signed-in user submits the app's manifest, reviews a confirmation page that shows the app as it will be created, and confirms. The developer's website then receives the app's credentials and key in one exchange. Problems in the manifest are shown next to the offending field so the developer can fix them without support.

**Why this priority**: One-click setup (G6) matters to teams that ship several bots, but apps can be registered by hand without it.

**Independent Test**: Submit a valid manifest, confirm the app is created only after the confirmation, exchange the returned code once for credentials, and confirm the second exchange of the same code fails.

**Acceptance Scenarios**:

1. **Given** a signed-in user and a valid manifest, **When** the manifest is submitted, **Then** a confirmation page shows the app as it will be created and nothing is created yet.
2. **Given** the confirmation page, **When** the user confirms, **Then** the app is created, its first key is generated, and the user is redirected to the manifest's redirect address with a single-use code.
3. **Given** a code that is less than 10 minutes old and unused, **When** the developer's website exchanges it, **Then** it receives the App ID, client credentials, webhook secret and private key.
4. **Given** a used or expired code, **When** it is exchanged again, **Then** the exchange is refused.
5. **Given** a manifest whose logo address redirects (up to five redirects) to a valid image, **When** the confirmation page is prepared, **Then** the logo is fetched, resized to 256×256 and stored on the instance, and the app directory does not link to the third-party address.
6. **Given** a manifest field that cannot be used (for example a logo that is not an image, or is larger than 1 MB, or is not reachable within 10 seconds), **When** the confirmation page is shown, **Then** the problem is shown next to that field with what the instance received (HTTP status, content type, and the first 2 KB of the response for a logo).

---

### User Story 5 - Receive one event stream for all installations (Priority: P2)

An app subscribes to events once. Each event is delivered for every installation on an account that subscribes to it, with an `installation` object identifying the account. The app owner can see recent deliveries and redeliver any of them.

**Why this priority**: Apps that serve many organizations need one endpoint, not one webhook per repository. Delivery reliability matters, but repository webhooks already provide it.

**Independent Test**: Subscribe an app to push and issue events, install it on two organizations, push to a repository in each, and confirm two signed deliveries arrive with the correct installation identifiers. Then redeliver one and confirm it appears in the delivery history.

**Acceptance Scenarios**:

1. **Given** an app subscribed to push events and installed on two accounts, **When** a push happens in a repository of either account, **Then** the app receives that event with the installation identified.
2. **Given** an event the app did not subscribe to, **When** it occurs, **Then** the app receives nothing for it.
3. **Given** a delivery, **When** it is received, **Then** it is signed with the app's webhook secret so the receiver can verify it.
4. **Given** the app owner's recent deliveries list, **When** the owner redelivers a past delivery, **Then** the same payload is delivered again and the redelivery appears in the history.
5. **Given** installation lifecycle changes (created, deleted, suspended, repositories added or removed), **When** they happen, **Then** the app receives them even if it did not subscribe to them.

---

### User Story 6 - Act for a signed-in user through an app (Priority: P2)

An app with its own web interface lets a user sign in with the instance. After the user approves, the app acts as that user: it can see only the repositories the user can read that are also covered by an installation of the app, and its actions are attributed to the user with a "via <app>" badge.

**Why this priority**: Engineers use internal portals and need releases to show who cut them. It is separate from installations, so it can ship after the bot identity.

**Independent Test**: As a user with read access to one repository covered by an installation and no access to another, sign in through the app, confirm the first is visible and the second is not, and create a release; confirm the author is the user with the "via" badge.

**Acceptance Scenarios**:

1. **Given** a user who approves the app, **When** the app receives its user token, **Then** the token lists only repositories that are covered by an installation of the app and readable by that user.
2. **Given** that user token, **When** the app creates a release on a covered repository, **Then** the release shows the user as author with a "via <app>" badge.
3. **Given** a repository the user can write to but the installation only grants read to, **When** the app tries to write with the user token, **Then** the write is refused: the effective permission is the lower of the user's own access and the installation's grant.
4. **Given** a user token, **When** it expires or is revoked, **Then** the app can refresh it within 30 days of issue, or the user must approve again.

---

### User Story 7 - Change an app and see the change reviewed (Priority: P2)

App owners can change permissions, events, webhook settings, logo and visibility as their integration grows. When permissions or events change, the owner of every installation is notified with what changed, and the installation page marks the changed lines.

**Why this priority**: Without this, a silent permission increase would bypass the owner's review (G2).

**Independent Test**: Add a permission to an installed app and confirm that the installation owner gets a notification listing the change and that the installation page marks it as updated.

**Acceptance Scenarios**:

1. **Given** an installed app, **When** its owner adds a permission, **Then** every installation owner receives an in-app and email notification listing the change.
2. **Given** a changed permission, **When** an installation owner views the installation, **Then** the changed line is marked "Updated".
3. **Given** a change to only the app's name or description, **When** it is saved, **Then** no installation owner is notified.

---

### User Story 8 - Repository admins see and request apps; bots take part in protection rules (Priority: P3)

Repository admins see the apps that cover their repository and can ask the owners to install an app. Bot accounts of installed apps can be added to branch-protection allowlists, so release and merge bots work under protection. Apps with commit-status and check permission can post statuses and check runs, which can be made required.

**Why this priority**: Important for release and merge automation, but builds on the installation model.

**Independent Test**: Install an app on an organization, add its bot to a protected branch's push allowlist, have the app push, and confirm it succeeds; then have an app with status write post a status and confirm it can be made required.

**Acceptance Scenarios**:

1. **Given** a repository admin, **When** they open the repository's Apps tab, **Then** they see the installations that cover the repository.
2. **Given** an app not installed on the repository's owner, **When** a repository admin requests it, **Then** the owners are notified and can install it.
3. **Given** a bot account of an installed app, **When** a repository admin adds it to a protected branch's push, merge or bypass allowlist, **Then** the bot is treated like a user on that list.
4. **Given** an app with commit status and check permission, **When** it posts a status or a check run, **Then** the result appears on the commit and can be selected as a required check.

---

### Edge Cases

- A key rotation: an app has two active keys and deletes the old one while requests signed with it are in flight. Requests signed with the deleted key are refused from the moment of deletion.
- An installation is suspended while a long job holds an installation token. The job's next request is refused (see Assumption A-6).
- The app's permissions shrink to none while it holds an installation token: the token carries the old permissions for at most one hour (FR-009, A-5).
- A repository is removed from a selected-repositories installation: the installation's tokens lose access to it at once, and `installation_repositories.removed` is delivered.
- A repository is transferred to another owner: installations that covered it under the old owner no longer cover it; installations under the new owner apply only if the repository is in their selection or they select all repositories.
- A user who approved an app is removed from the organization: their user token can no longer read the organization's repositories and so reaches nothing there.
- The app owner is deleted or their account is deactivated: the app and its installations are suspended until ownership is transferred or the app is deleted (see Assumption A-12).
- A logo URL that redirects more than five times, times out, or returns a non-image is rejected with the problem shown on the manifest page; the app is not created until the developer fixes the manifest or the user removes the logo field. There is no silent fallback.
- A manifest code is submitted twice concurrently: exactly one exchange succeeds.
- An app's owner exceeds the 100-app limit: registration is refused with a message that names the limit.
- An app tries to request a token for an installation that belongs to another app: the request is refused.

## Requirements *(mandatory)*

### Functional Requirements

**Registration and keys**

- **FR-001**: Any signed-in user MAY register apps under their own account, and organization owners MAY register apps under the organization, unless the site administrator has disabled user-registered apps. Each owner is limited to 100 apps.
- **FR-002**: App registration MUST record a name, homepage, description, logo, webhook URL and secret, callback URL(s), per-category permissions, subscribed events, and visibility (private or public).
- **FR-003**: App owners MUST be able to generate up to two active keys per app. A key's private part is shown exactly once, at generation, and cannot be retrieved afterwards. Each key MUST be identified by a fingerprint shown next to it in app settings.
- **FR-004**: Deleting a key MUST take effect immediately.
- **FR-005**: App slugs MUST be unique across the instance. Each app has exactly one bot account named `<slug>[bot]`, which uses no seat and cannot sign in.

**Authenticating as an app**

- **FR-006**: The app-level API endpoints (the ones used for listing installations and obtaining tokens) MUST accept only requests signed with an app key. The signed request MUST identify the app; the app's key MUST be checked against that app's active keys, and the signature's validity window MUST NOT exceed 10 minutes, with up to 60 seconds of clock skew allowed.
- **FR-007**: An app MUST be able to list its installations and obtain an installation token for any of them. An app MUST NOT obtain tokens for another app's installations.
- **FR-008**: An installation token MUST be valid for one hour from issue and MUST NOT be extendable. An app obtains a new one by requesting it again.
- **FR-009**: An installation token's permissions MUST be computed when it is issued, from the app's permissions and the installation's repository selection. The request MAY narrow the token to a subset of repositories (within the selection) and of permissions (within the computed set); it MUST NOT widen it.
- **FR-010**: An installation token MUST act as the app's bot account and MUST work on the same surfaces as a personal access token: the REST API, Git over HTTP, LFS and the package registry, limited to the repositories and permissions it carries.
- **FR-011**: An installation token MUST be revocable by the app through the API, taking effect immediately.

**Installations**

- **FR-012**: An app MUST be installable on any organization its installer owns, and on the installer's own user account. A public app MUST be installable by any organization or user on the instance. A private app MUST be installable only on its owner's own account.
- **FR-013**: The installation screen MUST list the app's permissions and events in plain language and MUST require the installer to choose "All repositories" or "Selected repositories" before the install completes.
- **FR-014**: Owners of an installation's account MUST be able to change its repository selection, suspend, unsuspend and uninstall it. Changes to the selection MUST take effect for new tokens and for existing tokens at their next request.
- **FR-015**: Suspending an installation MUST refuse all existing tokens for that account on their next request, MUST prevent new token issuance for it, and MUST stop event delivery for that account until unsuspended. *(See Assumption A-6: this overrides the PRD's "tokens already issued stay valid" wording, which conflicts with its own G4 goal and Section 7.7.)*
- **FR-016**: Uninstalling an installation MUST have the same immediate effect as suspension, and MUST remove the installation from the app's installation list.
- **FR-017**: A site administrator MUST be able to suspend an app instance-wide, which stops all its installations until lifted.
- **FR-018**: Repository admins MUST see, on each repository, the installations that cover it, and MUST be able to request an app from the account's owners. Owners MUST be notified of the request.

**Acting for a user**

- **FR-019**: Apps MUST obtain user tokens through the instance's standard authorization-code sign-in flow, using the app's client credentials and callback URL. A user token MUST be valid for eight hours and be refreshable for 30 days.
- **FR-020**: A user token MUST reach only repositories that are both covered by an installation of the app and readable by the user.
- **FR-021**: On those repositories, the effective permission MUST be the lower of the user's own permission and the installation's permission. *(See Assumption A-4: the PRD's wording could be read as granting the installation's permission regardless of the user's, which would let a read-only user write.)*
- **FR-022**: Content created with a user token (commits through the API, issues, comments, releases, reviews) MUST show the user as author with a "via <app>" badge.

**Events and webhooks**

- **FR-023**: An app MUST be able to subscribe to any of these events: push, create, delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository, member. The subscription applies to all of the app's installations at once.
- **FR-024**: Each delivery MUST be for one installation and MUST have the same payload shape as a repository webhook, plus an `installation` object with the installation's ID and account.
- **FR-025**: Deliveries MUST be signed with the app's webhook secret with a signature that the receiver can verify. The app owner MUST be able to see recent deliveries with their outcome and to redeliver any of them.
- **FR-026**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added or removed) MUST be delivered whether or not the app subscribed to them.
- **FR-027**: When an app's permissions or events change, every installation owner MUST receive an in-app and email notification listing the change, and the installation page MUST mark the changed lines "Updated". Changes to name, description, logo, homepage or webhook settings alone MUST NOT trigger these notifications.

**Manifests**

- **FR-028**: A signed-in user MUST be able to submit an app manifest from an external site. The instance MUST show a confirmation page with the app as it will be created, and MUST create nothing until the user confirms.
- **FR-029**: On confirmation, the instance MUST create the app, generate its first key, and redirect to the manifest's redirect address with a code.
- **FR-030**: The code MUST be single-use and valid for 10 minutes. Exchanging it MUST return the App ID, client credentials, webhook secret and private key. The private key MUST be returned only through this exchange.
- **FR-031**: Logo addresses from a manifest or changed in app settings MUST be fetched by the instance, may follow up to five redirects, MUST time out after 10 seconds, MUST be at most 1 MB, and MUST be stored on the instance (resized to 256×256). The app directory MUST NOT link to the third-party address.
- **FR-032**: Invalid manifest fields MUST be reported next to the field, with what the instance received. For logos this includes the HTTP status, the content type and the first 2 KB of the response.

**Branch protection and checks**

- **FR-033**: Bot accounts of apps installed on a repository's owner MUST be selectable in branch-protection push, merge and bypass allowlists, like users.
- **FR-034**: Apps with commit-status and check permission MUST be able to post commit statuses and check runs, and those MUST be selectable as required status checks.

**Permissions, audit and configuration**

- **FR-035**: Permission categories MUST be: metadata (always read), contents, issues, pull requests, commit statuses and checks, releases, packages, and organization members (read only). Each category is `none`, `read` or `write`.
- **FR-036**: The following MUST be recorded in the audit log: app creation, update (with changed fields), deletion; key creation and deletion; installation creation, deletion, suspension, unsuspension and repository selection changes; and installation token creation (installation, repository count, permissions).
- **FR-037**: The feature MUST be controlled by instance configuration: enabling Gitea Apps, whether ordinary users may register apps, the installation token lifetime (maximum one hour), the user token lifetime, the per-owner app limit, and the maximum logo size.
- **FR-038**: The app-level API and the installation management API MUST be included in the published API documentation.

### Key Entities

- **App**: A registered integration. Has an owner (a user or an organization), a unique slug, a name and description, homepage, logo, permissions, subscribed events, webhook settings, callback addresses, and visibility. Owns one bot account.
- **Bot account**: The identity an app acts as with installation tokens. Named `<slug>[bot]`, uses no seat, cannot sign in, and appears as the author of its actions.
- **App key**: A signing key belonging to an app. Each has a fingerprint, a creation time and a last-used time. At most two are active at once.
- **Installation**: An app installed on one account. Has a repository selection (all or selected repositories), a suspended state, the installer, and the set of selected repositories when applicable.
- **Installation token**: A one-hour credential issued to an app for one installation. Records the repositories and permissions it carries, and when it expires.
- **User authorization**: The link between an app and a user who approved it, with the user token grant behind it.
- **Manifest code**: A single-use, 10-minute code that represents a manifest-created app until it is exchanged.
- **Delivery**: One event sent to an app for one installation, with its outcome and history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An app developer can register a fully configured app from a manifest in under 2 minutes, from the developer's website button to holding the credentials.
- **SC-002**: An organization owner can review an app's permissions and install it on a selection of repositories in under 3 minutes.
- **SC-003**: After an owner suspends an installation, 100% of requests using its existing tokens are refused on the next request, verified in testing across API, Git over HTTP and package access.
- **SC-004**: No installation token ever grants access to a repository outside its installation's selection or to a permission not granted to the installation, verified by tests covering each surface.
- **SC-005**: 100% of events an app subscribed to are delivered once per covered installation, and the app owner can redeliver any delivery listed in the last 30 days' history.
- **SC-006**: For a user token, a write attempt succeeds only when both the user and the installation permit it, verified across read, write and no-access combinations.
- **SC-007**: 100% of content created with a user token shows the user as author with the app named in the badge.
- **SC-008**: Permission or event changes to an app reach every installation owner as a notification within 5 minutes.
- **SC-009**: Design-partner teams retire at least 30% of their machine users within six months of the feature's release, as tracked by the instance's own usage metrics. *(Business metric from PRD Section 14; it depends on adoption, not on the feature alone.)*
- **SC-010**: Logos from third-party or internal artifact-server links are stored on the instance and displayed in 100% of tested cases, including links that redirect up to five times.

## Assumptions

Decisions made without a product owner available. Each one is reviewed in the plan.

- **A-1 Open questions from the PRD (Section 15)**:
  - *Install counts*: shown only to site administrators, not publicly. Public counts can be added later without a design change.
  - *User-list filter*: not added. Site administration → Apps is the only admin surface in this release.
  - *Check runs*: ship in 1.29 with FR-034; check-run annotations are deferred to 1.30.
  - *Naming in the UI*: "bot account" is used everywhere, matching the `[bot]` suffix. "App" is used for the registered integration.
- **A-2 Scope**: Paid marketplace, billing, app review, federation, hosting of app code, Actions-based apps, fine-grained personal access tokens, and changes to existing OAuth2 applications are all out of scope, as the PRD states.
- **A-3 Rollout**: The `ENABLED` setting defaults to on in 1.29 (PRD Section 13). The design-partner beta from milestone M2 is a rollout phase run by the team, not a second configuration value.
- **A-4 User token permissions**: The effective permission on a covered repository is the lower of the user's own permission and the installation's grant (FR-021). This is a deliberate reading of PRD FR-10; a reading that grants the installation's permission regardless of the user would let a read-only user write.
- **A-5 Permission drops**: Following PRD FR-005, an installation token keeps a dropped permission for at most one hour. Permission changes are enforced for new tokens, not for existing ones, to keep the change model simple. Owners who need an immediate stop use suspension (A-6).
- **A-6 Suspension versus in-flight tokens**: The PRD says issued tokens "stay valid until they expire" (FR-7) so a job can finish, but also that suspension cuts access "at once" (G4) and that tokens "stop working for the account" (Section 7.7). This spec follows G4 and Section 7.7: suspension and uninstall refuse existing tokens immediately. A job running at that moment fails and must be rerun after unsuspension. This matches the on-call "one button that stops it" need in the PRD.
- **A-7 Logo fetching**: Logo addresses are fetched by the instance itself, so they follow the same outbound-request policy the instance already applies to other server-side fetches, which site administrators control. Tessaract's internal artifact-server links must work (PRD Section 7.2), so the feature does not block private network addresses by default. Planning must confirm this against the existing policy.
- **A-8 Retention**: Recent deliveries follow the existing repository-webhook history retention. Installation token records are kept until expiry plus a short retention window needed for audit. Exact durations are set in planning.
- **A-9 Notifications**: Permission-change and repository-request notifications use the existing in-app and email notification channels, with the same user preferences as other notifications.
- **A-10 Repository transfer and removal**: A repository leaving an owner's account leaves every installation of that owner, and tokens stop covering it at once (see Edge Cases).
- **A-11 Limits**: Default limits are 100 apps per owner, a 1 MB logo maximum, 10-second logo fetch timeout and 5 redirects, as the PRD sets. They are configurable (FR-037).
- **A-12 Owner deactivation**: When an app's owner account is deactivated or deleted, its apps and their installations are suspended until ownership is transferred or the apps are deleted. No automatic transfer is made.
- **A-13 Existing machine users**: Existing machine users and personal access tokens are not changed or disabled by this feature. Migration is the customer's decision.
- **A-14 Compatibility**: Existing OAuth2 applications, deploy keys, personal access tokens and repository webhooks keep working unchanged.
- **A-15 Dependencies**: The feature relies on existing account, organization team, repository permission, webhook delivery, notification, avatar storage and audit capabilities of the instance.
